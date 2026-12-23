"""Cut-paper wildlife and resource illustrations, drawn in local 32-unit coordinates."""
import math
import pygame as pg

INK = (47,33,31)
CREAM = (255,241,207)
LEAF = (66,125,54)
LIGHT = (144,184,64)
GOLD = (244,177,47)
BROWN = (133,82,47)
PALETTE = dict(water=(77,185,223), crude_oil=(54,44,67), clay=(193,95,65), sand=(237,197,120),
               potato=(205,149,78), grain=GOLD, wheat=GOLD, cotton=(255,251,231), cannabis=LEAF,
               smoke=(110,91,135), hemp=(163,165,75), wool=CREAM, fat=(252,203,164),
               rubber=(75,76,84), honey=GOLD, bones=CREAM)


class Pen:
    def __init__(self, surf, x, y, scale, mirror=1):
        self.surf,self.x,self.y,self.s,self.m = surf,x,y,scale,mirror

    def p(self,x,y):
        return round(self.x+x*self.s*self.m), round(self.y+y*self.s)

    def oval(self,c,x,y,w,h,ink=True):
        r = pg.Rect(0,0,max(1,round(2*w*self.s)),max(1,round(2*h*self.s)))
        r.center = self.p(x,y)
        o = max(1,round(self.s))
        if ink:
            pg.draw.ellipse(self.surf,INK,r.inflate(o*2,o*2))
        pg.draw.ellipse(self.surf,c,r)

    def poly(self,c,*pts,ink=True):
        points = [self.p(*p) for p in pts]
        pg.draw.polygon(self.surf,c,points)
        if ink:
            pg.draw.polygon(self.surf,INK,points,max(1,round(self.s)))

    def line(self,c,a,b,width=1):
        pg.draw.line(self.surf,c,self.p(*a),self.p(*b),max(1,round(width*self.s)))


