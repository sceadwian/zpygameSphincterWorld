"""Construction orders live on three independent layers. Only finished barriers block movement."""
from dataclasses import dataclass
import math

from .config import HAMMER_TIME, task_seconds
from .tiles import ITEMS, ROOFED

OPTIONS = {
    'Wall': {'wood':2,'lumber':3,'stone':2,'limestone':2,'brick':3},
    'Door': {'wood':2,'lumber':2},
    'Window': {'lumber':2,'wood':2},
    'Floor': {'lumber':1,'stone':1,'limestone':1,'brick':1},
    'Roof': {'wood':1,'lumber':1,'brick':2},
    'Fence': {'wood':1,'lumber':1,'stone':1},
    'Gate': {'wood':2,'lumber':2},
    'Road': {'dirt':0,'sand':1,'stone':1,'brick':1},
    'Remove': {'top':0},
}
BLOCKS = ('Wall','Window','Fence')
LABELS = {'wood':'Logs','dirt':'Dirt','top':'Top layer'}
BONUS = {'dirt':1.12,'sand':1.2,'stone':1.35,'brick':1.4}


@dataclass
class Site:
    kind: str
    mat: str
    delivered: int = 0
    hits: int = 0
    status: str = 'Planned'

    @property
    def cost(self):
        return OPTIONS[self.kind][self.mat]

    @property
    def work(self):
        """Hammer blows to finish it."""
        return max(1,round(task_seconds('build' if self.heavy else 'lay')/HAMMER_TIME))

    @property
    def heavy(self):
        return self.kind in ('Wall','Door','Window','Gate')

    @property
    def layer(self):
        return 2 if self.kind=='Roof' else 0 if self.kind in ('Floor','Road') else 1

    @property
    def material(self):
        return LABELS.get(self.mat,self.mat.title())


def init(w):
    w.sites = {}
    w.layers = [{},{},{}]
    w.blocked = set()
    w.roads = {}
    w.openings = {}
    w.architect = False
    w.design = Site('Wall','wood')
    w.show_roofs = True


def starter(w):
    slots = iter(sorted(w.stockpile-set(w.items)))
    for kind,n in [('wood',38),('lumber',40),('stone',20),('brick',36),('sand',15),('firewood',12)]:
        i = next(slots,None)
        if i is not None:
            w.put(i,kind,n)


def footprint(w,a,b):
    x,y = a
    u,v = b
    kind = w.design.kind
    if kind in ('Door','Gate','Window'):
        u,v = x,y
    elif kind in ('Wall','Fence','Road'):
        if abs(u-x)>=abs(v-y):
            v = y
        else:
            u = x
    for ty in range(max(0,min(y,v)),min(w.h,max(y,v)+1)):
        for tx in range(max(0,min(x,u)),min(w.w,max(x,u)+1)):
            yield w.idx(tx,ty)


def allowed(w,i,s):
    if s.kind=='Remove':
        return any((l,i) in w.sites or i in w.layers[l] for l in range(3))
    old = w.sites.get((s.layer,i))
    if old and old.kind in ('Wall','Fence') and s.kind in ('Door','Window','Gate'):
        return True
    if old or i in w.layers[s.layer]:
        return False
    if s.layer==2:
        return (w.passable(*w.xy(i)) or i in w.blocked or i in w.benches) and w.tiles[i] not in ROOFED and i not in w.sources
    if not w.passable(*w.xy(i)) or i in w.sources or i in w.fields or i in w.crops:
        return False
    if s.layer==1 and (i in w.stockpile or i in w.items or i in w.fixtures or
                       any(d.tile()==w.xy(i) for d in w.dummies)):
        return False
    return True


def remove(w,i,plans_only=False):
    for l in (2,1,0):
        key = l,i
        site = w.sites.pop(key,None)
        if not site and not plans_only:
            site = w.layers[l].pop(i,None)
            if site and l==1:
                w.blocked.discard(i)
                w.openings.pop(i,None)
                for j in list(w.layers[2]):
                    if math.dist(w.xy(i),w.xy(j))<=4.3 and not supported(w,j):
                        roof = w.layers[2].pop(j)
                        w.drop_near(roof.mat,roof.delivered,*w.xy(j))
            if site and l==0:
                w.roads.pop(i,None)
        if site:
            if site.delivered:
                w.drop_near(site.mat,site.delivered,*w.xy(i))
            return True
    return False


def plan(w,a,b):
    s = w.design
    n = 0
    for i in footprint(w,a,b):
        if allowed(w,i,s):
            if s.kind=='Remove':
                remove(w,i)
            else:
                old = w.sites.pop((s.layer,i),None)
                w.sites[s.layer,i] = Site(s.kind,s.mat)
                if old and old.delivered:
                    w.drop_near(old.mat,old.delivered,*w.xy(i))
                w.unreachable.pop(('build',i),None)
            n += 1
    w.say(f'{n} tiles removed' if s.kind=='Remove' else
          f'{n} {s.kind.lower()} tiles planned / {n*s.cost} {s.material.lower()}' if n else 'No clear tiles here')
    return n


