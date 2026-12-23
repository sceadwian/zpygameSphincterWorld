"""Cut-paper props shared by the placement palette, catalogue and world."""
import math
from .field_art import Pen, INK, CREAM, GOLD
from . import art
from .industry import TANKS

OAK=(162,85,44)
RIM=(238,164,85)
IRON=(78,91,102)
EDGE=(177,195,196)
MINT=(87,178,152)
RUST=(178,66,41)
SKY=(128,211,226)
JUICE=dict(water=SKY,milk=CREAM,beer=(229,144,44),ale=(168,79,24),mead=GOLD,
           vodka=(189,223,232),petrol=(205,153,70),crude_oil=(59,44,55),acid=(141,214,61),extract=(148,98,176))


def brush(surf,x,y,T):
    p=Pen(surf,x,y,T/32)
    def box(a,b,c,d,col,edge=True):
        p.poly(col,(a,b),(c,b),(c,d),(a,d),ink=edge)
    def rod(a,b,u,v,col,w=2):
        p.line(INK,(a,b),(u,v),w+2)
        p.line(col,(a,b),(u,v),w)
    return p,box,rod


def item(surf,x,y,T,k):
    p,b,r=brush(surf,x,y,T)
    o=p.oval
    if k in JUICE or k in ('vial','medicine'):
        b(-3,-10,3,-4,SKY)
        b(-4,-12,4,-9,OAK)
        b(-7,-5,7,8,SKY)
        b(-5,-1,5,6,JUICE.get(k,MINT if k=='medicine' else CREAM),False)
        p.line(CREAM,(-4,-3),(-4,3),1.5)
        if k=='medicine':
            b(-1,0,1,5,CREAM,False)
            b(-3,2,3,3,CREAM,False)
    elif k in ('gold_bar','silver_bar','steel','copper_bar','plastic'):
        col={'gold_bar':GOLD,'copper_bar':(222,113,65),'silver_bar':(198,210,232),'plastic':MINT}.get(k,IRON)
        for a,y in ((-4,6),(4,6),(0,0)):
            p.poly(col,(a-6,y),(a-4,y-6),(a+4,y-6),(a+6,y))
            p.line(CREAM,(a-3,y-5),(a+3,y-5))
    elif k in ('glass','pane'):
        b(-9,-8,9,8,SKY)
        r(-6,3,2,-5,CREAM,1)
        p.line(CREAM,(0,5),(6,-1),2)
        if k=='pane':
            r(0,-8,0,8,OAK,1)
    elif k in ('rope','wire','tyre'):
        col={'rope':RIM,'wire':(220,101,48),'tyre':IRON}[k]
        for a in (-2,1,3):
            o(col,a,0,8,9)
            o(INK,a,0,4,5)
        if k!='tyre':
            r(3,6,10,9,col)
    elif k in ('arrows','sword','nails','joint'):
        for a in ((-4,1,6) if k in ('arrows','nails') else (0,)):
            r(a-5,8,a+4,-7,CREAM if k=='joint' else EDGE,4 if k=='sword' else 2)
            if k=='arrows':
                p.poly(IRON,(a+1,-6),(a+6,-11),(a+6,-4))
            elif k=='sword':
                r(-8,1,2,7,GOLD)
            else:
                r(a+2,-9,a+6,-6,RUST if k=='joint' else IRON)
    elif k in ('armor','steel_armor','clothing'):
        col={'armor':OAK,'steel_armor':EDGE,'clothing':MINT}[k]
        p.poly(col,(-4,-9),(0,-5),(4,-9),(11,-4),(8,1),(6,0),(7,9),(-7,9),(-6,0),(-8,1),(-11,-4))
        r(-6,4,6,4,IRON)
        o(GOLD,0,4,2,2)
    elif k in ('bandage','blanket','pillow','soap'):
        b(-10,-6,9,6,MINT if k=='blanket' else CREAM)
        b(-3,-6,2,6,RED if k=='bandage' else SKY,False)
        if k=='bandage':
            b(-6,-2,5,2,RED,False)
    elif k in ('candle','lamp','battery'):
        b(-6,-6,6,8,GOLD if k=='lamp' else IRON if k=='battery' else CREAM)
        b(-3,-9,3,-6,IRON)
        if k=='candle':
            o(GOLD,0,-11,2,4)
        if k=='battery':
            p.line(GOLD,(-3,0),(3,0),2)
            p.line(GOLD,(0,-3),(0,3),2)
    elif k in ('flour','cloth_sack','fertilizer','mortar'):
        col=dict(flour=CREAM,cloth_sack=RIM,fertilizer=OAK,mortar=EDGE)[k]
        o(col,0,1,9,8)
        b(-5,-10,5,-6,col)
        r(-5,-6,5,-6,OAK,1)
        o(MINT if k=='fertilizer' else GOLD,0,2,3,3)
    elif k=='herbs':
        for a in (-6,0,6):
            r(0,7,a,-4,MINT)
            o((112,170,65),a,-5,4,5)
        r(-4,3,4,3,RIM)
    elif k in ('cake','honey_cake','meat_pie'):
        b(-9,-4,9,6,RIM)
        o(GOLD if k!='cake' else CREAM,0,-4,10,4)
        for a in (-5,0,5):
            o(RUST,a,-5,1.6,1.6)
    else:
        col=dict(stew=RUST,bread=RIM,baked_potato=OAK,cooked_meat=(142,51,32),
                 boiled_eggs=CREAM,waste=OAK,spoiled=(118,136,42)).get(k,GOLD)
        o(IRON if k in ('waste','spoiled') else CREAM,0,3,11,5)
        o(col,0,0,9,5)
        for a in (-5,0,5):
            p.line(GOLD if k!='bread' else CREAM,(a,-3),(a+2,0),2)