def animal(surf,x,y,T,kind,coat,size,m,phase,moving,down,lying,marked,face):
    from .art import shadow
    s = T/32 * .85 * size
    shadow(surf,x,y,30*s,7*s,65)
    fox,bear = kind=='fox',kind=='bear'
    dark = tuple(int(v*.65) for v in coat) if kind!='sheep' else (94,73,62)
    step = math.sin(phase*6.28) if moving else 0
    b = Pen(surf,x,y,s,m)
    for j,u in enumerate((-9,6,-6,9)):
        t = u + (-1)**j * (step*3+lying*6)
        b.line(INK,(u,-11+lying*6),(t,-2),5 if bear else 3.8)
        b.line(dark if j<2 else coat,(u,-11+lying*6),(t,-2),3 if bear else 2)
        b.oval(INK,t,-1,2,1.4,False)
    y += (lying*7-abs(step))*s
    b = Pen(surf,x,y,s,m)
    if kind=='rat':
        b.line((208,124,126),(-10,-12),(-23,-5),2)
        b.line((208,124,126),(-23,-5),(-30,-10),2)
    elif kind=='chicken':
        for u in (-17,-13,-9):
            b.oval(BROWN,u,-19,3,7)
    elif fox:
        b.poly(coat,(-8,-13),(-17,-19),(-27,-18),(-21,-10),(-15,-8),(-8,-10))
        b.poly(CREAM,(-26,-18),(-20,-18),(-21,-15),(-19,-14),(-21,-11),ink=False)
    else:
        b.oval(coat,-12,-14,3,3)
    b.oval(coat,0,-12,13,9 if bear else 7)
    b.oval(CREAM if fox else dark,2,-9,8,3,False)
    if kind=='sheep':
        for j in range(10):
            a=j*math.pi/5
            b.oval(coat,10*math.cos(a),-13+6*math.sin(a),5,4.6)
        b.oval(coat,0,-13,12,8,False)
        for u in (-7,-2,3):
            b.oval((222,207,179),u,-10,2.6,2,False)
    if kind=='cow':
        for u,v in ((-7,-14),(-2,-9),(3,-15)):
            b.oval((68,54,48),u,v,4,3,False)
        b.oval((245,155,151),-4,-5,4,2.5)
    if kind in ('bison','boar'):
        for u in range(-6,11,4):
            b.oval(dark,u,-17 if kind=='boar' else -19,5,5 if kind=='boar' else 8)
    if kind=='pig':
        b.oval(coat,-15,-15,2,2)
    if kind=='chicken':
        down *= .6
    h = Pen(surf,x+m*s*(12+down*3),y+s*(-18+down*11+lying*4),s,m)
    fur = dark if kind in ('sheep','bison') else coat
    if kind in ('cow','bison','goat'):
        for d in (-1,1):
            tip = -17 if kind=='goat' else -11
            h.poly(CREAM,(d*3,-4),(d*8,-7),(d*(9 if kind=='goat' else 13),tip),(d*10,-4),(d*5,0))
    if kind=='goat':
        h.poly(CREAM,(-3,5),(3,14),(5,5))
    if kind=='chicken':
        for u in (-4,0,4):
            h.oval((209,54,39),u,-8,2.7,4)
        h.oval((209,54,39),5,8,3,4)
    for sign in (-1,1):
        u = 5*sign
        if fox:
            h.poly(coat,(u-4,-3),(u+sign*2,-14),(u+4,-3))
            h.poly(INK,(u-2,-4),(u+sign*1.6,-10),(u+2,-4),ink=False)
        elif kind=='rat':
            h.oval(fur,u,-7,5,5)
            h.oval((247,165,166),u,-7,3.5,3.5,False)
        elif kind=='chicken':
            continue
        elif bear:
            h.oval(fur,u,-6,3.5,3.5)
            h.oval(dark,u,-6,2,2,False)
        else:
            h.oval(fur,u*1.6,-3,4,2.4)
    h.oval(fur,0,0,8.5,8)
    if kind=='sheep':
        for u in (-5,0,5):
            h.oval(coat,u,-6,3.5,3,False)
    if fox:
        h.poly(CREAM,(-9,0),(2,3),(10,-1),(6,6),(1,8),(-5,6),ink=False)
    h.oval((194,142,91) if bear else CREAM,3,4,5,3.5,False)
    h.oval(INK,5,3,2.4,1.6,False)
    if kind in ('pig','boar','cow','bison'):
        h.oval((247,139,146) if kind in ('pig','cow') else (161,106,74),4,5,6,3.4)
        for u in (2,6):
            h.oval(INK,u,5,.85,1.35,False)
        if kind=='boar':
            for u in (-1,9):
                h.poly(CREAM,(u-2,7),(u-2,1),(u+2,6))
        if kind=='bison':
            for u in (-6,-2,2,6):
                h.oval((77,46,33),u,-6,3.3,3,False)
            h.poly(dark,(-6,5),(-3,12),(1,7))
    if kind=='chicken':
        h.poly(GOLD,(1,2),(14,4),(3,8))
    for u in (-2,3):
        if face in ('dead','ouch') or lying>.5:
            for d in (-1,1):
                h.line(INK,(u-2,-1-2*d),(u+2,-1+2*d),1.5)
        else:
            h.oval((255,255,248),u,-1,2.3,2.8)
            h.oval(INK,u+.65,-1,1,1.3,False)
        if bear or kind in ('boar','bison'):
            h.line(INK,(u+(-3 if u<0 else 3),-5),(u,-3),1.8)
    if marked:
        pg.draw.circle(surf,(245,65,54),b.p(0,-13),max(3,round(10*s)),max(1,round(1.5*s)))
        for d in (-1,1):
            b.line((245,65,54),(12*d,-13),(5*d,-13),2)
            b.line((245,65,54),(0,-13+12*d),(0,-13+5*d),2)


def source(surf,x,y,T,kind,ready=True):
    p = Pen(surf,x,y,T/32)
    if kind in ('honey','rubber'):
        p.oval((76,50,34),0,-2,6,2,False)
        if kind=='honey':
            for j,w in enumerate((4,6,7,6)):
                p.oval(GOLD if ready else BROWN,0,-15+j*3,w,2.5)
            p.oval(INK,1,-8,1.6,1.8,False)
            if ready:
                for u,v in ((-9,-12),(8,-18)):
                    p.oval(CREAM,u,v-2,2,1)
                    p.oval(GOLD,u,v,2,1.3)
                    p.line(INK,(u,v-1),(u,v+1))
        else:
            p.line(CREAM,(-4,-17),(4,-14),2)
            p.line(CREAM,(4,-14),(0,-10),1.5)
            p.poly((92,116,122),(-6,-10),(6,-10),(4,-4),(-4,-4))
            p.oval(CREAM if ready else INK,0,-10,5,1.6)
        return
    col = PALETTE[kind]
    if kind in ('clay','sand'):
        earth = (134,92,64) if kind=='clay' else (213,178,112)
        p.oval(earth,0,1,15.8,12,False)
        for a,b in ((-12,-9),(11,10),(-10,11),(10,-9)):
            p.oval(earth,a,b,3,2,False)
    p.poly(tuple(int(v*.68) for v in col),(-15,0),(-11,-9),(5,-11),(14,-6),(15,5),(6,10),(-9,9))
    p.oval(col,0,-2,12,6,False)
    if kind=='crude_oil':
        for u,v in ((-6,-3),(5,1),(3,-7)):
            p.oval((89,71,106),u,v,3,2)
            p.oval((185,170,210),u-1,v-1,1,.6,False)
        p.poly(INK,(0,-18),(-4,-11),(-2,-8),(2,-8),(4,-11))
    else:
        for u,v in ((-7,1),(0,-4),(6,3)):
            p.poly(col,(u-5,v),(u-2,v-5),(u+2,v-6),(u+5,v),(u,v+2))
            p.line(CREAM,(u-2,v-4),(u+2,v-5))


