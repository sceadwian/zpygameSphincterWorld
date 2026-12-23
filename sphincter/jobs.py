"""Jobs are generators: each next() is one simulation step. A job reserves what it works on, so two
colonists never take the same rock, crop, deer, item stack or stockpile tile. Ending or cancelling a job
releases everything it reserved.

Tools are items. A colonist holds at most one in the main hand, and the tool decides the tool work:
pickaxe = mine, axe = chop, hoe = till fields, rifle = shoot deer, knife = butcher, or stalk a deer and
stab it; knife, axe and sledgehammer can all go after marked deer and training dummies (combat.py holds
how heavy each one hits). Choosing work (no direct order waiting):
  store what is in the hands > knife: butcher a carcass > rifle or knife: hunt marked deer > harvest ripe
  corn > pickaxe: mine marked rock > axe: chop marked trees > hoe: till field tiles > sow tilled tiles
  > haul loose items > potter.
Tool work, Farm and Haul can each be switched off per colonist. A direct order (right-click) runs once
and the colonist then goes back to normal work.
"""
import math
import random

from .config import SIM_DT, SWING_TIME, TRAINING, task_seconds, RIFLE_RANGE, SHOOT_RING, STUBBLE_SECONDS
from .pathfind import find_path, line_of_sight
from .tiles import ROCKS, TILE_NAMES, ITEMS, SOURCES, CROPS, URANIUM
from .world import Crop, Stack
from . import combat, haul, yard, resources, building
from .combat import WEAPONS, MELEE

DT = SIM_DT
LUNGE_RANGE = 1.9        # tiles: how far a knife hunter dives at a deer
KNIFE_LUNGES = 2         # tries before giving up on a deer
PANT_TIME, WIPE_TIME = 2.0, 2.2     # worn out: bent over panting first, then one wipe of the brow takes this long
_rng = random.Random(5)


# --- building blocks ------------------------------------------------------------------------------------
def hold(c, seconds, anim=None):
    """Stand still for a while, playing an animation (anim_t runs 0..1)."""
    t = 0.0
    c.anim = anim
    while t < seconds:
        t += DT
        c.anim_t = min(1.0, t / seconds)
        yield
    c.anim = None


def labour(c, seconds, anim, cycle, beat, on_beat):
    """Hands-on work for a while. The motion repeats every `cycle` seconds at its natural speed however long
    the job takes, and on_beat() (dirt, husks, blood, sound) fires every `beat` seconds."""
    t, nxt = 0.0, beat * .5
    c.anim = anim
    while t < seconds:
        t += DT
        c.anim_t = (t / cycle) % 1.0
        if t >= nxt:
            nxt += beat
            on_beat()
        yield
    c.anim = None


def walk_to(c, w, goals):
    """Walk to the nearest reachable goal tile. Returns True on arrival."""
    goals = list(goals)
    if not goals:
        return False
    path = find_path(w, c.tile(), goals)
    if path is None:
        return False
    c.path = path
    tries = 0
    while c.path:
        if not c.move_along(w, c.speed()):
            tries += 1
            path = find_path(w, c.tile(), goals) if tries < 4 else None
            if path is None:
                return False
            c.path = path
        yield
    return True


def pick_up(c, w, i, want=None):
    st = w.items.get(i)
    if st is None:
        return False
    x, y = w.xy(i)
    c.face_point(x + .5, y + .5)
    yield from hold(c, .45, 'bend')
    st = w.items.get(i)
    if st is None or (c.carry and c.carry.kind != st.kind):
        return False
    room = c.capacity(st.kind) - (c.carry.count if c.carry else 0)
    n = min(st.count, room, want if want else st.count)
    if n <= 0:
        return False
    got = w.take(i, n)
    if c.carry:
        c.carry.count += got.count
    else:
        c.carry = got
    w.emit('pickup', c.x)
    w.fx.popup(c.x, c.y - 1.5, f'+{got.count} {got.name}', (240, 232, 190))
    return True


def deliver(c, w):
    """Carry what is in the hands to the stockpile (or set it down nearby if there is no room)."""
    while c.carry:
        dest = w.store_target(c.carry.kind, c)
        if dest is None:
            w.say(f'{c.short}: no stockpile room for {c.carry.name}, set it down')
            x, y = c.tile()
            left = w.drop_near(c.carry.kind, c.carry.count, x, y, c.carry.meta)
            c.carry.count = left
            if not left:
                c.carry = None
            return
        w.reserve(('store', dest), c)
        c.label = f'Storing {c.carry.name.lower()}'
        goals = [w.xy(dest)]
        if dest in w.fixtures:
            # Leave room between a pushed barrow and the receiving shelf.
            x,y = w.xy(dest)
            gap = 2 if c.cart and c.cart.push else 1
            goals = [(x+dx*gap,y+dy*gap) for dx,dy in ((-1,0),(1,0),(0,1),(0,-1))
                     if w.passable(x+dx*gap,y+dy*gap) and w.passable(x+dx,y+dy)
                     and w.idx(x+dx*gap,y+dy*gap) not in w.fixtures] or goals
        ok = yield from walk_to(c, w, goals)
        if not ok:
            w.release(('store', dest), c)
            x, y = c.tile()
            c.carry.count = w.drop_near(c.carry.kind, c.carry.count, x, y, c.carry.meta)
            if not c.carry.count:
                c.carry = None
            return
        if c.cart:
            yield from hold(c,.58,'bend')
            w.fx.popup(c.x,c.y-1.1,f'+{c.carry.count} {c.carry.name}',(255,237,163))
            w.emit('slosh' if c.cart.tank else 'axle',c.x)
        else:
            yield from hold(c, .35, 'bend')
        left = w.put(dest, c.carry.kind, c.carry.count, c.carry.meta)
        w.emit('drop', c.x)
        w.release(('store', dest), c)
        if left > 0:
            c.carry.count = left
        else:
            c.carry = None


