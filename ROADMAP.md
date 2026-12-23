# Sphincter World — Roadmap

Updated 2026-12-23. The order is **feel first**, then building, then a small first horde to find out early
whether defending is fun. After that come homes, needs, beliefs and personality, with the villains and full
tower defence at the end. Stages are numbered 1 to 16 because the game's own version numbers restarted at 0.01.

**Rules for every stage**
1. **The hands-off test.** The game must be fun to watch for five minutes without touching anything.
2. **Looks before code.** Prioritize one recognizable, animated workshop design with clear working and supply states. Alternative styles are optional.
3. **One finished thing beats five rough ones.** The first of each kind is completed and approved before the
   next one starts.
4. **Failures should make stories.** Accidents are funny first and costly second.
5. **Funny and crude.** Toilet humour, slapstick and stupid-looking monsters are welcome everywhere.
6. Every stage ends with something you can play and judge.

---

## The game in one page
**You are what the universe couldn't digest. Build a home, then defend it from everything else it couldn't
digest, for as long as you can.**

- **The world.** The universe eats everything. What it can't digest comes out of the Sphincter: the hordes, the
  villains and your own colonists. They remember falling out, but not why. Everyone has a theory, they argue
  about it, and nobody is ever proved right.
- **The place.** Home looks normal. The closer you get to the Sphincter, the stranger it gets.
- **The tone.** Cartoon gross: slime, stains and splats. Mostly jokes, with the occasional sincere moment.
- **What it's about.** Building a great base and surviving hordes, equally. It should still be fun to watch
  hands-off, but that isn't the main point.
- **The loop.** Build, prepare, fight, rescue the wounded, collect the loot, repeat.
- **The first week is free.** No horde comes in days 1–7. The first arrives at dusk on day 14, then one every
  seven days, each harder than the last.
- **Not everything that falls out is a monster.** Sometimes the Sphincter lets out a random person instead of a
  horde. You choose whether they join.
- **Death is permanent.** Badly hurt people go down with a visible countdown. A colleague who treats them in
  time saves them.
- **There is no winning.** Hordes grow until you're overrun, then you see how many days you lasted, who died and
  how.

---

## Now: the ideas round
Each big idea is fleshed out on paper before it's built. One topic at a time:
1. ~~The world and its tone~~: decided, see above.
2. **A typical day** (next): what you watch, what you decide, what goes wrong.
3. Expeditions: the places, the loot and the ride home.
4. Villains and hordes.
5. Buildings and workshops: how each one looks and its funny mishap.
6. Characters.

---

## Done so far

**The land and the work (v0.1–v0.5)**
- A 250×250 map with mountains, ore seams, caves, lakes, soil, woodland and meadows.
- Cut-out colonists drawn from the roster, with an optional pixel look.
- Mining, chopping, tilling, sowing, harvesting and hauling. Tools are items held in the main hand.
- Hunting with the rifle or by stalking; butchering into meat and leather.
- **Weight of a hit**: hit-stop, knockback, tumbling, stun, derpy faces, gore levels, comic words and a
  training dummy. Every later weapon is one more row in `sphincter/combat.py`.

**Building and making things (0.01)**
- **Construction**: walls, doors, windows, floors, roofs, fences, gates and roads, in wood, lumber, stone,
  limestone, brick, sand or dirt. Plan, deliver, hammer, finish; removing a piece gives the material back.
  Roofs need a wall nearby and can be hidden to see indoors. Roads make people faster.
- **Eleven work stations**: chopping block, sawbench, charcoal kiln, brick kiln, smelter, loom, stonecutter,
  kitchen, smithy (makes knives), fireplace and generator. Hot ones burn firewood. You can order an amount,
  such as 40 lumber.
- **Furniture**: chairs, tables and beds. People sit, eat and nap when told to.
- **Storage** with filters: shelf, chest, barrel, basket, sack and crate.
- **Vehicles**: wheelbarrow, handcart and tanker. People fetch one for heavy loads, or you drive it.
- **More nature**: corn, potatoes, wheat, cotton and cannabis; gold, silver, uranium and rare minerals; clay,
  sand, oil, honey and rubber; ten kinds of animal besides deer. Cows and goats give milk and chickens lay
  eggs. Bears, boar and bison attack, and rats and foxes steal food.
