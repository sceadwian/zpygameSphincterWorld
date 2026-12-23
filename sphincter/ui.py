"""Screen furniture: toolbar, crew buttons, the selected colonist's panel (ratings, skills, work switches),
hover info, message log and the help card."""
import math
import pygame
from . import actions, building, build_art, yard

from .colonist import WORKS
from .tiles import TOOLS as HAND_TOOLS, TOOL_WORK
from .roster import FIVE
from .tiles import ITEMS, ROCK_WORK

PANEL = (28, 30, 36)
PANEL_EDGE = (70, 76, 90)
TEXT = (230, 232, 236)
DIM = (150, 156, 168)
ACCENT = (255, 214, 90)

TOOLS = (('select', 'Select', '1'), ('mine', 'Mine', '2'), ('chop', 'Chop', '3'), ('field', 'Corn field', '4'),
         ('stockpile', 'Stockpile', '5'), ('hunt', 'Hunt', '6'), ('cancel', 'Cancel', '7'))
TOOL_HINT = {
    'select': 'Click a colonist to select; give them a tool under Main hand. Right-click: ground = walk, rock = mine, '
              'tree = chop, tool = take it, carcass = butcher (with a knife), item = haul, '
              'ripe corn = harvest, deer = hunt.',
    'mine': 'Drag over rock to mark it for mining (marked rock shows a dashed yellow box).',
    'chop': 'Drag over trees to mark them for chopping (an axe sign). Felled trees drop wood.',
    'field': 'Drag over open grass or brown soil to plan a corn field. Someone with the hoe tills it; farmers then '
             'bring seed from the sack and sow. Brown soil grows corn faster.',
    'stockpile': 'Drag over open ground to add stockpile tiles. Haulers bring loose items here.',
    'hunt': 'Click an animal or the training dummy to mark it (red crosshair). The rifle shoots marked deer; knife, axe '
            'and sledgehammer holders stalk deer and beat on the dummy.',
    'cancel': 'Drag to remove mine and chop marks, field and stockpile tiles. Click an animal to unmark it.',
}
HELP = (
    'Sphincter World - mechanics test ground',
    '',
    'Mouse wheel: zoom   |   WASD / arrows / middle-drag: pan   |   C: centre on selected',
    'Space: pause   |   + / - : game speed   |   1-7: tools   |   Esc: select tool',
    'N: new deer herd   |   V: pixel look on/off   |   M: sound on/off   |   H: this card',
    'B: training dummy at the mouse   |   G: gore full / cartoon / off   |   K: screen shake on/off (off to start)',
    '',
    'Everyone starts empty-handed: select a colonist and pick a tool under Main hand',
    '     (pickaxe mines, axe chops, hoe tills, rifle shoots, knife butchers or stalks deer).',
    'Weapons: knife (quick, bleeds), axe (chops, hacks), sledgehammer (slow, sends things flying).',
    '     6 then click the training dummy, or select a colonist and right-click it, to try a hit.',
    'Try: 2 then drag over the mountain face; 3 then drag over trees; 4 then drag over ground for a field;',
    '     6 then click a deer, or select a colonist and right-click a deer.',
    'Worn-out colonists stop and wipe off sweat until their stamina is back. Hard work makes them fitter.',
    'F cycles crops. Drag a new field. R surveys sources, hidden seams, wildlife and camp.',
    'Right-click almost anything for a menu: shovel an amount, mine or chop a patch, send a cart. Shift skips the menu.',
    'With nobody selected, whoever is best placed does it. Bees and rubber trees are rare: chopping removes them.',
    'F2: name and customize your crew. Skills start at zero. Each full gold bar earns one level.',
    'J Build menu. Tab changes material. Drag to plan, right-click to finish. Y hides or shows roofs.',
    '7 cancels a plan. Remove salvages one layer. Roofs need a wall within three tiles.',
    'P opens Workshops, storage and furniture. Click to place, Esc to finish. Right-click one to order work or set it up.',
    'Carts wait by the work until 75% full. Right-click one to send it early. T drives a cart, X parks it.',
    'Bucket + right-click a cow or goat for milk. Chickens lay eggs. Chests keep rats and foxes out.',
    'F5 or Save keeps your colony. Pick it on the start screen next time.',
    'Bears attack. Boar and bison charge up close. Digging out uranium costs about 65 HP a tile.',
)


class Button:
    def __init__(self, key, label, rect, hotkey=''):
        self.key, self.label, self.rect, self.hotkey = key, label, pygame.Rect(rect), hotkey