def rest(c, w):
    """Worn out: stop, lean on the tool and pant, then keep wiping the sweat off until the stamina is back.
    How long that takes depends on recovery, and doing it trains recovery."""
    old_label, old_tool = c.label, c.tool
    if c.tool not in ('pickaxe', 'axe', 'hoe', 'sledgehammer'):
        c.tool = None                    # too short to lean on
    c.label = 'Worn out, recharging'
    c.facing = 'S'                       # turn to the viewer, so the wiping shows
    w.fx.popup(c.x, c.y - 1.6, 'Phew', (200, 220, 255))
    share = c.exertion / c.stamina_limit()     # a full recharge counts fully toward recovery
    rate = c.stamina_limit() / c.recharge_seconds()
    t, flicks = 0.0, 0
    while c.exertion > 0:
        t += DT
        if t < PANT_TIME:
            c.anim, c.anim_t = 'pant', t % 1.0
        else:
            u = (t - PANT_TIME) / WIPE_TIME
            c.anim, c.anim_t = 'wipe', u % 1.0
            if u > flicks + .62:         # the end of each wipe flicks the sweat away
                flicks += 1
                w.fx.burst(c.x + .3, c.y, .75, (170, 210, 255), 4, 1.0, 1.4, 1.8, .5, 'sweat', 1.4, .2)
        c.exertion = max(0.0, c.exertion - rate * DT)
        yield
    c.anim = None
    c.train(w, 'recovery', share / TRAINING['recovery'])
    c.label, c.tool = old_label, old_tool


def needs(c, w, tool):
    """True if the main hand holds this tool; otherwise says so."""
    if c.hand == tool:
        return True
    w.say(f'{c.short} needs a {ITEMS[tool]["name"].lower()} in the main hand (select them, then Main hand)')
    return False


# --- jobs ------------------------------------------------------------------------------------------------
def job_equip(c, w, kind):
    """Fetch a tool from wherever it lies and take it in the main hand (the old one is left in its place),
    or with kind None put the current tool away in the stockpile."""
    if c.hand == kind:
        return
    if c.carry:
        yield from deliver(c, w)
    if kind is None:
        old = c.hand
        c.label = f'Putting the {ITEMS[old]["name"].lower()} away'
        c.hand = None
        c.carry = Stack(old, 1)
        yield from deliver(c, w)
        return
    name = ITEMS[kind]['name'].lower()
    s = w.nearest_item(c, kind)
    if s is None or not w.reserve(('item', s), c):
        w.say(f'{c.short}: no free {name} to take')
        return
    c.label = f'Fetching the {name}'
    x, y = w.xy(s)
    ok = yield from walk_to(c, w, [(x, y)])
    if not ok:
        w.mark_unreachable(('item', s))
        w.say(f'{c.short}: cannot reach the {name}')
        return
    c.face_point(x + .5, y + .5)
    yield from hold(c, .45, 'bend')
    st = w.items.get(s)
    if st is None or st.kind != kind:
        return
    w.take(s, 1)
    old, c.hand = c.hand, kind
    if old and w.put(s, old, 1) > 0:
        w.drop_near(old, 1, x, y)
    w.emit('pickup', c.x)
    w.fx.popup(c.x, c.y - 1.5, f'{ITEMS[kind]["name"]} in hand', (240, 232, 190))


def job_butcher(c, w, i):
    st = w.items.get(i)
    if st is None or st.kind != 'deer_carcass' or not needs(c, w, 'knife') or not w.reserve(('item', i), c):
        return
    if c.carry:
        yield from deliver(c, w)
    species = (st.meta or {}).get('species', 'deer')
    c.label = 'Butchering a ' + species
    x, y = w.xy(i)
    ok = yield from walk_to(c, w, [(x, y)])
    if not ok:
        ok = yield from walk_to(c, w, w.stand_tiles(x, y))
    if not ok:
        w.mark_unreachable(('item', i))
        return
    c.tool = 'knife'
    c.face_point(x + .5, y + .55)

    def cut():
        w.fx.burst(x + .5, y + .55, .15, (150, 20, 24), 3, 1.0, 1.0, 1.6, .5, 'blood')
        w.fx.mark(x + .5 + _rng.uniform(-.35, .35), y + .6 + _rng.uniform(-.2, .2), 'blood', 30, _rng.uniform(1.5, 3))
        w.emit('rustle', x)

    # The carcass is reserved, so nobody can take it away meanwhile.
    yield from labour(c, task_seconds('butcher') / c.skill_speed('butchering'), 'butcher', 6.0, 1.1, cut)
    c.tool = None
    if w.items.get(i) is None:
        return
    carcass = w.take(i, 1)
    butcher_yield(c,w,i,carcass,species)


