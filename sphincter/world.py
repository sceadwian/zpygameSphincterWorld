"""World state for the mechanics test ground: tiles, items on the ground, crops, marks, reservations,
creatures and effects. One step() advances everything by SIM_DT.
"""
import math
import random
from collections import deque

from . import mapgen, combat, resources, haul, yard, building
from .tiles import MINERALS
from .config import MAP_W, MAP_H, SIM_DT, CORN_GROW_SECONDS, BULLET_SPEED
from .effects import Effects
from .tiles import (SOIL, FLOOR, WATER, ROCKS, ROCK_WORK, ROCK_DROP, ITEMS, TILE_NAMES, tree_kind, TREE_WORK,
                    TREE_FALL, tree_logs)

ROCK_CHIP_COLORS = {5: (140, 138, 132), 6: (214, 204, 170), 7: (170, 96, 60), 8: (40, 38, 40), 9: (70, 160, 140)}


ROCK_CHIP_COLORS.update({k: v[1] for k,v in MINERALS.items()})


class Stack:
    __slots__ = ('kind', 'count', 'meta')

    def __init__(self, kind, count, meta=None):
        self.kind, self.count, self.meta = kind, count, meta

    @property
    def name(self):
        if self.kind == 'deer_carcass':
            return (self.meta or {}).get('species', 'deer').capitalize() + ' carcass'
        return ITEMS[self.kind]['name']


class Crop:
    __slots__ = ('growth', 'kind')

    def __init__(self, kind='corn'):
        self.kind = kind
        self.growth = 0.0

    @property
    def ripe(self):
        return self.growth >= 1.0


class Bullet:
    """A rifle round in flight. The hit was rolled when it was fired; it lands when it arrives."""

    def __init__(self, start, end, on_land):
        self.x0, self.y0, self.z0 = start
        self.x1, self.y1, self.z1 = end
        self.dist = math.hypot(self.x1 - self.x0, (self.y1 - self.z1) - (self.y0 - self.z0))
        self.t = 0.0
        self.on_land = on_land

    def point(self, frac):
        f = max(0.0, min(1.0, frac))
        return (self.x0 + (self.x1 - self.x0) * f, self.y0 + (self.y1 - self.y0) * f,
                self.z0 + (self.z1 - self.z0) * f)

    @property
    def frac(self):
        return self.t * BULLET_SPEED / max(.01, self.dist)


