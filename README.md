# Sphincter World

A colony simulation built with Python and Pygame. Guide a small crew as they grow food, tunnel into hills, and build an industry to survive recurring hordes. Every cycle, the colony must divide its labor and power between everyday needs, expansion, and preparing for the next wave.

## Try industry in 0.5.0

Double-click `START.cmd` to play or `INDUSTRY.cmd` for a stocked workshop tour. The tour starts with eleven orders and the inventory open. The [station guide](ArtPreviews/IndustryStudies.png) shows idle and supplied stations and marks future resources with an asterisk.

- Press **I** for stored goods, supplies at benches and cargo in transit. Scroll over the inventory or use the page arrows. Loose piles outside storage are excluded. A reserved item stays in its original column until picked up.
- Open **Industry** for new workshops, **Workshops** for the original set and **Storage** for tanks. Placement is still free.
- Left-click a bench. Use the arrows to pick a recipe, then choose an output quantity and **Order**. Right-click adds batches to the selected recipe and supports individual workers. **Stop** cancels remaining work. Let the current delivery or batch finish before switching recipes. **Unload** returns staged ingredients to the nearby ground.
- Each small drawer shows an ingredient. Three marks show full batches available for that ingredient. Blue arrows mean delivery is pending, amber triangles flag missing supplies, green checks mean ready and rotating lights indicate work. Click for exact quantities.
- The prototype still allows field butchering. A butcher table needs a knife. The number on its order counts carcasses, with yields varying by species and skill.

## First playable version

### 1. Map and terrain

Generate one 250 × 250 tile map with roughly half its area inside mountain footprints, including caves. Keep the open terrain mostly flat. Start the crew near a mountain face with reachable woodland, fertile soil, clay, a freshwater lake, and room to farm. Keep a walkable route from the map edge to the settlement.

Mountains contain two rock types, ordinary stone and limestone. Mine iron ore, copper ore, and coal by digging into seams in either rock. Expose some seams at the surface and hide others around caves. Digging reveals adjacent rock. Ensure the crew can reach all three resources with starting tools.

**Why dig in?** Excavating a room yields building material and leaves a natural roof and surrounding rock walls. A crew can carve out a sheltered storehouse or workshop without hauling in lumber for a roof. Digging takes time, long tunnels add hauling work, and smoke clears slowly underground. Outdoor construction is quicker when lumber is plentiful.

Keep crops outdoors and reserve pasture for future livestock. Collect water at lakes. Later, rivers could offer another water source. Solar panels require open sky and windmills need clear outdoor space.

### 2. Colonists and professions

Start with four colonists who can switch jobs as the settlement grows. The player marks work on the map and sets job priorities for each colonist. Workers choose reachable tasks, collect supplies, and carry finished goods to stockpiles.

- **Miners** dig tunnels and extract stone, iron ore, and coal.
- **Farmers** sow crops, tend plots, and harvest food.
- **Crafters** turn wood and iron into tools at a workshop.
- **Researchers** study tool improvements at a powered research bench.

Everyone can cut trees, haul goods, build, repair, and refuel generators. Colonists pause work to eat and rest.

#### zpy character integration

Draw the crew from the read-only [master roster](toons/universal_characters_master.csv) using the [universal character schema](toons/universal_character_schema.md). Accept both 1.0 and 1.1 rows. Use the permanent `character_id` to link each colonist to their save. Show `short_name` in the work table and `display_name` on the character sheet.

Start with five of the 34 ratings. Treat the 1–99 values as relative aptitudes. Job priorities still belong to the player.

| Attribute | First use |
|---|---|
| `strength` | Hauling capacity |
| `stamina` | Time spent mining or turning a generator before a break |
| `technical_aptitude` | Workshop speed |
| `focus` | Research progress per hour |
| `learning` | Job experience gained through practice |

Store learned skills, fatigue, hunger, health, assignments, and equipment in the colony save. Leave social behavior, relationships, and deeper personality effects for later.

### 3. Delegating and ordering work

Drag over tiles to mark jobs such as mining a seam or cutting trees. Place construction plans and queue production orders at machines. These create shared tasks that colonists pick up automatically.

Use a work table with one row per colonist and one column per job type. Start with priorities 1 (highest) through 4 (lowest). A blank cell disables that work for the colonist.

1. Check the highest-priority enabled work first. Skip tasks with missing materials, no accessible route, or another worker already assigned.
2. Within the same priority, prefer urgent orders, then nearby tasks. Reserve the task and its supplies so two workers never collect the same items.
3. Let the player select a colonist and order one task immediately. The colonist returns to normal priorities afterward.

