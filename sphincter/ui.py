"""Screen furniture: toolbar, crew buttons, the selected colonist's panel (ratings, skills, work switches),
hover info, message log and the help card."""
import pygame

from .colonist import WORKS
from .tiles import TOOLS as HAND_TOOLS, TOOL_WORK
from .roster import FIVE
from .tiles import ITEMS, ROCK_WORK, TREE_WORK

PANEL = (28, 30, 36)
PANEL_EDGE = (70, 76, 90)
TEXT = (230, 232, 236)
DIM = (150, 156, 168)
ACCENT = (255, 214, 90)

TOOLS = (('select', 'Select', '1'), ('mine', 'Mine', '2'), ('chop', 'Chop', '3'), ('field', 'Corn field', '4'),
         ('stockpile', 'Stockpile', '5'), ('hunt', 'Hunt', '6'), ('cancel', 'Cancel', '7'))
TOOL_HINT = {
    'select': 'Click a colonist to select; give them a tool under Main hand. Right-click: ground = walk, rock = mine, '
              'tree = chop, tool = take it, carcass = butcher (with a knife), item = haul, '
              'ripe corn = harvest, deer = hunt.',
    'mine': 'Drag over rock to mark it for mining (marked rock shows a dashed yellow box).',
    'chop': 'Drag over trees to mark them for chopping (an axe sign). Felled trees drop wood.',
    'field': 'Drag over open grass or brown soil to plan a corn field. Someone with the hoe tills it; farmers then '
             'bring seed from the sack and sow. Brown soil grows corn faster.',
    'stockpile': 'Drag over open ground to add stockpile tiles. Haulers bring loose items here.',
    'hunt': 'Click a deer or the training dummy to mark it (red crosshair). The rifle shoots marked deer; knife, axe '
            'and sledgehammer holders stalk deer and beat on the dummy.',
    'cancel': 'Drag to remove mine and chop marks, field and stockpile tiles. Click a deer to unmark it.',
}
HELP = (
    'Sphincter World - mechanics test ground',
    '',
    'Mouse wheel: zoom   |   WASD / arrows / middle-drag: pan   |   C: centre on selected',
    'Space: pause   |   + / - : game speed   |   1-7: tools   |   Esc: select tool',
    'N: new deer herd   |   V: pixel look on/off   |   M: sound on/off   |   H: this card',
    'B: training dummy at the mouse   |   G: gore full / cartoon / off   |   K: screen shake on/off (off to start)',
    '',
    'Everyone starts empty-handed: select a colonist and pick a tool under Main hand',
    '     (pickaxe mines, axe chops, hoe tills, rifle shoots, knife butchers or stalks deer).',
    'Weapons: knife (quick, bleeds), axe (chops, hacks), sledgehammer (slow, sends things flying).',
    '     6 then click the training dummy, or select a colonist and right-click it, to try a hit.',
    'Try: 2 then drag over the mountain face; 3 then drag over trees; 4 then drag over ground for a field;',
    '     6 then click a deer, or select a colonist and right-click a deer.',
    'Corn grows sown -> sprout -> stalk -> tassel -> ripe in about 70 s at 1x.',
)


class Button:
    def __init__(self, key, label, rect, hotkey=''):
        self.key, self.label, self.rect, self.hotkey = key, label, pygame.Rect(rect), hotkey


