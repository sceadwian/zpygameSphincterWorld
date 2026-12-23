"""Colonists in a flat cut-out style (v0.3): a big round head straight on a short block body, two big oval
eyes, mitten hands and little shoes. Walking is a bouncy shuffle rather than swinging legs. Each colonist
gets headwear, beard, ears and colours from their roster id, so the crew is easy to tell apart.

Everything is drawn from the feet point (sx, sy) in base units (32 px per tile), scaled by s; up is
negative. Poses follow colonist.anim: swing (pickaxe), bend, kneel, pull, rest, ready/aim/recoil/bolt
(rifle), plus walking and carrying.
"""
import math

import pygame

from .art import OUT, WOOD, METAL, BLADE, shade, disc, shadow, draw_item, draw_deer, draw_hammer_head
from .combat import WEAPONS
from .config import SHOULDER_Y, HEAD_Y, HEAD_RX, HEAD_RY, MUZZLE_LEN, BODY_SCALE

EYE_WHITE = (250, 250, 246)
PUPIL = (20, 18, 18)


def _ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def swing_angle(t):
    """Pickaxe arm angle over one swing: raise slowly, strike fast, hold on impact."""
    if t < .45:
        return .9 + (-2.4 - .9) * _ease(t / .45)
    if t < .62:
        return -2.4 + (.75 + 2.4) * ((t - .45) / .17) ** 1.6
    return .75 - .12 * math.sin((t - .62) / .38 * math.pi)


_ow = [3]     # outline growth in pixels for the body being drawn (thinner when small)


def attack_pose(t, weapon):
    """(arm angle, body lean, crouch) over one weighted blow. Wind-up: the weapon goes up and back past the
    head while the body leans back and sinks (heavier = further, slower, and it trembles at the top).
    Strike: it whips down past level into the ground. Follow-through: a heavy weapon stays stuck down for a
    moment, the body pitched forward, then it is hauled back up."""
    wp = WEAPONS.get(weapon, WEAPONS['axe'])
    wt = wp['weight']
    total = wp['windup'] + wp['strike'] + wp['recover']
    a, b = wp['windup'] / total, (wp['windup'] + wp['strike']) / total
    top, low = -2.4 - .7 * wt, .75 + .6 * wt
    if t < a:
        e = _ease(t / a)
        th = .9 + (top - .9) * e
        if wt > .6 and t / a > .65:
            th += math.sin(t * 140) * .05 * wt
        return th, -2.8 * wt * e, 2.5 * wt * e
    if t < b:
        f = ((t - a) / (b - a)) ** 1.5
        return top + (low - top) * f, -2.8 * wt + (2.8 * wt + 4.5 * wt) * f, 2.5 * wt + .8 * wt * f
    r = (t - b) / (1 - b)
    stick = .5 * wt
    if r < stick:
        return low, 4.5 * wt, 3.3 * wt
    e = _ease((r - stick) / (1 - stick))
    return low + (.9 - low) * e, 4.5 * wt * (1 - e), 3.3 * wt * (1 - e)


def _wipe_hand(t, hc, rest_x, rest_y, m):
    """The free hand over one wipe: up to the brow, slowly across it, a flick down to the side, and a pause."""
    a, b = (hc[0] - m * 6, hc[1] - 4.5), (hc[0] + m * 8, hc[1] - 3.5)
    if t < .2:
        (x0, y0), (x1, y1), e = (rest_x, rest_y), a, _ease(t / .2)
    elif t < .55:
        (x0, y0), (x1, y1), e = a, b, _ease((t - .2) / .35)
    elif t < .68:
        (x0, y0), (x1, y1), e = b, (rest_x + m * 4, rest_y - 4), (t - .55) / .13
    else:
        (x0, y0), (x1, y1), e = (rest_x + m * 4, rest_y - 4), (rest_x, rest_y), _ease((t - .68) / .32)
    return x0 + (x1 - x0) * e, y0 + (y1 - y0) * e


def _ellipse(surf, color, center, rx, ry, outline=True, width=0):
    r = pygame.Rect(0, 0, max(1, rx * 2), max(1, ry * 2))
    r.center = center
    if outline:
        pygame.draw.ellipse(surf, OUT, r.inflate(_ow[0], _ow[0]))
    pygame.draw.ellipse(surf, color, r, width)
    return r


def _line(surf, color, a, b, w, s, outline=True):
    wpx = max(1, int(w * s))
    if outline:
        pygame.draw.line(surf, OUT, a, b, wpx + 2)
        pygame.draw.circle(surf, OUT, a, (wpx + 2) / 2)
        pygame.draw.circle(surf, OUT, b, (wpx + 2) / 2)
    pygame.draw.line(surf, color, a, b, wpx)
    pygame.draw.circle(surf, color, a, wpx / 2)
    pygame.draw.circle(surf, color, b, wpx / 2)


