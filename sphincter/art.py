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
from .tiles import GRASS, SOIL, FLOOR, CAVE, WATER, STONE, LIMESTONE, IRON, COAL, COPPER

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
ROCK_BASE = {STONE: (126, 124, 118), LIMESTONE: (200, 190, 158), IRON: (126, 124, 118), COAL: (120, 118, 114),
             COPPER: (126, 124, 118)}
ORE_SPOTS = {IRON: ((172, 94, 56), (128, 66, 40)), COAL: ((30, 28, 30), (52, 50, 54)),
             COPPER: ((56, 160, 132), (196, 116, 62))}
UNKNOWN = (96, 91, 86)       # unexplored mountain rock: no seams shown


class TileArt:
    """Builds and caches one surface per (kind, variant, face) at the current tile size."""

    def __init__(self):
        self.cache = {}
        self.T = None

    def get(self, kind, variant, T, face=False, revealed=True):
        if T != self.T:
            self.cache.clear()
            self.T = T
        key = (kind if revealed else -1, variant, face)
        img = self.cache.get(key)
        if img is None:
            img = self._build(key[0], variant, T, face)
            self.cache[key] = img
        return img

    def _build(self, kind, variant, T, face):
        s = T / 32
        img = pygame.Surface((T, T))
        rng = random.Random(kind * 977 + variant * 31 + 5)
        px = max(1, int(round(s * 1.5)))

        def specks(n, colors, size=px):
            for _ in range(n):
                img.fill(rng.choice(colors), (rng.randrange(0, max(1, T - size)), rng.randrange(0, max(1, T - size)),
                                              size, size))

        if kind == GRASS:
            base = mix((86, 138, 60), (98, 146, 64), variant / 3)
            img.fill(base)
            specks(int(10 * s * s) + 6, (shade(base, .85), shade(base, 1.12)), max(1, int(2 * s)))
            for _ in range(7):
                x, y = rng.randrange(1, T - 1), rng.randrange(int(4 * s), T)
                pygame.draw.line(img, shade(base, .72), (x, y), (x + rng.choice((-1, 0, 1)) * s, y - 4 * s), max(1, int(s)))
        elif kind == SOIL:
            base = mix((108, 80, 52), (116, 86, 56), variant / 3)
            img.fill(base)
            specks(int(14 * s * s) + 8, (shade(base, .8), shade(base, 1.15), (130, 100, 66)))
        elif kind in (FLOOR, CAVE):
            base = (96, 90, 82) if kind == FLOOR else (82, 78, 74)
            img.fill(base)
            specks(int(12 * s * s) + 8, (shade(base, .82), shade(base, 1.12)))
            if kind == CAVE:
                for _ in range(3):
                    r = rng.uniform(3, 7) * s
                    pygame.draw.circle(img, shade(base, .9), (rng.uniform(0, T), rng.uniform(0, T)), r)
            pygame.draw.rect(img, shade(base, .88), img.get_rect(), max(1, int(s)))
        elif kind == WATER:
            base = (58, 108, 166)
            img.fill(base)
            for _ in range(3):
                y = rng.uniform(4, T - 4)
                x = rng.uniform(0, T * .6)
                pygame.draw.line(img, (92, 146, 200), (x, y), (x + rng.uniform(5, 11) * s, y), max(1, int(s)))
        elif kind == -1:
            img.fill(UNKNOWN)
            for _ in range(4):
                r = rng.uniform(4, 9) * s
                pygame.draw.circle(img, shade(UNKNOWN, rng.uniform(.9, 1.06)), (rng.uniform(0, T), rng.uniform(0, T)), r)
            specks(int(8 * s * s) + 6, (shade(UNKNOWN, .86), shade(UNKNOWN, 1.1)), max(1, int(2 * s)))
        else:
            base = ROCK_BASE[kind]
            img.fill(base)
            for _ in range(5):
                r = rng.uniform(3, 8) * s
                pygame.draw.circle(img, shade(base, rng.uniform(.88, 1.08)), (rng.uniform(0, T), rng.uniform(0, T)), r)
            specks(int(10 * s * s) + 6, (shade(base, .78), shade(base, 1.15)))
            for _ in range(2):
                x, y = rng.uniform(0, T), rng.uniform(0, T)
                pts = [(x, y)]
                for _ in range(3):
                    x += rng.uniform(-5, 5) * s
                    y += rng.uniform(2, 6) * s
                    pts.append((x, y))
                pygame.draw.lines(img, shade(base, .7), False, pts, max(1, int(s)))
            if kind in ORE_SPOTS:
                c1, c2 = ORE_SPOTS[kind]
                for _ in range(7):
                    cx, cy = rng.uniform(3 * s, T - 3 * s), rng.uniform(3 * s, T - 3 * s)
                    r = rng.uniform(1.6, 3.4) * s
                    pygame.draw.circle(img, c1, (cx, cy), r)
                    pygame.draw.circle(img, c2, (cx + r * .3, cy + r * .3), r * .5)
            pygame.draw.line(img, shade(base, 1.18), (0, 0), (T, 0), max(1, int(2 * s)))
        if face:
            # The south side of a rock block: a darker cliff face gives the mountain some height.
            base = ROCK_BASE.get(kind, UNKNOWN)
            fh = int(T * .32)
            pygame.draw.rect(img, shade(base, .62), (0, T - fh, T, fh))
            for k in range(5):
                x = rng.uniform(0, T)
                pygame.draw.line(img, shade(base, .5), (x, T - fh), (x + rng.uniform(-2, 2) * s, T), max(1, int(s)))
            pygame.draw.line(img, shade(base, .45), (0, T - fh), (T, T - fh), max(1, int(s)))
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
    n = 1 + int(frac * 5)
    for _ in range(n):
        cx, cy = x + rng.uniform(.2, .8) * T, y + rng.uniform(.2, .8) * T
        pts = [(cx, cy)]
        for _ in range(3):
            cx += rng.uniform(-7, 7) * s * frac
            cy += rng.uniform(-7, 7) * s * frac
            pts.append((cx, cy))
        pygame.draw.lines(surf, (30, 28, 26), False, pts, max(1, int(1.5 * s)))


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
PINE = ((38, 66, 52), (52, 86, 64), (74, 108, 78))          # shadow, body, highlight
LEAF_SETS = (((70, 84, 46), (92, 108, 58), (124, 136, 74)),   # olive
             ((104, 70, 40), (140, 96, 50), (176, 128, 66)),   # rust
             ((56, 78, 50), (76, 102, 62), (104, 130, 80)))    # sage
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
    pygame.draw.circle(surf, shade(color, 1.2), (cx - r * .3, cy - r * .3), r * .3)
    if spots:
        for _ in range(3):
            pygame.draw.circle(surf, rng.choice(spots), (cx + rng.uniform(-.5, .5) * r, cy + rng.uniform(-.4, .4) * r),
                               max(1, r * .2))


