"""The window: input, fixed-step simulation, sound and drawing."""
import math
import sys

import pygame

from . import creator
from . import VERSION, scenario, resources, yard, building, actions, save
from .tiles import CROPS
from .audio import Audio
from .config import WINDOW, SIM_DT, SPEEDS
from .render import Camera, Renderer
from .combat import MELEE
from .dummy import Dummy
from .effects import GORE_LEVELS
from .tiles import ROCKS, SOIL, GRASS, TOOLS
from .ui import UI, describe

PAN_SPEED = 700     # pixels per second


def deer_at(w, wx, wy):
    best = None
    for d in w.deer:
        if d.alive and abs(wx - d.x) < .8 and d.y - 1.0 < wy < d.y + .45:
            dist = math.hypot(wx - d.x, wy - (d.y - .4))
            if best is None or dist < best[0]:
                best = (dist, d)
    return best[1] if best else None


def dummy_at(w, wx, wy):
    for d in w.dummies:
        if abs(wx - d.x) < .5 and d.y - 1.15 < wy < d.y + .45:
            return d
    return None


def target_at(w, wx, wy):
    """A deer or a training dummy under the mouse."""
    return deer_at(w, wx, wy) or dummy_at(w, wx, wy)


def place_dummy(w, tx, ty):
    if not w.passable(tx, ty) or any(d.tile() == (tx, ty) for d in w.dummies):
        w.say('A dummy needs an open tile')
        return
    w.dummies.append(Dummy(w, tx, ty))
    w.say('A new training dummy. Mark it with 6 (Hunt) or right-click it with a knife, axe or sledgehammer.')


def cycle_gore(w):
    i = GORE_LEVELS.index(w.fx.gore)
    w.fx.gore = GORE_LEVELS[(i + 1) % len(GORE_LEVELS)]
    w.say(f'Gore: {w.fx.gore}')


def punch_view(screen, w, cam, shake):
    """After a heavy hit the view jumps in a touch toward the impact (the camera punch). With screen shake on,
    it also kicks a few pixels the way the blow went."""
    p = w.fx.punch
    if p <= .01:
        return
    vw, vh = screen.get_size()
    zoom = 1 + .05 * p
    px, py = cam.to_screen(*w.fx.punch_at)
    px, py = min(max(px, 0), vw), min(max(py, 0), vh)
    cw, ch = vw / zoom, vh / zoom
    rx, ry = px - (px / vw) * cw, py - (py / vh) * ch
    if shake:
        kx, ky = w.fx.kick
        rx -= kx * p * 6 * math.sin(p * 40)
        ry -= ky * p * 6 * math.sin(p * 40)
    rx, ry = min(max(rx, 0), vw - cw), min(max(ry, 0), vh - ch)
    part = screen.subsurface(pygame.Rect(int(rx), int(ry), int(cw), int(ch))).copy()
    screen.blit(pygame.transform.scale(part, (vw, vh)), (0, 0))


def colonist_at(w, wx, wy):
    for c in w.colonists:
        if c.furniture is not None:
            x,y = w.xy(c.furniture)
            vertical = w.turns.get(c.furniture,0)%2
            extra = yard.width(w.fixtures[c.furniture])-1
            if x<=wx<x+1+extra*(1-vertical) and y-.35<=wy<y+1+extra*vertical:
                return c
            continue
        if abs(wx - c.x) < .45 and c.y - 1.15 < wy < c.y + .4:
            return c
    return None


def spawn_near_view(w, cam):
    """A new herd on the meadow nearest the middle of the screen."""
    cx, cy = cam.to_world(cam.view_w / 2, cam.view_h / 2)
    meadow = min(w.meadows, key=lambda m: math.hypot(m[0] - cx, m[1] - cy))
    scenario.spawn_herd(w, 3, meadow)


