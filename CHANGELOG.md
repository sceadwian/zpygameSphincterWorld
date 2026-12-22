# Changelog

## v0.5.2 — 2026-12-16 — Worn out: wiping sweat, recharging, and growing stronger

- **Exhaustion.** Stamina drains while swinging a tool. Beads of sweat show when less than 30% is left. At
  zero the colonist stops, leans on the tool and pants, then wipes the sweat off their brow and flicks it
  away, again and again until the stamina is back. A blue bar over their head shows it refilling. Then they
  go straight back to the same job.
- **How long they last and how long they rest** now come from two roster ratings:
  - `stamina`: works about 31 to 119 seconds before wearing out (as in v0.5.1);
  - `recovery` (new here): recharges in about 6 to 19 seconds.
  - Walking and lighter work also give a little stamina back.
- **Hard work builds the body:**
  - swinging tools raises **stamina**, faster when already tired;
  - heavy tools and heavy loads raise **strength** (lifts more, hits harder);
  - working to exhaustion and recharging raises **recovery**.
  - A gained point pops up over the colonist and in the log. The first points come quickest; every 10 points
    gained halves the pace, and 99 is the ceiling. The roster file is never changed.
- **Colonist panel**: a recovery row, "works N s" and "rests N s", a "stamina left" bar, and trained points
  shown in green with the gain, such as "62 (+6)".
- The pace is set by `TRAINING` in `sphincter/config.py`.
- Measured on the v0.5.1 job list (five seeds): hands-on work 80%, recharging 5%, idle 1%.
- `check_mechanics.py` gained an exhaustion step. All OK on seeds 1, 2, 3, 5, 7 and 12.
- `ROADMAP.md`: v0.12 is now about skill development and specialists.

**Files**: changed `CHANGELOG.md`, `ROADMAP.md`, `check_mechanics.py`, `sphincter/__init__.py`, `config.py`,
`roster.py`, `colonist.py`, `jobs.py`, `people.py`, `ui.py`.

## v0.5.1 — 2026-12-16 — Work takes longer, so people idle less

You asked for longer tasks so colonists spend less time idling.
- **Hands-on work takes about 2 to 4 times as long.** Seconds at 1x for a beginner, before and now:

  | Task | Before | Now |
  |---|---|---|
  | Dig a stone tile | 9 | 28 |
  | Chop a medium tree | 7 | 24 |
  | Till a field tile | 1.6 | 6 |
  | Sow a tile | 1.8 | 5 |
  | Harvest a tile | 2.5 | 6 |
  | Butcher a deer | 7.5 | 22 |

- **All of these numbers sit in one table**, `TASK_SECONDS` in `sphincter/config.py`. `WORK_PACE` next to it
  slows or speeds up all work at once.
- **Swings are a little slower** (1.0 s instead of 0.8 s), so tools look heavier. Sowing, picking and
  butchering repeat their motion at a natural speed instead of stretching it.
- **Skill** makes a task up to twice as fast. Each finished task teaches about as much as before, so levelling
  takes longer because the tasks do.
- **Fewer breathers**: people swing about 60% longer before they sit down to rest.
- Walking, lifting, hunting and fighting are unchanged.
- **Measured** on the same job list (12 rocks, 8 trees, a 20-tile field, three people, 5 minutes, five
  seeds): idle time fell from 21% to 1%, and hands-on work rose from 37% to 83%. People still idle when
  nothing is marked or nobody holds the right tool.
- `check_mechanics.py`: longer time limits, and the harvest step now counts stored corn instead of waiting for
  an empty field, because farmers replant while they pick. All OK on seeds 1, 2, 3, 5, 7 and 12.
- `ROADMAP.md` was rewritten the same day: feel first, then building, with religion and politics before
  personality.

**Files**: changed `CHANGELOG.md`, `ROADMAP.md`, `check_mechanics.py`, `sphincter/__init__.py`, `config.py`,
`colonist.py`, `jobs.py`, `ui.py`.

## v0.5.0 — 2026-12-13 — Weight of a hit: heavy weapons, gore and a training dummy

- **Weapons have weight.** A new table in `sphincter/combat.py` gives each weapon its feel in numbers:
  weight, reach, wind-up / strike / recover times, damage and kind (cut, blunt, pierce), knockback, stun,
  hit-stop, bleeding and stamina cost. A new weapon is one more row.
  - **Knife** (light): a quick dash-and-stab, little push, makes things bleed.
  - **Axe** (medium): a real wind-up, a hard chop, a short stagger after. It still chops trees by itself;
    it goes after deer only when you right-click one.
  - **Sledgehammer** (heavy, new, on the stockpile): a slow trembling wind-up over the head, a whip down
    into the ground, and it stays stuck there a moment before being hauled back up. Hits send things
    flying and leave them seeing stars. Costs stamina. Its big wind-up is easy for a deer to spot.