RED=RUST


def station(surf,x,y,T,name,active=False,now=0,liquid=None,level=0,style=0):
    p,b,r=brush(surf,x,y,T)
    o=p.oval
    wave=math.sin(now*7) if active else 0
    base,trim=(OAK,RIM) if not style else ((52,111,113),(141,207,184))
    art.shadow(surf,x,y,61*p.s,9*p.s,75)
    def plank(a,v,u,z):
        b(a,v,u,z,base)
        p.line(trim,(a+1,v+1),(u-1,v+1),1.5)
        for h in (a+2,u-2):
            o(INK,h,v+3,.8,.8,False)
    def gear(a,v,size):
        o(IRON,a,v,size,size)
        o(INK,a,v,size*.72,size*.72)
        for j in range(6):
            ang=j*math.pi/3+(now*3 if active else 0)
            p.line(EDGE,(a,v),(a+math.cos(ang)*size*.8,v+math.sin(ang)*size*.8),2)
        o(GOLD,a,v,size*.23,size*.23)
    def gauge(a,v,h):
        b(a-3,v,a+3,v+h,INK)
        b(a-2,v+1,a+2,v+h-1,IRON,False)
        if level:
            b(a-2,v+h-1-(h-2)*min(1,level),a+2,v+h-1,JUICE.get(liquid,SKY),False)
        for dy in range(3,h,4):
            p.line(CREAM,(a+1,v+dy),(a+3,v+dy))
    if name in TANKS or name in ('Brewery','Refinery'):
        tank=name in TANKS
        h=47 if tank else 32
        col=(EDGE if name=='Steel tank' else IRON) if tank else (RUST if name=='Refinery' else base)
        if style and tank: col=base
        a=-4
        r(7,-18,21,-18,RIM,6)
        r(21,-18,21,-6,RIM,6)
        b(-26,-h,16,-6,col)
        o(col,-5,-6,21,5)
        b(-25,-10,15,-6,col,False)
        if not tank:
            for u in range(-23,15,6):
                p.line(INK,(u,-h),(u,-6))
        for v in (-h+3,-12):
            b(-27,v,17,v+4,EDGE if not tank else trim)
            for u in (-23,-11,1,13):o(INK,u,v+2,.9,.9,False)
        o(EDGE,-5,-h,22,6)
        o(IRON,-5,-h,17,4)
        if level:
            o(JUICE.get(liquid,SKY),-5,-h,15,3,False)
            p.line(CREAM,(-15,-h),(-5,-h+wave))
        if tank:
            b(-22,-h+9,-13,-16,JUICE.get(liquid,IRON))
            if active:
                p.line(CREAM,(-20,-h+11),(-20,-h+15+wave*2),2)
        if tank:b(-14,-h-5,4,-h,IRON)
        r(-15,-h,-15,-h-9,RIM,3)
        r(-15,-h-9,20,-h-9,RIM,3)
        r(20,-h-9,20,-26,RIM,3)
        o(CREAM,20,-27,7,7)
        p.line(RUST,(20,-27),(23+wave,-31),2)
        gauge(6,-h+6,h-12)
        o(RUST,21,-16,5,5)
        p.line(CREAM,(18,-16+wave),(24,-16-wave),2)
        if name=='Brewery' and (level or active):
            for j in range(3):
                t=(now*1.1+j/3)%1 if active else 0
                o(CREAM,-9+j*5,-h-1-j-t*13,2-t,2-t)

        elif name=='Refinery':
            for j in range(4):r(-22,-24+j*4,-6,-24+j*4,RIM,2)
        return
    if name in ('Oven','Glass furnace'):
        glass=name=='Glass furnace'
        col=IRON if glass else RUST
        b(-19,-42,-8,-21,col)
        b(-21,-44,-6,-40,IRON)
        o(col,-5,-17,22,19)
        b(-27,-17,17,-1,col)
        for v in (-25,-20,-15,-10):
            p.line(INK,(-24,v),(14,v))
        o(INK,-5,-13,13,11)
        b(-18,-13,8,-3,INK)
        if active:
            for a in (-13,-6,1):
                p.poly(RIM,(a-5,-5),(a,-20+wave*3),(a+5,-5),ink=False)
                o(GOLD,a,-7,3,3,False)
        plank(-29,-5,20,0)
        if glass:
            r(0,-14,28,-28+wave*4,EDGE)
            o(SKY if active else IRON,3,-16,5+wave,5)
            item(surf,*p.p(23,-10),T*.64,'vial')
        else:
            r(3,-9,29,-5+wave*2,trim,3)
            if active:
                item(surf,*p.p(17+wave*4,-10),T*.78,'bread')
        return
    for a in (-26,19):plank(a,-18,a+7,0)
    plank(-21,-9,21,-4)
    plank(-30,-19,30,-12)
    if name=='Mill':
        o(EDGE,-7,-21,18,6)
        b(-24,-27,10,-21,IRON)
        o(EDGE,-7,-27,17,5)
        p.poly(trim,(-19,-42),(6,-42),(-2,-28),(-12,-28))
        gear(12,-26,10)
        item(surf,*p.p(22,-11),T*.93,'flour')
    elif name=='Tailoring':
        b(-20,-34,8,-28,base)
        b(-20,-33,-12,-18,base)
        gear(-18,-28,8)
        b(-6,-20,15,-6,MINT)
        for a in (-4,3,10):p.line(CREAM,(a,-19),(a,-7))
        r(5,-30,5,-22+wave*2,EDGE,1)
        for a,col in ((17,RED),(24,GOLD)):b(a,-27,a+5,-19,col)
    elif name=='Apothecary':
        plank(-28,-39,28,-34)
        for a,k in ((-20,'medicine'),(-6,'extract'),(7,'vial'),(21,'acid')):
            item(surf,*p.p(a,-29),T*.55,k)
        o(EDGE,-12,-20,10,5)
        r(-12,-22,-4+wave*3,-32,CREAM,4)
        item(surf,*p.p(13,-21),T*.8,'herbs')
    elif name=='Butcher table':
        r(-25,-18,-25,-43,IRON,3)
        r(-26,-43,23,-43,IRON,3)
        for a in (-17,-5,7):
            r(a,-43,a,-36,EDGE,1)
            o(RUST,a+wave,-32,4,6)
        b(-19,-21,7,-17,RUST)
        b(10,-30+wave*5,21,-20+wave*5,EDGE)
        r(19,-30+wave*5,24,-37+wave*5,OAK,3)
    elif name=='Workbench':
        plank(-27,-39,27,-23)
        for a in (-18,-5,8,21):
            r(a,-34,a-3,-24,EDGE)
            r(a-4,-35,a+4,-35,IRON,3)
        plank(-24,-23,14,-18)
        b(15,-23,25,-10,IRON)
        r(20,-11,20,-4+wave*3,EDGE,1)
    elif name=='Salvage':
        b(-24,-33,9,-18,IRON)
        for a in range(-20,6,7):r(a,-30,a+4,-21,GOLD,2)
        gear(-18,-33,8)
        gear(-1,-33,8)
        r(15,-21,23+wave*5,-39,RUST,4)
        o(GOLD,23+wave*5,-39,4,4)
    else:
        b(-23,-34,2,-17,base)
        gear(-14,-28,12)
        if name=='Petrol engine':
            for a in (5,13,21):
                piston=math.sin(now*15+a)*3 if active else 0
                b(a,-33+piston,a+6,-17,IRON)
                b(a,-34+piston,a+6,-30+piston,EDGE)
            r(-21,-34,-21,-45,IRON,4)
            if active and math.sin(now*15)>.4:
                p.line(GOLD,(3,-35),(7,-42),2)
        else:
            r(17,-17,17,-42,IRON,5)
            r(4,-40,23,-40,trim,5)
            r(7,-38,7,-24+wave*3,EDGE,2)
            item(surf,*p.p(21,-15),T*.62,'wire')


