"""Weapons and the weight of a hit (v0.5).

Every weapon is a row of numbers; the feel of a hit comes from them, so a new weapon is a new row:
  weight    0 (flick) .. 1 (truck): scales hit-stop, knockback, tumble, squash, gore and the camera punch
  kind      'cut' (bleeds), 'blunt' (knocks back and stuns), 'pierce' (precise, deep)
  reach     tiles from the attacker's centre to the target's centre
  windup / strike / recover   seconds of the swing; heavy weapons wind up slowly and stagger after
  dmg       (low, high) damage before the strength bonus
  knock     knockback speed in tiles per second; past about 2 the target leaves the ground and tumbles
  stun      seconds a living target stands dazed
  hitstop   seconds both bodies freeze on impact (the rest of the world keeps moving)
  bleed     bleeding per second added to a cut target
  cost      exertion (seconds of stamina) per swing

Bodies (deer, dummies, colonists) carry the same physics fields, added by init_body(). body_step() runs
them each step; it is part of the simulation (deterministic), unlike the gore in effects.py.
"""
import math

from .config import SIM_DT

WEAPONS = {
    'knife': dict(name='Knife', weight=.1, kind='cut', reach=1.9, windup=.12, strike=.1, recover=.25,
                  dmg=(30, 50), knock=.4, stun=0.0, hitstop=.04, bleed=3.5, cost=.3),
    'axe': dict(name='Axe', weight=.45, kind='cut', reach=1.45, windup=.42, strike=.1, recover=.42,
                dmg=(45, 70), knock=1.6, stun=.6, hitstop=.09, bleed=5.0, cost=1.0),
    'sledgehammer': dict(name='Sledgehammer', weight=1.0, kind='blunt', reach=1.55, windup=.95, strike=.13,
                         recover=.8, dmg=(70, 110), knock=4.2, stun=1.8, hitstop=.17, bleed=1.0, cost=2.2),
    'rifle': dict(name='Rifle', weight=.5, kind='pierce', reach=13.0, windup=0, strike=0, recover=0,
                  dmg=(35, 65), knock=1.2, stun=.3, hitstop=.05, bleed=3.5, cost=0),
}
MELEE = ('knife', 'axe', 'sledgehammer')
GRAV = 16.0           # tiles/s^2 for tumbling bodies (snappier than real, it reads better)
FRICTION = 7.0        # how fast a sliding body stops on the ground


def init_body(o):
    o.freeze = 0.0        # hit-stop: frozen seconds left
    o.kvx = o.kvy = 0.0   # knockback velocity
    o.z = o.vz = 0.0      # height off the ground (tiles) and its speed
    o.spin = 0.0          # degrees the body is turned over (0 upright, 180 upside down)
    o.spin_v = 0.0
    o.stun = 0.0
    o.squash = 0.0        # 0..1, decays: flattened on impact
    o.face_state = None   # 'ouch', 'dazed', 'dead' for the drawing
    o.ouch = 0.0
    o.settle_to = 0.0     # the angle the body comes to rest at


def busy(o):
    """True while the body is frozen, flying or sliding: its own legs have no say."""
    return o.freeze > 0 or o.z > 0 or abs(o.kvx) + abs(o.kvy) > .25


def body_step(o, w):
    """Advance the hit physics. Returns True while frozen (the caller skips everything else)."""
    dt = SIM_DT
    if o.squash > 0:
        o.squash = max(0.0, o.squash - dt * 3.0)
    if o.ouch > 0:
        o.ouch -= dt
    if o.freeze > 0:
        o.freeze -= dt
        return True
    if o.stun > 0:
        o.stun = max(0.0, o.stun - dt)
    if o.z > 0 or o.vz > 0:
        o.vz -= GRAV * dt
        o.z += o.vz * dt
        o.spin += o.spin_v * dt
        if o.z <= 0:
            o.z = 0.0
            if o.vz < -3.0:
                # Bounce: a thump, some dust, and a smaller hop.
                o.vz = -o.vz * .32
                o.spin_v *= .45
                o.kvx *= .6
                o.kvy *= .6
                o.squash = min(1.0, o.squash + .5)
                w.fx.dust(o.x, o.y, 4, 150)
                w.emit('thud', o.x)
            else:
                o.vz = 0.0
                o.spin_v = 0.0
    if o.z == 0 and o.vz == 0:
        # On the ground: slide to a stop and roll to the resting angle.
        o.kvx *= max(0.0, 1 - FRICTION * dt)
        o.kvy *= max(0.0, 1 - FRICTION * dt)
        diff = (o.settle_to - o.spin + 180) % 360 - 180
        o.spin += diff * min(1.0, dt * 9)
    if abs(o.kvx) + abs(o.kvy) > .02:
        nx, ny = o.x + o.kvx * dt, o.y + o.kvy * dt
        if w.passable(int(nx), int(ny)):
            o.x, o.y = nx, ny
        else:
            # Smacked into rock, water or a tree: stop dead with a thud.
            if abs(o.kvx) + abs(o.kvy) > 1.5:
                w.fx.dust(o.x, o.y, 5, 140)
                w.emit('thud', o.x)
                o.squash = min(1.0, o.squash + .6)
            o.kvx = o.kvy = 0.0
    return False


