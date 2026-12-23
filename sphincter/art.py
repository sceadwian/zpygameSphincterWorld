"""Drawing of things in the world: terrain tiles (cached per zoom), deer, corn at each growth stage, trees
and items, plus the small helpers the people art shares (people are drawn in people.py). No image files:
everything is drawn with shapes.

Coordinates: art is designed at 32 px per tile in "base units" and scaled by s. A body is drawn from its
feet point (sx, sy) on screen; negative base y is up.
"""
import math
import random

import pygame

from .config import DEER_SCALE
from . import field_art
from .tiles import MINERALS
from .tiles import ROCKS, GRASS, SOIL, FLOOR, CAVE, WATER, STONE, LIMESTONE, IRON, COAL, COPPER

OUT = (34, 26, 22)
WOOD = (122, 80, 44)
METAL = (92, 94, 104)
BLADE = (150, 154, 160)


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3])


def mix(a, b, t):
    return tuple(int(a[k] + (b[k] - a[k]) * t) for k in range(3))


def _ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# --- small drawing helpers ------------------------------------------------------------------------------
def limb(surf, color, pts, width, s, outline=True):
    """A thick jointed line with rounded joints; pts are screen points."""
    wpx = max(1, int(width * s))
    if outline:
        ow = wpx + max(2, int(2 * s))
        for a, b in zip(pts, pts[1:]):
            pygame.draw.line(surf, OUT, a, b, ow)
        for p in pts:
            pygame.draw.circle(surf, OUT, p, ow / 2)
    for a, b in zip(pts, pts[1:]):
        pygame.draw.line(surf, color, a, b, wpx)
    for p in pts:
        pygame.draw.circle(surf, color, p, wpx / 2)


def disc(surf, color, p, r, outline=True):
    if outline:
        pygame.draw.circle(surf, OUT, p, r + 1)
    pygame.draw.circle(surf, color, p, max(1, r))


_shadow_cache = {}


NO_SHADOW = [False]      # set while drawing a body that is off the ground (the renderer draws its shadow)


def shadow(surf, cx, cy, w, h, alpha=70):
    if NO_SHADOW[0]:
        return
    key = (int(w), int(h), alpha)
    img = _shadow_cache.get(key)
    if img is None:
        img = pygame.Surface((max(2, int(w)), max(2, int(h))), pygame.SRCALPHA)
        pygame.draw.ellipse(img, (0, 0, 0, alpha), img.get_rect())
        if len(_shadow_cache) > 300:
            _shadow_cache.clear()
        _shadow_cache[key] = img
    surf.blit(img, (cx - img.get_width() / 2, cy - img.get_height() / 2))


# --- terrain ---------------------------------------------------------------------------------------------
ROCK_BASE = {STONE: (148, 149, 159), LIMESTONE: (218, 194, 151)}
ORE_SPOTS = {IRON: ((198, 94, 55), (241, 147, 82)), COAL: ((46, 42, 57), (70, 68, 88)),
             COPPER: ((48, 174, 155), (222, 128, 65))}
for tile, (_, color, _) in MINERALS.items():
    ORE_SPOTS[tile] = (color, mix(color,(255,255,255),.45))
UNKNOWN = (92, 90, 110)
RIM = (49, 43, 57)


def _landscape(T, mountain):
    """Seamless 12-tile swatches. Forms cross tile and chunk boundaries."""
    span = 12 * T
    img = pygame.Surface((span, span))
    rng = random.Random(95)
    if mountain:
        img.fill(RIM)
        # Staggered slabs share their irregular upper and lower edges.
        def point(i, j):
            r = random.Random(i % 16 + 16 * (j % 12))
            return (round((i + r.uniform(-.32, .32)) * T * .75),
                    round((j + r.uniform(-.19, .19)) * T))
        for j in range(-1, 13):
            for i in range(-4 + j % 2, 19, 2):
                a, b, c = [point(i + k, j) for k in range(3)]
                f, e, d = [point(i + k, j + 1) for k in range(3)]
                r = random.Random(i % 16 + 16 * (j % 12) + 303)
                col = shade(UNKNOWN, r.uniform(.92, 1.08))
                pygame.draw.polygon(img, col, [a,b,c,d,e,f])
                ridge = (b[0] + round(.22*T), b[1] + round(r.uniform(.17,.55)*T))
                pygame.draw.polygon(img, shade(col, 1.10), [a,b,ridge])
                pygame.draw.polygon(img, shade(col, .88), [c,d,e,ridge])
                pygame.draw.polygon(img, shade(col, .77), [f,e,d,(e[0],e[1]-round(.1*T))])
        return img

    img.fill((132, 171, 89))
    for k in range(65):
        x, y = rng.randrange(span), rng.randrange(span)
        radius = rng.uniform(.38, 1.75) * T
        col = rng.choice(((122,164,85), (144,178,90), (117,160,87), (138,175,87)))
        pts = []
        for j in range(16):
            a = j * math.pi / 8
            r = radius * rng.uniform(.78,1.14)
            pts.append((round(x+r*math.cos(a)), round(y+.54*r*math.sin(a))))
        for dx in (-span, 0, span):
            for dy in (-span, 0, span):
                pygame.draw.polygon(img, col, [(u+dx,v+dy) for u,v in pts])
    s = T / 32
    for k in range(260):
        x, y = rng.uniform(5,379), rng.uniform(6,381)
        col = rng.choice(((100,146,76), (165,192,98), (109,154,78)))
        pygame.draw.ellipse(img, col, ((x-3)*s,y*s,6*s,1.4*s))
        if k % 3 == 0:
            for u,h in ((-3,3),(-.6,5),(3,2.6)):
                pygame.draw.polygon(img, (81,132,71), [((x+u)*s,(y-h)*s),
                    ((x+u*.5-1)*s,(y+.6)*s), ((x+u*.5+1)*s,(y+.6)*s)])
            if k % 15 == 0:
                for u,v in ((-2,-4),(1,-5),(3,-2)):
                    pygame.draw.circle(img, (255,226,137) if k%2 else (255,246,209),
                                       ((x+u)*s,(y+v)*s),max(1,1.15*s))
    return img


