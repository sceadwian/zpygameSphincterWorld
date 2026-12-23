"""Tile kinds and item kinds."""

GRASS, SOIL, FLOOR, CAVE, WATER, STONE, LIMESTONE, IRON, COAL, COPPER = range(10)

GOLD, SILVER, RARE, URANIUM = range(10, 14)
# item, vein colour, work per tile
MINERALS = {GOLD: ('gold_ore', (245,177,32), 145), SILVER: ('silver_ore', (185,213,238), 135),
            RARE: ('rare_mineral', (183,92,230), 165), URANIUM: ('uranium', (148,229,47), 160)}
ROCKS = frozenset((STONE, LIMESTONE, IRON, COAL, COPPER, *MINERALS))
ROOFED = frozenset((FLOOR, CAVE))          # dug rooms and caves keep a natural rock roof

TILE_NAMES = {
    GRASS: 'Grass', SOIL: 'Fertile soil', FLOOR: 'Dug floor (rock roof)', CAVE: 'Cave floor (rock roof)',
    WATER: 'Lake', STONE: 'Stone', LIMESTONE: 'Limestone', IRON: 'Iron ore seam', COAL: 'Coal seam',
    COPPER: 'Copper ore seam',
}

# Work units to dig a tile out; a fresh colonist does about 15 a second with a stone pickaxe.
ROCK_WORK = {STONE: 100, LIMESTONE: 80, IRON: 135, COAL: 110, COPPER: 135}
# What a dug-out tile leaves behind: (item kind, count).
ROCK_DROP = {STONE: ('stone', 2), LIMESTONE: ('limestone', 2), IRON: ('iron_ore', 3), COAL: ('coal', 5),
             COPPER: ('copper_ore', 3)}

# kg per unit and how many fit in one tile's stack.
ITEMS = {
    'stone': {'name': 'Stone', 'kg': 14, 'stack': 20},
    'limestone': {'name': 'Limestone', 'kg': 12, 'stack': 20},
    'iron_ore': {'name': 'Iron ore', 'kg': 6, 'stack': 30},
    'coal': {'name': 'Coal', 'kg': 3, 'stack': 50},
    'copper_ore': {'name': 'Copper ore', 'kg': 6, 'stack': 30},
    'corn': {'name': 'Corn', 'kg': 0.6, 'stack': 80},
    'corn_seed': {'name': 'Corn seed', 'kg': 0.05, 'stack': 100},
    'deer_carcass': {'name': 'Deer carcass', 'kg': 55, 'stack': 1},
    'wood': {'name': 'Logs', 'kg': 10, 'stack': 40},
    'meat': {'name': 'Meat', 'kg': 0.5, 'stack': 60},
    'leather': {'name': 'Leather', 'kg': 1.0, 'stack': 30},
    'pickaxe': {'name': 'Pickaxe', 'kg': 3, 'stack': 1},
    'axe': {'name': 'Axe', 'kg': 2.5, 'stack': 1},
    'rifle': {'name': 'Rifle', 'kg': 4, 'stack': 1},
    'knife': {'name': 'Knife', 'kg': 0.4, 'stack': 1},
    'hoe': {'name': 'Hoe', 'kg': 2, 'stack': 1},
    'sledgehammer': {'name': 'Sledgehammer', 'kg': 7, 'stack': 1},
}
# Things a colonist can hold in the main hand, and the work each one unlocks.
TOOLS = ('pickaxe', 'axe', 'hoe', 'rifle', 'knife', 'sledgehammer')
TOOL_WORK = {'pickaxe': 'mines marked rock', 'axe': 'chops trees, hacks dummies; deer on order', 'hoe': 'tills planned fields',
             'rifle': 'shoots marked deer', 'knife': 'butchers, stalks marked deer and dummies',
             'sledgehammer': 'smashes marked deer and dummies'}


for item,kg in {'lumber':3,'firewood':1,'charcoal':1,'milk':1,'eggs':.1,'feathers':.05,'tusks':2}.items():
    ITEMS[item] = dict(name=item.capitalize(),kg=kg,stack=60)
for product,weight in [('iron_bar',4),('stone_block',6),('fabric',1)]:
    ITEMS[product] = dict(name=product.replace('_',' ').capitalize(),kg=weight,stack=40)
ITEMS['meal'] = dict(name='Cooked meal',kg=1,stack=30)
ITEMS['brick'] = dict(name='Brick', kg=3, stack=60)
CROPS = {'corn': 'corn', 'potato': 'potato', 'wheat': 'grain', 'cotton': 'cotton', 'cannabis': 'smoke'}
SOURCES = {'water': ('Fresh water', 'bucket'), 'clay': ('Clay pit', 'shovel'),
           'sand': ('Sand pit', 'shovel'), 'crude_oil': ('Oil seep', 'bucket'),
           'honey': ('Beehive', None), 'rubber': ('Rubber tree', None)}
TOOLS += ('bucket', 'shovel')
TOOL_WORK.update(bucket='water and crude oil', shovel='clay and sand pits')
for tile, (item, color, work) in MINERALS.items():
    TILE_NAMES[tile] = item.replace('_', ' ').capitalize() + (' (hazardous)' if tile == URANIUM else ' vein')
    ROCK_WORK[tile] = work
    ROCK_DROP[tile] = (item, 2)
    ITEMS[item] = dict(name=item.replace('_', ' ').capitalize(), kg=5, stack=30)
for item in (*SOURCES, 'wool', 'fat', 'bones', 'potato', 'grain', 'cotton', 'smoke', 'hemp'):
    ITEMS[item] = dict(name=item.replace('_', ' ').capitalize(), kg=1, stack=60)
ITEMS['water']['name'] = 'Fresh water'
for item in ('clay', 'sand'):
    ITEMS[item].update(kg=8, stack=30)         # a heavy shovelful each, so a pit is worth a cart
for crop in CROPS:
    ITEMS[crop + '_seed'] = dict(name=crop.capitalize() + ' seed', kg=.05, stack=100)
for tool in ('bucket', 'shovel'):
    ITEMS[tool] = dict(name=tool.capitalize(), kg=2, stack=1)


from .industry import GOODS
ITEMS.update({k:dict(name=v,kg=1,stack=40) for k,v in GOODS.items()})
ITEMS['smoke']['name'] = 'Weed'


def tree_kind(i):
    """Which tree stands on tile i, and which drawing of it: ('evergreen'|'gnarled'|'bare', variant 0-5)."""
    h = (i * 2654435761) & 0xffffffff
    r = h % 100
    kind = 'evergreen' if r < 60 else ('gnarled' if r < 91 else 'bare')
    return kind, (h >> 8) % 6


TREE_WORK = 70          # chopping work for a size-1.0 tree (a rock is 80-135)
TREE_FALL = 1.1         # seconds a felled tree takes to hit the ground


def tree_logs(kind, size):
    return max(1, round((1 if kind == 'bare' else 3) * size + (1 if kind == 'evergreen' else 0)))
