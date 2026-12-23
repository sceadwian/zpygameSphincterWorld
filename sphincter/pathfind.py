"""A* on the tile grid (8 directions, no corner cutting) and a rock line-of-sight test."""
import heapq
import math

SQ2 = math.sqrt(2)
DIRS = ((1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
        (1, 1, SQ2), (1, -1, SQ2), (-1, 1, SQ2), (-1, -1, SQ2))


def _octile(ax, ay, bx, by):
    dx, dy = abs(ax - bx), abs(ay - by)
    return max(dx, dy) + (SQ2 - 1) * min(dx, dy)


def find_path(world, start, goals, limit=25000, wildlife=False):
    """Tiles from the one after start to a goal tile, [] if already there, None if no route."""
    goals = set(goals)
    if not goals:
        return None
    if start in goals:
        return []
    near = list(goals)[:12]

    def h(x, y):
        return min(_octile(x, y, gx, gy) for gx, gy in near) if len(goals) <= 12 else 0.0

    passable = world.animal_passable if wildlife else world.passable
    roads = world.roads
    heap = [(h(*start), 0.0, start)]
    came = {start: None}
    cost = {start: 0.0}
    expanded = 0
    while heap:
        f, g, node = heapq.heappop(heap)
        if node in goals:
            path = []
            while node != start:
                path.append(node)
                node = came[node]
            path.reverse()
            return path
        if g > cost[node]:
            continue
        expanded += 1
        if expanded > limit:
            return None
        x, y = node
        for dx, dy, step in DIRS:
            nx, ny = x + dx, y + dy
            if not passable(nx, ny):
                continue
            if dx and dy and not (passable(x + dx, y) and passable(x, y + dy)):
                continue
            ng = g + step / roads.get(world.idx(x,y),1.)
            nxt = (nx, ny)
            if ng < cost.get(nxt, 1e18):
                cost[nxt] = ng
                came[nxt] = node
                heapq.heappush(heap, (ng + h(nx, ny) / (1.4 if roads else 1.), ng, nxt))
    return None


def line_of_sight(world, x0, y0, x1, y1):
    """True when no rock tile lies between two points (in tile units)."""
    d = math.hypot(x1 - x0, y1 - y0)
    n = max(1, int(d * 4))
    end = (int(x1), int(y1))
    for k in range(1, n):
        t = k / n
        tx, ty = int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t)
        if (tx, ty) != end and world.is_rock(tx, ty):
            return False
    return True
