"""Saving and loading a colony, workshop orders from the right-click menu, and the start and exit screens."""
import os
os.environ['SDL_VIDEODRIVER'] = os.environ['SDL_AUDIODRIVER'] = 'dummy'
import math
import pickle
import random
import tempfile
from collections import Counter
from pathlib import Path

import pygame as pg
from sphincter import actions, building, game, haul, save, scenario, ui, yard
from check_resources import run

save.FOLDER = Path(tempfile.mkdtemp()) / 'saves'         # never touch real colonies


def colony(seed=1):
    w = scenario.build(seed)
    building.starter(w)
    w.deer.clear()
    return w


def bench(w, name):
    """Puts a workshop on open ground near the start."""
    x, y = w.start
    for r in range(3, 20):
        for a in range(x-r, x+r+1):
            for b in range(y-r, y+r+1):
                if yard.fits(w, a, b, name):
                    yard.place(w, a, b, name)
                    return w.idx(a, b)
    raise AssertionError('no room for ' + name)


def everything(w):
    n = Counter()
    for st in [*w.items.values(), *(c.carry for c in w.colonists), *(v.cargo for v in w.carts)]:
        if st:
            n[st.kind] += st.count
    for c in w.colonists:
        n[c.hand] += 1
    return n


def choice(w, c, i, start, anyone=False):
    x, y = w.xy(i)
    title, rows = actions.options(w, c, x+.5, y+.5, None, anyone)
    return next(act for label, act in rows if label.startswith(start))


def workshops():
    w = colony()
    a, b, c = w.colonists
    saw = bench(w, 'Sawbench')
    # One person, by the amount: nobody else touches it, even if their own tool work is off.
    a.enabled.discard('Tool work')
    lumber = everything(w)['lumber']
    choice(w, a, saw, 'Make 20 lumber')()
    assert w.orders[saw] == 20 and w.order_who[saw] is a
    workers = set()

    def done():
        workers.add(w.reserved.get(('bench', saw)))
        return not w.orders
    run(w, done, 200)
    assert workers - {None} == {a} and not w.order_who and everything(w)['lumber'] == lumber+20
    # Anyone, adding to an order, and stopping one without an end.
    choice(w, a, saw, 'Make 4 lumber', True)()
    choice(w, None, saw, 'Make 4 lumber')()
    assert w.orders[saw] == 8 and not w.order_who
    choice(w, None, saw, 'Keep going')()
    assert yard.left(w, saw) == 'Working until stopped'
    choice(w, None, saw, 'Stop')()
    assert not w.orders
    # Every workshop, store and piece of furniture has a menu, with and without somebody selected.
    for name in yard.PLANS:
        i = bench(w, name)
        for who in (None, b):
            title, rows = actions.options(w, who, w.xy(i)[0]+.5, w.xy(i)[1]+.5)
            assert title.startswith(yard.title(name)) and len(rows) > 1 and rows[-1][0] == 'Take it away'
        if name in yard.STORES:
            for group in yard.choices(name):
                choice(w, None, i, f'Keep {"anything" if group == "Any" else group.lower()} ')()
                assert w.filters[i] == group
        choice(w, None, i, 'Take it away')()
        assert i not in w.fixtures
    print('Workshop, storage and furniture menus OK')


def round_trip(seed):
    """Saves at random moments of a busy colony. Nothing may get lost, and everybody carries on."""
    r = random.Random(seed)
    w = colony(seed)
    scenario.spawn_herd(w, 3, w.start)
    path = save.new_file()
    saw, kiln = bench(w, 'Sawbench'), bench(w, 'Brick kiln')
    bed = bench(w, 'Bed')
    a, b, c = w.colonists
    near = lambda i: math.dist(w.xy(i), w.start)
    a.give_order(w, 'equip', 'pickaxe')
    b.give_order(w, 'equip', 'axe')
    for turn in range(14):
        a, b, c = w.colonists
        w.chop_marks.update(sorted(w.trees, key=near)[:3])
        w.mine_marks.update(sorted((i for i, t in enumerate(w.tiles) if t in game.ROCKS and w.revealed[i]), key=near)[:3])
        pit = min((i for i, k in w.sources.items() if k == 'clay'), key=near)
        r.choice((lambda: actions.request(w, pit, 20, r.choice((None, c))),
                  lambda: yard.ask(w, saw, 8, r.choice((None, c))), lambda: yard.ask(w, kiln, 8),
                  lambda: c.give_order(w, 'break', bed), lambda: c.give_order(w, 'drive', r.choice(w.carts)),
                  lambda: b.give_order(w, 'hunt', w.deer[0])))()
        for _ in range(r.randint(1, 900)):
            w.step()
        before, busy = everything(w), [(o.order or o.doing or (None,))[0] for o in w.colonists]
        save.write(w, path, {'at': (1, 2)})
        assert everything(w) == before
        old = w
        w, view, older = save.read(path)
        assert view == {'at': (1, 2)} and not older and w is not old
        assert everything(w) == before
        assert [(o.order or (None,))[0] for o in w.colonists] == busy
        for name in ('tiles', 'trees', 'stockpile', 'fixtures', 'orders', 'filters', 'fields', 'mine_marks',
                     'revealed', 'time', 'firing', 'fueled', 'power', 'blocked', 'benches',
                     'formula', 'bins', 'bin_meta', 'tank_tiles', 'pending'):
            assert getattr(w, name) == getattr(old, name), name
        assert not w.reserved
        for o in w.colonists:
            assert o.cart is None or o.cart in w.carts and o.cart.driver is o
        for q in w.requests.values():
            assert q['who'] is None or q['who'] in w.colonists
        for _ in range(60):
            w.step()
    print(f'Fourteen saves of a busy colony (seed {seed}) OK, {path.stat().st_size//1024} KB')