def supported(w,i):
    # A short roof span can overhang a wall or a natural rock face.
    x,y = w.xy(i)
    for a in range(max(0,x-3),min(w.w,x+4)):
        for b in range(max(0,y-3),min(w.h,y+4)):
            j = w.idx(a,b)
            if w.is_rock(a,b) or (j in w.layers[1] and w.layers[1][j].kind in ('Wall','Window','Door')):
                return True
    return False


def choose(c,w):
    best = None
    score = float('inf')
    materials = {st.kind for i,st in w.items.items() if w.free(('item',i),c) and w.reachable_hint(('item',i))}
    for (l,i),site in w.sites.items():
        if not w.free(('build',i),c) or not w.reachable_hint(('build',i)):
            continue
        if site.delivered < site.cost and site.mat not in materials:
            site.status = 'Waiting for ' + site.material
            continue
        if l==2 and not supported(w,i):
            site.status = 'Needs wall within 3 tiles'
            continue
        if l==1 and (0,i) in w.sites:
            continue
        distance = math.dist(c.tile(),w.xy(i)) + l*4
        if distance < score:
            best,score = (l,i),distance
    return best


def build(c,w,key):
    from .jobs import walk_to, hold, pick_up, rest
    l,i = key
    s = w.sites.get(key)
    if not s or not w.reserve(('build',i),c):
        return
    x,y = w.xy(i)
    def wait(reason):
        s.status = reason
        w.mark_unreachable(('build',i),2)

    while s.delivered<s.cost:
        src = w.nearest_item(c,s.mat)
        if src is None or not w.reserve(('item',src),c):
            return wait('Waiting for '+s.material)
        s.status = c.label = 'Fetching '+s.material.lower()
        if not (yield from walk_to(c,w,[w.xy(src)])):
            w.mark_unreachable(('item',src))
            return wait('Cannot reach supplies')
        if w.sites.get(key) is not s or src not in w.items or w.items[src].kind!=s.mat:
            return
        if not (yield from pick_up(c,w,src,s.cost-s.delivered)):
            return
        w.release(('item',src),c)
        if c.carry.kind!=s.mat or w.sites.get(key) is not s:
            return
        s.status = c.label = 'Delivering '+s.material.lower()
        if not (yield from walk_to(c,w,w.stand_tiles(x,y))):
            return wait('No access')
        yield from hold(c,.25,'bend')
        if w.sites.get(key) is not s:
            return
        s.delivered += c.carry.count
        c.carry = None
        w.emit('drop',x)
    if not (yield from walk_to(c,w,w.stand_tiles(x,y))):
        return wait('No access')
    c.face_point(x+.5,y+.5)
    s.status = c.label = 'Building '+s.kind.lower()
    while s.hits<s.work:
        if w.sites.get(key) is not s:
            return
        if c.exertion>=c.stamina_limit():
            yield from rest(c,w)
            continue
        c.tool = 'hammer'
        c.face_point(x+.5,y+.5)
        blow = HAMMER_TIME/c.skill_speed('building')
        yield from hold(c,blow,'swing')
        if w.sites.get(key) is not s:
            return
        s.hits += 1
        c.exertion += blow*.5            # a hammer is light: half as tiring as a pickaxe
        c.gain('building',(.24 if s.heavy else .12)/s.work)
        w.emit('axle',x)
        w.fx.burst(x+.5,y+.6,.35,(205,160,96),5,1.7,1.9,2,.45)
    if w.sites.get(key) is not s:
        return
    if l==2 and not supported(w,i):
        return wait('Needs wall support')
    if s.kind in BLOCKS:
        if (i in w.items or any(o.tile()==(x,y) for o in w.colonists+w.deer+w.dummies)
                or any(v.tile()==(x,y) and not v.driver for v in w.carts)):
            return wait('Clear tile to finish')
        w.blocked.add(i)
    if s.kind in ('Door','Gate'):
        w.openings[i] = 0.
    if s.kind=='Road':
        w.roads[i] = BONUS[s.mat]
    w.layers[l][i] = w.sites.pop(key)
    w.fx.dust(x+.5,y+.6,3,185)


def tick(w):
    for i,value in w.openings.items():
        x,y = w.xy(i)
        nearby = any(abs(c.x-x-.5)<.97 and abs(c.y-y-.5)<.97
                     for c in w.colonists+w.carts)
        w.openings[i] = min(1.,value+.12) if nearby else max(0.,value-.07)

