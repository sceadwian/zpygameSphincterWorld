"""Small placeable workshops and single-stack storage for the test ground."""
import math
from . import industry, industry_art
from .tiles import ITEMS
from .haul import LIQUIDS
from .config import task_seconds
from .field_art import Pen, INK, CREAM, GOLD, BROWN
from . import art, workshop_art, furniture

RECIPES = {'Chopping block': (1,'firewood',6),'Sawbench': (1,'lumber',4),'Kiln': (3,'coal',8)}
STORES = {'Shelf': 2, 'Chest': 3, 'Barrel': 120, 'Basket': 25, 'Sack': 40, 'Crate': 60}
HOLDS = {'Shelf':'2 stacks of one thing', 'Chest':'3 stacks of one thing, safe from rats and foxes', 'Barrel':'120 L of one liquid',
         'Basket':'25 kg of food, seeds or textiles', 'Sack':'40 kg of food, seeds or textiles', 'Crate':'60 kg of one thing'}
BATCHES = {name: ('wood', *recipe) for name,recipe in RECIPES.items()}
BATCHES.update({'Brick kiln':('clay',3,'brick',8), 'Smelter':('iron_ore',2,'iron_bar',1),
                'Loom':('cotton',3,'fabric',2), 'Stonecutter':('stone',1,'stone_block',3)})
BATCHES.update({'Kitchen':('corn',2,'meal',2),'Smithy':('iron_bar',1,'knife',1),
                'Fireplace':('firewood',1,'warmth',1),'Generator':('firewood',1,'power',10)})
FUEL = ('Kitchen','Smithy','Smelter','Brick kiln')
HOT = (*FUEL,'Kiln','Fireplace','Generator')
SPECIAL = {'warmth':'warming fire','power':'power units'}
for station in industry.NEW:
    product,units,parts = industry.EXTRA[station][0]
    mat = next(iter(parts))
    BATCHES[station] = (mat,parts[mat],product,units)
FUEL += ('Oven','Glass furnace','Refinery')
HOT += ('Oven','Glass furnace','Refinery','Petrol engine','Brewery')
STORES.update(industry.TANKS)
HOLDS.update({k:f'{v:,} L of one liquid' for k,v in industry.TANKS.items()})
ENDLESS = 10**9
PLANS = tuple(BATCHES) + tuple(STORES) + tuple(furniture.HINTS)


def width(name):
    return 2 if name in ('Table','Bed') or (name in BATCHES and name!='Chopping block') else 1


def footprint(w,i,name,turn):
    step = w.w if turn%2 else 1
    return [i+k*step for k in range(width(name))]


def inventory(w):
    # A driven cart's cargo is in its driver's hands. Parked carts own theirs.
    rows = {}
    def add(k,column,n):
        if n:
            rows.setdefault(k,[0,0,0])[column] += n
    for i,st in w.items.items():
        if i in w.stockpile:
            add(st.kind,0,st.count)
    for buf in w.bins.values():
        for k,n in buf.items():
            add(k,1,n)
    for i,n in w.pending.items():
        add(current(w,i)[0],1,n)
    for i in w.fueled:
        add('firewood',1,1)
    for st in [*(c.carry for c in w.colonists),*(v.cargo for v in w.carts if not v.driver)]:
        if st:
            add(st.kind,2,st.count)
    return rows


def options(name):
    if name in industry.NEW:
        choices = list(industry.EXTRA[name])
    else:
        mat,cost,out,n = BATCHES[name]
        choices = [(out,n,{mat:cost})]+industry.EXTRA.get(name,[])
    if name in FUEL:
        choices = [(out,n,dict(needs,firewood=1)) for out,n,needs in choices]
    if name in ('Generator','Fireplace'):
        out,n,_ = choices[0]
        choices += [(out,n*2 if name=='Generator' else n,{'coal':1}),(out,n,{'fat':1})]
    return choices


def current(w,i):
    return options(w.fixtures[i])[w.formula.get(i,0)]


def title(name):
    return {'Stonecutter':'Masonry','Kiln':'Kiln','Butcher table':"Butcher's table"}.get(name,name)


def recipe(name,w=None,i=None):
    out,n,needs = current(w,i) if w is not None else options(name)[0]
    return ' + '.join(f'{v} {ITEMS[k]["name"]}' for k,v in needs.items())+f'  ->  {n} {product_name(out)}'