def draw_colonist(surf, c, sx, sy, T, now, font=None, selected=False):
    s = T / 32 * c.scale * BODY_SCALE
    _ow[0] = max(2, round(2.15 * s))
    L = c.look
    face = c.facing
    side = face in 'EW'
    m = 1 if face != 'W' else -1
    anim, at = c.anim, c.anim_t
    walking = c.moving
    ph = c.walk_phase * 2.6 * math.pi
    hop = abs(math.sin(ph)) * 2.2 if walking else 0.0          # the cut-out bounce
    lower, lean = 0.0, 0.0
    if anim == 'bend':
        k = math.sin(math.pi * at)
        lower, lean = 3.5 * k, 2.5 * k
    elif anim in ('kneel', 'butcher'):
        lower, lean = 4.0, 1.5
    elif anim == 'sneak':
        lower, lean = 3.0, 2.5
        hop *= .3
    elif anim == 'stab':
        lower, lean = 1.5 * (1 - at), 3.5 * math.sin(math.pi * min(1.0, at * 1.6))
    elif anim == 'rest':
        lower = 5.0
    elif anim == 'pant':
        lower = 3.2 + 1.2 * math.sin(at * 2 * math.pi)      # heaving for breath, bent over the tool
    elif anim == 'wipe':
        lower = 1.0 + .6 * math.sin(at * 4 * math.pi)
    elif anim == 'swing':
        lean = 1.5 * math.sin(swing_angle(at))
    elif anim == 'attack':
        _, lean, lower = attack_pose(at, c.attack_w)
    if c.recoil > 0 and side:
        lean -= 1.5 * c.recoil
    cart = getattr(c, 'cart', None)
    if cart and walking:
        lean += 1.5 + cart.load()*2.6 + cart.pitch*9
        hop *= .58
    dy = lower - hop                     # whole body offset (feet stay put)
    lx = lean * m if side else 0.0

    def P(x, y):
        return (sx + x * s, sy + y * s)

    skin, shirt, pants = L['skin'], L['shirt'], L['pants']
    sh_y = SHOULDER_Y + dy
    head_c = (lx * 1.2 + (m * .8 if side else 0), HEAD_Y + dy)

    if selected:
        r = pygame.Rect(0, 0, 24 * s, 8 * s)
        r.center = P(0, 0)
        pygame.draw.ellipse(surf, (255, 226, 90), r, max(1, int(2 * s)))
    shadow(surf, sx, sy, 20 * s, 6 * s, 70)

    # --- where the hands go, and which tool is held how ---------------------------------------------
    hands = []          # [(shoulder, hand, far)]
    tool = None         # ('pickaxe'|'rifle', base point, direction)
    shoulder_n = (lx + m * 1.5, sh_y) if side else (6.5, sh_y)
    shoulder_f = (lx - m * 1.5, sh_y) if side else (-6.5, sh_y)
    held = c.tool if c.tool in ('axe', 'hoe', 'sledgehammer','hammer') else 'pickaxe'
    if anim in ('swing', 'attack'):
        th = swing_angle(at) if anim == 'swing' else attack_pose(at, c.attack_w)[0]
        if side:
            d = (m * math.cos(th), math.sin(th))
            sp = (lx + m * 1, sh_y)
            hand = (sp[0] + d[0] * 9, sp[1] + d[1] * 9)
            hands = [(sp, hand, False), (sp, (sp[0] + d[0] * 6, sp[1] + d[1] * 6), True)]
            tool = (held, hand, d)
        else:
            d = (.12 * math.cos(th), math.sin(th))
            n = math.hypot(*d)
            d = (d[0] / n, d[1] / n)
            hand = (0, sh_y + 3 + 10 * math.sin(th))
            hands = [((6.5, sh_y), (1.5, hand[1]), False), ((-6.5, sh_y), (-1.5, hand[1] + 1), False)]
            tool = (held, hand, d)
    elif c.tool == 'rifle':
        if anim in ('aim', 'recoil', 'bolt') and c.aim_point:
            a = c.aim_angle()
            fs = c.rifle_foreshorten()
            d = (math.cos(a) * fs, math.sin(a) * fs)
            base = (-d[0] * 3 * c.recoil, SHOULDER_Y - d[1] * 3 * c.recoil)
            bolt = math.sin(math.pi * at) * 2.5 if anim == 'bolt' else 0
            rear = (base[0] + d[0] * (4 - bolt), base[1] + d[1] * (4 - bolt) - bolt * .5)
            front = (base[0] + d[0] * 11, base[1] + d[1] * 11)
            sp = (m * 1, SHOULDER_Y) if side else ((4 if d[0] >= 0 else -4), SHOULDER_Y)
            hands = [(sp, rear, False), (sp if side else (-sp[0], sp[1]), front, side)]
            tool = ('rifle', base, d)
        else:
            lift = _ease(at) if anim == 'ready' else 1.0
            ang = -1.0 * lift + .6 * (1 - lift)
            d = (m * math.cos(ang), math.sin(ang)) if side else ((.55 if face == 'S' else -.55), -.83)
            base = (lx + (m * 2 if side else 0), sh_y + 6)
            front = (base[0] + d[0] * 6, base[1] + d[1] * 6)
            hands = [(shoulder_n, base, False), (shoulder_f, front, side)]
            tool = ('rifle', (base[0] - d[0] * 7, base[1] - d[1] * 7), d)
    elif c.carry and c.carry.kind == 'deer_carcass':
        hands = [(shoulder_n, (lx + m * 5, sh_y - 7) if side else (8.5, sh_y - 6), False),
                 (shoulder_f, (lx - m * 4, sh_y - 7) if side else (-8.5, sh_y - 6), side)]
    elif c.carry:
        hands = [(shoulder_n, (lx + m * 7, sh_y + 5) if side else (4.5, sh_y + 5), False),
                 (shoulder_f, (lx + m * 6, sh_y + 4) if side else (-4.5, sh_y + 5), side)]
    elif anim == 'bend':
        k = math.sin(math.pi * at)
        if side:
            hand = (lx + m * (3 + 4 * k), sh_y + 7 + 7 * k)
            hands = [(shoulder_n, hand, False), (shoulder_f, (hand[0] - m * 2, hand[1]), True)]
        else:
            hands = [(shoulder_n, (4, sh_y + 7 + 7 * k), False), (shoulder_f, (-4, sh_y + 7 + 7 * k), False)]
    elif anim == 'kneel':
        poke = abs(math.sin(at * 3 * math.pi))
        if side:
            hands = [(shoulder_n, (lx + m * 8, -1 - 3 * poke), False), (shoulder_f, (lx + m * 3, sh_y + 8), True)]
        else:
            hands = [(shoulder_n, (3, -1 - 3 * poke), False), (shoulder_f, (-8, sh_y + 8), False)]
    elif anim in ('sneak', 'stab'):
        reach = math.sin(math.pi * min(1.0, at * 1.6)) if anim == 'stab' else 0.0
        if side:
            hand = (lx + m * (6 + 7 * reach), sh_y + 5 - 2 * reach)
            hands = [(shoulder_n, hand, False), (shoulder_f, (lx + m * 4, sh_y + 7), True)]
            tool = ('knife', hand, (m * .95, -.3 + .2 * reach))
        else:
            hand = (4, sh_y + 6 - 3 * reach)
            hands = [(shoulder_n, hand, False), (shoulder_f, (-6, sh_y + 6), False)]
            tool = ('knife', hand, (.2, -.98) if face == 'N' else (.25, .2 + .7 * reach))
    elif anim == 'butcher':
        saw = math.sin(at * 16 * math.pi)
        if side:
            hand = (lx + m * (7 + 1.8 * saw), -2.5)
            hands = [(shoulder_n, hand, False), (shoulder_f, (lx + m * 9, -1), True)]
            tool = ('knife', hand, (m * .8, .6))
        else:
            hand = (3 + 1.8 * saw, -1.5)
            hands = [(shoulder_n, hand, False), (shoulder_f, (-4, -1), False)]
            tool = ('knife', hand, (.35, .94))
    elif anim == 'pull':
        tug = math.sin(at * 6 * math.pi)
        if side:
            hands = [(shoulder_n, (lx + m * (8 - 2 * tug), sh_y - 5 + 2 * tug), False),
                     (shoulder_f, (lx + m * (7 - 2 * tug), sh_y - 1 + 2 * tug), True)]
        else:
            hands = [(shoulder_n, (5, sh_y - 7 + 2 * tug), False), (shoulder_f, (-5, sh_y - 5 - 2 * tug), False)]
    elif anim == 'rest':
        if side:
            hands = [(shoulder_n, (head_c[0] + m * 7, head_c[1] - 4), False), (shoulder_f, (lx + m * 6, -3), True)]
        else:
            hands = [(shoulder_n, (5, head_c[1] - 5), False), (shoulder_f, (-8, -3), False)]
    elif anim in ('pant', 'wipe'):
        # One hand leans on the planted tool; the other rests on it too, or wipes across the brow.
        post = (lx - m * 9 if side else -10.5, -12.5)
        if c.tool:
            tool = (c.tool, post, (0, 1))
        grip = post if c.tool else (post[0] + 2, -5)
        if anim == 'pant':
            free = (post[0] + 3, post[1] + 1) if c.tool and not side else (lx + m * 4 if side else 7, -5)
        else:
            free = _wipe_hand(at, head_c, 8.5 if not side else lx + m * .5, sh_y + 7, m if side else 1)
        hands = [(shoulder_f, grip, side), (shoulder_n, free, False)]
    else:
        sw = math.sin(ph) if walking else 0.0
        if side:
            hands = [(shoulder_n, (lx - m * sw * 2.5 + m * .5, sh_y + 7), False),
                     (shoulder_f, (lx + m * sw * 2.5, sh_y + 7), True)]
        else:
            hands = [(shoulder_n, (8.5, sh_y + 7 - sw * 1.2), False), (shoulder_f, (-8.5, sh_y + 7 + sw * 1.2), False)]

    if cart:
        reach = (10 if cart.push else -9)*m
        hands = [(shoulder_n,(reach,-10),False),(shoulder_f,(reach,-11),True)] if side else [
            (shoulder_n,(7,-10),False),(shoulder_f,(-7,-10),False)]

    # --- pieces -------------------------------------------------------------------------------------------
    def feet():
        shoe = L['shoe']
        if anim == 'rest':
            pts = ((m * 5, -1), (m * 8, -1.5)) if side else ((-4.5, .5), (4.5, .5))
        elif side:
            step = math.sin(ph) * 2.5 if walking else 0.0
            pts = ((lx * .3 - step - m * .5, -max(0.0, math.cos(ph)) * 1.4 if walking else 0),
                   (lx * .3 + step + m * 1.5, -max(0.0, -math.cos(ph)) * 1.4 if walking else 0))
        else:
            lift = math.sin(ph) * 1.3 if walking else 0.0
            pts = ((-3.8, -max(0.0, lift)), (3.8, -max(0.0, -lift)))
        for k, (fx, fy) in enumerate(pts):
            col = shade(shoe, .8) if side and k == 0 else shoe
            _ellipse(surf, col, P(fx + (m * 1 if side else 0), fy - 1.4), (4.2 if side else 3.4) * s, 2.0 * s)

    outfit = L.get('top', 'shirt')
    over = L.get('top2', (90, 70, 50))

    def body():
        half = 5.6 if side else 7.4
        top = sh_y - 2.5
        bottom = -2.2 + min(lower, 3) + (1.6 if outfit in ('tunic', 'coat') else 0)
        r = pygame.Rect(0, 0, half * 2 * s, (bottom - top) * s)
        r.topleft = P(lx * .6 - half, top)
        rad = max(2, int(4 * s))
        pygame.draw.rect(surf, OUT, r.inflate(_ow[0], _ow[0]), border_radius=rad + 1)
        pygame.draw.rect(surf, shirt, r, border_radius=rad)
        # pants: the bottom third, a belt line, and a shaded side for a little depth
        pr = pygame.Rect(r.x, r.y + r.h * .66, r.w, r.h * .34)
        pygame.draw.rect(surf, pants, pr, border_bottom_left_radius=rad, border_bottom_right_radius=rad)
        pygame.draw.line(surf, shade(pants, .7), (r.x + 1, pr.y), (r.right - 2, pr.y), max(1, int(1.2 * s)))
        if side:
            pygame.draw.rect(surf, shade(shirt, .85), (r.x if m > 0 else r.right - r.w * .3, r.y + 2, r.w * .3, r.h * .62 - 2),
                             border_radius=rad)
        else:
            pygame.draw.line(surf, shade(shirt, .78), (r.centerx, r.y + 3 * s), (r.centerx, pr.y - 1), max(1, int(s)))
            for k in range(2):
                pygame.draw.circle(surf, shade(shirt, .65), (r.centerx + 2.2 * s, r.y + (4 + 4 * k) * s), max(1, .9 * s))
        clothes(r, pr, rad)
        stains(r, pr)
        if L['scarf'] and face != 'N':
            pygame.draw.rect(surf, L['hat'], (r.x - 1, r.y - 1, r.w + 2, 3 * s), border_radius=int(2 * s))

    def stains(r, pr):
        """Blood on the clothes from the last fights: splotches that build up with each hit."""
        st = getattr(c, 'stain', 0.0)
        if st <= .02:
            return
        seed = sum(map(ord, str(getattr(c, 'id', 'x'))))
        for k in range(1 + int(st * 6)):
            u = ((seed * (k + 3) * 37) % 100) / 100
            v = ((seed * (k + 7) * 53) % 100) / 100
            rad_ = (1.2 + ((seed + k * 11) % 5) * .35) * s * (.6 + .6 * st)
            pos = (r.x + r.w * (.15 + .7 * u), r.y + (r.h * .9) * (.1 + .85 * v))
            pygame.draw.circle(surf, (150, 16, 22), pos, max(1, rad_))
            if k % 2:
                pygame.draw.circle(surf, (150, 16, 22), (pos[0] + rad_, pos[1] + rad_ * 1.4), max(1, rad_ * .45))

    def clothes(r, pr, rad):
        """The outfit over the base shirt: overalls, vest, jacket, apron, tunic, coat or stripes."""
        lw = max(1, int(1.2 * s))
        if outfit == 'stripes':
            for k in range(3):
                yy = r.y + (2.5 + 3.2 * k) * s
                if yy < pr.y - 1:
                    pygame.draw.line(surf, over, (r.x + 1, yy), (r.right - 2, yy), max(1, int(1.6 * s)))
        elif outfit == 'overalls':
            if face == 'N':
                for sg in (-1, 1):
                    pygame.draw.line(surf, pants, (r.centerx + sg * 3.5 * s, r.y), (r.centerx - sg * 1 * s, pr.y), max(1, int(2 * s)))
            elif side:
                bib = pygame.Rect(r.x, r.y + r.h * .3, r.w, pr.y - r.y - r.h * .3 + 1)
                pygame.draw.rect(surf, pants, bib)
                pygame.draw.line(surf, pants, (r.centerx, r.y), (r.centerx + m * 1 * s, bib.y), max(1, int(2 * s)))
            else:
                bib = pygame.Rect(0, 0, r.w * .62, pr.y - r.y - r.h * .22 + 1)
                bib.midbottom = (r.centerx, pr.y + 1)
                pygame.draw.rect(surf, pants, bib, border_top_left_radius=int(2 * s), border_top_right_radius=int(2 * s))
                pygame.draw.rect(surf, OUT, bib, lw, border_top_left_radius=int(2 * s), border_top_right_radius=int(2 * s))
                for sg in (-1, 1):
                    pygame.draw.line(surf, pants, (bib.centerx + sg * bib.w * .38, bib.y), (r.centerx + sg * r.w * .36, r.y + 1),
                                     max(1, int(2 * s)))
                    pygame.draw.circle(surf, (226, 200, 90), (bib.centerx + sg * bib.w * .3, bib.y + 1.6 * s), max(1, s))
                pocket = pygame.Rect(0, 0, bib.w * .45, bib.h * .35)
                pocket.center = (bib.centerx, bib.centery + bib.h * .12)
                pygame.draw.rect(surf, shade(pants, .82), pocket, lw)
        elif outfit in ('vest', 'jacket', 'coat'):
            col = over
            if face == 'N':
                pygame.draw.rect(surf, col, (r.x, r.y, r.w, pr.y - r.y + (r.h * .2 if outfit == 'coat' else 0)),
                                 border_radius=rad)
                pygame.draw.line(surf, shade(col, .75), (r.centerx, r.y + 4 * s), (r.centerx, pr.y), lw)
            elif side:
                w_ = r.w * (.55 if outfit == 'vest' else .8)
                x0 = r.x if m > 0 else r.right - w_
                pygame.draw.rect(surf, col, (x0, r.y, w_, pr.y - r.y + (r.h * .25 if outfit == 'coat' else 0)),
                                 border_radius=rad)
            else:
                gap = r.w * (.3 if outfit == 'vest' else .1)
                hgt = pr.y - r.y + (r.h * .25 if outfit == 'coat' else 0)
                for sg in (-1, 1):
                    panel = pygame.Rect(0, 0, (r.w - gap) / 2, hgt)
                    if sg < 0:
                        panel.topleft = (r.x, r.y)
                    else:
                        panel.topright = (r.right, r.y)
                    pygame.draw.rect(surf, col, panel, border_radius=rad)
                if outfit != 'vest':
                    for sg in (-1, 1):           # a turned-down collar
                        pts = [(r.centerx, r.y + 3.5 * s), (r.centerx + sg * 4 * s, r.y), (r.centerx + sg * 3.5 * s, r.y + 3.5 * s)]
                        pygame.draw.polygon(surf, shade(col, 1.15), pts)
                        pygame.draw.polygon(surf, OUT, pts, lw)
                    for k in range(3 if outfit == 'coat' else 2):
                        pygame.draw.circle(surf, shade(col, .6), (r.centerx - gap / 2 - 1.5 * s, r.y + (5 + 3.5 * k) * s), max(1, .9 * s))
                pygame.draw.line(surf, shade(col, .7), (r.x + 1, r.y + hgt - 1), (r.right - 2, r.y + hgt - 1), lw)
        elif outfit == 'apron' and face != 'N':
            ap = pygame.Rect(0, 0, r.w * (.5 if side else .7), r.h * .82)
            ap.midtop = (r.centerx + (m * r.w * .25 if side else 0), r.y + r.h * .18)
            pygame.draw.rect(surf, (150, 104, 62), ap, border_radius=int(2 * s))
            pygame.draw.rect(surf, OUT, ap, lw, border_radius=int(2 * s))
            pygame.draw.line(surf, (110, 76, 44), (ap.centerx, r.y), (ap.centerx, ap.y), lw)
        elif outfit == 'tunic':
            belt = pygame.Rect(r.x, pr.y - 1.5 * s, r.w, 2.6 * s)
            pygame.draw.rect(surf, shirt, (r.x, pr.y, r.w, pr.h * .55), border_bottom_left_radius=rad,
                             border_bottom_right_radius=rad)
            pygame.draw.rect(surf, (82, 56, 36), belt)
            if face != 'N':
                pygame.draw.rect(surf, (226, 196, 96), (belt.centerx - 1.3 * s, belt.y + .3 * s, 2.6 * s, 2 * s), lw)

    def arm(shoulder, hand, far):
        col = shade(shirt, .8) if far else shirt
        _line(surf, col, P(*shoulder), P((shoulder[0] + hand[0]) / 2, (shoulder[1] + hand[1]) / 2), 3.6, s)
        _line(surf, col, P((shoulder[0] + hand[0]) / 2, (shoulder[1] + hand[1]) / 2), P(*hand), 3.4, s)
        disc(surf, shade(L['glove'], .85) if far else L['glove'], P(*hand), 2.6 * s)

    stowed = c.hand if c.hand and c.tool != c.hand else None

    def slung_rifle():
        """The main-hand tool when not in use: rifle, pickaxe or axe across the back."""
        if cart:
            return
        if c.hand in ('bucket','shovel') and not c.carry:
            draw_item(surf,c.hand,1,*P(lx-9*m,sh_y+6),T*c.scale*.62)
            return
        if stowed not in ('rifle', 'pickaxe', 'axe', 'hoe', 'sledgehammer'):
            return
        if side:
            a, b = P(lx - m * 3.5, -4 + dy), P(lx - m * 6.5, sh_y - 10)
        elif face == 'N':
            a, b = P(-5.5, -4 + dy), P(6, sh_y - 9)
        else:
            if stowed == 'rifle':
                return
            a, b = P(-5.5, -4 + dy), P(-8, sh_y - 9)      # just the head peeks over a shoulder
        pygame.draw.line(surf, OUT, a, b, max(2, int(3.6 * s)))
        if stowed == 'rifle':
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            pygame.draw.line(surf, WOOD, a, mid, max(1, int(2.4 * s)))
            pygame.draw.line(surf, METAL, mid, b, max(1, int(1.6 * s)))
            return
        pygame.draw.line(surf, WOOD, a, b, max(1, int(2.2 * s)))
        ddx, ddy = (b[0] - a[0]), (b[1] - a[1])
        n = math.hypot(ddx, ddy) or 1
        ddx, ddy = ddx / n, ddy / n
        px, py = -ddy, ddx
        if stowed == 'sledgehammer':
            draw_hammer_head(surf, b, (ddx, ddy), s, .75)
        elif stowed == 'hoe':
            q = (b[0] - px * 3.5 * s, b[1] - py * 3.5 * s)
            pygame.draw.line(surf, OUT, b, q, max(3, int(4 * s)))
            pygame.draw.line(surf, BLADE, b, q, max(1, int(2.4 * s)))
        elif stowed == 'pickaxe':
            pts = [(b[0] + (px * 5 * u - ddx * 2.4 * u * u) * s, b[1] + (py * 5 * u - ddy * 2.4 * u * u) * s)
                   for u in (-1, -.5, 0, .5, 1)]
            pygame.draw.lines(surf, OUT, False, pts, max(3, int(3.8 * s)))
            pygame.draw.lines(surf, BLADE, False, pts, max(1, int(2 * s)))
        else:
            blade = [(b[0] + (ddx * dd + px * oo) * s, b[1] + (ddy * dd + py * oo) * s)
                     for dd, oo in ((-1.5, 0), (1, 0), (2.5, 5), (-3, 5))]
            pygame.draw.polygon(surf, OUT, blade)
            pygame.draw.polygon(surf, BLADE, [((x - b[0]) * .8 + b[0], (y - b[1]) * .8 + b[1]) for x, y in blade])

    def belt_knife():
        if stowed != 'knife':
            return
        hx = lx - m * 3.5 if side else (-5 if face == 'N' else 5.5)
        a, e = P(hx, -8 + dy), P(hx + (m * -1.2 if side else .6), -3 + dy)
        pygame.draw.line(surf, OUT, a, e, max(2, int(3.4 * s)))
        pygame.draw.line(surf, (92, 60, 38), a, e, max(1, int(2.0 * s)))

    def held_tool():
        if not tool:
            return
        kind, (bx, by), (ddx, ddy) = tool
        if kind == 'pickaxe':
            a, e = P(bx - ddx * 2, by - ddy * 2), P(bx + ddx * 12, by + ddy * 12)
            pygame.draw.line(surf, OUT, a, e, max(2, int(3.4 * s)))
            pygame.draw.line(surf, WOOD, a, e, max(1, int(2.0 * s)))
            # A curved head: a crescent across the handle top, both points bending back toward the grip.
            px, py = -ddy, ddx
            pts = []
            for k in range(9):
                u = -1 + k / 4
                along = -3.2 * u * u + .8
                pts.append((e[0] + (px * 6.5 * u + ddx * along) * s, e[1] + (py * 6.5 * u + ddy * along) * s))
            pygame.draw.lines(surf, OUT, False, pts, max(3, int(4.4 * s)))
            for k in range(8):
                wdt = max(1, int((2.8 - 1.6 * abs(k - 3.5) / 3.5) * s))
                pygame.draw.line(surf, BLADE, pts[k], pts[k + 1], wdt)
            pygame.draw.circle(surf, shade(BLADE, .7), e, max(1, 1.6 * s))
        elif kind == 'hammer':
            a,e = P(bx-ddx*2,by-ddy*2),P(bx+ddx*9,by+ddy*9)
            pygame.draw.line(surf,OUT,a,e,max(2,int(3*s)))
            pygame.draw.line(surf,(205,142,71),a,e,max(1,int(1.8*s)))
            p,q = (e[0]-ddy*4*s,e[1]+ddx*4*s),(e[0]+ddy*4*s,e[1]-ddx*4*s)
            pygame.draw.line(surf,OUT,p,q,max(2,int(5*s)))
            pygame.draw.line(surf,BLADE,p,q,max(1,int(3*s)))
        elif kind == 'hoe':
            a, e = P(bx - ddx * 3, by - ddy * 3), P(bx + ddx * 14, by + ddy * 14)
            pygame.draw.line(surf, OUT, a, e, max(2, int(3.2 * s)))
            pygame.draw.line(surf, WOOD, a, e, max(1, int(1.8 * s)))
            px, py = -ddy, ddx
            q = (e[0] + (px * 4.5 + ddx * .5) * s, e[1] + (py * 4.5 + ddy * .5) * s)
            pygame.draw.line(surf, OUT, e, q, max(3, int(4.6 * s)))
            pygame.draw.line(surf, BLADE, e, q, max(2, int(2.8 * s)))
        elif kind == 'sledgehammer':
            a, e = P(bx - ddx * 3, by - ddy * 3), P(bx + ddx * 13, by + ddy * 13)
            pygame.draw.line(surf, OUT, a, e, max(2, int(3.6 * s)))
            pygame.draw.line(surf, WOOD, a, e, max(1, int(2.2 * s)))
            draw_hammer_head(surf, e, (ddx, ddy), s)
        elif kind == 'axe':
            a, e = P(bx - ddx * 2, by - ddy * 2), P(bx + ddx * 11, by + ddy * 11)
            pygame.draw.line(surf, OUT, a, e, max(2, int(3.4 * s)))
            pygame.draw.line(surf, WOOD, a, e, max(1, int(2.0 * s)))
            # A wedge blade on the striking side, wider at the cutting edge.
            px, py = -ddy, ddx
            def Q(along, out):     # out > 0 is the side the head moves toward on the strike
                return (e[0] + (ddx * along + px * out) * s, e[1] + (ddy * along + py * out) * s)
            pygame.draw.polygon(surf, OUT, [Q(-2.2, .2), Q(1.9, .2), Q(3.9, 7.2), Q(-4.5, 7.2)])
            pygame.draw.polygon(surf, BLADE, [Q(-1.5, .8), Q(1.2, .8), Q(3.0, 6.4), Q(-3.6, 6.4)])
            pygame.draw.line(surf, (236, 240, 246), Q(2.8, 6.0), Q(-3.3, 6.0), max(1, int(1.2 * s)))
            pygame.draw.circle(surf, METAL, Q(-.2, -1.2), max(1, 1.5 * s))
        elif kind == 'knife':
            a, g, e = P(bx - ddx * 2.5, by - ddy * 2.5), P(bx + ddx * .8, by + ddy * .8), P(bx + ddx * 6.5, by + ddy * 6.5)
            pygame.draw.line(surf, OUT, a, e, max(2, int(3.0 * s)))
            pygame.draw.line(surf, (70, 50, 36), a, g, max(1, int(2.0 * s)))
            pygame.draw.line(surf, (226, 230, 236), g, e, max(1, int(1.6 * s)))
        else:
            butt = P(bx - ddx * 3, by - ddy * 3)
            grip = P(bx + ddx * 7, by + ddy * 7)
            muzzle = P(bx + ddx * MUZZLE_LEN, by + ddy * MUZZLE_LEN)
            pygame.draw.line(surf, OUT, butt, muzzle, max(2, int(3.6 * s)))
            pygame.draw.line(surf, WOOD, butt, grip, max(2, int(2.8 * s)))
            pygame.draw.line(surf, METAL, P(bx + ddx * 5, by + ddy * 5), muzzle, max(1, int(1.6 * s)))

    def carried():
        if not c.carry or cart:
            return
        if c.carry.kind == 'deer_carcass':
            m2 = c.carry.meta or {}
            draw_deer(surf, sx + lx * s, sy + (sh_y - 1) * s, T * c.scale * BODY_SCALE * .95,
                      m2.get('coat', (150, 98, 58)), m2.get('size', 1.0), m2.get('stag', False), m if side else 1,
                      lying=1.0, species=m2.get("species","deer"))
            return
        cx, cy = (lx + m * 7, sh_y + 6) if side else (0, sh_y + 7)
        draw_item(surf, c.carry.kind, min(c.carry.count, 3), *P(cx, cy), T * c.scale * BODY_SCALE * .9, c.carry.meta)

    def head():
        draw_head(surf, c, P, s, head_c, face, m, anim, at, now)

    # --- draw order ---------------------------------------------------------------------------------------
    raised = tool and tool[0] in ('hammer','pickaxe', 'axe', 'hoe', 'sledgehammer') and tool[1][1] < sh_y - 3
    carcass = c.carry and c.carry.kind == 'deer_carcass'
    if face == 'N':
        feet()
        if c.carry and not carcass:
            carried()
        for h in hands:
            arm(*h)
        if tool and (tool[0] == 'rifle' or not raised):
            held_tool()
        body()
        slung_rifle()
        belt_knife()
        if carcass:
            carried()
        head()
        if raised:
            held_tool()
    elif side:
        far = [h for h in hands if h[2]]
        near = [h for h in hands if not h[2]]
        if raised:
            held_tool()
        for h in far:
            arm(*h)
        slung_rifle()
        feet()
        if carcass:
            carried()
        body()
        belt_knife()
        head()
        if not raised:
            held_tool()
        if c.carry and not carcass:
            carried()
        for h in near:
            arm(*h)
    else:
        feet()
        if carcass:
            carried()
        slung_rifle()
        body()
        belt_knife()
        if raised:
            held_tool()
        head()
        if c.carry and not carcass:
            carried()
        if not raised:
            held_tool()
        for h in hands:
            arm(*h)

    if font is not None:
        draw_label(surf, c, sx, sy, T, font)


