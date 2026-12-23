"""Playable workshop floor, stocked for the first three orders."""
from . import building, yard
from .tiles import GRASS


def layout(w,cam,home=False):
    sx,sy = w.start
    x,y = sx-7,sy-11
    for a in range(-2,15):
        for b in range(-1,10):
            i = w.idx(x+a,y+b)
            w.tiles[i] = GRASS
            w.trees.pop(i,None)
            w.sources.pop(i,None)
            w.reveal_around(x+a,y+b)
    for d in list(w.deer):
        if x<=d.x<x+13 and y<=d.y<y+8:
            w.deer.remove(d)
    def tile(a,b,name,mat):
        i = w.idx(x+a,y+b)
        site = building.Site(name,mat)
        site.delivered = site.cost
        site.hits = site.work
        w.layers[site.layer][i] = site
        if name in building.BLOCKS:
            w.blocked.add(i)
        if name=='Door':
            w.openings[i] = 0
    for a in range(13):
        for b in range(8):
            if b<7:
                tile(a,b,'Roof','brick')
            if a in (0,12) or b in (0,7):
                if b==7 and a==6:
                    tile(a,b,'Door','lumber')
                elif b in (0,7) and a in (2,5,7,10):
                    tile(a,b,'Window','lumber')
                else:
                    tile(a,b,'Wall','wood')
            else:
                tile(a,b,'Floor','stone' if a>=8 and not home else 'lumber')
    for j,c in enumerate(w.colonists):
        c.x,c.y = x+2.5+j*4,y+5.5
    if home=='industry':
        for j,c in enumerate(w.colonists):
            c.x,c.y=x+2.5+3*j,y+4.5
        for a,b,name in [(1,1,'Mill'),(4,1,'Oven'),(7,1,'Brewery'),(10,1,'Iron tank'),
                         (1,3,'Workbench'),(4,3,'Apothecary'),(7,3,'Glass furnace'),(10,3,'Tailoring'),
                         (1,5,'Salvage'),(4,5,'Machine shop'),(7,5,'Refinery'),(10,5,'Petrol engine')]:
            yard.place(w,x+a,y+b,name)
        for a,b,k,n in [(3,1,'grain',24),(6,1,'firewood',20),(9,1,'honey',12),
                        (3,3,'hemp',20),(6,3,'fabric',14),(9,3,'sand',24),
                        (3,5,'copper_bar',12),(6,5,'glass',14),(9,5,'clothing',6)]:
            yard.place(w,x+a,y+b,'Shelf')
            w.put(w.idx(x+a,y+b),k,n)
        w.put(w.idx(x+10,y+1),'water',840)
        for a,b,k in [(2,6,'crude_oil'),(5,6,'petrol')]:
            yard.place(w,x+a,y+b,'Barrel')
            w.put(w.idx(x+a,y+b),k,80)
        w.formula[w.idx(x+7,y+1)] = 1
        w.formula[w.idx(x+1,y+5)] = 5
        for a,b,n in [(1,1,6),(7,1,12),(4,1,6),(10,5,120),(4,3,6),(7,3,6),(1,3,6),
                      (4,5,8),(7,5,8),(10,3,3),(1,5,3)]:
            yard.ask(w,w.idx(x+a,y+b),n)
        w.show_roofs=False
        cam.zoom=1.95
        cam.center_on(x+4.7,y+3.5)
        w.log.clear()
        w.say('I for stock. Click a workshop for recipes and local supplies.')
        return
    if home=='fire':
        for a,b,name in [(2,1,'Kitchen'),(5,1,'Smithy'),(9,1,'Generator'),
                         (2,4,'Fireplace'),(5,4,'Sawbench'),(9,4,'Chopping block')]:
            yard.place(w,x+a,y+b,name)
        for a,b,kind in [(1,2,'corn'),(4,2,'iron_bar'),(7,2,'firewood'),(11,2,'firewood'),
                         (1,5,'firewood'),(4,5,'wood')]:
            yard.place(w,x+a,y+b,'Shelf')
            w.put(w.idx(x+a,y+b),kind,16)
        for a,b,n in [(2,1,4),(5,1,2),(9,1,20),(2,4,2),(5,4,40)]:
            w.orders[w.idx(x+a,y+b)] = n
        w.show_roofs = False
        cam.zoom = 2.12
        cam.center_on(x+6.5,y+4)
        w.log.clear()
        w.say('Click a workshop to set its production target. Right-click with a worker for one batch.')
        return
    if home:
        w.colonists[2].x = x+8.5
        for b in range(1,7):
            tile(7,b,'Door' if b==4 else 'Wall','wood')
        for a,b,name in [(3,3,'Table'),(2,3,'Chair'),(5,3,'Chair'),(3,2,'Chair'),
                         (4,4,'Chair'),(1,1,'Shelf'),(5,1,'Basket'),(1,6,'Chest'),
                         (9,1,'Bed'),(9,3,'Bed'),(9,5,'Bed'),(11,1,'Chest'),(11,5,'Chest')]:
            yard.place(w,x+a,y+b,name)
        w.put(w.idx(x+1,y+1),'corn',12)
        w.put(w.idx(x+5,y+1),'potato',8)
        for c,a,b in zip(w.colonists,(2,5,9),(3,3,3)):
            yard.use(w,c,w.idx(x+a,y+b))
        w.log.clear()
        w.say('Select a colonist and right-click a chair, table or bed. Y toggles the roof.')
        w.show_roofs = False
        cam.zoom = 2.12
        cam.center_on(x+6.5,y+4)
        return
    for a,b,name in [(2,1,'Sawbench'),(5,1,'Loom'),(9,1,'Smelter'),
                     (2,4,'Chopping block'),(4,4,'Stonecutter'),(8,4,'Brick kiln'),(10,4,'Kiln')]:
        yard.place(w,x+a,y+b,name)
    for a,b,kind,n in [(1,2,'wood',18),(7,2,'cotton',24),(11,2,'iron_ore',16),
                       (1,5,'stone',12),(11,5,'clay',18)]:
        yard.place(w,x+a,y+b,'Shelf')
        w.put(w.idx(x+a,y+b),kind,n)
    for a in (3,9):
        yard.place(w,x+a,y+6,'Chest')
    for c,a in zip(w.colonists,(2,5,9)):
        yard.use(w,c,w.idx(x+a,y+1))
    w.log.clear()
    w.say('Workshop tour   /   Y toggles the roof. Select crew and right-click a bench for another batch.')
    w.show_roofs = False
    cam.zoom = 2.12
    cam.center_on(x+6.5,y+4)