class World:
    def __init__(self, seed=1):
        self.seed = seed
        self.rng = random.Random(seed * 7 + 3)
        self.w, self.h = MAP_W, MAP_H
        g = mapgen.generate(seed, self.w, self.h)
        self.tiles = g['tiles']
        self.trees = g['trees']
        self.start = g['start']
        self.meadows = g['meadows']
        self.stockpile = {y * self.w + x for x, y in g['stockpile']}
        self.rotation = 0
        self.turns = {}
        self.pending = {}
        self.formula = {}
        self.bins = {}
        self.bin_meta = {}
        self.tank_tiles = {}
        self.orders = {}           # workshop tile -> how much is still to be made
        self.order_who = {}        # workshop tile -> the one person asked to make it
        self.retry = {}
        self.fueled = set()
        self.power = 0
        self.fixtures = {}
        self.benches = {}  # occupied workshop tile -> leftmost tile
        self.firing = {}
        self.filters = {}
        self.plan = None
        self.fields = set()
        self.field_types = {}
        self.active_crop = 'corn'
        self.sources = {}
        self.refills = {}
        self.requests = {}         # source tile -> {'left', 'total', 'who'}: amounts the player asked for
        self.locator = 0
        self.tilled = set()        # field tiles a hoe has turned over (seed only goes into these)
        self.revealed = bytearray(self.w * self.h)
        for i in range(self.w * self.h):
            if self.tiles[i] not in ROCKS:
                self.reveal_around(*self.xy(i))
        self.damage = {}
        self.items = {}
        self.crops = {}
        self.stubble = {}
        self.mine_marks = set()
        self.chop_marks = set()
        self.tree_damage = {}
        self.stumps = {}           # tile -> size of the tree that stood there
        self.falling = []          # felled trees on their way down: dicts with i, size, kind, variant, t, dir
        self.reserved = {}
        self.unreachable = {}
        self.colonists = []
        self.deer = []
        self.dummies = []
        self.bullets = []
        self.fx = Effects(seed)
        self.sounds = []
        self.log = deque(maxlen=7)
        self.time = 0.0
        self.wind = (.45, -.12)
        self.changed = set()       # tiles whose look changed (the renderer drops cached edges)
        self.next_id = 1
        building.init(self)
        resources.populate(self)
        haul.fleet(self)

    def __getstate__(self):
        return {**vars(self), 'reserved': {}, 'bullets': [], 'sounds': []}     # gone within the second anyway

    def source(self, i):
        return 'water' if self.tiles[i] == WATER else self.sources.get(i)

    def field_crop(self, i):
        return self.field_types.get(i, 'corn')

    # --- grid -----------------------------------------------------------------------------------------
    def idx(self, x, y):
        return y * self.w + x

    def xy(self, i):
        return i % self.w, i // self.w

    def inside(self, x, y):
        return 0 <= x < self.w and 0 <= y < self.h

    def kind(self, x, y):
        return self.tiles[y * self.w + x]

    def is_rock(self, x, y):
        return self.inside(x, y) and self.tiles[y * self.w + x] in ROCKS

    def passable(self, x, y):
        if not (0 <= x < self.w and 0 <= y < self.h):
            return False
        i = y * self.w + x
        t = self.tiles[i]
        return t not in ROCKS and t != WATER and i not in self.trees and i not in self.blocked and i not in self.benches

    def animal_passable(self,x,y):
        return self.passable(x,y) and self.idx(x,y) not in self.openings

    def reveal_around(self, x, y):
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if self.inside(x + dx, y + dy):
                    self.revealed[(y + dy) * self.w + x + dx] = 1

    def stand_tiles(self, x, y):
        return [(x + dx, y + dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1)
                if (dx or dy) and self.passable(x + dx, y + dy)]

    def tile_name(self, x, y):
        i = self.idx(x, y)
        if self.tiles[i] in ROCKS and not self.revealed[i]:
            return 'Unexplored rock'
        if i in self.trees:
            return {'evergreen': 'Evergreen tree', 'gnarled': 'Gnarled tree', 'bare': 'Dead tree'}[tree_kind(i)[0]]
        if i in self.stumps:
            return 'Stump'
        return TILE_NAMES[self.tiles[i]]

    # --- ids, sounds, log, reservations ---------------------------------------------------------------
    def new_id(self):
        self.next_id += 1
        return self.next_id

    def emit(self, sound, x):
        self.sounds.append((sound, x / self.w))

    def say(self, text):
        self.log.append(text)

    def reserve(self, key, who):
        owner = self.reserved.get(key)
        if owner is not None and owner is not who:
            return False
        self.reserved[key] = who
        who.keys.add(key)
        return True

    def free(self, key, who=None):
        owner = self.reserved.get(key)
        return owner is None or owner is who

    def release(self, key, who):
        if self.reserved.get(key) is who:
            del self.reserved[key]
        who.keys.discard(key)

    def release_all(self, who):
        for key in list(who.keys):
            if self.reserved.get(key) is who:
                del self.reserved[key]
        who.keys.clear()

    def mark_unreachable(self, key, seconds=6.0):
        self.unreachable[key] = self.time + seconds

    def reachable_hint(self, key):
        return self.unreachable.get(key, -1) < self.time

    # --- rock -----------------------------------------------------------------------------------------
    def damage_rock(self, i, work):
        """Adds digging work; True when the tile is dug out."""
        kind = self.tiles[i]
        if kind not in ROCKS:
            return True
        self.damage[i] = self.damage.get(i, 0.0) + work
        if self.damage[i] >= ROCK_WORK[kind]:
            self.dig_out(i)
            return True
        return False

    def dig_out(self, i):
        kind = self.tiles[i]
        x, y = self.xy(i)
        edges = tuple(self.inside(a, b) and not self.is_rock(a, b)
                      for a, b in ((x,y-1), (x+1,y), (x,y+1), (x-1,y)))
        self.fx.collapses[i] = (kind, edges, 0.0)
        self.tiles[i] = FLOOR
        self.damage.pop(i, None)
        self.mine_marks.discard(i)
        self.reveal_around(x, y)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if self.inside(x + dx, y + dy):
                    self.changed.add(self.idx(x + dx, y + dy))
        item, count = ROCK_DROP[kind]
        self.put(i, item, count)
        self.fx.dust(x + .5, y + .5, 7, 150)
        color = ROCK_CHIP_COLORS[kind]
        self.fx.burst(x + .5, y + .5, .34, color, 7, 2.3, 3.1, 2.4, .8, 'rubble')
        for dx, dy in ((-.23,-.2),(.22,-.16),(-.18,.23),(.24,.2)):
            self.fx.burst(x+.5+dx, y+.5+dy, .23, color, 1, .55, 1.6, 4.4, 1.15, 'rubble', dx*2, dy*2)
        self.emit('crumble', x)

    def chop_tree(self, i, work, toward_x):
        """Adds chopping work; True when the tree comes down (it falls away from the chopper)."""
        size = self.trees.get(i)
        if size is None:
            return True
        self.tree_damage[i] = self.tree_damage.get(i, 0.0) + work
        if self.tree_damage[i] < TREE_WORK * size:
            return False
        kind, variant = tree_kind(i)
        del self.trees[i]
        self.sources.pop(i, None)
        self.refills.pop(i, None)
        self.requests.pop(i, None)
        self.tree_damage.pop(i, None)
        self.chop_marks.discard(i)
        self.stumps[i] = size
        x, y = self.xy(i)
        self.falling.append({'i': i, 'size': size, 'kind': kind, 'variant': variant, 't': 0.0,
                             'dir': 1 if toward_x <= x + .5 else -1})
        self.emit('creak', x)
        return True

    def _tree_lands(self, f):
        x, y = self.xy(f['i'])
        lx = x + f['dir'] * 2
        if not self.passable(lx, y):
            lx = x + f['dir']
        if not self.passable(lx, y):
            lx = x
        self.drop_near('wood', tree_logs(f['kind'], f['size']), lx, y)
        cx = x + .5 + f['dir'] * 1.6
        self.fx.dust(cx, y + .6, 9, 120)
        leaf = (70, 96, 52) if f['kind'] == 'evergreen' else (120, 110, 56)
        if f['kind'] != 'bare':
            self.fx.burst(cx, y + .5, .6, leaf, 14, 2.2, 2.5, 1.2, 1.4, 'husk')
        self.fx.burst(cx, y + .5, .3, (150, 110, 70), 6, 2.0, 2.5, 2.5, .7)
        self.emit('timber', x)

    def chip_color(self, i):
        return ROCK_CHIP_COLORS.get(self.tiles[i], (140, 138, 132))

    # --- items ----------------------------------------------------------------------------------------
    def can_hold(self, i, kind):
        """Room for this kind on tile i (0 if none)."""
        x, y = self.xy(i)
        if not self.passable(x, y) or i in self.crops or i in self.sources or (1,i) in self.sites:
            return 0
        st = self.items.get(i)
        if st is None:
            return yard.capacity(self,i,kind)
        if st.kind != kind:
            return 0
        return max(0,yard.capacity(self,i,kind) - st.count)

    def put(self, i, kind, count, meta=None):
        """Puts up to count on tile i; returns what did not fit."""
        room = self.can_hold(i, kind)
        n = min(room, count)
        if n <= 0:
            return count
        st = self.items.get(i)
        if st is None:
            self.items[i] = Stack(kind, n, meta)
        else:
            st.count += n
        return count - n

    def drop_near(self, kind, count, x, y, meta=None):
        """Puts items on the nearest tiles with room (a spiral out to radius 8)."""
        for r in range(0, 9):
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    if max(abs(dx), abs(dy)) != r or not self.inside(x + dx, y + dy):
                        continue
                    count = self.put(self.idx(x + dx, y + dy), kind, count, meta)
                    if count <= 0:
                        return 0
        return count

    def take(self, i, n):
        st = self.items.get(i)
        if st is None:
            return None
        n = min(n, st.count)
        st.count -= n
        if st.count <= 0:
            del self.items[i]
        return Stack(st.kind, n, st.meta)

    def store_target(self, kind, who, exclude=None):
        """Nearest stockpile tile with room for kind: stacks of the same kind first, then empty tiles."""
        best, best_score = None, 1e18
        for i in self.stockpile:
            if i == exclude or self.can_hold(i, kind) <= 0:
                continue
            if not self.free(('store', i), who):
                continue
            x, y = self.xy(i)
            d = math.hypot(x + .5 - who.x, y + .5 - who.y)
            score = d - (6 if i in self.items else 0) - (18 if i in self.filters else 0)
            if score < best_score:
                best, best_score = i, score
        return best

    def nearest_item(self, who, kind=None, loose_only=False):
        best, best_d = None, 1e18
        for i, st in self.items.items():
            if kind and st.kind != kind:
                continue
            if loose_only and i in self.stockpile:
                continue
            if not self.free(('item', i), who) or not self.reachable_hint(('item', i)):
                continue
            x, y = self.xy(i)
            d = math.hypot(x + .5 - who.x, y + .5 - who.y)
            if d < best_d:
                best, best_d = i, d
        return best

    # --- farming --------------------------------------------------------------------------------------
    def needs_sowing(self, i):
        return (i in self.fields and i in self.tilled and i not in self.crops and i not in self.stubble
                and i not in self.items)

    def needs_tilling(self, i):
        return i in self.fields and i not in self.tilled and i not in self.items and i not in self.crops

    def fire_rifle(self, shooter, deer):
        """Fires one round at a deer. The hit is rolled now; the bullet is drawn flying and lands later."""
        a = shooter.aim_angle()
        mx, my, mz = shooter.muzzle()
        tx, ty, tz = deer.x, deer.y, deer.body_z()
        dist = math.hypot(tx - shooter.x, ty - shooter.y)
        eye = (shooter.attr['perception'] + shooter.attr['coordination']) / 2
        acc = .5 + .3 * eye / 99 + .015 * shooter.skills['shooting'] - .03 * max(0.0, dist - 5)
        if deer.state == 'flee' and deer.moving:
            acc -= .2
        acc = max(.08, min(.95, acc))
        hit = self.rng.random() < acc
        if hit:
            end = (tx + self.rng.uniform(-.15, .15), ty + self.rng.uniform(-.06, .06), tz + self.rng.uniform(-.1, .1))
            target = deer
        else:
            # Off to one side of the deer, then on until the round meets the ground or rock.
            side = self.rng.choice((-1, 1)) * self.rng.uniform(.5, 1.1)
            ux, uy = (tx - shooter.x) / max(.01, dist), (ty - shooter.y) / max(.01, dist)
            ex, ey = tx - uy * side, ty + ux * side
            extra = self.rng.uniform(1.5, 4.0)
            ex, ey = ex + ux * extra, ey + uy * extra
            steps = int(extra * 4)
            for k in range(steps):
                px, py = ex - ux * extra * (1 - k / steps), ey - uy * extra * (1 - k / steps)
                if self.is_rock(int(px), int(py)):
                    ex, ey = px, py
                    break
            end = (ex, ey, 0.0)
            target = None
        self.bullets.append(Bullet((mx, my, mz), end, lambda w, d=target, s=shooter, e=end: w._land(s, d, e)))
        self.fx.muzzle_flash(mx, my, mz, a)
        self.fx.gun_smoke(mx, my, mz, a)
        self.emit('rifle', shooter.x)
        shooter.shots += 1
        shooter.gain('shooting', .4)
        for other in self.deer:
            if other.alive and other is not deer and math.hypot(other.x - shooter.x, other.y - shooter.y) < 25:
                other.startle(self, (shooter.x, shooter.y))
        if not hit:
            deer.startle(self, (shooter.x, shooter.y))

    def _land(self, shooter, deer, end):
        ex, ey, ez = end
        if deer is not None and deer.alive:
            vital = self.rng.random() < .2 + shooter.attr['perception'] / 600
            dmg = self.rng.uniform(35, 65)
            dx, dy = deer.x - shooter.x, deer.y - shooter.y
            d = max(.01, math.hypot(dx, dy))
            killed = deer.take_hit(self, dmg, vital, (shooter.x, shooter.y))
            combat.impact(self, None, deer, 'rifle', dx / d, dy / d, killed)
            self.say(f'{shooter.short} {"killed" if killed else "hit"} a {deer.label}' +
                     (' (clean shot)' if killed and vital else ''))
        else:
            ix, iy = int(ex), int(ey)
            if self.is_rock(ix, iy):
                self.fx.burst(ex, ey, .4, (255, 230, 150), 6, 3, 2, 1.5, .25, 'spark')
                self.fx.burst(ex, ey, .4, self.chip_color(self.idx(ix, iy)), 5, 2, 2, 2, .5)
                self.emit('ricochet', ex)
            elif self.inside(ix, iy) and self.tiles[self.idx(ix, iy)] == WATER:
                self.fx.burst(ex, ey, 0, (200, 225, 255), 10, 1.2, 3.5, 2, .6, 'splash')
            else:
                self.fx.burst(ex, ey, 0, (120, 95, 60), 8, 1.5, 2.5, 2, .6, 'dirt')
                self.fx.dust(ex, ey, 3, 160)
            self.fx.popup(ex, ey - .8, 'Miss', (220, 220, 220))

    # --- step -----------------------------------------------------------------------------------------
    def step(self):
        dt = SIM_DT
        self.time += dt
        for i, crop in self.crops.items():
            if crop.growth < 1.0:
                rate = 1.0 if self.tiles[i] == SOIL else .75        # brown soil is the fertile kind
                crop.growth = min(1.0, crop.growth + dt * rate / CORN_GROW_SECONDS)
        if self.stubble:
            for i in list(self.stubble):
                self.stubble[i] -= dt
                if self.stubble[i] <= 0:
                    del self.stubble[i]
        for f in list(self.falling):
            f['t'] += dt
            if f['t'] >= TREE_FALL and not f.get('landed'):
                f['landed'] = True
                self._tree_lands(f)
            if f['t'] >= TREE_FALL + .5:
                self.falling.remove(f)
        for c in self.colonists:
            c.update(self)
        building.tick(self)
        yard.tick(self)
        for cart in self.carts:
            cart.step(self)
        for d in list(self.deer):
            d.update(self)
        for d in self.dummies:
            d.update(self)
        for b in list(self.bullets):
            b.t += dt
            if b.frac >= 1.0:
                self.bullets.remove(b)
                b.on_land(self)
        self.fx.update(dt, self.wind)