def resting_angle(spin):
    """A body that dies lands on its back (180) or side (90 for dummies)."""
    a = spin % 360
    return 180.0 if 90 < a < 270 else 0.0


def strike(w, attacker, target, weapon, accuracy_bonus=0.0, rng=None):
    """Resolves one swing (or a bullet) landing. Returns 'miss', 'hit' or 'kill'."""
    wp = WEAPONS[weapon]
    rng = rng or w.rng
    dx, dy = target.x - attacker.x, target.y - attacker.y
    d = math.hypot(dx, dy) or 1.0
    ux, uy = dx / d, dy / d
    if weapon != 'rifle' and d > wp['reach'] + .35:
        return 'miss'
    p = .35 + attacker.attr['coordination'] / 300 - .1 * wp['weight'] + accuracy_bonus
    if getattr(target, 'stun', 0) > 0 or getattr(target, 'bleed', 0) > 0:
        p += .3
    if weapon != 'rifle' and rng.random() > p:
        return 'miss'
    lo, hi = wp['dmg']
    dmg = rng.uniform(lo, hi) * (1 + wp['weight'] * attacker.attr['strength'] / 200)
    vital = rng.random() < (.25 + attacker.attr['coordination'] / 400 if wp['kind'] != 'blunt' else 0.0)
    killed = target.take_hit(w, dmg, vital, (attacker.x, attacker.y))
    impact(w, attacker, target, weapon, ux, uy, killed)
    return 'kill' if killed else 'hit'


def impact(w, attacker, target, weapon, ux, uy, killed):
    """The physical side of a landed hit: freeze, knockback, tumble, stun, squash, bleeding, stains."""
    wp = WEAPONS[weapon]
    wt = wp['weight']
    bonus = 1.35 if killed else 1.0
    stop = wp['hitstop'] * bonus
    target.freeze = max(target.freeze, stop)
    if attacker is not None and hasattr(attacker, 'freeze'):
        attacker.freeze = max(attacker.freeze, stop)
    k = wp['knock'] * bonus * (1.2 if wp['kind'] == 'blunt' else 1.0)
    target.kvx += ux * k
    target.kvy += uy * k * .8
    if k > 2.0:
        # Off the ground: an arc and a spin, faster for heavier hits.
        target.vz = max(target.vz, 1.2 + k * .55)
        side = 1 if ux >= 0 else -1
        target.spin_v = side * (260 + 420 * wt) * (1.3 if killed else 1.0)
    target.squash = min(1.0, .35 + .6 * wt)
    target.ouch = .5 + wt * .5
    if target.alive:
        target.stun = max(target.stun, wp['stun'])
    else:
        target.settle_to = getattr(target, 'dead_angle', None) or resting_angle(target.spin + target.spin_v * .25)
    if wp['kind'] == 'cut' or weapon == 'rifle':
        target.bleed = max(getattr(target, 'bleed', 0.0), wp['bleed'] if target.alive else 0.0)
    if attacker is not None and hasattr(attacker, 'stain') and weapon != 'rifle':
        attacker.stain = min(1.0, attacker.stain + .2 + .45 * wt)
    w.fx.impact(target.x, target.y, body_height(target) * .6, ux, uy, wt, wp['kind'], killed,
                getattr(target, 'gore_kind', 'deer'))
    w.emit({'knife': 'stab', 'axe': 'thwack', 'sledgehammer': 'bonk', 'rifle': 'hit'}.get(weapon, 'thwack'),
           target.x)
    if killed and wt >= .4:
        w.emit('splat', target.x)


def body_height(o):
    return o.body_z() * 2 if hasattr(o, 'body_z') else 1.0