def butcher_yield(c,w,i,carcass,species):
    x,y = w.xy(i)
    size = (carcass.meta or {}).get('size', 1.0)
    meat = round(16 * size) + int(c.skills['butchering'] // 3)
    leather = 2 + (1 if size > 1.05 else 0)
    if species in ('rat','chicken'):
        meat = 1 if species=='rat' else 4
    if species=='bison':
        meat *= 2
    left = w.put(i, 'meat', meat)
    if left:
        w.drop_near('meat', left, x, y)
    extras = {'leather':leather,'bones':3} if species=='deer' else resources.ANIMALS[species][4]
    for item, count in extras.items():
        w.drop_near(item, count, x, y)
    w.fx.popup(x + .5, y - .6, f'{meat} meat, ' + ', '.join(extras), (240,190,170))
    w.emit('drop', x)
    c.gain('butchering', .4)


def job_store(c, w):
    yield from deliver(c, w)


def job_move(c, w, tile):
    c.label = 'Going there'
    ok = yield from walk_to(c, w, [tile])
    if ok:
        c.label = 'Waiting'
        yield from hold(c, 2.0, None)


def job_wander(c, w):
    c.label = 'Idle'
    x, y = c.tile()
    for _ in range(8):
        tx, ty = x + _rng.randint(-3, 3), y + _rng.randint(-3, 3)
        if w.passable(tx, ty):
            yield from walk_to(c, w, [(tx, ty)])
            break
    yield from hold(c, _rng.uniform(1.0, 2.5), None)


def job_milk(c,w,d):
    if not d.alive or not w.reserve(('deer',d.id),c):
        return
    if d.next_product > w.time:
        w.say(f'Milk ready in {math.ceil(d.next_product-w.time)}s')
        return
    if c.carry:
        yield from deliver(c,w)
    c.label = 'Milking ' + d.label
    for _ in range(4):
        if not (yield from walk_to(c,w,w.stand_tiles(*d.tile()))):
            return
        if math.dist(c.tile(),d.tile()) < 2:
            c.face_point(d.x,d.y)
            yield from hold(c,1.4,'kneel')
            if d.alive and math.dist(c.tile(),d.tile())<3:
                d.next_product = w.time+90
                c.carry = Stack('milk',5)
                yield from deliver(c,w)
                return


def scoop(c, w, i, kind, want, x):
    """Shovel or dip until the hands (or the cart) are full, or there is as much as wanted. Returns the amount."""
    wet = kind in haul.LIQUIDS
    each = 20 if c.cart and wet else 5
    limit = c.capacity(kind) if c.cart else min(5, c.capacity(kind))
    got = 0
    while got < want and not (c.cart and c.cart.go):
        have = c.carry.count if c.carry else 0
        n = min(each, want-got, limit-have)
        if n <= 0:
            break
        yield from labour(c, task_seconds('gather'), 'kneel', 2.4, 1.2, lambda: w.emit('slosh' if wet else 'plant', x))
        if w.source(i) != kind:
            break
        if c.carry:
            c.carry.count += n
        else:
            c.carry = Stack(kind, n)
        got += n
        w.fx.popup(c.x,c.y-1,f'+{n} {ITEMS[kind]["name"]}',(250,225,145))
    return got


def job_dig(c, w, i):
    """An amount the player asked for at a pit, seep, shore, hive or rubber tree. Big amounts fill a cart first."""
    kind = w.source(i)
    req = w.requests.get(i)
    if not kind or not req or not w.reserve(('source', i), c):
        return
    name, tool = SOURCES[kind]
    if not tool:
        del w.requests[i]
        w.release(('source', i), c)
        yield from job_gather(c, w, i)
        return
    x, y = w.xy(i)
    before = c.trade = c.trade or c.hand
    while w.requests.get(i) is req and w.source(i) == kind:
        if c.carry and not (c.cart and c.carry.kind == kind):
            yield from deliver(c, w)
        if w.store_target(kind, c) is None:
            w.say(f'No storage room for {ITEMS[kind]["name"].lower()}. The order waits.')
            w.mark_unreachable(('source', i), 20)
            break
        kg = req['left']*ITEMS[kind]['kg']
        if c.cart and not c.manual and (kg <= c.capacity_kg() and not c.carry or not c.cart.room(kind)):
            c.cart.park(w.time)
        cart = c.cart or haul.best(c, w, kind, kg)
        if cart and not (c.cart or cart.cargo or kg > c.capacity_kg()):
            cart = None
        if c.hand != tool and not (cart and cart.tank):
            if c.cart:
                c.cart.park(w.time)
            yield from job_equip(c, w, tool)
            if c.hand != tool:
                w.say(f'{c.short} needs a {tool} for that')
                w.mark_unreachable(('source', i), 20)
                break
        if cart and c.cart is not cart:
            yield from haul.fetch(c, w, cart)
            if cart.tank and c.cart is not cart and c.hand != tool:
                break
        c.label = 'Collecting ' + ITEMS[kind]['name'].lower()
        if not (yield from walk_to(c, w, w.stand_tiles(x, y))):
            w.say('No route to ' + name)
            w.mark_unreachable(('source', i), 20)
            break
        c.face_point(x+.5, y+.5)
        c.tool = tool
        if c.cart and c.cart.tank:
            c.cart.fluid = kind
        got = 0
        while w.requests.get(i) is req:
            n = yield from scoop(c, w, i, kind, min(req['left'], 20 if c.cart and c.cart.tank else 5), x)
            got += n
            req['left'] -= n
            if not n or req['left'] <= 0:
                break
        c.tool = None
        if req['left'] <= 0 and w.requests.get(i) is req:
            del w.requests[i]
            w.say(f'{c.short} finished: {req["total"]} {ITEMS[kind]["name"].lower()}')
        if c.carry:
            yield from deliver(c, w)
        elif not got:
            break
        if c.cart:
            c.cart.go = False
    if c.hand != before and before and not c.manual:
        yield from job_equip(c, w, before)      # back to their own trade


def own_work(c, w):
    """Is there marked work waiting for the tool in this hand?"""
    return ((c.hand == 'pickaxe' and w.mine_marks) or (c.hand == 'axe' and w.chop_marks)
            or (c.hand == 'hoe' and any(w.needs_tilling(k) for k in w.fields))
            or (c.hand in ('rifle',)+MELEE and any(d.hunt_mark for d in w.deer+w.dummies)))


def pick_request(c, w):
    """An amount ordered at a source: for the person asked, whoever holds the tool, or a free pair of hands."""
    lying = {st.kind for j, st in w.items.items() if w.free(('item', j), c)}
    held = {o.hand for o in w.colonists if o is not c and 'Tool work' in o.enabled}
    best = []
    for i, r in w.requests.items():
        kind = w.source(i)
        if not kind or r['who'] not in (None, c) or not w.free(('source', i), c) or w.refills.get(i, 0) > w.time:
            continue
        if not w.reachable_hint(('source', i)):
            continue
        tool = SOURCES[kind][1]
        tank = kind in haul.LIQUIDS and haul.best(c, w, kind, r['left'])
        ready = not tool or c.hand == tool or tank
        if not ready and not (tool in lying and (r['who'] is c or tool not in held)):
            continue
        if r['who'] is not c and c.hand != tool and own_work(c, w):
            continue
        best.append(i)
    i = _nearest(c, best, w)
    return job_dig(c, w, i) if i is not None else None


def job_gather(c, w, i):
    kind = w.source(i)
    if not kind:
        return
    name, tool = SOURCES[kind]
    if c.cart and (c.cart.tank != (kind in haul.LIQUIDS) or not tool):
        w.say('Park with X or choose a compatible vehicle')
        return
    if tool and not (c.cart and c.cart.tank) and not needs(c, w, tool):
        return
    if w.refills.get(i, 0) > w.time or not w.reserve(('source', i), c):
        w.say(name + ' is refilling or already in use')
        return
    if c.carry and not (c.cart and c.cart.room(kind)):
        yield from deliver(c,w)
    x,y = w.xy(i)
    c.label = 'Collecting ' + ITEMS[kind]['name'].lower()
    if not (yield from walk_to(c,w,w.stand_tiles(x,y))):
        w.say('No route to ' + name)
        return
    c.face_point(x+.5,y+.5)
    c.tool = tool
    if c.cart and c.cart.tank:
        c.cart.fluid = kind
    if tool:
        yield from scoop(c, w, i, kind, 10**9, x)
        c.tool = None
        if c.carry:
            yield from deliver(c,w)
        return
    yield from labour(c, task_seconds('gather'), 'kneel', 2.4, 1.2, lambda: w.emit('plant', x))
    if w.source(i) != kind or c.carry:
        return
    if kind in ('honey','rubber'):
        w.refills[i] = w.time + 90
    c.carry = Stack(kind, 3)
    w.fx.popup(c.x,c.y-1,'+' + c.carry.name,(250,225,145))
    yield from deliver(c,w)


def job_mine(c, w, i):
    if w.tiles[i] not in ROCKS or not needs(c, w, 'pickaxe') or not w.reserve(('tile', i), c):
        return
    x, y = w.xy(i)
    if c.carry:
        yield from deliver(c, w)
    c.label = 'Mining ' + (TILE_NAMES[w.tiles[i]].lower() if w.revealed[i] else 'rock')
    ok = yield from walk_to(c, w, w.stand_tiles(x, y))
    if not ok:
        w.mark_unreachable(('tile', i))
        w.say(f'{c.short}: cannot reach that rock yet (dig in from the face)')
        return
    c.tool = 'pickaxe'
    while w.tiles[i] in ROCKS and i in w.mine_marks:
        c.face_point(x + .5, y + .5)
        if c.exertion >= c.stamina_limit():
            yield from rest(c, w)
            continue
        t, struck, c.anim = 0.0, False, 'swing'
        while t < SWING_TIME:
            t += DT
            c.anim_t = t / SWING_TIME
            c.exertion += DT
            if not struck and c.anim_t >= .62:
                struck = True
                # Chips fly from the rock face, between the miner and the tile centre.
                fx, fy = (c.x + x + .5) / 2 + (x + .5 - c.x) * .25, (c.y + y + .5) / 2 + (y + .5 - c.y) * .25
                color = w.chip_color(i)
                w.emit('pick', x)
                if w.tiles[i] == URANIUM:
                    c.hurt(w, c.mining_rate() * SWING_TIME * .42, 'Uranium')     # about 65 HP for a whole tile
                done = w.damage_rock(i, c.mining_rate() * SWING_TIME)
                w.fx.burst(fx, fy, .45, color, 5, 1.8, 2.2, 2.0, .5, 'rubble')
                c.gain('mining', .62 * SWING_TIME / task_seconds('mine'))     # about .6 per tile dug
                if done:
                    w.say(f'{c.short} dug out a tile')
                    break
            yield
    c.anim, c.tool = None, None


def job_chop(c, w, i):
    if i not in w.trees or not needs(c, w, 'axe') or not w.reserve(('tree', i), c):
        return
    x, y = w.xy(i)
    if c.carry:
        yield from deliver(c, w)
    c.label = 'Chopping a tree'
    ok = yield from walk_to(c, w, w.stand_tiles(x, y))
    if not ok:
        w.mark_unreachable(('tree', i))
        w.say(f'{c.short}: cannot reach that tree')
        return
    c.tool = 'axe'
    while i in w.trees and i in w.chop_marks:
        c.face_point(x + .5, y + .5)
        if c.exertion >= c.stamina_limit():
            yield from rest(c, w)
            continue
        t, struck, c.anim = 0.0, False, 'swing'
        while t < SWING_TIME:
            t += DT
            c.anim_t = t / SWING_TIME
            c.exertion += DT
            if not struck and c.anim_t >= .62:
                struck = True
                fx, fy = (c.x + x + .5) / 2 + (x + .5 - c.x) * .3, (c.y + y + .5) / 2 + (y + .5 - c.y) * .3
                w.emit('chop', x)
                w.fx.burst(fx, fy, .4, (214, 184, 130), 4, 1.6, 2.0, 2.2, .5)
                if _rng.random() < .5:
                    w.fx.burst(x + .5, y + .4, 1.4, (76, 104, 60), 2, .5, .6, .6, 1.2, 'husk')
                c.gain('chopping', .44 * SWING_TIME / task_seconds('chop'))
                if w.chop_tree(i, c.chop_rate() * SWING_TIME, c.x):
                    w.say(f'{c.short}: timber!')
                    break
            yield
    c.anim, c.tool = None, None
    if i not in w.trees:
        # Step back while it falls.
        t = 0.0
        while t < 1.2:
            t += DT
            yield


def job_till(c, w, i):
    if not w.needs_tilling(i) or not needs(c, w, 'hoe') or not w.reserve(('tile', i), c):
        return
    if c.carry:
        yield from deliver(c, w)
    target, done = i, 0
    while target is not None and done < 8:
        c.label = 'Tilling the field'
        x, y = w.xy(target)
        ok = yield from walk_to(c, w, w.stand_tiles(x, y) or [(x, y)])
        if not ok:
            w.mark_unreachable(('tile', target))
            break
        c.tool = 'hoe'
        for _ in range(max(2, round(task_seconds('till') / c.skill_speed('plants') / SWING_TIME))):
            if c.exertion >= c.stamina_limit():
                yield from rest(c, w)
                c.tool = 'hoe'
            c.face_point(x + .5, y + .5)
            t, struck, c.anim = 0.0, False, 'swing'
            while t < SWING_TIME:
                t += DT
                c.anim_t = t / SWING_TIME
                c.exertion += DT * .7
                if not struck and c.anim_t >= .62:
                    struck = True
                    w.fx.burst(x + .5, y + .6, .05, (104, 76, 50), 5, 1.2, 1.6, 2.0, .5, 'dirt')
                    w.emit('plant', x)
                yield
        c.anim, c.tool = None, None
        if w.needs_tilling(target):
            w.tilled.add(target)
            c.gain('plants', .05)
        done += 1
        w.release(('tile', target), c)
        target = _nearest(c, (k for k in w.fields if w.needs_tilling(k) and w.free(('tile', k), c)
                              and w.reachable_hint(('tile', k))), w, within=8)
        if target is not None:
            w.reserve(('tile', target), c)


def _attack(c, w, target, weapon, bonus=0.0):
    """One blow with a melee weapon. The knife is a quick dash-and-stab; the axe and sledgehammer wind up
    (slowly, for the hammer), come down, and follow through. On impact both bodies freeze for the weapon's
    hit-stop (combat.impact), so the pose hangs at the moment of contact. Returns 'miss', 'hit' or 'kill'."""
    wp = WEAPONS[weapon]
    c.tool, c.attack_w = weapon, weapon
    result = None
    if weapon == 'knife':
        c.anim, t = 'stab', 0.0
        while t < .45:
            t += DT
            c.anim_t = t / .45
            c.face_point(target.x, target.y)
            if t < .22:
                dx, dy = target.x - c.x, target.y - c.y
                dd = math.hypot(dx, dy) or 1
                step = min(dd - .55, 8.0 * DT)
                nx, ny = c.x + dx / dd * step, c.y + dy / dd * step
                if step > 0 and w.passable(int(nx), int(ny)):
                    c.x, c.y = nx, ny
                    c.moving = True
                    c.walk_phase += step
            elif result is None:
                result = combat.strike(w, c, target, 'knife', bonus, _rng)
            yield
    else:
        total = wp['windup'] + wp['strike'] + wp['recover']
        hit_at = wp['windup'] + wp['strike'] * .9
        c.anim, t = 'attack', 0.0
        c.exertion += wp['cost']
        if wp['weight'] >= .7:
            w.emit('whoosh', c.x)
        while t < total:
            t += DT
            c.anim_t = t / total
            if t < hit_at:
                c.face_point(target.x, target.y)
            if wp['windup'] * .3 < t < hit_at:
                # Step into the blow.
                dx, dy = target.x - c.x, target.y - c.y
                dd = math.hypot(dx, dy) or 1
                if dd > wp['reach'] * .8:
                    step = min(dd - wp['reach'] * .8, 3.2 * DT)
                    nx, ny = c.x + dx / dd * step, c.y + dy / dd * step
                    if w.passable(int(nx), int(ny)):
                        c.x, c.y = nx, ny
            if result is None and t >= hit_at:
                result = combat.strike(w, c, target, weapon, bonus, _rng)
                if result == 'miss':
                    # Whiff: the weapon smacks the dirt and the swing carries the swinger round.
                    hx, hy = c.x + math.cos(c.aim_angle_to(target)) * wp['reach'] * .8, \
                        c.y + math.sin(c.aim_angle_to(target)) * wp['reach'] * .8
                    w.fx.burst(hx, hy, 0, (104, 80, 54), 4 + int(8 * wp['weight']), 1.5, 2.0, 2.0, .5, 'dirt')
                    w.fx.dust(hx, hy, 2 + int(3 * wp['weight']), 150)
                    w.emit('thud', hx)
                    total += wp['weight'] * .4
            yield
    c.anim = None
    if result == 'miss':
        w.fx.popup(target.x, target.y - 1.2, 'whiff', (220, 220, 220))
        if not getattr(target, 'is_dummy', False):
            w.emit('rustle', target.x)
            target.startle(w, (c.x, c.y))
    elif result in ('hit', 'kill'):
        c.gain('shooting', .15)
        name = 'the training dummy' if getattr(target, 'is_dummy', False) else f'a {target.label}'
        verb = {'knife': ('stabbed', 'killed'), 'axe': ('hacked', 'felled'),
                'sledgehammer': ('walloped', 'flattened')}[weapon][result == 'kill']
        w.say(f'{c.short} {verb} {name}')
    return result or 'miss'


def job_melee_hunt(c, w, target):
    """Go after a marked deer or training dummy with the knife, axe or sledgehammer. Deer are stalked: walk up,
    creep the last stretch (slower with a heavy weapon), then strike. A deer that notices bolts, and a slow
    wind-up gives it time to notice; a wounded or dazed deer is easy to catch. The dummy just stands there."""
    weapon = c.hand
    dummy = getattr(target, 'is_dummy', False)
    if weapon not in MELEE:
        needs(c, w, 'knife')
        return
    key = ('dummy' if dummy else 'deer', target.id)
    if not target.alive or not w.reserve(key, c):
        return
    if c.carry:
        yield from deliver(c, w)
    wp = WEAPONS[weapon]
    c.tool = weapon
    give_up = w.time + (45 if dummy else 70)
    tries = 0
    max_tries = 99 if dummy else KNIFE_LUNGES
    # Where the blow starts from: the knife dives from 1.9 tiles; the others step in during the wind-up.
    reach = LUNGE_RANGE if weapon == 'knife' else wp['reach'] + .6
    while target.alive and w.time < give_up and tries < max_tries:
        if c.exertion >= c.stamina_limit():
            yield from rest(c, w)
            c.tool = weapon
            continue
        d = math.hypot(target.x - c.x, target.y - c.y)
        if d <= reach and target.freeze <= 0 and target.z <= 0:
            tries += 1
            c.sneaking = not dummy and weapon != 'knife'      # keep low through the wind-up
            calm = not dummy and target.state == 'graze' and target.head_down > .5
            yield from _attack(c, w, target, weapon, .2 if calm else 0.0)
            c.sneaking = False
            continue
        # Close in: creep while a deer is calm, run when it is hurt, dazed or already fleeing.
        chase = dummy or target.bleed > 0 or target.stun > 0 or getattr(target, 'state', '') == 'flee'
        c.sneaking = not chase and d < 8
        c.anim = 'sneak' if c.sneaking else None
        what = 'the training dummy' if dummy else target.label
        c.label = (f'Beating {what}' if dummy else
                   f'{"Chasing" if chase else ("Stalking" if c.sneaking else "Heading for")} {what}')
        pace = c.speed() * ((.38 - .12 * wp['weight']) if c.sneaking else 1.05)
        path = find_path(w, c.tile(), [target.tile()]) or find_path(w, c.tile(), w.stand_tiles(*target.tile()))
        if path is None:
            w.say(f'{c.short} cannot reach {what}')
            w.mark_unreachable(key)
            break
        c.path, t = path, 0.0
        while t < .5 and math.hypot(target.x - c.x, target.y - c.y) > reach * .9:
            if c.path:
                c.move_along(w, pace)
            else:
                dx, dy = target.x - c.x, target.y - c.y
                dd = math.hypot(dx, dy) or 1
                nx, ny = c.x + dx / dd * pace * DT, c.y + dy / dd * pace * DT
                if not w.passable(int(nx), int(ny)):
                    break
                c.x, c.y = nx, ny
                c.moving = True
                c.walk_phase += pace * DT
                c.turn_to(dx, dy)
            t += DT
            yield
        c.path = []
        if t == 0.0:
            yield
        if not dummy and target.state == 'flee' and target.bleed <= 0 and target.stun <= 0 \
                and math.hypot(target.x - c.x, target.y - c.y) > 6:
            c.sneaking, c.anim = False, None
            c.label = f'Waiting for the {target.label} to settle'
            while target.alive and target.state == 'flee' and w.time < give_up:
                yield
    c.sneaking = False
    c.anim = None
    if target.alive:
        if not dummy and (tries >= max_tries or w.time >= give_up):
            target.hunt_mark = False
            w.say(f'{c.short} gave up on the {target.label} (mark it again to retry)')
        c.label = 'Idle'
        return
    if dummy:
        c.label = 'Idle'
        return
    t = 0.0
    while target.carcass_at is None and t < 6:
        t += DT
        yield
    c.tool = None
    if target.carcass_at is not None:
        if weapon == 'knife':
            yield from job_butcher(c, w, target.carcass_at)
        elif 'Haul' in c.enabled:
            yield from job_haul(c, w, target.carcass_at)


job_knife_hunt = job_melee_hunt


def job_haul(c, w, i):
    st = w.items.get(i)
    if st is None or not w.reserve(('item', i), c):
        return
    if c.carry and c.carry.kind != st.kind:
        yield from deliver(c, w)
    if w.store_target(st.kind, c, exclude=i) is None and i in w.stockpile:
        return
    if c.cart and c.cart.tank != (st.kind in haul.LIQUIDS):
        w.say('Choose a compatible vehicle or park with X')
        return
    c.label = f'Hauling {st.name.lower()}'
    x, y = w.xy(i)
    ok = yield from walk_to(c, w, [(x, y)])
    if not ok:
        w.mark_unreachable(('item', i))
        return
    got = yield from pick_up(c, w, i)
    w.release(('item', i), c)
    if got and c.cart and c.manual and not c.cart.full():
        w.say(f'{c.cart.name} is {c.cart.load():.0%} full. Load more, or right-click it to take it to storage.')
    elif got:
        yield from deliver(c, w)


def job_sow(c, w, i):
    if not w.needs_sowing(i) or not w.reserve(('tile', i), c):
        return
    kind = w.field_crop(i)
    seed = kind + '_seed'
    c.label = 'Sowing ' + kind
    if not (c.carry and c.carry.kind == seed):
        if c.carry:
            yield from deliver(c, w)
        s = w.nearest_item(c, seed)
        if s is None or not w.reserve(('item', s), c):
            return
        c.label = 'Fetching ' + kind + ' seed'
        ok = yield from walk_to(c, w, [w.xy(s)])
        if not ok:
            w.mark_unreachable(('item', s))
            return
        todo = sum(1 for k in w.fields if w.field_crop(k) == kind and w.needs_sowing(k))
        yield from pick_up(c, w, s, max(1, min(12, todo)))
        w.release(('item', s), c)
        if not (c.carry and c.carry.kind == seed):
            return
    target = i
    while target is not None and c.carry and c.carry.kind == seed:
        c.label = 'Sowing ' + kind
        x, y = w.xy(target)
        ok = yield from walk_to(c, w, [(x, y)])
        if not ok:
            w.mark_unreachable(('tile', target))
            w.release(('tile', target), c)
            break
        if w.needs_sowing(target) and w.field_crop(target) == kind:
            def poke():
                w.fx.burst(x + .5, y + .62, .05, (96, 70, 44), 3, .8, 1.2, 1.6, .35, 'dirt')

            yield from labour(c, task_seconds('sow') / c.skill_speed('plants'), 'kneel', 2.4, .8, poke)
            if w.needs_sowing(target) and w.field_crop(target) == kind:
                w.crops[target] = Crop(kind)
                c.carry.count -= 1
                w.emit('plant', x)
                c.gain('plants', .08)
        w.release(('tile', target), c)
        if c.carry.count <= 0:
            c.carry = None
            break
        target = _nearest(c, (k for k in w.fields if w.field_crop(k) == kind and w.needs_sowing(k) and w.free(('tile', k), c)
                              and w.reachable_hint(('tile', k))), w)
        if target is not None:
            w.reserve(('tile', target), c)
    if c.carry:
        yield from deliver(c, w)


def job_harvest(c, w, i):
    crop = w.crops.get(i)
    if crop is None or not crop.ripe or not w.reserve(('tile', i), c):
        return
    kind = crop.kind
    product = CROPS[kind]
    if c.carry and c.carry.kind != product:
        yield from deliver(c, w)
    target, picked = i, 0
    while target is not None and picked < 6:
        c.label = 'Harvesting ' + kind
        x, y = w.xy(target)
        ok = yield from walk_to(c, w, [(x, y)])
        if not ok:
            w.mark_unreachable(('tile', target))
            break
        crop = w.crops.get(target)
        if crop and crop.ripe:
            def tug():
                w.fx.burst(x + .5, y + .5, .8, (170, 190, 90), 4, 1.0, 1.0, 2.0, .7, 'husk')
                w.emit('rustle', x)

            yield from labour(c, task_seconds('harvest') / c.skill_speed('plants'), 'pull', 2.7, .9, tug)
            if target not in w.crops:
                break
            del w.crops[target]
            w.stubble[target] = STUBBLE_SECONDS
            n = 4 + int(c.skills['plants'] // 4) + _rng.randint(0, 2)
            left = w.put(target, product, n)
            if left:
                w.drop_near(product, left, x, y)
            if kind == 'cannabis':
                w.drop_near('hemp', 4, x, y)
            seed = kind + '_seed'
            if kind != 'corn' or _rng.random() < .6:
                w.drop_near(seed, 1, x, y)
            c.gain('plants', .1)
            w.fx.popup(x + .5, y - .6, f'{n} {product}', (250, 220, 90))
            picked += 1
            room = (c.capacity(product) - (c.carry.count if c.carry else 0))
            if room > 0 and target in w.items and w.items[target].kind == product:
                yield from pick_up(c, w, target)
            if c.carry and c.capacity(product) - c.carry.count < 4:
                break
        w.release(('tile', target), c)
        target = _nearest(c, (k for k, cr in w.crops.items() if cr.kind == kind and cr.ripe and k in w.fields
                              and w.free(('tile', k), c)), w, within=6)
        if target is not None:
            w.reserve(('tile', target), c)
    if c.carry:
        yield from deliver(c, w)


def shoot_spots(w, deer, near, far):
    spots = []
    dx0, dy0 = int(deer.x), int(deer.y)
    r = int(far) + 1
    for ty in range(dy0 - r, dy0 + r + 1):
        for tx in range(dx0 - r, dx0 + r + 1):
            d = math.hypot(tx + .5 - deer.x, ty + .5 - deer.y)
            if near <= d <= far and w.passable(tx, ty) and line_of_sight(w, tx + .5, ty + .5, deer.x, deer.y):
                spots.append((tx, ty))
    return spots


def job_hunt(c, w, deer):
    if c.hand in MELEE:
        yield from job_melee_hunt(c, w, deer)
        return
    if not deer.alive or not needs(c, w, 'rifle') or not w.reserve(('deer', deer.id), c):
        return
    if c.carry:
        yield from deliver(c, w)
    c.label = f'Hunting {deer.label}'
    c.tool = 'rifle'
    yield from hold(c, .5, 'ready')
    give_up = w.time + 75
    while deer.alive and w.time < give_up:
        dist = math.hypot(deer.x - c.x, deer.y - c.y)
        seen = line_of_sight(w, c.x, c.y, deer.x, deer.y)
        if dist > RIFLE_RANGE * .8 or not seen:
            # Close in: head for a spot with a clear view, re-planning as the deer moves.
            c.aim_point = None
            spots = shoot_spots(w, deer, *SHOOT_RING)
            spots.sort(key=lambda s: math.hypot(s[0] + .5 - c.x, s[1] + .5 - c.y))
            path = find_path(w, c.tile(), spots[:12]) if spots else None
            if path is None:
                path = find_path(w, c.tile(), w.stand_tiles(int(deer.x), int(deer.y)) or [deer.tile()])
            if path is None:
                w.say(f'{c.short} cannot reach the {deer.label}')
                w.mark_unreachable(('deer', deer.id))
                break
            c.path, t = path, 0.0
            while c.path and t < .6:
                c.move_along(w, c.speed())
                t += DT
                yield
            c.path = []
            if not path:
                yield
            continue
        # Aim: raise the rifle and track the deer.
        aim_time = 1.15 - c.attr['perception'] / 200
        t, c.anim, broke = 0.0, 'aim', False
        while t < aim_time:
            if not deer.alive:
                broke = True
                break
            c.aim_point = (deer.x, deer.y, deer.body_z())
            c.face_point(deer.x, deer.y)
            if math.hypot(deer.x - c.x, deer.y - c.y) > RIFLE_RANGE or not line_of_sight(w, c.x, c.y, deer.x, deer.y):
                broke = True
                break
            t += DT
            c.anim_t = t / aim_time
            yield
        if broke:
            continue
        w.fire_rifle(c, deer)
        c.recoil = 1.0
        yield from hold(c, .3, 'recoil')
        # Work the bolt: the spent case flies out halfway through.
        t, c.anim, ejected = 0.0, 'bolt', False
        while t < .6:
            t += DT
            c.anim_t = t / .6
            if not ejected and c.anim_t > .45:
                ejected = True
                sx, sy, sz = c.shoulder()
                a = c.aim_angle()
                w.fx.shell(sx + math.cos(a) * .25, sy + math.sin(a) * .25, sz, math.cos(a))
                w.emit('bolt', c.x)
            yield
        c.anim = None
    c.aim_point = None
    c.anim = None
    if deer.alive:
        if w.time >= give_up:
            deer.hunt_mark = False
            w.say(f'{c.short} lost the {deer.label} (mark it again to retry)')
        c.label = 'Idle'
        return
    # Wait for the deer to fall, then carry the carcass home with the rifle slung.
    t = 0.0
    while deer.carcass_at is None and t < 3:
        t += DT
        yield
    c.tool = None
    if deer.carcass_at is not None and 'Haul' in c.enabled:
        yield from job_haul(c, w, deer.carcass_at)


def _nearest(c, candidates, w, within=None):
    best, best_d = None, 1e18
    for i in candidates:
        x, y = w.xy(i)
        d = math.hypot(x + .5 - c.x, y + .5 - c.y)
        if (within is None or d <= within) and d < best_d:
            best, best_d = i, d
    return best


# --- choosing --------------------------------------------------------------------------------------------
ORDERS = {'move': job_move, 'mine': job_mine, 'chop': job_chop, 'haul': job_haul, 'harvest': job_harvest,
          'sow': job_sow, 'hunt': job_hunt, 'equip': job_equip, 'butcher': job_butcher, 'till': job_till,
          'milk': job_milk, 'break': yard.furniture.use, 'process': yard.process, 'drive': haul.drive, 'gather': job_gather, 'dig': job_dig, 'bring': haul.bring, 'load': haul.load, 'attack': job_melee_hunt}


def pick(c, w):
    if c.order is not None:
        kind, target = c.doing = c.order
        c.order = None
        c.idle_time = 0.0
        return ORDERS[kind](c, w, target)
    if c.manual:
        return None
    if c.carry:
        return job_store(c, w)
    tools = 'Tool work' in c.enabled
    if w.orders and (tools or c in w.order_who.values()):
        order = yard.next_order(c,w)
        if order:
            return order
    if w.orders and 'Haul' in c.enabled and not c.cart:
        for i in w.orders:
            if w.free(('supply',i)) and w.retry.get(('stock',i),0)<=w.time:
                req = yard.source(c,w,i)
                if req:
                    w.retry['stock',i] = w.time+2
                    return yard.restock(c,w,i,*req)
    if tools and w.requests:
        job = pick_request(c, w)
        if job:
            return job
    if tools and c.hand == 'knife':
        i = _nearest(c, (k for k, st in w.items.items() if st.kind == 'deer_carcass' and w.free(('item', k), c)
                         and w.reachable_hint(('item', k))), w)
        if i is not None:
            return job_butcher(c, w, i)
    if tools and c.hand in ('rifle',) + MELEE:
        # The axe is a woodcutter's tool first: it goes after marked dummies by itself, but deer only when
        # ordered (right-click), so the woodcutter doesn't run off after the rifleman's deer.
        marked = [d for d in w.deer if d.alive and d.hunt_mark and w.free(('deer', d.id), c)
                  and w.reachable_hint(('deer', d.id))] if c.hand != 'axe' else []
        if c.hand in MELEE:
            marked += [d for d in w.dummies if d.alive and d.hunt_mark and w.free(('dummy', d.id), c)
                       and w.reachable_hint(('dummy', d.id))]
        if marked:
            d = min(marked, key=lambda d: math.hypot(d.x - c.x, d.y - c.y))
            return job_hunt(c, w, d)
    if 'Farm' in c.enabled:
        i = _nearest(c, (k for k, cr in w.crops.items() if cr.ripe and k in w.fields and w.free(('tile', k), c)
                         and w.reachable_hint(('tile', k))), w)
        if i is not None:
            return job_harvest(c, w, i)
    if tools and c.hand == 'pickaxe':
        i = _nearest(c, (k for k in w.mine_marks if w.free(('tile', k), c) and w.reachable_hint(('tile', k))
                         and w.stand_tiles(*w.xy(k))), w)
        if i is not None:
            return job_mine(c, w, i)
    if tools and c.hand == 'axe':
        i = _nearest(c, (k for k in w.chop_marks if k in w.trees and w.free(('tree', k), c)
                         and w.reachable_hint(('tree', k))), w)
        if i is not None:
            return job_chop(c, w, i)
    if tools and c.hand == 'hoe':
        i = _nearest(c, (k for k in w.fields if w.needs_tilling(k) and w.free(('tile', k), c)
                         and w.reachable_hint(('tile', k))), w)
        if i is not None:
            return job_till(c, w, i)
    if 'Farm' in c.enabled and c.carry is None:
        available = {st.kind for j,st in w.items.items() if st.kind.endswith('_seed')
                     and w.free(('item',j), c) and w.reachable_hint(('item',j))}
        i = _nearest(c, (k for k in w.fields if w.field_crop(k)+'_seed' in available
                         and w.needs_sowing(k) and w.free(('tile', k), c)
                         and w.reachable_hint(('tile', k))), w)
        if i is not None:
            return job_sow(c, w, i)
    if w.sites and 'Build' in c.enabled:
        key = building.choose(c,w)
        if key is not None:
            return building.build(c,w,key)
    if 'Haul' in c.enabled:
        job = haul.plan(c, w)
        if job:
            return job
    c.idle_time += .3
    if c.idle_time > 2.5:
        c.idle_time = 0.0
        return job_wander(c, w)
    return None