def draw_label(surf, c, sx, sy, T, font):
    """The short name above the head (hidden when zoomed far out)."""
    if T >= 20:
        s = T / 32 * c.scale * BODY_SCALE
        label = font.render(c.short, True, (255, 255, 255))
        x = sx - label.get_width() / 2
        y = sy + (HEAD_Y - HEAD_RY - 9) * s - label.get_height() / 2
        bg = pygame.Surface((label.get_width() + 6, label.get_height() + 2), pygame.SRCALPHA)
        bg.fill((0, 0, 0, 120))
        surf.blit(bg, (x - 3, y - 1))
        surf.blit(label, (x, y))
        if c.anim in ('pant', 'wipe'):
            # The stamina filling back up.
            bw, bh = max(22, int(26 * s)), max(3, int(3.5 * s))
            r = pygame.Rect(int(sx - bw / 2), int(y - bh - 4), bw, bh)
            pygame.draw.rect(surf, (20, 22, 26), r.inflate(2, 2))
            pygame.draw.rect(surf, (110, 200, 240), (r.x, r.y, int(bw * (1 - c.tiredness())), bh))


def _look_dir(c, face, m):
    """Where the pupils point: at the rifle target while aiming, else the way the body faces."""
    if c.aim_point and c.anim in ('aim', 'recoil', 'bolt'):
        a = c.aim_angle()
        return math.cos(a), math.sin(a) * .7
    return {'S': (0.0, .35), 'N': (0.0, -.3)}.get(face, (m * 1.0, .1))


