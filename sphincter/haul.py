"""Small hand vehicles. Positions in tiles, loads in kg or litres.

A driver's load is in driver.carry. A parked cart keeps its load in cart.cargo, so it can wait where the work is
until it is worth moving (FULL), somebody needs the material, or the player sends it (cart.go).
"""
import math
from .config import SIM_DT as DT
from .tiles import ITEMS, ROCK_DROP, tree_kind, tree_logs

CAPACITY = {'Wheelbarrow':100, 'Handcart':250, 'Tanker':120}
LIQUIDS = ('water','crude_oil','milk','petrol','beer','ale','mead','vodka','acid','extract')
BULK = ('wood','stone','limestone','clay','sand','coal','lumber','firewood','charcoal','rare_mineral','uranium')
FULL = .75          # carts wait on the spot until they are this full
RADIUS = 16         # tiles around a pile or cart that count as the same place
GRACE = 30          # seconds a part-full cart still waits once nothing more is coming


class Cart:
    def __init__(self, name, x, y):
        self.name = name
        self.x, self.y = x+.5,y+.5
        self.driver = None
        self.push = name == 'Wheelbarrow'
        self.tank = name == 'Tanker'
        self.capacity = CAPACITY[name]
        self.dx,self.dy = 1,0
        self.speed = self.roll = self.pitch = self.heave = self.bounce = 0.
        self.slosh = self.wave = self.fill = self.last_speed = 0.
        self.last_tile = (x,y)
        self.fluid = 'water'
        self.cargo = None            # what a parked cart holds
        self.go = False              # the player said: take it to storage now
        self.since = 0.
        self.told = False
        self.wants = None            # (kind, spot) somebody is loading it with

    def tile(self):
        return self.last_tile

    def load(self):
        st = self.stack()
        return min(1., st.count * ITEMS[st.kind]['kg'] / self.capacity) if st else 0.

    def stack(self):
        return self.driver.carry if self.driver else self.cargo

    def room(self,kind):
        """How many more of this kind fit."""
        st = self.stack()
        if self.tank != (kind in LIQUIDS) or st and st.kind!=kind:
            return 0
        return max(0,int(self.capacity/ITEMS[kind]['kg']) - (st.count if st else 0))

    def full(self):
        st = self.stack()
        return bool(st) and (self.load()>=FULL or not self.room(st.kind))

    def pace(self,c):
        mass = self.load()
        cruise = (3.55 if self.push else 3.25) - 1.35*mass
        remaining = math.dist((c.x,c.y),(c.path[0][0]+.5,c.path[0][1]+.5))
        if len(c.path)>1:
            remaining += len(c.path)-1
        target = min(cruise, math.sqrt(12*remaining))
        self.speed += max(-7*DT,min((7-4.5*mass)*DT,target-self.speed))
        return max(.24,self.speed)

    def step(self,w):
        c = self.driver
        if not c or not c.moving:
            self.speed = max(0.,self.speed-9*DT)
        accel = (self.speed-self.last_speed)/DT
        stopping = self.last_speed >= .18 > self.speed
        self.last_speed = self.speed
        load = self.load()
        if c:
            vx,vy = c.x-self.prev_x,c.y-self.prev_y
            self.prev_x,self.prev_y = c.x,c.y
            dist = math.hypot(vx,vy)
            if dist:
                # Turn the drawbar along the shortest arc, including U-turns.
                a = math.atan2(self.dy,self.dx)
                delta = math.remainder(math.atan2(vy,vx)-a,math.tau)
                a += max(-.21,min(.21,delta))
                self.dx,self.dy = math.cos(a),math.sin(a)
            length = .84 if self.push else -1.04
            tx,ty = c.x+length*self.dx,c.y+length*self.dy
            # Fold the drawbar in tight passages.
            if not w.passable(int(tx),int(ty)):
                tx,ty = c.x+length*self.dx*.48,c.y+length*self.dy*.48
            ox,oy = self.x,self.y
            self.x += (tx-self.x)*.35
            self.y += (ty-self.y)*.35
            if w.passable(int(self.x),int(self.y)):
                self.last_tile = int(self.x),int(self.y)
            turn = int(self.roll/math.tau)
            self.roll += math.hypot(self.x-ox,self.y-oy)*5.4
            if dist and turn != int(self.roll/math.tau):
                w.emit('axle',self.x)
                if load>.45:
                    w.fx.dust(self.x,self.y+.21,1,176)
            if self.tank and stopping and self.fill>.1:
                w.emit('slosh',self.x)
            if self.tank and c.carry:
                self.fluid = c.carry.kind
        st = self.stack()
        if not st:
            self.go = self.told = False
        tip = .24*math.sin(c.anim_t*math.pi) if c and self.push and c.anim=='bend' and load else 0.
        self.pitch += (.011*accel + tip - self.pitch)*.16
        # Damped suspension and a slower liquid wave, both excited by stops.
        bump = math.sin(self.roll*1.4)*self.speed*.24
        self.bounce += (190*(1.75*load+bump-self.heave)-14*self.bounce)*DT
        self.heave += self.bounce*DT
        self.wave += (-58*self.slosh-3.9*self.wave-26*accel)*DT
        self.slosh += self.wave*DT
        self.fill += max(-.035,min(.024,load-self.fill))

    def attach(self,c):
        c.cart = self
        self.driver = c
        if self.cargo:
            c.carry,self.cargo = self.cargo,None
        self.prev_x,self.prev_y = c.x,c.y

    def park(self,time=0.):
        if self.driver:
            if self.driver.carry:
                self.cargo,self.driver.carry = self.driver.carry,None
            self.driver.cart = None
            self.since = time
        self.wants = None
        self.driver = None
        if (int(self.x),int(self.y)) != self.last_tile:
            self.x,self.y = (v+.5 for v in self.last_tile)


