"""Headless check of the test-ground mechanics (no window, no sound, no files written unless asked).

  .venv\Scripts\python.exe check_mechanics.py [seed] [--previews FOLDER]

Runs one world through: taking tools in hand (everyone starts empty-handed), mining marked rock with the
pickaxe and chopping trees with the axe (hauling stone and wood), a corn field (till with the hoe, fetch
seed from the sack, sow, grow, harvest, store), a deer hunt with the rifle (shoot, carry the carcass home),
butchering it with the knife into meat and leather, a knife hunt (stalk and stab; it may fail), and the
weight of a hit: the sledgehammer on the training dummy (hit-stop, knocked into the air and spun, blood on
the swinger's shirt, the dummy back up and home again), and exhaustion (a worn-out miner stops, pants,
wipes the sweat off until the stamina is back, then goes on; hard work has raised attributes). Prints what happened and fails loudly
if a step does not finish. With --previews it saves PNG snapshots of the moments worth looking at.
"""
import math
import os
import sys

os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT', '1')

import pygame  # noqa: E402

from sphincter import scenario  # noqa: E402
from sphincter.render import Camera, Renderer  # noqa: E402
from sphincter.tiles import ROCKS, SOIL, FLOOR  # noqa: E402


def stored(w, kind):
    return sum(st.count for i, st in w.items.items() if st.kind == kind and i in w.stockpile)


def run_until(w, cond, seconds, on_step=None):
    steps = int(seconds * 60)
    for k in range(steps):
        w.step()
        if on_step:
            on_step(w)
        if cond(w):
            return w.time
    return None


class Shots:
    def __init__(self, folder):
        self.folder = folder
        self.taken = set()
        if folder:
            os.makedirs(folder, exist_ok=True)
            self.surf = pygame.Surface((1100, 640))
            self.renderer = Renderer()

    def take(self, w, name, cx, cy, zoom=2.2, selected=None):
        if not self.folder or name in self.taken:
            return
        self.taken.add(name)
        cam = Camera(*self.surf.get_size())
        cam.zoom = zoom
        cam.center_on(cx, cy)
        self.renderer.draw(self.surf, w, cam, w.time, selected)
        pygame.image.save(self.surf, os.path.join(self.folder, name + '.png'))


