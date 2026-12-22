# Sphincter World — Roadmap

Rewritten 2026-12-16, updated 2026-12-19 (expeditions, faith only, recurring villains). It merges the first
roadmap, the ChatGPT roadmap and your notes: **feel first**, then building, then living, then beliefs, then
personality, with tower defence at the end. Version numbers are rough.

**Rules for every stage**
1. **The hands-off test.** The game must be fun to watch for five minutes without touching anything.
2. **Looks before code.** Every new building or workshop starts as a look sheet with 2–3 styles to pick from.
3. **One finished thing beats five rough ones.** The first of each kind is completed and approved before the
   next one starts.
4. **Failures should make stories.** Accidents are funny first and costly second.
5. **Funny and crude.** Toilet humour, slapstick and stupid-looking monsters are welcome everywhere.
6. Every stage ends with something you can play and judge.

---

## Done: mechanics test ground (v0.1–v0.5)
- A 250×250 map with mountains, ore seams, caves, lakes, soil, woodland and meadows.
- Cut-out colonists drawn from the roster, with an optional pixel look.
- Mining, chopping, tilling, sowing, harvesting and hauling. Tools are items held in the main hand.
- Hunting with the rifle or by stalking; butchering into meat and leather.
- **Weight of a hit**: hit-stop, knockback, tumbling, stun, derpy faces, gore levels, comic words and a
  training dummy. Every later weapon is one more row in `sphincter/combat.py`.
- **Exhaustion and training** (v0.5.2): worn-out colonists stop, wipe their sweat and recharge. Hard work
  raises strength, stamina and recovery. This is the base for the specialists in v0.12.

---

# Part 1: Feel

## v0.6: Feel pass
*Why first: everything later is built from these same small actions, so they should feel good now.*
- **Work has weight.** The v0.5 hit system reaches everyday jobs: a small freeze on the last pickaxe blow,
  rock that cracks and bursts, a tree whose landing shakes leaves off its neighbours.
- **Things have bounce.** Items pop out, hop and settle. Stacks grow visibly. Heavy loads make people
  waddle.
- **People are mostly busy.** Tasks take long enough to watch (slowed down in v0.5.1), so idling is rare.
- **Work has personality.** Small touches during long jobs: spitting on hands, wiping a brow, humming,
  checking the blade, admiring a finished field. The few idle moments get a yawn or a kicked stone.
- **Reactions.** Bystanders turn and look at a loud noise, wince at a bad hit and laugh at a fall. Small
  speech bubbles use pictures and short words.
- **Slapstick accidents**, rare and mild: a thumb hit, a trip with a full load, a tree landing on someone.
- **The world moves.** Wind in the grass and trees, birds that scatter at a shot, butterflies, fish rings on
  the lake, footstep dust.
- **Controls feel crisp.** Smooth zoom and pan, a clear answer to every click, gentle sounds for orders.
- **Background sound**: wind, birds and water, with the deep lows cut as always.

## v0.7: Construction, with one workshop done properly
- **Look sheets first**: wall, door, roof and window styles, and how a roof and front wall fade so you can
  see indoors.
