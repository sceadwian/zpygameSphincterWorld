"""Local crew portraits. Save appearance only, never simulation state or roster edits."""
import copy
import json
from pathlib import Path
import random
import pygame as pg

from . import art, people
from .colonist import Colonist, TOPS, SKINS, HAIRS, SHIRTS, HATS, MOSS_SKIN

FILE = Path(__file__).resolve().parents[1] / 'my_crew.json'
SIZE = (1100,720)
INK = (37,49,54)
PAPER = (253,245,221)
GOLD = (255,193,77)
MINT = (112,215,174)
MUTED = (122,139,134)
WHITE = (255,253,243)
STYLES = ('short','bob','long','curls','buns','swoop','spiky','bald','beanie','cap','hood')
SHAPES = ('classic','round','wide','sleepy')
SPECIES = ('human','elf','dwarf','mossfolk')
PALETTE = SHIRTS + ((51,53,65),(254,236,196),(226,126,153))
COLOURS = {
    'skin': SKINS + (MOSS_SKIN,(106,158,154),(192,153,188)),
    'hair': HAIRS + ((224,105,43),(192,106,162),(57,154,152)),
    'iris': ((66,43,33),(155,85,38),(206,144,28),(99,137,47),(34,151,122),
             (50,150,212),(42,79,143),(140,87,185),(169,178,183),(44,40,46)),
    'shirt': PALETTE, 'top2': PALETTE, 'pants': PALETTE, 'hat': HATS+PALETTE[-3:],
    'shoe': PALETTE, 'glove': PALETTE
}
FLAGS = ('glasses','freckles','beard','smile','scarf')
OPTIONS = {'head':STYLES,'eyes':SHAPES,'top':TOPS,'species':SPECIES}
PAGES = ('Face','Outfit')
FIELDS = (
    [('Species','species'),('Skin','skin'),('Hair / hat','head'),('Hair colour','hair'),
     ('Eye shape','eyes'),('Eye colour','iris')],
    [('Outfit','top'),('Shirt','shirt'),('Details','top2'),('Trousers','pants'),
     ('Shoes','shoe'),('Gloves','glove'),('Headwear','hat')]
)


def portrait(c):
    return dict(name=c.name,species=c.species,look=dict(c.look))


def apply(c,record):
    c.name = record['name'].strip()
    c.short = c.name.split()[0][:4].upper()
    c.species = record['species']
    c.look = dict(record['look'])
    c.look.update(ears=c.species=='elf',leaves=c.species=='mossfolk')


def save(records,path=FILE):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')
    tmp.replace(path)


def load(crew,path=FILE):
    if not path.exists():
        return False
    records = json.loads(path.read_text(encoding='utf8'))
    if len(records)!=len(crew):
        raise ValueError('Wrong crew size')
    for c,r in zip(crew,records):
        if not r['name'].strip() or r['species'] not in SPECIES:
            raise ValueError('Invalid name or species')
        for key in COLOURS:
            if key in r['look']:
                r['look'][key] = tuple(pg.Color(*r['look'][key]))[:3]
        if not c.look.keys() <= r['look'].keys():
            raise ValueError('Incomplete portrait')
        for key,allowed in OPTIONS.items():
            if key!='species' and r['look'].get(key,allowed[0]) not in allowed:
                raise ValueError('Unknown style')
    for c,r in zip(crew,records):
        apply(c,r)
    return True


def background():
    s = pg.Surface((486,494))
    s.fill((149,214,218))
    pg.draw.circle(s,(255,235,156),(370,85),47)
    for x,y in [(63,88),(265,58),(415,138)]:
        for u,v,r in [(0,0,20),(32,-9,30),(63,0,21)]:
            pg.draw.circle(s,WHITE,(x+u,y+v),r)
        pg.draw.rect(s,WHITE,(x,y,65,20))
    for x,y in [(70,134),(180,181),(392,120),(506,152)]:
        pg.draw.polygon(s,(93,153,159),[(x-155,322),(x,y),(x+156,322)])
        pg.draw.polygon(s,(116,172,177),[(x-155,322),(x,y),(x+24,322)])
        pg.draw.polygon(s,(226,241,224),[(x-45,y+57),(x,y),(x+45,y+55),(x+16,y+44),
                                            (x+4,y+55),(x-15,y+40)])
    pg.draw.ellipse(s,(101,155,98),(-240,235,830,390))
    for x,y,t in [(26,332,92),(72,341,62),(415,338,72),(468,330,104)]:
        art.draw_tree(s,x,y,t,1,'evergreen',x%5)
    pg.draw.ellipse(s,(163,190,94),(-175,321,850,330))
    for x,y in [(42,390),(93,349),(440,367),(375,401),(124,420),(465,439)]:
        for u in (-6,0,6):
            pg.draw.line(s,(86,132,65),(x,y),(x+u,y-12+abs(u)),3)
        pg.draw.circle(s,WHITE,(x,y-12),5)
        pg.draw.circle(s,GOLD,(x,y-12),2)
    pg.draw.ellipse(s,(108,150,76),(85,361,316,73))
    pg.draw.ellipse(s,(205,198,128),(92,350,302,69))
    return s