- **How a hit feels:**
  - **Hit-stop**: both bodies freeze for a split second at the moment of contact (longer for heavier
    weapons and for kills). The rest of the world keeps moving.
  - **Knockback, tumbling and squash**: heavy hits lift the target off the ground. It spins, lands, bounces
    with a thud and dust, slides to a stop, and slams to a halt against rock or trees.
  - **Stun**: blunt hits leave the target dazed, with spiral eyes and little stars circling its head.
  - **Camera punch**: the view jumps in a touch toward a heavy hit. **Screen shake** is a separate setting,
    **off to start** (K or the Shake button).
- **Derpy gore** (G or the Gore button: full / cartoon / off):
  - Blood sprays the way the blow went, then lies as flat splats and a spreading pool on a kill.
  - Meaty chunks, bone chips and teeth bounce and settle (full only). Huge kills pop the eyes out, and a
    stag can lose an antler tine.
  - Comic impact words with a burst star: SHNK!, THWACK!, BONK!, KRUNCH!, SPLAT!!, SPLORCH!
  - Faces: squeezed-shut eyes when hit, X eyes and a tongue out when dead. A deer knocked over lands
    **legs-up** and stays that way as a carcass.
  - Blood **stains the attacker's shirt** and fades slowly (washing comes later).
- **Training dummy**: a stuffed burlap colonist on a post, with a stitched mouth and a patch, filled with
  straw and, for science, ketchup. One stands by the stockpile. B or the +Dummy button puts another at the
  mouse or the middle of the view.
  - Mark it with 6 (Hunt), or right-click it with a colonist holding a knife, axe or sledgehammer.
    Melee holders with Tool work on beat a marked dummy by themselves.
  - It gets knocked away, hops back to its spot, flops over when "killed", lies there with X eyes for
    6 seconds, then springs back up (BOING!).
- **Sounds**: stab, thwack, bonk, splat, whoosh (heavy wind-up), boing and a landing thud. Like every
  sound here, the deep lows are cut.
- The rifle's hits now go through the same system (a small push, a short freeze, blood).
- Clicks now use the position of the click itself, not where the mouse was at the start of the frame.
- The toolbar is a little tighter so it fits beside the clock at 1280 px.
- **Measured** (20 hunts each, seed sweep): knife about 55% kills, sledgehammer about 55% (it lands harder
  but is spotted more often); knife hunts are unchanged.
- `check_mechanics.py` gained a hit-weight step: the sledgehammer on the dummy must show hit-stop, lift
  and spin, comic words, a stained shirt, and the dummy back up at home. All OK on seeds 1, 2, 3, 5, 7, 12.

**Files**: new `sphincter/combat.py`, `sphincter/dummy.py`; changed `CHANGELOG.md`, `ROADMAP.md`,
`check_mechanics.py`, `sphincter/__init__.py`, `art.py`, `audio.py`, `colonist.py`, `deer.py`,
`effects.py`, `game.py`, `jobs.py`, `people.py`, `render.py`, `scenario.py`, `tiles.py`, `ui.py`, `world.py`.

## v0.4.0 — 2026-12-13 — Tools in hand, chopping, hoe, knife, trees and outfits

- **Tools are items.** Everyone starts empty-handed. One pickaxe, axe, hoe, rifle and knife lie on the
  stockpile (now 5x3). Select a colonist and pick a tool under **Main hand** in their panel: they walk over,
  pick it up, and leave their old tool in its place. **Empty** puts the tool back. You can also right-click a
  tool lying on the ground. A tool not in use is carried on the back (rifle, pickaxe, axe, hoe) or on the
  belt (knife).
- **What each tool does**: pickaxe mines, axe chops, hoe tills, rifle shoots, knife butchers or stalks.
  Without the right tool a colonist says so instead of working. The work switches are now **Tool work**,
  **Farm** and **Haul**.
- **Chopping** (tool 3): drag over trees to mark them (an axe sign). A tree shakes as it is hit, creaks, and
  falls away from the chopper. It drops wood logs and leaves a stump. Chopping has its own skill.
- **Hoe farming**: a corn field can now be planned on grass or brown soil (tool 4). Someone holding the hoe
  tills each tile; farmers then bring seed from the sack and sow. Planned tiles show a dashed outline
  until tilled. Brown soil still grows corn faster (grass grows at 75%).
