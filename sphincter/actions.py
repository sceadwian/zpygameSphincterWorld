"""What the right-click menu offers for the thing under the mouse. Each choice is (label, function)."""
import math

from . import haul, yard
from .combat import MELEE
from .tiles import ITEMS, ROCKS, ROCK_DROP, SOURCES, TOOLS

AMOUNTS = (5, 10, 20, 40)
LITRES = (20, 60, 120, 240)
ENDLESS = yard.ENDLESS
BATCHES = (1, 5, 10, 20)


def cart_at(w, wx, wy):
    near = [v for v in w.carts if abs(wx-v.x) < .7 and v.y-.85 < wy < v.y+.4]
    return min(near, key=lambda v: math.dist((v.x, v.y), (wx, wy)), default=None)


def request(w, i, n, who):
    """Ask for an amount from a pit, seep, shore, hive or rubber tree. Asking again adds to it."""
    kind = w.source(i)
    tool = SOURCES[kind][1]
    r = w.requests.get(i)
    if r and n < ENDLESS and r['left'] < ENDLESS//2:
        r['left'] += n
        r['total'] += n
        r['who'] = who
    elif r:
        r.update(left=n, total=n, who=who)
    else:
        w.requests[i] = {'left': n, 'total': n, 'who': who}
    w.unreachable.pop(('source', i), None)
    if tool and not any(c.hand == tool for c in w.colonists) and not any(st.kind == tool for st in w.items.values()):
        w.say(f'That needs a {tool}, and there is none')
    if who:
        who.give_order(w, 'dig', i)
    name = ITEMS[kind]['name'].lower()
    amount = name + ' until you say stop' if n >= ENDLESS else f'{n} {name}'
    w.say(f'{who.short if who else "Someone"} will collect {amount}')


def send(w, cart, who):
    """The player moves a cart on, however full it is."""
    cart.go = True
    w.unreachable.pop(('cart', cart.name), None)
    if cart.driver is None and who:
        who.give_order(w, 'bring', cart)
    elif cart.driver is not None and cart.driver.manual:
        cart.driver.give_order(w, 'bring', cart)
    w.say(f'{cart.name} goes to storage now')


def patch(w, i, n):
    """Up to n revealed tiles of the same rock, spreading out from tile i."""
    kind, seen, queue = w.tiles[i], {i}, [i]
    for k in queue:
        if len(queue) >= n:
            break
        x, y = w.xy(k)
        for a, b in ((x+1, y), (x-1, y), (x, y+1), (x, y-1), (x+1, y+1), (x-1, y-1), (x+1, y-1), (x-1, y+1)):
            if w.inside(a, b):
                j = w.idx(a, b)
                if j not in seen and w.tiles[j] == kind and w.revealed[j]:
                    seen.add(j)
                    queue.append(j)
    return queue[:n]


def mark(w, who, marks, tiles, key, order, first, tool):
    for i in tiles:
        marks.add(i)
        w.unreachable.pop((key, i), None)
    if who and who.hand == tool:
        who.give_order(w, order, first)
    elif not any(c.hand == tool for c in w.colonists):
        w.say(f'Marked. Nobody holds the {tool} yet (select someone, then Main hand)')
    else:
        w.say('Marked for whoever holds the ' + tool)


