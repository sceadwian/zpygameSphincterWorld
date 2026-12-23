"""Headless checks for carts that wait and fill up, amounts ordered at a pit, and the right-click menu."""
import math
from check_haul import total
from check_resources import run, stock
from sphincter import scenario, haul, actions
from sphincter.tiles import ITEMS, ROCKS, STONE


def world():
    w = scenario.build()
    w.deer.clear()
    return w, w.colonists[0], next(v for v in w.carts if v.name == 'Wheelbarrow')


def loose_spot(w, d=9):
    """Open ground a few tiles from camp, away from the stockpile."""
    x, y = w.start
    return min(((a, b) for a in range(x-14, x+15) for b in range(y-14, y+15) if math.dist((a, b), w.start) >= d
                and w.can_hold(w.idx(a, b), 'stone') and w.idx(a, b) not in w.stockpile),
               key=lambda p: math.dist(p, w.start))


def waits():
    w, c, barrow = world()
    # Stones lie by a rock face with more rock marked: the barrow comes, loads and waits.
    face = sorted((i for i, t in enumerate(w.tiles) if t in ROCKS and w.stand_tiles(*w.xy(i))),
                  key=lambda i: math.dist(w.xy(i), w.start))[:4]
    for i in face:
        w.tiles[i] = STONE
        w.mine_marks.add(i)
    miner = w.colonists[1]
    miner.hand, miner.think = 'pickaxe', 1e9            # he will get round to it
    spot = w.stand_tiles(*w.xy(face[0]))[0]
    w.drop_near('stone', 5, *spot)
    run(w, lambda: barrow.cargo and not barrow.driver)
    assert barrow.cargo.count == 5 and not barrow.full()
    for _ in range(60*40):
        w.step()
    assert barrow.cargo and stock(w)['stone'] == 0, 'left before it was full'
    # Two more stones pass 75%: now it goes.
    w.drop_near('stone', 2, *spot)
    run(w, lambda: stock(w)['stone'] == 7 and not barrow.cargo)
    # With no more rock marked, a part-full cart gives up waiting after a while.
    w.drop_near('stone', 5, *spot)
    run(w, lambda: barrow.cargo and not barrow.driver)
    w.mine_marks.clear()
    run(w, lambda: stock(w)['stone'] == 12)
    print('Waits for 75%, then goes OK')


def forced():
    w, c, barrow = world()
    spot = loose_spot(w)
    barrow.cargo = haul_stack('stone', 2)
    barrow.x, barrow.y = spot[0]+.5, spot[1]+.5
    barrow.last_tile = spot
    barrow.since = 1e9
    for _ in range(300):
        w.step()
    assert barrow.cargo
    title, rows = actions.options(w, c, barrow.x, barrow.y-.2)
    assert '2 stone' in title
    dict(rows)[next(k for k, _ in rows if k.startswith('Take it'))]()
    run(w, lambda: stock(w)['stone'] == 2 and not barrow.cargo and not barrow.go)
    print('Sending a cart early OK')


def haul_stack(kind, n):
    from sphincter.world import Stack
    return Stack(kind, n)


def shovel():
    w, c, _ = world()
    pit = min((i for i, k in w.sources.items() if k == 'clay'), key=lambda i: math.dist(w.xy(i), w.start))
    x, y = w.xy(pit)
    used, seen = set(), []
    title, rows = actions.options(w, None, x+.5, y+.5)
    dict(rows)[next(k for k, _ in rows if k.startswith('Shovel 40'))]()
    assert w.requests[pit]['left'] == 40
    for _ in range(60*400):
        w.step()
        for v in w.carts:
            if v.driver and v.driver.carry and v.driver.carry.kind == 'clay':
                used.add(v.name)
                if v.driver.label.startswith('Storing'):
                    seen.append((v.name, v.load()))
        if stock(w)['clay'] >= 40 and not w.requests:
            break
    assert stock(w)['clay'] == 40 and total(w, 'clay') == 40 and not w.requests, (stock(w)['clay'], w.requests, list(w.log))
    assert 'Handcart' in used, used
    assert seen[0][1] >= haul.FULL
    # A person who is asked goes themselves, and 'stop' ends an endless order.
    actions.request(w, pit, actions.ENDLESS, c)
    run(w, lambda: stock(w)['clay'] + sum(v.stack().count for v in w.carts if v.stack()) > 50, 200)
    assert w.reserved.get(('source', pit)) is c or c.cart or c.carry
    w.requests.pop(pit)
    run(w, lambda: c.job is None or c.label in ('Idle', 'Wandering'), 200)
    before = total(w, 'clay')
    for _ in range(60*30):
        w.step()
    assert total(w, 'clay') == before
    # A small amount is carried by hand.
    n = stock(w)['clay']
    actions.request(w, pit, 5, None)
    run(w, lambda: not w.requests and total(w, 'clay') == n+5+(before-n), 200)
    print('Clay by the amount, stopping and small orders OK')


def tipping():
    """Tipping the load out at any moment of a delivery must not lose or invent anything."""
    for wait in range(0, 420, 35):
        w, c, barrow = world()
        spot = loose_spot(w)
        barrow.cargo = haul_stack('stone', 6)
        barrow.x, barrow.y = spot[0]+.5, spot[1]+.5
        barrow.last_tile = spot
        actions.send(w, barrow, c)
        for _ in range(wait):
            w.step()
        haul.tip(w, barrow)
        assert not barrow.stack()
        for _ in range(120):
            w.step()
        assert total(w, 'stone') == 6
    print('Tipping a cart at any moment OK')


def water():
    w, c, _ = world()
    i = min(w.shore, key=lambda i: math.dist(w.start, w.xy(i)))
    actions.request(w, i, 120, None)
    run(w, lambda: stock(w)['water'] == 120, 300)
    assert not w.requests
    print('Water by the tanker OK')


def menus():
    w, c, _ = world()
    for who in (None, c):
        for i in range(0, w.w*w.h, 7):
            x, y = w.xy(i)
            found = actions.options(w, who, x+.5, y+.5)
            assert found is None or (found[0] and found[1])
        for d in scenario.build().deer:
            assert actions.options(w, who, d.x, d.y, d)[1]
    print('A menu for every tile OK')


if __name__ == '__main__':
    waits()
    forced()
    shovel()
    tipping()
    water()
    menus()