For example, a miner with mining at 1 and hauling at 3 will haul when no marked rock is reachable. Before a wave, the player can raise hauling to 1 and mark barrier repairs or deliveries urgent.

### 4. Construction and production

Designate growing zones and stockpiles, then place walls, doors, workbenches, and generators. Colonists deliver materials and build each structure. Start with basic tools and enough food to last until the first harvest.

Use a small furnace to turn iron ore into iron bars. The first research project unlocks iron pickaxes and hoes. Pickaxes shorten digging time, while hoes let farmers prepare larger fields in the same working day.

### 5. Industry and supply orders

Start with short production chains that share workers and materials. Manual benches and a wood-fired kiln let the crew get established before the grid is running.

| Industry | Inputs and processing | Uses |
|---|---|---|
| Forestry | Saw logs into lumber or keep wood for fuel | Furniture, buildings, barriers, heat |
| Masonry | Cut ordinary stone into blocks | Basic walls, paving, repairs |
| Pottery | Fire clay in a kiln | Bricks for building or pots for cooking |
| Food | Cook outdoor crops with lake water in a clay pot | Meals for the crew |
| Metallurgy | Smelt iron and copper ores separately | Iron bars for tools, copper for wiring |
| Steelmaking | Combine iron bars and coal after research | Machinery and advanced construction |
| Advanced masonry | Process limestone into cement, then combine with sand, stone, and water | Concrete structures |
| Glassmaking | Process sand in a furnace | Glass for later technologies |

Each cooking batch consumes one use of a pot. Start with one pot and display its remaining uses. At zero, replace it from storage. Set a kiln order to keep two spares so the cook can continue while the kiln makes bricks.

Each station accepts ordered batches or recurring stock targets. Haulers move inputs and finished goods. Show why an order is waiting, such as missing clay, no operator, no electricity, or a met target. Later machines can run unattended once supplied.

Later exploration can reveal rare minerals and small, permanent crude oil deposits. Each oil site supports indefinite extraction at a limited rate. More production requires better pumps or access to another site.

### 6. Electricity and smoke

1. **Hand crank.** Build a manual generator without electricity. Assign a colonist to turn it as a regular job. One operator can run a research bench and a small workshop together. Output stops during breaks. The crank consumes no fuel and produces no smoke.
2. **Wood and coal.** Fuel-burning generators free the operator for other work. Coal lasts longer per unit than wood, but steelmaking needs it too. Both feed the same grid as the crank. If supply falls short, pause low-priority machines without losing progress.
3. **Later research.** Batteries buffer interruptions. Outdoor solar and wind generation reduce fuel demand. Geothermal power and advanced plants are longer-term options.

Running generators release smoke continuously. In calm weather, smoke drifts slowly and can build up around the generator. Storm winds move it quickly across the map. Smoke thins over time, and workers slow down while breathing dense smoke.

### 7. Tower defense and horde waves

For the first playtest, give the colony seven in-game days to prepare. Send the first horde at dusk on day 7 and another every seven days. Keep the countdown visible and announce the approach direction one day ahead.

Hordes enter from the map edge and move toward the central storehouse. If it falls, the run ends. Start with barriers and staffed wall openings. Represent bows, arrows, and javelins as simple game equipment with abstract combat resolution. A colonist assigned to guard duty leaves a civilian job vacant.

Use the existing economy for defense. Queue lumber for barriers, stone blocks for wall repairs, and equipment orders at the shared workshop. Reserve materials through the same hauling system used for civilian projects. Skip separate currencies for defense supplies, repair kits, or generic ammo packs.

Balance the first wave for a four-person crew with basic defenses and no powered towers. Increase enemy numbers each cycle, then add simultaneous approaches. Later research can unlock firearms, machine guns, other projectile equipment, and automated towers as game upgrades.

### 8. Player controls

Pan and zoom the camera, pause the simulation, and adjust game speed. Select a colonist to inspect their current task and needs. A wind arrow and smoke overlay help the player choose where to build generators.

## First playtest goal

Carve a storehouse into the mountain, grow food outside, and cook a meal. Use crank power to research iron tools. Mine coal and switch to a fueled generator so the operator can return to other jobs. Survive day 7 with staffed defenses. Check that recurring orders replace worn pots and replenish building materials while the crew repairs damage.

## Later additions

Once the settlement works on a single map, expand the options for power, crops, and tools, starting with solar power.

Longer term, let colonists venture beyond the starting map, explore other locations, and return home. Travel and a world map are outside the first playable version.
