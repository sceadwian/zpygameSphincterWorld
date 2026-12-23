"""Short-lived visual effects: chips, dirt, blood, spent shells, gun smoke, muzzle flashes,
ground marks and floating text. Drawing only: nothing here changes the simulation.

v0.5 adds the gore of a hit (impact()): a blood spray thrown the way the blow went, splats and a pool that
stay on the ground, meaty chunks and bone bits that bounce and settle, eyeballs that pop out on a big
kill, an impact star, a comic word ("BONK!"), and a camera punch the game reads. GORE_LEVELS:
  off      no blood at all (dust and stars only)
  cartoon  blood, splats and pools, no chunks or eyeballs
  full     everything (the default)

Positions are world tiles (x, y) plus a height z in tiles; the screen shows a point at y - z.
"""
import math
import random

GRAVITY = 9.0     # tiles per second squared, for flying bits
GORE_LEVELS = ('full', 'cartoon', 'off')
BLOOD = (150, 16, 22)
WORDS = {  # by weight band and kind: light, medium, heavy; kills get their own
    'cut': (('SHNK!', 'STAB!', 'SNIK!'), ('THWACK!', 'CHOP!', 'SHLUK!'), ('KRAK!', 'SPLUT!')),
    'blunt': (('TOK!', 'BOP!'), ('BONK!', 'THUD!', 'WHUMP!'), ('BONK!', 'KRUNCH!', 'WHAM!')),
    'pierce': (('PIK!',), ('PLOK!', 'THUP!'), ('KRAK!',)),
}
KILL_WORDS = (('SHNK!',), ('SPLAT!', 'SHLORP!'), ('SPLAT!!', 'KA-SPLUT!', 'SPLORCH!'))


class Particle:
    __slots__ = ('x', 'y', 'z', 'vx', 'vy', 'vz', 'life', 'max_life', 'color', 'size', 'kind')

    def __init__(self, x, y, z, vx, vy, vz, life, color, size, kind):
        self.x, self.y, self.z = x, y, z
        self.vx, self.vy, self.vz = vx, vy, vz
        self.life = self.max_life = life
        self.color, self.size, self.kind = color, size, kind