def unload(w,i):
    if i in w.pending or i in w.firing or not w.free(('bench',i)) or not w.free(('supply',i)):
        w.say('Let the current delivery or batch finish first.')
        return False
    buf = w.bins.get(i,{})
    if i in w.fueled:
        buf = w.bins.setdefault(i,{})
        buf['firewood'] = buf.get('firewood',0)+1
        w.fueled.remove(i)
    for k in list(buf):
        left = w.drop_near(k,buf[k],*w.xy(i),w.bin_meta.get(i))
        if left:
            buf[k] = left
            w.say('Clear some space nearby first.')
            return False
        del buf[k]
    w.bins.pop(i,None)
    w.bin_meta.pop(i,None)
    return True


def switch(w,i,index):
    if i in w.orders:
        w.say('Stop the current order before changing recipes.')
        return False
    if not unload(w,i):
        return False
    w.formula[i] = index % len(options(w.fixtures[i]))
    w.retry.pop(i,None)
    return True


def need(w,i):
    _,n,parts = current(w,i)
    batches = min(3,math.ceil(w.orders.get(i,n)/n))
    if i in w.firing:
        batches = max(0,batches-1)
    buf = w.bins.get(i,{})
    return {k:v*(min(1,batches) if k=='deer_carcass' else batches)-buf.get(k,0)
            -int(k=='firewood' and i in w.fueled) for k,v in parts.items()}


def ready(w,i):
    return all(w.bins.get(i,{}).get(k,0)+int(k=='firewood' and i in w.fueled)>=v
               for k,v in current(w,i)[2].items())


def supply(c,w,i,k,n):
    from .jobs import walk_to, hold
    j = w.nearest_item(c,k)
    if j is None or not w.reserve(('item',j),c):
        return False
    c.label = 'Fetching '+ITEMS[k]['name']
    if not (yield from walk_to(c,w,[w.xy(j)])):
        w.mark_unreachable(('item',j))
        return False
    yield from hold(c,.35,'bend')
    if j not in w.items or w.items[j].kind!=k:
        return False
    c.carry = w.take(j,min(n,c.capacity(k)))
    w.release(('item',j),c)
    x,y = w.xy(i)
    if not (yield from walk_to(c,w,stands(w,x,y,w.fixtures[i]))):
        w.say('Cannot reach '+w.fixtures[i])
        return False
    c.face_point(c.x,y+.5)
    yield from hold(c,.28,'bend')
    buf = w.bins.setdefault(i,{})
    buf[k] = buf.get(k,0)+c.carry.count
    if c.carry.meta:
        w.bin_meta[i] = c.carry.meta
    c.carry = None
    w.emit('slosh' if k in LIQUIDS else 'drop',x)
    return True


def restock(c,w,i,k,n):
    if w.reserve(('supply',i),c):
        yield from supply(c,w,i,k,n)


def source(c,w,i):
    for k,n in need(w,i).items():
        if n>0 and w.nearest_item(c,k) is not None:
            return k,n


def product_name(kind):
    return SPECIAL[kind] if kind in SPECIAL else ITEMS[kind]['name']


def ask(w,i,n,who=None):
    """Order n more products from a workshop, from one person or from anybody."""
    w.orders[i] = n if n>=ENDLESS else min(ENDLESS,w.orders.get(i,0)+n)
    w.order_who.pop(i,None)
    if who:
        w.order_who[i] = who
    w.retry.pop(i,None)
    if who and i not in w.firing and w.free(('bench',i)):
        who.give_order(w,'process',i)


def stop(w,i):
    w.orders.pop(i,None)
    w.order_who.pop(i,None)


def left(w,i):
    n = w.orders.get(i,0)
    return 'Working until stopped' if n>ENDLESS//2 else f'{n} left'


def next_order(c,w):
    for i in w.orders:
        who = w.order_who.get(i)
        if who is not c and (who or 'Tool work' not in c.enabled):
            continue
        if i in w.pending or i in w.firing or not w.free(('bench',i)) or w.retry.get(i,0)>w.time:
            continue
        name = w.fixtures[i]
        if name=='Butcher table' and c.hand!='knife':
            continue
        if not ready(w,i) and (not w.free(('supply',i)) or not source(c,w,i)):
            continue
        w.retry[i] = w.time+5
        return process(c,w,i)