- **Knife**:
  - **Butchering**: a knife-holder kneels at a carcass, on the stockpile or where it fell, and cuts it
    into about 17 meat and 3 leather.
  - **Knife hunting**: a knife-holder can hunt a marked deer. They walk up, creep the last 8 tiles, then
    lunge and stab. A deer with its head down grazing is easier to catch; one with its head up spots you
    sooner. A wounded deer is slow enough to run down.
  - It's a try: about half of knife hunts succeed (14 of 30 measured), with up to two lunges. A hunter
    who gives up clears the mark; mark the deer again to retry.
- **Pickaxe has a curved head** now (in the hands, on the back and on the ground).
- **New trees** in a dark, inked storybook style (our own drawings):
  - tall, crooked evergreens with drooping, spiky tiers;
  - gnarled leafy trees in olive, rust or sage;
  - bare, curly dead snags.
- **Outfits**: colonists now get one of shirt, overalls, vest, jacket, apron, tunic, coat or stripes, with
  a second cloth colour, and some wear glasses.
- New items: wood, meat, leather, hoe, plus all tools drawn on the ground. New sounds: chop, creak,
  timber.
- Fixed: a hunter who could not reach a deer, or gave up, used to re-take the same marked deer forever.
  Unreachable deer are now set aside for a few seconds, and giving up clears the mark.
- `ROADMAP.md`: the suggested build order for the rest of the game.
- Checked: `check_mechanics.py` gives ALL OK on seeds 1, 2, 3, 5, 7 and 12. It now also covers taking
  tools, chopping, tilling, butchering and a knife hunt.

**Files**: new `ROADMAP.md`; changed `CHANGELOG.md`, `check_mechanics.py`, `sphincter/__init__.py`,
`config.py`, `tiles.py`, `mapgen.py`, `world.py`, `colonist.py`, `jobs.py`, `deer.py`, `scenario.py`,
`art.py`, `people.py`, `render.py`, `audio.py`, `game.py`, `ui.py`.

## v0.3.0 — 2026-12-13 — Cut-out characters

You asked for something between style B (chunky) and D (pixel art), with a flat cut-out cartoon feel.
The design is our own: no characters or look copied from a show.
- **New colonist art** (`sphincter/people.py`, replaces the old body drawing in `art.py`):
  - A big round head straight on a short block body, with mitten hands, little shoes and flat colours
    with dark outlines.
  - Two big oval eyes that touch, with pupils that look where the colonist faces or aims.
  - Walking is a bouncy shuffle instead of swinging legs.
  - All the old poses are kept: pickaxe swing, bend, kneel to sow, pull corn, sit and catch breath,
    carry at the chest, deer over the shoulders, and ready/aim/recoil/bolt with the rifle.
- **Faces**: colonists blink. They squint one eye while aiming, set their brows while mining, aiming or
  pulling, and open their mouth on the pickaxe strike. Heavy loads give a wobbly strained mouth. A
  resting colonist has droopy eyes and sweat drops.
- **Each colonist looks different**, picked from their roster id: short or spiky hair, long hair, a cap
  with a brim, a beanie with a folded band, a hood, or bald. Hat colour, shoes, gloves or bare hands, and
  sometimes a scarf. Dwarves always have a beard (others sometimes do), elves have pointed ears, mossfolk
  have green skin and leaf sprouts.
- **Pixel look** (on by default; V key or the Pixels button turns it off): when zoomed in to 1.5 or more,
  people and deer are drawn at about 24 art pixels per tile and scaled up into crisp square pixels. Further
  out the plain drawing is already that size, so the two look the same.
- Bodies are now drawn at 0.85 scale, so people are about one tile tall, hats aside. Shoulder and muzzle
  positions follow the new body, so shots still leave the rifle tip.
- Outlines thin out when a body is drawn small, so faces stay readable when zoomed out.

Checked: `check_mechanics.py` gives ALL OK on seeds 1, 2, 3, 5, 7 and 12. A scripted 2,400-frame run of the
real window loop (tools, drags, orders, speed, sound, pixel switch, help) had no errors.

**Files**: new `sphincter/people.py`; changed `CHANGELOG.md`, `sphincter/__init__.py`, `config.py`,
`art.py`, `colonist.py`, `render.py`, `game.py`, `ui.py`.

## v0.2.0 — 2026-12-13 — Full-size map, smaller and faster people

Changes from your first playtest: the map was too small, you wanted to zoom further out, the people should
be smaller, and they should walk a little faster.
- **Map is now 250 × 250**, the full game size from the README. Mountains cover about 47% of it and hold
  ore seams and 14 caves. The open ground has woodland patches, 10 lakes and 11 soil patches. A coal, iron
  and copper seam is always on the mountain face near the start, and some map edge can always be reached
  on foot.
- **Deer**: one herd on each of up to six meadows, 25–80 tiles from the start. N brings a new herd to the
  meadow nearest the middle of the screen.