ITEM_COLORS = {'stone': ((128, 126, 120), None), 'limestone': ((204, 194, 160), None),
               'iron_ore': ((118, 114, 108), ((176, 96, 56), (140, 70, 40))),
               'coal': ((36, 34, 38), ((70, 70, 78),)), 'copper_ore': ((118, 120, 110), ((60, 166, 136), (200, 120, 64)))}


def draw_item(surf, kind, count, cx, cy, T, meta=None, now=0.0):
    """cx, cy: centre of where the item sits on screen."""
    s = T / 32
    if kind in ITEM_COLORS:
        color, spots = ITEM_COLORS[kind]
        n = 1 if count <= 1 else (2 if count < 6 else 3)
        offs = ((0, 0), (-5, 3), (5, 2))
        r = (7 if kind in ('stone', 'limestone') else 5) * s
        for k in range(n):
            _rock_lump(surf, cx + offs[k][0] * s, cy + offs[k][1] * s, r, color, hash((kind, k)) & 0xffff, spots)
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
                  m.get('facing', 1), lying=1.0)


def draw_count(surf, font, count, x, y):
    if count <= 1:
        return
    img = font.render(str(count), True, (255, 255, 255))
    bg = font.render(str(count), True, (0, 0, 0))
    surf.blit(bg, (x + 1, y + 1))
    surf.blit(img, (x, y))


