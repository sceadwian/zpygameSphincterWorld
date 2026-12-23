"""Hand-painted vehicle shapes. The axle stays grounded under the sprung body."""
import math
import pygame
from .field_art import Pen, INK, CREAM
from . import art

OAK = (183,100,47)
EDGE = (244,168,76)
IRON = (69,74,84)
BRASS = (234,166,62)
TEAL = (44,132,126)


def draw(surf,cam,v):
    T = cam.T
    x,y = cam.to_screen(v.x,v.y+.22)
    if not surf.get_rect().inflate(5*T,5*T).collidepoint(x,y):
        return
    m = -1 if v.dx < 0 else 1
    s = T/32
    c = v.driver
    # Pivot the chassis around the axle while braking or crossing a bump.
    pitch = v.pitch + (.045 if v.push and not c else 0)
    class Body(Pen):
        def p(self,u,z):
            return super().p(u,z+pitch*u)
    p = Body(surf,x,y+s*v.heave,s,m)
    art.shadow(surf,x,y,31*s,6*s,64)
    def plank(a,b,color,width):
        p.line(INK,a,b,width+1.8)
        p.line(color,a,b,width)
    # The hitch ends at the mitten, even when the drawbar swings around.
    start = p.p(-6 if v.push else 10,-9)
    end = p.p(-22 if v.push else 25,-12 if v.push else -4)
    if c:
        sign = 1 if v.push else -1
        h = (10 if v.push else 9)*c.scale*.85/32
        end = cam.to_screen(c.x+sign*v.dx*h,c.y+.22-.27*c.scale+sign*v.dy*.12)
    for col,width in ((INK,3.6),(EDGE,1.8)):
        pygame.draw.line(surf,col,start,end,max(1,round(width*s)))
    if not c:
        pygame.draw.circle(surf,INK,end,max(1,round(2*s)))
    if v.push and not c:
        plank((-7,-9),(-9,-1),IRON,1.7)
    plank((-12,-7),(12,-7),OAK,3)
    st = v.stack()
    if v.tank:
        # Blue enamel tank with a window into the liquid.
        p.oval(TEAL,0,-17,17,10)
        plank((-4,-27),(4,-27),BRASS,3)
        p.oval((28,57,65),0,-17,13,7.8)
        p.oval((145,200,196),0,-17,12,7,False)
        col = {'crude_oil':(68,46,86),'milk':CREAM}.get(v.fluid,(36,130,205))
        if v.fill>.01:
            # Clip a tilting surface to the elliptical sight glass.
            for j in range(-round(12*s),round(12*s)+1):
                u = j/s
                radius = 7*math.sqrt(max(0,1-(u/12)**2))
                level = 7-11*v.fill + v.slosh*u/13 + .6*math.sin(u*.45+v.roll)
                if level < radius:
                    p.line(col,(u,-17+max(-radius,level)),(u,-17+radius),1.2)
            for u in (-6,1,6):
                if v.fill>.55:
                    p.oval((163,214,233),u,-15+math.sin(u+v.roll)*1.3,.7,.7,False)
        for a in (-11,11):
            plank((a,-24),(a,-10),BRASS,2.3)
            p.oval(CREAM,a,-13,.7,.7,False)
        p.line(CREAM,(-7,-21),(-3,-22),1.4)
        plank((-16,-16),(-19,-16),IRON,2)
        plank((-19,-16),(-19,-13),BRASS,2)
        p.oval((197,61,40),-18,-19,2,1)
    else:
        w = 11 if v.push else 15
        p.poly((100,55,36),(-w,-17),(w,-17),(w-4,-7),(-w+3,-7))
        if st:
            if st.kind in ('wood','firewood','lumber'):
                for n,(u,z) in enumerate(((-8,-17),(0,-17),(8,-17),(-4,-23),(4,-23),(0,-29))):
                    if n >= st.count:
                        break
                    p.oval(OAK,u,z,4.3,4.3)
                    p.oval((255,201,120),u,z,3.1,3.1,False)
                    p.oval(BROWN,u,z,1.4,1.4,False)
            elif st.kind in art.ITEM_COLORS or st.kind in ('clay','sand','coal'):
                color,spots = art.ITEM_COLORS.get(st.kind,((197,109,72) if st.kind=='clay' else (230,182,103),None))
                for j,(u,z) in enumerate(((-6,-16),(5,-16),(0,-19),(-5,-21),(4,-23),(0,-26))):
                    if j >= st.count:
                        break
                    art._rock_lump(surf,*p.p(u,z),5.4*s,color,42+j,spots)
            else:
                art.draw_item(surf,st.kind,st.count,*p.p(0,-18),T*.84,st.meta)
        if v.push:
            p.poly((192,67,44),(-13,-16),(14,-16),(8,-7),(-8,-7))
            p.poly((234,101,55),(-11,-15),(11,-15),(6,-11),(-8,-11),ink=False)
            plank((-13,-16),(14,-16),EDGE,1.6)
        else:
            for z in (-15,-10):
                plank((-15,z),(15,z),OAK,4.5)
                p.line(EDGE,(-14,z-1.4),(14,z-1.4),.8)
            for u in (-12,12):
                plank((u,-17),(u,-7),TEAL,2)
        for u in (-6,6):
            p.oval(CREAM,u,-12,.9,.9,False)
    # Spokes rotate by the distance actually rolled. Tyres flatten slightly under load.
    for u in ((7,) if v.push else (-10,10)):
        wheel = Pen(surf,x+u*m*s,y-5.3*s,s,m)
        wheel.oval(IRON,0,0,6,5.9-.35*v.load())
        wheel.oval((96,58,43),0,0,4.4,4.4)
        for j in range(5):
            a = j*math.tau/5 + v.roll
            wheel.line(EDGE,(0,0),(4*math.cos(a),4*math.sin(a)),1.1)
        wheel.oval(BRASS,0,0,1.7,1.7)


BROWN = (140,73,42)

