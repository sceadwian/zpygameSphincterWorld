"""Short, player-ordered breaks. One claim per chair or bed, shared tables."""
import math
import pygame as pg
from .field_art import Pen, INK, CREAM, GOLD
from . import art, people

HINTS = {'Chair':'Sit down, or eat beside a table', 'Table':'Add a chair beside either tile for meals',
         'Bed':'Take a nap and recover exertion'}
from .industry import DISHES
SNACKS = ('meal','corn','potato','honey')+DISHES


def around(w,i):
    x,y = w.xy(i)
    for a,b in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
        if w.inside(a,b):
            yield w.idx(a,b)


def pair(w,i):
    return (i,i+(w.w if w.turns.get(i,0)%2 else 1))


def chairs(w,table):
    return [j for k in pair(w,table) for j in around(w,k) if w.fixtures.get(j)=='Chair']


def access(w,i):
    for k in (pair(w,i) if w.fixtures[i]=='Bed' else (i,)):
        for j in around(w,k):
            if w.passable(*w.xy(j)):
                yield w.xy(j)


def use(c,w,i):
    from .jobs import walk_to, hold, deliver, pick_up
    from .pathfind import find_path
    name = w.fixtures.get(i)
    if name not in HINTS:
        return
    table = None
    if name=='Table':
        table = i
        seats = chairs(w,i)
        if not seats:
            w.say('Place a chair directly beside the table.')
            return
    else:
        seats = [i]
        if name=='Chair':
            table = next((w.benches[j] for j in around(w,i) if w.fixtures.get(j)=='Table'),None)
    routes = []
    for seat in seats:
        if w.free(('bench',seat)):
            path = find_path(w,c.tile(),list(access(w,seat)))
            if path is not None:
                routes.append((len(path),seat))
    if not routes:
        w.say('Occupied or unreachable. Leave a free tile beside it.')
        return
    _,seat = min(routes)
    w.reserve(('bench',seat),c)
    if table is not None:
        w.reserve(('meal',table,seat),c)
    if c.carry:
        yield from deliver(c,w)
        if c.carry:
            return
    if table is not None:
        c.label = 'Fetching food'
        sources = [j for j,st in w.items.items() if st.kind in SNACKS ]
        sources.sort(key=lambda j: math.dist(c.tile(),w.xy(j)))
        sources.sort(key=lambda j: (not w.free(('item',j)), w.items[j].kind!='meal'))
        for j in sources:
            if find_path(w,c.tile(),[w.xy(j)]) is not None:
                break
        else:
            w.say('Meals need accessible corn, potatoes or honey.')
            return
        while not w.reserve(('item',j),c):
            yield
        if j not in w.items or w.items[j].kind not in SNACKS:
            w.say('The food is gone.')
            return
        if not (yield from walk_to(c,w,[w.xy(j)])):
            return
        if j not in w.items or w.items[j].kind not in SNACKS:
            return
        if not (yield from pick_up(c,w,j,1)):
            return
        w.release(('item',j),c)
    c.label = 'Going to bed' if name=='Bed' else 'Taking a seat'
    if not (yield from walk_to(c,w,access(w,seat))):
        w.say('Cannot reach the furniture.')
        return
    if table is not None:
        c.carry = None
    c.label = 'Sleeping' if name=='Bed' else 'Eating' if table is not None else 'Sitting'
    c.furniture = seat
    try:
        yield from hold(c,12 if name=='Bed' else 8,c.label.lower())
        c.exertion = max(0,c.exertion-c.stamina_limit()*{'Sleeping':1,'Eating':.5,'Sitting':.25}[c.label])
    finally:
        c.furniture = None


WOOD = (162,88,47)
HONEY = (219,149,76)
DARK = (102,58,40)
TEAL = (46,122,125)
LIGHT = (103,185,165)
RED = (173,67,51)