def completed(w,i,n):
    if i in w.orders:
        w.orders[i] -= n
        if w.orders[i]>0:
            w.orders[i] = w.orders.pop(i)  # Let other stations take a turn.
        else:
            stop(w,i)
            w.say(w.fixtures[i]+' order complete')
    w.retry.pop(i,None)


def stands(w,x,y,name):
    return [(a,y+1) for a in range(x,x+width(name)) if w.passable(a,y+1)
            and w.idx(a,y+1) not in w.fixtures and (1,w.idx(a,y+1)) not in w.sites]


def fits(w,x,y,name):
    if not w.inside(x,y):
        return False
    if name=='Remove':
        return w.idx(x,y) in w.fixtures
    if name in industry.TANKS:
        return all(fits(w,x+a,y+b,'Barrel') for a in (0,1) for b in (0,1))
    turn = w.rotation if name in furniture.HINTS else 0
    if not w.inside(x+(width(name)-1)*(1-turn%2),y+(width(name)-1)*(turn%2)):
        return False
    for cell in footprint(w,w.idx(x,y),name,turn):
        a,b = w.xy(cell)
        if not w.passable(a,b):
            return False
        i = cell
        if (i in w.fields or i in w.sources or i in w.items or (1,i) in w.sites
                or i in w.layers[1] or i in w.fixtures or i in w.crops or i in w.stockpile):
            return False
        if name not in STORES and any(o.tile()==(a,b) for o in w.colonists+w.deer+w.dummies+w.carts):
            return False
        above = w.benches.get(i-w.w)
        if above is not None and w.fixtures[above] in BATCHES:
            ax,ay = w.xy(above)
            if len(stands(w,ax,ay,w.fixtures[above]))<=1:
                return False
    return name not in BATCHES or bool(stands(w,x,y,name))


FOOD = industry.DISHES+('meal','corn','grain','potato','meat','fat','honey','eggs')
FILTERS = {'Any':None, 'Food':FOOD, 'Timber':('wood','lumber','firewood','charcoal'),
           'Stone':('clay','stone','limestone','sand'), 'Ore':tuple(k for k in ITEMS if k.endswith('_ore'))+('coal','uranium','rare_mineral'),
           'Seeds':tuple(k for k in ITEMS if k.endswith('_seed')), 'Textiles':('cotton','wool','hemp','leather')}
METAL = (92,107,113)
PINE = (191,115,54)


def choices(name):
    if name=='Barrel' or name in industry.TANKS:
        return ('Liquids',*LIQUIDS)
    if name in ('Sack','Basket'):
        return ('Food','Seeds','Textiles')
    return tuple(FILTERS)


def capacity(w,i,kind):
    name = w.fixtures.get(i)
    limit = ITEMS[kind]['stack']
    if not name:
        return limit
    if name not in STORES:
        return 0
    if i not in w.filters:
        return 0
    group = w.filters[i]
    if name=='Barrel' or name in industry.TANKS:
        return STORES[name] if kind in LIQUIDS and group in ('Liquids',kind) else 0
    allowed = FILTERS[group]
    if kind in LIQUIDS or (allowed and kind not in allowed):
        return 0
    if limit == 1:
        return 1
    if name in ('Shelf','Chest'):
        return limit*STORES[name]
    return int(STORES[name]/ITEMS[kind]['kg'])