- **Health**: people get hurt, collapse at zero and get up again after 15 seconds.
- **Character creator**: names, faces, hair, outfits and colours, saved in `my_crew.json`.

**Working hard (0.02)**
- **Tasks take long enough to watch**, so people rarely stand idle.
- **Exhaustion and training**: worn-out colonists stop, wipe their sweat and recharge. Hard work raises
  strength, stamina and recovery. This is the base for the specialists in Stage 8.

**Carts and right-click menus (0.3.0)**
- **Carts are worth using**: heavy things are pooled, and a cart waits by the work until it is 75% full. You can
  send it early. Logs, clay and sand are heavier, and a rock tile gives two stones.
- **Right-click menus**: shovel an amount, mine or chop a patch, send or tip a cart, for one person or anyone.
- Beehives and rubber trees are rare.

**Saving and workshop menus (0.4.0)**
- **Save** with F5, the Save button or when leaving. The start screen lists your colonies.
- **Right-click menus** for workshops (how much, by whom), storage (what it keeps) and furniture.
- A **Storage** button beside Furniture.

---

# Part 1: Feel, building and the first horde

## Stage 1: Feel pass
*Why first: everything later is built from these same small actions, so they should feel good now.*
- **Work has weight.** The hit system reaches everyday jobs: a small freeze on the last pickaxe blow, rock
  that cracks and bursts, a tree whose landing shakes leaves off its neighbours.
- **Things have bounce.** Items pop out, hop and settle. Stacks grow visibly. Heavy loads make people
  waddle, and a loaded cart creaks and sways.
- **Work has personality.** Small touches during long jobs: spitting on hands, humming, checking the blade,
  admiring a finished field or wall. The few idle moments get a yawn or a kicked stone.
- **Reactions.** Bystanders turn and look at a loud noise, wince at a bad hit and laugh at a fall. Small
  speech bubbles use pictures and short words.
- **Slapstick accidents**, rare and mild: a thumb hit, a trip with a full load, a tree landing on someone, a
  cart that rolls away on its own.
- **The world moves.** Wind in the grass and trees, birds that scatter at a shot, butterflies, fish rings on
  the lake, footstep dust.
- **Controls feel crisp.** Smooth zoom and pan, a clear answer to every click, gentle sounds for orders.
- **Background sound**: wind, birds and water, with the deep lows cut as always.

## Stage 2: Who does what, then building and workshops

### 2a: Work screens and two hands
*The goal: see at a glance who is good at what, who is doing what, and what nobody is doing.*
- **The priority screen**: one row per colonist, one column per job. It replaces today's four on/off switches.
  - Click a box to choose: **don't do it, low, medium, high** or **absolute**.
  - People do their highest-priority work first, and the nearest job when two are equal. **Absolute** comes
    before all other work.
  - **Skill shows in the same box**: the level, a brighter colour the better they are, and a star on the best
    person for each job. No other menu is needed to decide.
  - A warning shows when someone has a job but not its tool, and when nobody is set to do a job.
- **The job list**, a separate screen: every job waiting or under way, in the order it will be done.
  - Each line shows the job, how many are left and who is on it. The name stays **empty** if nobody is.
  - An empty line says why: nobody allowed, no tool, no material, or no way there.
  - Clicking a line jumps to the place, and you can move a job to the front from here.
- **Two hands**: everyone holds up to two items, one in the **main hand** and one in the **off hand**, such as a
  shovel and an axe, or a sword and a pickaxe. Today it is only one.
  - They swap to the right one by themselves when a job needs it. The other one shows on their back or belt.
  - Two items is the limit, so what you give each person matters.

### 2b: Finish building and workshops
*The pieces exist. This part makes them fun, one at a time.*
- **Building is a show**: the plan outline and hammering are there. Add materials piling up, a frame, and a
  satisfying pop when a piece is finished. A clumsy builder leaves a crooked wall for good.