class UI:
    def __init__(self):
        self.font = pygame.font.SysFont('segoeui,arial', 14)
        self.bold = pygame.font.SysFont('segoeui,arial', 14, bold=True)
        self.big = pygame.font.SysFont('segoeui,arial', 18, bold=True)
        self.small = pygame.font.SysFont('segoeui,arial', 12)
        self.buttons = []
        self.work_buttons = []
        self.crew_buttons = []
        self.panel_rect = pygame.Rect(0, 0, 0, 0)
        self.show_help = True

    def layout(self, size, w):
        vw, vh = size
        self.buttons = []
        x = 8
        for key, label, hk in TOOLS:
            wdt = self.bold.size(f'{hk} {label}')[0] + 18
            self.buttons.append(Button(('tool', key), label, (x, 6, wdt, 28), hk))
            x += wdt + 4
        x += 8
        for key, label in (('pause', 'Pause'), (0, '1x'), (1, '3x'), (2, '6x')):
            wdt = self.bold.size(label)[0] + 18
            self.buttons.append(Button(('speed', key), label, (x, 6, wdt, 28)))
            x += wdt + 4
        x += 8
        for key, label in (('deer', '+Deer'), ('dummy', '+Dummy'), ('gore', 'Gore: cartoon'), ('shake', 'Shake'),
                           ('pixel', 'Pixels'), ('sound', 'Sound'), ('help', 'Help')):
            wdt = self.bold.size(label)[0] + 14
            self.buttons.append(Button(('misc', key), label, (x, 6, wdt, 28)))
            x += wdt + 4
        self.crew_buttons = []
        y = 44
        for c in w.colonists:
            self.crew_buttons.append(Button(('crew', c), c.short, (8, y, 64, 24)))
            y += 28

    def hit(self, pos):
        for b in self.buttons + self.crew_buttons + self.work_buttons:
            if b.rect.collidepoint(pos):
                return b.key
        if self.panel_rect.collidepoint(pos):
            return ('panel', None)
        if pos[1] < 40:
            return ('bar', None)
        return None

    def draw(self, surf, w, state):
        vw, vh = surf.get_size()
        bar = pygame.Surface((vw, 40), pygame.SRCALPHA)
        bar.fill((18, 20, 24, 225))
        surf.blit(bar, (0, 0))
        for b in self.buttons:
            kind, key = b.key
            on = ((kind == 'tool' and key == state['tool']) or
                  (kind == 'speed' and ((key == 'pause' and state['paused']) or (key == state['speed'] and not state['paused']))) or
                  (kind == 'misc' and key == 'sound' and not state['muted']) or
                  (kind == 'misc' and key == 'pixel' and state['pixel']) or
                  (kind == 'misc' and key == 'shake' and state.get('shake')) or
                  (kind == 'misc' and key == 'gore' and state.get('gore', 'full') != 'off') or
                  (kind == 'misc' and key == 'help' and self.show_help))
            label = f'Gore: {state.get("gore", "full")}' if b.key == ('misc', 'gore') else b.label
            self._button(surf, b, on, f'{b.hotkey} {label}' if b.hotkey else label)
        clock = self.small.render(f'{w.time:6.0f} s', True, DIM)
        if self.buttons and self.buttons[-1].rect.right + clock.get_width() + 16 < vw:
            surf.blit(clock, (vw - clock.get_width() - 10, 13))

        sel = state['selected']
        for b in self.crew_buttons:
            self._button(surf, b, b.key[1] is sel, b.label)

        hint = TOOL_HINT[state['tool']]
        self._text_box(surf, hint, 84, 46, max(200, vw - 100))

        self.work_buttons = []
        self.panel_rect = pygame.Rect(0, 0, 0, 0)
        if sel is not None:
            self._panel(surf, sel, vh, w)

        # Message log (bottom right)
        lines = list(w.log)[-6:]
        if lines:
            width = max(self.small.size(t)[0] for t in lines) + 16
            h = 18 * len(lines) + 8
            box = pygame.Surface((width, h), pygame.SRCALPHA)
            box.fill((18, 20, 24, 190))
            surf.blit(box, (vw - width - 8, vh - h - 34))
            for k, t in enumerate(lines):
                surf.blit(self.small.render(t, True, TEXT if k == len(lines) - 1 else DIM), (vw - width, vh - h - 30 + 18 * k))

        # Hover line (bottom)
        info = state.get('hover_text') or ''
        if info:
            self._text_box(surf, info, 8 if sel is None else 316, vh - 30, vw)

        if self.show_help:
            self._help(surf)

    def _button(self, surf, b, on, text):
        pygame.draw.rect(surf, (60, 66, 80) if on else (36, 40, 48), b.rect, border_radius=5)
        pygame.draw.rect(surf, ACCENT if on else PANEL_EDGE, b.rect, 1, border_radius=5)
        img = self.bold.render(text, True, ACCENT if on else TEXT)
        surf.blit(img, (b.rect.centerx - img.get_width() / 2, b.rect.centery - img.get_height() / 2))

    def _text_box(self, surf, text, x, y, max_w):
        img = self.small.render(text, True, TEXT)
        box = pygame.Surface((img.get_width() + 12, img.get_height() + 6), pygame.SRCALPHA)
        box.fill((18, 20, 24, 170))
        surf.blit(box, (x, y))
        surf.blit(img, (x + 6, y + 3))

    def _bar(self, surf, x, y, w, frac, color, back=True):
        if back:
            pygame.draw.rect(surf, (50, 54, 62), (x, y, w, 8), border_radius=3)
        pygame.draw.rect(surf, color, (x, y, max(0, int(w * min(1.0, frac))), 8), border_radius=3)

    def _panel(self, surf, c, vh, world):
        x, w = 8, 340
        h = 468
        y = vh - h - 8
        self.panel_rect = pygame.Rect(x, y, w, h)
        pygame.draw.rect(surf, PANEL, self.panel_rect, border_radius=8)
        pygame.draw.rect(surf, PANEL_EDGE, self.panel_rect, 1, border_radius=8)
        surf.blit(self.big.render(c.name, True, TEXT), (x + 12, y + 8))
        sub = f'{c.short}  -  {c.species}  -  {c.id}'
        surf.blit(self.small.render(sub, True, DIM), (x + 12, y + 32))
        surf.blit(self.bold.render(c.label, True, ACCENT), (x + 12, y + 52))
        carry = f'Carrying: {c.carry.count} {c.carry.name.lower()}' if c.carry else 'Carrying: nothing'
        cap = f'(can lift {c.capacity_kg():.0f} kg)'
        surf.blit(self.small.render(f'{carry}  {cap}', True, TEXT), (x + 12, y + 74))
        yy = y + 96
        uses = {'strength': 'lift, hit', 'stamina': f'works {c.stamina_limit():.0f} s',
                'recovery': f'rests {c.recharge_seconds():.0f} s', 'technical_aptitude': 'workshops (later)',
                'focus': 'research (later)', 'learning': 'skill gain'}
        for k in ('strength', 'stamina', 'recovery') + tuple(k for k in FIVE if k not in ('strength', 'stamina')):
            v = c.attr[k]
            grown = v - c.talent[k]
            surf.blit(self.small.render(k.replace('_', ' '), True, DIM), (x + 12, yy))
            self._bar(surf, x + 130, yy + 5, 90, v / 99, (150, 230, 150))          # the trained part, in green
            self._bar(surf, x + 130, yy + 5, 90, c.talent[k] / 99, (110, 170, 230), back=not grown)
            plus = f' (+{grown})' if grown else ''
            surf.blit(self.small.render(f'{v:2d}{plus}  {uses[k]}', True, TEXT), (x + 226, yy))
            yy += 18
        aim = (c.attr['perception'] + c.attr['coordination']) // 2
        surf.blit(self.small.render(f'aim (perception + coordination): {aim}', True, DIM), (x + 12, yy))
        yy += 22
        for k, v in c.skills.items():
            surf.blit(self.small.render(f'{k} skill', True, DIM), (x + 12, yy))
            self._bar(surf, x + 130, yy + 5, 90, v / 20, (240, 190, 80))
            surf.blit(self.small.render(f'{v:4.1f}', True, TEXT), (x + 226, yy))
            yy += 18
        left = 1 - c.tiredness()
        surf.blit(self.small.render('stamina left', True, DIM), (x + 12, yy))
        self._bar(surf, x + 130, yy + 5, 90, left, (230, 110, 90) if left < .3 else (110, 200, 240))
        surf.blit(self.small.render(f'{100 * left:.0f}%', True, TEXT), (x + 226, yy))
        yy += 24
        hand = ITEMS[c.hand]['name'] if c.hand else 'empty'
        does = TOOL_WORK.get(c.hand, 'no tool work')
        surf.blit(self.small.render(f'Main hand: {hand}  ({does})', True, DIM), (x + 12, yy))
        yy += 18
        bx = x + 12
        lying = {st.kind for st in world.items.values()}
        for k, tool in enumerate((None,) + HAND_TOOLS):
            if k == 4:
                bx, yy = x + 12, yy + 26
            r = pygame.Rect(bx, yy, 64, 22)
            held = c.hand == tool
            fetching = (c.label or '').startswith(('Fetching the ' + ITEMS[tool]['name'].lower()) if tool else 'Putting')
            avail = held or tool is None or tool in lying
            pygame.draw.rect(surf, (52, 92, 60) if held else ((40, 44, 52) if avail else (34, 34, 38)), r, border_radius=4)
            pygame.draw.rect(surf, ACCENT if fetching and not held else PANEL_EDGE, r, 1, border_radius=4)
            name = {'sledgehammer': 'Sledge'}.get(tool, ITEMS[tool]['name'] if tool else 'Empty')
            img = self.small.render(name, True, TEXT if avail else (90, 94, 102))
            surf.blit(img, (r.centerx - img.get_width() / 2, r.centery - img.get_height() / 2))
            if avail:
                self.work_buttons.append(Button(('hand', (c, tool)), '', r))
            bx += 68
        yy += 30
        surf.blit(self.small.render('Work (click to switch):', True, DIM), (x + 12, yy))
        yy += 18
        bx = x + 12
        bw = (276 - 5 * (len(WORKS) - 1)) // len(WORKS)
        for work in WORKS:
            r = pygame.Rect(bx, yy, bw, 22)
            on = work in c.enabled
            pygame.draw.rect(surf, (52, 92, 60) if on else (60, 40, 40), r, border_radius=4)
            pygame.draw.rect(surf, PANEL_EDGE, r, 1, border_radius=4)
            img = self.small.render(work, True, TEXT if on else DIM)
            surf.blit(img, (r.centerx - img.get_width() / 2, r.centery - img.get_height() / 2))
            self.work_buttons.append(Button(('work', (c, work)), work, r))
            bx += bw + 5

    def _help(self, surf):
        vw, vh = surf.get_size()
        w = max(self.font.size(t)[0] for t in HELP) + 40
        h = 24 * len(HELP) + 30
        x, y = (vw - w) // 2, (vh - h) // 2 - 20
        box = pygame.Surface((w, h), pygame.SRCALPHA)
        box.fill((18, 20, 24, 230))
        surf.blit(box, (x, y))
        pygame.draw.rect(surf, PANEL_EDGE, (x, y, w, h), 1, border_radius=8)
        for k, t in enumerate(HELP):
            img = (self.big if k == 0 else self.font).render(t, True, ACCENT if k == 0 else TEXT)
            surf.blit(img, (x + 20, y + 14 + 24 * k))
        foot = self.small.render('Click anywhere or press H to close', True, DIM)
        surf.blit(foot, (x + w - foot.get_width() - 14, y + h - 22))