def place(w,x,y,name):
    if not w.inside(x,y):
        return
    i = w.idx(x,y)
    i = w.benches.get(i,w.tank_tiles.get(i,i))
    if i in w.fixtures and name=='Remove':
        if (i in w.items or i in w.firing or not w.free(('bench',i)) or
                any(k[:2]==('meal',i) for k in w.reserved)):
            w.say('Empty or finish using it first')
            return
        if not unload(w,i):
            return
        stop(w,i)
        w.formula.pop(i,None)
        w.retry.pop(('stock',i),None)
        w.retry.pop(i,None)
        for j in footprint(w,i,w.fixtures[i],w.turns.pop(i,0)):
            del w.fixtures[j]
            w.benches.pop(j,None)
        for tile in [k for k,v in w.tank_tiles.items() if v==i]:
            w.tank_tiles.pop(tile)
            w.fixtures.pop(tile,None)
        w.filters.pop(i,None)
        w.stockpile.discard(i)
        return
    if not fits(w,x,y,name):
        w.say('Clear the furniture footprint.' if name in furniture.HINTS else 'Clear the footprint and leave a free tile in front for the worker.')
        return
    if name in furniture.HINTS:
        w.turns[i] = w.rotation
    for j in footprint(w,i,name,w.turns.get(i,0)):
        w.fixtures[j] = name
        if name not in STORES:
            w.benches[j] = i
    if name in STORES:
        if name in industry.TANKS:
            for tile in (i,i+1,i+w.w,i+w.w+1):
                w.fixtures[tile] = name
                w.tank_tiles[tile] = i
        w.filters[i] = choices(name)[0]
        w.stockpile.add(i)
    if name in furniture.HINTS:
        w.say(name+' placed. '+furniture.HINTS[name])
    elif name in BATCHES:
        w.say(f'{name} placed. Right-click it to order work.')
    else:
        w.say(name + ' placed. Right-click it to choose what it keeps.')


def use(w,c,i):
    i = w.benches.get(i,w.tank_tiles.get(i,i))
    name = w.fixtures[i]
    if name in furniture.HINTS:
        c.give_order(w,'break',i)
    elif name in BATCHES:
        if i in w.pending or i in w.firing or not w.free(('bench',i)):
            w.say(name+' is busy')
            return
        c.give_order(w,'process',i)
    else:
        options = choices(name)
        old = w.filters[i]
        w.filters[i] = options[(options.index(old)+1)%len(options)]
        w.say(name + ' accepts ' + w.filters[i] + '. Existing contents stay until moved.')


def process(c,w,i):
    from .jobs import deliver, hold, labour, walk_to, butcher_yield
    from .world import Stack
    name = w.fixtures.get(i)
    if name not in BATCHES or i in w.pending or i in w.firing or not w.reserve(('bench',i),c):
        w.say('Station busy')
        return
    if name=='Butcher table' and c.hand!='knife':
        w.say('Equip a knife for the butcher table.')
        return
    out,n,parts = current(w,i)
    if c.carry:
        yield from deliver(c,w)
    if c.carry:
        return
    x,y = w.xy(i)
    if not ready(w,i):
        if not w.reserve(('supply',i),c):
            return
        while not ready(w,i):
            request = source(c,w,i)
            if not request:
                missing = [ITEMS[k]['name'] for k,q in parts.items() if w.bins.get(i,{}).get(k,0)<q]
                w.say(title(name)+' waiting for '+', '.join(missing))
                return
            if not (yield from supply(c,w,i,*request)):
                return
        w.release(('supply',i),c)
    if not (yield from walk_to(c,w,stands(w,x,y,name))):
        return
    c.face_point(c.x,y+.5)
    if 'firewood' in parts and i not in w.fueled:
        c.label = 'Stoking fire'
        yield from hold(c,1.1,'bend')
        w.fx.burst(x+.65,y+.5,.5,GOLD,8,1,2,2,.55)
    c.label = name
    def beat():
        w.fx.burst(x+.5,y+.5,.4,PINE,4,1,2,2,.55)
        w.emit('slosh' if name in ('Brewery','Refinery','Apothecary') else 'rustle',x)
    yield from labour(c,task_seconds('craft'),'pull',1.0,1.0,beat)
    # Consume only at completion. A cancelled or saved job leaves its inputs intact.
    buf = w.bins[i]
    for k,q in parts.items():
        buf[k] = buf.get(k,0)-q+int(k=='firewood' and i in w.fueled)
        if not buf[k]:
            del buf[k]
    w.fueled.discard(i)
    if name in HOT:
        w.firing[i] = w.time+burn_time(w,i)
        return
    completed(w,i,n)
    if name=='Butcher table':
        meta = w.bin_meta.pop(i,{})
        butcher_yield(c,w,i,Stack('deer_carcass',1,meta),meta.get('species','deer'))
        return
    c.carry = Stack(out,n)
    w.fx.popup(x+.5,y-.5,f'+{n} {ITEMS[out]["name"]}',CREAM)
    yield from deliver(c,w)


def burn_time(w,i):
    return 24 if w.fixtures[i]=='Fireplace' and 'coal' in current(w,i)[2] else 12


