"""Drawing for BUG OUT!: world, entities, HUD. Reads Game state, never changes it."""
import math
import os
import random

import pygame

import art
import cabinet
import bosses
import encounter
import spectacle
import hazards
import deep
import landforms
import sortie_art
import enemies
from defs import *

INK = (10, 8, 20)
WHITE = (255, 255, 255)
YELLOW = (255, 230, 80)
CYAN = (60, 230, 255)
MAGENTA = (255, 60, 200)
GREY = (150, 156, 180)
RED = (255, 80, 80)
GREEN = (110, 255, 130)
PCOL = art.Player_COLORS
CHUNK = 16


class Fonts:
    def __init__(self, path):
        self.path = path if os.path.exists(path) else None
        self.cache, self.txt = {}, {}

    def get(self, size):
        f = self.cache.get(size)
        if f is None:
            f = self.cache[size] = pygame.font.Font(self.path, size)
        return f

    def text(self, surf, s, size, color, pos, anchor="tl", shadow=True):
        key = (s, size, color)
        pair = self.txt.get(key)
        if pair is None:
            if len(self.txt) > 600:
                self.txt.clear()
            f = self.get(size)
            pair = self.txt[key] = (f.render(s, False, color), f.render(s, False, (0, 0, 0)))
        img, dark = pair
        r = img.get_rect()
        setattr(r, {"tl": "topleft", "tc": "midtop", "tr": "topright", "mc": "center", "ml": "midleft"}[anchor], pos)
        if shadow:
            surf.blit(dark, r.move(1, 1))
        surf.blit(img, r)
        return r