- **One workshop done properly first**: the sawbench, taken through every workshop rule below and approved
  by you. Then the other ten, one by one.
- Walls and doors get **health**, ready for the first horde.
- A central **storehouse**, which the hordes will go for. Dug-out rooms already count as roofed.
- `technical_aptitude` starts to matter at the benches.
- **Save and load the whole colony** (JSON keyed by `character_id`). Today only the crew's looks are saved.
- The crew grows from 3 to 4, as in the README.

## Stage 3: The first horde
*The goal: a small, rough horde that answers one question early: is defending this place fun?*
- **A simple day clock**: a day counter, dusk and a countdown to the next horde. Proper nights come in Stage 4.
- **The first week is free.** The warning comes on day 13 and the first horde at dusk on day 14, then every
  seven days.
- **A handful of silly foes** come out of the Sphincter and walk in from the edge of the map. A plain first
  version of the cutscene is enough.
- They head for the storehouse, take an opening if there is one, and break walls if there isn't.
- **Simple defences**: walls, one or two traps that fling, trip or roll things, the weapons we already have, and
  a Guard job.
- **The first villain** leads them: the Floppy Penis Monster, alone and not very good at it yet (see Stage 16).
- **Rescue and treatment.** This replaces today's 15-second recovery:
  - Badly hurt people go down with a countdown over their head. Worse wounds give less time.
  - A colleague has to reach them, drag them somewhere safe if needed, and patch them up with bandages.
  - Treated in time, they live and heal slowly, with the injury showing on the body. Too late, and they're gone
    for good.
  - Animals lose interest in someone who is down. Today a bear flattens you again as soon as you get up.
- **Loot**: beaten foes drop useful things, and later hordes drop better ones.
- **Newcomers.** Now and then a random person from the roster comes out instead of a horde and walks in from the
  edge of the map. You see who they are, then take them in or turn them away. This is how the crew grows and how
  the dead are replaced.
- **Overrun**: the game ends when the storehouse falls or nobody is left standing. A final page shows the days
  survived, who died and how.
- *Judge it before going on:* if it isn't fun yet, fix this before building anything on top of it.

## Stage 4: Homes and light
- Done already: beds, tables, chairs and a fireplace.
- Wardrobes, decorations, and the **outhouse** as a building, ready for bio breaks in Stage 5.
- Rooms are detected and described ("a cosy bedroom", "a grim cupboard").
- Day and night, a calendar, long shadows, dark interiors, torches, lanterns and lit windows.
- Sleeping at night by themselves, with snoring and messy hair in the morning.
- Fire that can spread, and rain that puts it out.

---

# Part 2: People

## Stage 5: Daily needs and the daily schedule
- Three bars only: **food**, **rest** and **fun**. Drinking is part of meals. Raw food works but nobody
  enjoys it. People then eat, sit and sleep by themselves; today you have to tell them.
- **Bio breaks.** Everyone has to go now and then, more often after a big meal. It's a comedy timer, not a bar to
  manage:
  - They go by themselves: the fidget, the waddle, the sprint, the queue outside the door.
  - With no outhouse, or none free in time, they go behind a bush or have an accident, and others react.
  - Each visit fills the outhouse a little. A full one can't be used until someone empties it.
  - What comes out is a real item, **manure**, carried by bucket and stored in its own bin. It smells, so where
    you put it matters.
- The **daily schedule**: a second tab on the priority screen (Stage 2). Each colonist has a row of hours to
  paint as **work, sleep, free time** or **anything**. It needs the day and night from Stage 4.
- The **colony diary** starts recording funny and tragic moments. Personality later builds on it.

## Stage 6: Beliefs (faith and politics)
*Comes before personality, so characters already have convictions when they start forming opinions of each
other. The roster already holds the data.*
- **Faith only, for now.** The game uses how religious someone is (`faith`, 1–99) and ignores the roster's
  `religion` column. Religions themselves get their own design later (see Later).
- **Character sheet** shows faith in words, from "couldn't care less" to "devout", and political leaning in
  words (`left2right`: 1 far left, 50 centre, 99 far right).
