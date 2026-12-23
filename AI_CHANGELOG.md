# AI DEVELOPMENT CHANGELOG

This file records significant development changes made by Claude, ChatGPT, and other AI assistants.

**Ordering:** Newest entries first.

**Timestamp format:** ISO 8601 with explicit timezone offset.

**Version convention:** MAJOR.MINOR.PATCH

---

## CHANGE ENTRY TEMPLATE

### [YYYY-MM-DD HH:MM ±HH:MM] | v[X.Y.Z] | [AI ASSISTANT]

**Model:** [Model identifier or Unknown]

**Component:** [Area of project]

**Changes:**

- [Concise description of modification]
- [Additional changes if applicable]

**Files:** [Principal files modified]

**Validation:** [Tests performed and results / Not tested]

**Outstanding:** [Remaining issues / None]

---

# DEVELOPMENT HISTORY

### 2026-12-23T11:18:45-05:00 | v0.5.0 | ChatGPT

**Model:** GPT-6

**Component:** Industry reference

**Changes:** Added a numbered one-page workflow map from yard.options with source, batch, downstream use and current production gaps. Preserved the older Industry.pdf.

**Files:** ArtPreviews/Industry-050.pdf, Industry-050.png and Industry-050-preview.png in the same folder.

**Validation:** Checked coverage of 23 stations and 84 recipes, rendered the PDF and verified one page. No gameplay changes.

**Outstanding:** Refresh the snapshot if recipes change.

---

### 2026-12-23T11:14:18-05:00 | v0.5.0 | ChatGPT

**Model:** GPT-6

**Component:** Industry pass one, inventory, animation and save continuity

**Changes:** Added I inventory (stockpile/storage, bench and haul columns), 12 prototype workshops, 48 item illustrations, 84 recipe variants across 23 stations and two 2x2 liquid tanks. Added material trays, running indicators, animated props, petrol motor sound and INDUSTRY.cmd. One design per station takes priority over alternative skins. Retained Claude's right-click assignments, additive batches, repeat orders, filters and save flow.

**Handoff:** Use yard.current and yard.options for active recipes. BATCHES is the legacy placement/default index. Persisted formula indices require stable ordering or migration. World.bins holds delivered inputs, bin_meta preserves carcasses, pending records overflow and tank_tiles maps to the storage anchor. Inputs are consumed at the end of hands-on work. Orders can prefetch three batches, one carcass at a time. Old charcoal stacks convert to coal. Keep the Stonecutter ID for saves.

**Files:** sphincter/industry.py, industry_art.py, yard.py, tiles.py, world.py, jobs.py, save.py, haul.py, actions.py, furniture.py, art.py, workshop_art.py, render.py, ui.py, game.py, audio.py, workshop_demo.py, __init__.py, INDUSTRY.cmd, check_industry.py, check_haul.py, check_save.py, ArtPreviews, README.md, ROADMAP.md and PROJECT_BRIEF.md.

**Validation:** All eleven headless check scripts passed after fixes. Verified every recipe with preloaded inputs, automatic deliveries in the demo, interrupted and timed production across saves, tank limits, a simulated 0.4.0 migration and captured previews. No user playtest yet.

**Outstanding:** See ROADMAP.md checkpoint. Recipes and yields are provisional. No mixed recipe queue. Some goods have art only. The butcher table counts carcasses per order and the field action is retained. Stock totals exclude loose goods. No changes to real saves, roster or character schema.

---

### 2026-12-23T10:55:18-05:00 | v0.4.0 | ChatGPT

**Model:** GPT-6

**Component:** Industry planning and AI handoff

**Changes:** Recorded the user's [industry design decisions](ROADMAP.md#industry-design-decisions), covering stock visibility, indoor storage, workshop supplies, machine cues, recipes, fuel, liquids and deferred systems. Linked them from the brief. Documentation only. Stage order, game version, code and saves are unchanged.

**Files:** ROADMAP.md, PROJECT_BRIEF.md, AI_CHANGELOG.md

**Validation:** Compared the plan with the user's notes, the current version, station definitions and prior save handoff. No gameplay tests for documentation changes.

**Outstanding:** Resolve kiln consolidation, bread inputs, crude versus petrol and the advanced bench layout before implementing those features. Preserve old save data when merging coal and charcoal or renaming workshops.

---

### 2026-12-22 23:18 -05:00 | v0.4.0 | Claude

**Model:** claude-opus-5-6

**Component:** Saving, start screen, menus for workshops, storage and furniture