- Walls, doors, floors, roofs, windows, fences and gates, in wood and stone, plus a central storehouse (the
  hordes' future target). Dug-out rooms count as roofed, so carving one needs no lumber.
- **Building is a show**: plan outline, materials piling up, frame, hammering, then a satisfying pop when
  it's finished. A clumsy builder leaves a crooked wall for good.
- Walls and doors have **health and a material** from day one, so tower defence needs no rebuild later.
- **The carpentry bench**, finished completely before any other workshop. It saws logs into lumber and uses
  `technical_aptitude`. See the workshop rules below.
- **Save and load** (JSON keyed by `character_id`). The crew grows to 4, as in the README.

## v0.8: Homes and light
- Beds, tables, chairs, wardrobes, a fireplace, decorations, and the outhouse as a building.
- Rooms are detected and described ("a cosy bedroom", "a grim cupboard").
- Day and night, a calendar, long shadows, dark interiors, torches, lanterns and lit windows.
- Sleep: beds, snoring and messy hair in the morning.

---

# Part 2: People

## v0.9: Daily needs and the work table
- Three bars only: **food**, **rest** and **fun**. Drinking is part of meals. Raw food works but nobody
  enjoys it.
- **Bladder** is a comedy timer, not a bar to manage: the fidget, the waddle, the sprint, the queue.
- The **work table**: one row per colonist, one column per job, priorities 1–4 or blank, and a warning when
  someone has a job but not its tool. Marked work can be flagged urgent. Stockpiles get filters.
- The **colony diary** starts recording funny and tragic moments. Personality later builds on it.

## v0.10: Beliefs (faith and politics)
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
- **Ground rules**:
  - No level of faith or leaning is better or worse at anything, and none makes someone good or evil.
  - The jokes are about the person, never about what they believe.
  - Sharing or differing in beliefs starts conversations. Patience and empathy decide how they end.
- *Balance note:* 92 of the 124 master-roster characters sit near the political centre (34–66), so votes
  compare people with their own crew's average, or most would be dull. Faith is spread wider: 19 low, 74 in
  the middle and 31 high.

## v0.11: Personality and first relationships
- 2–3 visible **quirks** per person, taken from their strongest and weakest ratings. Evander (aggression 99,
  risk assessment 6, focus 11) is a hothead who wanders off mid-job.
- Moral alignment (`evil2good`) shapes choices: who shares food, who steals it, who helps the wounded.
- Each pair has **one score and a short list of reasons** ("ate my lunch", "carried me home", "lost the
  bunkhouse vote to me").
- Friends, rivals and nemeses. You see it in who sits together, who refuses to help and who brawls.

## v0.12: Skill development, specialists and newcomers
*The goal: you raise people into specialists who are clearly better at their trade, and you feel it when one
of them is missing.*
- **Skills grow by doing.** `learning` and the ratings that suit the trade set how fast.
- **Attributes grow too**, building on v0.5.2. Work trains what it uses: crafting raises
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
- The work table shows who is best at each job, and a warning when only one person can do it.
- **Newcomers** arrive with their own beliefs and quirks. You choose who stays.

---

# Part 3: Trouble and industry

## v0.13: First trouble
- A small, silly raid on the walls. Traps that fling, trip and roll things.
- The first villain turns up: the Floppy Penis Monster, alone and not very good at it yet (see v0.21).
- Fire, rain that puts it out, injuries, bandages and slow healing.

## v0.14: Expeditions
*The goal: a day trip where every extra minute is a gamble. Stay for the good loot, or get home in one piece.*
- **Pack up in the morning.** Pick a vehicle, 2–4 colonists, their tools and some food. Whoever goes isn't
  working at home.
- **Leave the map, arrive on a new one.** It is smaller than home and made fresh each trip. First places: an
  old quarry, a deep forest, a ruined town, a swamp. You see a rough hint of the loot and danger before
  choosing.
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
- **Vehicles grow with the colony**: a handcart from the carpentry bench, a wagon pulled by animals (v0.18),
  then something loud with an engine (v0.20). Each has its own space, speed and toughness.
- **Homecoming**: people at home come out to look, and the colony diary records what was lost and whose
  fault it was.
- *Needs first:* save and load (v0.7), day and night (v0.8), food (v0.9) and injuries (v0.13).
- *Built in two steps:* the mini-game alone as a small test to see if it's fun, then the trips around it.

## v0.15: Kitchen and farm
- Kitchen, oven, smokehouse and brewery. Corn or meat plus lake water in a pot makes a meal. More crops, food
  quality, spoilage.
- The outhouse loop starts: waste, compost, better crops.

## v0.16: Stone, clay and metal
- Stonecutter, kiln, smelter, smithy. Clay deposits on the map become bricks and pots, and pots show their
  remaining uses.
- Orders by batch or "keep 5 in stock", with a "why is this waiting" line.
- Tools are crafted and wear out. The first crafted heavy weapons.

## v0.17: Cloth and leather
- Tanning, weaving and tailoring. Worn slots for head, body, back and off hand, plus a look editor.
- Armour reduces damage and knockback, and slows the wearer a little.

## v0.18: Animals
- Taming, breeding, babies, barns, coops, pets. Milk, wool, eggs.

## v0.19: Medicine and deeper bonds
- Herbs, medical beds, illness and surgery that can go funny.
- Romance, weddings, feuds, graves and funerals, following the beliefs of the people involved.

## v0.20: Power and research
- A hand crank run by a colonist, then wood and coal generators, wiring and batteries.
- Smoke drifts with the wind, builds up underground and slows workers. A smoke overlay and a wind arrow.
- A research bench that uses `focus`. The first project is iron tools.
- **Biogas** completes the outhouse loop, with the occasional explosion.

## v0.21: Hordes, villains and tower defence (first full playtest)
- A horde every seven days, with its direction announced a day ahead. The run ends if the storehouse falls.
- Crewed towers, walls, traps, spears, bows, javelins and a Guard job. Friends fight better side by side.
- Repairs and resupply use the same order and haul systems as everything else.
- **Playtest goal from the README**: carve a storehouse, grow and cook food, research iron tools on crank
  power, switch to a fuelled generator and survive day 7.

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
Balance sweeps, growing hordes from several sides, seasons and weather, solar and wind power, rivers,
trading, longer expeditions over several days, a world map, more settlements, firearms research, automated
towers and more villains. **Religions**: our own design for them, built on top of `faith`.

---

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
- **Ideas first** (2026-12-19). We're still finding the overall look and feel, so each big idea gets fleshed
  out on paper before it's built. Characters get their own design round later.
- **The rifle stays** as a starting tool for now.
- **Outfits stay as they are.** No more work on them until the characters are designed.

## Questions for you
1. **Home during an expedition.** My suggestion: home keeps working by itself on the same clock, and you can
   switch between the two maps. The simpler option is that home pauses until the crew is back.