- **Faith you can see**: devout people keep a small keepsake and stop for a quiet moment at a plain,
  unnamed shrine. `faith` sets how often, and missing it costs them a little fun. People with low faith
  skip it and nap, or carry on working.
- **Shared places**: a shrine or meeting hall the colony can build. Weddings and funerals use it later.
- **Politics as house rules**: the colony votes on things like shared meals or first come first served,
  own rooms or a bunkhouse, long shifts or short ones. Leaning tilts each vote, and every rule has an
  upside and a downside.
- **Debates**: people argue at the dinner table, with hand-waving and speech bubbles.
- **Theories about the Sphincter**: everyone has their own idea of why they came out of it, shaped by their faith
  and character. The game never says who is right.
- **Ground rules**:
  - No level of faith or leaning is better or worse at anything, and none makes someone good or evil.
  - The jokes are about the person, never about what they believe.
  - Sharing or differing in beliefs starts conversations. Patience and empathy decide how they end.
- *Balance note:* 92 of the 124 master-roster characters sit near the political centre (34–66), so votes
  compare people with their own crew's average, or most would be dull. Faith is spread wider: 19 low, 74 in
  the middle and 31 high.

## Stage 7: Personality and first relationships
- 2–3 visible **quirks** per person, taken from their strongest and weakest ratings. Evander (aggression 99,
  risk assessment 6, focus 11) is a hothead who wanders off mid-job.