**Changes:**
- **Saving** (`sphincter/save.py`). F5, the Save button, or Save and exit. Each colony has its own file in `saves/` (ignored by git), and the save it replaces is kept as `.bak`. START.cmd lists saved colonies when there are any; a seed on the command line skips that. A loaded colony starts paused.
- A running job can't be saved. People restart the order they were on (`c.doing`), and `c.trade` remembers the tool they go back to. Anything new on `World`, `Colonist` or `Cart` gets its default when an older save is loaded. **Don't keep functions, generators or pygame surfaces on the world: they can't be saved.**
- Closing the window now asks first. Closing it a second time saves and exits.
- **Workshop menu:** 1, 5, 10 or 20 batches, until stopped, for one person or anyone (`w.order_who`). Orders add up. The panel from a left-click still replaces the order.
- **Storage and furniture menus:** choose what a container keeps, use a chair, table or bed, take it away. Shift + right-click works as before.
- A Storage button, and each container says what it holds.

**Files:** new `sphincter/save.py`, `check_save.py`; changed `sphincter/actions.py`, `yard.py`, `ui.py`, `game.py`, `jobs.py`, `colonist.py`, `world.py`, `__init__.py`, `zpySphincterTestGround.py`, `check_workshops.py`, `check_furniture.py`, `ROADMAP.md`, `PROJECT_BRIEF.md`

**Validation:** All ten check scripts passed, with `check_mechanics.py` on seeds 1, 2, 3, 5, 7 and 12. `check_save.py` saves busy colonies at 28 random moments and compares everything after loading. A stress test of random menu choices with saving and loading halfway ran on eight seeds without errors. Not playtested by the user.

**Outstanding:** Storage, furniture and workshops are still free and appear at once. No loading from inside the game, and no deleting of saves from the start screen.

---

### 2026-12-22 22:37 -05:00 | v0.3.0 | Claude

**Model:** claude-opus-5-6

**Component:** Hauling, carts, right-click menus and resources

**Changes:**
- **Carts wait and fill up.** Heavy loose things are pooled for a cart. It goes at 75% full, when nothing more fits, when a building or workshop is short of the material, when the player sends it, or after 30 s with nothing more coming. Amounts too small for a cart are carried by hand.
- A parked cart keeps its load (`cart.cargo`). Before, an interrupted load was dropped on the ground.
- **Right-click menus** (`sphincter/actions.py`) for pits, water, oil, hives, rubber trees, rock, trees, piles, animals and carts. Orders go to the selected person or to anyone. Shift + right-click skips the menu.
- **Amounts:** `world.requests` holds what is still to be collected at a source. Whoever does it fetches the tool, takes a cart if it is worth it, and puts their old tool back.
- Heavier units: a log is 10 kg (was 5), clay and sand 8 kg (was 1). A stone or limestone tile gives 2 (was 1).
- Beehives and rubber trees are about five times rarer.

**Files:** new `sphincter/actions.py`, `check_carts.py`; changed `sphincter/haul.py`, `jobs.py`, `colonist.py`, `world.py`, `game.py`, `ui.py`, `cart_art.py`, `tiles.py`, `resources.py`, `scenario.py`, `__init__.py`, `check_haul.py`, `ROADMAP.md`, `PROJECT_BRIEF.md`

**Validation:** All nine check scripts passed, with `check_mechanics.py` on seeds 1, 2, 3, 5, 7 and 12. A stress test made random menu choices on ten seeds (it found a crash when tipping out a cart being unloaded, now fixed and tested), and a scripted run of the real window loop had no errors. In a 5-minute test on three seeds, average cart load rose from about 10% to 83%. Not playtested by the user.

**Outstanding:** Builders and workshops still carry materials by hand, and strength doesn't affect carts yet. The user's request ended mid-sentence ("Right-click the"), so something may be missing.

---

### 2026-12-22 22:11 -05:00 | v0.02 | Claude

**Model:** claude-opus-5-6

**Component:** Game design

**Changes:**
- The user asked for a job priority screen, a job list screen and two held items, early in the build. Added as Stage 2a.
- The old "work table" in Stage 5 moved into Stage 2a. Stage 5 keeps a daily schedule by the hour, because it needs day and night.

**Files:** `ROADMAP.md`, `PROJECT_BRIEF.md`

**Validation:** Reread. No code changed.

**Outstanding:** Carts are used for tiny loads (wheelbarrow 14% full, handcart 7% in a 5-minute test on three maps). Claude suggested fixes, and the user hasn't decided yet.

---

### 2026-12-22 22:05 -05:00 | v0.02 | Claude

**Model:** claude-opus-5-6

**Component:** Game design

**Changes:**
- The user asked for bio breaks, with the waste stored and used to fertilize soil. This expands the short notes already in the roadmap.
- Outhouse in Stage 4, bio breaks and manure in Stage 5, compost and fertilizer in Stage 10.