- **Zoom**: you can zoom out to 0.3 (was 0.5); the game starts at 1.0 (was 1.25). Names over heads hide
  when you are zoomed far out.
- **People are 78% of their old size** (about one tile tall) and deer are 85%. The rifle muzzle and aim
  line scale with them.
- **Faster**: people walk 3.8 tiles/s (was 3.0). Deer graze at 1.2 (was 1.0), flee at 6.5 (was 5.5) and
  run 3.0 when wounded (was 2.4), so a hunter can still catch a wounded deer.
- **Drawing speed**: terrain is cached in chunks and trees are cached sprites, so a frame takes about
  3–4 ms at any zoom.
- Not changed yet: what the characters look like. Style options are being compared first.

Checked: `check_mechanics.py` gives ALL OK on seeds 1, 2, 3, 5, 7 and 12 on the big map.

**Files changed**: `CHANGELOG.md`, `check_mechanics.py`, `sphincter/__init__.py`, `config.py`,
`mapgen.py` (rewritten), `world.py`, `pathfind.py`, `scenario.py`, `colonist.py`, `deer.py`, `art.py`,
`render.py`, `game.py`.

## v0.1.0 — 2026-12-13 — Mechanics test ground

A small 64 × 44 map for looking at the character model and the first mechanics before the real game is
built. Double-click `START.cmd` (or run `.venv\Scripts\python.exe zpySphincterTestGround.py [seed]`).

**What it shows**
- **Character model**: three roster colonists (humanoid rows only), drawn from shapes in four facings with
  a walk cycle. Height and weight come from the roster; skin, hair, beard and shirt come from the
  `character_id`. Shirts lean toward the culture colours, mossfolk skin is green and elves have pointed ears.
  Each colonist carries a rifle slung on their back.
- **Picking up and carrying**: a colonist bends to pick up and set down. Strength sets how many kg they can
  lift, and a heavy load slows them. Stone is carried in the arms, corn and seed at the chest, and a deer
  carcass over the shoulders. Haulers take loose items to the stockpile.
- **Mining**: drag to mark rock. The miner raises the pickaxe and strikes; chips fly, cracks grow and the
  tile breaks into a dug floor with a rock roof, dropping stone, limestone or ore. Digging reveals the rock
  around it. Stamina sets how long a colonist swings before stopping to catch their breath.
- **Farming**: drag over fertile soil to make a corn field. A farmer fetches seed from the stockpile,
  kneels and sows each tile, and harvests when the corn is ripe. Corn grows from seed to sprout, stalk,
  tassel and ripe cobs in about 70 s at 1x. A harvest leaves stubble and sometimes a seed; the farmer
  picks up the cobs and stores them.
- **Rifle and deer**: deer graze in a herd, look up when someone walks near and bolt at gunshots. A hunter
  takes the rifle off their back, walks to a spot with a clear view (5–8 tiles away), aims (shown by a
  thin red line), fires and works the bolt. Firing shows a muzzle flash, gun smoke drifting on the wind, a
  bullet streak and a spent case that bounces and stays on the ground. A hit sprays blood; a wounded deer
  flees slower and leaves a blood trail until it collapses. A miss kicks up dirt, splashes water or
  sparks off rock. A carcass is carried home over the shoulders.
- **Work and orders**: each colonist has Hunt, Mine, Farm and Haul switches. Right-click gives a direct
  order: ground = walk, rock = mine, item = haul, ripe corn = harvest, deer = hunt. Reservations stop
  two colonists taking the same rock, tile, deer, stack or stockpile spot.
- **Sound**: generated rifle shot, bolt, pickaxe, crumble, pickup and drop, planting, rustle, hit and thud,
  with the deep lows cut. M mutes.

**Test-ground only numbers**: rifle aim uses perception + coordination until the combat design settles,
and growth times are shortened. technical_aptitude and focus are shown but not used yet.

**Check without a window**: `.venv\Scripts\python.exe check_mechanics.py [seed] [--previews FOLDER]` runs
mining → hauling → sowing → harvesting → hunting → carrying home and prints the result (`ALL OK`). With
`--previews` it saves PNG snapshots of those moments. Checked on seeds 1, 2, 3, 5, 7 and 12.

**Files (all new)**: `START.cmd`, `zpySphincterTestGround.py`, `check_mechanics.py`, `CHANGELOG.md`,
`sphincter/__init__.py`, `config.py`, `tiles.py`, `roster.py`, `mapgen.py`, `pathfind.py`, `world.py`,
`effects.py`, `colonist.py`, `jobs.py`, `deer.py`, `art.py`, `render.py`, `ui.py`, `audio.py`,
`scenario.py`, `game.py`.