def fleet(w):
    x,y = w.start
    sites = [(a,b) for b in range(y+5,y+10) for a in range(x-5,x+6)
             if w.passable(a,b) and w.idx(a,b) not in w.sources]
    w.carts = []
    for n,name in enumerate(CAPACITY):
        if sites:
            site = min(sites,key=lambda p:math.dist(p,(x-4+n*3,y+6)))
            sites.remove(site)
            w.carts.append(Cart(name,*site))


def fetch(c,w,cart):
    from .jobs import walk_to, hold, deliver
    if c.cart is cart:
        return
    if cart.driver or not w.reserve(('cart',cart.name),c):
        return
    if c.cart:
        c.cart.park(w.time)
    if c.carry:
        yield from deliver(c,w)
    c.label = 'Fetching ' + cart.name
    if (yield from walk_to(c,w,[cart.tile()])):
        yield from hold(c,.25,'bend')
        cart.attach(c)
    else:
        w.mark_unreachable(('cart',cart.name))


def cartable(kind):
    return kind in LIQUIDS or kind in BULK or kind.endswith('_ore')


def idle(c,w,kind):
    """Suitable carts nobody is using, smallest first."""
    return sorted((v for v in w.carts if not v.driver and v.room(kind) and w.free(('cart',v.name),c)
                   and w.reachable_hint(('cart',v.name))), key=lambda v:v.capacity)


def near(w,i,at):
    return math.dist(w.xy(i),at) <= RADIUS


def pool(c,w,kind,at):
    """kg of this kind lying loose around a spot."""
    return sum(st.count for i,st in w.items.items() if st.kind==kind and i not in w.stockpile and near(w,i,at)
               and w.free(('item',i),c) and w.reachable_hint(('item',i)))*ITEMS[kind]['kg']


def incoming(w,kind,at):
    """kg still to come from marked rock, marked trees and shovel orders around a spot, if somebody can do them."""
    hands = {c.hand for c in w.colonists if 'Tool work' in c.enabled}
    n = 0
    def due(key,i):                     # skip what somebody just failed to reach
        return near(w,i,at) and w.unreachable.get((key,i),-99) < w.time-10
    if 'axe' in hands and kind=='wood':
        n += sum(tree_logs(tree_kind(i)[0],w.trees[i]) for i in w.chop_marks if i in w.trees and due('tree',i))
    if 'pickaxe' in hands:
        n += sum(ROCK_DROP[w.tiles[i]][1] for i in w.mine_marks
                 if ROCK_DROP.get(w.tiles[i],(None,))[0]==kind and due('tile',i))
    n += sum(min(r['left'],1000) for i,r in w.requests.items() if w.source(i)==kind and due('source',i))
    return n*ITEMS[kind]['kg']


def needed(w,kind):
    """A building or workshop is short of this and there is none lying about."""
    from .yard import BATCHES, need
    if any(st.kind==kind for st in w.items.values()):
        return False
    return (any(s.mat==kind and s.delivered<s.cost for s in w.sites.values())
            or any(need(w,i).get(kind,0)>0 for i in w.orders if w.fixtures.get(i) in BATCHES))