def starters(crew):
    for c,name,head,outfit in zip(crew,('Juniper','Pip','Basil'),('curls','beanie','hood'),('overalls','jacket','stripes')):
        c.name,c.short = name,name[:4].upper()
        c.look.update(head=head,top=outfit,iris=COLOURS['iris'][4],smile=True)
    crew[0].look.update(freckles=True,hair=HAIRS[4],shirt=SHIRTS[2],pants=SHIRTS[1])


class Editor:
    def __init__(self,crew,index=0,path=FILE):
        self.path = path
        self.crew = crew
        self.original = [portrait(c) for c in crew]
        self.data = copy.deepcopy(self.original)
        self.index = index
        self.page = 0
        self.facing = 0
        self.walk = False
        self.typing = self.select_all = False
        self.notice = ''
        self.canvas = pg.Surface(SIZE)
        self.scene = background()
        self.fonts = {}
        self.buttons = []
        self.models = [Colonist(c.row,0,0) for c in crew]
        self.rng = random.Random()

    @property
    def current(self):
        return self.data[self.index]

    def change(self,key,value):
        if key=='species':
            self.current['species'] = value
            if value=='mossfolk':
                self.current['look']['skin'] = MOSS_SKIN
        else:
            self.current['look'][key] = value

    def action(self,key,arg=None):
        self.notice = ''
        self.typing = self.select_all = key=='name'
        r = self.current
        L = r['look']
        if key=='crew':
            self.index = arg
        elif key=='page':
            self.page = arg
        elif key=='turn':
            self.facing = (self.facing+arg)%4
        elif key=='walk':
            self.walk = not self.walk
        elif key=='reset':
            self.data[self.index] = copy.deepcopy(self.original[self.index])
        elif key=='shuffle':
            for k,values in {**OPTIONS,**COLOURS}.items():
                self.change(k,self.rng.choice(values))
            for k in FLAGS:
                L[k] = self.rng.random()<.34
        elif key in OPTIONS:
            options = OPTIONS[key]
            value = r.get(key,L.get(key,options[0]))
            self.change(key,options[(options.index(value)+arg)%len(options)])
        elif key in COLOURS:
            self.change(key,arg)
        elif key in FLAGS:
            L[key] = not L.get(key,False)
        elif key=='save':
            for i,record in enumerate(self.data):
                if not record['name'].strip():
                    self.index = i
                    self.notice = 'Give this colonist a name.'
                    return
            try:
                save(self.data,self.path)
            except OSError:
                self.notice = 'Could not write my_crew.json'
                return
            for c,record in zip(self.crew,self.data):
                apply(c,record)
            return 'saved'
        elif key=='cancel':
            return 'cancel'

    def text(self,msg,x,y,size=17,color=INK,center=False,bold=True,maxw=None):
        font = self.fonts.get((size,bold))
        if not font:
            font = self.fonts[size,bold] = pg.font.SysFont('segoeui,arial',size,bold=bold)
        im = font.render(msg,True,color)
        if maxw and im.get_width()>maxw:
            im = pg.transform.smoothscale(im,(maxw,im.get_height()))
        rect = im.get_rect()
        if center:
            rect.center = x,y
        else:
            rect.midleft = x,y
        self.canvas.blit(im,rect)
        return rect

    def box(self,rect,col,radius=10,edge=INK,width=2):
        rect = pg.Rect(rect)
        pg.draw.rect(self.canvas,col,rect,border_radius=radius)
        if width:
            pg.draw.rect(self.canvas,edge,rect,width,border_radius=radius)
        return rect

    def button(self,rect,label,key,arg=None,col=WHITE,size=16):
        r = pg.Rect(rect)
        self.buttons.append((r,key,arg))
        if r.collidepoint(self.mouse):
            col = art.mix(col,GOLD,.38)
        self.box(r,col)
        self.text(label,*r.center,size,center=True,maxw=r.w-8)

    def draw(self,now,mouse=(-1,-1)):
        self.mouse = mouse
        self.buttons.clear()
        s = self.canvas
        s.fill(INK)
        self.text('Character creator',32,47,31,PAPER)
        self.button((408,24,102,46),'Close  X','cancel',col=PAPER)
        for j,model in enumerate(self.models):
            rec = self.data[j]
            apply(model,dict(rec,name=rec['name'].strip() or '?'))
            r = pg.Rect(535+j*178,22,166,52)
            self.buttons.append((r,'crew',j))
            self.box(r,GOLD if j==self.index else (65,83,88),12)
            model.facing='S'
            model.moving=False
            people.draw_colonist(s,model,r.x+27,r.y+45,34,now)
            self.text(rec['name'] or '?',r.x+52,r.centery,16,INK if j==self.index else WHITE,maxw=101)
        self.box((24,94,500,516),PAPER,18)
        s.blit(self.scene,(31,105))
        c = self.models[self.index]
        c.facing = 'SENW'[self.facing]
        c.moving = self.walk
        c.walk_phase = now*1.53
        people.draw_colonist(s,c,274,490,249,now)
        self.button((52,528,52,46),'<','turn',-1,size=24)
        self.button((444,528,52,46),'>','turn',1,size=24)
        self.button((173,528,202,46),'Stop walking' if self.walk else 'Walk preview','walk',col=MINT if self.walk else WHITE)
        self.box((534,94,542,516),PAPER,18)
        r = self.current
        L = r['look']
        self.text('Name',560,139)
        field = self.box((654,115,396,48),WHITE,9,(44,138,122) if self.typing else INK,3 if self.typing else 2)
        self.buttons.append((field,'name',None))
        if self.select_all:
            self.box(field.inflate(-12,-12),(176,230,212),4,width=0)
        name = r['name']
        caret = '|' if self.typing and not self.select_all and int(now*2)%2==0 else ''
        self.text(name+caret or 'Type a name',670,139,21,maxw=360)
        for j,title in enumerate(PAGES):
            self.button((560+249*j,180,241,40),title,'page',j,MINT if j==self.page else WHITE)
        for j,(label,key) in enumerate(FIELDS[self.page]):
            y = 249+j*(45 if self.page else 49)
            self.text(label,560,y,16)
            if key in OPTIONS:
                val = r.get(key,L.get(key,OPTIONS[key][0]))
                self.button((686,y-18,43,36),'<',key,-1)
                self.text(val.title(),867,y,18,center=True)
                self.button((1007,y-18,43,36),'>',key,1)
            else:
                colors = list(COLOURS[key])
                selected = L.get(key,colors[0])
                if selected not in colors:
                    colors[-1] = selected
                for k,color in enumerate(colors):
                    pos = (702+k*37,y)
                    self.buttons.append((pg.Rect(pos[0]-17,y-17,34,34),key,color))
                    pg.draw.circle(s,INK,pos,17 if color==selected else 14)
                    pg.draw.circle(s,WHITE,pos,15 if color==selected else 12)
                    pg.draw.circle(s,color,pos,12)
                    if color==selected:
                        pg.draw.circle(s,WHITE if sum(color)<400 else INK,pos,4)
        flags = FLAGS[:4] if self.page==0 else FLAGS[4:]
        for j,key in enumerate(flags):
            self.button((560+124*j,544,116,40),key.title(),key,col=GOLD if L.get(key) else WHITE)
        if self.page:
            self.text('Hat colour applies to caps, hoods and beanies.',693,564,14,bold=False)
        self.button((26,633,178,54),'Shuffle look','shuffle',col=GOLD)
        self.button((216,633,120,54),'Reset','reset')
        self.button((348,633,174,54),'Cancel','cancel')
        self.text(self.notice or 'Starting skill level  0  /  20',548,660,15,GOLD if self.notice else PAPER,maxw=238)
        self.button((797,633,277,54),'Save crew & play','save',col=MINT,size=20)
        return s

    def input(self,ev):
        if ev.type==pg.KEYDOWN:
            if ev.key==pg.K_ESCAPE:
                if not self.typing:
                    return 'cancel'
                self.typing = self.select_all = False
            elif ev.key==pg.K_RETURN:
                self.typing = self.select_all = False
            elif self.typing:
                if ev.key==pg.K_BACKSPACE or ev.key==pg.K_DELETE and self.select_all:
                    self.current['name'] = '' if self.select_all else self.current['name'][:-1]
                    self.select_all = False
                elif ev.key==pg.K_a and ev.mod & pg.KMOD_CTRL:
                    self.select_all = True
            elif ev.key in (pg.K_LEFT,pg.K_RIGHT):
                self.action('turn',1 if ev.key==pg.K_RIGHT else -1)
        elif ev.type==pg.TEXTINPUT and self.typing:
            old = '' if self.select_all else self.current['name']
            self.current['name'] = (old+ev.text)[:24]
            self.select_all = False
            self.notice = ''

    def run(self,screen):
        clock = pg.time.Clock()
        pg.key.start_text_input()
        try:
            while True:
                w,h = screen.get_size()
                scale = min(w/SIZE[0],h/SIZE[1])
                rect = pg.Rect(0,0,int(SIZE[0]*scale),int(SIZE[1]*scale))
                rect.center = w//2,h//2
                def local(pt):
                    return (pt[0]-rect.x)/scale,(pt[1]-rect.y)/scale
                canvas = self.draw(pg.time.get_ticks()/1000,local(pg.mouse.get_pos()))
                screen.fill(INK)
                screen.blit(pg.transform.smoothscale(canvas,rect.size),rect)
                pg.display.flip()
                for ev in pg.event.get():
                    if ev.type==pg.QUIT:
                        return 'quit'
                    if ev.type==pg.MOUSEBUTTONDOWN and ev.button==1:
                        for box,key,arg in self.buttons:
                            if box.collidepoint(local(ev.pos)):
                                result = self.action(key,arg)
                                if result:
                                    return result
                                break
                        else:
                            self.typing = self.select_all = False
                    elif self.input(ev):
                        return 'cancel'
                clock.tick(40)
        finally:
            pg.key.stop_text_input()

