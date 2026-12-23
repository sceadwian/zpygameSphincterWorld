"""Headless regression checks for construction 0.01."""
from sphincter import building, cabin, scenario, yard
from sphincter.pathfind import find_path
from sphincter.render import Camera
from check_resources import run, stock
from check_haul import total


def main():
    w = scenario.build()
    building.starter(w)
    cabin.layout(w,Camera(1280,720))
    x,y = w.start
    x -= 5
    y -= 5
    assert len(w.sites)==44
    run(w,lambda:not w.sites,220)
    assert [len(layer) for layer in w.layers]==[10,19,15]
    assert not w.passable(x,y)
    assert not w.passable(x+1,y+3)
    door = w.idx(x+2,y+3)
    inside,outside = (x+2,y+1),(x+2,y+5)
    assert (x+2,y+3) in find_path(w,inside,[outside])
    assert find_path(w,inside,[outside],wildlife=True) is None
    assert w.roads[w.idx(*outside)]>1
    assert len(w.openings)==2
    c = w.colonists[0]
    c.give_order(w,'move',inside)
    run(w,lambda:c.tile()==inside)
    c.give_order(w,'move',outside)
    run(w,lambda:w.openings[door]>.1)
    run(w,lambda:c.tile()==outside)
    building.remove(w,w.idx(x,y))
    assert w.idx(x,y) in w.blocked
    building.remove(w,w.idx(x,y))
    assert w.passable(x,y)
    print('Cabin, routing, layered removal OK')
    w = scenario.build()
    w.deer.clear()
    building.starter(w)
    pos = (x,y)
    i = w.idx(*pos)
    before = total(w,'wood')
    building.plan(w,pos,pos)
    run(w,lambda:w.sites[1,i].delivered>0)
    building.remove(w,i,True)
    for _ in range(160):
        w.step()
    assert total(w,'wood')==before and w.passable(*pos)
    w.design = building.Site('Roof','wood')
    building.plan(w,pos,pos)
    assert not building.supported(w,i)
    assert building.choose(w.colonists[0],w) is None
    building.remove(w,i)
    pos = x+1,y+1
    i = w.idx(*pos)
    run(w,lambda:yard.fits(w,*pos,'Brick kiln'))     # an idle colonist may be standing there
    yard.place(w,*pos,'Brick kiln')
    w.drop_near('clay',3,*w.start)
    initial = stock(w)['brick']
    yard.use(w,w.colonists[0],i)
    run(w,lambda:stock(w)['brick']==initial+8)
    print('Refunds, roof support and brick firing OK')


if __name__=='__main__':
    main()

