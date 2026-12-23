"""Workshop illustrations anchored on the floor, with 32 units per tile."""
import math
import pygame as pg
from . import art
from .field_art import Pen, INK, CREAM, GOLD

OAK = (167,88,43)
RIM = (242,164,80)
STEEL = (97,117,133)
SILVER = (189,208,210)
DARK = (62,61,69)
TEAL = (38,135,128)
RED = (185,65,46)


def product(surf,x,y,s,kind):
    p = Pen(surf,x,y,s)
    if kind=='fabric':
        for v,c in [(4,TEAL),(-1,RED),(-6,CREAM)]:
            p.poly(c,(-10,v-3),(8,v-3),(10,v+2),(-9,v+2))
            p.oval(c,-8,v,2.5,2.5)
    else:
        for u,v in ((-4,2),(5,2),(0,-4)):
            col = STEEL if kind=='iron_bar' else (146,139,132)
            p.poly(col,(u-6,v+3),(u-4,v-3),(u+4,v-3),(u+6,v+3))
            p.line(SILVER,(u-3,v-2),(u+3,v-2),1.5)


def draw(surf,x,y,T,name,working=False,hot=False,now=0,loaded=True):
    p = Pen(surf,x,y,T/32)
    def box(a,b,c,d,col):
        p.poly(col,(a,b),(c,b),(c,d),(a,d))
    def bar(a,b,color,w=2):
        p.line(INK,a,b,w+1.6)
        p.line(color,a,b,w)
    def board(a,b,c,d):
        box(a,b,c,d,OAK)
        p.line(RIM,(a+1,b+1),(c-1,b+1))
        for u in (a+2,c-2):
            p.oval(INK,u,b+3,.7,.7,False)
    def wheel(u,v,r,t):
        p.oval(STEEL,u,v,r,r)
        p.oval(DARK,u,v,r*.76,r*.76)
        for j in range(6):
            a = t+j*math.pi/3
            p.line(SILVER,(u,v),(u+r*.8*math.cos(a),v+r*.8*math.sin(a)),1.3)
        p.oval(GOLD,u,v,r*.2,r*.2)
    swing = math.sin(now*10) if working else 0
    art.shadow(surf,x,y,63*p.s,9*p.s,83)
    if name in ('Kitchen','Smithy','Fireplace','Generator'):
        lit = hot or working
        stone = (121,113,105)
        body = {'Kitchen':TEAL,'Smithy':DARK,'Generator':(112,132,72),'Fireplace':stone}[name]
        box(-24,-39,-16,-20,DARK)
        box(-26,-41,-14,-37,STEEL)
        box(-28,-23,5,-2,body)
        box(-30,-26,7,-22,STEEL)
        box(-24,-19,1,-4,INK)
        for a in ((-19,-9) if loaded or lit else ()):
            box(a,-9,a+8,-5,BROWN)
            p.oval(RIM,a+2,-7,2,2)
        if lit:
            for j,a in enumerate((-18,-12,-6)):
                h = 15+3*math.sin(now*12+j*3)
                p.poly((250,87,26),(a-4,-7),(a+1,-h),(a+4,-7),ink=False)
                p.poly(GOLD,(a-2,-7),(a,-h*.78),(a+3,-7),ink=False)
            for j in range(3):
                phase = (now*1.4+j/3)%1
                p.oval(GOLD,-17+6*j,-10-phase*9,.6,.6,False)
        if working:
            u = 7-13*(1+swing)/2
            bar((u,-7),(u+13,-4),OAK,4)
            p.oval(RIM,u+13,-4,2,2)
        if name=='Kitchen':
            p.oval(DARK,-9,-31,13,7)
            p.oval(RED if lit else INK,-9,-35,13,4)
            for a in ((-15,-9,-4) if lit else ()):
                p.oval(GOLD,a,-35,2,1,False)
                if lit:
                    p.line(CREAM,(a,-39),(a+math.sin(now*4+a)*2,-43))
            board(9,-16,28,-3)
            p.oval(CREAM,18,-18,9,3)
            bar((13,-19),(24+swing*4,-31),RIM,2)
            p.oval(OAK,24+swing*4,-31,3,4)
        elif name=='Smithy':
            board(10,-13,26,-1)
            p.poly(STEEL,(4,-24),(30,-24),(26,-19),(21,-18),(23,-14),(12,-14),(13,-19))
            p.line(SILVER,(5,-23),(29,-23))
            bar((26,-10),(17,-29+swing*4),OAK,3)
            box(12,-33+swing*4,23,-27+swing*4,STEEL)
            if lit:
                p.line(GOLD,(9,-24),(19,-24),2)
        elif name=='Generator':
            box(5,-27,28,-2,body)
            wheel(17,-13,10,now*4 if lit else 0)
            box(9,-34,24,-25,DARK)
            for a in (12,16,20):
                box(a,-31,a+2,-28,GOLD if lit else STEEL)
            p.poly(GOLD,(-13,-36),(-6,-36),(-10,-31),(-6,-31),(-14,-24),(-12,-30),(-16,-30))
        else:
            for u in (-29,3):
                for v in (-22,-15,-8):
                    box(u,v,u+5,v+6,stone)
            board(-30,-29,10,-24)
            for u,v in ((15,-6),(25,-6),(20,-14)):
                p.oval(BROWN,u,v,5,5)
                p.oval(RIM,u,v,3,3,False)
        return
    if name in ('Sawbench','Stonecutter'):
        for u in (-26,19):
            board(u,-19,u+7,0)
            box(u,-4,u+7,-1,DARK)
        board(-21,-10,21,-6)
        board(-30,-20,30,-13)
        if name=='Sawbench':
            for u in (-13,0,13):
                p.oval(OAK,u,-12,4,4)
                p.oval(RIM,u,-12,3,3,False)
                p.oval(OAK,u,-12,1,1,False)
            if loaded or working:
                box(-26,-28,19,-20,OAK)
                p.line(RIM,(-24,-26),(16,-26))
                p.oval(CREAM,19,-24,5,5)
                p.oval(OAK,19,-24,3,3)
                p.oval(RIM,19,-24,1,1,False)
            a = swing*5
            p.poly(SILVER,(a-18,-24),(a+4,-42),(a+10,-35),(a-12,-23))
            for j in range(6):
                u,v = a-12+3*j,-23-1.65*j
                p.poly(STEEL,(u,v),(u+2,v+1.7),(u+3,v-1.65))
            p.oval(RED,a+9,-40,6,5)
            p.oval(INK,a+9,-40,3,2)
            box(-29,-25,-23,-11,TEAL)
            bar((-26,-13),(-26,-4),SILVER)
        else:
            for u,v in (((-21,-21),(-10,-21),(-17,-28)) if loaded or working else ()):
                box(u-6,v-7,u+6,v,(153,146,140))
                p.line(CREAM,(u-5,v-6),(u+5,v-6))
            box(4,-26,26,-16,DARK)
            wheel(15,-29,12,now*7 if working else 0)
            bar((15,-28),(15,-13),TEAL,4)
            bar((-6,-33),(0,-24),GOLD)
    elif name=='Loom':
        box(-23,-39,23,-6,DARK)
        for u in range(-21,23,3):
            p.line(CREAM,(u,-38),(u,-14))
        for u in (-27,21):
            board(u,-43,u+6,0)
        board(-28,-42,28,-36)
        board(-25,-13,25,-7)
        box(-18,-20,18,-2,TEAL)
        for v in (-17,-5):
            p.line(GOLD,(-17,v),(17,v),2)
        for u in range(-12,13,8):
            p.poly(CREAM,(u-3,-11),(u,-14),(u+3,-11),(u,-8),ink=False)
        board(-23,-28+swing*2,23,-24+swing*2)
        p.oval(RED,swing*13,-22,7,2.5)
        for u in range(-16,18,3):
            p.line(CREAM,(u,-2),(u,1))
    else:
        smelt = name=='Smelter'
        brick = name=='Brick kiln'
        clay = STEEL if smelt else ((180,77,48) if brick else (168,106,67))
        box(-17,-45,-4,-23,clay)
        box(-19,-47,-2,-42,DARK)
        box(-17,-39,-4,-36,GOLD if smelt else RIM)
        p.oval(clay,-7,-18,21,18)
        box(-28,-18,14,-1,clay)
        for v in (-27,-20,-13,-6):
            w = 16 if v==-27 else 20
            p.line(INK,(-7-w,v),(-7+w,v))
            for u in range(-7-w+4+(v%2)*6,-7+w,11):
                p.line(INK,(u,v),(u,v+6))
        if smelt:
            for v in (-24,-9):
                box(-28,v,14,v+4,DARK)
                for u in (-25,-19,6,11):
                    p.oval(GOLD,u,v+2,.9,.9,False)
        p.oval(DARK,-7,-12,13,13)
        box(-20,-11,6,-1,DARK)
        p.oval(INK,-7,-11,10,10,False)
        if hot or working:
            for j,u in enumerate((-13,-7,-2)):
                h = 14+4*math.sin(now*13+j*4)
                p.poly((254,99,32),(u-4,-5),(u+1,-h),(u+4,-5),ink=False)
                p.poly(GOLD,(u-3,-5),(u+1,-h*.7),(u+3,-5),ink=False)
        for v in (-5,-2):
            p.line(STEEL,(-18,v),(4,v),1.5)
        if smelt:
            box(11,-23,27,-4,OAK)
            for j in range(4):
                p.line(RIM,(12,-7-4*j),(26,-7-4*j))
            bar((9,-25),(29,-23+swing*4),BROWN,3)
            product(surf,x+20*p.s,y-4*p.s,p.s*.9,'iron_bar')
        elif brick:
            for u,v in ((14,0),(24,0),(19,-6),(14,-12)):
                box(u-5,v-6,u+5,v,RED)
                p.line(RIM,(u-4,v-5),(u+4,v-5))
        else:
            for u,v in ((14,-5),(24,-5),(19,-13)):
                p.oval(OAK,u,v,5,5)
                p.oval(RIM,u,v,3.5,3.5)
                p.oval(BROWN,u,v,1.5,1.5,False)


BROWN = (116,64,34)

