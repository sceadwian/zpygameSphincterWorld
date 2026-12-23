"""Camera and the world renderer: terrain, zones and marks, ground items, depth-sorted trees/crops/people/
deer, then effects (shots, smoke, chips, blood) and floating text. Reads the world, never changes it.
"""
import math
from collections import OrderedDict

import pygame

from . import art, people, field_art, cart_art, yard, build_art
from .config import TILE, ZOOM_MIN, ZOOM_MAX, ZOOM_START
from .tiles import ROCKS, WATER, ROCK_WORK, tree_kind, TREE_FALL


class Camera:
    def __init__(self, view_w, view_h):
        self.zoom = ZOOM_START
        self.x = 0.0
        self.y = 0.0
        self.view_w, self.view_h = view_w, view_h

    @property
    def T(self):
        return max(8, int(round(TILE * self.zoom)))

    def center_on(self, wx, wy):
        T = self.T
        self.x = wx * T - self.view_w / 2
        self.y = wy * T - self.view_h / 2

    def to_screen(self, wx, wy, wz=0.0):
        T = self.T
        return wx * T - self.x, (wy - wz) * T - self.y

    def to_world(self, sx, sy):
        T = self.T
        return (sx + self.x) / T, (sy + self.y) / T

    def zoom_at(self, factor, sx, sy):
        wx, wy = self.to_world(sx, sy)
        self.zoom = max(ZOOM_MIN, min(ZOOM_MAX, self.zoom * factor))
        T = self.T
        self.x = wx * T - sx
        self.y = wy * T - sy

    def clamp(self, w):
        T = self.T
        margin = 200
        self.x = max(-margin, min(w.w * T - self.view_w + margin, self.x))
        self.y = max(-margin, min(w.h * T - self.view_h + margin, self.y))