# --- deer ------------------------------------------------------------------------------------------------
def draw_deer(surf, sx, sy, T, coat, size, stag, m, walk_phase=0.0, moving=False, running=False,
              head_down=0.0, lying=0.0, tail_up=False, hunt_mark=False, face=None):
    s = T / 32 * size * DEER_SCALE
    if lying < .5:
        shadow(surf, sx, sy, 30 * s, 8 * s, 60)
    else:
        shadow(surf, sx, sy - 2 * s, 34 * s, 10 * s, 50)
    belly = mix(coat, (236, 222, 198), .55)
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

    # Body
    rect = pygame.Rect(0, 0, 27 * s, 12 * s)
    rect.center = P(0, by)
    pygame.draw.ellipse(surf, OUT, rect.inflate(2, 2))
    pygame.draw.ellipse(surf, coat, rect)
    belly_r = pygame.Rect(0, 0, 19 * s, 5 * s)
    belly_r.center = P(0, by + 3.2)
    pygame.draw.ellipse(surf, belly, belly_r)
    pygame.draw.ellipse(surf, shade(coat, 1.12), (rect.x + 4 * s, rect.y + 1.5 * s, 15 * s, 3.5 * s))

    # Tail: a white flag when running.
    tail = P(-m * 13, by - 2)
    if tail_up and lie == 0:
        pygame.draw.polygon(surf, OUT, [tail, P(-m * 16, by - 8), P(-m * 12, by - 7)])
        pygame.draw.polygon(surf, (246, 244, 236), [tail, P(-m * 15.5, by - 7.5), P(-m * 12.5, by - 6.5)])
    else:
        pygame.draw.circle(surf, (236, 230, 214), tail, 2.2 * s)

    # Neck and head (lowered while grazing, on the ground when dead).
    hd = max(head_down, lie)
    up = (14, by - 12)
    down = (17, -5) if lie == 0 else (19, by + 4)
    hx = up[0] + (down[0] - up[0]) * hd
    hy = up[1] + (down[1] - up[1]) * hd
    neck = [P(m * 7, by - 4), P(m * 12, by + 1), P(m * (hx - 1), hy + 3), P(m * (hx - 3), hy - 1)]
    pygame.draw.polygon(surf, OUT, neck)
    pygame.draw.polygon(surf, coat, neck)
    pygame.draw.lines(surf, OUT, True, neck, max(1, int(s)))
    head = pygame.Rect(0, 0, 10 * s, 6.5 * s)
    head.center = P(m * (hx + 1.5), hy)
    pygame.draw.ellipse(surf, OUT, head.inflate(2, 2))
    pygame.draw.ellipse(surf, coat, head)
    pygame.draw.circle(surf, (40, 30, 26), P(m * (hx + 6), hy + 1), max(1, 1.5 * s))
    ex, ey = P(m * (hx + 1.8), hy - 1)
    if face == 'dead':
        # X eye and a floppy tongue.
        r = 1.6 * s
        pygame.draw.line(surf, (20, 16, 14), (ex - r, ey - r), (ex + r, ey + r), max(1, int(1.1 * s)))
        pygame.draw.line(surf, (20, 16, 14), (ex - r, ey + r), (ex + r, ey - r), max(1, int(1.1 * s)))
        tip = P(m * (hx + 5.5), hy + 4.5)
        pygame.draw.line(surf, OUT, P(m * (hx + 4.5), hy + 2), tip, max(2, int(2.8 * s)))
        pygame.draw.line(surf, (226, 96, 120), P(m * (hx + 4.5), hy + 2), tip, max(1, int(1.8 * s)))
    elif face == 'dazed':
        for k in range(3):
            a = k * 2.1
            pygame.draw.circle(surf, (20, 16, 14), (ex + math.cos(a) * .6 * s * k, ey + math.sin(a) * .6 * s * k),
                               max(1, .55 * s))
        pygame.draw.circle(surf, (20, 16, 14), (ex, ey), max(2, 1.8 * s), max(1, int(.6 * s)))
    elif face == 'ouch':
        pygame.draw.line(surf, (20, 16, 14), (ex - 1.6 * s, ey - 1 * s), (ex + 1.4 * s, ey), max(1, int(1.1 * s)))
        pygame.draw.line(surf, (20, 16, 14), (ex - 1.6 * s, ey + 1 * s), (ex + 1.4 * s, ey), max(1, int(1.1 * s)))
    else:
        pygame.draw.circle(surf, (20, 16, 14), (ex, ey), max(1, 1.1 * s))
    ear = [P(m * (hx - 1), hy - 2), P(m * (hx - 5), hy - 7), P(m * (hx - 2.5), hy - 2)]
    pygame.draw.polygon(surf, OUT, ear)
    pygame.draw.polygon(surf, shade(coat, .9), ear)
    if stag:
        base = P(m * (hx - .5), hy - 3)
        beam = P(m * (hx - 3.5), hy - 13)
        pygame.draw.line(surf, (214, 196, 160), base, beam, max(1, int(1.8 * s)))
        for f, dx, dy in ((.35, 4, -3), (.65, 3.5, -4), (1.0, -1, -3)):
            p = (base[0] + (beam[0] - base[0]) * f, base[1] + (beam[1] - base[1]) * f)
            pygame.draw.line(surf, (214, 196, 160), p, (p[0] + m * dx * s, p[1] + dy * s), max(1, int(1.4 * s)))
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
