"""Seeded resource sites and wildlife. Pits are overlays on walkable ground."""
import math
import random
from collections import deque

from .tiles import GRASS, STONE, LIMESTONE, WATER, MINERALS, SOURCES, tree_kind


def populate(w):
    rng = random.Random(w.seed + 721)
    sx, sy = w.start
    for y in range(sy-1, sy+5):
        for x in range(sx, sx+6):
            if w.passable(x,y):
                w.stockpile.add(w.idx(x,y))
    # Walk outwards from camp to guarantee accessible starter sources.
    queue = deque([w.start])
    seen = {w.start}
    land, trees, shore = [], [], []
    while queue and len(land) < 2600:
        x,y = queue.popleft()
        i = w.idx(x,y)
        if w.tiles[i] == GRASS and math.hypot(x-sx,y-sy) >= 7 and i not in w.stockpile:
            land.append(i)
        for a,b in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            if (a,b) in seen or not w.inside(a,b):
                continue
            seen.add((a,b))
            j = w.idx(a,b)
            if w.passable(a,b):
                queue.append((a,b))
            elif j in w.trees and tree_kind(j)[0] != 'bare':
                trees.append(j)
            elif w.tiles[j] == WATER:
                shore.append(j)
    w.shore = shore
    broadleaf = [i for i in trees if tree_kind(i)[0]=='gnarled']
    for i in broadleaf[::25]:
        w.sources[i] = 'rubber'
    for i in [i for i in trees if i not in w.sources][::60]:
        w.sources[i] = 'honey'
    for i in w.trees:
        if tree_kind(i)[0] == 'gnarled' and rng.random() < .03:
            w.sources.setdefault(i,rng.choice(('honey','rubber')))
    for resource in ('clay','sand','crude_oil'):
        candidates = land[:170] or land
        if not candidates:
            break
        if shore and resource != 'crude_oil':
            i = min(candidates,key=lambda k: math.dist(w.xy(k),w.xy(shore[0])) + rng.random()*3)
        else:
            i = rng.choice(candidates)
        w.sources[i] = resource
        land = [k for k in land if math.dist(w.xy(i),w.xy(k)) > 4]
    for i in range(len(w.tiles)):
        if w.tiles[i] == GRASS and i not in w.trees and math.dist(w.xy(i),w.start)>26 and rng.random()<.003:
            w.sources[i] = rng.choice(('sand','clay'))
    # Keep original seams intact. Put one cluster of each type just behind the face.
    interior = [i for i,k in enumerate(w.tiles) if k in (STONE,LIMESTONE) and not w.revealed[i]]
    near = sorted(interior,key=lambda i: math.dist(w.start,w.xy(i)))
    for kind in MINERALS:
        if not near:
            break
        anchor = near[0]
        for i in [anchor] + rng.sample(interior, min(24,len(interior))):
            x,y = w.xy(i)
            for dx,dy in ((0,0),(1,0),(0,1),(-1,1)):
                if w.inside(x+dx,y+dy):
                    j = w.idx(x+dx,y+dy)
                    if not w.revealed[j] and w.tiles[j] in (STONE,LIMESTONE):
                        w.tiles[j] = kind
        near = [j for j in near if math.dist(w.xy(j),w.xy(anchor)) > 4 and w.tiles[j] in (STONE,LIMESTONE)]


# coat, size multiplier, distance from camp, group size, butcher extras
ANIMALS = {
    'sheep': ((246,235,211), .95,14,4, {'wool':5,'fat':2}),
    'fox': ((218,99,36), .76,19,2, {'bones':1}),
    'bear': ((115,72,49), 1.28,32,2, {'fat':6,'bones':5}),
    'boar': ((119,76,57), 1.04,28,2, {'fat':4,'tusks':2}),
    'goat': ((215,176,124), .9,16,3, {'leather':2}),
    'pig': ((246,159,156), .95,18,3, {'fat':5,'leather':1}),
    'cow': ((253,239,204), 1.16,22,3, {'leather':4,'fat':3}),
    'chicken': ((253,231,191), .62,10,4, {'feathers':4}),
    'rat': ((144,137,143), .46,15,2, {}),
    'bison': ((126,74,45), 1.39,37,3, {'leather':6,'fat':5,'bones':6}),
}


def wildlife(w):
    from .deer import Deer
    rng = random.Random(w.seed + 202)
    sx,sy = w.start
    for species, (_,_,radius,count,_) in ANIMALS.items():
        spots = [(x,y) for x in range(sx-radius,sx+radius+1) for y in range(sy-radius,sy+radius+1)
                 if radius-2 < math.hypot(x-sx,y-sy) <= radius and w.passable(x,y)
                 and w.tiles[w.idx(x,y)] == GRASS]
        for x,y in rng.sample(spots,min(len(spots),count)):
            w.deer.append(Deer(w,x,y,False,rng.randrange(1<<30),species))


def locate(w,cam):
    choices = []
    for key,(name,tool) in SOURCES.items():
        sites = w.shore if key == 'water' else [i for i,v in w.sources.items() if v == key]
        if sites:
            i = min(sites,key=lambda i: math.dist(w.start,w.xy(i)))
            choices.append((name + ' / ' + (tool or 'hand gather'),w.xy(i)))
    for kind,(item,_,_) in MINERALS.items():
        sites = (i for i,k in enumerate(w.tiles) if k == kind)
        i = min(sites,key=lambda i: math.dist(w.start,w.xy(i)),default=None)
        if i is not None:
            choices.append((item.replace('_',' ') + ' / dig inward',w.xy(i)))
    for species in (*ANIMALS,'deer'):
        animal = next((d for d in w.deer if d.alive and d.species==species),None)
        if animal:
            choices.append((species,animal.tile()))
    choices.append(('Camp',w.start))
    name,(x,y) = choices[w.locator % len(choices)]
    w.locator += 1
    cam.center_on(x+.5,y+.5)
    w.say(f'Survey: {name} ({x}, {y})   [R] next')
    w.fx.popup(x+.5,y-.5,name,(255,230,130))