class Effects:
    def __init__(self, seed=0):
        self.rng = random.Random(seed)
        self.particles = []
        self.collapses = {}  # tile -> (original rock, exposed sides, animation progress)
        self.smoke = []       # [x, y, z, radius, grow, life, max_life, shade]
        self.flashes = []     # [x, y, z, angle, life]
        self.decals = []      # [x, y, kind, life, max_life, extra]
        self.popups = []      # [x, y, text, color, life]
        self.words = []       # [x, y, text, size, color, life, max_life, tilt]
        self.pows = []        # [x, y, z, life, max_life, size]
        self.punch = 0.0      # camera punch strength, decays (the game zooms in a touch)
        self.punch_at = (0.0, 0.0)
        self.kick = (0.0, 0.0)  # direction of the last big hit (for the optional screen shake)
        self.gore = 'full'

    # --- spawners -------------------------------------------------------------------------------------
    def burst(self, x, y, z, color, n, speed=2.0, up=2.5, size=2.0, life=.6, kind='chip', dirx=0.0, diry=0.0):
        if kind == 'blood' and self.gore == 'off':
            return
        r = self.rng
        for _ in range(n):
            a = r.uniform(0, 2 * math.pi)
            s = r.uniform(.3, 1) * speed
            self.particles.append(Particle(x, y, z, math.cos(a) * s + dirx, math.sin(a) * s * .6 + diry,
                                           r.uniform(.4, 1) * up, r.uniform(.6, 1) * life, color,
                                           size * r.uniform(.7, 1.3), kind))

    def shell(self, x, y, z, facing_x):
        r = self.rng
        self.particles.append(Particle(x, y, z, -facing_x * r.uniform(.8, 1.4) + r.uniform(-.3, .3),
                                       r.uniform(-.3, .3), r.uniform(2.2, 3.2), 3.0, (212, 170, 70), 2.0, 'shell'))

    def gun_smoke(self, x, y, z, angle):
        r = self.rng
        for k in range(4):
            d = .12 * k
            self.smoke.append([x + math.cos(angle) * d, y + math.sin(angle) * d, z, .10 + .03 * k,
                               r.uniform(.35, .55), 1.6 + r.uniform(0, .8), 2.4, r.randint(200, 235)])

    def dust(self, x, y, n=5, shade=170):
        r = self.rng
        for _ in range(n):
            self.smoke.append([x + r.uniform(-.3, .3), y + r.uniform(-.3, .3), .1, .12, r.uniform(.25, .4),
                               .9, .9, shade])

    def muzzle_flash(self, x, y, z, angle):
        self.flashes.append([x, y, z, angle, .07])

    def mark(self, x, y, kind, life, extra=0.0):
        if self.gore == 'off' and kind in ('blood', 'splat', 'pool', 'gib', 'eye'):
            return
        self.decals.append([x, y, kind, life, life, extra])
        if len(self.decals) > 600:
            del self.decals[0]

    def word(self, x, y, text, size=1.0, color=(255, 236, 90)):
        self.words.append([x, y, text, size, color, .9, .9, self.rng.uniform(-.25, .25)])

    def impact(self, x, y, z, ux, uy, weight, kind, killed, what='deer'):
        """Everything a landed hit shows, scaled by the weapon's weight (0..1)."""
        r = self.rng
        heavy = weight + (.35 if killed else 0)
        band = 0 if weight < .3 else (1 if weight < .75 else 2)
        self.pows.append([x, y, z, .16 + .12 * weight, .16 + .12 * weight, .5 + .9 * heavy])
        text = r.choice(KILL_WORDS[band] if killed and band else WORDS.get(kind, WORDS['blunt'])[band])
        self.word(x + r.uniform(-.3, .3), y - .9 - .4 * weight, text, .8 + .8 * weight + (.25 if killed else 0),
                  (255, 90, 70) if killed else (255, 236, 90))
        if weight >= .3 or killed:
            self.punch = max(self.punch, .25 + .9 * heavy)
            self.punch_at = (x, y)
        self.kick = (ux, uy)
        self.dust(x, y, 2 + int(4 * weight), 160)
        if what == 'dummy':
            self.burst(x, y, z, (226, 196, 110), 4 + int(10 * weight), 2 + 3 * weight, 2.5, 2.0, .9, 'straw',
                       ux * 2, uy * 2)
        if self.gore == 'off':
            self.burst(x, y, z, (255, 240, 150), 5, 2.0, 1.5, 1.6, .35, 'spark')
            return
        # The spray: thrown the way the blow went, more and further for heavier hits.
        n = int(6 + 22 * heavy)
        for _ in range(n):
            a = math.atan2(uy, ux) + r.gauss(0, .55 - .2 * weight)
            sp = r.uniform(1.0, 2.5 + 4.5 * weight)
            self.particles.append(Particle(x, y, z, math.cos(a) * sp, math.sin(a) * sp * .7,
                                           r.uniform(1.0, 2.5 + 2.5 * weight), r.uniform(.5, 1.2), BLOOD,
                                           r.uniform(1.6, 3.2 + 2 * weight), 'blood'))
        # Splats on the ground ahead of the blow.
        for k in range(1 + int(2.5 * heavy)):
            dist = r.uniform(.05, .35 + 1.6 * weight)
            self.mark(x + ux * dist + r.uniform(-.25, .25), y + uy * dist * .8 + r.uniform(-.2, .2), 'splat', 90.0,
                      (math.atan2(uy, ux) + r.uniform(-.4, .4), r.uniform(.25, .4 + .5 * weight), r.random()))
        if killed:
            self.mark(x, y + .1, 'pool', 60.0 if what == 'dummy' else 120.0,
                      (.45 + .35 * weight) * (.45 if what == 'dummy' else 1.0))
        if self.gore != 'full' or not (killed or weight >= .45) or what == 'dummy':
            return
        # Chunks: meaty lumps, bone bits, a tooth; antler bits for a stag; stuffing for a dummy.
        pieces = int((2 if killed else 1) + 7 * weight * (1.4 if killed else .6))
        for _ in range(pieces):
            a = math.atan2(uy, ux) + r.gauss(0, .9)
            sp = r.uniform(1.5, 3.0 + 3.5 * weight)
            col = r.choice(((168, 40, 48), (196, 70, 76), (140, 28, 36), (236, 224, 208)))
            self.particles.append(Particle(x, y, z, math.cos(a) * sp, math.sin(a) * sp * .7, r.uniform(2.0, 4.5),
                                           3.0, col, r.uniform(2.2, 3.6), 'gib'))
        if what == 'stag' and killed and weight >= .75:
            self.particles.append(Particle(x, y, z + .4, ux * 3, uy * 2, 4.0, 3.0, (214, 196, 160), 4.0, 'antler'))
        if killed and weight >= .75:
            # The eyes pop out. It's that kind of game.
            for k in (-1, 1):
                self.particles.append(Particle(x, y, z + .2, ux * 2.5 + k * r.uniform(.5, 1.5), uy * 2 + k * .4,
                                               r.uniform(3.0, 4.5), 3.0, (250, 250, 246), 2.6, 'eye'))

    def popup(self, x, y, text, color=(255, 255, 255)):
        self.popups.append([x, y, text, color, 1.4])

    # --- update ---------------------------------------------------------------------------------------
    def update(self, dt, wind):
        self.collapses = {i: (kind, edges, t + dt / .42)
                          for i, (kind, edges, t) in self.collapses.items() if t + dt / .42 < 1}
        keep = []
        for p in self.particles:
            p.life -= dt
            p.vz -= GRAVITY * dt
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.z += p.vz * dt
            if p.z <= 0:
                p.z = 0
                if p.kind in ('gib', 'eye', 'antler') and abs(p.vz) > 1.2:
                    p.vz = -p.vz * .4
                    p.vx *= .55
                    p.vy *= .55
                    if p.kind == 'gib':
                        self.mark(p.x, p.y, 'blood', 60.0, p.size * .8)
                    keep.append(p)
                    continue
                if p.kind in ('gib', 'eye', 'antler'):
                    self.mark(p.x, p.y, p.kind, 120.0, (p.size, p.color))
                    continue
                if p.kind == 'straw':
                    self.mark(p.x, p.y, 'straw', 40.0, self.rng.uniform(0, math.pi))
                    continue
                if p.kind in ('shell', 'rubble') and abs(p.vz) > .6:
                    p.vz = -p.vz * .35
                    p.vx *= .5
                    p.vy *= .5
                else:
                    if p.kind == 'shell':
                        self.mark(p.x, p.y, 'shell', 30.0, self.rng.uniform(0, math.pi))
                        continue
                    if p.kind == 'blood':
                        self.mark(p.x, p.y, 'blood', 60.0, p.size)
                        continue
                    p.vx = p.vy = p.vz = 0
            if p.life > 0:
                keep.append(p)
        self.particles = keep

        wx, wy = wind
        for s in self.smoke:
            s[0] += wx * dt * .6
            s[1] += wy * dt * .6
            s[2] += .25 * dt
            s[3] += s[4] * dt
            s[5] -= dt
        self.smoke = [s for s in self.smoke if s[5] > 0]
        for f in self.flashes:
            f[4] -= dt
        self.flashes = [f for f in self.flashes if f[4] > 0]
        for d in self.decals:
            d[3] -= dt
        self.decals = [d for d in self.decals if d[3] > 0]
        for p in self.popups:
            p[4] -= dt
        self.popups = [p for p in self.popups if p[4] > 0]
        for wd in self.words:
            wd[5] -= dt
            wd[1] -= dt * .5
        self.words = [wd for wd in self.words if wd[5] > 0]
        for pw in self.pows:
            pw[3] -= dt
        self.pows = [pw for pw in self.pows if pw[3] > 0]
        self.punch = max(0.0, self.punch - dt * 3.5)