def main():
    seed = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 1
    folder = sys.argv[sys.argv.index('--previews') + 1] if '--previews' in sys.argv else None
    pygame.init()
    pygame.display.set_mode((1, 1))
    shots = Shots(folder)
    w = scenario.build(seed)
    print(w.log[-1])
    for c in w.colonists:
        print(f'  {c.short:4} {c.name:28} {c.species:9} str {c.attr["strength"]:2} sta {c.attr["stamina"]:2} '
              f'lea {c.attr["learning"]:2}  carry {c.capacity_kg():.0f} kg, {c.capacity("stone")} stone')
    shots.take(w, '00_start', w.start[0] - 3, w.start[1], zoom=1.0)
    shots.take(w, '00b_overview', w.start[0], w.start[1], zoom=.3)
    ok = True
    # Attacking animals would knock the crew out mid-step; check_resources.py tests them.
    w.deer[:] = [d for d in w.deer if d.species not in ('bear', 'boar', 'bison')]

    # 0. Tools: nobody holds one; give the pickaxe, axe and rifle out from the stockpile.
    assert all(c.hand is None for c in w.colonists)
    for c, tool in zip(w.colonists, ('pickaxe', 'axe', 'rifle')):
        c.give_order(w, 'equip', tool)
    t = run_until(w, lambda w: [c.hand for c in w.colonists] == ['pickaxe', 'axe', 'rifle'], 40)
    print('Tools: pickaxe, axe and rifle taken in hand' + (f' by {t:.0f} s' if t else ' - NOT FINISHED'))
    ok &= t is not None
    shots.take(w, '00c_tools_in_hand', w.colonists[0].x, w.colonists[0].y - .5)

    # 1. Mining: the four rock tiles nearest the start that touch open ground; chopping: three trees.
    sx, sy = w.start
    trees = sorted(w.trees, key=lambda i: math.hypot(w.xy(i)[0] - sx, w.xy(i)[1] - sy))[:3]
    w.chop_marks.update(trees)
    wood0 = stored(w, 'wood')
    face = sorted((i for i in range(w.w * w.h) if w.tiles[i] in ROCKS and w.stand_tiles(*w.xy(i))),
                  key=lambda i: math.hypot(w.xy(i)[0] - sx, w.xy(i)[1] - sy))[:4]
    w.mine_marks.update(face)
    stone0 = sum(stored(w, k) for k in ('stone', 'limestone', 'iron_ore', 'coal', 'copper_ore'))

    def mining_shot(w):
        for c in w.colonists:
            if c.anim == 'swing' and .5 < c.anim_t < .6:
                shots.take(w, '01_mining_swing', c.x + 1, c.y - .5, selected=c)
            if c.anim == 'wipe' and .3 < c.anim_t < .5:
                shots.take(w, '01b_catching_breath', c.x, c.y - .5, selected=c)
            if c.carry and c.carry.kind in ('stone', 'limestone') and c.moving:
                shots.take(w, '02_carrying_stone', c.x, c.y - .5, selected=c)
            if c.tool == 'axe' and c.anim == 'swing' and .62 < c.anim_t < .7:
                shots.take(w, '02b_chopping', c.x + .5, c.y - .8, selected=c)
        if w.falling and w.falling[0]['t'] > .7:
            x, y = w.xy(w.falling[0]['i'])
            shots.take(w, '02c_timber', x + .5, y - .5)

    rocks = ('stone', 'limestone', 'iron_ore', 'coal', 'copper_ore')
    t = run_until(w, lambda w: all(w.tiles[i] == FLOOR for i in face) and not any(
        st.kind in rocks and i not in w.stockpile for i, st in w.items.items()) and not any(
        c.carry and c.carry.kind in rocks for c in w.colonists) and not any(i in w.trees for i in trees) and not any(
        st.kind == 'wood' and i not in w.stockpile for i, st in w.items.items()) and not any(
        c.carry and c.carry.kind == 'wood' for c in w.colonists), 480, mining_shot)
    got = sum(stored(w, k) for k in ('stone', 'limestone', 'iron_ore', 'coal', 'copper_ore')) - stone0
    print(f'Mining: 4 tiles dug and {got} pieces stored' + (f' by {t:.0f} s' if t else ' - NOT FINISHED'))
    print(f'Chopping: 3 trees felled and {stored(w, "wood") - wood0} wood stored' + ('' if t else ' - NOT FINISHED'))
    ok &= t is not None

    # 2. Farming: six soil tiles nearest the start become a field.
    soil = sorted((i for i in range(w.w * w.h) if w.tiles[i] == SOIL and i not in w.trees),
                  key=lambda i: math.hypot(w.xy(i)[0] - sx, w.xy(i)[1] - sy))[:6]
    w.fields.update(soil)
    corn0 = stored(w, 'corn')
    w.colonists[0].give_order(w, 'equip', 'hoe')       # the miner swaps the pickaxe for the hoe

    def farm_shot(w):
        for c in w.colonists:
            if c.anim == 'kneel':
                shots.take(w, '03_sowing', c.x, c.y - .5, selected=c)
            if c.tool == 'hoe' and c.anim == 'swing' and c.anim_t > .6:
                shots.take(w, '02d_tilling', c.x, c.y - .5, selected=c)
            if c.anim == 'pull' and c.anim_t > .3:
                shots.take(w, '05_harvesting', c.x, c.y - .5, selected=c)
        grown = [cr.growth for cr in w.crops.values()]
        if grown and min(grown) > .55:
            x, y = w.xy(soil[0])
            shots.take(w, '04_corn_growing', x, y, zoom=2.4)
        if grown and min(grown) >= 1.0:
            x, y = w.xy(soil[0])
            shots.take(w, '04b_corn_ripe', x, y, zoom=2.4)

    t = run_until(w, lambda w: len(w.crops) == 6, 240, farm_shot)
    print(f'Farming: {len(w.tilled & set(soil))} tiles tilled with the hoe, 6 sown' + (f' by {t:.0f} s' if t else ' - NOT FINISHED'))
    ok &= t is not None
    w.fields.difference_update(set(w.fields) - set(soil))
    # Farmers replant the first tiles while the last are still being picked, so count the corn rather than
    # waiting for an empty field.
    t = run_until(w, lambda w: stored(w, 'corn') - corn0 >= 24, 300, farm_shot)
    print(f'Farming: harvested and stored {stored(w, "corn") - corn0} corn' + (f' by {t:.0f} s' if t else ' - NOT FINISHED'))
    ok &= t is not None
    w.fields.clear()

    # 3. Hunting: mark the stag.
    stag = next(d for d in w.deer if d.stag)
    stag.hunt_mark = True
    shots_fired = [0]

    def hunt_shot(w):
        for c in w.colonists:
            if c.anim == 'aim' and c.anim_t > .8:
                shots.take(w, '06_aiming', (c.x + stag.x) / 2, (c.y + stag.y) / 2 - .5, zoom=1.6, selected=c)
            if c.anim == 'bolt' and .45 < c.anim_t < .6:
                shots.take(w, '07b_bolt_and_shell', c.x, c.y - .5, zoom=2.4, selected=c)
            if c.carry and c.carry.kind == 'deer_carcass' and c.moving:
                shots.take(w, '09_carrying_carcass', c.x, c.y - .5, selected=c)
        if w.bullets:
            b = w.bullets[0]
            shots_fired[0] = max(shots_fired[0], 1)
            if b.frac > .4:
                shots.take(w, '07_shot_in_flight', (b.x0 + b.x1) / 2, (b.y0 + b.y1) / 2 - .5, zoom=1.6)
        if not stag.alive and stag.fall > .9:
            shots.take(w, '08_deer_down', stag.x, stag.y - .3, zoom=2.4)

    t = run_until(w, lambda w: stored(w, 'deer_carcass') >= 1, 240, hunt_shot)
    fired = sum(c.shots for c in w.colonists)
    print(f'Hunting: {fired} shots, carcass stored' + (f' by {t:.0f} s' if t else ' - NOT FINISHED'))
    ok &= t is not None

    # 4. Butchering: the axe-holder swaps the axe for the knife and cuts up the carcass.
    butcher = w.colonists[1]
    butcher.give_order(w, 'equip', 'knife')

    def butcher_shot(w):
        if butcher.anim == 'butcher' and butcher.anim_t > .4:
            shots.take(w, '10_butchering', butcher.x, butcher.y - .5, selected=butcher)

    t = run_until(w, lambda w: stored(w, 'meat') > 0 and stored(w, 'leather') > 0 and stored(w, 'deer_carcass') == 0
                  and not any(c.carry for c in w.colonists), 180, butcher_shot)
    print(f'Butchering: knife taken (axe left on the stockpile: {stored(w, "axe") == 1}), '
          f'{stored(w, "meat")} meat and {stored(w, "leather")} leather stored' + (f' by {t:.0f} s' if t else ' - NOT FINISHED'))
    ok &= t is not None and butcher.hand == 'knife' and stored(w, 'axe') == 1

    # 5. Knife hunt: the rifle-holder stands down; the knife-holder stalks the nearest deer.
    w.colonists[2].enabled.discard('Tool work')
    # A real deer: the tame animals let people walk right up, so there would be nothing to stalk.
    prey = min((d for d in w.deer if d.species == 'deer'), key=lambda d: math.hypot(d.x - butcher.x, d.y - butcher.y))
    prey.hunt_mark = True
    seen = {'sneak': 0, 'stab': 0}

    def knife_shot(w):
        if butcher.anim in seen:
            seen[butcher.anim] += 1
        if butcher.anim == 'sneak':
            shots.take(w, '11_stalking', (butcher.x + prey.x) / 2, (butcher.y + prey.y) / 2 - .5, zoom=2.0, selected=butcher)
        if butcher.anim == 'stab' and butcher.anim_t > .3:
            shots.take(w, '12_stab', butcher.x, butcher.y - .5, zoom=2.4, selected=butcher)

    meat0 = stored(w, 'meat')
    t = run_until(w, lambda w: not prey.alive and stored(w, 'meat') > meat0 and not any(c.carry for c in w.colonists),
                  200, knife_shot)
    print(f'Knife hunt: {"KILLED and butchered" if t else "no kill (it is a try)"}; stalked {seen["sneak"] / 60:.0f} s, '
          f'stab frames {seen["stab"]}')
    ok &= seen['sneak'] > 0 and seen['stab'] > 0

    # 6. Weight of a hit: the rifle-holder swaps to the sledgehammer and beats the training dummy.
    smash = w.colonists[2]
    smash.enabled.add('Tool work')
    for c in w.colonists[:2]:
        c.enabled.discard('Tool work')
    for d in w.deer:
        d.hunt_mark = False
    dummy = w.dummies[0]
    smash.give_order(w, 'equip', 'sledgehammer')
    run_until(w, lambda w: smash.hand == 'sledgehammer', 90)
    dummy.hunt_mark = True
    hw = {'freeze': 0, 'z': 0.0, 'spin': 0.0, 'words': set(), 'downs': 0, 'was': True}

    def hit_shot(w):
        hw['freeze'] = max(hw['freeze'], smash.freeze)
        hw['z'] = max(hw['z'], dummy.z)
        hw['spin'] = max(hw['spin'], abs(dummy.spin))
        hw['words'] |= {wd[2] for wd in w.fx.words}
        if hw['was'] and not dummy.alive:
            hw['downs'] += 1
        hw['was'] = dummy.alive
        if smash.anim == 'attack' and .3 < smash.anim_t < .45:
            shots.take(w, '13_windup', dummy.x - .6, dummy.y - .6, zoom=2.6, selected=smash)
        if dummy.freeze > 0:
            shots.take(w, '14_impact', dummy.x - .6, dummy.y - .6, zoom=2.6, selected=smash)
        if dummy.z > .5:
            shots.take(w, '15_tumble', dummy.x - 1, dummy.y - .6, zoom=2.6, selected=smash)

    t = run_until(w, lambda w: hw['downs'] >= 1, 120, hit_shot)
    dummy.hunt_mark = False
    t2 = run_until(w, lambda w: dummy.alive and math.hypot(dummy.x - dummy.home[0], dummy.y - dummy.home[1]) < .2
                   and dummy.z == 0 and abs((dummy.spin + 180) % 360 - 180) < 2, 30, hit_shot)
    print(f'Hit weight: sledgehammer on the dummy - knocked down {"at %.0f s" % t if t else "NEVER"}; hit-stop '
          f'{hw["freeze"]:.2f} s, flew {hw["z"]:.1f} tiles up, spun {hw["spin"]:.0f} deg, words {sorted(hw["words"])}, '
          f'shirt stain {smash.stain:.2f}, back up and home: {"yes" if t2 else "NO"}')
    ok &= bool(t and t2) and hw['freeze'] > .1 and hw['z'] > .3 and hw['spin'] > 90 and smash.stain > .3 \
        and bool(hw['words'])

    # 7. Exhaustion: a miner with almost no stamina left has to stop, recharge, and then carry on digging.
    miner = w.colonists[0]
    for c in w.colonists:
        c.enabled.clear()
    miner.give_order(w, 'equip', 'pickaxe')
    run_until(w, lambda w: miner.hand == 'pickaxe', 90)
    rock = min((i for i in range(w.w * w.h) if w.tiles[i] in ROCKS and w.stand_tiles(*w.xy(i))),
               key=lambda i: math.hypot(w.xy(i)[0] - miner.x, w.xy(i)[1] - miner.y))
    w.mine_marks.add(rock)
    miner.give_order(w, 'mine', rock)
    run_until(w, lambda w: miner.anim == 'swing', 60)
    miner.exertion = miner.stamina_limit() - 2
    expect = miner.recharge_seconds()
    rested = {'pant': 0, 'wipe': 0}
    trained0 = miner.trained['recovery']

    def rest_shot(w):
        if miner.anim in rested:
            rested[miner.anim] += 1
        if miner.anim == 'wipe' and .3 < miner.anim_t < .5:
            shots.take(w, '16_wiping_sweat', miner.x, miner.y - .5, zoom=2.6, selected=miner)

    t = run_until(w, lambda w: w.tiles[rock] == FLOOR, 120, rest_shot)
    took = (rested['pant'] + rested['wipe']) / 60
    print(f'Exhaustion: recharged for {took:.1f} s (expected {expect:.1f}), then finished the rock: {"yes" if t else "NO"}')
    ok &= t is not None and rested['wipe'] > 0 and abs(took - expect) < .5 and miner.trained['recovery'] > trained0
    grown = {c.short: {k: c.attr[k] - c.talent[k] for k in c.trained} for c in w.colonists}
    print('Attributes gained from hard work:', grown)
    ok &= any(sum(g.values()) > 0 for g in grown.values())
    for c in w.colonists:
        print(f'  {c.short:4} skills: ' + ', '.join(f'{k} {v:.1f}' for k, v in c.skills.items()))
    print('Log:', ' / '.join(w.log))
    if folder:
        print(f'Previews: {len(shots.taken)} saved to {folder}')
    print('ALL OK' if ok else 'SOME STEPS DID NOT FINISH')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
