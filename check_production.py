import os
os.environ['SDL_VIDEODRIVER']=os.environ['SDL_AUDIODRIVER']='dummy'
import pygame as pg
from sphincter import scenario,building,workshop_demo,render,ui,yard
pg.init()
s=pg.display.set_mode((1280,720))
c=render.Camera(*s.get_size())
r=render.Renderer()
w=scenario.build()
w.deer.clear()
building.starter(w)
workshop_demo.layout(w,c,'fire')
u=ui.UI()
u.layout(s.get_size(),w)
u.show_help=False
u.station=next(i for i in w.orders if w.fixtures[i]=='Sawbench')
u.amount=0
state=dict(tool='select',paused=False,speed=0,muted=False,pixel=False,shake=False,selected=None,hover_text='')

from check_resources import run, stock
w.orders.pop(u.station)
u.draw(s,w,state)
assert u.hit((1088,252))==('production','+10')
u.production(w,'+10')
assert u.amount==40
u.production(w,'Order')
assert w.orders[u.station]==40
def total(kind):
    return sum(st.count for st in w.items.values() if st.kind==kind)
fuel,logs,lumber = map(total,('firewood','wood','lumber'))
run(w,lambda:not w.orders and all(not a.carry for a in w.colonists),220)
assert total('lumber')==lumber+40 and total('wood')==logs-10
assert total('meal')==4 and w.power==20 and total('firewood')==fuel-8
u.production(w,'Order')
u.production(w,'Stop')
assert not w.orders
for i in list(w.sources)+list(w.items)+list(w.trees):
    assert ui.details(w,i)
for i,t in enumerate(w.tiles):
    if t in ui.ROCK_WORK and w.revealed[i]:
        assert ui.details(w,i)
print('40 lumber, heat, food, fuel accounting, generation and resource cards OK')
w=scenario.build()
w.deer.clear()
workshop_demo.layout(w,c,True)
for a in w.colonists:
    a.order=None
    a.enabled.clear()
a = w.colonists[0]
x,y = w.start
x,y = x-4,y-6
for name in ('Bed','Table'):
    for turn in range(4):
        a.x,a.y = x-1.5,y+.5
        w.rotation=turn
        assert yard.fits(w,x,y,name)
        yard.place(w,x,y,name)
        j=w.idx(x,y)+(1 if turn%2==0 else w.w)
        assert not w.passable(*w.xy(j))
        if name=='Bed':
            yard.use(w,a,j)
            run(w,lambda:a.anim=='sleeping')
        r.draw(s,w,c,w.time)
        a.cancel(w)
        yard.place(w,*w.xy(j),'Remove')
        assert w.passable(*w.xy(j)) and w.passable(x,y)
print('All bed and table orientations and removals OK')