def apply_rect(w, tool, a, b):
    (ax, ay), (bx, by) = a, b
    count = 0
    for ty in range(min(ay, by), max(ay, by) + 1):
        for tx in range(min(ax, bx), max(ax, bx) + 1):
            if not w.inside(tx, ty):
                continue
            i = w.idx(tx, ty)
            if tool=='cancel' and building.remove(w,i,plans_only=True):
                count += 1
                continue
            if i in w.fixtures or (tool in ('field','stockpile') and (i in w.layers[1] or (1,i) in w.sites)):
                continue
            if tool == 'mine' and w.tiles[i] in ROCKS and i not in w.mine_marks:
                w.mine_marks.add(i)
                w.unreachable.pop(('tile', i), None)
                count += 1
            elif tool == 'chop' and i in w.trees and i not in w.chop_marks:
                w.chop_marks.add(i)
                w.unreachable.pop(('tree', i), None)
                count += 1
            elif tool == 'field' and w.tiles[i] in (SOIL, GRASS) and i not in w.trees and i not in w.stockpile and i not in w.sources:
                if i not in w.fields:
                    w.fields.add(i)
                    w.field_types[i] = w.active_crop
                    count += 1
            elif tool == 'stockpile' and i not in w.sources and w.passable(tx, ty) and i not in w.fields:
                if i not in w.stockpile:
                    w.stockpile.add(i)
                    count += 1
            elif tool == 'cancel':
                if i in w.mine_marks or i in w.chop_marks or i in w.fields or i in w.stockpile:
                    count += 1
                w.mine_marks.discard(i)
                w.chop_marks.discard(i)
                w.fields.discard(i)
                w.field_types.pop(i,None)
                w.stockpile.discard(i)
    if tool == 'cancel':
        for d in w.deer + w.dummies:
            if min(ax, bx) <= d.x < max(ax, bx) + 1 and min(ay, by) <= d.y < max(ay, by) + 1:
                d.hunt_mark = False
    if tool == 'field' and count == 0:
        w.say('Fields go on open grass or soil (brown soil grows crops faster).')
    elif tool == 'field' and not any(c.hand == 'hoe' for c in w.colonists):
        w.say('Field planned. Give someone the hoe (Main hand) to till it before sowing.')
    return count


def right_click(w, c, wx, wy):
    """A direct order for the selected colonist."""
    d = target_at(w, wx, wy)
    if d is not None:
        if getattr(d, 'is_dummy', False):
            if c.hand not in MELEE:
                w.say(f'{c.short} needs a knife, axe or sledgehammer for the dummy')
                return
            c.give_order(w, 'attack', d)
            w.say(f'{c.short}: having a go at the training dummy')
            return
        if d.species in ('cow','goat') and c.hand=='bucket':
            c.give_order(w,'milk',d)
            return
        c.give_order(w, 'hunt', d)
        w.say(f'{c.short}: hunting the {d.label}')
        return
    tx, ty = int(wx), int(wy)
    if not w.inside(tx, ty):
        return
    i = w.idx(tx, ty)
    if i in w.fixtures:
        yard.use(w,c,i)
    elif w.tiles[i] in ROCKS:
        w.mine_marks.add(i)
        w.unreachable.pop(('tile', i), None)
        c.give_order(w, 'mine', i)
    elif i in w.items and w.items[i].kind == 'deer_carcass' and c.hand == 'knife':
        c.give_order(w, 'butcher', i)
    elif i in w.items and w.items[i].kind in TOOLS:
        c.give_order(w, 'equip', w.items[i].kind)
    elif w.source(i):
        c.give_order(w, 'gather', i)
    elif i in w.trees:
        w.chop_marks.add(i)
        w.unreachable.pop(('tree', i), None)
        c.give_order(w, 'chop', i)
    elif i in w.items:
        c.give_order(w, 'haul', i)
    elif i in w.crops and w.crops[i].ripe:
        c.give_order(w, 'harvest', i)
    elif w.needs_sowing(i):
        c.give_order(w, 'sow', i)
    elif w.passable(tx, ty):
        c.give_order(w, 'move', (tx, ty))