def status(surf,x,y,T,w,i,working):
    """Open ingredient trays, three batch slots, and a running spindle or a missing part."""
    from . import yard
    name=w.fixtures[i]
    out,n,parts=yard.current(w,i)
    buf=w.bins.get(i,{})
    burning=i in w.firing
    active=burning or working
    span=yard.width(name)*32
    p,b,r=brush(surf,x,y,T)
    clock=w.time
    if i in w.pending:
        art.draw_item(surf,out,1,*p.p(16,17),T*.8)
    if not (active or buf or i in w.orders or i in w.fueled):
        return
    # The little drawers fill from left to right as deliveries arrive.
    pitch=min(12,(span-12)/len(parts))
    for j,(k,q) in enumerate(parts.items()):
        a=7+j*pitch
        units=buf.get(k,0)+int(k=='firewood' and i in w.fueled)
        b(a-5,21,a+5,31,IRON)
        b(a-4,22,a+4,29,INK,False)
        if k in JUICE:
            if units or burning:
                h=min(7,7*(units/q+int(burning))/3)
                b(a-4,29-h,a+4,29,JUICE[k],False)
                p.line(CREAM,(a-3,29-h),(a+3,29-h+.55*math.sin(clock*5)),.6)
        elif units:
            art.draw_item(surf,k,1,*p.p(a,24),T*.37,w.bin_meta.get(i),clock)
        for z in range(3):
            tint=MINT if units>=(z+1)*q else GOLD if units>z*q else (64,53,45)
            p.line(tint,(a-4+z*3,30),(a-3+z*3,30),1)
    u=span-6
    if active:
        p.oval(INK,u,25,5,5)
        for j in range(3):
            a=clock*5+j*2.094
            p.line(GOLD if burning else MINT,(u,25),(u+3.8*math.cos(a),25+3.8*math.sin(a)),1.6)
        if out not in ('power','warmth') and span>32:
            art.draw_item(surf,out,1,*p.p(u-9,23+math.sin(clock*4)),T*.49,None,clock)
        if name in ('Kitchen','Oven','Refinery','Apothecary','Mill','Brewery'):
            for j in range(3):
                f=(clock*.63+j/3)%1
                a=19+4*math.sin(f*5+j)
                p.oval(CREAM,a,-10-f*14,1+f,1+f,False)
        if name=='Chopping block':
            a=math.sin(clock*8)
            r(7,6,20+6*a,-5+5*a,OAK,2)
            b(4,3,10,8,EDGE)
        if name in ('Generator','Petrol engine') and math.sin(clock*12)>.75:
            p.line(GOLD,(40,0),(43,-6),2)
            p.line(CREAM,(43,-6),(47,-3),1)
        if name in ('Workbench','Smithy','Machine shop','Stonecutter','Salvage'):
            beat=clock*1.8%1
            if name=='Workbench':
                r(40,11,34+6*beat,-3+12*beat,OAK,3)
                r(30+6*beat,-3+12*beat,38+6*beat,-3+12*beat,IRON,4)
            if beat<.4:
                for j in range(4):
                    p.line(GOLD,(37+j,9),(37+(j-1)*beat*13,8-beat*(9+j*4)),1.4)
    elif i in w.orders:
        if yard.ready(w,i):
            p.oval(MINT,u,25,4,4)
            p.line(INK,(u-2,25),(u,27))
            p.line(INK,(u,27),(u+2,23))
        elif any(buf.get(k,0)<q and not any(s.kind==k for s in w.items.values()) for k,q in parts.items()):
            p.poly(GOLD,(u-5,29),(u,19),(u+5,29))
            p.line(INK,(u,23),(u,25))
            p.oval(INK,u,27,.7,.7,False)
        else:
            # Open blue arrow means the input exists and is waiting for a delivery.
            p.poly(SKY,(u-2,20),(u+2,20),(u+2,24),(u+5,24),(u,29),(u-5,24),(u-2,24))