def tick(w):
    for i,count in list(w.pending.items()):
        kind = current(w,i)[0]
        left = w.drop_near(kind,count,*w.xy(i))
        if left:
            w.pending[i] = left
        else:
            del w.pending[i]
    for i,finish in list(w.firing.items()):
        x,y = w.xy(i)
        if w.time>=finish:
            kind,n,_ = current(w,i)
            if kind=='power':
                w.power += n
            elif kind!='warmth':
                remaining = w.drop_near(kind,n,x,y)
                if remaining:
                    w.pending[i] = remaining
            completed(w,i,n)
            if kind!='warmth':
                w.fx.popup(x+1,y-.5,f'+{n} {product_name(kind)}',CREAM)
            del w.firing[i]
        elif w.fixtures[i]=='Fireplace':
            for c in w.colonists:
                if math.dist((c.x,c.y),(x+1,y+.5))<=4:
                    c.exertion = max(0,c.exertion-2/60)
        elif w.fixtures[i]=='Brewery':
            if int(w.time*60)%105==0:
                w.emit('slosh',x)
        elif int(w.time*60)%19==0:
            w.fx.smoke.append([x+.68,y+.5,1.25,.09,.17,1.2,1.2,155])


def draw(surf,x,y,T,name,active=False,st=None,working=False,now=0,occupant=None,direction=(0,1),turn=0,liquid=None,level=0,loaded=True):
    if name in industry.TANKS:
        return industry_art.station(surf,x+T/2,y+T,T,name,working,now,st.kind if st else None,st.count/STORES[name] if st else 0)
    if name in industry.NEW:
        return industry_art.station(surf,x+T/2,y,T,name,working or active,now,liquid,level,name in ('Apothecary','Tailoring','Machine shop'))
    if name in furniture.HINTS:
        return furniture.draw(surf,x,y,T,name,occupant,now,direction,turn)
    if width(name)==2:
        return workshop_art.draw(surf,x+T/2,y,T,name,working,active,now,loaded)
    p = Pen(surf,x,y,T/32)
    art.shadow(surf,x,y,32*p.s,7*p.s,65)
    def box(a,b,c,d,col):
        p.poly(col,(a,b),(c,b),(c,d),(a,d))
    if name=='Chopping block':
        box(-11,-11,11,-2,BROWN)
        p.oval((243,185,105),0,-12,11,4)
        p.oval(PINE,0,-12,6,2,False)
        p.line(INK,(-4,-15),(9,-28),4)
        p.line(PINE,(-4,-15),(9,-28),2)
        p.poly(METAL,(-10,-13),(-9,-21),(-3,-23),(2,-16))
    elif name=='Barrel':
        p.oval(PINE,0,-11,12,13)
        for u in (-7,0,7):
            p.line(BROWN,(u,-20),(u,-2))
        for v in (-17,-6):
            box(-11,v,11,v+3,METAL)
        p.oval(BROWN,0,-21,10,3)
        if st:
            p.oval(industry_art.JUICE.get(st.kind,CREAM),0,-21,9,2,False)
    elif name=='Sack':
        p.oval((217,174,108),0,-9,11,10)
        box(-5,-23,5,-17,(229,188,133))
        p.line(BROWN,(-6,-18),(6,-18),2)
    elif name=='Basket':
        p.oval(PINE,0,-10,9,11)
        p.oval(INK,0,-10,7,9,False)
        p.poly((221,160,73),(-14,-13),(14,-13),(10,-1),(-10,-1))
        for u in range(-9,10,4):
            p.line(BROWN,(u,-12),(u,-2))
    elif name=='Shelf':
        box(-14,-29,14,0,BROWN)
        for v in (-27,-14):
            box(-11,v,11,v+10,(83,49,35))
            box(-14,v+10,14,v+12,PINE)
    else:
        box(-14,-17,14,-1,PINE)
        if name=='Chest':
            box(-14,-21,14,-13,BROWN)
            for u in (-11,8):
                box(u,-21,u+3,-1,METAL)
            box(-3,-15,3,-9,GOLD)
        else:
            for d in (-1,1):
                p.line(BROWN,(-11,-9+d*6),(11,-9-d*6),3)
    if st and name not in ('Barrel','Chest'):
        art.draw_item(surf,st.kind,st.count,x,y-T*.38,T*.52,st.meta)

