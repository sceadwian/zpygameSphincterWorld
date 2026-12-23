"""Sets up the test ground: the map, three roster colonists by the stockpile, a bag of corn seed, and a
herd of deer on each meadow, and one pickaxe, axe, rifle and knife in the stockpile (the nearest is about 25-40 tiles from the start)."""
import random

from . import roster
from .colonist import Colonist
from .config import CREW_SIZE, CREW_SPECIES
from .deer import Deer
from .dummy import Dummy
from .tiles import TOOLS, CROPS
from . import resources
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
    for i, crop in zip(pile[2 + len(TOOLS):], list(CROPS)[1:]):
        w.put(i, crop + '_seed', 20)
    # A training dummy a few tiles from the stockpile, for trying weapons on.
    for x, y in free_tiles_near(w, sx + 3, sy + 5, 1, 3):
        w.dummies.append(Dummy(w, x, y))
    for k, meadow in enumerate(w.meadows):
        spawn_herd(w, 4 if k == 0 else 3, meadow)
    resources.wildlife(w)
    w.say(f'Test ground ready (seed {seed}). Crew: ' + ', '.join(c.short for c in w.colonists))
    return w


def spawn_herd(w, n, near=None):
    mx, my = near or w.meadows[0]
    rng = random.Random(len(w.deer) * 17 + int(w.time * 10) + w.seed)
    for k, (x, y) in enumerate(free_tiles_near(w, mx, my, n, 4)):
        w.deer.append(Deer(w, x, y, stag=(k == 0), seed=rng.randrange(1 << 30)))


def test_drive(w,cam):
    """An optional playable opening with three loaded vehicles heading to stores."""
    from . import yard
    from .tiles import GRASS
    from .world import Stack
    x,y = w.start
    # A straight meadow lane just north of the regular starting stockpile.
    for a in range(x-11,x+5):
        for b in range(y-11,y-2):
            i = w.idx(a,b)
            w.tiles[i] = GRASS
            w.trees.pop(i,None)
            w.sources.pop(i,None)
            w.reveal_around(a,b)
    for d in list(w.deer):
        if x-11 < d.x < x+5 and y-11 < d.y < y-2:
            w.deer.remove(d)
    trips = [('stone',6,'Shelf','Stone'),('wood',16,'Chest','Timber'),('water',110,'Barrel','Liquids')]
    for j, (cart,c,(item,n,store,group)) in enumerate(zip(w.carts,w.colonists,trips)):
        row = y-9+2*j
        col = x-9 if j==0 else x-7
        c.x,c.y = col+.5,row+.5
        c.facing = 'E'
        cart.x,cart.y = c.x+(.84 if cart.push else -1.04),c.y
        cart.last_tile = int(cart.x),row
        cart.attach(c)
        c.carry = Stack(item,n)
        cart.heave = cart.load()*1.75
        cart.fill = cart.load()
        dest = col+(9 if cart.push else 8)
        yard.place(w,dest,row,store)
        w.filters[w.idx(dest,row)] = group
    cam.zoom = 2.5
    cam.center_on(x-3.5,y-7)
    w.log.clear()
    w.say('Delivery run! Select a worker after unloading. T for a cart, X to park.')