class UI:
    def __init__(self):
        self.font = pygame.font.SysFont('segoeui,arial', 14)
        self.bold = pygame.font.SysFont('segoeui,arial', 14, bold=True)
        self.big = pygame.font.SysFont('segoeui,arial', 18, bold=True)
        self.small = pygame.font.SysFont('segoeui,arial', 12)
        self.buttons = []
        self.stock_open = False
        self.stock_rect = pygame.Rect(0,0,0,0)
        self.category,self.page = 'All',0
        self.station = self.focus = self.menu = None
        self.work_buttons = []
        self.crew_buttons = []
        self.panel_rect = pygame.Rect(0, 0, 0, 0)
        self.show_help = True

    def layout(self, size, w):
        vw, vh = size
        self.buttons = []
        x = 8
        for key, label, hk in TOOLS:
            if key == 'field':
                label = w.active_crop.title() + ' [F]'
            wdt = self.bold.size(f'{hk} {label}')[0] + 18
            self.buttons.append(Button(('tool', key), label, (x, 6, wdt, 28), hk))
            x += wdt + 4
        x += 8
        for key, label in (('pause', 'Pause'), (0, '1x'), (1, '3x'), (2, '6x')):
            wdt = self.bold.size(label)[0] + 18
            self.buttons.append(Button(('speed', key), label, (x, 6, wdt, 28)))
            x += wdt + 4
        x += 8
        for key, label in (('deer', '+Deer'), ('dummy', '+Dummy'), ('gore', 'Gore: cartoon'), ('shake', 'Shake'),
                           ('pixel', 'Pixels'), ('sound', 'Sound'), ('help', 'Help')):
            wdt = self.bold.size(label)[0] + 14
            self.buttons.append(Button(('misc', key), label, (x, 6, wdt, 28)))
            x += wdt + 4
        self.crew_buttons = []
        y = 44
        for c in w.colonists:
            self.crew_buttons.append(Button(('crew', c), c.short, (8, y, 64, 24)))
            y += 28

    def hit(self, pos):
        for b in self.buttons + self.crew_buttons + self.work_buttons:
            if b.rect.collidepoint(pos):
                return b.key
        if self.panel_rect.collidepoint(pos):
            return ('panel', None)
        if pos[1] < 40:
            return ('bar', None)
        return None

    def draw(self, surf, w, state):
        vw, vh = surf.get_size()
        bar = pygame.Surface((vw, 40), pygame.SRCALPHA)
        bar.fill((18, 20, 24, 225))
        surf.blit(bar, (0, 0))
        for b in self.buttons:
            kind, key = b.key
            on = ((kind == 'tool' and key == state['tool']) or
                  (kind == 'speed' and ((key == 'pause' and state['paused']) or (key == state['speed'] and not state['paused']))) or
                  (kind == 'misc' and key == 'sound' and not state['muted']) or
                  (kind == 'misc' and key == 'pixel' and state['pixel']) or
                  (kind == 'misc' and key == 'shake' and state.get('shake')) or
                  (kind == 'misc' and key == 'gore' and state.get('gore', 'full') != 'off') or
                  (kind == 'misc' and key == 'help' and self.show_help))
            label = f'Gore: {state.get("gore", "full")}' if b.key == ('misc', 'gore') else b.label
            self._button(surf, b, on, f'{b.hotkey} {label}' if b.hotkey else label)
        clock = self.small.render(f'{w.time:6.0f} s', True, DIM)
        if self.buttons and self.buttons[-1].rect.right + clock.get_width() + 16 < vw:
            surf.blit(clock, (vw - clock.get_width() - 10, 13))

        sel = state['selected']
        for b in self.crew_buttons:
            self._button(surf, b, b.key[1] is sel, b.label)

        hint = TOOL_HINT[state['tool']]
        if state['tool'] == 'field':
            hint = f'{w.active_crop.title()}  |  F or click again to cycle. Drag on grass or soil. Equip a hoe to till.'
        if state['tool'] == 'select':
            hint = 'F2 creator   /   P place   /   T fetch cart   /   X park   /   R survey   /   F crops   /   Right-click things for a menu   /   H help'
        if w.architect:
            s = w.design
            n = getattr(w,'preview_count',0)
            stock = sum(st.count for st in w.items.values() if st.kind==s.mat)
            cost = f'{s.cost*n} {s.material}  /  {stock} on hand' if s.cost else s.material
            hint = f'{s.kind}    |    {n} tiles    {cost}    |    Tab material    Right-click exit'
        elif w.plan:
            desc = yard.recipe(w.plan) if w.plan in yard.BATCHES else ('Click a station to remove' if w.plan=='Remove' else yard.furniture.HINTS.get(w.plan) or 'Holds '+yard.HOLDS[w.plan])
            hint = f'{w.plan}    /    {desc}    /    Green circles show worker access. Click to place, Esc to finish.'
        if w.plan in yard.STORES:
            hint = f'{w.plan}  /  {desc}  /  Click to place, Esc to finish. Right-click it later to choose what it keeps.'
        if w.plan in yard.furniture.HINTS:
            hint = f'{w.plan}  /  {desc}  /  R rotates, Esc finishes. Right-click to use.'
        self._text_box(surf, hint, 84, 46, max(200, vw - 100))

        self.work_buttons = []
        self.panel_rect = pygame.Rect(0, 0, 0, 0)
        for key,title,x in [('roofs','Show roofs' if not w.show_roofs or w.architect or w.plan else 'Hide roofs',vw-262),('save','Save',vw-138),('exit','Exit',vw-70)]:
            b = Button(('control',key),title,(x,44,116 if key=='roofs' else 62,29))
            self.work_buttons.append(b)
            self._button(surf,b,False,title)
        if w.plan:
            self._workshops(surf,w)
            sel = None
        elif w.architect:
            self._build_menu(surf,w)
            sel = None
        else:
            b = Button(('build','Toggle'),'Build',(8,132,76,30))
            self.work_buttons.append(b)
            self._button(surf,b,False,'J  Build')
            b = Button(('creator',None),'Creator',(8,168,101,30))
            self.work_buttons.append(b)
            self._button(surf,b,False,'F2  Creator')
            b = Button(('place',yard.PLANS[0]),'Workshops',(8,204,116,30))
            self.work_buttons.append(b)
            self._button(surf,b,False,'P  Workshops')
            b = Button(('place','Industry'),'Industry',(263,168,94,30))
            self.work_buttons.append(b)
            self._button(surf,b,False,'Industry')
            b = Button(('place','Furniture'),'Furniture',(130,204,98,30))
            self.work_buttons.append(b)
            self._button(surf,b,False,'Furniture')
            b = Button(('place','Storage'),'Storage',(234,204,86,30))
            self.work_buttons.append(b)
            self._button(surf,b,False,'Storage')
        self.stock_rect.size = (0,0)
        if not (w.plan or w.architect):
            b = Button(('inventory','toggle'),'Stock',(130,168,127,30))
            self.work_buttons.append(b)
            self._button(surf,b,self.stock_open,'I  Inventory')
            if self.stock_open:
                self.stock_panel(surf,w)
                sel = None
        if sel is not None:
            self._panel(surf, sel, vh, w)

        # Message log (bottom right)
        lines = list(w.log)[-6:]
        if lines and not w.architect and not w.plan:
            width = max(self.small.size(t)[0] for t in lines) + 16
            h = 18 * len(lines) + 8
            box = pygame.Surface((width, h), pygame.SRCALPHA)
            box.fill((18, 20, 24, 190))
            surf.blit(box, (vw - width - 8, vh - h - 34))
            for k, t in enumerate(lines):
                surf.blit(self.small.render(t, True, TEXT if k == len(lines) - 1 else DIM), (vw - width, vh - h - 30 + 18 * k))

        # Hover line (bottom)
        info = state.get('hover_text') or ''
        if info:
            self._text_box(surf, info, 8 if sel is None else 316, vh - (122 if w.architect or w.plan else 30), vw)

        if w.plan or w.architect or w.fixtures.get(self.station) not in yard.BATCHES:
            self.station = None
        if self.station is not None:
            self.order_panel(surf,w)
        if self.show_help:
            self._help(surf)


    def stock_panel(self,surf,w):
        from . import art
        groups = {'All':None,'Food':yard.FOOD,'Build':('stone_block','brick','wood','stone','mortar','lumber','iron_bar','steel','sand','clay','glass','limestone','nails'),
                  'Liquids':yard.LIQUIDS,'Gear':HAND_TOOLS+('arrows','clothing','armor','steel_armor','sword')}
        rows = yard.inventory(w)
        allowed = groups[self.category]
        keys = sorted((k for k in rows if not allowed or k in allowed),key=lambda k:ITEMS[k]['name'])
        x,y = 8,242
        count = max(1,(surf.get_height()-y-139)//26)
        pages = max(1,math.ceil(len(keys)/count))
        self.page = max(0,min(self.page,pages-1))
        height = 112+count*26
        self.stock_rect = pygame.Rect(x,y,322,height)
        pygame.draw.rect(surf,PANEL,self.stock_rect,border_radius=9)
        pygame.draw.rect(surf,PANEL_EDGE,self.stock_rect,1,border_radius=9)
        self.work_buttons.insert(0,Button(('panel',None),'',self.stock_rect))
        def btn(key,label,a,b,width,on=False):
            button = Button(('inventory',key),label,(x+a,y+b,width,23))
            self.work_buttons.insert(0,button)
            self._button(surf,button,on,label)
        for j,g in enumerate(groups):
            btn(g,g,7+62*j,8,60,g==self.category)
        for a,label in [(12,'RESOURCE'),(146,'STORED'),(210,'BENCH'),(265,'HAUL')]:
            surf.blit(self.small.render(label,True,DIM),(x+a,y+39))
        for j,k in enumerate(keys[self.page*count:(self.page+1)*count]):
            v=y+60+j*26
            if j%2==0:
                pygame.draw.rect(surf,(40,45,52),(x+5,v-2,312,25),border_radius=4)
            art.draw_item(surf,k,1,x+21,v+11,21)
            name = ITEMS[k]['name']+(' (L)' if k in yard.LIQUIDS else '')
            img=self.font.render(name,True,TEXT)
            if img.get_width()>111:
                img=pygame.transform.smoothscale(img,(111,img.get_height()))
            surf.blit(img,(x+39,v+1))
            for a,n,col in zip((190,250,304),rows[k],(TEXT,build_art.MINT,ACCENT)):
                num=self.bold.render(str(n) if n else '-',True,col if n else DIM)
                surf.blit(num,(x+a-num.get_width(),v+1))
        if not keys:
            surf.blit(self.font.render('Nothing stored in this group yet.',True,DIM),(x+13,y+70))
        btn('prev','<',9,height-43,31)
        btn('next','>',90,height-43,31)
        surf.blit(self.bold.render(f'{self.page+1}/{pages}',True,TEXT),(x+50,y+height-41))
        surf.blit(self.small.render('Loose items excluded',True,DIM),(x+175,y+height-40))

    def inventory_click(self,key):
        if key=='toggle':
            self.stock_open = not self.stock_open
        elif key in ('prev','next'):
            self.page += 1 if key=='next' else -1
        else:
            self.category,self.page = key,0

    def production(self,w,action):
        i = self.station
        if i is None or w.fixtures.get(i) not in yard.BATCHES:
            return
        n = yard.current(w,i)[1]
        if action=='Unload':
            if i in w.orders:
                w.say('Stop the order before emptying the bench.')
            else:
                yard.unload(w,i)
            return
        if action in ('Prev','Next'):
            if yard.switch(w,i,w.formula.get(i,0)+(1 if action=='Next' else -1)):
                self.amount = 0
            return
        if action=='Order' and self.amount==0:
            w.say('Choose a quantity with the + buttons first.')
            return
        if action=='Order':
            yard.stop(w,i)
            yard.ask(w,i,self.amount)
            w.say(f'{w.fixtures[i]} ordered {self.amount}. Active batch counts toward this total.')
        elif action=='Stop':
            yard.stop(w,i)
            w.say('Queue cleared. Any active batch will finish.')
        elif action=='X':
            self.station = None
        else:
            self.amount = max(0,self.amount+int(action)*n)

    def order_panel(self,surf,w):
        i = self.station
        name = w.fixtures[i]
        out,n,needs = yard.current(w,i)
        choices = yard.options(name)
        buf = w.bins.get(i,{})
        x,y = surf.get_width()-366,86
        r = pygame.Rect(x,y,354,305+len(needs)*25)
        pygame.draw.rect(surf,PANEL,r,border_radius=9)
        pygame.draw.rect(surf,build_art.MINT,r,2,border_radius=9)
        self.work_buttons.append(Button(('panel',None),'',r))
        def line(text,dy,color=TEXT,font=None):
            surf.blit((font or self.font).render(text,True,color),(x+14,y+dy))
        yard.draw(surf,x+32,y+43,24,name,i in w.firing or i in w.fueled,now=w.time)
        surf.blit(self.big.render(yard.title(name),True,ACCENT),(x+72,y+12))
        line(yard.recipe(name,w,i),50,TEXT,self.small)
        worker = w.reserved.get(('bench',i)) or w.reserved.get(('supply',i))
        status = worker.label if worker else 'Idle'
        if worker and worker.label==name:
            status = 'Working'
        if i in w.pending:
            status='Output blocked'
        elif i in w.firing:
            status = f'Running for {math.ceil(w.firing[i]-w.time)}s'
        elif i in w.orders and not worker:
            missing = [ITEMS[k]['name'] for k,q in needs.items() if buf.get(k,0)<q]
            status = 'Waiting for '+missing[0] if missing else 'Ready for crew'
            if name=='Butcher table':
                status = 'Requires knife and carcass'
        line(f'{yard.left(w,i)}   /   {status}',76,build_art.MINT)
        totals = yard.inventory(w)
        detail = 'Stored   '+ '   '.join(f'{ITEMS[k]["name"]} {totals.get(k,[0])[0]}' for k in needs)
        if name in ('Generator','Petrol engine'):
            detail += f'   /   {w.power} power'
        line(detail,98,DIM,self.small)
        line(f'New target    {self.amount} {yard.product_name(out)}    ({self.amount//n} batches)' if self.amount else 'Choose output with the + buttons',126,ACCENT)
        for action,dx,dy,width in [('X',312,10,30),('-10',12,154,46),('-1',62,154,42),
                                   ('+1',108,154,42),('+10',154,154,46),('Order',207,154,70),('Stop',281,154,61)]:
            label = action if action in ('Order','Stop','X') else f'{int(action)*n:+d}'
            button = Button(('production',action),label,(x+dx,y+dy,width,29))
            self.work_buttons.insert(0,button)
            self._button(surf,button,action=='Order',label)
        line('Order replaces the target. Stop before switching recipes.',188,DIM,self.small)
        def control(action,label,dx,dy,width):
            button = Button(('production',action),label,(x+dx,y+dy,width,26))
            self.work_buttons.insert(0,button)
            self._button(surf,button,False,label)
        if len(choices)>1:
            control('Prev','<',14,213,32)
            control('Next','>',307,213,32)
        caption = f'Recipe {w.formula.get(i,0)+1} / {len(choices)}    {yard.product_name(out)}'
        img = self.bold.render(caption,True,ACCENT)
        surf.blit(img,img.get_rect(center=(x+177,y+226)))
        line('WORKSHOP STORE',251,build_art.MINT,self.small)
        control('Unload','Unload',264,246,74)
        for j,(k,q) in enumerate(needs.items()):
            dy=277+25*j
            cap=q*(1 if k=='deer_carcass' else 3)
            have=buf.get(k,0)+int(k=='firewood' and i in w.fueled)
            line(ITEMS[k]['name'],dy)
            self._bar(surf,x+135,y+dy+6,125,min(1,have/cap),build_art.MINT)
            surf.blit(self.small.render(f'{have} / {cap}',True,TEXT),(x+275,y+dy))

    def inspect(self,surf,w,cam,pos,now):
        a,b = map(math.floor,cam.to_world(*pos))
        if self.show_help or self.hit(pos) or not w.inside(a,b):
            self.focus = None
            return
        i = w.idx(a,b)
        if self.focus!=i:
            self.focus,self.since = i,now
            return
        if now-self.since<.55:
            return
        lines = details(w,i)
        if not lines:
            return
        width = max(self.font.size(t)[0] for t in lines)+30
        r = pygame.Rect(pos[0]+17,pos[1]+19,width,22*len(lines)+18)
        if r.right>surf.get_width():
            r.right = pos[0]-12
        if r.bottom>surf.get_height()-32:
            r.bottom = pos[1]-12
        r.clamp_ip(surf.get_rect())
        pygame.draw.rect(surf,PANEL,r,border_radius=7)
        pygame.draw.rect(surf,build_art.MINT,r,1,border_radius=7)
        for j,t in enumerate(lines):
            surf.blit(self.font.render(t,True,ACCENT if j==0 else TEXT),(r.x+15,r.y+9+j*22))

    # --- right-click menu -----------------------------------------------------------------------------
    def open_menu(self, w, c, wx, wy, target, pos, anyone=False):
        found = actions.options(w, c, wx, wy, target, anyone)
        self.menu = dict(title=found[0], rows=found[1], at=(w, c, wx, wy, target, pos), anyone=anyone,
                         rects=[], box=None) if found else None
        return bool(found)

    def menu_click(self, w, pos):
        """Runs the choice under the mouse. True if the click landed on the menu."""
        m, self.menu = self.menu, None
        if not m['box'] or not m['box'].collidepoint(pos):
            return False
        for r, (_, act) in zip(m['rects'], m['rows']):
            if r.collidepoint(pos):
                if act == 'who':
                    self.open_menu(*m['at'], anyone=not m['anyone'])
                elif act is None:
                    self.menu = m
                else:
                    act()
                return True
        self.menu = m
        return True

    def draw_menu(self, surf, pos):
        m = self.menu
        if not m:
            return
        labels = [label for label, _ in m['rows']]
        width = max([self.bold.size(m['title'])[0]] + [self.font.size(t)[0] for t in labels]) + 28
        box = pygame.Rect(*m['at'][5], width, 32 + 26*len(labels) + 6)
        box.clamp_ip(surf.get_rect().inflate(-8, -8))
        m['box'], m['rects'] = box, []
        pygame.draw.rect(surf, PANEL, box, border_radius=7)
        pygame.draw.rect(surf, build_art.MINT, box, 1, border_radius=7)
        surf.blit(self.bold.render(m['title'], True, ACCENT), (box.x+14, box.y+7))
        for k, (label, act) in enumerate(m['rows']):
            r = pygame.Rect(box.x+4, box.y+32+26*k, width-8, 25)
            m['rects'].append(r)
            if act and r.collidepoint(pos):
                pygame.draw.rect(surf, (52, 62, 78), r, border_radius=4)
            surf.blit(self.font.render(label, True, DIM if act in ('who', None) else TEXT), (r.x+10, r.y+3))

    def notes(self, surf, w, cam):
        """Small labels in the world: how full a waiting cart is, and how much is still to be dug."""
        def tag(text, x, y, color, part=None):
            px, py = cam.to_screen(x, y)
            img = self.small.render(text, True, color)
            r = img.get_rect(midbottom=(px, py)).inflate(10, 4)
            if not surf.get_rect().colliderect(r):
                return
            pygame.draw.rect(surf, (18, 20, 24), r, border_radius=4)
            surf.blit(img, (r.x+5, r.y+2))
            if part is not None:
                self._bar(surf, r.x, r.bottom+1, r.width, min(1, part), color)
        if cam.zoom < .5:
            return
        for v in w.carts:
            st = v.stack()
            if st and (v.driver is None or not v.driver.moving):
                tag(f'{v.load():.0%} {ITEMS[st.kind]["name"].lower()}', v.x, v.y-1.05,
                    build_art.MINT if v.full() or v.go else ACCENT, v.load())
        for i, r in w.requests.items():
            kind = w.source(i)
            if kind:
                x, y = w.xy(i)
                left = 'until stopped' if r['left'] > actions.ENDLESS//2 else f'{r["left"]} to go'
                tag(f'{ITEMS[kind]["name"]}: {left}', x+.5, y-.1, TEXT)

    def confirm_exit(self,screen):
        """False to keep playing, 'save' to save and leave, True to leave without saving."""
        background = screen.copy()
        clock = pygame.time.Clock()
        while True:
            screen.blit(background,(0,0))
            veil = pygame.Surface(screen.get_size(),pygame.SRCALPHA)
            veil.fill((8,10,14,165))
            screen.blit(veil,(0,0))
            x,y = screen.get_rect().center
            pygame.draw.rect(screen,PANEL,(x-206,y-77,412,202),border_radius=10)
            for text,dy,font in [('Exit Sphincter World?',-48,self.big),('Save your colony to carry on from here next time.',-13,self.font)]:
                img = font.render(text,True,TEXT)
                screen.blit(img,img.get_rect(center=(x,y+dy)))
            back = Button(False,'Keep playing',(x-172,y+19,162,39))
            leave = Button(True,'Exit without saving',(x+10,y+19,162,39))
            keep = Button('save','Save and exit',(x-172,y+68,344,39))
            for b in (back,leave,keep):
                self._button(screen,b,b is keep,b.label)
            pygame.display.flip()
            for ev in pygame.event.get():
                if ev.type==pygame.QUIT:
                    return 'save'               # closing the window twice must not lose the colony
                if ev.type==pygame.KEYDOWN and ev.key==pygame.K_ESCAPE:
                    return False
                if ev.type==pygame.MOUSEBUTTONDOWN and ev.button==1:
                    for b in (back,leave,keep):
                        if b.rect.collidepoint(ev.pos):
                            return b.key
            clock.tick(30)

    def choose_colony(self,screen,saves,notice=''):
        """The start screen: the file of a saved colony, 'new' or 'quit'."""
        clock = pygame.time.Clock()
        first = 0
        while True:
            screen.fill((24,30,34))
            vw,vh = screen.get_size()
            fits = max(1,(vh-250)//62)
            first = max(0,min(first,len(saves)-fits))
            x,y,wide = vw//2-280,max(20,vh//2-60-31*min(fits,len(saves))),560
            img = self.big.render('Sphincter World',True,ACCENT)
            screen.blit(img,img.get_rect(center=(vw//2,y)))
            text = notice or ('Carry on, or start a new colony' + ('   (scroll for older ones)' if len(saves)>fits else ''))
            img = self.font.render(text,True,(255,150,120) if notice else DIM)
            screen.blit(img,img.get_rect(center=(vw//2,y+28)))
            y += 52
            buttons = []
            mouse = pygame.mouse.get_pos()
            for path,head in saves[first:first+fits]:
                b = Button(path,'',(x,y,wide,54))
                buttons.append(b)
                self._button(screen,b,b.rect.collidepoint(mouse),'')
                screen.blit(self.bold.render(', '.join(head['crew']),True,TEXT),(x+16,y+8))
                minutes = head['time']//60
                played = f'{minutes//60} h {minutes%60} min' if minutes>=60 else f'{minutes} min'
                line = f"Saved {head['saved'].replace('T',' ')[:16]}   /   {played} of colony time   /   version {head['version']}"
                screen.blit(self.small.render(line,True,DIM),(x+16,y+30))
                y += 62
            for key,title,left in (('new','New colony',x),('quit','Exit',x+wide//2+4)):
                b = Button(key,title,(left,y+6,wide//2-4,42))
                buttons.append(b)
                self._button(screen,b,b.rect.collidepoint(mouse),title)
            pygame.display.flip()
            for ev in pygame.event.get():
                if ev.type==pygame.QUIT:
                    return 'quit'
                if ev.type==pygame.MOUSEWHEEL:
                    first -= ev.y
                if ev.type==pygame.MOUSEBUTTONDOWN and ev.button==1:
                    for b in buttons:
                        if b.rect.collidepoint(ev.pos):
                            return b.key
            clock.tick(30)

    def _workshops(self,surf,w):
        vw,vh = surf.get_size()
        groups = {'Workshops':[k for k in yard.BATCHES if k not in yard.industry.NEW],'Industry':yard.industry.NEW,'Storage':yard.STORES,'Furniture':yard.furniture.HINTS}
        current = next((g for g in groups if w.plan in groups[g]),'Workshops')
        names = list(groups[current])+['Remove']+[g for g in groups if g!=current]+['Done']
        width = min(106,(vw-20)//len(names))
        left = (vw-width*len(names))//2
        y = vh-88
        self.panel_rect = pygame.Rect(left-6,y-6,width*len(names)+12,92)
        pygame.draw.rect(surf,PANEL,self.panel_rect,border_radius=8)
        for j,name in enumerate(names):
            r = pygame.Rect(left+j*width,y,width-3,78)
            self.work_buttons.append(Button(('place',name),'',r))
            active = name==w.plan
            pygame.draw.rect(surf,(55,89,82) if active else (43,49,57),r,border_radius=6)
            pygame.draw.rect(surf,build_art.MINT if active else PANEL_EDGE,r,2 if active else 1,border_radius=6)
            if name in yard.PLANS:
                t = min(30,(width-6)//yard.width(name))
                if name in yard.industry.TANKS:
                    t=16
                yard.draw(surf,r.centerx-((2 if name in yard.industry.TANKS else yard.width(name))-1)*t/2,y+(31 if name in yard.industry.TANKS else 49),t,name,True)
            else:
                self._text_box(surf,{'Remove':'X','Done':'Esc'}.get(name,'>'),r.centerx-11,y+16,50)
            img = self.small.render(yard.title(name),True,ACCENT if active else TEXT)
            if img.get_width()>r.w-4:
                img = pygame.transform.smoothscale(img,(r.w-4,img.get_height()))
            surf.blit(img,img.get_rect(center=(r.centerx,y+63)))

    def _build_menu(self,surf,w):
        vw,vh = surf.get_size()
        width = min(94,(vw-20)//11)
        left = (vw-width*11)//2
        y = vh-88
        self.panel_rect = pygame.Rect(left-6,y-6,width*11+12,92)
        pygame.draw.rect(surf,PANEL,self.panel_rect,border_radius=9)
        pygame.draw.rect(surf,PANEL_EDGE,self.panel_rect,1,border_radius=9)
        for j,kind in enumerate((*building.OPTIONS,'Material','Toggle')):
            r = pygame.Rect(left+j*width,y,width-3,78)
            self.work_buttons.append(Button(('build',kind),'',r))
            active = kind==w.design.kind
            pygame.draw.rect(surf,(57,85,78) if active else (40,45,53),r,border_radius=6)
            pygame.draw.rect(surf,build_art.MINT if active else PANEL_EDGE,r,2 if active else 1,border_radius=6)
            if kind in building.OPTIONS:
                s = w.design if active else building.Site(kind,next(iter(building.OPTIONS[kind])))
                build_art.piece(surf,r.centerx,y+32,min(36,width-10),s)
                label = kind
            else:
                label = 'Tab  Next' if kind=='Material' else 'Esc'
                msg = w.design.material if kind=='Material' else 'Done'
                img = self.bold.render(msg,True,ACCENT)
                surf.blit(img,img.get_rect(center=(r.centerx,y+30)))
            img = self.small.render(label,True,TEXT)
            surf.blit(img,img.get_rect(center=(r.centerx,y+62)))

    def _button(self, surf, b, on, text):
        pygame.draw.rect(surf, (60, 66, 80) if on else (36, 40, 48), b.rect, border_radius=5)
        pygame.draw.rect(surf, ACCENT if on else PANEL_EDGE, b.rect, 1, border_radius=5)
        img = self.bold.render(text, True, ACCENT if on else TEXT)
        surf.blit(img, (b.rect.centerx - img.get_width() / 2, b.rect.centery - img.get_height() / 2))

    def _text_box(self, surf, text, x, y, max_w):
        img = self.small.render(text, True, TEXT)
        box = pygame.Surface((img.get_width() + 12, img.get_height() + 6), pygame.SRCALPHA)
        box.fill((18, 20, 24, 170))
        surf.blit(box, (x, y))
        surf.blit(img, (x + 6, y + 3))

    def _bar(self, surf, x, y, w, frac, color, back=True):
        if back:
            pygame.draw.rect(surf, (50, 54, 62), (x, y, w, 8), border_radius=3)
        pygame.draw.rect(surf, color, (x, y, max(0, int(w * min(1.0, frac))), 8), border_radius=3)

    def _panel(self, surf, c, vh, world):
        x, w = 8, 340
        h = 472
        y = vh - h - 8
        self.panel_rect = pygame.Rect(x, y, w, h)
        pygame.draw.rect(surf, PANEL, self.panel_rect, border_radius=8)
        pygame.draw.rect(surf, PANEL_EDGE, self.panel_rect, 1, border_radius=8)
        close = Button(('control','deselect'),'X',(x+w-33,y+5,26,26))
        self.work_buttons.append(close)
        self._button(surf,close,False,'X')
        title = self.big.render(c.name, True, TEXT)
        if title.get_width()>w-52:
            title = pygame.transform.smoothscale(title,(w-52,title.get_height()))
        surf.blit(title, (x + 12, y + 8))
        sub = f'{c.short}  -  {c.species}  -  {c.health:.0f} HP'
        surf.blit(self.small.render(sub, True, DIM), (x + 12, y + 32))
        surf.blit(self.bold.render(c.label, True, ACCENT), (x + 12, y + 52))
        carry = f'Carrying: {c.carry.count} {c.carry.name.lower()}' if c.carry else 'Carrying: nothing'
        cap = f'(can lift {c.capacity_kg():.0f} kg)'
        if c.cart:
            cap = f'{c.cart.name} {c.cart.load():.0%}'
        surf.blit(self.small.render(f'{carry}  {cap}', True, TEXT), (x + 12, y + 74))
        yy = y + 96
        uses = {'strength': 'lift, hit', 'stamina': f'works {c.stamina_limit():.0f} s',
                'recovery': f'rests {c.recharge_seconds():.0f} s', 'technical_aptitude': 'workshops (later)',
                'focus': 'research (later)', 'learning': 'skill gain'}
        for k in ('strength', 'stamina', 'recovery') + tuple(k for k in FIVE if k not in ('strength', 'stamina')):
            v = c.attr[k]
            grown = v - c.talent[k]
            surf.blit(self.small.render(k.replace('_', ' '), True, DIM), (x + 12, yy))
            self._bar(surf, x + 130, yy + 5, 90, v / 99, (150, 230, 150))          # the trained part, in green
            self._bar(surf, x + 130, yy + 5, 90, c.talent[k] / 99, (110, 170, 230), back=not grown)
            plus = f' (+{grown})' if grown else ''
            surf.blit(self.small.render(f'{v:2d}{plus}  {uses[k]}', True, TEXT), (x + 226, yy))
            yy += 18
        aim = (c.attr['perception'] + c.attr['coordination']) // 2
        surf.blit(self.small.render(f'aim (perception + coordination): {aim}', True, DIM), (x + 12, yy))
        yy += 22
        for k, v in c.skills.items():
            surf.blit(self.small.render(f'{k} skill', True, DIM), (x + 12, yy))
            self._bar(surf, x + 130, yy + 5, 90, c.practice[k], (240, 190, 80))
            surf.blit(self.small.render('Lv 20  MAX' if v==20 else f'Lv {v}   {int(100*c.practice[k])}%', True, TEXT), (x + 226, yy))
            yy += 18
        left = 1 - c.tiredness()
        surf.blit(self.small.render('stamina left', True, DIM), (x + 12, yy))
        self._bar(surf, x + 130, yy + 5, 90, left, (230, 110, 90) if left < .3 else (110, 200, 240))
        surf.blit(self.small.render(f'{100 * left:.0f}%', True, TEXT), (x + 226, yy))
        yy += 22
        hand = ITEMS[c.hand]['name'] if c.hand else 'empty'
        does = TOOL_WORK.get(c.hand, 'no tool work')
        surf.blit(self.small.render(f'Main hand: {hand}  ({does})', True, DIM), (x + 12, yy))
        yy += 18
        bx = x + 12
        lying = {st.kind for st in world.items.values()}
        for k, tool in enumerate((None,) + HAND_TOOLS):
            if k == 5:
                bx, yy = x + 12, yy + 26
            r = pygame.Rect(bx, yy, 60, 22)
            held = c.hand == tool
            fetching = (c.label or '').startswith(('Fetching the ' + ITEMS[tool]['name'].lower()) if tool else 'Putting')
            avail = held or tool is None or tool in lying
            pygame.draw.rect(surf, (52, 92, 60) if held else ((40, 44, 52) if avail else (34, 34, 38)), r, border_radius=4)
            pygame.draw.rect(surf, ACCENT if fetching and not held else PANEL_EDGE, r, 1, border_radius=4)
            name = {'sledgehammer': 'Sledge'}.get(tool, ITEMS[tool]['name'] if tool else 'Empty')
            img = self.small.render(name, True, TEXT if avail else (90, 94, 102))
            surf.blit(img, (r.centerx - img.get_width() / 2, r.centery - img.get_height() / 2))
            if avail:
                self.work_buttons.append(Button(('hand', (c, tool)), '', r))
            bx += 63
        yy += 30
        surf.blit(self.small.render('Work (click to switch):', True, DIM), (x + 12, yy))
        yy += 18
        bx = x + 12
        bw = (276 - 5 * (len(WORKS) - 1)) // len(WORKS)
        for work in WORKS:
            r = pygame.Rect(bx, yy, bw, 22)
            on = work in c.enabled
            pygame.draw.rect(surf, (52, 92, 60) if on else (60, 40, 40), r, border_radius=4)
            pygame.draw.rect(surf, PANEL_EDGE, r, 1, border_radius=4)
            img = self.small.render(work, True, TEXT if on else DIM)
            surf.blit(img, (r.centerx - img.get_width() / 2, r.centery - img.get_height() / 2))
            self.work_buttons.append(Button(('work', (c, work)), work, r))
            bx += bw + 5

    def _help(self, surf):
        vw, vh = surf.get_size()
        w = max(self.font.size(t)[0] for t in HELP) + 40
        h = 24 * len(HELP) + 30
        x, y = (vw - w) // 2, (vh - h) // 2 - 20
        box = pygame.Surface((w, h), pygame.SRCALPHA)
        box.fill((18, 20, 24, 230))
        surf.blit(box, (x, y))
        pygame.draw.rect(surf, PANEL_EDGE, (x, y, w, h), 1, border_radius=8)
        for k, t in enumerate(HELP):
            img = (self.big if k == 0 else self.font).render(t, True, ACCENT if k == 0 else TEXT)
            surf.blit(img, (x + 20, y + 14 + 24 * k))
        close = Button(('control','dismiss'),'Close',(x+w-99,y+12,84,27))
        self._button(surf,close,False,'Close  X')
        foot = self.small.render('Click anywhere or press H to close', True, DIM)
        surf.blit(foot, (x + w - foot.get_width() - 14, y + h - 22))


def details(w,i):
    from .tiles import ROCK_DROP, TREE_WORK, tree_kind, tree_logs, SOURCES, ITEMS
    t = w.tiles[i]
    lines = []
    if t in ROCK_DROP and w.revealed[i]:
        k,n = ROCK_DROP[t]
        lines = [w.tile_name(*w.xy(i)),f'{n} {ITEMS[k]["name"]} left in this tile',
                 f'{math.ceil(100*(1-w.damage.get(i,0)/ROCK_WORK[t]))}% mining work left   /   Pickaxe']
        if k=='uranium':
            lines.append('Radiation damages miners')
    source = w.source(i)
    if source:
        name,tool = SOURCES[source]
        wait = w.refills.get(i,0)-w.time
        lines.append(name)
        if tool:
            lines.append(f'Unlimited supply   /   {tool}   /   Right-click to order an amount')
        else:
            lines.append(f'Empty   /   Ready in {math.ceil(wait)}s' if wait>0 else '3 ready   /   Hand gather')
            lines.append('Refills in 90s while tree stands')
    if i in w.trees:
        size = w.trees[i]
        logs = tree_logs(tree_kind(i)[0],size)
        lines.extend([f'Tree   /   {logs} logs',f'{math.ceil(100*(1-w.tree_damage.get(i,0)/(TREE_WORK*size)))}% chopping work left   /   Axe'])
    if i in w.crops:
        crop = w.crops[i]
        lines.extend([crop.kind.title(),'Ready to harvest' if crop.ripe else f'{crop.growth:.0%} grown'])
    if i in w.items:
        st = w.items[i]
        lines.extend([st.name,f'{st.count} available   /   {st.count*ITEMS[st.kind]["kg"]:g} kg'])
    if w.fixtures.get(i) in yard.BATCHES:
        j = w.benches[i]
        lines.extend([yard.title(w.fixtures[i]),yard.recipe(w.fixtures[i],w,j),f'{yard.left(w,j)}   /   Click for recipes'])
        buf=w.bins.get(j,{})
        for k,q in yard.current(w,j)[2].items():
            lines.append(f'{ITEMS[k]["name"]}   {buf.get(k,0)} here / {q} per batch')
    if i in w.tank_tiles:
        anchor=w.tank_tiles[i]
        st=w.items.get(anchor)
        lines.extend([w.fixtures[i],f'{st.name if st else "Empty"}   {st.count if st else 0} / {yard.STORES[w.fixtures[i]]} L'])
    return lines


def describe(w, tx, ty, deer=None):
    """One line about what is under the mouse."""
    if deer is not None:
        state = {'graze': 'grazing', 'alert': 'alert', 'flee': 'fleeing', 'dying': 'falling'}.get(deer.state, deer.state)
        wound = f', {deer.health:.0f} HP'
        mark = ', marked for hunting' if deer.hunt_mark else ''
        return f'{deer.label.title()}, {state}{wound}{mark}'
    if not w.inside(tx, ty):
        return ''
    i = w.idx(tx, ty)
    parts = [w.tile_name(tx, ty)]
    for l in range(3):
        if i in w.layers[l]:
            s = w.layers[l][i]
            parts.append(s.material+' '+s.kind)
        if (l,i) in w.sites:
            s = w.sites[l,i]
            parts.append(f'{s.kind} / {s.delivered}/{s.cost} {s.material} / {s.status}')
    if i in w.fixtures:
        i = w.benches.get(i,w.tank_tiles.get(i,i))
        name = w.fixtures[i]
        if name in yard.furniture.HINTS:
            parts.append(name+' / '+yard.furniture.HINTS[name]+' / right-click to use')
        elif i in w.filters:
            parts.append(name + ' / ' + w.filters[i] + ' / right-click to choose what it keeps')
        elif i in w.firing:
            parts.append(f'{name} / {math.ceil(w.firing[i]-w.time)}s remaining')
        else:
            worker = w.reserved.get(('bench',i))
            action = worker.label if worker else 'right-click to order'
            parts.append(f'{name} / {yard.recipe(name,w,i)} / {action}')
    for cart in w.carts:
        if cart.tile() == (tx,ty):
            st = cart.stack()
            parts.append(f'{cart.name} / holds {cart.capacity} {"L" if cart.tank else "kg"} / ' +
                         (f'{st.count} {ITEMS[st.kind]["name"].lower()}, {cart.load():.0%} full' if st else 'empty') +
                         ' / right-click for options')
    if w.source(i):
        from .tiles import SOURCES
        name, tool = SOURCES[w.source(i)]
        wait = w.refills.get(i,0) - w.time
        parts.append(name + (f' refilling ({math.ceil(wait)}s)' if wait > 0 else ' / right-click / ' + (tool or 'by hand')))
    if i in w.damage:
        parts.append(f'dug {100 * w.damage[i] / ROCK_WORK[w.tiles[i]]:.0f}%')
    if i in w.mine_marks:
        parts.append('marked for mining')
    if i in w.fields:
        parts.append(w.field_crop(i) + (' field, tilled' if i in w.tilled else ' field, needs the hoe'))
    if i in w.chop_marks:
        parts.append(f'marked for chopping' + (f' ({100 * w.tree_damage[i] / (70 * w.trees[i]):.0f}% cut)'
                                               if i in w.tree_damage and i in w.trees else ''))
    if i in w.stockpile:
        parts.append('stockpile')
    crop = w.crops.get(i)
    if crop:
        stage = ('seed' if crop.growth < .12 else 'sprout' if crop.growth < .35 else 'growing' if crop.growth < .8
                 else 'tasselling' if crop.growth < 1 else 'RIPE')
        parts.append(f'{crop.kind} {stage} {100 * crop.growth:.0f}%')
    if i in w.stubble:
        parts.append('stubble')
    st = w.items.get(i)
    if st:
        parts.append(f'{st.count} x {st.name}')
    return '  |  '.join(parts)
