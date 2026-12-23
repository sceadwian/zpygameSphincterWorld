# PROJECT BRIEF

**Project:** Sphincter World

**Current Version:** 0.5.0

**Status:** Development (mechanics test ground, not a full game yet)

**Last Updated:** 2026-12-23

**Last Updated By:** ChatGPT

---

## 1. PROJECT PURPOSE

A funny, crude 2D colony simulation. The universe eats everything, and whatever it can't digest comes out of the Sphincter, including your colonists. You build a base and survive growing hordes for as long as you can.

## 2. CORE FUNCTIONALITY

- Mining, chopping, farming, hunting, butchering and hauling on a 250 × 250 map
- Construction, 23 work stations, furniture, storage and hand vehicles
- Inventory (I), recipe selection, workshop supplies, industrial tanks and the INDUSTRY.cmd demo
- Weighty combat with knockback and gore, wildlife, injuries, exhaustion and attribute growth
- Carts that wait by the work until 75% full, and right-click menus for ordering work by the amount
- A character creator for the crew's looks

## 3. TECHNICAL ARCHITECTURE

**Language:** Python 3.11

**Framework:** pygame 2.6.1

**Application Entry Point:** `START.cmd`, which runs `zpySphincterTestGround.py`

**Data Storage:** CSV roster (read only) and `my_crew.json` (crew looks). Colonies are saved in `saves/`, one file each (see `sphincter/save.py`).

**External Dependencies:** pygame only. Ask the user before adding any other.

**Platform:** Windows

The simulation uses a fixed 1/60 s step and jobs are generators. Drawing and effects only read the world and never change it.

## 4. PROJECT STRUCTURE

| Location | Purpose |
|---|---|
| `sphincter/` | All game source code |
| `toons/` | Character roster and its schema |
| `ArtPreviews/` | Preview pictures |
| `check_*.py` | Automatic checks, run without a window |
| `START.cmd` | Starts the game |
| Other `.cmd` files | Demos and the character creator |
| `ROADMAP.md` | Agreed design and build order |
| `CHANGELOG.md` | History up to 0.02 |

## 5. IMPORTANT DESIGN DECISIONS

- The design is settled in `ROADMAP.md`, under "The game in one page" and "Decided".
- No hordes in the first week. The first comes on day 14, then one every seven days.
- Death is permanent unless a colleague treats the wounded in time. The game can't be won.
- The Sphincter sometimes lets out a person instead of a horde, and the player may recruit them.
- The Sphincter is never on the home map. Hordes walk in from the map edge.
- Tasks are long on purpose, so colonists rarely stand idle (`WORK_PACE` in `sphincter/config.py`).
- Suggest changes to the user first, and edit after a clear yes.
- Original art only. Deep lows are cut from every sound, and screen shake is off by default.

## 6. DATABASES AND SHARED RESOURCES

**Universal Character Database:** Yes

**Database Location:** `toons/universal_characters_master.csv`

**Schema Documentation:** `toons/universal_character_schema.md`

**Database Relationship:** Local copy, never edited by this project

**Important Compatibility Requirements:** Accept schema 1.0 and 1.1 rows, and identify people by `character_id`. The game doesn't use the `religion` column for now.

## 7. CURRENT DEVELOPMENT STATE

**Working:**
- Everything in section 2

**In Progress:**
- Designing the game on paper, one topic at a time
- See [Industry design decisions](ROADMAP.md#industry-design-decisions) for the agreed direction, recipes and open questions. See the 0.5.0 checkpoint there for implemented features and limits.

**Known Issues:**
- Someone who gets up next to a bear is knocked down again straight away.
- `README.md` still puts the first horde on day 7. `ROADMAP.md` (day 14) is right.
- The main folder is crowded. Moving the checks and demo launchers needs the user's approval.
- The user hasn't playtested 0.02, 0.3.0 or 0.4.0 yet, and most of the project isn't committed to git.

## 8. NEXT DEVELOPMENT PRIORITIES

1. Agree what a typical day looks like, the next design topic.
2. Decide what home does during an expedition.
3. Stage 1 of the roadmap: the feel pass.
4. Stage 2a: the priority screen, the job list and holding two items.

---

### MAINTENANCE RULES

Keep this document short, technically accurate, and current.

Update it when significant project changes occur.

Do not record historical development details here; use `AI_CHANGELOG.md`.

Remove outdated information rather than allowing contradictory descriptions to accumulate.

**Target length: 300–600 words whenever practical.**
