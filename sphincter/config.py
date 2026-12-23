"""Shared numbers for the Sphincter World mechanics test ground (0.02).

The test ground is a full-size map for looking at the character model and the first mechanics: walking,
picking up and carrying, mining, sowing and harvesting corn, and hunting a deer with a rifle. Times are
shortened so a whole corn crop grows in about a minute at 1x.
"""

TILE = 32                  # pixels per tile at zoom 1 (all art is drawn for 32 and scaled)
MAP_W, MAP_H = 250, 250    # full game map size (v0.2; v0.1 used 64 x 44)
SIM_DT = 1 / 60            # one simulation step, in seconds
SPEEDS = (1, 3, 6)         # game speed choices
WINDOW = (1280, 720)       # starting window size (resizable)
ZOOM_MIN, ZOOM_MAX = 0.3, 3.0
ZOOM_START = 1.0

# Crew and work
CREW_SIZE = 3
CREW_SPECIES = ('human', 'mossfolk', 'dwarf', 'elf')   # humanoid roster rows the body art can draw
WALK_SPEED = 3.8           # tiles per second, unloaded (v0.1: 3.0)
SWING_TIME = 1.0           # one pickaxe, axe or hoe swing, seconds
HAMMER_TIME = 0.8          # one hammer blow while building

# How long work takes at 1x, in seconds, for a beginner. Skill makes it up to twice as fast.
# To slow down or speed up all work at once, change WORK_PACE (2.0 = twice as long).
WORK_PACE = 1.0
TASK_SECONDS = {
    'mine': 28,            # one tile of plain stone (ore takes about a third longer, limestone less)
    'chop': 24,            # a size-1.0 tree
    'till': 6,             # one field tile
    'sow': 5,
    'harvest': 6,
    'butcher': 22,         # one animal
    'gather': 5,           # a bucket of water or oil, a shovel load, honey, rubber
    'build': 8,            # a wall, door, window or gate, once the material is there
    'lay': 3.2,            # a floor, roof, road or fence tile
    'craft': 10,           # one batch at a workshop (a fire burns 12 s more by itself)
}

# Hard work builds the body. Each number is how much of the effort earns +1 point (the first points come
# fastest; every 10 points gained halves the pace, so natural talent still shows).
TRAINING = {
    'stamina': 90,         # seconds of swinging (training counts more when already tired)
    'strength': 120,       # seconds of swinging a heavy tool, or of moving a full load
    'recovery': 2,         # times worked to exhaustion and fully recharged
}


def task_seconds(task):
    return TASK_SECONDS[task] * WORK_PACE

CORN_GROW_SECONDS = 70     # sown to ripe at 1x (test-ground speed; the real game will use days)
STUBBLE_SECONDS = 20       # harvested stalks stay before the soil is ready again

# Rifle
RIFLE_RANGE = 13.0         # tiles
SHOOT_RING = (5.0, 8.5)    # the hunter walks to a spot this far from the deer
BULLET_SPEED = 90.0        # tiles per second (drawn, not simulated physics)

# Bodies are drawn at this scale (people about one tile tall, hats aside); deer follow along.
BODY_SCALE = 0.85
DEER_SCALE = 0.85

# Cut-out body geometry shared by the art and the rifle (base units at 32 px per tile, feet at 0, up is
# negative): a big round head sitting straight on a short block body.
SHOULDER_Y = -15
HEAD_Y = -27               # head centre
HEAD_RX, HEAD_RY = 11, 9.5
MUZZLE_LEN = 22            # shoulder to muzzle along the aim line
