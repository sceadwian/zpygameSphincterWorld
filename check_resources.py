"""Run with .venv/Scripts/python.exe check_resources.py. No window required."""
from collections import Counter
import math
from sphincter import scenario, game, resources
from sphincter.tiles import SOURCES, CROPS, MINERALS, URANIUM, FLOOR, GRASS
from sphincter.render import Camera
from sphincter.ui import describe


def run(w, condition, seconds=90):
    for _ in range(60*seconds):
        w.step()
        if condition():
            return
    raise AssertionError(([(c.label,c.hand,c.carry) for c in w.colonists],list(w.log)))


def stock(w):
    counts = Counter()
    for i, st in w.items.items():
        if i in w.stockpile:
            counts[st.kind] += st.count
    return counts


def gather():
    w = scenario.build()
    cam = Camera(800,600)
    for _ in range(15):
        resources.locate(w,cam)
    w.deer.clear()
    c = w.colonists[0]
    for kind, (_,tool) in SOURCES.items():
        if tool:
            c.give_order(w,'equip',tool)
            run(w,lambda: c.hand==tool)
        sites = w.shore if kind=='water' else [i for i,k in w.sources.items() if k==kind]
        i = min(sites,key=lambda i:math.dist(w.xy(i),w.start))
        x,y = w.xy(i)
        before = w.tiles[i]
        game.right_click(w,c,x+.5,y+.5)
        run(w,lambda: stock(w)[kind]>0)
        assert w.tiles[i]==before
        if not tool:
            assert 'refilling' in describe(w,x,y)
            run(w,lambda: w.time>w.refills[i],92)
            game.right_click(w,c,x+.5,y+.5)
            run(w,lambda: stock(w)[kind]==6)
            w.chop_tree(i,1000,x)
            assert not w.source(i) and i not in w.refills
    print('Gathering, restocking and felling OK')


def farm():
    w = scenario.build()
    w.deer.clear()
    c = w.colonists[0]
    c.give_order(w,'equip','hoe')
    x,y = w.start
    for j,kind in enumerate(CROPS):
        w.active_crop = kind
        tile = x-3,y-3+j
        assert game.apply_rect(w,'field',tile,tile)==1
    run(w,lambda: len(w.crops)==5,90)
    assert {cr.kind for cr in w.crops.values()}==set(CROPS)
    for cr in w.crops.values():
        cr.growth = 1
    initial = stock(w)
    run(w,lambda: all(stock(w)[k]>initial[k] for k in (*CROPS.values(),'hemp')),90)
    print('Mixed planting, harvest and hauling OK')


def mine():
    w = scenario.build()
    assert all(any(t==kind and not w.revealed[i] for i,t in enumerate(w.tiles)) for kind in MINERALS)
    c = w.colonists[0]
    c.give_order(w,'equip','pickaxe')
    run(w,lambda:c.hand=='pickaxe')
    x,y = w.start
    for j,kind in enumerate((URANIUM, *[k for k in MINERALS if k!=URANIUM])):
        i = w.idx(x+7+j,y)
        w.tiles[i] = kind
        w.mine_marks.add(i)
        run(w,lambda:w.tiles[i]==FLOOR)
        assert w.items[i].kind==MINERALS[kind][0]
        if kind==URANIUM:
            assert 0<c.health<100
    print('Veins, drops and injury OK')


def wildlife():
    w = scenario.build()
    c = w.colonists[0]
    bear,fox = [next(d for d in w.deer if d.species==k) for k in ('bear','fox')]
    bear.x,bear.y = c.x,c.y
    bear.update(w)
    assert c.health==86
    x,y = w.start
    fox.x,fox.y = x-5.5,y-4.5
    i = w.idx(*fox.tile())
    w.tiles[i] = FLOOR
    w.put(i,'potato',3)
    fox.update(w)
    assert w.items[i].count==3
    w.tiles[i] = GRASS
    fox.next_plan = 0
    fox.update(w)
    assert w.items[i].count==2 and c.health==86
    animals = {d.species:d for d in w.deer}
    w.deer.clear()
    c.give_order(w,'equip','knife')
    run(w,lambda:c.hand=='knife')
    for species,extras in [('deer',['leather','bones']),('bear',['fat','bones']),('sheep',['wool','fat'])]:
        d = animals[species]
        w.deer.append(d)
        d.x,d.y = x-2.5,y+.5
        before = stock(w)
        d.die(w)
        run(w,lambda:all(stock(w)[k]>before[k] for k in ['meat']+extras),90)
    print('Bear, fox, carcasses and animal yields OK')


if __name__ == '__main__':
    gather()
    farm()
    mine()
    wildlife()


