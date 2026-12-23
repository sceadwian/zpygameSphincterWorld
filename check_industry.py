"""Headless production checks. All saves are disposable and outside the colony folder."""
import os
import tempfile
from pathlib import Path
os.environ['SDL_VIDEODRIVER'] = os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame as pg
from sphincter import building,game,render,save,scenario,ui,workshop_demo,yard
from check_resources import run


def preloaded():
    """Exercise each recipe with ingredients already at its station."""
    w=scenario.build()
    w.deer.clear()
    building.starter(w)
    c=w.colonists[0]
    c.hand='knife'
    x,y=w.start
    i=w.idx(x-5,y-2)
    count=0
    for name in yard.BATCHES:
     for index,(out,n,parts) in enumerate(yard.options(name)):
        w.fixtures[i]=name
        w.formula[i]=index
        w.bins[i]=dict(parts)
        c.x,c.y=x-4.5,y-.5
        w.orders[i]=n
        before=sum(s.count for s in w.items.values() if s.kind==out)
        p=w.power
        for j,_ in enumerate(yard.process(c,w,i)):
            assert j<5000
        if i in w.firing:
            w.time=w.firing[i]+1
            yard.tick(w)
        assert not w.bins[i] and i not in w.orders,(name,index,w.bins[i])
        if out=='power':assert w.power==p+n
        elif out!='warmth':
            got=sum(s.count for s in w.items.values() if s.kind==out)-before
            assert got>=n,(name,index,out,got)
        c.end_job(w)
        count+=1
    print('Finished and accounted for',count,'preloaded recipes')


def main():
    preloaded()
    pg.init()
    screen=pg.display.set_mode((1280,720))
    cam=render.Camera(*screen.get_size())
    view=render.Renderer()
    panel=ui.UI()
    w=scenario.build()
    w.deer.clear()
    building.starter(w)
    workshop_demo.layout(w,cam,'industry')
    panel.layout(screen.get_size(),w)
    panel.show_help=False
    panel.stock_open=True
    state=dict(tool='select',paused=False,speed=0,muted=False,pixel=False,shake=False,selected=None,hover_text='')
    tank=next(i for i in w.filters if w.fixtures[i]=='Iron tank')
    assert w.put(tank,'milk',1)==1 and w.put(tank,'water',361)==1
    assert yard.inventory(w)['water']==[1200,0,0]
    vat=next(i for i in w.orders if w.fixtures[i]=='Brewery')
    assert yard.current(w,vat)[0]=='mead'
    run(w,lambda:yard.ready(w,vat),90)
    assert not yard.switch(w,vat,0)
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'industry.sav'
        save.write(w,path)
        copy,_,_=save.read(path)
        assert copy.bins==w.bins and copy.formula==w.formula
        assert yard.inventory(copy)==yard.inventory(w)
        w=copy
        run(w,lambda:vat in w.firing,90)
        save.write(w,path)
        w,_,_=save.read(path)
        assert vat in w.firing
        run(w,lambda:not w.orders,500)
        assert w.power==120
        assert sum(st.count for st in w.items.values() if st.kind=='mead')+sum(c.carry.count for c in w.colonists if c.carry and c.carry.kind=='mead')==12
        assert yard.switch(w,vat,0)
        assert yard.current(w,vat)[0]=='beer'
    print('Capacity, stock columns, resumed supplies and running batches OK')
    for name in yard.PLANS:
        w.plan=name
        view.draw(screen,w,cam,w.time,hover_tile=w.start)
        panel.draw(screen,w,state)
    w.plan=None
    panel.station=vat
    panel.amount=0
    for name in yard.BATCHES:
        w.fixtures[vat]=name
        for index,(out,n,parts) in enumerate(yard.options(name)):
            assert out in yard.ITEMS or out in yard.SPECIAL
            assert all(k in yard.ITEMS and q>0 for k,q in parts.items())
            w.formula[vat]=index
            w.bins[vat]=dict(parts)
            assert yard.ready(w,vat)
            panel.draw(screen,w,state)
            yard.draw(screen,300,340,65,name,working=True,now=1)
            yard.industry_art.status(screen,270,300,65,w,vat,True)
    print('All recipe panels, stock icons and active workshop artwork OK')
    ui.UI.confirm_exit=lambda self,screen:True
    pg.event.post(pg.event.Event(pg.QUIT))
    game.run(home_demo='industry')
    print('Industry demo launch OK')


if __name__=='__main__':
    main()