def describe(w, tx, ty, deer=None):
    """One line about what is under the mouse."""
    if deer is not None:
        state = {'graze': 'grazing', 'alert': 'alert', 'flee': 'fleeing', 'dying': 'falling'}.get(deer.state, deer.state)
        wound = f', wounded ({deer.health:.0f}%)' if deer.bleed > 0 else ''
        mark = ', marked for hunting' if deer.hunt_mark else ''
        return f'Deer ({deer.label}), {state}{wound}{mark}'
    if not w.inside(tx, ty):
        return ''
    i = w.idx(tx, ty)
    parts = [w.tile_name(tx, ty)]
    if i in w.damage:
        parts.append(f'dug {100 * w.damage[i] / ROCK_WORK[w.tiles[i]]:.0f}%')
    if i in w.mine_marks:
        parts.append('marked for mining')
    if i in w.fields:
        parts.append('corn field, tilled' if i in w.tilled else 'corn field, needs the hoe')
    if i in w.chop_marks:
        parts.append(f'marked for chopping' + (f' ({100 * w.tree_damage[i] / (TREE_WORK * w.trees[i]):.0f}% cut)'
                                               if i in w.tree_damage and i in w.trees else ''))
    if i in w.stockpile:
        parts.append('stockpile')
    crop = w.crops.get(i)
    if crop:
        stage = ('seed' if crop.growth < .12 else 'sprout' if crop.growth < .35 else 'growing' if crop.growth < .8
                 else 'tasselling' if crop.growth < 1 else 'RIPE')
        parts.append(f'corn {stage} {100 * crop.growth:.0f}%')
    if i in w.stubble:
        parts.append('stubble')
    st = w.items.get(i)
    if st:
        parts.append(f'{st.count} x {ITEMS[st.kind]["name"]}')
    return '  |  '.join(parts)