- Moral alignment (`evil2good`) shapes choices: who shares food, who steals it, who helps the wounded.
- Each pair has **one score and a short list of reasons** ("ate my lunch", "carried me home", "lost the
  bunkhouse vote to me").
- Friends, rivals and nemeses. You see it in who sits together, who refuses to help and who brawls.

## Stage 8: Skill development, specialists and newcomers
*The goal: you raise people into specialists who are clearly better at their trade, and you feel it when one
of them is missing.*
- **Skills grow by doing.** This works already: six skills with levels 0–20 and a progress bar. Still to
  come: crafting, cooking and research skills, and ratings that suit the trade setting the pace.
- **Attributes grow too**, building on the training in 0.02. Work trains what it uses: crafting raises
  `technical_aptitude`, research raises `focus`, hunting raises `perception` and `coordination`.
- **You choose each person's focus**: one main trade and one side trade. The main trade learns fastest, the
  side trade at a normal pace, everything else slowly. You can change it, but a new trade starts near the
  bottom.
- **Specialists do the job better, not just faster:**
  - a master miner wastes no ore and spots seams in the rock;
  - a master farmer gets bigger harvests and saves more seed;
  - a master woodcutter drops trees exactly where they're wanted;
  - a master hunter needs one shot, and a master butcher gets more meat and leather;
  - a master crafter makes better, longer-lasting goods, and some work needs a minimum level.
- **Titles and perks**: novice, apprentice, journeyman, expert, master. At set levels you pick one of two
  perks, so two master miners can still be different.
- **You can see it**: smoother, surer movement, a trade hat, signed goods, fewer accidents.
- **Masters teach apprentices** who work beside them, which also builds relationships.
- **The trade-off**: a colony of specialists is strong but fragile. One broken leg can stop the smithy, so a
  backup is worth training.
- The priority screen also shows each person's trade, and warns when only one person can do a job.
- **Newcomers** (from Stage 3) now bring their own beliefs, quirks and trade, so choosing who to take in is a
  real decision.

---

# Part 3: Industry and the wild

## Stage 9: Expeditions
*The goal: a day trip where every extra minute is a gamble. Stay for the good loot, or get home in one piece.*
- **Pack up in the morning.** Pick a vehicle, 2–4 colonists, their tools and some food. Whoever goes isn't
  working at home.
- **Leave the map, arrive on a new one.** It is smaller than home and made fresh each trip. First places: an
  old quarry, a deep forest, a ruined town, a swamp. You see a rough hint of the loot and danger before
  choosing.
- **Closer to the Sphincter means stranger**: warm ground, a smell, foe tracks, odd plants, better loot and
  worse company.
- **One day to grab what you can.** Mine, chop, hunt and search ruins with the same orders as at home. A sun
  dial shows the daylight left.
- **The best loot is the slowest to get**: deeper in, better guarded, or heavy. Some things are found only on
  expeditions.
- **Space is limited.** The cart visibly piles up, and a heavier cart is slower on the way home.
- **The way back is a mini-game.** The loaded cart rattles home along a side-on road while you steer, dodge
  and have the crew fend things off.
  - The danger comes from **how late you leave**: easy at noon, tense in the afternoon, hard at dusk, and
    after nightfall a desperate chase.
  - Every hit shakes loot off the cart, and you watch it bounce away down the road. Bad hits hurt people.
  - You can throw cargo overboard to go faster or to distract whatever is chasing you.
  - The crew matters: `coordination` steers, `perception` spots trouble early, and strong people push the
    cart out of the mud.
  - A lost mini-game costs loot, injuries and a broken vehicle. The crew still limps home, so one bad run
    stings without ending the colony.
- **Vehicles grow with the colony**: the handcart we already have, a wagon pulled by animals (Stage 13),
  then something loud with an engine (Stage 15). Each has its own space, speed and toughness.
- **Homecoming**: people at home come out to look, and the colony diary records what was lost and whose
  fault it was.
- *Needs first:* save and load (Stage 2), injuries (Stage 3), day and night (Stage 4) and food (Stage 5).
- *Built in two steps:* the mini-game alone as a small test to see if it's fun, then the trips around it.

## Stage 10: Kitchen and farm
- Done already: a kitchen that cooks corn into meals, and five crops.
- Smokehouse, oven and brewery. More recipes, using meat, potatoes, grain, eggs, milk and water. Food quality
  and spoilage.
- **Manure becomes fertilizer.** Manure from bio breaks (Stage 5) rots in a compost heap for a few days. Farmers
  then spread the compost on fields, which makes crops grow faster and give more. The soil slowly uses it up.
  - Compost can be stored for later, like any other item.
  - Spreading it fresh works too, but it helps less and stinks.

## Stage 11: Stone, clay and metal
- Done already: stonecutter, brick kiln, smelter, a smithy that makes knives, and clay pits.
- The smithy makes every tool, and tools wear out. Uses for gold, silver, copper and rare minerals.
- Clay pots that show their remaining uses.
- Orders that "keep 5 in stock", with a "why is this waiting" line. Today you can order a fixed amount.
- The first crafted heavy weapons.

## Stage 12: Cloth and leather
- Done already: a loom that turns cotton into fabric.
- Tanning and tailoring. Worn slots for head, body and back (the off hand comes in Stage 2). The character creator's outfits become
  real clothes people make and wear.
- Armour reduces damage and knockback, and slows the wearer a little.

## Stage 13: Animals
- Done already: wild herds, milking, eggs and thieving rats.
- Taming, breeding, babies, barns, coops and pets. Shearing sheep for wool.

## Stage 14: Medicine and deeper bonds
- Herbs, medical beds, illness and surgery that can go funny.
- Romance, weddings, feuds, graves and funerals, following the beliefs of the people involved.

## Stage 15: Power and research
- Done already: a generator that burns firewood and stores power units. Nothing uses them yet.
- A hand crank run by a colonist, coal generators, wiring and batteries, and machines that need power.
- Smoke drifts with the wind, builds up underground and slows workers. A smoke overlay and a wind arrow.
- A research bench that uses `focus`. The first project is iron tools.
- Uses for crude oil and uranium.
- **Biogas** completes the outhouse loop, with the occasional explosion.

## Stage 16: Hordes, villains and tower defence (first full playtest)
*Stage 3 built a small, rough horde. This stage makes it the full thing.*
- **Hordes keep growing**: more foes, new kinds, several sides at once and better loot, until you are overrun.
  How fast they grow is measured with many simulated runs.
- Crewed towers, more traps, spears, bows and javelins. Friends fight better side by side.
- Repairs and resupply use the same order and haul systems as everything else.
- **Playtest goal**, from the README but with the free first week: carve a storehouse, grow and cook food,
  research iron tools on crank power, switch to a fuelled generator and survive the first horde on day 14.

### The Sphincter
A giant portal out in the wild. The real one is **never on the home map**, so nobody can wall it off. Attacks can
also come from different sides, and it can be drawn enormous.
- **The warning**, a day ahead: a rumble and a brown glow on the side they will come from.
- **The cutscene**, when they set off: it clenches, rumbles and spits them out, so you see who is coming and
  roughly how many.
  - A full one, 5–8 seconds and skippable, for the first horde and for each new villain.
  - Ordinary hordes get a small window in the corner while the colony keeps running.
- **Walking in.** They enter from a map edge that has a way through to the base. On the six maps checked, every
  one had two or three such sides, and the rest was solid rock. Later, something could dig through the rock.
- **No sealing yourself in.** Foes take an opening if you leave one, and smash through walls if you don't. Mazes
  and traps are rewarded, and a closed box isn't.
- **Maybe:** very rarely, late in the game, a small one opens on the home map. You can't build over it, and it
  closes by itself.
- **Looks before code**: the portal gets a look sheet with 2–3 versions to pick from.

### The villains who keep coming back
Each horde is led by a villain. Beat one and they run off yelling, then return later angrier, with a visible
souvenir of last time (a bandage, a black eye, a missing tooth) and one new trick. Each has an entrance, a
silly weakness, their own minions and a losing tantrum. They hold grudges: whoever beat them last is the
first person they go for.

| Villain (working name) | Spoof of | What they do | Weakness |
|---|---|---|---|
| **IShowSpleen** | IShowSpeed | Sprints in screaming, backflips over walls and streams the whole raid. Viewers give him boosts. | Dares. He can't refuse one, even straight into a trap. |
| **Two-Steps Avocado** | The YouTuber with avocado in his name | Raids the kitchen and eats your stores on camera, with a sobbing meltdown halfway. When beaten, he claims he planned it all along. | A huge feast. He has to stop and film it. |
| **Claviculord** | Clavicular | A jawline so sharp it cuts through doors. Stuns people by posing and leads a gang who rate everyone's face. | Mirrors. He can't walk past one. |
| **The Floppy Penis Monster** | Nobody, sadly | A huge wobbling thing that flops over walls and slaps people flat. Gets angry, stands up straight and charges. | Cold water. It shrinks and shuffles home in shame. |

- **Spoofs, not portraits.** The three based on real people get joke names and our own cut-out designs. The
  jokes are about the online act: the shouting, the stunts, the vanity.
- **Looks before code** here too: every villain gets a look sheet with 2–3 versions to pick from.
- **Team-ups**: later hordes pair two villains who can't stand each other.
- They can also turn up on the road home from an expedition.

## Later
Seasons and weather, solar and wind power, rivers,
trading, longer expeditions over several days, a world map, more settlements, firearms research, automated
towers and more villains. **Religions**: our own design for them, built on top of `faith`.

---

## Industry design decisions

User design notes, 2026-12-23. These describe the target beyond v0.4.0. Keep the stage order and look-sheet reviews. Use this section when older proposals differ. The existing industry PDF is an earlier snapshot.

### 0.5.0 industry prototype checkpoint

The user prioritizes one lively design per workshop. Review animation, silhouette, supplies and activity in `INDUSTRY.cmd`. The original PDF and the earlier stage summaries predate this prototype. See the README for controls.

Implemented the inventory, multi-input recipes, one selected recipe per workshop, three-batch input storage, physical deliveries, visible activity, 12 additional workstations and two tank sizes. Prototype choices are flour for bread, petrol for the engine, a separate combined Machine Shop, and a dual-purpose Kiln alongside the legacy Brick kiln. The internal Stonecutter ID displays as Masonry. Coal replaces charcoal in production.

Still to design or balance: construction prices, gear use, medicine, drink and meal effects, spoilage, research, breakdowns, dedicated output shelves, heavy carcass logistics and remaining sources. Artwork does not imply a usable end product. Preserve the existing field butcher and kitchen recipes until replacement rules are agreed.

### How the colony should work

- Give the player a colony-wide inventory of items in stockpiles and storage furniture. Distinguish available stock from supplies already committed to workshops. Count each unit once.
- Encourage organized indoor shelves, chests and liquid storage. Proper storage protects goods from weather and slows food spoilage. Food decay and weather protection are future systems.
- Give each station a small supply area for a few batches, smaller than dedicated storage. Haulers can deliver ingredients as they arrive. Workers start when the recipe has everything and use supplies already there. Show finished goods awaiting pickup.
- Make the state readable without opening a panel. Show idle, working, missing inputs, fuel, liquid level, product in progress, goods awaiting collection and damage. A cold furnace looks cold, an empty vat looks empty and half-built furniture sits on the bench. A running generator shakes, smokes and sparks intermittently. Give the liquid-fuel version a distinct engine sound.
- Keep recipes available while prototyping. Research gates come later. Preserve existing saves, quantities, worker assignments and queued orders when consolidating items or stations. Test loading old colonies, including partially supplied workshops.

### Building, fuel and machinery

- Use one wall tool and construction process. Material determines strength. Progress from logs to lumber, stone blocks, brick, fortified masonry with mortar and eventually steel reinforcement. Stone blocks also make foundations. Strong walls resist hordes. Reinforced gates use **steel and rubber**. Brick fireplaces heat rooms.
- **Masonry** replaces the Stonecutter. Cut stone into blocks and mix limestone, sand and water into mortar for advanced defences. Carving comes later. Keep clay to bricks. The glass furnace turns sand into glass for windows and vials.
- **One coal item** from mining or firing logs. Fold existing charcoal stock into coal when implemented. Coal is more efficient than firewood for heat and generation. Fat is another fuel and lighting ingredient. Exact efficiencies remain open.
- **Smelter** turns iron, copper, silver and gold ores into their bars. Iron bars plus coal make steel. The smithy uses iron for knives, tools, weapons and nails for advanced construction. Steel improves weapons, tools and armour and supports advanced industry.
- Copper bars make wire. Gold and silver support machinery, silver also supports weapons. Reserve rare minerals for advanced machinery and weapons, uranium for advanced power and rubber for tyres and later equipment.
- **Workbench** combines woodworking and general crafting. Make furniture, carts, buckets, lighting, sacks, rope and fertilizer. A later advanced workbench or Machine Shop combines mechanical and electrical recipes. No dedicated chandler, electrical or advanced fabrication benches, precision parts or extra component chains for now.
- **Salvage workbench** returns part of an item's ingredients. Keep recovery below the cost of making it. Recovery rates remain open.
- Keep the wheelbarrow, handcart and tanker. A heavy expedition handcart and rubber tyres come later. Defer merchants and cash trading until the economy works.

### Food, farming and drink

- A knife and **butcher's table** give full carcass yields. Moving large carcasses without a cart should be very slow. Small animals such as rats and foxes are exempt. Rabbits were a size example.
- Corn can be eaten raw. The **mill** grinds harvested wheat grain or corn into flour. Both kitchen and oven consume fuel. The kitchen handles dairy and all dishes except bread. No separate dairy station or drinking-water need now.

| Station | Ingredients | Product |
|---|---|---|
| Kitchen | Potato | Baked potato |
| Kitchen | Meat | Cooked meat |
| Kitchen | Meat, potato, water | Stew |
| Kitchen | Eggs, water | Boiled eggs |
| Kitchen | Eggs, milk, flour | Cake |
| Kitchen | Meat, grain | Meat pie |
| Kitchen | Honey, grain | Honey cake |
| Oven | Grain and water in the recipe list, see flour question below | Bread |
| Brewing vat | Grain, water | Beer |
| Brewing vat | Honey, water | Mead |
| Brewing vat | Potato, water | Vodka |
| Brewing vat | Grain, honey, water | Ale |

- Basic meals satisfy hunger. Good meals also give a small productivity boost. Great meals fully satisfy hunger, substantially improve productivity and add a small health shield. Assign dishes and tune effects later. Alcohol improves mood and slightly reduces hunger. Ale also grants a health shield.
- Use bones, tusks and unwanted crops for fertilizer at the Workbench. Add human waste and spoiled food when those systems exist. Compost heaps remain a possible later improvement. Tusks may gain other crafts later.

### Textiles and medicine

- Loom and tailoring can use cotton or wool for fabric. Fabric supplies beds, sacks, clothing and bandages. Hemp makes rope and sacks. Feathers go into beds and arrows. Leather goes into armour. Fat also makes candles.
- Cannabis yields **weed and hemp**. Preserve existing smoke stock when renaming it. Weed makes joints for mood. The **apothecary** makes fabric bandages and medicine from either weed, water and a glass vial or generic herbs and water. Keep herbs distinct from weed. Possible sources include felled trees, foraging and later merchants.

### Liquid handling and energy

| Container | Capacity | Materials |
|---|---:|---|
| Bucket | 5 L | Lumber and iron |
| Barrel | 120 L | Lumber and iron |
| Transport tanker | 120 L | Lumber and iron |
| Industrial tank | 1,200 L | Iron bars |
| Advanced industrial tank | 3,600 L | Steel and rubber |

- One liquid per tank. Aim for a 2 by 2 tile riveted tank with a vertical level gauge, large fill pipe, round pressure gauge, hatch, colour stripe and turning valve. Show liquid rising, falling and sloshing in tanks and machines, as on the tanker.
- Water is light blue, crude oil nearly black, milk cream, beer amber and mead golden yellow. Reserve purple for medicinal extract and bright green for acid. These colour references do not require new recipes.
- Lake water travels by bucket or tanker to a tank serving the kitchen, brewery and apothecary. Milk from cows and goats travels by bucket to a barrel for the kitchen. Oil seeps supply crude storage and later a refinery for petrol and plastics. Defer lubricants.
- The first generator accepts firewood or coal. A later engine generator uses petrol. Keep research progression and the wider power network for later.

### Questions before implementation

1. Should one kiln offer bricks and coal as alternate recipes? Coal consolidation is settled independently.
2. Should bread require milled flour and water, or accept grain and water directly?
3. Should the future petrol generator also burn crude directly? The oil flow sketch includes that path.
4. Should advanced recipes unlock on the Workbench itself or at a separate Machine Shop? Keep one combined mechanical and electrical path either way.

## Workshop rules
Every workshop needs all of these before it counts as done:
1. **A silhouette** you can recognise when zoomed out.
2. **Visible work**: materials lie on the bench and the product takes shape in stages.
3. **Its own motion and sound.**
4. **A mishap** that is funny and fits the trade.
5. **One upgrade** you can see.
6. **A reason for where it goes**: noise, smell, smoke, heat, light or fire risk, so layout is a puzzle.

---

## Decided
- **Ideas first.** Each big idea gets fleshed out on paper before it's built.
- **The rifle stays** as a starting tool for now.
- **Outfits stay as they are.** No more work on them until the characters are designed.
- **Specialists stay after personality** (Stage 8).
- **The universe couldn't digest you**: the crew, the hordes and the villains all came out of the Sphincter.
- **Building and surviving hordes are the point of the game**, so a small horde comes early (Stage 3).
- **The first week has no horde.** The first one comes on day 14.
- **Death is permanent**, unless a colleague treats the wounded in time.
- **No victory.** It gets harder until you're overrun.
- **Priority screen, job list and two hands come early** (Stage 2). Nobody holds more than two items.
- **Colonists take bio breaks**, and what they leave can be stored and used to fertilize the soil.
- **The Sphincter sometimes lets out a new person** instead of a horde, and the player may take them in or not.
- **The Sphincter is a portal outside the home map.** Hordes come out of it in a cutscene, then walk in from the
  edge of the map.
- **Faith only.** The roster's `religion` column isn't used for now.

## Questions for you
1. **Home during an expedition.** My suggestion: home keeps working by itself on the same clock, and you can
   switch between the two maps. The simpler option is that home pauses until the crew is back.