def furniture_head(surf,c,x,y,scale,face,now):
    s = scale*c.scale*BODY_SCALE
    _ow[0] = max(2,round(2.15*s))
    draw_head(surf,c,lambda a,b:(x,y),s,(0,0),face,-1 if face=='W' else 1,c.anim,c.anim_t,now)


def draw_head(surf, c, P, s, hc, face, m, anim, at, now):
    L = c.look
    skin, hair, hat = L['skin'], L['hair'], L['hat']
    style = L['head']
    cx, cy = P(*hc)
    rx, ry = HEAD_RX * s, HEAD_RY * s
    side = face in 'EW'

    # Things behind the head: long hair, hood, elf ears (from the back)
    if style in ('long','bob') and face != 'N':
        back = -m * 3 * s if side else 0
        r = pygame.Rect(0, 0, rx * 2.12, ry * (2.45 if style=='long' else 1.9))
        r.midtop = (cx + back, cy - ry * .7)
        pygame.draw.rect(surf, OUT, r.inflate(3, 3), border_radius=int(6 * s))
        pygame.draw.rect(surf, shade(hair, .85), r, border_radius=int(6 * s))
    if style == 'hood':
        _ellipse(surf, hat, (cx - (m * 1.5 * s if side else 0), cy - 1 * s), rx * 1.12, ry * 1.18)
    if L['ears']:
        for sg in ((-1, 1) if not side else (-m,)):
            ex = cx + sg * rx * .92
            pts = [(ex, cy - 1 * s), (ex + sg * 4 * s, cy - 5 * s), (ex + sg * .5 * s, cy + 2 * s)]
            pygame.draw.polygon(surf, OUT, pts)
            pygame.draw.polygon(surf, skin, [(x * .9 + ex * .1, y) for x, y in pts])

    # The head itself
    if style=='buns':
        for sign in (-1,1):
            _ellipse(surf,hair,(cx+sign*rx*.85,cy-ry*.84),rx*.47,ry*.5)
    if style == 'hood' and face != 'N':
        _ellipse(surf, skin, (cx + (m * 1 * s if side else 0), cy + .8 * s), rx * .86, ry * .84)
    elif style == 'hood':
        _ellipse(surf, hat, (cx, cy), rx, ry)
    else:
        _ellipse(surf, skin, (cx, cy), rx, ry)

    # Hair and hats
    top = pygame.Rect(0, 0, rx * 2, ry * 2)
    top.center = (cx, cy)
    if style in ('short', 'spiky', 'long', 'curls', 'bob', 'buns', 'swoop'):
        cap_h = ry * (1.15 if face != 'N' else 2.0)
        clip = surf.get_clip()
        surf.set_clip(pygame.Rect(top.x - 2, top.y - 2, top.w + 4, cap_h).clip(clip))
        _ellipse(surf, hair, (cx - (m * 2 * s if side else 0), cy), rx * 1.02, ry * 1.02, outline=False)
        surf.set_clip(clip)
        if side and face != 'N':
            # sideburn back of the head
            _ellipse(surf, hair, (cx - m * rx * .55, cy + 1 * s), rx * .45, ry * .7, outline=False)
        if style=='swoop' and face!='N':
            pts = [(cx+dx*rx*m,cy+dy*ry) for dx,dy in
                   [(-.95,-.15),(-.63,-.88),(.15,-1.12),(.96,-.55),(.42,-.63),(-.45,-.04),(-.84,.4)]]
            pygame.draw.polygon(surf,hair,pts)
        if style == 'curls':
            for color,radius in ((OUT,4.05),(hair,3.5)):
                for i in range(-3,4):
                    _ellipse(surf,color,(cx+i*3*s,cy-ry+i*i*.49*s),radius*s,radius*s,outline=False)
            _ellipse(surf,hair,(cx,cy-ry*.53),rx*.95,ry*.42,outline=False)
        if style=='bob' and face!='N':
            for d in (-1,1):
                _ellipse(surf,hair,(cx+d*rx*.88,cy+.5*s),rx*.2,ry*.75,outline=False)
        if style == 'spiky':
            for k in range(-2, 3):
                bx = cx + k * 4 * s - (m * 2 * s if side else 0)
                by = cy - ry * .82 + abs(k) * 1.2 * s
                pts = [(bx - 2.6 * s, by + 1 * s), (bx + (-m * 2 * s if side else k * .6 * s), by - 5.5 * s), (bx + 2.6 * s, by + 1 * s)]
                pygame.draw.polygon(surf, OUT, pts)
                pygame.draw.polygon(surf, hair, [(x, y + .8) for x, y in pts])
    elif style == 'beanie':
        clip = surf.get_clip()
        surf.set_clip(pygame.Rect(top.x - 3, top.y - 3, top.w + 6, ry * (1.0 if face != 'N' else 1.4) + 3).clip(clip))
        _ellipse(surf, hat, (cx, cy + .5 * s), rx * 1.05, ry * 1.08)
        surf.set_clip(clip)
        band = pygame.Rect(0, 0, rx * 2.15, 4.2 * s)
        band.center = (cx, cy - ry * .02 if face != 'N' else cy + ry * .38)
        pygame.draw.rect(surf, OUT, band.inflate(2, 2), border_radius=int(2 * s))
        pygame.draw.rect(surf, shade(hat, .78), band, border_radius=int(2 * s))
    elif style == 'cap':
        clip = surf.get_clip()
        surf.set_clip(pygame.Rect(top.x - 3, top.y - 3, top.w + 6, ry * .95 + 3).clip(clip))
        _ellipse(surf, hat, (cx, cy + .5 * s), rx * 1.04, ry * 1.06)
        surf.set_clip(clip)
        if side:
            brim = [(cx + m * rx * .2, cy - ry * .15), (cx + m * (rx + 7 * s), cy - ry * .05),
                    (cx + m * (rx + 6 * s), cy + ry * .12), (cx + m * rx * .2, cy + ry * .1)]
            pygame.draw.polygon(surf, OUT, brim)
            pygame.draw.polygon(surf, shade(hat, .8), [(x, y + .8) for x, y in brim[:2]] + [(x, y - .8) for x, y in brim[2:]])
        elif face == 'S':
            _ellipse(surf, shade(hat, .8), (cx, cy - ry * .05), rx * .95, 2.4 * s)
        pygame.draw.circle(surf, shade(hat, .7), (cx, cy - ry * .9), max(1, 1.2 * s))
    elif style == 'bald':
        pygame.draw.ellipse(surf, shade(skin, 1.12), (cx - rx * .5, cy - ry * .85, rx * .5, ry * .35))
    if L['leaves']:
        for k, dx in enumerate((-3, 1.5)):
            base = (cx + dx * s, cy - ry * .95)
            tip = (base[0] + (k * 2 - 1) * 4 * s, base[1] - 5 * s)
            pygame.draw.line(surf, OUT, base, tip, max(2, int(2.6 * s)))
            _ellipse(surf, (110, 170, 80), tip, 2.6 * s, 1.8 * s)

    if L.get('dummy'):
        patch = pygame.Rect(0, 0, 5 * s, 4.5 * s)
        patch.center = (cx - (m * rx * .5 if side else rx * .45), cy - ry * .5)
        pygame.draw.rect(surf, shade(skin, .82), patch)
        pygame.draw.rect(surf, OUT, patch, max(1, int(.8 * s)))
        for k in range(3):
            bx = cx - 2 * s + k * 2 * s
            pygame.draw.line(surf, (226, 196, 110), (bx, cy - ry * .9), (bx + (k - 1) * 1.5 * s, cy - ry * 1.25),
                             max(1, int(1.2 * s)))
    if face == 'N':
        return

    # Face: two big oval eyes that touch, small pupils, a small mouth line.
    lx, ly = _look_dir(c, face, m)
    fs = ('dead' if not getattr(c, 'alive', True) else 'dazed' if getattr(c, 'stun', 0) > 0
          else 'ouch' if getattr(c, 'ouch', 0) > 0 else None)
    blink = (now * 1.0 + L['blink']) % 4.3 < .12 and fs is None
    tired = anim in ('rest', 'pant', 'wipe')
    sweaty = tired or (hasattr(c, 'tiredness') and c.tiredness() > .7)     # beads of sweat warn before they stop
    squint = anim == 'aim' and at > .35
    eye_w, eye_h = 3.0 * s, {'round':3.,'wide':4.1,'sleepy':2.35}.get(L.get('eyes'),3.6) * s
    if side:
        eyes = [(cx + m * rx * .58, cy - .6 * s, 1.0), (cx + m * rx * .14, cy - .6 * s, .85)]
    else:
        eyes = [(cx - eye_w * .98, cy - .8 * s, 1.0), (cx + eye_w * .98, cy - .8 * s, 1.0)]
    for k, (ex, ey, size) in enumerate(eyes):
        w_, h_ = eye_w * size, eye_h * size
        closed = anim=='sleeping' or blink or (squint and ((k == 1) if side else (k == (0 if lx >= 0 else 1))))
        if closed:
            pygame.draw.line(surf, OUT, (ex - w_ * .8, ey + h_ * .2), (ex + w_ * .8, ey + h_ * .2), max(1, int(1.3 * s)))
            continue
        if fs == 'ouch':
            # Squeezed shut: > <
            sg = 1 if (k == 0) != side else -1
            pygame.draw.lines(surf, OUT, False, [(ex - sg * w_ * .7, ey - h_ * .55), (ex + sg * w_ * .6, ey),
                                                 (ex - sg * w_ * .7, ey + h_ * .55)], max(1, int(1.4 * s)))
            continue
        _ellipse(surf, EYE_WHITE, (ex, ey), w_, h_, outline=s >= .7)
        if fs == 'dead':
            r_ = w_ * .6
            for sg in (-1, 1):
                pygame.draw.line(surf, PUPIL, (ex - r_, ey - sg * r_), (ex + r_, ey + sg * r_), max(1, int(1.3 * s)))
            continue
        if fs == 'dazed':
            spin = now * 9 + k * 3
            for j in range(4):
                rr = (.4 + j * .55) * s
                a = spin + j * 1.6
                pygame.draw.circle(surf, PUPIL, (ex + math.cos(a) * rr, ey + math.sin(a) * rr), max(1, .55 * s))
            continue
        gaze = ex + lx*w_*.45, ey + ly*h_*.4
        if L.get('iris'):
            pygame.draw.circle(surf,L['iris'],gaze,max(1,1.65*s*size))
        pygame.draw.circle(surf,PUPIL,gaze,max(1,(.88 if L.get('iris') else 1.1)*s))
        if s >= 2:
            pygame.draw.circle(surf, EYE_WHITE, (ex + lx*w_*.45 - .35*s, ey + ly*h_*.4 - .4*s), .32*s)
        if tired:
            pygame.draw.rect(surf, skin, (ex - w_ - 1, ey - h_ - 1, w_ * 2 + 2, h_ + 1))
            pygame.draw.line(surf, OUT, (ex - w_, ey), (ex + w_, ey), max(1, int(s)))
    if L.get('glasses'):
        for ex, ey, size in eyes:
            pygame.draw.circle(surf, (40, 36, 34), (ex, ey), eye_w * size * 1.25, max(1, int(1.1 * s)))
        if not side:
            pygame.draw.line(surf, (40, 36, 34), (eyes[0][0] + eye_w * 1.2, eyes[0][1]), (eyes[1][0] - eye_w * 1.2, eyes[1][1]),
                             max(1, int(s)))
    # Brows: set hard while working or aiming.
    if anim in ('swing', 'aim', 'pull', 'attack', 'stab') and fs is None:
        for k, (ex, ey, size) in enumerate(eyes):
            inner = 1 if (ex - cx) < 0 else -1
            if side:
                inner = m
            a = (ex - eye_w * .9, ey - eye_h * 1.15 - (1.2 * s if inner < 0 else 0))
            b = (ex + eye_w * .9, ey - eye_h * 1.15 - (1.2 * s if inner > 0 else 0))
            pygame.draw.line(surf, OUT, a, b, max(1, int(1.4 * s)))
    if L.get('freckles'):
        for side_sign in ((m,) if side else (-1,1)):
            for dx,dy in ((0,0),(1,-1.2),(1.65,.4)):
                u = (.7 if side else 6) + dx
                v = (4.3 if side else 3) + dy
                pygame.draw.circle(surf,shade(skin,.64),(cx+side_sign*u*s,cy+v*s),max(1,.44*s))
    # Mouth (hidden by a beard)
    mx = cx + (m * rx * .5 if side else 0)
    my = cy + ry * .55
    if fs == 'dead' or (fs == 'ouch' and not L['beard']):
        # Tongue out (dead) or a yelp (ouch).
        if fs == 'dead':
            pygame.draw.line(surf, OUT, (mx - 2.5 * s, my), (mx + 2.5 * s, my), max(1, int(1.1 * s)))
            tongue = pygame.Rect(0, 0, 2.8 * s, 3.6 * s)
            tongue.midtop = (mx + .8 * s, my)
            pygame.draw.ellipse(surf, OUT, tongue.inflate(2, 2))
            pygame.draw.ellipse(surf, (226, 96, 120), tongue)
        else:
            _ellipse(surf, (90, 30, 30), (mx, my), 2.0 * s, 1.6 * s)
    elif L.get('dummy'):
        # Stitched mouth and a sewn-on patch.
        pts = [(mx - 3 * s + k * 1.5 * s, my + (.8 if k % 2 else -.8) * s) for k in range(5)]
        pygame.draw.lines(surf, OUT, False, pts, max(1, int(1.1 * s)))
        for k in range(5):
            x_ = mx - 3 * s + k * 1.5 * s
            pygame.draw.line(surf, OUT, (x_, my - 1.4 * s), (x_, my + 1.4 * s), max(1, int(.7 * s)))
    elif L['beard']:
        beard = pygame.Rect(0, 0, (rx * 1.15 if not side else rx * .9), ry * .85)
        beard.midtop = (cx + (m * rx * .3 if side else 0), cy + ry * .2)
        pygame.draw.ellipse(surf, OUT, beard.inflate(3, 3))
        pygame.draw.ellipse(surf, shade(hair, .95), beard)
        pygame.draw.line(surf, OUT, (mx - 1.5 * s, my), (mx + 1.5 * s, my), max(1, int(s)))
    elif c.carry and c.carry.kind in ('stone', 'limestone', 'deer_carcass'):
        pts = [(mx - 2.5 * s + k * 1.25 * s, my + (1 if k % 2 else -1) * .6 * s) for k in range(5)]
        pygame.draw.lines(surf, OUT, False, pts, max(1, int(s)))
    elif anim == 'pant':
        _ellipse(surf, (90, 30, 30), (mx, my), 2.2 * s, (1.2 + .9 * math.sin(at * 2 * math.pi)) * s)
    elif (anim == 'swing' and .45 < at < .7) or (anim == 'attack' and at > .3) or anim == 'stab':
        big = 1.0 + (WEAPONS.get(c.attack_w, WEAPONS['axe'])['weight'] if anim == 'attack' else 0)
        _ellipse(surf, (90, 30, 30), (mx, my), 1.6 * s * big, 1.2 * s * big)
    elif L.get('smile'):
        pygame.draw.lines(surf,OUT,False,[(mx-2*s,my-s),(mx-s,my),(mx+s,my),(mx+2*s,my-s)],max(1,round(.73*s)))
    else:
        pygame.draw.line(surf, OUT, (mx - 2 * s, my), (mx + 2 * s, my), max(1, int(1.1 * s)))
    if sweaty:
        for k in range(2):
            yy = cy - ry * .4 + ((now * 10 + k * 5) % 9) * s
            pygame.draw.circle(surf, (170, 210, 255), (cx - (m if side else 1) * (rx + (1 + k * 2) * s), yy), max(1, 1.2 * s))