**Files:** `ROADMAP.md`

**Validation:** Reread. No code changed.

**Outstanding:** None

---

### 2026-12-22 21:59 -05:00 | v0.02 | Claude

**Model:** claude-opus-5-6

**Component:** Game design

**Changes:**
- The user decided that the Sphincter sometimes lets out a random person instead of a horde. The player can recruit them or turn them away.
- A first version of this belongs to Stage 3 of the roadmap.

**Files:** `ROADMAP.md`, `PROJECT_BRIEF.md`

**Validation:** Reread. No code changed.

**Outstanding:** How often newcomers come, and whether one can arrive in the first week.

---

### 2026-12-22 21:55 -05:00 | v0.02 | Claude

**Model:** claude-opus-5-6

**Component:** Project documentation

**Changes:**
- Filled in `PROJECT_BRIEF.md`, which was a blank template.
- Replaced the three fictional example entries in this file with the real history below.
- Removed stray backslashes and extra blank lines from `00_AI_READ_FIRST.md` and this file. The rules' wording is unchanged.
- **This file is now the one to log in.** `CHANGELOG.md` stays as the history up to 0.02, with a note at its top.

**Files:** `PROJECT_BRIEF.md`, `AI_CHANGELOG.md`, `00_AI_READ_FIRST.md`, `CHANGELOG.md`

**Validation:** File names and facts in the brief were compared with the project. No code changed, so the game checks were not run.

**Outstanding:**
- `README.md` still says the first horde comes on day 7, but the user agreed to day 14.
- The main folder is crowded. Moving the checks and demo launchers needs the user's approval, path fixes and a retest.
- `Industry.png` and `Industry.pdf` are in the main folder. The user said to leave them for now.
- Use three-part versions from now on. 0.02 counts as 0.2.0, so the next feature release is 0.3.0.
- Nothing after the first commit (3ce395a) is in git. Ask the user before committing.

---

### 2026-12-22 11:56 -05:00 | v0.02 | Claude

**Model:** claude-opus-5-6

**Component:** Game design (`ROADMAP.md`)

**Changes:**
- Added "The game in one page", with the world, tone, loop, death and ending agreed with the user.
- Moved a small first horde up to Stage 3, and made the first week free of hordes.
- Removed the winning finale. The game gets harder until the colony is overrun.

**Files:** `ROADMAP.md`, `CHANGELOG.md`

**Validation:** Reread, with stage numbers and references checked. No code changed.

**Outstanding:** Do newcomers replace the dead? Does home keep running during an expedition?

---

### 2026-12-20 13:08 -05:00 | v0.02 | Claude

**Model:** claude-opus-5-5

**Component:** Work, exhaustion and animals

**Changes:**
- Tasks take longer, so colonists spend more time working and less time idle.
- Worn-out colonists stop, wipe their sweat and recharge. Hard work raises strength, stamina and recovery.
- Fixed a freeze caused by cornered animals searching for an escape every frame.
- Replaced `ROADMAP.md` with the merged roadmap and added the Sphincter as an off-map portal.

**Files:** Listed in `CHANGELOG.md` under 0.02

**Validation:** All eight check scripts passed, and `check_mechanics.py` passed on seeds 1, 2, 3, 5, 7 and 12. Not playtested by the user.

**Outstanding:** Someone who gets up next to a bear is knocked down again straight away.

---

### 2026-12-16 to 2026-12-18 (times not recorded) | v0.01 | ChatGPT

**Model:** Unknown

**Component:** Building, workshops, vehicles, wildlife and character creator

**Changes:**
- Summary written by Claude on 2026-12-20 from the code and file dates. ChatGPT, please correct anything that is wrong.
- Details are in `CHANGELOG.md` under 0.01.

**Files:** Not recorded at the time

**Validation:** Not recorded at the time. All eight check scripts passed when Claude ran them on 2026-12-20, before changing anything.

**Outstanding:** Unknown

---

**Earlier work:** v0.1.0 to v0.5.0 (2026-12-13, Claude) is in `CHANGELOG.md`. Version numbers restarted at 0.01 after that.

---

## CHANGELOG MAINTENANCE

1. Add new entries at the top of DEVELOPMENT HISTORY.
2. Record only completed work or clearly identify incomplete changes.
3. Preserve previous entries.
4. Use accurate timestamps and identify the responsible assistant.
5. Update project versions when appropriate.
6. Log significant modifications even when no version increment occurs.
7. Keep descriptions short but technically informative.
8. Reference associated Git commits when available.

The purpose of this file is to maintain development continuity between independent AI sessions.