def _cliff(img, kind, edges, rng):
    """Shape exposed sides independently so a tunnel still has walls on all sides."""
    T = img.get_width()
    s = T / 32
    base = ROCK_BASE.get(kind, ROCK_BASE[STONE])
    north, east, south, west = edges
    img.fill(base)

    def poly(color, *pts):
        pygame.draw.polygon(img, color, [(round(x*s),round(y*s)) for x,y in pts])

    def line(color, *pts):
        pygame.draw.lines(img, color, False, [(round(x*s),round(y*s)) for x,y in pts], max(1,round(s)))

    # Folded cap and a few flakes in the bedding.
    u = rng.randint(8,22)
    v = rng.randint(7,18)
    poly(shade(base,1.08), (0,0),(rng.randint(12,32),0),(u,v),(0,rng.randint(6,24)))
    poly(shade(base,.89), (32,rng.randint(2,18)),(32,32),(rng.randint(0,20),32),(u,v))
    if rng.random() < .55:
        poly(shade(base,.96), (0,32),(0,v),(u,v))
    for _ in range(3):
        x,y = rng.randint(5,24),rng.randint(5,15 if south else 26)
        poly(shade(base,.77), (x,y),(x+4,y-1),(x+1,y+1))
    if north:
        lip = [(0,2),(u,4),(u+5,2),(32,2)]
        poly(shade(base,1.25), (0,0),(32,0),*reversed(lip))

    for side, light in ((west,True),(east,False)):
        if side:
            x, d = (0,1) if light else (32-1/s,-1)
            # Zigzag buttresses and cut-back exterior corners.
            crest = [(x+6*d,0),(x+rng.randint(4,11)*d,v),(x+6*d,32)]
            poly(shade(base,1.17 if light else .71), (x,0),*crest,(x,32))
            poly(shade(base,.74 if light else .51), (x,8),crest[1],(x,30))
            poly(shade(base,.61 if light else .47), crest[1],(x,29),crest[2])
    if south:
        lip = [(0,17),(rng.randint(5,10),rng.randint(13,18)),(u+4, rng.randint(16,21)),(32,17)]
        foot = [(0,31),(lip[1][0]-2,29),(lip[2][0]+2,31),(32,31)]
        poly(RIM,*lip,(32,32),(0,32))
        for j,f in enumerate((.71,.55,.66)):
            a,b = lip[j:j+2]
            c,d = foot[j:j+2]
            poly(shade(base,f),a,b,d,c)
            poly(shade(base,f*.78),b,d,c)
            line(shade(base,1.26),(a[0],a[1]-1),(b[0],b[1]-1))
        line(shade(base,.42),*lip)
    # Transparent notches reveal the shadowed ground at the foot of the cliff.
    for side, x, d in ((west,0,1),(east,32-1/s,-1)):
        if side:
            edge = [(x+(7 if north else 2)*d,0),(x+rng.randint(1,4)*d,6),
                    (x+d,v),(x+rng.randint(2,4)*d,24),(x+(7 if south else 2)*d,32)]
            poly((0,0,0,0),(x,0),*edge,(x,32))
            line(RIM,*edge)
    if north:
        edge = [(7 if west else 0,0),(u,2),(25 if east else 32,0)]
        poly((0,0,0,0),*edge)
        line(RIM,*edge)
    if kind in ORE_SPOTS:
        colors = ORE_SPOTS[kind]
        flip = rng.choice((-1,1))
        for j in range(5):
            x = 6 + 5*j
            y = 10 + flip*(2-j)*2 + rng.uniform(-2,2)
            _rock_lump(img,x*s,y*s,rng.uniform(3,5)*s,colors[j%2],j+u)