def options(w, c, wx, wy, target=None, anyone=False):
    """(title, choices) for the spot, or None when a plain right-click should just do the obvious thing."""
    who = None if anyone else c
    name = who.short if who else 'anyone'
    cart = cart_at(w, wx, wy)
    if cart:
        st = cart.stack()
        out = []
        if st:
            out.append((f'Take it to storage now ({cart.load():.0%} full)', lambda: send(w, cart, c)))
            out.append(('Tip the load out here', lambda: haul.tip(w, cart)))
        if c and cart.driver is None:
            out.append((f'{c.short} drives it', lambda: c.give_order(w, 'drive', cart)))
        if cart.driver is not None and cart.driver.manual:
            d = cart.driver
            out.append(('Park it here', lambda: (setattr(d, 'manual', False), d.cancel(w))))
        what = f'{st.count} {ITEMS[st.kind]["name"].lower()}' if st else 'empty'
        return (f'{cart.name}: {what}', out) if out else None
    if c and c.cart and c.manual:
        return None                         # driving: right-click goes there or loads, as before
    if target is not None:
        if getattr(target, 'is_dummy', False):
            return None
        out = []
        if c and (c.hand == 'rifle' or c.hand in MELEE):
            out.append((f'{c.short} hunts it', lambda: c.give_order(w, 'hunt', target)))
        if c and target.species in ('cow', 'goat') and c.hand == 'bucket':
            out.insert(0, (f'{c.short} milks it', lambda: c.give_order(w, 'milk', target)))
        out.append(('Unmark it' if target.hunt_mark else 'Mark it for hunting',
                    lambda: setattr(target, 'hunt_mark', not target.hunt_mark)))
        return target.label.capitalize(), out
    x, y = int(math.floor(wx)), int(math.floor(wy))
    if not w.inside(x, y):
        return None
    i = w.idx(x, y)
    swap = [(f'Who: {name}  (click for {"anyone" if who else c.short})', 'who')] if c else []
    if i in w.fixtures:
        return fixture(w, c, who, w.benches.get(i, w.tank_tiles.get(i,i)), swap)
    source = w.source(i)
    if source == 'water' and i not in w.shore and w.shore:
        i = min(w.shore, key=lambda k: math.dist(w.xy(k), (x, y)))      # fetch it from the nearest bank
    if source:
        title, tool = SOURCES[source]
        out = []
        if tool:
            unit = ' L' if source in haul.LIQUIDS else ''
            verb = 'Collect' if source in haul.LIQUIDS else 'Shovel'
            for n in LITRES if source in haul.LIQUIDS else AMOUNTS:
                kg = n*ITEMS[source]['kg']
                fits = [v.name.lower() for v in sorted(w.carts, key=lambda v: v.capacity)
                        if v.tank == (source in haul.LIQUIDS) and kg >= haul.FULL*v.capacity]
                out.append((f'{verb} {n}{unit}  ({kg:g} kg{", " + fits[-1] if fits else ""})',
                            lambda n=n: request(w, i, n, who)))
            out.append((f'{verb} until I say stop', lambda: request(w, i, ENDLESS, who)))
        elif w.refills.get(i, 0) <= w.time:
            out.append((f'Collect 3 {ITEMS[source]["name"].lower()}', lambda: request(w, i, 3, who)))
        if i in w.requests:
            left = w.requests[i]['left']
            title += '  -  ' + ('until stopped' if left > ENDLESS//2 else f'{left} left')
            out.append(('Stop this order', lambda: w.requests.pop(i, None)))
        out += swap if tool or out else []
        if i in w.trees:
            out += trees(w, who, i)
        return title, out
    if w.tiles[i] in ROCKS:
        if not w.revealed[i]:
            return None
        drop, n = ROCK_DROP[w.tiles[i]]
        kg = n*ITEMS[drop]['kg']
        out = [('Mine this tile', lambda: mark(w, who, w.mine_marks, [i], 'tile', 'mine', i, 'pickaxe'))]
        for k in (6, 12):
            tiles = patch(w, i, k)
            if len(tiles) > 1 and len(tiles) > k//2:
                out.append((f'Mine {len(tiles)} tiles here  ({len(tiles)*kg:g} kg)', lambda tiles=tiles:
                            mark(w, who, w.mine_marks, tiles, 'tile', 'mine', i, 'pickaxe')))
        if i in w.mine_marks:
            out.append(('Unmark this tile', lambda: w.mine_marks.discard(i)))
        return w.tile_name(x, y), out + swap
    if i in w.trees:
        return w.tile_name(x, y), trees(w, who, i) + swap
    if i in w.items:
        st = w.items[i]
        out = []
        if st.kind in TOOLS:
            if c is None:
                return None
            out.append((f'{c.short} takes the {ITEMS[st.kind]["name"].lower()}', lambda: c.give_order(w, 'equip', st.kind)))
        if st.kind == 'deer_carcass' and c and c.hand == 'knife':
            out.append((f'{c.short} butchers it', lambda: c.give_order(w, 'butcher', i)))
        if i not in w.stockpile and c:
            out.append((f'{c.short} carries it to storage now', lambda: c.give_order(w, 'haul', i)))
            at = w.xy(i)
            kg = haul.pool(c, w, st.kind, at) if haul.cartable(st.kind) else 0
            v = haul.best(c, w, st.kind, kg) or next(iter(haul.idle(c, w, st.kind)), None)
            if kg > c.capacity_kg() and v:
                out.append((f'{c.short} loads the {v.name.lower()}  ({kg:g} kg lying here)',
                            lambda: c.give_order(w, 'load', (v, i))))
        return (f'{st.count} {st.name.lower()}', out) if out else None
    return None


def fixture(w, c, who, i, swap):
    """Workshops, storage and furniture. A choice without a function is only a line to read."""
    name = w.fixtures[i]
    x, y = w.xy(i)
    away = [('Take it away', lambda: yard.place(w, x, y, 'Remove'))]
    if name in yard.BATCHES:
        product,n,needs = yard.current(w,i)
        have = {k: w.bins.get(i,{}).get(k,0)+sum(st.count for st in w.items.values() if st.kind == k) for k in needs}
        out = [('You have ' + ' and '.join(f'{have[k]} {ITEMS[k]["name"].lower()}' for k in needs), None)]
        for k in BATCHES:
            uses = ' + '.join(f'{v*k} {ITEMS[m]["name"].lower()}' for m, v in needs.items())
            out.append((f'Make {n*k} {yard.product_name(product).lower()}  ({uses})',
                        lambda k=k: make(w, i, n*k, who)))
        out.append(('Keep going until I say stop', lambda: make(w, i, ENDLESS, who)))
        title = yard.title(name)
        if i in w.orders:
            by = w.order_who.get(i)
            title += '  -  ' + yard.left(w, i).lower() + (f' ({by.short})' if by else '')
            out.append(('Stop this order', lambda: yard.stop(w, i)))
        return title, out + swap + away
    if name in yard.STORES:
        st = w.items.get(i)
        out = []
        if st and st.kind in TOOLS and c:
            out.append((f'{c.short} takes the {ITEMS[st.kind]["name"].lower()}', lambda: c.give_order(w, 'equip', st.kind)))
        for group in yard.choices(name):
            what = {'Any': 'anything'}.get(group, group.lower())
            out.append((f'Keep {what} in it' + ('  (now)' if group == w.filters[i] else ''),
                        lambda group=group: keep(w, i, group)))
        return f'{name}: ' + (f'{st.count} {st.name.lower()}' if st else 'empty'), out + away
    verb = {'Chair': 'sits down', 'Table': 'eats here', 'Bed': 'takes a nap'}[name]
    use = (f'{c.short} {verb}', lambda: c.give_order(w, 'break', i)) if c else ('Select someone first to use it', None)
    return name, [use] + away


def make(w, i, n, who):
    yard.ask(w, i, n, who)
    name, amount = w.fixtures[i], w.orders[i]
    product = yard.product_name(yard.current(w,i)[0]).lower()
    what = 'working until you say stop' if amount > ENDLESS//2 else f'{amount} {product} to make'
    w.say(f'{name}: {what}, by {who.short if who else "anyone free"}')


def keep(w, i, group):
    w.filters[i] = group
    w.say(f'{w.fixtures[i]} keeps {group.lower()}. What is in it now stays until moved.')


def trees(w, who, i):
    near = sorted((k for k in w.trees if k not in w.sources or k == i), key=lambda k: math.dist(w.xy(k), w.xy(i)))
    out = [('Chop this tree', lambda: mark(w, who, w.chop_marks, [i], 'tree', 'chop', i, 'axe'))]
    for n in (5, 10):
        out.append((f'Chop {n} trees around here', lambda n=n:
                    mark(w, who, w.chop_marks, near[:n], 'tree', 'chop', i, 'axe')))
    if i in w.chop_marks:
        out.append(('Unmark this tree', lambda: w.chop_marks.discard(i)))
    return out
