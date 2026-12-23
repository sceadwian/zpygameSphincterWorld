"""Cutout timber, masonry and site overlays. Sprites are cached at the active zoom."""
import pygame as pg
from . import building
from .field_art import Pen, INK, CREAM
from .art import shade

COLORS = {'wood':(162,88,46),'lumber':(209,143,75),'brick':(184,79,53),
          'stone':(135,137,151),'limestone':(205,184,145),'sand':(221,183,113),'dirt':(161,119,74)}
GOLD = (255,202,96)
MINT = (106,224,182)


BARRIERS = ('Wall','Window','Door')
TIMBER = ('wood','lumber')


def wall(p,s,links,v,opened):
    n,e,b,w = (links & d for d in (1,2,4,8))
    col = COLORS[s.mat]
    wood = s.mat in TIMBER
    cap = shade(col,1.22 if s.mat=='wood' else 1.09)
    edge = shade(col,.44)
    def rect(x,y,u,z,c):
        p.poly(c,(x,y),(u,y),(u,z),(x,z),ink=False)

    if s.kind!='Wall':
        if (n or b) and not (w or e):
            # Draw the entire frame along the same axis as the connecting wall.
            class Vertical:
                def poly(self,c,*pts,ink=True):
                    original.poly(c,*[(y,x) for x,y in pts],ink=ink)
                def oval(self,c,x,y,*args):
                    original.oval(c,y,x,*args)
            original,p = p,Vertical()
        rect(-16,-8,16,9,INK)
        rect(-16,-7,16,8,edge)
        if s.kind=='Window':
            rect(-13,-5,13,4,(48,85,93))
            for x in (-12,1):
                rect(x,-4,x+11,3,(109,178,188))
                p.poly((191,229,224),(x,-4),(x+6,-4),(x,2),ink=False)
                rect(x,1,x+11,2,(142,205,207))
            rect(-14,4,14,6,cap)
        else:
            rect(-13,-7,13,9,(143,103,70))
            rect(-13,7,13,8,cap)
            end = 12-24*opened
            if end>-12:
                rect(-13,-6,end,7,INK)
                rect(-12,-5,end-1,5,col)
                rect(-12,-5,end-1,-3,cap)
                rect(-12,2,end-1,5,shade(col,.77))
                for x in (-11,-5,1,7):
                    if x<end-1:
                        rect(x,-2,x+.5,4,shade(col,.63))
                if end>-6:
                    p.oval(GOLD,end-3,0,1.25,1.25)
        for x in (-16,12):
            rect(x,-8,x+4,9,INK)
            rect(x+1,-7,x+3,5,col)
            rect(x+1,-7,x+3,-5,cap)
        return

    # A narrow continuous cap above a shallow, shaded front face.
    left,right = -16 if w else -5,16 if e else 5
    top,base = -16 if n else -8,16 if b else 3
    for pad,depth,color in ((1,6,INK),(0,5,shade(col,.65)),(0,0,cap)):
        rect(left-pad,-8-pad,right+pad,3+depth+pad,color)
        rect(-5-pad,top if n else top-pad,5+pad,base if b else base+depth+pad,color)
    if e or w:
        rect(left,-8,right,-7,shade(cap,1.17))
        rect(left,2,right,3,shade(col,.85))
        rect(left,5,right,5.6,edge)
        if wood:
            rect(left+2,-4,left+6+v,-3.5,col)
            rect(right-8,0,right-3,.5,col)
        else:
            rect(left+5,-8,left+6,3,col)
            rect(right-5,3,right-4,8,edge)
    if n or b:
        rect(-5,top,-4,base,shade(cap,1.17))
        rect(4,top,5,base,shade(col,.8))
        if wood:
            rect(-2,top+2,-1.5,top+7+v,col)
            rect(2,base-7,2.5,base-3,col)
        else:
            rect(-5,top+5,5,top+6,col)
    if links not in (5,10):
        rect(-6,-9,6,9,INK)
        rect(-5,-8,5,8,shade(col,.64))
        rect(-5,-8,5,3,shade(cap,1.1))
        rect(-4,-7,4,2,cap)
        if wood:
            rect(-3,-6,3,1,col)
            rect(-2,-5,2,0,cap)
            p.oval(edge,0,-2,1,1,False)