class Renderer:
    def __init__(self, font_path):
        self.fonts = Fonts(font_path)
        self.cache = {}
        self.chunks = {}
        self.chunk_key = None
        self.liq = {}
        self.vig = None

    def reset_level(self):
        self.chunks.clear()
        self.liq.clear()

    # ---- tile chunks ----
    def build_chunk(self, g, ci, rj):
        lv = g.lv
        biome = lv.biome
        surf = pygame.Surface((CHUNK * TILE, CHUNK * TILE), pygame.SRCALPHA)
        x0 = ci * CHUNK
        y0 = rj * CHUNK
        for y in range(y0, min(lv.h, y0 + CHUNK)):
            row = lv.tiles[y]
            for x in range(x0, min(lv.w, x0 + CHUNK)):
                t = row[x]
                if t == AIR or t == LIQUID:
                    continue
                if t == SOLID:
                    top = lv.tile(x, y - 1) != SOLID
                    left = lv.tile(x - 1, y) == SOLID
                    right = lv.tile(x + 1, y) == SOLID
                    var = ((x*73856093) ^ (y*19349663)) % 19
                    key = ("rock", biome, top, var, left, right)
                    img = art.cached(key, lambda: art.rock_tile(biome, top, var, left, right, True))
                elif t in ONEWAYS:
                    if biome=='magma' and t==CRUMBLE:continue
                    key = ("plat", biome, t)
                    img = art.cached(key, lambda: art.platform_tile(biome, t, 0))
                else:
                    key = ("spike", biome)
                    img = art.cached(key, lambda: art.spike_tile(biome))
                surf.blit(img, ((x - x0) * TILE, (y - y0) * TILE))
        return surf

    def get_chunk(self, g, ci, rj):
        s = self.chunks.get((ci, rj))
        if s is None:
            if len(self.chunks) > 24:
                far = max(self.chunks, key=lambda k: abs(k[0] - ci) + abs(k[1] - rj))
                del self.chunks[far]
            s = self.chunks[(ci, rj)] = self.build_chunk(g, ci, rj)
        return s

    def liquid(self, biome, frame):
        k = (biome, frame)
        s = self.liq.get(k)
        if s is None:
            s = self.liq[k] = art.liquid_tile(biome, frame)
        return s

    # ---- world ----
    def draw_world(self, surf, g):
        cx, cy = int(g.cam_x), int(g.cam_y)
        if g.shake > 0:
            cx += random.randint(-4, 4)
            cy += random.randint(-3, 3)
        biome = g.lv.biome
        if biome in deep.WORLDS:
            deep.background(surf,g,cx,cy)
        else:
            surf.blit(art.sky(biome), (0, 0))
            # parallax strips (anchored to the bottom of the world so they sit behind the ground)
            for which, k in ((0, .12), (1, .3)):
                lay = art.layer(biome, which)
                w, h = lay.get_size()
                oy = int(LEVEL_H * TILE - cy - h - (60 if which == 0 else 0) - (LEVEL_H * TILE - 520) * (.55 if which == 0 else .8))
                if biome == "rainforest":
                    oy = 0
                elif BIOMES[biome]["bg"] == "cave":
                    oy = -int(cy * .3)
                if oy+h<CH:
                    surf.fill(BIOMES[biome]["near" if which else "far"],(0,oy+h,CW,CH-oy-h))
                ox = -int((cx+getattr(g.boss,"scroll",0))*k) % w
                for dx in (ox - w, ox):
                    surf.blit(lay, (dx, oy))
        if g.site:g.site.scenery(surf,g)
        sortie_art.scenery(surf,g,cx,cy,self.fonts)
        landforms.draw(surf,g,cx,cy)
        # tiles
        if g.tile_dirty:                                  # a bridge fell / a stone regrew / a door shut
            for tx, ty in g.tile_dirty:
                for dy in (0, 1):
                    self.chunks.pop((tx // CHUNK, (ty + dy) // CHUNK), None)
            g.tile_dirty.clear()
        c0, c1 = max(0, cx // (CHUNK * TILE)), min((g.lv.w - 1) // CHUNK, (cx + CW) // (CHUNK * TILE))
        r0, r1 = max(0, cy // (CHUNK * TILE)), min((g.lv.h - 1) // CHUNK, (cy + CH) // (CHUNK * TILE))
        for ci in range(c0, c1 + 1):
            for rj in range(r0, r1 + 1):
                surf.blit(self.get_chunk(g, ci, rj), (ci * CHUNK * TILE - cx, rj * CHUNK * TILE - cy))
        # Show the construction edges closing before the surface turns solid.
        for (tx,ty),(kind,left) in g.rebuilding.items():
            x,y = tx*TILE-cx,ty*TILE-cy
            if left>.8 or x<-TILE or x>CW:
                continue
            span = max(2,int(16*(1-left/.8)))
            for u in (x,x+TILE-span):
                surf.fill(INK,(u,y,span,7))
                surf.fill(CYAN,(u,y+1,span,2))
        # liquid
        frame = int(g.t * 4) % 4
        lq = self.liquid(biome, frame)
        lq2 = self.liquid(biome, (frame + 2) % 4)
        lr = g.lv.liquid_row
        for x in range(cx // TILE, (cx + CW) // TILE + 1):
            if lr < g.lv.h and g.lv.tile(x, lr) == LIQUID:
                surf.blit(lq, (x * TILE - cx, lr * TILE - cy))
                surf.blit(lq2, (x * TILE - cx, (lr + 1) * TILE - cy))
        # lifts
        for L in g.lifts:
            x, y = int(L.x - cx), int(L.y - cy)
            if -200 < x < CW:
                pc = BIOMES[biome]["plat"]
                if isinstance(L,deep.Raft):
                    surf.blit(landforms.span("fracture",L.w//TILE,ONEWAY),(x,y+6))
                pygame.draw.rect(surf, INK, (x - 1, y - 1, L.w + 2, 16))
                pygame.draw.rect(surf, art.sh(pc, 1.1), (x, y, L.w, 8))
                pygame.draw.rect(surf, art.sh(pc, 1.5), (x, y, L.w, 2))
                pygame.draw.rect(surf, art.sh(pc, .6), (x, y + 8, L.w, 5))
                pygame.draw.rect(surf, BIOMES[biome]["glow"], (x + 6, y + 10, 8, 3))
                pygame.draw.rect(surf, BIOMES[biome]["glow"], (x + L.w - 14, y + 10, 8, 3))

    def draw_entities(self, surf, g):
        if g.biome=="array":
            hazards.draw(surf,g)
        cx, cy = int(g.cam_x), int(g.cam_y)
        if g.shake > 0:
            cx += random.randint(-3, 3)
        t = g.t
        if g.lv.relay:
            self.draw_relay(surf,g,cx,cy)
        for it in g.items:
            img = art.capsule(it.kind, t)
            bob = int(math.sin(it.t * 6) * 2)
            if it.life < 3 and int(t * 10) % 2:
                continue
            surf.blit(img, (it.x - cx - 17, it.y - cy - 23 + bob))
            if it.source:
                self.fonts.text(surf,f"LV{it.stored_level}",8,YELLOW,(it.x-cx,it.y-cy-36+bob),"tc")
        for e in g.enemies:
            if not e.awake and e.kind not in enemies.FLYING:
                continue
            x, y = e.x - cx, e.y - cy
            if x < -80 or x > CW + 80:
                continue
            self.draw_enemy(surf, e, x, y, t)
            if getattr(e,"frozen",False):
                pygame.draw.polygon(surf,CYAN,[(x-27,y),(x-24,y-42),(x+5,y-57),(x+26,y-32),(x+23,y)],4)
        if g.boss:
            if g.boss.state=="intro" or g.boss.dead:
                spectacle.draw(surf,g,cx,cy,t)
            else:
                g.boss.draw(surf,cx,cy,t)
                encounter.draw(surf,g.boss,cx,cy,t)
        sortie_art.vehicle(surf,g,cx,cy,self.fonts)
        for p in g.players:
            if g.rover and p in g.rover.crew:
                continue
            if p.alive and not (g.state=='clear' and g.st_t>3.54) and p.i not in getattr(g.boss,"trapped",{}):
                self.draw_player(surf, p, cx, cy, t)
        # bullets
        for b in g.bullets:
            self.draw_bullet(surf, b, cx, cy)
        for b in g.ebullets:
            x, y = int(b.x - cx), int(b.y - cy)
            if b.kind == "spit":
                pygame.draw.circle(surf, INK, (x, y), b.r + 2)
                pygame.draw.circle(surf, (160, 255, 90), (x, y), b.r)
                pygame.draw.circle(surf, (230, 255, 190), (x - 1, y - 2), 2)
            elif b.kind == "needle":
                ang = math.atan2(b.vy, b.vx) if (b.vx or b.vy) else 0
                pygame.draw.line(surf, INK, (x, y), (x - math.cos(ang) * 14, y - math.sin(ang) * 14), 5)
                pygame.draw.line(surf, (255, 255, 160), (x, y), (x - math.cos(ang) * 12, y - math.sin(ang) * 12), 2)
            elif b.kind == "rock":
                pygame.draw.circle(surf, INK, (x, y), b.r + 2)
                pygame.draw.circle(surf, (190, 90, 60), (x, y), b.r)
            elif b.kind == "orb":
                pygame.draw.circle(surf, INK, (x, y), b.r + 2)
                pygame.draw.circle(surf, (120, 240, 255), (x, y), b.r)
                pygame.draw.circle(surf, WHITE, (x - 2, y - 2), 2)
            else:
                pygame.draw.circle(surf, INK, (x, y), b.r + 2)
                pygame.draw.circle(surf, (255, 130, 70), (x, y), b.r)
                pygame.draw.circle(surf, (255, 240, 180), (x, y), max(1, b.r - 3))
        for pt in g.parts:
            x, y = int(pt.x - cx), int(pt.y - cy)
            if pt.kind == "ring":
                u = 1 - pt.life / pt.max
                pygame.draw.circle(surf, pt.col, (x, y), int(pt.size * (.4 + u)), 2)
            else:
                k = max(1, int(pt.size * pt.life / pt.max + .5))
                surf.fill(pt.col, (x - k // 2, y - k // 2, k, k))
        if g.biome == "rainforest":
            # Rain never stops, including during the boss fight. Draw the
            # foreground before the HUD and hazard telegraphs.
            layer = art.layer("rainforest",2)
            off = -int(cx*1.24) % CW
            for x in (off-CW,off):
                surf.blit(layer,(x,0))
            for i in range(184):
                band = i%3
                x = (i*173-int(g.t*(87+band*23)+cx*(.4+band*.41)))%CW
                y = (i*97+int(g.t*(418+band*133)))%CH
                color = ((47,108,119),(77,147,156),(133,197,198))[band]
                pygame.draw.line(surf,color,(x,y),(x-2-band,y+8+band*5))
            for i in range(22):
                x = (i*127-int(cx))%CW
                tile = (int(cx)+x)//TILE
                if 0<=tile<g.lv.w:
                    row = g.lv.floor_row(tile)
                    y = (row if row is not None else g.lv.liquid_row)*TILE-cy
                    r = int(g.t*26+i*7)%11
                    if r<5:
                        pygame.draw.arc(surf,(138,218,203),(x-r,y-2,2*r+2,4),3.2,6.2)
        if g.biome=="hollow":deep.lighting(surf,g,cx,cy)
        if g.biome!="array":hazards.draw(surf,g)
        if g.state=='clear' and g.st_t>2.52:
            import orbit
            orbit.lift_off(surf,g,cx,cy)
        for f in g.floaters:
            self.fonts.text(surf, f[2], 8, f[3], (int(f[0] - cx), int(f[1] - cy)), "tc")

    def draw_relay(self,s,g,cx,cy):
        (u,v),guns = g.lv.relay
        x,y = u-cx,v-cy
        if x < -280 or x>CW+140:
            return
        d = pygame.draw
        metal = BIOMES[g.biome]["plat"]
        lit = (255,117,58) if not g.relay_down else (61,78,92)
        for a,b in guns:
            a,b = a-cx,b-cy
            # Conduit elbows anchor to the two different deck heights.
            path = [(x,y-12),(x+41,y-12),(x+41,b-10),(a,b-10)]
            for color,width in ((INK,10),(metal,6),(lit,3)):
                d.lines(s,color,False,path,width)
            if not g.relay_down:
                for start,end in zip(path,path[1:]):
                    k = (g.t*2)%1
                    d.rect(s,(255,245,164),(start[0]+(end[0]-start[0])*k-2,
                                             start[1]+(end[1]-start[1])*k-2,5,5))
        for offset in (-22,16):
            s.fill(INK,(x+offset,y-35,8,35))
            s.fill(metal,(x+offset+2,y-32,4,24))
            s.fill(lit,(x+offset+1,y-34,6,5))
        s.fill(INK,(x-25,y-7,50,7))
        if not g.relay_down:
            s.fill(INK,(x-45,y-59,90,16))
            self.fonts.text(s,"SHOOT RELAY",8,YELLOW,(x,y-55),"tc")

    def draw_enemy(self, surf, e, x, y, t):
        if e.role=="warden":
            sortie_art.warden(surf,e,x,y,t,self.fonts)
            return
        if e.role=="node":
            for radius,col in ((21,INK),(17,(109,135,166)),(13,INK),(10,RED),(5,WHITE)):
                pygame.draw.circle(surf,col,(x,y-18),radius)
            for i in range(3):
                a=i*2*math.pi/3+3*t
                pygame.draw.circle(surf,WHITE if e.hurt else YELLOW,(x+16*math.cos(a),y-18+16*math.sin(a)),3)
            return
        if e.extra=="relay":
            for r,color in [(18,INK),(15,(125,141,170)),(12,(59,30,64)),(9,(255,96,39)),(5,WHITE)]:
                pygame.draw.circle(surf,color,(x,y-19),r)
            for i in range(4):
                a=t*2+i*math.pi/2
                pygame.draw.circle(surf,WHITE if e.hurt else YELLOW,(x+14*math.cos(a),y-19+14*math.sin(a)),2)
            return
        if getattr(e,"spiderling",False):
            for side in (-1,1):
                for i in range(4):
                    u=x+side*(12+i*4)
                    pygame.draw.lines(surf,INK,False,[(x,y-16),(u,y-31+i*3),(u+side*4,y-4)],4)
            pygame.draw.circle(surf,(103,46,95),(x,y-16),16)
            for i in (-1,1):pygame.draw.circle(surf,YELLOW,(x+6*i,y-17),4)
            return
        k = e.kind
        fr = int(t * 8 + e.t) % 2
        hurt = e.hurt > 0
        if k == "turret":
            img = art.enemy("turret", 0, 1, hurt)
            surf.blit(img, (x - img.get_width() // 2, y - img.get_height()))
            gx, gy = x + math.cos(e.aim) * 22, y - 18 + math.sin(e.aim) * 22
            pygame.draw.line(surf, INK, (x, y - 18), (gx, gy), 8)
            pygame.draw.line(surf, (160, 110, 190), (x, y - 18), (gx, gy), 4)
        elif k == "sniper":
            img = art.enemy("sniper", 0, 1 if e.face > 0 else -1, hurt)
            surf.blit(img, (x - img.get_width() // 2, y - img.get_height()))
            if e.state == 1 and int(t * 18) % 2:
                pygame.draw.line(surf, (255, 70, 70), (x, y - 22), (x + math.cos(e.aim) * 700, y - 22 + math.sin(e.aim) * 700), 1)
        elif k == "pillbox":
            img = sortie_art.case(e.drop or "S",hurt)
            surf.blit(img, (x - img.get_width() // 2, y - img.get_height()))
        elif k == "spitter":
            img = art.enemy("spitter", 0, 1, hurt, e.state)
            surf.blit(img, (x - img.get_width() // 2, y - img.get_height()))
        elif k in ("flyer", "gnat", "carrier"):
            img = art.enemy(k, int(t * 14) % 2, 1 if e.face > 0 else -1, hurt)
            surf.blit(img, (x - img.get_width() // 2, y - img.get_height() // 2 - (2 if k != "gnat" else 0)))
            if k == "carrier":
                c = art.capsule(e.drop or "S", t)
                surf.blit(c, (x - 17, y + 6))
        elif k == "brute":
            fl = hurt or (e.state == 1 and int(t * 16) % 2)
            img = art.enemy("brute", int(t * 6) % 2 if e.vx else 0, 1 if e.face > 0 else -1, fl)
            surf.blit(img, (x - img.get_width() // 2, y - img.get_height()))
        else:
            img = art.enemy(k, fr if (e.vx or k in ("hopper","nest")) else 0, 1 if e.face > 0 else -1, hurt)
            surf.blit(img, (x - img.get_width() // 2, y - img.get_height()))
        if k in ("brute", "nest") and e.hp < e.mhp:
            w = int(e.w)
            pygame.draw.rect(surf, INK, (x - w // 2 - 1, y - img.get_height() - 7, w + 2, 6))
            pygame.draw.rect(surf, RED, (x - w // 2, y - img.get_height() - 6, int(w * max(0, e.hp) / e.mhp), 4))

    def draw_player(self, surf, p, cx, cy, t):
        if p.inv > 0 and p.barrier <= 0 and int(t * 16) % 2 and p.flash <= 0:
            return
        aim = art.quant(*p.aim)
        if p.prone:
            st = "prone"
        elif not p.ground:
            st = "jump" if p.rolling else "stand"
        elif abs(p.vx) > 5:
            st = "run"
        else:
            st = "stand"
        fr = int(p.step) % 4 if st == "run" else int(t * 18) % 4
        img = art.hero(p.i, fr, aim if st not in ("jump", "prone") else (0, 0), p.face, st, p.flash > 0,p.suit)
        x, y = p.x - cx, p.y - cy
        if st == "prone":
            img2 = img if p.face > 0 else pygame.transform.flip(img, True, False)
            surf.blit(img2, (x - img2.get_width() // 2, y - img2.get_height() + 2))
        elif st == "jump":
            surf.blit(img, (x - img.get_width() // 2, y - 17 - img.get_height() // 2))
        else:
            surf.blit(img, (x - img.get_width() // 2, y - img.get_height() + 2))
        if p.barrier > 0 and (p.barrier > 2 or int(t * 12) % 2):
            r = 26 + int(math.sin(t * 8) * 2)
            pygame.draw.circle(surf, (130, 220, 255), (x, y - 18), r, 2)
            pygame.draw.circle(surf, (210, 245, 255), (x, y - 18), r - 3, 1)
        if p.fire_anim > .08:
            mx, my = p.x + p.aim[0] * (24 if not p.prone else 26), (p.y - 23 if not p.prone else p.y - 9) + p.aim[1] * 16
            u,v=int(mx-cx),int(my-cy)
            color=WEAPONS[p.weapon]["col"]
            pygame.draw.polygon(surf,color,[(u-8,v),(u-2,v-2),(u,v-7),(u+2,v-2),
                                             (u+8,v),(u+2,v+2),(u,v+7),(u-2,v+2)])
            surf.fill(WHITE,(u-2,v-2,5,5))

    def draw_bullet(self, surf, b, cx, cy):
        x, y = int(b.x - cx), int(b.y - cy)
        c = b.col
        k = b.kind
        if k == "laser":
            ln = 26 * b.size
            ex, ey = x - math.cos(b.ang) * ln, y - math.sin(b.ang) * ln
            pygame.draw.line(surf, c, (x, y), (ex, ey), int(5 * b.size))
            pygame.draw.line(surf, WHITE, (x, y), (ex, ey), 2)
        elif k == "flame":
            u = b.age / .45
            r = int((4 + 7 * u) * b.size)
            col = (255, int(200 - 120 * u), 40)
            pygame.draw.circle(surf, col, (x, y), r)
            pygame.draw.circle(surf, (255, 240, 160), (x, y), max(1, r // 2))
        elif k == "missile":
            ex, ey = x - math.cos(b.ang) * 10, y - math.sin(b.ang) * 10
            pygame.draw.line(surf, INK, (x, y), (ex, ey), 6)
            pygame.draw.line(surf, c, (x, y), (ex, ey), 3)
            surf.fill((255, 160, 60), (int(ex) - 1, int(ey) - 1, 3, 3))
        elif k == "orb":
            pygame.draw.circle(surf, INK, (x, y), b.r + 2)
            pygame.draw.circle(surf, c, (x, y), b.r)
            pygame.draw.circle(surf, WHITE, (x - 1, y - 1), 2)
        else:
            ex, ey = x - math.cos(b.ang) * 7, y - math.sin(b.ang) * 7
            pygame.draw.line(surf, INK, (x, y), (ex, ey), b.r * 2 + 2)
            pygame.draw.line(surf, c, (x, y), (ex, ey), b.r * 2 - 1)
            surf.fill(WHITE, (x - 1, y - 1, 2, 2))

    # ---- HUD ----
    def draw_hud(self, surf, g):
        f = self.fonts
        run = g.run
        hazards.banner(surf,g,f)
        for i,p in enumerate(g.players):
            x=10 if not i else CW-243
            col=PCOL[i]
            if p.out and not p.alive:
                msg="P2 PRESS FIRE TO JOIN" if i and run.n<2 else f"P{i+1} OUT"
                cabinet.panel(surf,(x,9,233,30),col)
                f.text(surf,msg,10,WHITE,(x+116,24),"mc")
                continue
            cabinet.panel(surf,(x,9,233,52),col)
            portrait=art.hero(i,0,(1,0),1,"stand",suit=p.suit)
            surf.blit(portrait,(x+7,15))
            f.text(surf,f"P{i+1}",12,col,(x+57,17))
            f.text(surf,f"{p.score:07}",12,WHITE,(x+222,17),"tr")
            for k in range(p.maxarmor):
                u=x+91+k*6
                surf.fill(col if k<p.armor else (58,69,97),(u,17,4,11))
            f.text(surf,WEAPONS[p.weapon]["name"],10,WEAPONS[p.weapon]["cap"],(x+57,40))
            if p.reserve:
                f.text(surf,"["+p.reserve[0]+"]",8,CYAN,(x+205,30),"tc")
            if p.barrier>0:
                f.text(surf,"SHIELD",8,CYAN,(x+221,40),"tr")
            else:
                for k in range(3):
                    surf.fill(YELLOW if k<p.wl else (58,69,97),(x+193+k*10,40,7,9))
        if g.site:return
        cabinet.panel(surf,(343,9,274,47),cabinet.GOLD)
        f.text(surf,f"STAGE {g.stage:02}   LIVES {run.lives}",12,cabinet.GOLD,(480,23),"mc")
        f.text(surf,BIOMES[g.biome]["name"]+(" / GAUNTLET" if g.mode=="gauntlet" else ""),10,WHITE,(480,42),"mc")
        b=g.boss
        if b and g.state in ("boss","clear"):
            cabinet.panel(surf,(250,CH-59,460,49),RED)
            fr=max(0,min(1,b.frac() if b.state!="intro" else b.st/1.6))
            f.text(surf,b.title,12,WHITE,(264,CH-45),"ml")
            color = CYAN if b.exposed>0 else YELLOW
            f.text(surf,encounter.cue(b),10,color,(696,CH-50),"tr")
            surf.fill((74,24,49),(264,CH-32,432,12))
            surf.fill(CYAN if b.exposed>0 else (255,59,98),(264,CH-32,int(432*fr),12))
            surf.fill((255,151,159),(264,CH-32,int(432*fr),3))
            for j in range(1,12):
                surf.fill(INK,(264+j*36,CH-32,2,12))

        if g.state == "intro":
            u = g.st_t
            a = min(1, u / .4, (2.4 - u) / .4)
            if a > 0:
                band = pygame.Surface((CW, 110), pygame.SRCALPHA)
                band.fill((0, 0, 0, int(170 * a)))
                surf.blit(band, (0, 190))
                f.text(surf, "STAGE %d" % g.stage, 24, YELLOW, (CW // 2, 205), "tc")
                f.text(surf, BIOMES[g.biome]["name"] + ("  GAUNTLET" if g.mode=="gauntlet" else ""), 16, WHITE, (CW // 2, 245), "tc")
                f.text(surf, "BOSS: " + bosses.NAMES[g.boss_kind], 8, (255, 120, 160), (CW // 2, 276), "tc")
        elif g.state == "warn":
            if int(g.st_t * 5) % 2 == 0:
                band = pygame.Surface((CW, 70), pygame.SRCALPHA)
                band.fill((160, 0, 20, 140))
                surf.blit(band, (0, 200))
                f.text(surf, "WARNING", 32, WHITE, (CW // 2, 212), "tc")
        elif g.state == "clear":
            if g.st_t > 2.8:
                f.text(surf, "STAGE CLEAR", 24, YELLOW, (CW // 2, 200), "tc")
        if g.biome=="hollow" and g.state=="play" and 2.4<g.t<7.5:
            surf.fill(INK,(260,67,440,28))
            f.text(surf,"SHOOT GOLD CRACKS TO OPEN SKYLIGHTS",11,YELLOW,(480,76),"tc")
        if g.banner:
            f.text(surf, g.banner[0], 24, YELLOW, (CW // 2, 100), "tc")
