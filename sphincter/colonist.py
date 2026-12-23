"""Colonists: a body that walks a tile path, carries one stack, holds a tool and runs one job at a time.

Roster ratings used here (relative aptitudes, 1-99):
  strength  -> how many kilograms fit in the arms
  stamina   -> how long someone works before they are worn out
  recovery  -> how fast their stamina comes back
  learning  -> how fast practice turns into skill
  perception, coordination -> rifle aim (test ground only, until the combat design settles)
technical_aptitude and focus are read and shown; workshops and research come later.
Hard work raises strength, stamina and recovery above the roster's value (train); the roster file is never changed.
"""
import hashlib
import math

from . import jobs, combat
from .config import SIM_DT, TRAINING, task_seconds, WALK_SPEED, SHOULDER_Y, MUZZLE_LEN, BODY_SCALE
from .roster import FIVE, RIFLE, BODY, rating, number
from .tiles import ITEMS, ROCK_WORK, STONE, TREE_WORK

WORKS = ('Tool work', 'Farm', 'Haul', 'Build')   # tool work = whatever the main-hand tool is for

SKINS = ((241, 204, 170), (224, 177, 140), (198, 144, 104), (160, 110, 76), (118, 80, 56), (250, 220, 196))
HAIRS = ((40, 30, 24), (92, 60, 34), (150, 104, 52), (210, 176, 104), (120, 40, 26), (60, 58, 62),
         (190, 190, 186))
SHIRTS = ((178, 64, 52), (62, 104, 168), (204, 150, 48), (82, 140, 84), (134, 78, 150), (64, 140, 150),
          (190, 110, 60))
PANTS = ((66, 70, 84), (92, 74, 56), (54, 60, 50), (70, 62, 78))
HATS = ((196, 60, 48), (52, 96, 170), (60, 130, 72), (214, 164, 50), (110, 70, 150), (46, 50, 60), (226, 226, 220))
SHOES = ((40, 34, 32), (78, 54, 36), (34, 36, 46))
GLOVES = ((224, 210, 180), (120, 84, 52), (60, 60, 66))
TOPS = ('shirt', 'overalls', 'vest', 'jacket', 'apron', 'tunic', 'coat', 'stripes')
OVER = ((96, 70, 48), (64, 74, 96), (120, 46, 42), (60, 86, 60), (150, 140, 120), (52, 50, 58))
HEADS = ('short', 'spiky', 'cap', 'beanie', 'hood', 'bald', 'short', 'cap', 'beanie')
# Culture colours used across the zpy projects: shirts lean toward the species colour.
CULTURE_SHIRT = {'human': (214, 150, 52), 'mossfolk': (84, 150, 70), 'elf': (214, 120, 160),
                 'dwarf': (128, 84, 164)}
MOSS_SKIN = (150, 178, 120)


class Mover:
    """Shared walking for colonists and deer: follow self.path tile by tile."""
    x = y = 0.0
    path = ()
    wildlife = False

    def tile(self):
        return int(self.x), int(self.y)

    def move_along(self, w, speed):
        """One step of walking. Returns False if the next tile became blocked, else True."""
        if not self.path:
            return True
        tx, ty = self.path[0]
        x,y = self.tile()
        clear = w.animal_passable if self.wildlife else w.passable
        if not clear(tx,ty) or (x!=tx and y!=ty and not (clear(x,ty) and clear(tx,y))):
            self.path = []
            return False
        gx, gy = tx + .5, ty + .5
        dx, dy = gx - self.x, gy - self.y
        d = math.hypot(dx, dy)
        step = speed * SIM_DT * w.roads.get(w.idx(x,y),1.)
        if d <= step:
            self.x, self.y = gx, gy
            self.path.pop(0)
        else:
            self.x += dx / d * step
            self.y += dy / d * step
        self.walk_phase += step
        self.moving = True
        self.turn_to(dx, dy)
        return True


# How much a tool's weight trains strength, and how the log describes a gained point.
HEFT = {'pickaxe': 1.0, 'axe': .9, 'hoe': .6, 'hammer': .5, 'sledgehammer': 1.5, 'knife': .2}
GROWTH_WORDS = {'stamina': 'fitter', 'strength': 'stronger', 'recovery': 'quicker to recover'}


