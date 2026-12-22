"""Sets up the test ground: the map, three roster colonists by the stockpile, a bag of corn seed, and a
herd of deer on each meadow, and one pickaxe, axe, rifle and knife in the stockpile (the nearest is about 25-40 tiles from the start)."""
import random

from . import roster
from .colonist import Colonist
from .config import CREW_SIZE, CREW_SPECIES
from .deer import Deer
from .dummy import Dummy
from .tiles import TOOLS
from .world import World


def free_tiles_near(w, x, y, n, radius=6):
    rng = random.Random(x * 131 + y)
    out = []
    for _ in range(400):
        tx, ty = x + rng.randint(-radius, radius), y + rng.randint(-radius, radius)
        if w.passable(tx, ty) and (tx, ty) not in out:
            out.append((tx, ty))
            if len(out) >= n:
                break
    return out


def build(seed=1, crew_rows=None):
    w = World(seed)
    rows = crew_rows or roster.pick_crew(roster.load(), CREW_SIZE, seed, CREW_SPECIES)
    sx, sy = w.start
    spots = free_tiles_near(w, sx - 2, sy + 2, len(rows), 2)
    for row, (x, y) in zip(rows, spots):
        w.colonists.append(Colonist(row, x, y))
    # Seed bag and a little corn already in store.
    pile = sorted(w.stockpile)
    if pile:
        w.put(pile[0], 'corn_seed', 30)
    if len(pile) > 1:
        w.put(pile[1], 'corn', 12)
    # One of each tool on the stockpile; everyone starts empty-handed.
    for k, tool in enumerate(TOOLS):
        if len(pile) > 2 + k:
            w.put(pile[2 + k], tool, 1)
    # A training dummy a few tiles from the stockpile, for trying weapons on.
    for x, y in free_tiles_near(w, sx + 3, sy + 5, 1, 3):
        w.dummies.append(Dummy(w, x, y))
    for k, meadow in enumerate(w.meadows):
        spawn_herd(w, 4 if k == 0 else 3, meadow)
    w.say(f'Test ground ready (seed {seed}). Crew: ' + ', '.join(c.short for c in w.colonists))
    return w


def spawn_herd(w, n, near=None):
    mx, my = near or w.meadows[0]
    rng = random.Random(len(w.deer) * 17 + int(w.time * 10) + w.seed)
    for k, (x, y) in enumerate(free_tiles_near(w, mx, my, n, 4)):
        w.deer.append(Deer(w, x, y, stag=(k == 0), seed=rng.randrange(1 << 30)))