class TileArt:
    def __init__(self):
        self.T = None
        self.cache = {}

    def paint(self, img, pos, w, x, y, T):
        if T != self.T:
            self.cache.clear()
            self.T = T
            self.grass = _landscape(T, False)
            self.rock = _landscape(T, True)
        i = y*w.w+x
        kind = w.tiles[i]
        area = (x%12*T,y%12*T,T,T)
        if kind == GRASS or (kind in ROCKS and not w.revealed[i]):
            img.blit(self.grass if kind == GRASS else self.rock, pos, area)
        else:
            group = ROCKS if kind in ROCKS else (kind,)
            edges = tuple(w.inside(a,b) and w.tiles[b*w.w+a] not in group
                          for a,b in ((x,y-1),(x+1,y),(x,y+1),(x-1,y)))
            variant = ((i * 2654435761) >> 25) & 15
            key = kind,variant,edges
            if key not in self.cache:
                self.cache[key] = self._build(kind, variant, T, edges)
            if kind in ROCKS and any(edges[:2] + edges[3:]):
                neighbor = w.tiles[i-1 if edges[3] else i+1 if edges[1] else i-w.w]
                ground = {FLOOR:(79,70,75), CAVE:(59,54,67), WATER:(54,117,140),
                          SOIL:(111,78,57)}.get(neighbor,(87,116,66))
                img.fill(ground, (*pos,T,T))
            img.blit(self.cache[key],pos)
        if kind not in ROCKS:
            for a,b,angle in ((x,y-1,0),(x-1,y,90),(x+1,y,-90),(x,y+1,180)):
                if w.is_rock(a,b):
                    key = ('shadow',angle)
                    if key not in self.cache:
                        band = pygame.Surface((T,T),pygame.SRCALPHA)
                        for h,alpha in ((.31,34),(.18,60),(.07,87)):
                            band.fill((27,21,42,alpha),(0,0,T,max(1,round(T*h))))
                        self.cache[key] = pygame.transform.rotate(band,angle)
                    img.blit(self.cache[key],pos)

    def collapse(self, surf, pos, i, kind, edges, t):
        """Split the original face into wedges, then let them tip and fall away."""
        T = self.T
        variant = ((i * 2654435761) >> 25) & 15
        key = kind, variant, edges
        if key not in self.cache:
            self.cache[key] = self._build(kind, variant, T, edges)
        face = self.cache[key]
        rim = [(0,0), (.42,0), (1,0), (1,.54), (1,1), (.58,1), (0,1), (0,.39), (0,0)]
        piece = pygame.Surface((T,T), pygame.SRCALPHA)
        for j, (a,b) in enumerate(zip(rim, rim[1:])):
            f = min(1., max(0., (t - (i+j*5)%7 * .035) / .79))
            if f >= .98:
                continue
            piece.fill((0,0,0,0))
            pts = [(round(u*T),round(v*T)) for u,v in (a,b,(.49,.47))]
            pygame.draw.polygon(piece, (255,255,255), pts)
            piece.blit(face, (0,0), special_flags=pygame.BLEND_RGBA_MULT)
            pygame.draw.lines(piece, RIM, False, [pts[0],pts[2],pts[1]], max(1,T//40))
            chip = pygame.transform.rotozoom(piece, (-1)**j * 42*f, 1-f*f)
            dx = (a[0]+b[0]-1) * .39*f
            dy = (a[1]+b[1]-1) * .25*f + .93*f*f - .47*f
            center = (pos[0]+(.5+dx)*T, pos[1]+(.5+dy)*T)
            surf.blit(chip, chip.get_rect(center=center))

    def _build(self, kind, variant, T, edges):
        s = T / 32
        img = pygame.Surface((T,T), pygame.SRCALPHA)
        rng = random.Random(kind * 977 + variant * 31 + 5)
        if kind in ROCKS:
            _cliff(img, kind, edges, rng)
        elif kind == WATER:
            img.fill((59,144,170))
            for j in range(2):
                x,y = rng.uniform(1,20)*s,rng.uniform(3,28)*s
                pygame.draw.line(img,(83,168,183),(x,y),(x+8*s,y),max(1,round(s)))
            for j,edge in enumerate(edges):
                if edge:
                    bank = pygame.Surface((T,T),pygame.SRCALPHA)
                    for h,col in ((9,(76,172,180)),(5,(155,216,200)),(3,(216,194,139)),(1,(139,123,86))):
                        pygame.draw.polygon(bank,col,[(0,0),(T,0),(T,h*s),(.6*T,(h+2)*s),(.25*T,h*s),(0,h*s)])
                    img.blit(pygame.transform.rotate(bank,-90*j),(0,0))
        else:
            base = {SOIL:(153,106,71),FLOOR:(113,103,102),CAVE:(77,71,81)}[kind]
            img.fill(base)
            for _ in range(7):
                x,y = rng.uniform(2,27)*s,rng.uniform(3,30)*s
                pygame.draw.ellipse(img,shade(base,rng.choice((.84,1.13))),(x,y,rng.uniform(2,5)*s,2*s))
        return img



def tilled(surf, x, y, T):
    s = T / 32
    pygame.draw.rect(surf, (104, 76, 50), (x + 1, y + 1, T - 2, T - 2), border_radius=max(1, int(3 * s)))
    for k in range(3):
        yy = y + (7 + 9 * k) * s
        pygame.draw.line(surf, (84, 60, 38), (x + 3 * s, yy), (x + T - 3 * s, yy), max(1, int(2 * s)))
        pygame.draw.line(surf, (130, 98, 64), (x + 3 * s, yy + 2 * s), (x + T - 3 * s, yy + 2 * s), max(1, int(s)))


def cracks(surf, x, y, T, frac, seed):
    rng = random.Random(seed)
    s = T / 32
    # The same fault lines extend on successive hits.
    cx, cy = x + .49*T, y + .47*T
    for j in range(6):
        angle = (j + rng.uniform(-.24,.24))*math.pi/3
        dx,dy = math.cos(angle),math.sin(angle)
        pts = [(cx,cy)]
        for k in range(1,6):
            d = k*T*.087
            bend = rng.uniform(-.05,.05)*T
            pts.append((cx+dx*d-dy*bend, cy+dy*d+dx*bend))
        length = min(6, int(2+frac*5) - j%3)
        if length < 2:
            continue
        path = pts[:length]
        pygame.draw.lines(surf,(222,211,193),False,[(u,v+s) for u,v in path],max(1,round(s)))
        pygame.draw.lines(surf,(39,32,44),False,path,max(1,round(s*(.7+frac))))
        if length >= 4:
            u,v = path[2]
            pygame.draw.line(surf,RIM,(u,v),(u+(dx-dy)*4*s,v+(dy+dx)*4*s),max(1,round(s)))
    pygame.draw.circle(surf,RIM,(cx,cy),max(1,s*(1+frac*2)))


def water_glint(surf, x, y, T, t, seed):
    s = T / 32
    ph = math.sin(t * 1.6 + seed * .7)
    if ph > .55:
        yy = y + (8 + seed % 3 * 7) * s
        xx = x + (seed % 5) * 4 * s + ph * 4 * s
        pygame.draw.line(surf, (170, 206, 236), (xx, yy), (xx + 8 * s, yy), max(1, int(s)))


# --- trees -----------------------------------------------------------------------------------------------
# Storybook trees with ink outlines: tall jagged evergreens, gnarled leafy trees, and the odd bare one.
# Shapes wobble a little (a per-variant seed) so no two look stamped out. The palette is muted and dark.
INK = (22, 18, 16)
PINE = ((32, 72, 62), (49, 106, 78), (115, 160, 93))          # shadow, body, highlight
LEAF_SETS = (((60, 88, 48), (100, 137, 58), (173, 184, 80)),   # olive
             ((125, 66, 44), (192, 105, 49), (240, 165, 68)),   # rust
             ((45, 82, 63), (73, 121, 78), (135, 162, 82)))    # sage
BARK = ((58, 42, 32), (84, 62, 44))


def tree_box(T, size):
    """(width, height, anchor x, anchor y) of a tree sprite: the anchor is the trunk base."""
    s = T / 32 * size
    w, h = int(64 * s) + 8, int(100 * s) + 8
    return w, h, w / 2, h - 5 * s - 3


def _jag(rng, n, amp):
    return [rng.uniform(-amp, amp) for _ in range(n)]


def _inked(surf, pts, fill, s):
    pygame.draw.polygon(surf, fill, pts)
    pygame.draw.polygon(surf, INK, pts, max(1, int(1.6 * s)))


def _trunk(surf, P, s, rng, top, width, lean):
    """A slightly crooked trunk from the base (0, 0) up to y = top."""
    pts_l, pts_r = [], []
    steps = 4
    for k in range(steps + 1):
        f = k / steps
        y = top * f
        x = lean * f * f + (rng.uniform(-.7, .7) if 0 < k < steps else 0)
        half = width * (1 - .45 * f) + (1.2 if k == 0 else 0)
        pts_l.append(P(x - half, y))
        pts_r.append(P(x + half, y))
    pts = pts_l + pts_r[::-1]
    _inked(surf, pts, BARK[0], s)
    for k in range(2):
        a = pts_l[k + 1]
        pygame.draw.line(surf, BARK[1], (a[0] + 1.5 * s, a[1]), (a[0] + 2.2 * s, a[1] - 4 * s), max(1, int(s)))


def draw_tree(surf, sx, sy, T, size, kind, variant):
    s = T / 32 * size
    rng = random.Random(variant * 7919 + 13)

    def P(x, y):
        return (sx + x * s, sy + y * s)

    shadow(surf, sx + 4 * s, sy, 30 * s, 9 * s, 70)
    if kind == 'evergreen':
        # Tall and spindly, the spine bends a little, tiers droop into spiky tips; it curls at the top.
        lean = rng.uniform(-3, 3)
        tiers = 5 + variant % 3
        height = 62 + rng.uniform(-4, 6)
        _trunk(surf, P, s, rng, -12, 2.4, lean * .15)

        def spine(f):
            return lean * math.sin(f * math.pi * .7) + (variant % 2 - .5) * 2 * f * f

        for k in range(tiers):
            f = k / tiers
            bottom = -8 - (height - 14) * f
            top = bottom - height / tiers - 7
            width = (15 - 11 * f) * rng.uniform(.9, 1.1)
            cx = spine(f)
            tx = spine(min(1.0, f + 1.0 / tiers))
            n = 7
            edge = []
            for j in range(n + 1):
                u = j / n
                x = cx - width + 2 * width * u
                droop = 4.5 if j % 2 == 0 else -.5
                edge.append(P(x + rng.uniform(-.8, .8), bottom + droop * (1 - abs(u - .5)) + (1.5 if j % 2 == 0 else 0)
                              + rng.uniform(-.8, .8)))
            apex = P(tx + (rng.uniform(-1, 1) if k < tiers - 1 else lean * .6 + 2.5), top - (4 if k == tiers - 1 else 0))
            side_l = P(cx - width * .55 + rng.uniform(-1.5, .5), (bottom + top) / 2 + rng.uniform(-1, 1))
            side_r = P(cx + width * .55 + rng.uniform(-.5, 1.5), (bottom + top) / 2 + rng.uniform(-1, 1))
            pts = [apex, side_l] + edge + [side_r]
            pygame.draw.polygon(surf, PINE[1], pts)
            pygame.draw.polygon(surf, PINE[0], [apex, P(cx + 1.5, bottom + 2)] + edge[n // 2 + 1:] + [side_r])
            pygame.draw.polygon(surf, INK, pts, max(1, int(1.8 * s)))
            for j in range(2):
                x = cx - width * (.2 + .32 * j)
                y = bottom - 2.5 - 3.5 * j
                pygame.draw.line(surf, PINE[2], P(x, y), P(x - 2.5, y + 3.5), max(1, int(1.2 * s)))
        if variant % 3 == 0:    # the little curl on the tip
            tip = P(spine(1.0) + lean * .6 + 2.5, -8 - height - 4)
            pygame.draw.arc(surf, INK, (tip[0] - 1 * s, tip[1] - 4 * s, 5 * s, 5 * s), 1.2, 4.0, max(1, int(1.6 * s)))
    elif kind == 'gnarled':
        leaf = LEAF_SETS[variant % len(LEAF_SETS)]
        lean = rng.uniform(-4, 4)
        _trunk(surf, P, s, rng, -26, 3.2, lean)
        # two crooked branches
        for side in (-1, 1):
            a = P(lean * .6, -18)
            b = P(lean * .6 + side * rng.uniform(7, 10), -27 + rng.uniform(-2, 2))
            pygame.draw.line(surf, INK, a, b, max(2, int(3.4 * s)))
            pygame.draw.line(surf, BARK[0], a, b, max(1, int(1.8 * s)))
        # lumpy canopy: overlapping wobbly blobs, dark ones first
        blobs = [(lean + rng.uniform(-3, 3), -34, 12), (lean - 10, -29, 9), (lean + 10, -29, 9),
                 (lean - 4, -42, 9), (lean + 6, -41, 8)]
        for layer, col in ((0, leaf[0]), (1, leaf[1])):
            for bx, by, r in blobs:
                pts = []
                for j in range(11):
                    a = j / 11 * 2 * math.pi
                    rr = (r - layer * 2.2) * rng.uniform(.84, 1.08)
                    pts.append(P(bx + math.cos(a) * rr - layer * 1.5, by + math.sin(a) * rr * .86 - layer * 1.5))
                if layer == 0:
                    pygame.draw.polygon(surf, INK, [(x + (x - P(bx, by)[0]) * .08, y + (y - P(bx, by)[1]) * .08) for x, y in pts])
                pygame.draw.polygon(surf, col, pts)
        for _ in range(5):
            bx, by, r = rng.choice(blobs)
            pygame.draw.circle(surf, leaf[2], P(bx - r * .35 + rng.uniform(-2, 2), by - r * .35 + rng.uniform(-2, 2)),
                               max(1, rng.uniform(1.2, 2.2) * s))
        for _ in range(4):
            bx, by, r = rng.choice(blobs)
            x, y = bx + rng.uniform(-r * .6, r * .6), by + rng.uniform(0, r * .5)
            pygame.draw.arc(surf, INK, (*P(x - 2, y - 1.5), 4 * s, 3 * s), 3.4, 6.0, max(1, int(s)))
    else:   # bare: a dark crooked snag with curling, forked twigs
        lean = rng.uniform(-4, 4)
        _trunk(surf, P, s, rng, -32, 3.0, lean)

        def twig(x, y, ang, length, depth, curl):
            pts = [P(x, y)]
            for k in range(3):
                ang += curl
                x, y = x + math.cos(ang) * length / 3, y + math.sin(ang) * length / 3
                pts.append(P(x, y))
            pygame.draw.lines(surf, INK, False, pts, max(1, int((1.1 + depth * .9) * s)))
            if depth > 0:
                twig(x, y, ang - rng.uniform(.35, .75), length * .62, depth - 1, curl * 1.3)
                twig(x, y, ang + rng.uniform(.35, .75), length * .58, depth - 1, -curl * 1.3)

        c = rng.choice((-.18, .18))
        twig(lean, -32, -math.pi / 2 + rng.uniform(-.2, .2), 11, 3, c)
        twig(lean * .7, -21, -math.pi / 2 - 1.0, 10, 2, -c)
        twig(lean * .75, -25, -math.pi / 2 + 1.0, 9, 2, c)
        # a knot hole
        pygame.draw.ellipse(surf, INK, (*P(lean * .3 - 1, -12), 2.2 * s, 3.2 * s))


def draw_stump(surf, sx, sy, T, size):
    s = T / 32 * size
    r = pygame.Rect(0, 0, 9 * s, 6 * s)
    r.midbottom = (sx, sy)
    pygame.draw.rect(surf, INK, r.inflate(2, 2), border_radius=int(2 * s))
    pygame.draw.rect(surf, BARK[0], r, border_radius=int(2 * s))
    top = pygame.Rect(0, 0, 9 * s, 3.4 * s)
    top.center = (sx, r.top)
    pygame.draw.ellipse(surf, INK, top.inflate(2, 2))
    pygame.draw.ellipse(surf, (196, 160, 110), top)
    pygame.draw.ellipse(surf, (150, 112, 70), top.inflate(-top.w * .5, -top.h * .5), max(1, int(s)))


# --- corn ------------------------------------------------------------------------------------------------
def draw_corn(surf, sx, sy, T, growth, sway):
    """sx, sy: the plant's base on screen."""
    s = T / 32
    if growth < .12:
        for dx in (-5, 5):
            pygame.draw.ellipse(surf, (90, 64, 40), (sx + (dx - 3) * s, sy - 2 * s, 6 * s, 3 * s))
            pygame.draw.circle(surf, (226, 196, 90), (sx + dx * s, sy - 1.5 * s), max(1, 1.2 * s))
        return
    if growth < .35:
        k = (growth - .12) / .23
        for dx in (-5, 5):
            top = (sx + dx * s, sy - (3 + 6 * k) * s)
            pygame.draw.line(surf, (70, 150, 60), (sx + dx * s, sy), top, max(1, int(1.5 * s)))
            pygame.draw.line(surf, (96, 178, 70), top, (top[0] - 3 * s, top[1] - 2 * s * k), max(1, int(2 * s)))
            pygame.draw.line(surf, (96, 178, 70), top, (top[0] + 3 * s, top[1] - 2 * s * k), max(1, int(2 * s)))
        return
    k = min(1.0, (growth - .35) / .5)
    ripe = growth >= 1.0
    leaf = mix((70, 150, 60), (150, 156, 70), .7 if ripe else 0)
    leaf_dark = shade(leaf, .78)
    for n, (dx, hk) in enumerate(((-5, 1.0), (5, .9))):
        h = (12 + 26 * k) * hk
        bx = sx + dx * s
        top = (bx + sway * k * 2.5 * s, sy - h * s)
        pygame.draw.line(surf, OUT, (bx, sy), top, max(2, int(3.4 * s)))
        pygame.draw.line(surf, leaf_dark, (bx, sy), top, max(1, int(2.2 * s)))
        leaves = 2 + int(3 * k)
        for j in range(leaves):
            f = .22 + .16 * j
            px, py = bx + (top[0] - bx) * f, sy + (top[1] - sy) * f
            d = 1 if (j + n) % 2 else -1
            pts = [(px, py), (px + d * 5 * s, py - 3 * s), (px + d * 9 * s, py + 1.5 * s)]
            pygame.draw.lines(surf, OUT, False, pts, max(2, int(3.2 * s)))
            pygame.draw.lines(surf, leaf if j % 2 else leaf_dark, False, pts, max(1, int(2 * s)))
        if growth >= .8:
            for t in (-3, 0, 3):
                pygame.draw.line(surf, (214, 190, 112), top, (top[0] + t * s, top[1] - 4 * s), max(1, int(1.2 * s)))
            cx, cy = bx + (top[0] - bx) * .55 + 2.5 * s, sy + (top[1] - sy) * .55
            cob = (244, 204, 64) if ripe else (190, 200, 96)
            rect = pygame.Rect(0, 0, 4.5 * s, 9 * s)
            rect.center = (cx, cy)
            pygame.draw.ellipse(surf, OUT, rect.inflate(2, 2))
            pygame.draw.ellipse(surf, cob, rect)
            pygame.draw.line(surf, (110, 150, 60), (cx - 1.5 * s, cy + 4 * s), (cx - 3 * s, cy - 3 * s), max(1, int(1.5 * s)))


def draw_stubble(surf, sx, sy, T):
    s = T / 32
    for dx in (-6, -2, 3, 7):
        pygame.draw.line(surf, (176, 156, 96), (sx + dx * s, sy), (sx + (dx + .5) * s, sy - 4 * s), max(1, int(2 * s)))


# --- items -----------------------------------------------------------------------------------------------
def _rock_lump(surf, cx, cy, r, color, seed, spots=None):
    rng = random.Random(seed)
    pts = []
    for k in range(7):
        a = k / 7 * 2 * math.pi
        rr = r * rng.uniform(.75, 1.1)
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr * .75))
    pygame.draw.polygon(surf, OUT, pts)
    inner = [(cx + (x - cx) * .86, cy + (y - cy) * .86) for x, y in pts]
    pygame.draw.polygon(surf, color, inner)
    ridge = (cx-r*.1,cy-r*.08)
    pygame.draw.polygon(surf,shade(color,.64),[ridge,*inner[:4]])
    pygame.draw.polygon(surf,shade(color,1.35),[ridge,*inner[4:]])
    pygame.draw.polygon(surf,shade(color,.82),[ridge,inner[-1],inner[0]])
    if spots:
        for _ in range(3):
            pygame.draw.circle(surf, rng.choice(spots), (cx + rng.uniform(-.5, .5) * r, cy + rng.uniform(-.4, .4) * r),
                               max(1, r * .2))


ITEM_COLORS = {'stone': ((128, 126, 120), None), 'limestone': ((204, 194, 160), None),
               'iron_ore': ((118, 114, 108), ((176, 96, 56), (140, 70, 40))),
               'coal': ((36, 34, 38), ((70, 70, 78),)), 'copper_ore': ((118, 120, 110), ((60, 166, 136), (200, 120, 64)))}


for tile, (item, color, _) in MINERALS.items():
    ITEM_COLORS[item] = (shade(color,.78), ORE_SPOTS[tile])


def draw_item(surf, kind, count, cx, cy, T, meta=None, now=0.0):
    """cx, cy: centre of where the item sits on screen."""
    s = T / 32
    from .industry import GOODS
    if kind in GOODS:
        from .industry_art import item
        return item(surf,cx,cy,T,kind)
    if kind in field_art.PALETTE or kind in ('bucket','shovel') or (kind.endswith('_seed') and kind!='corn_seed'):
        field_art.item(surf,kind,cx,cy,s)
    elif kind in ITEM_COLORS:
        color, spots = ITEM_COLORS[kind]
        n = 1 if count <= 1 else (2 if count < 6 else 3)
        offs = ((0, 0), (-5, 3), (5, 2))
        r = (7 if kind in ('stone', 'limestone') else 5) * s
        for k in range(n):
            _rock_lump(surf, cx + offs[k][0] * s, cy + offs[k][1] * s, r, color, hash((kind, k)) & 0xffff, spots)
    elif kind=='meal':
        p = field_art.Pen(surf,cx,cy,s)
        p.oval((250,226,178),0,0,10,5)
        p.oval((190,78,33),0,-2,7,4)
        for a in (-4,1,4):
            p.oval((255,198,65),a,-3+a%3,2,2,False)
    elif kind == 'corn':
        n = 1 if count <= 1 else (2 if count < 10 else 3)
        for k in range(n):
            x, y = cx + (k - (n - 1) / 2) * 5 * s, cy + (k % 2) * 2 * s
            r = pygame.Rect(0, 0, 5 * s, 11 * s)
            r.center = (x, y)
            pygame.draw.ellipse(surf, OUT, r.inflate(2, 2))
            pygame.draw.ellipse(surf, (244, 204, 64), r)
            for j in range(3):
                pygame.draw.line(surf, (214, 170, 40), (r.left + 1, r.top + (3 + j * 2.5) * s),
                                 (r.right - 1, r.top + (3 + j * 2.5) * s), 1)
            pygame.draw.polygon(surf, (110, 160, 70), [(x - 2.5 * s, y + 5 * s), (x + 2.5 * s, y + 5 * s), (x, y + 8 * s)])
    elif kind == 'corn_seed':
        r = pygame.Rect(0, 0, 13 * s, 12 * s)
        r.center = (cx, cy + 1 * s)
        pygame.draw.ellipse(surf, OUT, r.inflate(2, 2))
        pygame.draw.ellipse(surf, (196, 168, 112), r)
        pygame.draw.line(surf, (120, 90, 50), (cx - 3 * s, r.top + 3 * s), (cx + 3 * s, r.top + 3 * s), max(1, int(1.5 * s)))
        pygame.draw.polygon(surf, (196, 168, 112), [(cx - 3 * s, r.top + 3 * s), (cx + 3 * s, r.top + 3 * s),
                                                   (cx + 4 * s, r.top - 1 * s), (cx - 4 * s, r.top - 1 * s)])
        for k in range(3):
            pygame.draw.circle(surf, (232, 200, 92), (cx + (k - 1) * 3 * s, r.top - 1 * s), max(1, 1.3 * s))
    elif kind in ('lumber','firewood','charcoal','eggs','feathers','tusks','milk'):
        field_art.goods(surf,kind,cx,cy,s)
    elif kind in ('iron_bar','stone_block','fabric'):
        from .workshop_art import product
        product(surf,cx,cy,s,kind)
    elif kind=='brick':
        for j in range(min(3,count)):
            r = pygame.Rect(0,0,15*s,6*s)
            r.center = cx+(j%2)*3*s,cy+(5-j*5)*s
            pygame.draw.rect(surf,(189,85,53),r)
            pygame.draw.rect(surf,OUT,r,max(1,round(s)))
    elif kind == 'wood':
        n = 1 if count <= 1 else (2 if count < 5 else 3)
        for k in range(n):
            x, y = cx + (k - (n - 1) / 2) * 3 * s, cy + 3 * s - k * 3.2 * s + (k % 2) * 1.0 * s
            log = pygame.Rect(0, 0, 15 * s, 5.4 * s)
            log.center = (x, y)
            pygame.draw.rect(surf, INK, log.inflate(2, 2), border_radius=int(2.5 * s))
            pygame.draw.rect(surf, (104, 74, 48), log, border_radius=int(2.5 * s))
            pygame.draw.line(surf, (78, 54, 36), (log.left + 3 * s, log.centery), (log.right - 5 * s, log.centery), max(1, int(s)))
            end = pygame.Rect(0, 0, 4.6 * s, 5.4 * s)
            end.center = (log.right - 2 * s, log.centery)
            pygame.draw.ellipse(surf, INK, end.inflate(2, 2))
            pygame.draw.ellipse(surf, (206, 170, 116), end)
            pygame.draw.circle(surf, (160, 120, 76), end.center, max(1, .9 * s))
    elif kind in ('pickaxe', 'axe', 'hoe', 'rifle', 'knife', 'sledgehammer'):
        draw_tool_item(surf, kind, cx, cy, s)
    elif kind == 'meat':
        n = 1 if count <= 1 else (2 if count < 15 else 3)
        for k in range(n):
            x, y = cx + (k - (n - 1) / 2) * 5 * s, cy + 2 * s - (k % 2) * 3 * s
            r = pygame.Rect(0, 0, 10 * s, 7 * s)
            r.center = (x, y)
            pygame.draw.ellipse(surf, INK, r.inflate(2, 2))
            pygame.draw.ellipse(surf, (176, 58, 62), r)
            pygame.draw.ellipse(surf, (232, 196, 184), r.inflate(-r.w * .45, -r.h * .45), max(1, int(1.2 * s)))
            pygame.draw.ellipse(surf, (210, 96, 96), (r.x + 1.5 * s, r.y + 1 * s, r.w * .35, r.h * .3))
    elif kind == 'leather':
        n = 1 if count <= 1 else (2 if count < 5 else 3)
        for k in range(n):
            x, y = cx, cy + 3 * s - k * 2.4 * s
            pts = [(x - 7 * s, y - 2 * s), (x - 3 * s, y - 3.5 * s), (x + 4 * s, y - 3 * s), (x + 7.5 * s, y - 1 * s),
                   (x + 6 * s, y + 2.5 * s), (x - 5 * s, y + 3 * s)]
            pygame.draw.polygon(surf, (170, 120, 74), pts)
            pygame.draw.polygon(surf, INK, pts, max(1, int(1.3 * s)))
            pygame.draw.line(surf, (200, 152, 100), (x - 4 * s, y - 1 * s), (x + 4 * s, y - 1.5 * s), max(1, int(s)))
    elif kind == 'deer_carcass':
        m = meta or {}
        draw_deer(surf, cx, cy + 6 * s, T, m.get('coat', (150, 98, 58)), m.get('size', 1.0), m.get('stag', False),
                  m.get('facing', 1), lying=1.0, species=m.get('species','deer'))


def draw_count(surf, font, count, x, y):
    if count <= 1:
        return
    img = font.render(str(count), True, (255, 255, 255))
    bg = font.render(str(count), True, (0, 0, 0))
    surf.blit(bg, (x + 1, y + 1))
    surf.blit(img, (x, y))


# --- deer ------------------------------------------------------------------------------------------------
def draw_deer(surf, sx, sy, T, coat, size, stag, m, walk_phase=0.0, moving=False, running=False,
              head_down=0.0, lying=0.0, tail_up=False, hunt_mark=False, face=None, species='deer'):
    if species != 'deer':
        return field_art.animal(surf,sx,sy,T,species,coat,size,m,walk_phase,moving,head_down,lying,hunt_mark,face)
    s = T / 32 * size * DEER_SCALE
    if lying < .5:
        shadow(surf, sx, sy, 30 * s, 8 * s, 60)
    else:
        shadow(surf, sx, sy - 2 * s, 34 * s, 10 * s, 50)
    dark = shade(coat, .72)
    lie = _ease(lying)
    body_y = -17 + 11 * lie
    ph = walk_phase * 2 * math.pi * (.55 if running else .8)
    amp = (.85 if running else .45) if moving else 0.0
    bob = (abs(math.sin(ph)) * 2.0 if running and moving else 0.0) * (1 - lie)
    by = body_y - bob

    def P(x, y):
        return (sx + x * s, sy + y * s)

    # Legs: four, far pair darker and drawn first. Lying: they stretch out to one side.
    legs = ((-8, 0.0, True), (7, math.pi, True), (-6, math.pi, False), (9, 0.0, False))
    for hx, off, far in legs:
        swing = math.sin(ph + off) * amp
        if lie > 0:
            # Collapsing: legs fold out from under the body, front legs forward, hind legs back.
            out = (1 if hx > 0 else -1) * m
            stand = (0.0, 1.0)
            flat = (out * (.92 if far else .8), .38 if far else .58)
            dx = stand[0] + (flat[0] - stand[0]) * lie
            dy = stand[1] + (flat[1] - stand[1]) * lie
            n = math.hypot(dx, dy) or 1.0
            dx, dy = dx / n, dy / n
            hip = P(m * hx * (1 - .2 * lie), by + 3)
            knee = (hip[0] + dx * 6 * s, hip[1] + dy * 6 * s)
            hoof = (knee[0] + dx * 7 * s, knee[1] + dy * 6 * s * (1 - .5 * lie))
        else:
            hip = P(m * hx, by + 3)
            knee = (hip[0] + m * math.sin(swing) * 6 * s, hip[1] + math.cos(swing) * 6 * s)
            bend = .5 if running and moving else .15
            hoof = (knee[0] + m * math.sin(swing - bend) * 7 * s, knee[1] + math.cos(swing - bend) * 7 * s)
        limb(surf, shade(dark, .8) if far else dark, [hip, knee, hoof], 2.2, s)
        pygame.draw.circle(surf, (40, 30, 24), hoof, max(1, 1.4 * s))

    # A rounded spotted flank, white flag and a neck that pivots at the shoulder.
    cream = (255, 232, 187)
    fur = mix(coat, (211, 116, 49), .47)
    b = field_art.Pen(surf, sx, sy + by*s, s, m)
    hd = _ease(max(head_down, lie))
    hx = 12 + hd*8
    hy = -10 + hd*(-by + 1.5)
    if tail_up and not lie:
        b.poly(cream, (-10,-3), (-13,-10), (-17,-12), (-16,-5), (-13,0))
    else:
        b.oval(cream,-12,-3,3.6,3)
    b.oval(fur,0,0,13,7.8)
    b.oval(cream,-.5,4.3,9,2.6,False)
    for u,v in ((-9,-2),(-6,-4),(-3,-2),(0,-4),(-6,.5)):
        b.oval(cream,u,v,1.2,1,False)
    for col,width in ((OUT,9),(fur,7.2)):
        b.line(col,(8,0),(hx,hy),width)
    b.line(cream,(10,2),(hx+1,hy+2),3)

    # Tilt the whole face as the muzzle approaches the grass.
    class Head(field_art.Pen):
        def p(self,x,y):
            return super().p(x*cosine-y*sine, x*sine+y*cosine)

    angle = .56*hd - .09 + lie*.24
    cosine, sine = math.cos(angle), math.sin(angle)
    h = Head(surf, *b.p(hx,hy), s, m)
    if stag:
        for d in (-1,1):
            branch = [(3*d,-6),(7*d,-12),(8*d,-18)]
            forks = [branch, [(6*d,-11),(11*d,-13),(12*d,-16)],
                     [(7*d,-14),(4*d,-17)]]
            for color,width in ((OUT,3.4),((236,196,132),1.65)):
                for twig in forks:
                    limb(surf,color,[h.p(*pt) for pt in twig],width,s,outline=False)
    for d in (-1,1):
        h.poly(fur,(d*4,-5),(d*8,-10),(d*14,-11),(d*12,-5),(d*6,-2))
        h.poly((240,154,117),(d*6,-5),(d*12,-9),(d*10,-5),ink=False)
    h.oval(fur,0,0,8.7,8.6)
    h.oval(cream,3,4,6.5,4.2,False)
    h.oval(OUT,7,3,2.8,2.1,False)
    h.oval((150,120,97),7.6,2.4,.8,.5,False)
    h.line(OUT,(2,6),(5,6),1)
    if face == 'dead':
        h.oval((222,93,110),4,8,1.6,2.5)
    for x in (-2.6,3):
        if face in ('dead','ouch'):
            for d in (-1,1):
                h.line(OUT,(x-2,-1+d*2),(x+2,-1-d*2 if face=='dead' else -1),1.4)
            continue
        h.oval((255,253,242),x,-1.4,2.8,3.5)
        if face == 'dazed':
            pygame.draw.circle(surf,OUT,h.p(x,-1.4),max(1,round(1.8*s)),max(1,round(.8*s)))
        else:
            h.oval(OUT,x+.8,-1.3+hd*.8,1.2,1.45,False)
    if hunt_mark:
        c = P(0, by - 4)
        r = 16 * s
        pygame.draw.circle(surf, (230, 60, 50), c, r, max(1, int(2 * s)))
        for a in range(4):
            ang = a * math.pi / 2
            pygame.draw.line(surf, (230, 60, 50), (c[0] + math.cos(ang) * r * .6, c[1] + math.sin(ang) * r * .6),
                             (c[0] + math.cos(ang) * r * 1.25, c[1] + math.sin(ang) * r * 1.25), max(1, int(2 * s)))


def draw_tool_item(surf, kind, cx, cy, s):
    """A tool lying on the ground, drawn on a slant so it reads at a glance."""
    blade = (196, 204, 214)
    if kind == 'rifle':
        a, g, e = (cx - 11 * s, cy + 4 * s), (cx - 2 * s, cy + 1 * s), (cx + 12 * s, cy - 3 * s)
        pygame.draw.line(surf, INK, a, e, max(2, int(4 * s)))
        pygame.draw.line(surf, (124, 84, 50), a, g, max(2, int(3 * s)))
        pygame.draw.line(surf, (110, 112, 122), g, e, max(1, int(1.8 * s)))
        return
    if kind == 'hoe':
        a, e = (cx - 10 * s, cy + 6 * s), (cx + 8 * s, cy - 6 * s)
        pygame.draw.line(surf, INK, a, e, max(2, int(3.4 * s)))
        pygame.draw.line(surf, (150, 108, 64), a, e, max(1, int(2.0 * s)))
        br = pygame.Rect(0, 0, 7 * s, 4.5 * s)
        br.midtop = (e[0] + 1 * s, e[1] - 1 * s)
        pygame.draw.rect(surf, INK, br.inflate(2, 2))
        pygame.draw.rect(surf, blade, br)
        return
    if kind == 'sledgehammer':
        a, e = (cx - 11 * s, cy + 6 * s), (cx + 7 * s, cy - 5 * s)
        pygame.draw.line(surf, INK, a, e, max(2, int(3.6 * s)))
        pygame.draw.line(surf, (150, 108, 64), a, e, max(1, int(2.2 * s)))
        draw_hammer_head(surf, e, (.85, -.53), s)
        return
    if kind == 'knife':
        a, g, e = (cx - 6 * s, cy + 3 * s), (cx - 1 * s, cy + 1 * s), (cx + 7 * s, cy - 2.5 * s)
        pygame.draw.line(surf, INK, a, e, max(2, int(3.2 * s)))
        pygame.draw.line(surf, (70, 50, 36), a, g, max(1, int(2.2 * s)))
        pygame.draw.line(surf, (226, 230, 236), g, e, max(1, int(1.8 * s)))
        return
    a, e = (cx - 8 * s, cy + 6 * s), (cx + 6 * s, cy - 6 * s)
    pygame.draw.line(surf, INK, a, e, max(2, int(3.6 * s)))
    pygame.draw.line(surf, (150, 108, 64), a, e, max(1, int(2.2 * s)))
    dx, dy = .76, -.65
    px, py = -dy, dx
    if kind == 'pickaxe':
        pts = [(e[0] + (px * 6.5 * u - dx * 3 * u * u) * s, e[1] + (py * 6.5 * u - dy * 3 * u * u) * s)
               for u in (-1, -.5, 0, .5, 1)]
        pygame.draw.lines(surf, INK, False, pts, max(3, int(4.4 * s)))
        pygame.draw.lines(surf, blade, False, pts, max(1, int(2.4 * s)))
    else:
        pts = [(e[0] + (dx * d + px * o) * s, e[1] + (dy * d + py * o) * s) for d, o in ((-2, 0), (1.5, 0), (3.5, 6.5), (-4, 6.5))]
        pygame.draw.polygon(surf, INK, pts)
        pygame.draw.polygon(surf, blade, [((x - e[0]) * .78 + e[0], (y - e[1]) * .78 + e[1]) for x, y in pts])


def draw_hammer_head(surf, e, d, s, scale=1.0):
    """A big blocky sledgehammer head across the handle end e; d is the handle direction (unit)."""
    dx, dy = d
    px, py = -dy, dx
    hw, hl = 3.6 * s * scale, 6.8 * s * scale      # half width along the handle, half length across it
    pts = [(e[0] + px * hl + dx * hw, e[1] + py * hl + dy * hw), (e[0] - px * hl + dx * hw, e[1] - py * hl + dy * hw),
           (e[0] - px * hl - dx * hw, e[1] - py * hl - dy * hw), (e[0] + px * hl - dx * hw, e[1] + py * hl - dy * hw)]
    pygame.draw.polygon(surf, (74, 76, 86), pts)
    pygame.draw.polygon(surf, INK, pts, max(1, int(1.6 * s)))
    # a light bevel along one face and dark end caps
    pygame.draw.line(surf, (150, 154, 166), pts[0], pts[1], max(1, int(1.4 * s)))
    for a, b in ((pts[0], pts[3]), (pts[1], pts[2])):
        pygame.draw.line(surf, (44, 44, 52), a, b, max(2, int(2.4 * s)))
