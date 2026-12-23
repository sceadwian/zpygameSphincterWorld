"""The training dummy: a stuffed, colonist-shaped sack on legs, for trying weapons on a person-sized target
before there are real enemies. It is drawn with the colonist art (people.draw_colonist) in burlap, with a
stitched mouth. It takes hits like anything else (hit-stop, knockback, tumble, squash). It is stuffed with
straw and, for science, ketchup. When it is "killed" it flops over, lies there with X eyes for a few
seconds, then springs back up.
"""
import math
import random

from . import combat
from .config import SIM_DT

MAX_HEALTH = 160.0
BURLAP = (206, 178, 126)


class Dummy:
    is_dummy = True
    gore_kind = 'dummy'
    label = 'training dummy'

    def __init__(self, w, x, y):
        self.id = w.new_id()
        self.x, self.y = x + .5, y + .5
        self.home = (self.x, self.y)
        self.hop = 0.0
        self.health = MAX_HEALTH
        self.alive = True
        self.hunt_mark = False
        self.down_time = 0.0
        self.bleed = 0.0
        self.drip = 0.0
        self.dead_angle = 90.0           # it lands on its side
        self.rng = random.Random(self.id * 31)
        combat.init_body(self)
        # What people.draw_colonist reads:
        self.scale, self.short, self.facing = 1.0, 'DUM', 'S'
        self.moving, self.walk_phase, self.anim, self.anim_t = False, 0.0, None, 0.0
        self.tool = self.hand = self.carry = self.aim_point = self.attack_w = None
        self.recoil, self.sneaking, self.stain = 0.0, False, 0.0
        self.attr = {'coordination': 50}
        self.look = {'skin': BURLAP, 'hair': (150, 126, 80), 'shirt': (176, 150, 104), 'pants': (140, 116, 80),
                     'head': 'bald', 'hat': (176, 150, 104), 'shoe': (110, 90, 60), 'glove': BURLAP,
                     'beard': False, 'ears': False, 'leaves': False, 'scarf': False, 'blink': 9.0,
                     'top': 'shirt', 'top2': (150, 120, 80), 'glasses': False, 'dummy': True}

    def tile(self):
        return int(self.x), int(self.y)

    def body_z(self):
        return .5

    def startle(self, w, source):
        pass

    def take_hit(self, w, dmg, vital, source):
        if not self.alive:
            return False
        self.health -= dmg * (1.6 if vital else 1.0)
        if self.health <= 0:
            self.health = 0.0
            self.alive = False
            self.down_time = 6.0
            self.hunt_mark_kept = self.hunt_mark
            return True
        return False

    def update(self, w):
        dt = SIM_DT
        if combat.body_step(self, w):
            return
        if self.bleed > 0:
            self.bleed = max(0.0, self.bleed - dt * 1.5)
            self.drip += dt
            if self.drip > .3:
                self.drip = 0.0
                w.fx.mark(self.x + self.rng.uniform(-.15, .15), self.y + self.rng.uniform(-.05, .1), 'blood', 60.0,
                          self.rng.uniform(1.0, 1.8))
        if self.alive and self.stun <= 0 and abs(self.kvx) + abs(self.kvy) < .25:
            # Knocked off its spot: it hops back home, boing, boing.
            hx, hy = self.home
            dx, dy = hx - self.x, hy - self.y
            d = math.hypot(dx, dy)
            if d > .08:
                self.hop -= dt
                if self.hop <= 0 and self.z <= 0:
                    self.vz, self.hop = 2.6, .38
                if self.z > 0:
                    step = min(d, 2.2 * dt)
                    nx, ny = self.x + dx / d * step, self.y + dy / d * step
                    if w.passable(int(nx), int(ny)):
                        self.x, self.y = nx, ny
                    else:
                        self.home = (self.x, self.y)       # can't get back: this is home now
        if not self.alive:
            self.settle_to = self.dead_angle if self.spin >= 0 else -self.dead_angle
            if combat.busy(self):
                return
            self.down_time -= dt
            if self.down_time <= 0:
                # BOING: back on its feet, good as new.
                self.alive = True
                self.health = MAX_HEALTH
                self.settle_to = 0.0
                self.vz = 3.5
                self.spin_v = -self.spin * 2.5
                self.squash = .8
                w.emit('boing', self.x)
                w.fx.word(self.x, self.y - 1.2, 'BOING!', .9, (150, 220, 255))
