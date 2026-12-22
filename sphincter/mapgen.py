"""Map generator (v0.2: full 250 x 250 size).

About half the map is mountain (stone and limestone, seams of iron, coal and copper, scattered caves); the
open ground is mostly flat grass with woodland patches, lakes, fertile soil and deer meadows. The crew
starts a few tiles from a mountain face with soil, a lake, trees and a coal/iron/copper seam close by.
The same seed always gives the same map, and some map edge is always reachable from the start.
"""
import math
import random
from collections import deque

from .tiles import GRASS, SOIL, CAVE, WATER, STONE, LIMESTONE, IRON, COAL, COPPER, ROCKS

MOUNTAIN_SHARE = .47


def _hash(ix, iy, seed):
    n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return (n ^ (n >> 16)) / 4294967296.0


def _smooth(t):
    return t * t * (3 - 2 * t)


def vnoise(x, y, seed):
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = _smooth(x - ix), _smooth(y - iy)
    a, b = _hash(ix, iy, seed), _hash(ix + 1, iy, seed)
    c, d = _hash(ix, iy + 1, seed), _hash(ix + 1, iy + 1, seed)
    return (a + (b - a) * fx) * (1 - fy) + (c + (d - c) * fx) * fy


def fbm(x, y, seed, octaves=3):
    total, amp, norm = 0.0, 1.0, 0.0
    for o in range(octaves):
        total += vnoise(x * 2 ** o, y * 2 ** o, seed + o * 101) * amp
        norm += amp
        amp *= .5
    return total / norm


def field(w, h, scale, seed, octaves=3, step=4):
    """fbm sampled every `step` tiles and blended between (fast enough for big maps)."""
    gw, gh = w // step + 2, h // step + 2
    grid = [[fbm(gx * step * scale, gy * step * scale, seed, octaves) for gx in range(gw)] for gy in range(gh)]
    out = [0.0] * (w * h)
    for y in range(h):
        gy, fy = divmod(y, step)
        fy /= step
        r0, r1 = grid[gy], grid[gy + 1]
        for x in range(w):
            gx, fx = divmod(x, step)
            fx /= step
            a = r0[gx] + (r0[gx + 1] - r0[gx]) * fx
            b = r1[gx] + (r1[gx + 1] - r1[gx]) * fx
            out[y * w + x] = a + (b - a) * fy
    return out


