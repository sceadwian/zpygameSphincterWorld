"""Optional playable construction example using the normal job queue on seed 1."""
from . import building


def layout(w,cam):
    x,y = w.start
    x -= 5
    y -= 5
    def line(kind,mat,a,b,u,v):
        w.design = building.Site(kind,mat)
        building.plan(w,(x+a,y+b),(x+u,y+v))

    line('Floor','lumber',1,1,3,2)
    line('Wall','wood',0,0,4,0)
    line('Wall','wood',0,1,0,3)
    line('Wall','wood',4,1,4,3)
    line('Window','lumber',1,3,1,3)
    line('Door','wood',2,3,2,3)
    line('Window','lumber',3,3,3,3)
    line('Road','stone',2,4,2,7)
    line('Fence','wood',5,0,9,0)
    line('Gate','wood',7,0,7,0)
    line('Roof','brick',0,0,4,2)
    w.design = building.Site('Wall','wood')
    cam.zoom = 2
    cam.center_on(x+3.5,y+3.5)
    w.log.clear()
    w.say('Cabin build   /   J to plan   /   Y to peek inside   /   + to speed up')

