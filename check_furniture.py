"""Run with .venv/Scripts/python.exe check_furniture.py."""
import os
os.environ['SDL_VIDEODRIVER'] = os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame as pg
from sphincter import scenario, building, game, workshop_demo, render, ui, yard
from check_resources import run


def main():
    pg.init()
    screen = pg.display.set_mode((1280,720))
    cam = render.Camera(*screen.get_size())
    w = scenario.build()
    w.deer.clear()  # Exclude food theft from the consumption check.
    building.starter(w)
    workshop_demo.layout(w,cam,True)
    a,b,c = w.colonists
    for worker in w.colonists:
        worker.exertion = worker.stamina_limit()
        worker.enabled.clear()
    def count():
        return sum(st.count for st in w.items.values() if st.kind in yard.furniture.SNACKS)
    def anchors(name):
        return [i for i,j in w.benches.items() if i==j and w.fixtures[i]==name]
    assert len(anchors('Bed'))==3 and len(anchors('Chair'))==4
    table, = anchors('Table')
    before = count()
    run(w,lambda:all(o.furniture is not None for o in w.colonists))
    assert a.anim==b.anim=='eating' and c.anim=='sleeping'
    assert count()==before-2 and a.furniture!=b.furniture
    renderer = render.Renderer()
    renderer.draw(screen,w,cam,w.time,c)
    for i in (table+1,a.furniture,c.furniture+1):
        yard.place(w,*w.xy(i),'Remove')
        assert i in w.fixtures
    seat = a.furniture
    a.cancel(w)
    assert w.free(('bench',seat)) and a.furniture is None
    yard.use(w,a,c.furniture+1)
    w.step()
    assert a.furniture is None and c.anim=='sleeping'
    run(w,lambda:c.furniture is None)
    assert c.exertion==0 and b.exertion<b.stamina_limit()/2
    yard.use(w,a,table+1)
    run(w,lambda:a.anim=='eating')
    assert count()==before-3
    a.cancel(w)
    yard.place(w,*w.xy(table+1),'Remove')
    assert table not in w.fixtures and table+1 not in w.fixtures
    yard.use(w,a,seat)
    run(w,lambda:a.anim=='sitting')
    assert count()==before-3
    interface = ui.UI()
    interface.layout(screen.get_size(),w)
    state = dict(tool='select',paused=False,speed=0,muted=False,pixel=False,shake=False,selected=a,hover_text='')
    interface.show_help = False
    interface.draw(screen,w,state)
    assert interface.hit((165,220))==('place','Furniture')
    w.plan = 'Bed'
    interface.draw(screen,w,state)
    ui.UI.confirm_exit = lambda self,screen: True
    pg.event.post(pg.event.Event(pg.QUIT))
    game.run(home_demo=True)
    print('Furniture menu, meals, naps, sitting, cancellation and removal OK')


if __name__=='__main__':
    main()