def draw(surf,x,y,T,name,c=None,now=0,direction=(0,1),turn=0):
    if turn and name!='Chair':
        # Rotate the frame and linen, keeping the sleeper's face upright.
        pad = pg.Surface((4*T,3*T),pg.SRCALPHA)
        draw(pad,1.5*T,1.85*T,T,name,None,now)
        img = pg.transform.rotate(pad,-90*turn)
        cx,cy = x+(0 if turn%2 else T*.5),y+(.15 if turn%2 else -.35)*T
        surf.blit(img,img.get_rect(center=(round(cx),round(cy))))
        if c:
            off = pg.Vector2(-.5,-.15).rotate(90*turn)*T
            people.furniture_head(surf,c,cx+off.x,cy+off.y+math.sin(now*2.7)*T*.02,T/32,'S',now)
        return
    p = Pen(surf,x,y,T/32)
    def box(a,b,u,v,col,ink=True):
        p.poly(col,(a,b),(u,b),(u,v),(a,v),ink=ink)
    def head(u,v,face):
        people.furniture_head(surf,c,*p.p(u,v),p.s,face,now)
    def leg(a,h):
        box(a,-h,a+4,0,DARK)
        box(a+1,-h,a+2,-2,HONEY,False)
    wide = name!='Chair'
    art.shadow(surf,x+T/2 if wide else x,y,(62 if wide else 24)*p.s,6*p.s,67)
    if name=='Bed':
        for a in (-13,40):
            leg(a,13)
        box(-14,-27,-9,-2,WOOD)
        box(-15,-29,-8,-25,HONEY)
        box(-11,-23,44,-6,CREAM)
        box(-13,-8,45,-3,WOOD)
        p.line(HONEY,(-12,-7),(44,-7))
        box(-9,-22,9,-9,(248,223,179))
        box(-8,-21,7,-12,(255,248,225),False)
        lift = math.sin(now*2.7) if c else 0
        if c:
            head(0,-16+lift*.5,'S')
            for k in range(2):
                t = (now*.46+k*.5)%1
                a,b = -4+7*t,-29-10*t
                for u,v in (((a,b),(a+3,b)),((a+3,b),(a,b+3)),((a,b+3),(a+3,b+3))):
                    p.line(CREAM,u,v,1)
        box(9,-24-lift,43,-6,TEAL)
        for a in (16,28,40):
            p.line(LIGHT,(a,-23-lift),(a,-7))
        for b in (-19,-12):
            p.line(LIGHT,(11,b),(42,b))
        box(8,-25-lift,14,-6,(179,215,187))
        box(40,-21,45,-3,WOOD)
        box(39,-23,46,-20,HONEY)
        for a in (-10,42):
            p.oval(GOLD,a,-5,1,1,False)
    elif name=='Table':
        for a in (-11,39):
            leg(a,14)
        box(-13,-20,45,-8,WOOD)
        box(-14,-26,46,-11,HONEY)
        for b in (-21,-16):
            p.line(WOOD,(-13,b),(45,b),.6)
        box(9,-26,23,-9,RED)
        for a in (11,21):
            p.line(CREAM,(a,-25),(a,-10))
        for a in (0,32):
            p.oval(CREAM,a,-18,7,4)
            p.oval((218,193,160),a,-18,4,2,False)
            p.line(INK,(a+9,-21),(a+9,-15))
        p.oval(DARK,16,-20,5,3)
        for a,b,col in ((14,-22,RED),(18,-22,GOLD),(16,-24,(140,178,74))):
            p.oval(col,a,b,2,2)
    else:
        if turn and not (c and c.anim=='eating'):
            direction = ((0,1),(-1,0),(0,-1),(1,0))[turn]
        for a in (-9,5):
            leg(a,11)
        if turn%2:
            u = 8 if turn==1 else -8
            box(u-2,-25,u+2,-8,WOOD)
            box(u-3,-27,u+3,-22,HONEY)
        elif turn==0:
            for a in (-9,5):
                box(a,-26,a+4,-10,WOOD)
            box(-10,-27,10,-22,HONEY)
            box(-8,-19,8,-16,WOOD)
        box(-11,-12,11,-6,HONEY)
        box(-9,-13,9,-9,TEAL)
        if c:
            dx,dy = direction
            face = ('E' if dx>0 else 'W') if dx else ('N' if dy<0 else 'S')
            m = -1 if dx<0 else 1
            eating = c.anim=='eating'
            bite = (1+math.sin(now*4))*.5 if eating else 0
            for a in (-4,4):
                p.oval(c.look['pants'],a+dx*3,-6,3,4)
                p.oval(INK,a+dx*4,-3,3,2,False)
            box(-6,-19,6,-8,c.look['shirt'])
            head(dx*1.5,-24+bite,face)
            if eating:
                p.oval(CREAM,m*8,-11,6,2)
                p.oval(GOLD,m*8,-13,4,2,False)
                p.line(INK,(m*7,-11),(m*9,-14-6*bite))
                p.oval(GOLD,m*9,-14-6*bite,1.6,1.4)
            for a in (-1,1):
                p.oval(c.look['skin'],a*6,-11-(bite*5 if a==m else 0),2.4,2.4)


        if turn==2:
            for a in (-9,5):
                box(a,-16,a+4,-4,WOOD)
            box(-10,-18,10,-13,HONEY)
            box(-8,-11,8,-8,WOOD)