def best(c,w,kind,kg):
    """The largest idle cart this much material would fill to FULL, or the one that already holds some of it."""
    carts = idle(c,w,kind)
    started = [v for v in carts if v.cargo]
    if started:
        return started[-1]
    return next((v for v in reversed(carts) if kg >= FULL*v.capacity),None)


def plan(c,w):
    """The next haul for a free pair of hands. Light things are carried; heavy ones are pooled for a cart."""
    for v in w.carts:
        st = v.cargo
        if not st or v.driver or not w.free(('cart',v.name),c) or not w.reachable_hint(('cart',v.name)):
            continue
        if w.store_target(st.kind,c) is None:
            continue
        at = v.tile()
        if (v.go or v.full() or needed(w,st.kind) or
                w.time-v.since>GRACE and not pool(c,w,st.kind,at) and not incoming(w,st.kind,at)):
            return bring(c,w,v)
    loose = sorted((i for i,st in w.items.items() if i not in w.stockpile and w.free(('item',i),c)
                    and w.reachable_hint(('item',i))), key=lambda i:math.dist(w.xy(i),(c.x-.5,c.y-.5)))
    stores = {}
    from .jobs import job_haul
    for i in loose:
        kind = w.items[i].kind
        if kind not in stores:
            stores[kind] = w.store_target(kind,c) is not None
        if not stores[kind]:
            continue
        if not cartable(kind):
            return job_haul(c,w,i)
        at = w.xy(i)
        if any(v.wants and v.wants[0]==kind and math.dist(v.wants[1],at)<=RADIUS
               and w.reserved.get(('cart',v.name)) not in (None,c) for v in w.carts):
            continue                    # somebody is on the way with a cart, or loading already
        here = pool(c,w,kind,at)
        cart = best(c,w,kind,here+incoming(w,kind,at))
        if cart is None:
            return job_haul(c,w,i)      # never enough for a cart
        if cart.cargo or here >= min(c.capacity_kg(),.5*cart.capacity):
            return load(c,w,(cart,i))
    return None


def load(c,w,target):
    """Drive from pile to pile and fill the cart. It leaves when it is full enough, otherwise it waits here."""
    from .jobs import walk_to, pick_up, deliver
    cart,i = target
    if i not in w.items:
        return
    kind,at = w.items[i].kind,w.xy(i)
    cart.wants = kind,at
    yield from fetch(c,w,cart)
    if c.cart is not cart:
        return
    while not cart.go and cart.room(kind):
        piles = [j for j,st in w.items.items() if st.kind==kind and j not in w.stockpile and near(w,j,at)
                 and w.free(('item',j),c) and w.reachable_hint(('item',j))]
        if not piles:
            break
        j = min(piles,key=lambda j:math.dist(w.xy(j),(c.x-.5,c.y-.5)))
        w.reserve(('item',j),c)
        c.label = f'Loading the {cart.name.lower()}'
        if not (yield from walk_to(c,w,[w.xy(j)])):
            w.mark_unreachable(('item',j))
        elif not (yield from pick_up(c,w,j)):
            w.release(('item',j),c)
            break
        w.release(('item',j),c)
    if not c.carry:
        return
    if cart.go or cart.full() or needed(w,kind):
        cart.wants = None
        yield from deliver(c,w)
    elif not cart.told:
        cart.told = True
        w.say(f'{cart.name} is {cart.load():.0%} full and waiting for more {ITEMS[kind]["name"].lower()}. '
              'Right-click it to send it now.')


def bring(c,w,cart):
    """Take a loaded cart to storage."""
    from .jobs import deliver
    yield from fetch(c,w,cart)
    if c.cart is cart and c.carry:
        yield from deliver(c,w)
        cart.go = False


def tip(w,cart):
    """Empty a cart onto the ground where it stands."""
    if cart.driver:
        cart.driver.cancel(w)       # whatever they were doing with this load is off
    st = cart.stack()
    if not st:
        return
    st.count = w.drop_near(st.kind,st.count,*cart.tile(),st.meta)
    if st.count<=0:
        if cart.driver:
            cart.driver.carry = None
        else:
            cart.cargo = None


def drive(c,w,cart):
    yield from fetch(c,w,cart)
    if c.cart:
        c.manual = True
        c.label = cart.name + ' ready'
        w.say('Right-click ground to drive, or a pile or pit to load. T switches carts. X parks.')
        while True:
            yield