def errands():
    """Somebody who was shovelling when the game was saved still goes back to their own tool."""
    w = colony()
    c = w.colonists[0]
    c.give_order(w, 'equip', 'pickaxe')
    run(w, lambda: c.hand == 'pickaxe')
    pit = min((i for i, k in w.sources.items() if k == 'clay'), key=lambda i: math.dist(w.xy(i), w.start))
    actions.request(w, pit, 5, c)
    run(w, lambda: c.hand == 'shovel')
    path = save.new_file()
    save.write(w, path)
    w = save.read(path)[0]
    c = w.colonists[0]
    run(w, lambda: not w.requests and c.hand == 'pickaxe', 200)
    print('Errands carry on after loading OK')


def files():
    w = colony()
    path = save.new_file()
    save.write(w, path)
    w.say('second')
    save.write(w, path)
    assert save.new_file() != path and path in [p for p, _ in save.saved()]
    # A damaged save falls back on the one before it. With nothing to fall back on it says so.
    good = path.read_bytes()
    path.write_bytes(good[:len(good)//2])
    assert save.read(path)[2]
    path.write_bytes(b'junk')
    assert path in [p for p, _ in save.saved()] and save.read(path)[2]
    path.with_suffix('.bak').unlink()
    assert path not in [p for p, _ in save.saved()]
    # An older colony gets whatever was added since.
    del w.order_who, w.colonists[0].trade, w.carts[0].wants
    version, save.VERSION = save.VERSION, '0.0.1'
    save.write(w, path)
    save.VERSION = version
    old = save.read(path)[0]
    assert old.order_who == {} and old.colonists[0].trade is None and old.carts[0].wants is None
    # A file cannot bring other code along.
    for evil in (os.system, print, save.write):
        try:
            save.Reader(__import__('io').BytesIO(pickle.dumps(evil))).load()
        except pickle.UnpicklingError:
            continue
        raise AssertionError('accepted other code')
    print('Backups, damaged files and older versions OK')


def screens():
    """The real window: play, save and exit, come back to the same colony."""
    for p in save.FOLDER.glob('*'):
        p.unlink()
    screen = pg.display.set_mode((1280, 720))
    u = ui.UI()
    click = lambda x, y: pg.event.post(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=(x, y)))
    for x, y, answer in ((561, 395, False), (712, 395, True), (640, 445, 'save')):
        click(x, y)
        assert u.confirm_exit(screen) == answer
    pg.event.post(pg.event.Event(pg.QUIT))
    assert u.confirm_exit(screen) == 'save'
    real = pg.event.get
    seen = []
    asked = ui.UI.choose_colony

    def play(*frames):
        """Runs the game with these events, one list per time it asks."""
        queue = list(frames)
        pg.event.get = lambda *a: queue.pop(0) if queue else []
        try:
            game.run(resume=True)
        finally:
            pg.event.get = real
        assert not queue
    key = lambda k: pg.event.Event(pg.KEYDOWN, key=k, mod=0, unicode='')
    down = lambda x, y: pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=(x, y))
    close = [pg.event.Event(pg.QUIT)]
    # First start: no saves, so no start screen. F5 saves, and leaving without saving keeps that one.
    play([key(pg.K_h)], *[[]]*30, [key(pg.K_F5)], [], close, [down(712, 395)])
    (path, head), = save.saved()
    first = head['time']
    # Then: pick the colony (the only row), press space to go on, save and exit through the window's X.
    def pick(self, screen, saves, notice=''):
        seen.append(len(saves))
        return saves[0][0]
    ui.UI.choose_colony = pick
    try:
        play([key(pg.K_SPACE)], *[[]]*150, close, [down(640, 445)])
    finally:
        ui.UI.choose_colony = asked
    (again, head), = save.saved()
    assert again == path and head['time'] > first and seen == [1]
    # The start screen itself.
    pg.init()                            # the game closed the window
    screen, u = pg.display.set_mode((1280, 720)), ui.UI()
    rows = save.saved()
    vh = 720
    top = max(20, vh//2-60-31)+52
    for x, y, answer in ((640, top+20, path), (500, top+62+20, 'new'), (780, top+62+20, 'quit')):
        click(x, y)
        assert u.choose_colony(screen, rows) == answer
    print('Start screen, F5, save and exit, and coming back OK')


if __name__ == '__main__':
    pg.init()
    pg.display.set_mode((1280, 720))
    import sys
    parts = dict(workshops=workshops, errands=errands, files=files, screens=screens,
                 trips1=lambda: round_trip(1), trips2=lambda: round_trip(2))
    for name in sys.argv[1:] or parts:
        parts[name]()
