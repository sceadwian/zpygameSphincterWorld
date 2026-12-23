"""Headless delivery, storage, cancellation and batch-production checks."""
from check_resources import run, stock
from sphincter import scenario, yard
from sphincter.render import Camera
from sphincter.tiles import ITEMS


def total(w,kind):
    return sum(st.count for st in list(w.items.values())+[c.carry for c in w.colonists]+[v.cargo for v in w.carts]
               if st and st.kind==kind)


def deliveries():
    w = scenario.build()
    scenario.test_drive(w,Camera(1280,720))
    w.deer.clear()
    for _ in range(60):
        w.step()
    assert all(cart.speed>0 and cart.roll>0 for cart in w.carts)
    assert w.carts[2].speed < w.carts[1].speed
    run(w,lambda: all(not v.driver for v in w.carts),8)
    loads = {w.fixtures[i]:(w.items[i].kind,w.items[i].count) for i in w.fixtures}
    assert loads=={'Shelf':('stone',6),'Chest':('wood',16),'Barrel':('water',110)},loads
    barrel = next(i for i,k in w.fixtures.items() if k=='Barrel')
    assert w.can_hold(barrel,'water')==10 and not w.can_hold(barrel,'crude_oil')
    print('Three deliveries OK')


def manual():
    w = scenario.build()
    w.deer.clear()
    c = w.colonists[0]
    for v in w.carts:
        c.give_order(w,'drive',v)
        run(w,lambda:c.cart is v)
        c.give_order(w,'move',w.start)
        run(w,lambda:c.tile()==w.start)
        assert c.cart is v and v.driver is c
    i = next(i for i,k in w.sources.items() if k=='crude_oil')
    c.give_order(w,'gather',i)
    run(w,lambda:bool(c.carry) and c.carry.count==120)
    c.manual = False
    c.cancel(w)
    assert total(w,'crude_oil')==120 and not v.driver and not c.cart
    print('Switch, travel and interruption OK')


def stations():
    w = scenario.build()
    w.deer.clear()
    c = w.colonists[0]
    x,y = w.start
    w.drop_near('wood',5,x+2,y+3)
    for dx,(name,(_,kind,n)) in zip((-5,-4,-2),yard.RECIPES.items(),strict=True):
        i = w.idx(x+dx,y-2)
        yard.place(w,*w.xy(i),name)
        yard.use(w,c,i)
        run(w,lambda:stock(w)[kind]==n)
    assert not total(w,'wood')
    for j,name in enumerate(yard.STORES):
        i = w.idx(x-5+j,y-4)
        if name in yard.industry.TANKS:
            i = next(w.idx(a,b) for a in range(x-10,x+10) for b in range(y-10,y+10)
                     if yard.fits(w,a,b,name))
        yard.place(w,*w.xy(i),name)
        for group in yard.choices(name):
            assert w.filters[i]==group
            for item in ITEMS:
                assert yard.capacity(w,i,item)>=0
            yard.use(w,c,i)
    print('Batches and filters OK')


if __name__=='__main__':
    deliveries()
    manual()
    stations()