def generate(seed, w, h):
    rng = random.Random(seed)
    tiles = bytearray([GRASS]) * (w * h)

    def inside(x, y):
        return 0 <= x < w and 0 <= y < h

    def rock(x, y):
        return inside(x, y) and tiles[y * w + x] in ROCKS

    def put(x, y, kind):
        if inside(x, y):
            tiles[y * w + x] = kind

    # --- mountains: the top ~47% of a low-frequency noise field, kept off a margin of the west edge ---
    big = field(w, h, .016, seed + 3, 4, 4)
    rough = field(w, h, .09, seed + 9, 2, 2)
    height = [0.0] * (w * h)
    for y in range(h):
        for x in range(w):
            i = y * w + x
            edge = min(x, y, w - 1 - x, h - 1 - y)
            height[i] = big[i] + (rough[i] - .5) * .14 - (.35 if x < 12 else 0) - .12 * max(0, 1 - edge / 10)
    cut = sorted(height)[int(len(height) * (1 - MOUNTAIN_SHARE))]
    lime = field(w, h, .05, seed + 17, 3, 4)
    for i, v in enumerate(height):
        if v >= cut:
            tiles[i] = LIMESTONE if lime[i] > .57 else STONE

    rock_tiles = [i for i in range(w * h) if tiles[i] in ROCKS]

    def vein(kind, x, y, length):
        for _ in range(length):
            if rock(x, y):
                put(x, y, kind)
                if rng.random() < .4 and rock(x, y + 1):
                    put(x, y + 1, kind)
            x += rng.choice((1, 1, 0, -1))
            y += rng.choice((-1, 0, 1))

    # --- ore seams scattered through all the rock ---
    for kind, count in ((IRON, 70), (COAL, 70), (COPPER, 45)):
        for _ in range(count):
            i = rng.choice(rock_tiles)
            vein(kind, i % w, i // w, rng.randrange(6, 15))

    # --- caves: open pockets deep in the rock ---
    for _ in range(14):
        for _ in range(30):
            i = rng.choice(rock_tiles)
            x, y = i % w, i // w
            if all(rock(x + dx, y + dy) for dx in (-3, 0, 3) for dy in (-3, 0, 3)):
                break
        for _ in range(rng.randrange(25, 70)):
            if rock(x, y) and all(inside(x + dx, y + dy) for dx in (-1, 1) for dy in (-1, 1)):
                put(x, y, CAVE)
            x += rng.choice((-1, 0, 1))
            y += rng.choice((-1, 0, 1))

    # --- distance from rock over open ground (for picking the start) ---
    dist = [-1] * (w * h)
    q = deque()
    for i in range(w * h):
        if tiles[i] in ROCKS:
            dist[i] = 0
            q.append(i)
    while q:
        i = q.popleft()
        x, y = i % w, i // w
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if inside(nx, ny) and dist[ny * w + nx] < 0:
                dist[ny * w + nx] = dist[i] + 1
                q.append(ny * w + nx)

    # Start: an open spot 5-7 tiles from a face, with a clear 11 x 9 area, nearest the map centre.
    best = None
    for y in range(10, h - 10):
        for x in range(10, w - 10):
            i = y * w + x
            if not 5 <= dist[i] <= 7:
                continue
            d = math.hypot(x - w / 2, y - h / 2)
            if best is not None and d >= best[0]:
                continue
            if all(dist[(y + dy) * w + x + dx] >= 2 for dy in range(-4, 5) for dx in range(-5, 6)):
                best = (d, x, y)
    sx, sy = (best[1], best[2]) if best else (w // 2, h // 2)

    def open_share(cx, cy, rx, ry):
        n = ok = 0
        for y in range(cy - ry, cy + ry + 1):
            for x in range(cx - rx, cx + rx + 1):
                n += 1
                ok += inside(x, y) and tiles[y * w + x] not in ROCKS and math.hypot(x - sx, y - sy) > 6
        return ok / max(1, n)

    def blob(cx, cy, rx, ry, kind, nseed):
        for y in range(cy - ry - 2, cy + ry + 3):
            for x in range(cx - rx - 2, cx + rx + 3):
                if not inside(x, y) or tiles[y * w + x] in ROCKS or math.hypot(x - sx, y - sy) < 5:
                    continue
                d = math.hypot((x - cx) / rx, (y - cy) / ry) + (vnoise(x * .3, y * .3, nseed) - .5) * .5
                if d < 1:
                    put(x, y, kind)

    def place_near(radius_min, radius_max, rx, ry, tries=60):
        best_c = None
        for _ in range(tries):
            a = rng.uniform(0, 2 * math.pi)
            r = rng.uniform(radius_min, radius_max)
            cx, cy = int(sx + math.cos(a) * r), int(sy + math.sin(a) * r)
            share = open_share(cx, cy, rx, ry)
            if best_c is None or share > best_c[0]:
                best_c = (share, cx, cy)
        return best_c[1], best_c[2]

    # Home soil and lake near the start, more of each across the map.
    soil_c = place_near(9, 13, 7, 5)
    blob(*soil_c, 7, 5, SOIL, seed + 5)
    lake_c = place_near(15, 22, 7, 5)
    blob(*lake_c, 7, 5, WATER, seed + 6)
    open_tiles = [i for i in range(w * h) if tiles[i] not in ROCKS]
    for k in range(10):
        i = rng.choice(open_tiles)
        blob(i % w, i // w, rng.randrange(4, 9), rng.randrange(3, 7), SOIL, seed + 40 + k)
    for k in range(9):
        i = rng.choice(open_tiles)
        blob(i % w, i // w, rng.randrange(4, 11), rng.randrange(3, 8), WATER, seed + 60 + k)

    # A coal, iron and copper seam on the face near the start, so the crew can reach all three.
    for k, kind in enumerate((COAL, IRON, COPPER)):
        a = rng.uniform(0, 2 * math.pi)
        for r in range(4, 40):
            x, y = int(sx + math.cos(a + k * 2.1) * r), int(sy + math.sin(a + k * 2.1) * r)
            if rock(x, y):
                vein(kind, x, y, 8)
                break

    stockpile = [(x, y) for x in range(sx, sx + 5) for y in range(sy - 1, sy + 2)
                 if inside(x, y) and tiles[y * w + x] not in ROCKS and tiles[y * w + x] != WATER]

    # Deer meadows: open grass 25-80 tiles from the start, nearest first.
    meadows = []
    for _ in range(300):
        i = rng.choice(open_tiles)
        x, y = i % w, i // w
        d = math.hypot(x - sx, y - sy)
        if 25 < d < 80 and tiles[i] == GRASS and dist[i] > 6 and all(math.hypot(x - mx, y - my) > 25 for mx, my in meadows):
            meadows.append((x, y))
        if len(meadows) >= 6:
            break
    meadows.sort(key=lambda m: math.hypot(m[0] - sx, m[1] - sy))

    # Trees: woodland patches over the open ground.
    wood = field(w, h, .04, seed + 21, 3, 4)
    trees = {}
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            i = y * w + x
            if tiles[i] != GRASS or wood[i] < .55:
                continue
            if abs(x - sx) < 7 and abs(y - sy) < 6:
                continue
            if any(math.hypot(x - mx, y - my) < 7 for mx, my in meadows):
                continue
            if any(rock(x + dx, y + dy) or tiles[(y + dy) * w + x + dx] == WATER
                   for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                continue
            if rng.random() < (wood[i] - .5) * 1.4:
                trees[i] = rng.uniform(.8, 1.2)

    # Make sure some map edge can be walked to from the start: if not, cut a lane west.
    def open_tile(x, y):
        return tiles[y * w + x] not in ROCKS and tiles[y * w + x] != WATER and (y * w + x) not in trees

    seen = {(sx, sy)}
    q = deque([(sx, sy)])
    reached = False
    while q:
        x, y = q.popleft()
        if x in (0, w - 1) or y in (0, h - 1):
            reached = True
            break
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if inside(nx, ny) and (nx, ny) not in seen and open_tile(nx, ny):
                seen.add((nx, ny))
                q.append((nx, ny))
    if not reached:
        for x in range(0, sx + 1):
            trees.pop(sy * w + x, None)
            if tiles[sy * w + x] in ROCKS or tiles[sy * w + x] == WATER:
                put(x, sy, GRASS)

    return {'tiles': tiles, 'trees': trees, 'start': (sx, sy), 'stockpile': stockpile,
            'meadows': meadows or [(max(3, sx - 26), sy)], 'soil': soil_c}