def run(seed=1, test_drive=False, cabin_demo=False, create_crew=False, workshop_demo=False, home_demo=False, resume=False):
    pygame.init()
    screen = pygame.display.set_mode(WINDOW, pygame.RESIZABLE)
    pygame.display.set_caption(f'Sphincter World {VERSION} - mechanics test ground')
    audio = Audio(pygame)
    ui = UI()
    w, view, file = None, {}, None          # file: where this colony is saved, once it has been
    notice = ''
    while resume and w is None:
        colonies = save.saved()
        if not colonies:
            break
        choice = ui.choose_colony(screen, colonies, notice)
        if choice == 'quit':
            pygame.quit()
            return
        if choice == 'new':
            break
        try:
            w, view, older = save.read(choice)
            file = choice
            w.say('The last save was damaged, so this is the one before it.' if older else 'Welcome back')
        except Exception as error:          # a damaged file must not stop the others from opening
            notice = f'That colony could not be opened ({type(error).__name__})'
    if w is None:
        w = scenario.build(seed)
        building.starter(w)
    if file is None and not test_drive and not cabin_demo:
        try:
            loaded = creator.load(w.colonists)
        except (OSError,ValueError,KeyError,TypeError,AttributeError):
            loaded = False
            w.say('Could not load my_crew.json. Using the default crew.')
        if create_crew:
            if not loaded:
                creator.starters(w.colonists)
            if creator.Editor(w.colonists).run(screen) != 'saved':
                pygame.quit()
                return
        if loaded or create_crew:
            w.log.clear()
            w.say('Crew ready - ' + ', '.join(c.name for c in w.colonists))
    cam = Camera(*screen.get_size())
    sx, sy = w.start
    cam.center_on(sx - 4, sy)
    renderer = Renderer()
    ui.layout(screen.get_size(), w)
    state = {'tool': 'select', 'paused': False, 'speed': 0, 'muted': False, 'pixel': False, 'shake': False,
             'selected': w.colonists[0] if w.colonists else None, 'hover_text': ''}
    if view:
        cam.zoom = view['zoom']
        cam.center_on(*view['at'])
        state['selected'] = w.colonists[view['selected']] if view['selected'] is not None else None
        state['speed'] = view['speed']
        state['paused'] = True              # look around first
    if create_crew or file:
        ui.show_help = False
    if workshop_demo or home_demo:
        from . import workshop_demo as workshop
        workshop.layout(w,cam,home_demo)
        if home_demo=='industry':
            ui.stock_open=True
        ui.show_help = False
        state['selected'] = None
    if cabin_demo:
        from . import cabin
        cabin.layout(w,cam)
        ui.show_help = False
        state['selected'] = None
        state['speed'] = 1
    if test_drive:
        scenario.test_drive(w,cam)
        ui.show_help = False
        state['selected'] = None
    clock = pygame.time.Clock()
    acc = 0.0
    now = 0.0
    drag = None          # (tool, start tile)
    panning = None
    running = True

    def store():
        """Saves the colony. True if it worked."""
        nonlocal file
        path = file or save.new_file()
        chosen = state['selected']
        try:
            save.write(w, path, dict(at=cam.to_world(cam.view_w/2, cam.view_h/2), zoom=cam.zoom, speed=state['speed'],
                                     selected=w.colonists.index(chosen) if chosen in w.colonists else None))
        except Exception as error:          # disk full, folder locked...: say so and keep playing
            w.say(f'NOT SAVED: {type(error).__name__}: {error}'[:110])
            return False
        file = path
        w.say('Colony saved')
        return True

    def leave():
        """Asks first. True when the game should close."""
        choice = ui.confirm_exit(screen)
        clock.tick()
        return store() if choice == 'save' else choice

    def customize():
        nonlocal running, drag, panning, acc
        drag = panning = None
        ui.show_help = False
        w.architect = False
        w.plan = None
        index = w.colonists.index(state['selected']) if state['selected'] else 0
        result = creator.Editor(w.colonists,index).run(screen)
        if result == 'quit':
            running = False
        if result == 'saved':
            w.say('Crew saved. Skills and current work kept.')
        ui.layout(screen.get_size(),w)
        clock.tick()
        acc = 0.

    def roofs():
        if w.architect or w.plan:
            w.architect = False
            w.plan = None
            w.show_roofs = True
        else:
            w.show_roofs = not w.show_roofs

    def place(name):
        nonlocal drag
        drag = None
        ui.show_help = w.architect = False
        state['tool'] = 'select'
        w.plan = {'Industry':'Workbench','Furniture':'Chair','Storage':'Shelf','Workshops':'Chopping block','Done':None}.get(name,name)

    def cycle_crop():
        crops = list(CROPS)
        w.plan = None
        w.architect = False
        w.active_crop = crops[(crops.index(w.active_crop)+1)%len(crops)]
        ui.layout(screen.get_size(), w)
        state['tool'] = 'field'

    def architect(choice):
        nonlocal drag
        drag = None
        ui.show_help = False
        w.plan = None
        state['tool'] = 'select'
        if choice=='Toggle':
            w.architect = not w.architect
        elif choice=='Material':
            names = list(building.OPTIONS[w.design.kind])
            w.design = building.Site(w.design.kind,names[(names.index(w.design.mat)+1)%len(names)])
        else:
            w.design = building.Site(choice,next(iter(building.OPTIONS[choice])))

    while running:
        real_dt = min(.1, clock.tick(60) / 1000)
        now += real_dt
        mx, my = pygame.mouse.get_pos()
        wx, wy = cam.to_world(mx, my)
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                if leave():
                    running = False
                    break
            elif ev.type == pygame.VIDEORESIZE:
                ui.layout(screen.get_size(), w)
            elif ev.type == pygame.KEYDOWN:
                k = ev.key
                if k==pygame.K_i:
                    ui.show_help = False
                    ui.inventory_click('toggle')
                elif k==pygame.K_ESCAPE and ui.menu:
                    ui.menu = None
                elif k==pygame.K_ESCAPE and ui.station is not None:
                    ui.station = None
                elif k==pygame.K_ESCAPE and ui.stock_open:
                    ui.stock_open=False
                elif k == pygame.K_F5:
                    store()
                elif k == pygame.K_F2:
                    customize()
                elif k == pygame.K_j:
                    architect('Toggle')
                elif k == pygame.K_y:
                    roofs()
                elif k == pygame.K_TAB and w.architect:
                    architect('Material')
                elif k == pygame.K_ESCAPE and w.architect:
                    architect('Toggle')
                elif k == pygame.K_p:
                    w.architect = False
                    drag = None
                    plans = (None,) + yard.PLANS + ('Remove',)
                    place(plans[(plans.index(w.plan)+1)%len(plans)])
                    state['tool'] = 'select'
                elif k == pygame.K_ESCAPE and w.plan:
                    w.plan = None
                elif k == pygame.K_ESCAPE:
                    if ui.show_help:
                        ui.show_help = False
                    elif state['tool'] != 'select':
                        state['tool'] = 'select'
                    else:
                        state['selected'] = None
                elif k == pygame.K_SPACE:
                    state['paused'] = not state['paused']
                elif k in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                    state['paused'] = False
                    state['speed'] = min(len(SPEEDS) - 1, state['speed'] + 1)
                elif k in (pygame.K_MINUS, pygame.K_KP_MINUS):
                    state['speed'] = max(0, state['speed'] - 1)
                elif pygame.K_1 <= k <= pygame.K_7:
                    w.architect = False
                    drag = None
                    w.plan = None
                    state['tool'] = ('select', 'mine', 'chop', 'field', 'stockpile', 'hunt', 'cancel')[k - pygame.K_1]
                elif k in (pygame.K_t,pygame.K_x) and state['selected']:
                    c = state['selected']
                    if k == pygame.K_x:
                        c.manual = False
                        c.order = None
                        c.cancel(w)
                    else:
                        n = (w.carts.index(c.cart)+1) if c.cart else 0
                        for cart in w.carts[n:] + w.carts[:n]:
                            if not cart.driver and w.free(('cart',cart.name),c):
                                c.give_order(w,'drive',cart)
                                break
                        else:
                            w.say('All vehicles busy')
                elif k == pygame.K_r and w.plan in yard.furniture.HINTS:
                    w.rotation = (w.rotation+1)%4
                elif k == pygame.K_r:
                    resources.locate(w, cam)
                elif k == pygame.K_f:
                    cycle_crop()
                elif k == pygame.K_n:
                    spawn_near_view(w, cam)
                    w.say('A new herd wandered onto the meadow')
                elif k == pygame.K_m:
                    audio.muted = not audio.muted
                elif k == pygame.K_v:
                    renderer.pixel = not renderer.pixel
                elif k == pygame.K_h:
                    ui.show_help = not ui.show_help
                elif k == pygame.K_g:
                    cycle_gore(w)
                elif k == pygame.K_k:
                    state['shake'] = not state['shake']
                    w.say(f'Screen shake {"on" if state["shake"] else "off"}')
                elif k == pygame.K_b:
                    place_dummy(w, int(wx), int(wy))
                elif k == pygame.K_c and state['selected']:
                    cam.center_on(state['selected'].x, state['selected'].y)
            elif ev.type == pygame.MOUSEWHEEL:
                ui.menu = None
                if ui.stock_rect.collidepoint(mx,my):
                    ui.page -= ev.y
                    continue
                cam.zoom_at(1.15 if ev.y > 0 else 1 / 1.15, mx, my)
            elif ev.type == pygame.MOUSEBUTTONDOWN:
                mx, my = ev.pos
                wx, wy = cam.to_world(mx, my)
                if ui.show_help and ev.button in (1, 3) and ui.hit((mx,my))!=('control','exit'):
                    ui.show_help = False
                    continue
                if ui.menu:
                    inside = ui.menu_click(w, (mx, my)) if ev.button in (1, 3) else False
                    if inside:
                        audio.play('click')
                        continue
                    ui.menu = None
                    if ev.button == 1:
                        continue
                if ev.button == 2:
                    panning = (mx, my, cam.x, cam.y)
                    continue
                hit = ui.hit((mx, my))
                if hit is not None and ev.button == 1:
                    kind, key = hit
                    audio.play('click')
                    if kind=='inventory':
                        ui.inventory_click(key)
                    elif kind=='production':
                        ui.production(w,key)
                    elif kind == 'control':
                        if key=='exit':
                            if leave():
                                running = False
                                break
                        elif key=='save':
                            store()
                        elif key=='roofs':
                            drag = None
                            roofs()
                        else:
                            state['selected'] = None
                    elif kind=='place':
                        place(key)
                    elif kind == 'creator':
                        customize()
                    elif kind == 'build':
                        architect(key)
                    elif kind == 'tool':
                        w.architect = False
                        w.plan = None
                        if key == state['tool'] == 'field':
                            cycle_crop()
                        else:
                            state['tool'] = key
                    elif kind == 'speed':
                        if key == 'pause':
                            state['paused'] = not state['paused']
                        else:
                            state['speed'], state['paused'] = key, False
                    elif kind == 'misc':
                        if key == 'deer':
                            spawn_near_view(w, cam)
                            w.say('A new herd wandered onto the meadow')
                        elif key == 'sound':
                            audio.muted = not audio.muted
                        elif key == 'pixel':
                            renderer.pixel = not renderer.pixel
                        elif key == 'help':
                            ui.show_help = not ui.show_help
                        elif key == 'gore':
                            cycle_gore(w)
                        elif key == 'shake':
                            state['shake'] = not state['shake']
                        elif key == 'dummy':
                            cx_, cy_ = cam.to_world(cam.view_w / 2, cam.view_h / 2)
                            place_dummy(w, int(cx_), int(cy_))
                    elif kind == 'crew':
                        ui.stock_open=False
                        state['selected'] = key
                        cam.center_on(key.x, key.y)
                    elif kind == 'hand':
                        c, tool = key
                        if tool != c.hand:
                            c.give_order(w, 'equip', tool)
                    elif kind == 'work':
                        c, work = key
                        c.enabled.symmetric_difference_update({work})
                    continue
                if hit is not None:
                    continue
                tile = (int(wx), int(wy))
                if w.architect:
                    if ev.button == 1:
                        drag = ('build',tile)
                    elif ev.button == 3:
                        architect('Toggle')
                    continue
                if w.plan:
                    if ev.button == 1:
                        yard.place(w,*tile,w.plan)
                    else:
                        w.plan = None
                    continue
                tool = state['tool']
                if ev.button == 1:
                    if tool == 'select':
                        state['selected'] = colonist_at(w, wx, wy)
                        if state['selected']:
                            ui.stock_open=False
                        ui.station = None
                        if w.inside(*tile) and w.fixtures.get(w.idx(*tile)) in yard.BATCHES:
                            ui.station = w.benches[w.idx(*tile)]
                            ui.amount = 0
                    elif tool == 'hunt':
                        d = target_at(w, wx, wy)
                        if d is not None:
                            d.hunt_mark = not d.hunt_mark
                            w.unreachable.pop(('dummy' if getattr(d, 'is_dummy', False) else 'deer', d.id), None)
                            w.say(f'{d.label.capitalize()} {"marked" if d.hunt_mark else "unmarked"}')
                            armed = ('rifle',) + MELEE if not getattr(d, 'is_dummy', False) else MELEE
                            if d.hunt_mark and not any(c.hand in armed for c in w.colonists):
                                w.say('Nobody holds a weapon for that: pick one under Main hand')
                    else:
                        drag = (tool, tile)
                elif ev.button == 3 and not pygame.key.get_mods() & pygame.KMOD_SHIFT and ui.open_menu(
                        w, state['selected'], wx, wy, target_at(w, wx, wy), (mx, my)):
                    pass
                elif ev.button == 3 and state['selected'] is not None:
                    right_click(w, state['selected'], wx, wy)
                elif ev.button == 3 and w.inside(*tile) and w.idx(*tile) in w.benches:
                    w.say('Select someone first.')
            elif ev.type == pygame.MOUSEBUTTONUP:
                mx, my = ev.pos
                wx, wy = cam.to_world(mx, my)
                if ev.button == 2:
                    panning = None
                elif ev.button == 1 and drag is not None:
                    tool, start = drag
                    if tool == 'build':
                        if w.architect and ui.hit((mx,my)) is None:
                            building.plan(w,start,(int(wx),int(wy)))
                    else:
                        apply_rect(w, tool, start, (int(wx), int(wy)))
                    if tool == 'cancel':
                        d = target_at(w, wx, wy)
                        if d is not None:
                            d.hunt_mark = False
                    drag = None

        if panning is not None:
            px, py, cx0, cy0 = panning
            cam.x, cam.y = cx0 - (mx - px), cy0 - (my - py)
        keys = pygame.key.get_pressed()
        dx = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
        dy = (keys[pygame.K_s] or keys[pygame.K_DOWN]) - (keys[pygame.K_w] or keys[pygame.K_UP])
        cam.x += dx * PAN_SPEED * real_dt
        cam.y += dy * PAN_SPEED * real_dt
        cam.clamp(w)

        if not state['paused']:
            acc += real_dt * SPEEDS[state['speed']]
            steps = 0
            while acc >= SIM_DT and steps < 40:
                w.step()
                acc -= SIM_DT
                steps += 1
            if steps >= 40:
                acc = 0.0
        state['muted'] = audio.muted
        state['pixel'] = renderer.pixel
        state['gore'] = w.fx.gore
        for name, pan in w.sounds:
            audio.play(name, pan)
        w.sounds.clear()
        if not state['paused'] and now>=getattr(audio,'motor_at',0):
            audio.motor_at=now+.215
            for i in w.firing:
                if w.fixtures[i]=='Petrol engine':
                    px,py=cam.to_screen(*w.xy(i))
                    if screen.get_rect().collidepoint(px,py):
                        audio.play('motor',px/screen.get_width())
                        break
        if state['selected'] is not None and state['selected'] not in w.colonists:
            state['selected'] = None

        hover_deer = deer_at(w, wx, wy)
        state['hover_text'] = describe(w, int(wx), int(wy), hover_deer) if ui.hit((mx, my)) is None else ''
        drag_rect = (drag[1], (int(wx), int(wy))) if drag else None
        renderer.draw(screen, w, cam, now, state['selected'], drag_rect, drag[0] if drag else None,
                      (int(wx), int(wy)) if ui.hit((mx,my)) is None else None)
        punch_view(screen, w, cam, state['shake'])
        ui.notes(screen, w, cam)
        ui.draw(screen, w, state)
        if not ui.menu:
            ui.inspect(screen,w,cam,(mx,my),now)
        ui.draw_menu(screen, (mx, my))
        if state['paused']:
            img = ui.big.render('PAUSED', True, (255, 214, 90))
            screen.blit(img, (screen.get_width() / 2 - img.get_width() / 2, 80))
        pygame.display.flip()

    pygame.quit()


if __name__ == '__main__':
    run(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