def crop(surf,x,y,T,kind,growth,sway):
    p = Pen(surf,x,y,T/32)
    if growth < .1:
        p.oval(BROWN,0,0,4,2)
        return
    ripe = growth >= 1
    for j,u in enumerate((-7,0,7)):
        h = (14 if kind=='potato' else 25)*growth*(1 if j==1 else .78)
        a = u+sway*2
        p.line(LEAF,(u,0),(a,-h),2)
        if kind=='wheat':
            for k in range(6):
                p.oval(GOLD if ripe else LIGHT,a+(-1)**k*1.5,-h+k*1.8,1.5,2,False)
        elif kind=='cannabis':
            for d in (-2,-1,0,1,2):
                p.poly(LEAF if d%2 else LIGHT,(a-1,-h+4),(a+d*4,-h-6+abs(d)*3),(a+1,-h+5))
            if ripe:
                p.oval((163,108,165),a,-h,2,3)
        else:
            for d in (-1,1):
                p.oval(LEAF if d<0 else LIGHT,a+3*d,-h+3,4,3)
            if ripe:
                if kind=='potato':
                    p.oval(PALETTE[kind],u,-1,4,3)
                else:
                    for dx in (-2,2,0):
                        p.oval(CREAM,a+dx,-h+abs(dx),3,3)


def goods(surf,kind,x,y,s):
    p = Pen(surf,x,y,s)
    if kind in ('lumber','firewood'):
        for j in range(3):
            v = 5-j*4
            a = 12 if kind=='lumber' else 8
            p.poly((206,136,66),(-a,v),(a,v-4),(a,v),(-a,v+4))
            if kind=='firewood':
                p.oval(CREAM,-a,v+2,2,2)
    elif kind=='milk':
        p.oval(CREAM,0,1,7,9)
        p.poly((84,149,193),(-5,-7),(-5,-11),(5,-11),(5,-7))
    elif kind in ('tusks','feathers'):
        for u in (-4,3):
            p.poly(CREAM,(u-3,7),(u,-4),(u+6,-8),(u+3,2))
    else:
        for u,v in ((-5,2),(4,3),(0,-4)):
            p.oval(CREAM if kind=='eggs' else (59,55,58),u,v,4,5)


def item(surf,kind,x,y,s):
    p = Pen(surf,x,y,s)
    if kind=='shovel':
        p.line(INK,(-9,10),(7,-6),4)
        p.line(BROWN,(-9,10),(7,-6),2)
        p.poly((160,182,192),(1,-7),(8,-12),(12,-12),(12,-7),(7,-1))
        p.oval(BROWN,-9,9,3,3)
    elif kind in ('bucket','water','crude_oil'):
        p.oval((154,177,185),0,-4,7,7)
        p.poly((115,143,152),(-9,-4),(9,-4),(6,8),(-6,8))
        p.line(CREAM,(-5,-3),(-4,6),1.5)
        p.oval(PALETTE.get(kind,(69,82,85)),0,-4,8,2.5)
    elif kind.endswith('_seed'):
        p.poly((210,166,111),(-7,-8),(7,-8),(9,7),(-9,7))
        p.oval(PALETTE[kind[:-5]],0,0,5,4)
        p.line(CREAM,(-6,-5),(6,-5))
    elif kind=='bones':
        p.line(INK,(-6,5),(6,-5),6)
        p.line(CREAM,(-6,5),(6,-5),4)
        for d in (-1,1):
            for u in (-1,1):
                p.oval(CREAM,d*6+u*1.5,-5*d+u*1.5,2.5,2.5)
    elif kind in ('hemp','grain'):
        for u in (-5,-2,1,4):
            p.line(PALETTE[kind],(u-4,7),(u+4,-7),3)
            p.oval(PALETTE[kind],u+4,-7,2,3)
        p.line(BROWN,(-6,-2),(6,2),3)
    elif kind=='rubber':
        for v in (3,-2):
            p.oval(PALETTE[kind],0,v,9,4)
            p.oval(INK,0,v,5,2,False)
    else:
        for u,v in ((-5,3),(5,3),(0,-3)):
            p.oval(PALETTE[kind],u,v,5,4)
            p.oval(CREAM,u-1,v-1,2,1,False)

