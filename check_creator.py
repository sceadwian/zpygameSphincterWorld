"""Check the creator with a disposable crew file and dummy display."""
import os
from pathlib import Path
import tempfile

os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame as pg
from sphincter import creator, scenario, game


def main():
    pg.init()
    screen = pg.display.set_mode(creator.SIZE)
    w = scenario.build()
    crew = w.colonists
    creator.starters(crew)
    c = crew[0]
    assert not any(c.skills.values())
    c.attr['learning'] = 48
    c.gain('mining',.8)
    assert c.skills['mining']==0 and c.practice['mining']==.8
    c.gain('mining',.45)
    assert c.skills['mining']==1 and abs(c.practice['mining']-.25)<1e-6
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder)/'crew.json'
        e = creator.Editor(crew,path=path)
        for page in (0,1):
            e.action('page',page)
            e.draw(1)
            for j,(r,*_) in enumerate(e.buttons):
                assert all(not r.colliderect(other[0]) for other in e.buttons[j+1:])
        e.action('page',0)
        for style in creator.STYLES:
            e.change('head',style)
            for direction in range(4):
                e.facing=direction
                e.draw(.5)
        def click(pos):
            pg.event.post(pg.event.Event(pg.MOUSEBUTTONDOWN,button=1,pos=pos))
        click((780,135))
        pg.event.post(pg.event.Event(pg.TEXTINPUT,text='Rosie Moss'))
        click((776,498))
        click((903,657))
        assert e.run(screen)=='saved'
        assert c.name=='Rosie Moss' and c.skills['mining']==1
        fresh = scenario.build().colonists
        assert creator.load(fresh,path)
        assert fresh[0].look==c.look and fresh[0].short=='ROSI'
        assert not any(fresh[0].skills.values())
        e = creator.Editor(fresh,path=path)
        e.action('shuffle')
        e.action('cancel')
        assert fresh[0].look==c.look
    c.gain('mining',25)
    assert c.skills['mining']==20 and c.practice['mining']==1
    pg.event.post(pg.event.Event(pg.QUIT))
    game.run(create_crew=True)
    print('Creator, persistence and level progression OK')


if __name__=='__main__':
    main()