def flooring(p,s,v):
    wood = s.mat=='lumber'
    col = {'lumber':(183,143,101),'stone':(143,141,137),
           'limestone':(202,185,154),'brick':(174,104,80)}[s.mat]
    rows = 4 if wood or s.mat=='brick' else 2
    for j in range(rows):
        y = -16+j*32//rows
        h = 32//rows
        split = (v*7+j*11)%22-11
        edges = (-16,16) if wood and (j+v)%3 else (-16,split,16)
        for k,(a,b) in enumerate(zip(edges,edges[1:])):
            c = shade(col,.94+.02*((v+j*3+k)%6))
            p.poly(c,(a,y),(b,y),(b,y+h),(a,y+h),ink=False)
            p.line(shade(c,.75),(a,y),(b,y),.65)
            p.line(shade(c,1.09),(a,y+1),(b,y+1),.55)
            if k or not wood:
                p.line(shade(c,.77),(a,y),(a,y+h),.65)
            if b-a>13:
                x = a+2+(v+j)%5
                p.line(shade(c,.91),(x,y+4),(x+5+j,y+4),.5)


def shingles(p,s,v):
    col = {'brick':(164,78,53),'wood':(121,84,60),'lumber':(169,119,77)}[s.mat]
    for j in range(4):
        y = j*8-16
        for x in range(-16-8*(j%2),16,16):
            c = shade(col,.92+.035*((v+j+x//16)%5))
            p.poly(c,(x,y),(x+16,y),(x+16,y+8),(x,y+8),ink=False)
            p.line(shade(c,.74),(x,y),(x,y+7),.7)
            p.line(shade(c,1.13),(x+1,y+1),(x+1,y+6),.8)
            p.line(shade(c,1.15),(x,y+6),(x+15,y+6),.6)
            p.line(shade(col,.63),(x,y+7),(x+16,y+7),.8)


def piece(surf,cx,cy,T,s,variant=0,opened=0,links=10):
    p = Pen(surf,cx,cy,T/32)
    col = COLORS.get(s.mat,INK)
    light,dark = shade(col,1.25),shade(col,.68)
    def box(x,y,u,v,c,outline=True):
        p.poly(c,(x,y),(u,y),(u,v),(x,v),ink=outline)
    def beam(x,y,u,v):
        box(x,y,u,v,col)
        p.line(light,(x+1,y+1),(u-1,y+1))
        p.line(dark,(x+1,v-1),(u-1,v-1))
    def paving(top,rows):
        for j in range(rows):
            y = top+j*8
            edges = (-16,-6,10,16) if j%2 else (-16,1,16)
            if s.mat=='lumber':
                edges = (-16,16)
            for k,(a,b) in enumerate(zip(edges,edges[1:])):
                box(a,y,b,y+8,shade(col,.9+.05*((j+variant+k)%4)))
                p.line(light,(a+1,y+1),(b-1,y+1))
                if b-a>12:
                    p.line(dark,(a+3,y+5),(a+7,y+5))
    if s.kind=='Remove':
        for d in (-1,1):
            p.line((240,90,82),(-9,9*d),(9,-9*d),4)
    elif s.kind=='Floor':
        flooring(p,s,variant)
    elif s.kind=='Road':
        if s.mat in ('dirt','sand'):
            box(-16,-16,16,16,col,False)
            for j in range(7):
                x,y = (j*11+variant*3)%27-14,(j*7+variant)%28-14
                p.line(dark if j%2 else light,(x,y),(x+3,y))
        else:
            paving(-16,4)
    elif s.kind=='Roof':
        clip = surf.get_clip()
        surf.set_clip(clip.clip(pg.Rect(round(cx-T/2),round(cy-T/2),T,T)))
        shingles(p,s,variant)
        surf.set_clip(clip)
    elif s.kind in BARRIERS:
        wall(p,s,links,variant,opened)
    elif s.kind=='Fence' and s.mat=='stone':
        paving(-4,2)
        beam(-16,-8,16,-3)
        box(-16,10,16,13,dark)
    else:
        gate = s.kind=='Gate'
        end = 12-22*opened if gate else 16
        start = -12 if gate else -16
        for y in (-9,1):
            beam(start,y,end,y+4)
        if gate:
            p.line(INK,(-10,4),(end,-8),4)
            p.line(light,(-10,4),(end,-8),2)
        for u in ((-13,13) if gate else (0,)):
            beam(u-3,-14,u+3,11)
            p.oval(INK,u,-7,1,1,False)


class Architecture:
    def __init__(self):
        self.T = None
        self.cache = {}

    def sprite(self,T,site,i,opened=0,links=10):
        if self.T!=T:
            self.T = T
            self.cache.clear()
        key = site.kind,site.mat,i%4,links,round(opened*7)
        if key not in self.cache:
            img = pg.Surface((T,T*2),pg.SRCALPHA)
            if site.kind in BARRIERS:
                img.set_clip((0,T//2,T,T))
            piece(img,T/2,T//2+T/2,T,site,i%4,key[-1]/7,links)
            img.set_clip(None)
            if site.kind in BARRIERS:
                mask = pg.mask.from_surface(img)
                shadow = mask.to_surface(setcolor=(35,20,13,39),unsetcolor=(0,0,0,0))
                composed = pg.Surface(img.get_size(),pg.SRCALPHA)
                composed.blit(shadow,(0,max(1,T//11)))
                composed.blit(img,(0,0))
                img = composed
            self.cache[key] = img
        return self.cache[key]

    def connections(self,w,i,plans=False,drag=()):
        mask = 0
        for bit,j in enumerate((i-w.w,i+1,i+w.w,i-1)):
            if (bit==1 and i%w.w==w.w-1) or (bit==3 and i%w.w==0):
                continue
            site = w.layers[1].get(j)
            if plans:
                site = w.sites.get((1,j),site)
            if j in drag or (site and site.kind in BARRIERS):
                mask |= 1<<bit
        return mask

    def infill(self,surf,w,i,x,y,T):
        # Continue adjacent flooring under the cutaway, including inside corners.
        floors = w.layers[0]
        if i in floors:
            return
        for dx in (-1,1):
            for dy in (-1,1):
                if not 0<=i%w.w+dx<w.w:
                    continue
                for j in (i+dx,i+dy*w.w,i+dx+dy*w.w):
                    tile = floors.get(j)
                    if tile and tile.kind=='Floor':
                        a,b = (T//2 if dx>0 else 0),(T//2 if dy>0 else 0)
                        surf.blit(self.sprite(T,tile,i),(x+a,y+b),(a,T//2+b,(T+1)//2,(T+1)//2))
                        break

    def layer(self,surf,w,cam,l):
        T = cam.T
        if l==2 and (not w.show_roofs or w.architect or w.plan):
            return
        bounds = surf.get_rect().inflate(3*T,3*T)
        for i in sorted(w.layers[l]):
            site = w.layers[l][i]
            x,y = w.xy(i)
            pos = cam.to_screen(x,y)
            if bounds.collidepoint(pos):
                left,top = round(pos[0]),round(pos[1])-T//2
                links = 10
                if site.kind in BARRIERS:
                    links = self.connections(w,i)
                    self.infill(surf,w,i,left,top+T//2,T)
                img = self.sprite(T,site,i,w.openings.get(i,0),links)
                bounds4 = (i-w.w,i+1,i+w.w,i-1)
                if l==1 and site.kind in ('Fence','Gate') and site.mat!='stone':
                    links = [j in w.layers[1] for j in bounds4]
                    if (links[0] or links[2]) and not (links[1] or links[3]):
                        img = pg.transform.rotate(img,90)
                        surf.blit(img,(left-T//2,top+T//2))
                        continue
                    if site.kind=='Fence':
                        for sign,on in ((-1,links[0]),(1,links[2])):
                            if on:
                                for dx in (-.13,.13):
                                    x0 = left+round(T*(.5+dx))
                                    for color,width in ((INK,.19),(COLORS[site.mat],.12)):
                                        pg.draw.line(surf,color,(x0,top+T),(x0,top+T+round(sign*T*.53)),max(1,round(T*width)))
                surf.blit(img,(left,top))
        if l==2:
            self.trim(surf,w,cam)

    def trim(self,surf,w,cam):
        """Continuous ridge, bargeboards and a shaded overhang on exposed roof edges."""
        T = cam.T
        roof = w.layers[2]
        # Each continuous column has its own pitch, including stepped extensions.
        slopes = {}
        for start in roof:
            if start-w.w in roof:
                continue
            end = start
            while end+w.w in roof:
                end += w.w
            for j in range(start,end+1,w.w):
                slopes[j] = (start+end-2*j)//w.w
        tint = pg.Surface((T,T),pg.SRCALPHA)
        tint.fill((39,25,35,70))
        for i,s in roof.items():
            tx,ty = w.xy(i)
            x,y = map(round,cam.to_screen(tx,ty))
            if not surf.get_rect().inflate(T*2,T*2).collidepoint(x,y):
                continue
            col = COLORS[s.mat]
            def band(a,b,width,color):
                pg.draw.line(surf,color,(x+a[0]*T,y+a[1]*T),(x+b[0]*T,y+b[1]*T),max(1,round(width*T)))
            pitch = slopes[i]
            if pitch>=0:
                surf.blit(tint,(x,y),(0,0,T,T if pitch else T//2))
            if pitch in (-1,0):
                r = 0 if pitch else .5
                band((0,r),(1,r),.22,INK)
                band((0,r),(1,r),.17,shade(col,.9))
                band((0,r-.05),(1,r-.05),.04,shade(col,1.35))
                for k in (.03,.53):
                    band((k,r-.07),(k,r+.07),.025,shade(col,.6))
            if i+w.w not in roof:
                band((-.05,1.07),(1.05,1.07),.19,INK)
                band((-.04,1.06),(1.04,1.06),.11,(97,59,40))
                band((-.04,1.02),(1.04,1.02),.04,(188,129,77))
            for d in (0,1):
                if i+2*d-1 not in roof or tx==(w.w-1)*d:
                    band((d,0),(d,1.03),.12,INK)
                    band((d,0),(d,1.02),.065,(188,129,77))
            if i-w.w not in roof:
                band((-.05,0),(1.05,0),.13,INK)
                band((-.04,0),(1.04,0),.065,(182,119,71))

    def sites(self,surf,w,cam):
        T = cam.T
        for (l,i),s in w.sites.items():
            x,y = cam.to_screen(*w.xy(i))
            r = pg.Rect(round(x),round(y),T,T)
            if not r.colliderect(surf.get_rect()):
                continue
            if any((k,i) in w.sites for k in range(l)):
                continue
            pg.draw.rect(surf,(97,218,239),r,max(1,T//28))
            img = self.sprite(T,s,i,links=self.connections(w,i,True) if s.kind in BARRIERS else 10)
            pos = r.left,r.top-T//2
            img.set_alpha(95)
            surf.blit(img,pos)
            img.set_alpha(255)
            if s.hits:
                y0 = int(T*(1.5-s.hits/s.work))
                surf.blit(img,(pos[0],pos[1]+y0),(0,y0,T,2*T-y0))
            elif s.delivered:
                from .art import draw_item
                draw_item(surf,s.mat,s.delivered,*r.center,T*.7)
            if T>=24:
                bar = pg.Rect(r.x+3,r.bottom-6,T-6,4)
                pg.draw.rect(surf,INK,bar)
                bar.width = round(bar.width*(s.delivered+s.hits)/(s.cost+s.work))
                pg.draw.rect(surf,GOLD,bar)

    def preview(self,surf,w,cam,a,b):
        T = cam.T
        images = {}
        count = 0
        drag = dict.fromkeys(building.footprint(w,a,b))
        for i in drag:
            x,y = cam.to_screen(*w.xy(i))
            valid = building.allowed(w,i,w.design)
            count += valid
            links = self.connections(w,i,True,drag) if w.design.kind in BARRIERS else 10
            key = valid,links
            if key not in images:
                img = pg.Surface((T,T*2),pg.SRCALPHA)
                img.blit(self.sprite(T,w.design,i,links=links),(0,0))
                color = MINT if valid and w.design.kind!='Remove' else (252,90,78)
                pg.draw.rect(img,color,(0,T//2,T,T),max(2,T//15))
                img.set_alpha(180)
                images[key] = img
            surf.blit(images[key],(round(x),round(y)-T//2))
        return count