class Colonist(Mover):
    def __init__(self, row, x, y):
        self.row = row
        self.id = row['character_id'].strip()
        self.short = (row.get('short_name') or self.id[-3:]).strip()
        self.name = (row.get('display_name') or self.short).strip()
        self.species = (row.get('species') or 'human').strip().lower()
        self.attr = {k: rating(row, k) for k in FIVE + RIFLE + BODY}
        self.talent = dict(self.attr)                 # what the roster gave them; attr grows above this
        self.trained = {k: 0.0 for k in TRAINING}     # points earned through hard work
        self.scale = max(.86, min(1.12, number(row, 'height_cm', 172) / 172))
        self.bulk = max(.85, min(1.25, number(row, 'weight_kg', 70) / 70))
        self.look = self._look()
        self.x, self.y = x + .5, y + .5
        self.facing = 'S'
        self.path = []
        self.walk_phase = 0.0
        self.moving = False
        self.carry = None
        self.cart = None
        self.furniture = None
        self.manual = False
        self.hand = None              # the main-hand tool the colonist owns: 'pickaxe', 'axe', 'rifle', 'knife'
        self.tool = None              # the tool being used right now (it is slung or on the belt otherwise)
        self.anim, self.anim_t = None, 0.0
        self.aim_point = None         # (x, y, z) the rifle points at
        self.recoil = 0.0
        self.sneaking = False         # creeping up on a deer with the knife
        self.stain = 0.0              # blood on the clothes, 0..1 (fades slowly for now; washing comes later)
        self.attack_w = None          # the weapon of the swing being played (for the pose)
        combat.init_body(self)
        self.job = None
        self.label = 'Idle'
        self.health = 100
        self.last_injury = -100
        self.order = None
        self.doing = None             # the order being carried out (a loaded colony starts it again)
        self.trade = None             # the tool to go back to after an errand
        self.think = 0.0
        self.keys = set()
        self.skills = dict.fromkeys(('mining','chopping','plants','shooting','butchering','building'), 0)
        self.practice = dict.fromkeys(self.skills, 0.)
        self.promotions = []
        self.exertion = 0.0
        self.enabled = set(WORKS)
        self.shots = 0
        self.idle_time = 0.0

    def _look(self):
        h = hashlib.md5(self.id.encode('utf-8')).digest()
        sex = (self.row.get('sex') or '').strip().upper()
        skin = MOSS_SKIN if self.species == 'mossfolk' else SKINS[h[0] % len(SKINS)]
        shirt = SHIRTS[h[2] % len(SHIRTS)]
        culture = CULTURE_SHIRT.get(self.species)
        if culture and h[5] % 3:
            shirt = culture
        long_hair = (h[4] % 5 == 0) if sex == 'M' else (h[4] % 4 != 0)
        head = 'long' if long_hair else HEADS[h[7] % len(HEADS)]
        hat = HATS[h[8] % len(HATS)]
        if hat == shirt:
            hat = HATS[(h[8] + 1) % len(HATS)]
        bare_hands = h[9] % 3 == 0
        return {'skin': skin, 'hair': HAIRS[h[1] % len(HAIRS)], 'shirt': shirt, 'pants': PANTS[h[3] % len(PANTS)],
                'head': head, 'hat': hat, 'shoe': SHOES[h[10] % len(SHOES)],
                'glove': skin if bare_hands else GLOVES[h[11] % len(GLOVES)],
                'beard': self.species == 'dwarf' or (sex == 'M' and h[6] % 4 == 0),
                'ears': self.species == 'elf', 'leaves': self.species == 'mossfolk', 'scarf': h[12] % 4 == 0,
                'blink': h[13] / 64.0, 'top': TOPS[h[14] % len(TOPS)], 'top2': OVER[h[15] % len(OVER)],
                'glasses': h[3] % 7 == 0}

    # --- ratings turned into numbers ------------------------------------------------------------------
    def capacity_kg(self):
        return 18 + self.attr['strength'] * .55

    def capacity(self, kind):
        if self.cart:
            return max(1,int(self.cart.capacity / ITEMS[kind]['kg']))
        return max(1, min(ITEMS[kind]['stack'], int(self.capacity_kg() / ITEMS[kind]['kg'])))

    def stamina_limit(self):
        return 30 + self.attr['stamina'] * .9          # seconds of swinging before they are worn out

    def recharge_seconds(self):
        """How long a worn-out colonist stands and recovers: 19 s at recovery 1, 6 s at 99."""
        return 19 - self.attr['recovery'] * .13

    def tiredness(self):
        """0 fresh .. 1 worn out."""
        return min(1.0, self.exertion / self.stamina_limit())

    def train(self, w, key, amount):
        """Earns part of an attribute point; 99 is the ceiling."""
        self.trained[key] += amount * .5 ** (self.trained[key] / 10)
        value = min(99, self.talent[key] + int(self.trained[key]))
        if value > self.attr[key]:
            self.attr[key] = value
            w.fx.popup(self.x, self.y - 1.7, f'{key.capitalize()} +1', (150, 230, 150))
            w.say(f'{self.short} got {GROWTH_WORDS[key]} from hard work ({key} {value})')

    def _train_body(self, w):
        if self.anim in ('swing', 'attack'):
            self.train(w, 'stamina', SIM_DT * (.6 + .8 * self.tiredness()) / TRAINING['stamina'])
            self.train(w, 'strength', SIM_DT * HEFT.get(self.tool, .5) / TRAINING['strength'])
        elif self.moving and self.carry:
            load = ITEMS[self.carry.kind]['kg'] * self.carry.count / self.capacity_kg()
            self.train(w, 'strength', SIM_DT * min(1.0, load) / TRAINING['strength'])

    def mining_rate(self):
        return ROCK_WORK[STONE] / task_seconds('mine') * self.skill_speed('mining')   # work units per second

    def chop_rate(self):
        return TREE_WORK / task_seconds('chop') * self.skill_speed('chopping')

    def skill_speed(self, skill):
        """1.0 for a beginner up to 2.0 at skill 20."""
        return 1 + .05 * self.skills[skill]

    def gain(self, skill, amount):
        if self.skills[skill] >= 20:
            return
        progress = self.practice[skill] + amount * (.4 + self.attr['learning'] / 80)
        while progress >= 1 - 1e-10 and self.skills[skill] < 20:
            progress -= 1
            self.skills[skill] += 1
            self.promotions.append(f'{skill.title()} level {self.skills[skill]}')
        self.practice[skill] = 1. if self.skills[skill] == 20 else max(0.,progress)

    def speed(self):
        if self.cart and self.path:
            return self.cart.pace(self)
        s = WALK_SPEED
        if self.carry:
            load = ITEMS[self.carry.kind]['kg'] * self.carry.count / self.capacity_kg()
            s *= 1 - .3 * min(1.0, load)
        if self.tool == 'rifle':
            s *= .92
        return s

    # --- facing and aim -------------------------------------------------------------------------------
    def turn_to(self, dx, dy):
        if abs(dx) < 1e-6 and abs(dy) < 1e-6:
            return
        if abs(dx) >= abs(dy) * .9:
            self.facing = 'E' if dx > 0 else 'W'
        else:
            self.facing = 'S' if dy > 0 else 'N'

    def face_point(self, px, py):
        self.turn_to(px - self.x, py - self.y)

    def shoulder(self):
        """Shoulder point in world tiles (x, y, z)."""
        return self.x, self.y, -SHOULDER_Y / 32 * self.scale * BODY_SCALE

    def aim_angle_to(self, target):
        return math.atan2(target.y - self.y, target.x - self.x)

    def aim_angle(self):
        """Screen-space angle from the shoulder to the aim point (0 = east, positive = down the screen)."""
        sx, sy, sz = self.shoulder()
        if not self.aim_point:
            return 0.0 if self.facing != 'W' else math.pi
        ax, ay, az = self.aim_point
        return math.atan2((ay - az) - (sy - sz), ax - sx)

    def rifle_foreshorten(self):
        """A rifle pointed up or down the screen points into or out of it, so it looks shorter."""
        return .55 + .45 * abs(math.cos(self.aim_angle()))

    def muzzle(self):
        sx, sy, sz = self.shoulder()
        a = self.aim_angle()
        length = MUZZLE_LEN / 32 * self.scale * BODY_SCALE * self.rifle_foreshorten()
        return sx + math.cos(a) * length, sy + math.sin(a) * length, sz

    # --- running ----------------------------------------------------------------------------------------
    def hurt(self, w, amount, cause):
        self.health = max(0, self.health - amount)
        self.last_injury = w.time
        w.fx.popup(self.x, self.y-1.4, f'{cause} -{amount:.2g} HP', (255,105,82))
        if not self.health:
            w.say(f'{self.short} collapsed from {cause}. Recovering for 15 seconds.')

    def update(self, w):
        self.moving = False
        if self.promotions:
            message = self.promotions.pop(0)
            w.fx.popup(self.x,self.y-1.65,message,(255,215,92))
            w.say(f'{self.short} reached {message}')
        if self.health <= 0:
            self.manual = False
            if self.job or self.cart:
                self.cancel(w)
            self.label = 'Recovering'
            self.anim = 'rest'
            if w.time - self.last_injury < 15:
                return
            self.health = 50
            self.anim = None
        if w.time - self.last_injury > 10:
            self.health = min(100, self.health + SIM_DT)
        if self.stain > 0:
            self.stain = max(0.0, self.stain - SIM_DT / 300)
        if combat.body_step(self, w):
            return                        # frozen in a hit-stop: the swing hangs at the moment of impact
        if self.recoil > 0:
            self.recoil = max(0.0, self.recoil - SIM_DT * 5)
        self._train_body(w)
        if self.anim not in ('swing', 'attack', 'pant', 'wipe'):
            # Lighter work and walking let a little stamina back (a full stop recharges about 7 times faster).
            self.exertion = max(0.0, self.exertion - SIM_DT * .15 * self.stamina_limit() / self.recharge_seconds())
        if self.job is None:
            self.think -= SIM_DT
            if self.think <= 0:
                self.think = .3
                self.job = jobs.pick(self, w)
        if self.job is not None:
            try:
                next(self.job)
            except StopIteration:
                self.end_job(w)

    def end_job(self, w):
        if self.cart and not self.manual:
            self.cart.park(w.time)          # the load stays in the cart
        self.job = self.doing = self.trade = None
        w.release_all(self)
        self.anim = None
        self.tool = None
        self.aim_point = None
        self.sneaking = False
        self.path = []
        self.label = self.cart.name + ' ready' if self.cart else 'Idle'

    def __getstate__(self):
        return {**vars(self), 'job': None, 'keys': set()}      # a running job cannot be saved

    def cancel(self, w):
        if self.job is not None:
            self.job.close()
        self.end_job(w)

    def give_order(self, w, kind, target):
        if kind not in ('move','gather','haul','dig','bring'):
            self.manual = False
        self.cancel(w)
        self.order = (kind, target)
        self.think = 0.0
