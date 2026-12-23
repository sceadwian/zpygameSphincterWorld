"""Deer: graze in a loose herd, look up when someone walks close, bolt from gunshots and people, bleed and
slow down when wounded, and fall over when killed. A fallen deer becomes a carcass item to haul.
"""
import math
import random

from . import combat
from .combat import WEAPONS
from .colonist import Mover
from .config import SIM_DT, DEER_SCALE
from .pathfind import find_path
from .tiles import ROOFED
from .resources import ANIMALS

GRAZE_SPEED = 1.2
FLEE_SPEED = 6.5
WOUNDED_SPEED = 3.0      # a hunter with the rifle out walks about 3.5


class Deer(Mover):
    wildlife = True

    def __init__(self, w, x, y, stag, seed, species='deer'):
        self.id = w.new_id()
        self.rng = random.Random(seed)
        self.x, self.y = x + .5, y + .5
        self.stag = stag
        self.label = 'stag' if stag else 'doe'
        self.size = self.rng.uniform(.92, 1.08) * (1.08 if stag else 1.0)
        self.coat = (150 + self.rng.randint(-14, 14), 98 + self.rng.randint(-10, 10), 58 + self.rng.randint(-8, 8))
        self.species = species
        self.next_plan = self.next_action = self.next_escape = 0
        if species != 'deer':
            self.label = species
            color, scale, *_ = ANIMALS[species]
            self.size *= scale
            self.coat = color
        self.next_product = w.time + 55
        self.facing_x = self.rng.choice((-1, 1))
        self.path = []
        self.walk_phase = 0.0
        self.moving = False
        self.state = 'graze'
        self.timer = self.rng.uniform(1, 4)
        self.head_down = 1.0
        self.health = 180.0 if species == 'bear' else 100.0
        self.bleed = 0.0
        self.blood_step = 0.0
        self.alive = True
        self.fall = 0.0
        self.carcass_at = None
        self.hunt_mark = False
        self.threat = None
        self.gore_kind = 'stag' if stag else 'deer'
        self.legs_up = False
        combat.init_body(self)

    def turn_to(self, dx, dy):
        if abs(dx) > .02:
            self.facing_x = 1 if dx > 0 else -1

    def body_z(self):
        return .5 * self.size * DEER_SCALE

    def speed(self):
        if self.state == 'flee':
            return WOUNDED_SPEED if self.bleed > 0 else FLEE_SPEED
        return GRAZE_SPEED / self.size

    # --- reactions ------------------------------------------------------------------------------------
    def startle(self, w, source):
        if not self.alive or self.species == 'bear':
            return
        self.threat = source
        if self.state != 'flee':
            self.flee(w, 5.0)

    def flee(self, w, seconds):
        self.state = 'flee'
        self.timer = seconds
        self.path = []
        sx, sy = self.threat if self.threat else (self.x - 1, self.y)
        dx, dy = self.x - sx, self.y - sy
        searches = 0
        for _ in range(10):
            ang = math.atan2(dy, dx) + self.rng.uniform(-.7, .7)
            dist = self.rng.uniform(8, 14)
            tx, ty = int(self.x + math.cos(ang) * dist), int(self.y + math.sin(ang) * dist)
            if w.passable(tx, ty):
                path = find_path(w, self.tile(), [(tx, ty)], limit=1200, wildlife=True)
                if path:
                    self.path = path
                    return
                searches += 1
                if searches == 3:
                    break
        self.next_escape = w.time + .5      # cornered: cower a moment instead of searching every frame

    def take_hit(self, w, dmg, vital, source):
        """Returns True if the hit killed."""
        self.threat = source
        if vital or self.health - dmg <= 0:
            self.health = 0
            self.die(w)
            return True
        self.health -= dmg
        self.bleed = max(self.bleed, 3.5)
        if self.species != 'bear':
            self.flee(w, 6.0)
        return False

    def die(self, w):
        self.alive = False
        self.state = 'dying'
        self.path = []
        self.fall = 0.0
        self.hunt_mark = False
        w.emit('thud', self.x)

    # --- update ---------------------------------------------------------------------------------------
    def update(self, w):
        self.moving = False
        dt = SIM_DT
        if combat.body_step(self, w):
            return                      # frozen in the hit-stop
        if not self.alive:
            self.fall = min(1.0, self.fall + dt / .7)
            if self.fall >= 1.0 and self.carcass_at is None and not combat.busy(self):
                tx, ty = self.tile()
                self.legs_up = abs((self.spin % 360) - 180) < 40
                meta = {'species': self.species, 'stag': self.stag, 'size': self.size, 'coat': self.coat, 'facing': self.facing_x,
                        'legs_up': self.legs_up}
                w.drop_near('deer_carcass', 1, tx, ty, meta)
                for i, st in w.items.items():
                    if st.kind == 'deer_carcass' and st.meta is meta:
                        self.carcass_at = i
                w.deer.remove(self)
                for c in w.colonists:
                    w.release(('deer', self.id), c)
            return
        if self.bleed > 0:
            self.health -= self.bleed * dt
            self.blood_step += dt
            if self.blood_step > .35:
                self.blood_step = 0.0
                w.fx.mark(self.x + self.rng.uniform(-.15, .15), self.y + self.rng.uniform(-.1, .1), 'blood', 60.0,
                          self.rng.uniform(1.2, 2.2))
            if self.health <= 0:
                self.die(w)
                w.say(f'The wounded {self.label} collapsed')
                return

        if combat.busy(self) or self.stun > 0:
            self.head_down = max(0.0, self.head_down - dt * 6)
            return                      # knocked about or seeing stars
        if self.state == 'flee':
            self.head_down = max(0.0, self.head_down - dt * 6)
            if self.path:
                self.move_along(w, self.speed())
            self.timer -= dt
            if not self.path:
                if self.timer > 0 and self.threat and math.hypot(self.x - self.threat[0], self.y - self.threat[1]) < 9:
                    if w.time >= self.next_escape:
                        self.flee(w, self.timer)
                elif self.timer <= 0:
                    self.state = 'alert'
                    self.timer = 2.0
            return

        near = self.nearest_person(w)
        if self.species in ('cow','goat','pig','chicken'):
            near = None
        if self.species=='chicken' and w.time >= self.next_product:
            w.drop_near('eggs',1,*self.tile())
            self.next_product = w.time + 140
        if self.species in ('bear','boar','bison'):
            radius = {'bear':7,'boar':3,'bison':1.7}[self.species]
            if near and near[0] < radius and near[1].health > 0:
                self.pursue(w, near[1])
                return
            near = None
        if self.species in ('fox','rat') and (not near or near[0] > 2.5) and self.raid(w):
            return
        if self.state in ('raiding', 'charging'):
            self.state = 'graze'
            self.path = []
        if near is not None:
            d, c = near
            if c.sneaking:
                # A creeping hunter is only noticed up close, more easily when the deer has its head up,
                # and now and then from further off while they move.
                r = (1.2 if self.head_down > .5 else 2.1) + (.45 if c.moving else 0) - c.attr['coordination'] / 300
                odds = SIM_DT * .3 * max(0.0, 5 - d) / 5 * (.35 if self.head_down > .5 else 1.0) if c.moving else 0.0
                if c.anim == 'attack' and c.attack_w in WEAPONS:
                    # A big wind-up is hard to miss: the heavier the weapon, the likelier the deer looks up.
                    wp = WEAPONS[c.attack_w]
                    if c.anim_t * (wp['windup'] + wp['strike'] + wp['recover']) < wp['windup']:
                        odds += SIM_DT * 1.0 * wp['weight'] * (.4 if self.head_down > .5 else 1.0)
                if d < r or self.rng.random() < odds:
                    self.threat = (c.x, c.y)
                    self.flee(w, 4.0)
                    w.fx.popup(self.x, self.y - 1.2, '!', (255, 240, 160))
                    return
            elif d < 3.5 or (d < 5 and c.tool == 'rifle'):
                self.threat = (c.x, c.y)
                self.flee(w, 3.0)
                return
            if d < 7 and c.moving and not c.sneaking and self.state != 'alert':
                self.state = 'alert'
                self.timer = 1.5
                self.path = []

        if self.state == 'alert':
            self.head_down = max(0.0, self.head_down - dt * 4)
            if near:
                self.turn_to(near[1].x - self.x, 0)
            self.timer -= dt
            if self.timer <= 0:
                self.state = 'graze'
                self.timer = self.rng.uniform(2, 4)
            return

        # Grazing: head down for a while, then a few slow steps near the herd.
        if self.path:
            self.head_down = max(0.0, self.head_down - dt * 3)
            self.move_along(w, self.speed())
            return
        self.head_down = min(1.0, self.head_down + dt * 2)
        self.timer -= dt
        if self.timer <= 0:
            self.timer = self.rng.uniform(2.5, 6.0)
            cx, cy = self.herd_centre(w)
            for _ in range(6):
                tx = int(cx + self.rng.uniform(-4, 4))
                ty = int(cy + self.rng.uniform(-3, 3))
                if w.passable(tx, ty) and math.hypot(tx - self.x, ty - self.y) < 8:
                    self.path = find_path(w, self.tile(), [(tx, ty)], limit=3000, wildlife=True) or []
                    break

    def pursue(self, w, c):
        self.state = 'charging'
        self.head_down = 0
        self.turn_to(c.x-self.x, 0)
        if w.time >= self.next_plan:
            self.next_plan = w.time + .35
            self.path = find_path(w, self.tile(), [c.tile()], limit=450, wildlife=True) or []
        if self.path:
            self.move_along(w, 3.1)
        if math.hypot(c.x-self.x,c.y-self.y) < 1.05 and w.time >= self.next_action:
            self.next_action = w.time + 2
            c.hurt(w, 14, self.label.title())
            w.fx.burst(c.x,c.y,.5,(157,23,27),5,kind='blood')

    def raid(self, w):
        if w.time < self.next_action:
            return False
        if w.time >= self.next_plan:
            self.next_plan = w.time + 1
            food = [w.xy(i) for i,st in w.items.items()
                    if st.kind in ('corn','potato','grain','meat','honey','fat')
                    and (self.species=='rat' or (w.tiles[i] not in ROOFED and i not in w.layers[2]))
                    and w.fixtures.get(i) not in ('Chest','Barrel','Crate') and w.free(('item',i))
                    and math.dist(self.tile(), w.xy(i)) <= 14]
            if not food:
                return False
            path = find_path(w,self.tile(),food,limit=800, wildlife=True)
            if path is None:
                return False
            self.path = path
            self.state = 'raiding'
            self.head_down = 0
            if not path:
                i = w.idx(*self.tile())
                food = w.take(i,1)
                self.next_action = w.time + 24
                w.say(f'A {self.species} stole {food.name.lower()}!')
                w.fx.popup(self.x,self.y-1,'Yum!',(255,220,142))
                self.flee(w, 3)
                return True
        if self.state == 'raiding':
            if self.path:
                self.move_along(w,2.6)
            return True
        return False

    def nearest_person(self, w):
        best = None
        for c in w.colonists:
            d = math.hypot(c.x - self.x, c.y - self.y)
            if best is None or d < best[0]:
                best = (d, c)
        return best

    def herd_centre(self, w):
        alive = [d for d in w.deer if d.alive and d.species == self.species and math.dist(self.tile(),d.tile()) < 12]
        if not alive:
            return self.x, self.y
        return sum(d.x for d in alive) / len(alive), sum(d.y for d in alive) / len(alive)