class Renderer:
    def __init__(self):
        self.tiles = art.TileArt()
        self.font = pygame.font.SysFont('segoeui,arial', 13, bold=True)
        self.small = pygame.font.SysFont('segoeui,arial', 11, bold=True)
        self.pop_font = pygame.font.SysFont('segoeui,arial', 14, bold=True)
        self.overlay = None
        self.chunks = OrderedDict()      # (cx, cy) -> cached terrain surface for the current tile size
        self.chunk_T = None
        self.chunk_n = 16
        self.tree_sprites = {}
        self.arch = build_art.Architecture()
        self.pixel = False
        self.word_fonts = {}
        self.word_cache = {}

    # --- pixel mode ----------------------------------------------------------------------------------
    def _creature(self, surf, sx, sy, T, draw, body=None, bh=.45):
        """Supersample cutouts by default. V restores the chunky pixel look."""
        k = max(1, T // 24) if self.pixel else .5
        if body is not None and (body.squash > .01 or body.z > .01 or abs(body.spin) % 360 > 1.0):
            self._tumbling(surf, sx, sy, T, draw, body, bh, k)
            return
        if k == 1:
            draw(surf, sx, sy, T)                 # zoomed out: the plain drawing is already pixel-sized
            return
        ts = T / k
        size = int(ts * 3.2) + 8
        img = pygame.Surface((size, size), pygame.SRCALPHA)
        ax, ay = size / 2, size - ts * .95
        draw(img, ax, ay, ts)
        if self.pixel:
            img = pygame.transform.scale(img, (size * k, size * k))
        else:
            img = pygame.transform.smoothscale(img, (size // 2, size // 2))
        surf.blit(img, (round(sx - ax * k), round(sy - ay * k)))

    def _tumbling(self, surf, sx, sy, T, draw, body, bh, k):
        ts = T / k
        S = int(ts * 3.4) + 8
        img = pygame.Surface((S, S), pygame.SRCALPHA)
        art.NO_SHADOW[0] = True
        try:
            draw(img, S / 2, S / 2 + bh * ts, ts)      # the middle of the body sits at the centre
        finally:
            art.NO_SHADOW[0] = False
        sq = body.squash
        fx, fy = 1 + .4 * sq, 1 - .35 * sq
        if sq > .01:
            img = pygame.transform.scale(img, (max(1, int(S * fx)), max(1, int(S * fy))))
        spin = body.spin
        if abs(spin) % 360 > 1.0:
            img = pygame.transform.rotate(img, -spin)
        if k > 1:
            img = pygame.transform.scale(img, (img.get_width() * k, img.get_height() * k))
        elif k < 1:
            img = pygame.transform.smoothscale(img, (img.get_width() // 2, img.get_height() // 2))
        half = math.sin(math.radians(spin) / 2) ** 2      # 0 upright, 1 upside down
        turned = abs(math.sin(math.radians(spin)))        # 1 on its side
        ph = bh * T * fy * (1 - .55 * half - .3 * turned)
        lift = body.z * T * .8
        shrink = 1 / (1 + body.z * .8)
        art.shadow(surf, sx, sy, T * .7 * shrink, T * .2 * shrink, 60)
        surf.blit(img, (round(sx - img.get_width() / 2), round(sy - ph - lift - img.get_height() / 2)))

    @staticmethod
    def _face(o):
        if not o.alive:
            return 'dead'
        if o.stun > 0:
            return 'dazed'
        return 'ouch' if o.ouch > 0 else None

    def _stars(self, surf, sx, sy, now, s, n=3):
        """Little stars circling a dazed head."""
        for k in range(n):
            a = now * 5 + k * 2 * math.pi / n
            x, y = sx + math.cos(a) * 9 * s, sy + math.sin(a) * 3 * s
            r = (2.6 + .8 * math.sin(a)) * s
            pts = [(x + math.cos(j * math.pi / 5 - math.pi / 2) * (r if j % 2 == 0 else r * .45),
                    y + math.sin(j * math.pi / 5 - math.pi / 2) * (r if j % 2 == 0 else r * .45)) for j in range(10)]
            pygame.draw.polygon(surf, (255, 230, 80), pts)
            pygame.draw.polygon(surf, (40, 30, 20), pts, max(1, int(.8 * s)))

    def _word(self, text, px, color):
        key = (text, px, color)
        img = self.word_cache.get(key)
        if img is None:
            f = self.word_fonts.get(px)
            if f is None:
                f = self.word_fonts[px] = pygame.font.SysFont('impact,arialblack,arial', px, bold=True)
            fill = f.render(text, True, color)
            ink = f.render(text, True, (24, 16, 14))
            o = max(2, px // 9)
            img = pygame.Surface((fill.get_width() + 2 * o, fill.get_height() + 2 * o), pygame.SRCALPHA)
            for dx in (-o, 0, o):
                for dy in (-o, 0, o):
                    img.blit(ink, (o + dx, o + dy))
            img.blit(ink, (o + o, o + o + 1))
            img.blit(fill, (o, o))
            if len(self.word_cache) > 120:
                self.word_cache.clear()
            self.word_cache[key] = img
        return img

    # --- caches ---------------------------------------------------------------------------------------
    def _terrain_chunk(self, w, cx, cy, T):
        key = (cx, cy)
        img = self.chunks.get(key)
        if img is not None:
            self.chunks.move_to_end(key)
            return img
        n = self.chunk_n
        img = pygame.Surface((n * T, n * T))
        img.fill((24, 22, 22))
        for ty in range(cy * n, min(w.h, cy * n + n)):
            for tx in range(cx * n, min(w.w, cx * n + n)):
                pos = ((tx - cx * n) * T, (ty - cy * n) * T)
                self.tiles.paint(img, pos, w, tx, ty, T)
        self.chunks[key] = img
        if len(self.chunks) > 64:
            self.chunks.popitem(last=False)
        return img

    def _tree_sprite(self, T, size, i):
        kind, variant = tree_kind(i)
        size = round(size * 10) / 10
        key = (T, size, kind, variant)
        img = self.tree_sprites.get(key)
        if img is None:
            wpx, hpx, ax, ay = art.tree_box(T, size)
            img = pygame.Surface((2*wpx, 2*hpx), pygame.SRCALPHA)
            art.draw_tree(img, 2*ax, 2*ay, 2*T, size, kind, variant)
            img = pygame.transform.smoothscale(img, (wpx, hpx))
            img = (img, ax, ay)
            if len(self.tree_sprites) > 400:
                self.tree_sprites.clear()
            self.tree_sprites[key] = img
        return img

    def draw(self, surf, w, cam, now, selected=None, drag=None, tool=None, hover_tile=None):
        vw, vh = surf.get_size()
        cam.view_w, cam.view_h = vw, vh
        if self.overlay is None or self.overlay.get_size() != (vw, vh):
            self.overlay = pygame.Surface((vw, vh), pygame.SRCALPHA)
        ov = self.overlay
        ov.fill((0, 0, 0, 0))
        T = cam.T
        s = T / 32
        surf.fill((24, 22, 22))
        x0 = max(0, int(cam.x // T))
        y0 = max(0, int(cam.y // T))
        x1 = min(w.w, int((cam.x + vw) // T) + 2)
        y1 = min(w.h, int((cam.y + vh) // T) + 3)

        # Terrain, from cached chunks (rebuilt when the zoom changes or a tile in them changes)
        if T != self.chunk_T:
            self.chunks.clear()
            self.chunk_T = T
            self.chunk_n = max(4, 512 // T)
        n = self.chunk_n
        if w.changed:
            for i in w.changed:
                tx, ty = w.xy(i)
                self.chunks.pop((tx // n, ty // n), None)
            w.changed.clear()
        for cy in range(y0 // n, (y1 - 1) // n + 1):
            for cx in range(x0 // n, (x1 - 1) // n + 1):
                surf.blit(self._terrain_chunk(w, cx, cy, T), (cx * n * T - cam.x, cy * n * T - cam.y))
        tiles = w.tiles
        if T >= 24:
            for ty in range(y0, y1):
                row = ty * w.w
                for tx in range(x0, x1):
                    if tiles[row + tx] == WATER:
                        art.water_glint(surf, tx * T - cam.x, ty * T - cam.y, T, now, (tx * 5 + ty * 3) % 11)
        for i, done in w.damage.items():
            tx, ty = w.xy(i)
            if x0 <= tx < x1 and y0 <= ty < y1 and tiles[i] in ROCKS:
                art.cracks(surf, tx * T - cam.x, ty * T - cam.y, T, done / ROCK_WORK[tiles[i]], i)

        for i, resource in w.sources.items():
            tx,ty = w.xy(i)
            if i not in w.trees and x0 <= tx < x1 and y0 <= ty < y1:
                field_art.source(surf,*cam.to_screen(tx+.5,ty+.5),T,resource)

        self.arch.layer(surf,w,cam,0)
        self.arch.sites(surf,w,cam)
        self.arch.layer(surf,w,cam,1)
        # Zones and marks
        for i in w.fields:
            tx, ty = w.xy(i)
            if x0 <= tx < x1 and y0 <= ty < y1:
                sx, sy = tx * T - cam.x, ty * T - cam.y
                if i in w.tilled:
                    art.tilled(surf, sx, sy, T)
                    pygame.draw.rect(ov, (120, 220, 90, 70), (sx, sy, T, T), max(1, int(s)))
                else:
                    self._dash_rect(surf, (150, 226, 110), sx + 2, sy + 2, T - 4, T - 4, max(1, int(1.5 * s)))
        for i in w.stockpile:
            tx, ty = w.xy(i)
            if x0 <= tx < x1 and y0 <= ty < y1:
                sx, sy = tx * T - cam.x, ty * T - cam.y
                pygame.draw.rect(ov, (90, 150, 230, 38), (sx, sy, T, T))
                pygame.draw.rect(ov, (120, 180, 255, 110), (sx, sy, T, T), 1)
        for i in w.mine_marks:
            tx, ty = w.xy(i)
            if x0 <= tx < x1 and y0 <= ty < y1:
                sx, sy = tx * T - cam.x, ty * T - cam.y
                self._dash_rect(surf, (255, 214, 70), sx + 2, sy + 2, T - 4, T - 4, max(1, int(2 * s)))
                self._pick_glyph(surf, sx + T / 2, sy + T / 2, s)
        for i in w.chop_marks:
            tx, ty = w.xy(i)
            if x0 <= tx < x1 and y0 <= ty < y1:
                sx, sy = tx * T - cam.x, ty * T - cam.y
                self._dash_rect(surf, (255, 214, 70), sx + 4, sy + 4, T - 8, T - 8, max(1, int(2 * s)))

        # Ground decals: blood and spent cases
        for d in w.fx.decals:
            px, py = cam.to_screen(d[0], d[1])
            if -10 < px < vw + 10 and -10 < py < vh + 10:
                fade = min(1.0, d[3] / 6)
                if d[2] == 'blood':
                    pygame.draw.circle(ov, (120, 10, 14, int(200 * fade)), (px, py), max(1, d[5] * s))
                elif d[2] == 'pool':
                    grow = min(1.0, (d[4] - d[3]) / 3.0) ** .5
                    r = d[5] * T * grow
                    pygame.draw.ellipse(ov, (112, 8, 14, int(215 * fade)), (px - r, py - r * .5, r * 2, r))
                    pygame.draw.ellipse(ov, (150, 22, 28, int(140 * fade)),
                                        (px - r * .55, py - r * .32, r * .7, r * .3))
                elif d[2] == 'splat':
                    ang, length, seed = d[5]
                    ux, uy = math.cos(ang), math.sin(ang) * .6
                    n = 4
                    for j in range(n):
                        f = j / (n - 1)
                        rr = (3.4 - 2.2 * f) * s * (1 + length)
                        pygame.draw.circle(ov, (132, 10, 16, int(210 * fade)),
                                           (px + ux * f * length * T, py + uy * f * length * T), max(1, rr))
                    for j in range(3):
                        a = ang + (seed - .5) * 2 + j * .9 - .9
                        dd = (.3 + .5 * ((seed * (j + 3) * 7) % 1)) * length * T + 4 * s
                        pygame.draw.circle(ov, (132, 10, 16, int(210 * fade)),
                                           (px + math.cos(a) * dd, py + math.sin(a) * dd * .6), max(1, 1.3 * s))
                elif d[2] == 'shell':
                    ex, ey = math.cos(d[5]) * 2.2 * s, math.sin(d[5]) * 2.2 * s
                    pygame.draw.line(surf, (200, 160, 66), (px - ex, py - ey), (px + ex, py + ey), max(1, int(1.6 * s)))
        surf.blit(ov, (0, 0))
        ov.fill((0, 0, 0, 0))
        for d in w.fx.decals:
            if d[2] in ('gib', 'eye', 'antler', 'straw'):
                px, py = cam.to_screen(d[0], d[1])
                if -10 < px < vw + 10 and -10 < py < vh + 10:
                    self._bit(surf, d[2], px, py, d[5], s, d[0] * 7.3 + d[1])

        for i,name in w.fixtures.items():
            tx,ty = w.xy(i)
            if i in w.benches or w.tank_tiles.get(i,i)!=i:
                continue
            if x0 <= tx < x1 and y0 <= ty < y1:
                yard.draw(surf,*cam.to_screen(tx+.5,ty+.85),T,name,i in w.firing,w.items.get(i),now=w.time,working=('store',i) in w.reserved or ('item',i) in w.reserved)

        # Items lying on the ground
        for i, st in w.items.items():
            tx, ty = w.xy(i)
            if x0 <= tx < x1 and y0 <= ty < y1:
                cx, cy = tx * T - cam.x + T / 2, ty * T - cam.y + T * .58
                if st.kind != 'deer_carcass':
                    if i not in w.fixtures:
                        art.draw_item(surf, st.kind, st.count, cx, cy, T, st.meta, now)
                    art.draw_count(surf, self.small, st.count, tx * T - cam.x + T * .62, ty * T - cam.y + T * .62)

        for i, (kind, edges, t) in w.fx.collapses.items():
            tx, ty = w.xy(i)
            if x0 <= tx < x1 and y0 <= ty < y1:
                self.tiles.collapse(surf, cam.to_screen(tx, ty), i, kind, edges, t)

        # Depth-sorted things that stand up: trees, crops, carcasses, colonists, deer
        things = []
        trees = w.trees
        for ty in range(y0, min(w.h, y1 + 2)):
            row = ty * w.w
            for tx in range(max(0, x0 - 1), min(w.w, x1 + 1)):
                i = row + tx
                if i in trees:
                    things.append((ty + .8, 0, i, trees[i]))
                elif i in w.stumps:
                    things.append((ty + .7, 6, i, w.stumps[i]))
        for f in w.falling:
            tx, ty = w.xy(f['i'])
            if x0 - 3 <= tx < x1 + 3 and y0 <= ty < y1 + 3:
                things.append((ty + .81, 7, f['i'], f))
        for i, crop in w.crops.items():
            tx, ty = w.xy(i)
            if x0 <= tx < x1 and y0 <= ty < y1 + 2:
                things.append((ty + .75, 1, i, crop))
        for i in w.stubble:
            tx, ty = w.xy(i)
            if x0 <= tx < x1 and y0 <= ty < y1:
                things.append((ty + .7, 2, i, None))
        for i, st in w.items.items():
            if st.kind == 'deer_carcass':
                tx, ty = w.xy(i)
                if x0 - 1 <= tx < x1 + 1 and y0 <= ty < y1 + 1:
                    things.append((ty + .6, 5, i, st))
        for c in w.colonists:
            things.append((c.y + .3, 3, id(c), c))   # in front of the corn on its own tile
        for d in w.deer:
            things.append((d.y, 4, id(d), d))
        for d in w.dummies:
            things.append((d.y + .3, 8, id(d), d))
        for cart in w.carts:
            things.append((cart.y+.25,9,0,cart))
        for i,anchor in w.benches.items():
            if i==anchor:
                tx,ty = w.xy(i)
                if x0-2<=tx<x1 and y0-2<=ty<y1+1:
                    things.append((ty+.86,10,i,w.fixtures[i]))
        things.sort(key=lambda t: (t[0], t[1]))
        sway = math.sin(now * 1.3) * w.wind[0]
        for depth, kind, key, obj in things:
            if kind == 10:
                tx,ty = w.xy(key)
                worker = w.reserved.get(('bench',key))
                working = worker is not None and worker.label in (obj,'Stoking fire')
                occupant = worker if worker and worker.furniture==key else None
                direction = (0,1)
                if obj=='Chair':
                    for j in yard.furniture.around(w,key):
                        if w.fixtures.get(j)=='Table':
                            a,b = w.xy(j)
                            direction = (a-tx,b-ty)
                            break
                turn = w.turns.get(key,0)
                if occupant and occupant is selected:
                    pygame.draw.rect(surf,(255,225,120),(*cam.to_screen(tx,ty),T*(1 if turn%2 else yard.width(obj)),T*(yard.width(obj) if turn%2 else 1)),2)
                liquid,level = None,0
                if obj in yard.BATCHES:
                    for k,q in yard.current(w,key)[2].items():
                        if k in yard.LIQUIDS:
                            liquid = k
                            level = (w.bins.get(key,{}).get(k,0)/q+int(key in w.firing))/3
                            break
                yard.draw(surf,*cam.to_screen(tx+.5,ty+.85),T,obj,key in w.firing or (key in w.fueled and worker is not None),
                          occupant=occupant,direction=direction,turn=turn,
                          working=working,now=w.time,liquid=liquid,level=level,loaded=bool(w.bins.get(key)))
                if obj in yard.BATCHES:
                    yard.industry_art.status(surf,*cam.to_screen(tx,ty),T,w,key,working)
                if key in w.firing:
                    px,py = cam.to_screen(tx,ty+.94)
                    width = T*yard.width(obj)
                    pygame.draw.rect(surf,art.OUT,(px,py,width,5))
                    pygame.draw.rect(surf,(246,177,64),(px,py,width*(1-(w.firing[key]-w.time)/yard.burn_time(w,key)),4))
            elif kind == 9:
                cart_art.draw(surf,cam,obj)
            elif kind == 0:
                tx, ty = w.xy(key)
                img, ax, ay = self._tree_sprite(T, obj, key)
                shake = 0.0
                hit = w.tree_damage.get(key)
                if hit:
                    shake = math.sin(now * 40) * min(2.0, hit / 30) * (T / 32)
                bx, by = tx * T - cam.x + T / 2, ty * T - cam.y + T * .85
                surf.blit(img, (bx - ax + shake, by - ay))
                if key in w.sources:
                    field_art.source(surf,bx,by,T,w.sources[key],w.refills.get(key,0)<=w.time)
                if key in w.chop_marks:
                    self._axe_glyph(surf, bx, by - T * 1.25, s)
            elif kind == 6:
                tx, ty = w.xy(key)
                art.draw_stump(surf, tx * T - cam.x + T / 2, ty * T - cam.y + T * .85, T, obj)
            elif kind == 7:
                tx, ty = w.xy(key)
                img, ax, ay = self._tree_sprite(T, obj['size'], key)
                f = min(1.0, obj['t'] / TREE_FALL)
                ang = 88 * f ** 2.2                       # slow start, then it crashes down
                if obj['t'] > TREE_FALL:
                    ang += 4 * math.sin((obj['t'] - TREE_FALL) * 18) * max(0.0, 1 - (obj['t'] - TREE_FALL) * 2.5)
                # rotate around the trunk base: pad the sprite so the base sits at its centre
                wpx, hpx = img.get_size()
                pad = pygame.Surface((int(max(ax, wpx - ax) * 2) + 2, int(ay * 2) + 2), pygame.SRCALPHA)
                pad.blit(img, (pad.get_width() / 2 - ax, pad.get_height() / 2 - ay))
                rot = pygame.transform.rotate(pad, -ang * obj['dir'])
                if obj['t'] > TREE_FALL + .2:
                    rot.set_alpha(int(255 * max(0.0, 1 - (obj['t'] - TREE_FALL - .2) / .3)))
                bx, by = tx * T - cam.x + T / 2, ty * T - cam.y + T * .85
                surf.blit(rot, (bx - rot.get_width() / 2, by - rot.get_height() / 2))
            elif kind == 1:
                tx, ty = w.xy(key)
                anchor = cam.to_screen(tx+.5,ty+.78)
                breeze = sway + math.sin(now * 2 + key) * .3
                if obj.kind == 'corn':
                    art.draw_corn(surf,*anchor,T,obj.growth,breeze)
                else:
                    field_art.crop(surf,*anchor,T,obj.kind,obj.growth,breeze)
            elif kind == 2:
                tx, ty = w.xy(key)
                art.draw_stubble(surf, tx * T - cam.x + T / 2, ty * T - cam.y + T * .72, T)
            elif kind == 5:
                tx, ty = w.xy(key)
                m = obj.meta or {}
                bx, by = tx * T - cam.x + T / 2, ty * T - cam.y + T * .7
                if m.get('legs_up'):
                    # Legs in the air, tongue out: drawn standing, then turned over.
                    class _Up:
                        squash, z, spin = 0.0, 0.0, 180.0
                    self._creature(surf, bx, by, T, lambda t, x, y, tt, m=m: art.draw_deer(
                        t, x, y, tt, m.get('coat', (150, 98, 58)), m.get('size', 1.0), m.get('stag', False),
                        m.get('facing', 1), face='dead', species=m.get('species','deer')), _Up, .42 * m.get('size', 1.0))
                else:
                    art.draw_item(surf, obj.kind, obj.count, bx, by - T * .2, T, obj.meta)
            elif kind == 3:
                if obj.furniture is not None:
                    continue
                sx, sy = cam.to_screen(obj.x, obj.y)
                if -60 < sx < vw + 60 and -80 < sy < vh + 60:
                    sel = obj is selected
                    self._creature(surf, sx, sy + T * .22, T,
                                   lambda t, x, y, tt, c=obj, sel=sel: people.draw_colonist(t, c, x, y, tt, now, None, sel),
                                   obj, .5)
                    people.draw_label(surf, obj, sx, sy + T * .22, T, self.small)
                    if obj.stun > 0:
                        self._stars(surf, sx, sy + T * .22 - T * 1.15 * obj.scale, now, s)
            elif kind == 8:
                sx, sy = cam.to_screen(obj.x, obj.y)
                if -60 < sx < vw + 60 and -80 < sy < vh + 60:
                    if obj.z <= 0 and obj.spin == 0:
                        # the post it stands on
                        pygame.draw.line(surf, (60, 44, 30), (sx, sy + T * .22), (sx, sy + T * .32), max(2, int(3 * s)))
                    self._creature(surf, sx, sy + T * .22, T,
                                   lambda t, x, y, tt, c=obj: people.draw_colonist(t, c, x, y, tt, now, None, False),
                                   obj, .5)
                    if obj.hunt_mark and obj.alive:
                        self._crosshair(surf, sx, sy - T * 1.25, s)
                    if not obj.alive and obj.down_time > 0 and not obj.z:
                        img = self.small.render(f'up in {obj.down_time:.0f}', True, (230, 220, 200))
                        surf.blit(img, (sx - img.get_width() / 2, sy - T * .6))
            else:
                sx, sy = cam.to_screen(obj.x, obj.y)
                if -60 < sx < vw + 60 and -60 < sy < vh + 60:
                    upside = abs(((obj.spin % 360) - 180)) < 60
                    lying = 0.0 if upside else obj.fall
                    self._creature(surf, sx, sy + T * .2, T, lambda t, x, y, tt, d=obj, ly=lying: art.draw_deer(
                        t, x, y, tt, d.coat, d.size, d.stag, d.facing_x, d.walk_phase, d.moving, d.state == 'flee',
                        d.head_down, ly, d.state == 'flee', d.hunt_mark, self._face(d), d.species), obj, .42 * obj.size)
                    if obj.stun > 0 and obj.alive:
                        self._stars(surf, sx + obj.facing_x * T * .45, sy - T * .55 * obj.size, now, s)

        self._effects(surf, ov, w, cam, s)
        if w.layers[2] and w.show_roofs and not (w.architect or w.plan):
            # Workshop sparks and sawdust stay beneath the roof.
            surf.blit(ov, (0, 0))
            ov.fill((0, 0, 0, 0))
            self.arch.layer(surf,w,cam,2)
        # Selected colonist: route and current target
        if selected is not None and selected.path:
            pts = [cam.to_screen(selected.x, selected.y)] + [cam.to_screen(x + .5, y + .5) for x, y in selected.path]
            if len(pts) > 1:
                pygame.draw.lines(ov, (255, 240, 160, 130), False, pts, max(1, int(2 * s)))
                pygame.draw.circle(ov, (255, 240, 160, 160), pts[-1], 4 * s)
        if selected is not None and selected.aim_point and selected.anim == 'aim':
            mx, my, mz = selected.muzzle()
            ax, ay, az = selected.aim_point
            a = cam.to_screen(mx, my, mz)
            b = cam.to_screen(ax, ay, az)
            pygame.draw.line(ov, (255, 80, 60, int(60 + 120 * selected.anim_t)), a, b, 1)

        surf.blit(ov, (0, 0))

        # Impact stars and comic words
        for x, y, z, life, max_life, size in w.fx.pows:
            px, py = cam.to_screen(x, y, z)
            f = life / max_life
            r = size * T * .42 * (.55 + .45 * f)
            n = 7
            pts = [(px + math.cos(j * math.pi / n + .3) * (r if j % 2 == 0 else r * .45),
                    py + math.sin(j * math.pi / n + .3) * (r if j % 2 == 0 else r * .45) * .8) for j in range(2 * n)]
            pygame.draw.polygon(surf, (255, 236, 120), pts)
            pygame.draw.polygon(surf, (30, 20, 16), pts, max(1, int(1.4 * s)))
            pygame.draw.circle(surf, (255, 255, 240), (px, py), max(1, r * .3))
        for x, y, text, size, color, life, max_life, tilt in w.fx.words:
            px, py = cam.to_screen(x, y)
            age = max_life - life
            pop = 1.0 + .6 * max(0.0, 1 - age / .1)
            img = self._word(text, int(max(12, min(44, 13 * size * max(.8, min(1.4, s))))), color)
            if pop > 1.01:
                img = pygame.transform.scale(img, (int(img.get_width() * pop), int(img.get_height() * pop)))
            img = pygame.transform.rotate(img, math.degrees(tilt))
            if life < .25:
                img.set_alpha(int(255 * life / .25))
            surf.blit(img, (px - img.get_width() / 2, py - img.get_height() / 2))

        # Floating text
        for x, y, text, color, life in w.fx.popups:
            px, py = cam.to_screen(x, y - (1.4 - life) * .6)
            img = self.pop_font.render(text, True, color)
            img.set_alpha(int(255 * min(1.0, life / .5)))
            shadow = self.pop_font.render(text, True, (0, 0, 0))
            shadow.set_alpha(int(200 * min(1.0, life / .5)))
            surf.blit(shadow, (px - img.get_width() / 2 + 1, py + 1))
            surf.blit(img, (px - img.get_width() / 2, py))

        if w.plan and hover_tile:
            a,b = hover_tile
            turn = w.rotation if w.plan in yard.furniture.HINTS else 0
            width,height = (1,yard.width(w.plan)) if turn%2 else (yard.width(w.plan),1)
            if w.plan in yard.industry.TANKS:
                width,height = 2,2
            ok = yard.fits(w,a,b,w.plan)
            color = (86,246,165) if ok and w.plan!='Remove' else (252,98,73)
            if w.plan!='Remove':
                yard.draw(surf,*cam.to_screen(a+.5,b+.85),T,w.plan,turn=turn)
            pygame.draw.rect(surf,color,(*cam.to_screen(a,b),T*width,T*height),max(2,T//16))
            if w.plan in yard.BATCHES:
                for u,v in yard.stands(w,a,b,w.plan):
                    pygame.draw.circle(surf,color,cam.to_screen(u+.5,v+.5),max(3,T//6),max(2,T//20))
            return

        if w.architect and hover_tile:
            a,b = drag or (hover_tile,hover_tile)
            w.preview_count = self.arch.preview(surf,w,cam,a,b)
            return
        # Drag preview and hover box
        if drag is not None:
            (ax, ay), (bx, by) = drag
            r = pygame.Rect(min(ax, bx) * T - cam.x, min(ay, by) * T - cam.y,
                            (abs(bx - ax) + 1) * T, (abs(by - ay) + 1) * T)
            col = {'mine': (255, 214, 70), 'field': (120, 220, 90), 'stockpile': (120, 180, 255),
                   'cancel': (255, 110, 90)}.get(tool, (255, 255, 255))
            pygame.draw.rect(surf, col, r, 2)
        elif hover_tile is not None and w.inside(*hover_tile):
            tx, ty = hover_tile
            pygame.draw.rect(surf, (255, 255, 255), (tx * T - cam.x, ty * T - cam.y, T, T), 1)

    def _effects(self, surf, ov, w, cam, s):
        T = cam.T
        for st in w.fx.smoke:
            x, y, z, r, grow, life, max_life, shade = st
            px, py = cam.to_screen(x, y, z)
            a = int(120 * (life / max_life))
            pygame.draw.circle(ov, (shade, shade, shade, a), (px, py), max(1, r * T))
        for p in w.fx.particles:
            px, py = cam.to_screen(p.x, p.y, p.z)
            size = max(1, p.size * s)
            if p.kind == 'shell':
                pygame.draw.line(surf, p.color, (px - size, py), (px + size, py), max(1, int(1.6 * s)))
            elif p.kind == 'rubble':
                radius = size * min(1, p.life * 5)
                if radius >= 1:
                    art._rock_lump(surf, px, py, radius, p.color, int(p.size * 100))
            elif p.kind == 'spark':
                pygame.draw.circle(surf, p.color, (px, py), max(1, size * .7))
            elif p.kind == 'blood':
                pygame.draw.circle(surf, p.color, (px, py), max(1, size * .6))
            elif p.kind in ('gib', 'eye', 'antler', 'straw'):
                self._bit(surf, p.kind, px, py, (p.size, p.color) if p.kind != 'straw' else p.x * 3, s,
                          p.x * 7.3 + p.y, p.life * 9)
            else:
                pygame.draw.rect(surf, p.color, (px - size / 2, py - size / 2, size, size))
            if p.z > .05:
                pygame.draw.circle(ov, (0, 0, 0, 50), cam.to_screen(p.x, p.y), max(1, size * .5))
        for b in w.bullets:
            f = b.frac
            head = b.point(f)
            tail = b.point(max(0.0, f - 1.6 / max(1.0, b.dist)))
            hp, tp = cam.to_screen(*head), cam.to_screen(*tail)
            pygame.draw.line(ov, (255, 236, 170, 110), tp, hp, max(1, int(3 * s)))
            pygame.draw.line(surf, (255, 250, 220), cam.to_screen(*b.point(max(0.0, f - .5 / max(1.0, b.dist)))), hp,
                             max(1, int(1.4 * s)))
        for x, y, z, ang, life in w.fx.flashes:
            px, py = cam.to_screen(x, y, z)
            k = life / .07
            L = (9 + 5 * k) * s
            tip = (px + math.cos(ang) * L, py + math.sin(ang) * L)
            side = (math.cos(ang + 1.6) * 4 * s * k, math.sin(ang + 1.6) * 4 * s * k)
            pygame.draw.circle(ov, (255, 220, 120, int(120 * k)), (px, py), 12 * s * k + 2)
            pygame.draw.polygon(surf, (255, 236, 150), [(px + side[0], py + side[1]), tip, (px - side[0], py - side[1])])
            pygame.draw.circle(surf, (255, 255, 230), (px, py), max(1, 3 * s * k))

    def _dash_rect(self, surf, color, x, y, w, h, width):
        dash = max(3, int(w / 6))
        for k in range(0, int(w), dash * 2):
            pygame.draw.line(surf, color, (x + k, y), (x + min(w, k + dash), y), width)
            pygame.draw.line(surf, color, (x + k, y + h), (x + min(w, k + dash), y + h), width)
        for k in range(0, int(h), dash * 2):
            pygame.draw.line(surf, color, (x, y + k), (x, y + min(h, k + dash)), width)
            pygame.draw.line(surf, color, (x + w, y + k), (x + w, y + min(h, k + dash)), width)

    def _axe_glyph(self, surf, cx, cy, s):
        pygame.draw.circle(surf, (30, 26, 22), (cx, cy), 8 * s)
        pygame.draw.circle(surf, (255, 214, 70), (cx, cy), 8 * s, max(1, int(1.5 * s)))
        pygame.draw.line(surf, (196, 150, 96), (cx - 4 * s, cy + 5 * s), (cx + 3 * s, cy - 5 * s), max(1, int(2.2 * s)))
        pygame.draw.polygon(surf, (220, 224, 230), [(cx + 1 * s, cy - 5 * s), (cx + 6 * s, cy - 4 * s),
                                                     (cx + 5 * s, cy + 1 * s), (cx + 2.5 * s, cy - 1.5 * s)])

    def _pick_glyph(self, surf, cx, cy, s):
        pygame.draw.line(surf, (40, 30, 20), (cx - 5 * s, cy + 5 * s), (cx + 4 * s, cy - 4 * s), max(1, int(2.5 * s)))
        pygame.draw.arc(surf, (255, 214, 70), (cx - 2 * s, cy - 9 * s, 12 * s, 10 * s), .4, 2.6, max(1, int(2.5 * s)))

    def _crosshair(self, surf, x, y, s):
        r = 5 * s
        pygame.draw.circle(surf, (230, 40, 40), (x, y), r, max(1, int(1.5 * s)))
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            pygame.draw.line(surf, (230, 40, 40), (x + dx * r * .5, y + dy * r * .5), (x + dx * r * 1.5, y + dy * r * 1.5),
                             max(1, int(1.5 * s)))

    @staticmethod
    def _bit(surf, kind, px, py, extra, s, seed, turn=0.0):
        """A flying or fallen bit of gore: meat lump, bone or tooth, eyeball, antler tine, straw."""
        ink = (30, 20, 16)
        if kind == 'straw':
            a = extra + turn
            dx, dy = math.cos(a) * 3 * s, math.sin(a) * 3 * s
            pygame.draw.line(surf, (226, 196, 110), (px - dx, py - dy), (px + dx, py + dy), max(1, int(1.2 * s)))
            return
        size, color = extra
        r = max(1.5, size * .75 * s)
        if kind == 'eye':
            pygame.draw.line(surf, (190, 40, 50), (px, py), (px - r * 1.6, py + r * .9), max(1, int(1.1 * s)))
            pygame.draw.circle(surf, ink, (px, py), r + 1)
            pygame.draw.circle(surf, (250, 250, 246), (px, py), r)
            a = seed + turn
            pygame.draw.circle(surf, (20, 16, 14), (px + math.cos(a) * r * .4, py + math.sin(a) * r * .4), max(1, r * .4))
            return
        if kind == 'antler':
            a = seed + turn
            ux, uy = math.cos(a), math.sin(a)
            pts = [(px - ux * r * 1.6, py - uy * r * 1.6), (px + ux * r * 1.6, py + uy * r * 1.6)]
            pygame.draw.line(surf, ink, *pts, max(2, int(2.6 * s)))
            pygame.draw.line(surf, color, *pts, max(1, int(1.6 * s)))
            pygame.draw.line(surf, color, (px, py), (px - uy * r, py + ux * r), max(1, int(1.4 * s)))
            return
        if color[0] > 230:
            # bone or a tooth: a little white chip
            pygame.draw.rect(surf, ink, (px - r * .7 - 1, py - r * .5 - 1, r * 1.4 + 2, r + 2))
            pygame.draw.rect(surf, color, (px - r * .7, py - r * .5, r * 1.4, r))
            return
        pygame.draw.circle(surf, ink, (px, py), r + 1)
        pygame.draw.circle(surf, color, (px, py), r)
        pygame.draw.circle(surf, (236, 150, 150), (px - r * .35, py - r * .35), max(1, r * .35))
