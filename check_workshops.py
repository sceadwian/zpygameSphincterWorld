"""Check the playable workshop tour, both halves of a bench and exit controls."""
import os
os.environ['SDL_VIDEODRIVER'] = os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame as pg
from sphincter import scenario, building, game, workshop_demo, render, ui, yard
from check_resources import run, stock


def main():
    pg.init()
    screen = pg.display.set_mode((1280,720))
    cam = render.Camera(*screen.get_size())
    w = scenario.build()
    building.starter(w)
    workshop_demo.layout(w,cam)
    assert len(set(w.benches.values()))==7
    run(w, lambda:stock(w)['fabric']==2 and stock(w)['iron_bar']==1 and stock(w)['lumber']==44)
    for name in ('Stonecutter','Brick kiln','Kiln','Chopping block'):
        c = w.colonists[0]
        i = max(j for j,k in w.fixtures.items() if k==name)
        x,y = w.xy(i)
        assert not w.passable(x,y) and not yard.fits(w,x,y,'Sawbench')
        _,_,out,n = yard.BATCHES[name]
        before = stock(w)[out]
        yard.use(w,c,i)
        run(w,lambda:stock(w)[out]==before+n)
    i = next(j for j,k in w.fixtures.items() if k=='Loom')
    yard.place(w,*w.xy(i+1),'Remove')
    assert all(j not in w.benches and w.passable(*w.xy(j)) for j in (i,i+1))
    interface = ui.UI()
    for x,exit_game in ((561,False),(712,True)):
        pg.event.post(pg.event.Event(pg.MOUSEBUTTONDOWN,button=1,pos=(x,395)))
        assert interface.confirm_exit(screen)==exit_game
    ui.UI.confirm_exit = lambda self,screen: True
    pg.event.post(pg.event.Event(pg.QUIT))
    game.run(workshop_demo=True)
    print('Workshop tour, seven recipes, occupancy, removal and exit controls OK')


if __name__=='__main__':
    main()
