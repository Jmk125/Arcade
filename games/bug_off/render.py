"""BUG OFF! - drawing: two split-screen views, a mini-map strip between them, sprites generated in code."""
import math
import os
import random

import pygame

import game as G
import drills
import drill_art
import dropship
import core_art
import rescue_art
import tower_art
import power_art
import satlock
import satlock_art
import tomb_art
import train_art
import titan
import titan_art
import station
import station_art
import station_foes
import nightgate_art
import meltdown_art
import arming
import arming_art
import cannon_art
import fuel_art
import secret_art
import debrief
import approach
import landing
import landscapes
import scenery
import ecology
import hunt_art
from salvage import SHORT, TIMED
import troopers
from weather import FORECAST, IMPACT_TIME, RADIUS, WARNING

CW, CH = 960, 540
VW = 420                      # width of each player's view
MIDW = CW - 2 * VW            # mini-map strip in the middle
RIGHT_X = VW + MIDW
# Zoom only the world. HUD and terminals stay at native resolution.
SINGLE_ZOOM = 1.5
SINGLE_SIZE = (round(CW / SINGLE_ZOOM), round(CH / SINGLE_ZOOM))


def single_view(g):
    return g.n == 1 or g.players[1].cpu


CYAN = (60, 230, 255)
MAGENTA = (255, 60, 200)
YELLOW = (255, 230, 80)
WHITE = (255, 255, 255)
GREY = (150, 156, 180)
RED = (255, 80, 80)
GREEN = (110, 255, 130)
DARK = (8, 6, 22)
PCOL = G.Player.COLORS

KIND_COL = {"rescue": (90, 190, 255), "upload": (255, 230, 80), "hack": (110, 255, 130), "nests": (255, 90, 70),
            "samples": (255, 180, 255), "boss": (255, 60, 200), "fuel": (255, 150, 50), "power": (110, 190, 255),
            "towers": (255, 120, 150), "math": (190, 255, 110), "memory": (255, 210, 120), "maze": (110, 255, 225), "slide": (255, 160, 220)}
ENEMY_COL = {"crawler": ((215, 78, 60), (110, 30, 30)), "spitter": ((170, 90, 220), (80, 40, 120)),
             "brute": ((235, 150, 50), (130, 70, 20)), "bomber": ((255, 210, 60), (200, 90, 20)),
             "queen": ((230, 70, 170), (110, 20, 80))}
PROMPT = {"upload": "PRESS ACTION: START UPLOAD", "hack": "PRESS ACTION: HACK TERMINAL",
          "ex": "HOLD ACTION: CALL THE SHIP", "math": "PRESS ACTION: DECRYPT", "memory": "PRESS ACTION: START SIGNAL",
          "maze": "PRESS ACTION: POWER MAZE", "slide": "PRESS ACTION: SOLVE PUZZLE", "fuel": "HOLD ACTION: WORK THE HOSE"}


KIND_COL.update(drill_art.COLORS)
import mission_art
import bridge_art
import world_depth
import operations
import campaign
import expeditions
import field_art
import supply_art
import frontier
import biosphere
import bio_art
import remote_art
import remote_ops
KIND_COL.update(hunt_art.COLORS)
KIND_COL.update({k:v[2] for k,v in {**operations.MISSIONS,**campaign.MISSIONS}.items()})
KIND_COL["hive"] = (255,72,125)
KIND_COL["ancient"] = (238,130,255)
PROMPT.update({kind:"ACTION: "+data[0] for kind,data in drills.CATALOG.items()})
KIND_COL["core"] = (91,242,224)
PROMPT["core"] = "ACTION: RAISE CORE LIFT"
PROMPT["ancient"] = "ACTION: AWAKEN THE ABYSSAL"
MINI_TITLE = {"hack":"QUICK HACK", "math":"DECRYPT", "memory":"SIGNAL", "maze":"POWER MAZE", "slide":"REPAIR THE SCREEN"}
MINI_TITLE.update({kind:data[0] for kind,data in drills.CATALOG.items()})
MINI_TITLE["vintage"]=remote_ops.VAULT[0]
PROMPT["vintage"]="ACTION: ACCESS VINTAGE TERMINAL"
KIND_COL["vintage"]=YELLOW
KIND_COL.update(dict.fromkeys(remote_ops.ROMS,CYAN))


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


class Fonts:
    def __init__(self, path):
        self.path = path if os.path.exists(path) else None
        self.cache = {}
        self.txt = {}

    def get(self, size):
        f = self.cache.get(size)
        if f is None:
            f = self.cache[size] = pygame.font.Font(self.path, size)
        return f

    def text(self, surf, s, size, color, pos, anchor="tl", shadow=True):
        key = (s, size, color)
        pair = self.txt.get(key)
        if pair is None:
            if len(self.txt) > 700:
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


def S(w, h):
    return pygame.Surface((w, h), pygame.SRCALPHA)


def outline(s, col=(10, 8, 20)):
    m = pygame.mask.from_surface(s)
    sil = m.to_surface(setcolor=col + (255,), unsetcolor=(0, 0, 0, 0))
    out = S(s.get_width() + 2, s.get_height() + 2)
    for dx, dy in ((0, 1), (2, 1), (1, 0), (1, 2)):
        out.blit(sil, (dx, dy))
    out.blit(s, (1, 1))
    return out


def up2(s):
    return pygame.transform.scale(s, (s.get_width() * 2, s.get_height() * 2))


class Renderer:
    def __init__(self, font_path):
        self.fonts = Fonts(font_path)
        self.cache = {}
        self.th = None
        self.tiles = []
        self.mm = None
        self.mm_key = None
        self.debrief = debrief.Debrief()
        self.approach = approach.Approach()
        self.departure = pygame.Surface((480,270))
        self.single_world = pygame.Surface(SINGLE_SIZE)
        self.shadow = S(40, 20)
        pygame.draw.ellipse(self.shadow, (0, 0, 0, 90), (0, 0, 40, 20))
        self.vig = None
        self.stars = [(random.random(), random.random(), random.choice((1, 1, 2))) for _ in range(90)]
        rng = random.Random(511)
        self.grains = [(rng.random(),rng.random(),rng.randrange(205,510)) for _ in range(180)]

    # ---- sprite builders --------------------------------------------------------------------------------
    def theme(self, th):
        if self.th is th:
            return
        self.th = th
        self.cache = {k: v for k, v in self.cache.items() if k[0] in ("pl", "en", "ui")}
        rng = random.Random(11)
        g1, g2 = th["ground"], th["g2"]
        self.tiles = []
        self.pulses = []
        self.sea = {}
        if th["name"]=="THE HIVE":
            for beat in range(5):
                frames = [pygame.Surface((64,64)) for _ in range(16)]
                for j,tile in enumerate(frames):
                    landscapes.tissue(tile,j,beat)
                self.pulses.append(frames)
            self.tiles = self.pulses[0]
            self.mm_key = None
            return
        if th["name"] in ("OCEANIC","CORALLIA"):
            self.sea = {(cell,i):landscapes.ocean_tile(cell,i) for i in range(4)
                        for cell in ("water","horizontal","vertical")}
        if th["name"]=="CORALLIA":
            for (cell,i),tile in self.sea.items():
                if cell=="water":
                    tile.fill((27,39,1),special_flags=pygame.BLEND_RGB_ADD)
                    for j in range(3):
                        pygame.draw.arc(tile,(152,238,215),(6+j*19,8+17*j+i,16,9),.1,2.6,2)
        for v in range(32 if th["name"] in ("THE SHARD","SUNDRIFT","OVERGROWTH","NEON CITY","OCEANIC") else 8):
            t = pygame.Surface((64, 64))
            t.fill(g1)
            for _ in range(34):
                t.fill(g2, (rng.randrange(64), rng.randrange(64), rng.choice((2, 3, 4)), rng.choice((2, 3))))
            for _ in range(14):
                t.fill(shade(g1, 0.86), (rng.randrange(64), rng.randrange(64), 2, 2))
            if th["name"]=="OVERGROWTH":
                landscapes.jungle(t,rng)
            elif th["name"]=="NEON CITY":
                landscapes.city(t,rng,v)
            elif th["name"] in ("OCEANIC","CORALLIA"):
                if v%5==2:
                    landscapes.leaves(t,32,32,18)
            elif th["name"]=="SUNDRIFT":
                landscapes.sand(t,rng)
            elif th["name"]=="THE SHARD":
                landscapes.basalt(t,rng,v)
            elif th["name"]=="CALDERA":
                # Basalt plates and glowing fissures are cached with the terrain.
                for _ in range(7):
                    x,y = rng.randrange(64),rng.randrange(64)
                    pygame.draw.polygon(t,(46,28,38),[(x,y),(x+9,y-5),(x+13,y+1),(x+4,y+6)])
                if v in (1,4,6,7):
                    pts = [(rng.randint(14,49),0)]
                    for j in range(1,9):
                        pts.append((max(3,min(61,pts[-1][0]+rng.randint(-11,11))),j*8))
                    for width,color in ((8,(88,35,35)),(4,(171,52,23)),(2,(245,98,24))):
                        pygame.draw.lines(t,color,False,pts,width)
                    pygame.draw.lines(t,(255,191,48),False,pts[3:6])
                    pygame.draw.line(t,(201,65,31),pts[4],(pts[4][0]+20,45),2)
            elif v == 5:
                for _ in range(4):
                    x, y = rng.randrange(8, 56), rng.randrange(12, 56)
                    c = shade(th["glow"], 0.55) if th["name"] != "FROSTBITE" else shade(g1, 0.8)
                    pygame.draw.line(t, c, (x, y), (x - 2, y - 6), 1)
                    pygame.draw.line(t, c, (x, y), (x + 2, y - 5), 1)
                    pygame.draw.line(t, c, (x, y), (x, y - 7), 1)
            elif v == 6:
                pygame.draw.ellipse(t, shade(g1, 0.8), (14, 20, 34, 20))
                pygame.draw.ellipse(t, shade(g1, 0.92), (17, 22, 28, 15))
            elif v == 7:
                for _ in range(5):
                    t.fill(shade(th["rock"], 0.8), (rng.randrange(6, 58), rng.randrange(6, 58), rng.choice((3, 4)), 3))
            if th["name"] in frontier.PROPS:frontier.tile(t,th,rng,v)
            self.tiles.append(t)
        self.mm_key = None

    def zone_surf(self, col):
        key = ("ui", "zone", col)
        s = self.cache.get(key)
        if s is None:
            s = S(G.ZONE_R * 2, G.ZONE_R * 2)
            # Cache the armored deck by extraction state. Only the lamps animate.
            r = G.ZONE_R
            d = pygame.draw
            def ring(radius):
                return [(r+radius*math.cos(math.tau*i/12+math.pi/12),
                         r+radius*math.sin(math.tau*i/12+math.pi/12)) for i in range(12)]
            d.polygon(s,(15,20,29),ring(r-1))
            d.polygon(s,(76,87,100),ring(r-6))
            d.polygon(s,(41,51,65),ring(r-16))
            for i in range(12):
                a = i*math.pi/6
                d.line(s,(23,30,42),(r,r),(r+106*math.cos(a),r+106*math.sin(a)),2)
                for da in (-.16,.16):
                    d.circle(s,(174,187,193),(r+108*math.cos(a+da),r+108*math.sin(a+da)),2)
            d.circle(s,(51,63,76),(r,r),74)
            d.circle(s,(212,218,209),(r,r),73,3)
            for i in range(32):
                a = i*math.tau/32
                d.arc(s,(247,183,52) if i%2 else (22,28,37),(r-91,r-91,182,182),a,a+.20,8)
            for dx in (-29,17):
                d.rect(s,(227,231,210),(r+dx,r-37,12,63))
            d.rect(s,(227,231,210),(r-18,r-11,36,12))
            d.polygon(s,col,ring(r-3),3)
            self.cache[key] = s
        return s

    def rock(self, r, var):
        key = ("rk", r, var, self.th["name"])
        s = self.cache.get(key)
        if s is None:
            prop = scenery.prop(self.th,r,var)
            if prop is not None:
                self.cache[key] = prop
                return prop
            rng = random.Random(r * 31 + var)
            size = 2 * r + 12
            s = S(size, size)
            c = size // 2
            pygame.draw.ellipse(s, (0, 0, 0, 80), (c - r + 3, c - r + 7, 2 * r, 2 * r - 4))
            pts = []
            n = 9
            for i in range(n):
                a = TAU_ * i / n
                rr = r * rng.uniform(0.82, 1.02)
                pts.append((c + math.cos(a) * rr, c - 2 + math.sin(a) * rr * 0.92))
            col = self.th["rock"]
            pygame.draw.polygon(s, shade(col, 0.7), pts)
            top = [(c + (x - c) * 0.88, c - 3 + (y - c + 2) * 0.82) for x, y in pts]
            pygame.draw.polygon(s, col, top)
            hl = [(c + (x - c) * 0.55 - r * 0.12, c - 5 + (y - c + 2) * 0.5) for x, y in pts[:6]]
            pygame.draw.polygon(s, shade(col, 1.18), hl)
            pygame.draw.polygon(s, (10, 8, 20), pts, 2)
            if self.th["name"]=="NEON CITY":
                s.fill((0,0,0,0))
                landscapes.tower(s,c,r)
            elif self.th["name"] in ("OVERGROWTH","OCEANIC"):
                landscapes.leaves(s,c,c,r)
            self.cache[key] = s
        return s

    def player_sprite(self, i, d, step, flash, suit=0):
        key = ("pl", i, suit, d, int(step) % 2, flash)
        s = self.cache.get(key)
        if s is None:
            b = troopers.sprite(suit, PCOL[i], step)
            b = pygame.transform.scale(b, (28, 30))
            b = pygame.transform.rotate(b, -45 * d)
            if flash:
                b.fill((150, 150, 150, 0), special_flags=pygame.BLEND_RGB_ADD)
            s = self.cache[key] = b
        return s

    def enemy_sprite(self, kind, ang, frame, hurt):
        a16 = int(round(ang / (math.pi / 8))) % 16
        key = ("en", kind, a16, frame, hurt)
        s = self.cache.get(key)
        if s is None:
            col, dk = ENEMY_COL[kind]
            sc = {"crawler": 1.0, "spitter": 1.15, "brute": 1.7, "bomber": 1.0, "queen": 3.0}[kind]
            w = int(11 * sc)
            h = int(13 * sc)
            b = S(w, h)
            cx = w // 2
            legc = shade(dk, 0.8)
            nl = 3 if kind != "queen" else 5
            for k in range(nl):
                y = int(h * (0.3 + 0.5 * k / max(1, nl - 1)))
                off = 1 if (k + frame) % 2 else -1
                for sd in (-1, 1):
                    pygame.draw.line(b, legc, (cx + sd * int(w * 0.25), y), (cx + sd * int(w * 0.5 - 1), y + off * max(1, int(sc))), max(1, int(sc * 0.8)))
            body = pygame.Rect(int(w * 0.18), int(h * 0.28), int(w * 0.64), int(h * 0.62))
            pygame.draw.ellipse(b, col, body)
            pygame.draw.ellipse(b, dk, body.inflate(-body.w * 0.4, -body.h * 0.5).move(0, int(body.h * 0.1)))
            head = pygame.Rect(int(w * 0.3), int(h * 0.08), int(w * 0.4), int(h * 0.3))
            pygame.draw.ellipse(b, shade(col, 1.1), head)
            ey = head.y + head.h // 2
            b.fill((255, 255, 120) if kind != "bomber" else (255, 255, 255), (head.x + 1, ey - 1, max(1, int(sc)), max(1, int(sc))))
            b.fill((255, 255, 120) if kind != "bomber" else (255, 255, 255), (head.right - 1 - max(1, int(sc)), ey - 1, max(1, int(sc)), max(1, int(sc))))
            pygame.draw.line(b, (255, 235, 200), (head.x, head.y), (head.x - 1, head.y - 1), 1)
            pygame.draw.line(b, (255, 235, 200), (head.right - 1, head.y), (head.right, head.y - 1), 1)
            if kind == "spitter":
                pygame.draw.circle(b, (160, 255, 90), (cx, int(h * 0.75)), 2)
            if kind == "bomber":
                for k in range(3):
                    b.fill((255, 120, 40), (cx - 2 + k * 2, int(h * 0.55), 1, 2))
            if kind == "queen":
                pygame.draw.polygon(b, (255, 220, 80), [(int(w * 0.3), int(h * 0.1)), (int(w * 0.38), 0), (int(w * 0.46), int(h * 0.1)),
                                                           (cx, 0), (int(w * 0.54), int(h * 0.1)), (int(w * 0.62), 0), (int(w * 0.7), int(h * 0.1))])
            b = up2(outline(b))
            b = pygame.transform.rotate(b, -(a16 * 22.5 + 90))
            if hurt:
                b.fill((170, 170, 170, 0), special_flags=pygame.BLEND_RGB_ADD)
            s = self.cache[key] = b
        return s

    def captive_sprite(self):
        key = ("ui", "captive")
        s = self.cache.get(key)
        if s is None:
            b = S(10, 12)
            pygame.draw.ellipse(b, (110, 180, 240), (1, 4, 8, 8))
            pygame.draw.circle(b, (230, 240, 255), (5, 4), 3)
            b.fill((20, 30, 70), (3, 3, 1, 2))
            b.fill((20, 30, 70), (6, 3, 1, 2))
            s = self.cache[key] = up2(outline(b))
        return s

    def terminal_sprite(self, kind, on):
        key = ("ui", "term", kind, on)
        s = self.cache.get(key)
        if s is None:
            s=self.cache[key]=remote_art.cabinet(kind,on)
        return s

    def canister_sprite(self):
        key = ("ui", "canister")
        s = self.cache.get(key)
        if s is None:
            b = S(8, 11)
            pygame.draw.rect(b, (230, 170, 40), (0, 2, 8, 9))
            pygame.draw.rect(b, (120, 70, 20), (0, 5, 8, 2))
            pygame.draw.rect(b, (160, 160, 170), (2, 0, 4, 2))
            b.fill((255, 235, 140), (1, 3, 1, 7))
            s = self.cache[key] = up2(outline(b))
        return s

    def crate_sprite(self, kind, w):
        key=("supply",kind,w if kind=="weapon" else None)
        if key not in self.cache:self.cache[key]=supply_art.icon(kind,w)
        return self.cache[key]

    # ---- minimap background ---------------------------------------------------------------------------
    def build_minimap(self, g):
        if g.station:
            self.mm = pygame.Surface(station_art.map_size(MIDW - 12))
            self.mm_key = (g.level, g.pname, g.seed, False)
            return
        mw = MIDW - 12
        mh = int(mw * g.H / g.W)
        s = pygame.Surface((mw, mh))
        s.fill(shade(g.theme["ground"], 0.55))
        k = mw / g.W
        if g.theme["name"] in ("OCEANIC","CORALLIA"):
            for y in range(0,g.H,64):
                for x in range(0,g.W,64):
                    cell = ecology.ocean_cell(x//64,y//64,ecology.flood_active(g))
                    if cell!="island":
                        s.fill((12,73,99) if cell=="water" else (205,163,87),
                               (int(x*k),int(y*k),int((x+64)*k)-int(x*k),int((y+64)*k)-int(y*k)))
        for x,y,a,b in g.ponds:
            pygame.draw.ellipse(s,(20,108,146),(int((x-a)*k),int((y-b)*k),int(2*a*k),int(2*b*k)))
        for a,b in g.sky_gaps:
            s.fill((88,159,205),((a-152)*k,(b-180)*k,304*k,360*k))
            s.fill((228,195,117),((a-152)*k,(b-26)*k,304*k,52*k))
        for rx, ry, rr, _ in g.rock_list:
            s.fill(shade(g.theme["rock"], 0.8), (int(rx * k), int(ry * k), max(1, int(rr * k * 1.4)), max(1, int(rr * k * 1.4))))
        pygame.draw.rect(s, shade(g.theme["glow"], 0.8), s.get_rect(), 1)
        self.mm = s
        self.mm_key = (g.level, g.pname, g.seed, ecology.flood_active(g))

    # ---- world view ---------------------------------------------------------------------------------------
    def camera(self, g, p, size=None):
        width,height = size or (SINGLE_SIZE if single_view(g) else (VW,CH))
        tgt = p
        focus = getattr(getattr(p, "ride", None), "focus", None)
        if focus and focus(p):              # steering something away from the trooper
            fx, fy = focus(p)
            margin = 74 if g.theme["name"]=="THE SHARD" else 0
            return (max(-margin, min(g.W + margin - width, fx - width / 2)),
                    max(-margin, min(g.H + margin - height, fy - height / 2)))
        if not p.alive and not p.respawn:
            others = [q for q in g.players if q.alive]
            if others:
                tgt = others[0]
        margin = 74 if g.theme["name"]=="THE SHARD" else 0
        cx = max(-margin, min(g.W + margin - width, tgt.x - width / 2))
        cy = max(-margin, min(g.H + margin - height, tgt.y - height / 2))
        return cx, cy

    def draw_view(self, surf, g, p, t):
        cx,cy = self.draw_world(surf,g,p,t)
        self.draw_edge_arrows(surf,g,p,cx,cy,t)
        self.draw_view_hud(surf,g,p,t)

    def draw_world(self, surf, g, p, t):
        cx,cy = self._draw_world(surf,g,p,t)
        if g.theme["name"] in ("RAINMIRE","TEMPEST"):
            scenery.rain(surf,t,cx,cy)
        return cx,cy

    def _draw_world(self, surf, g, p, t):
        if g.station:
            return station_art.world(self,surf,g,p,t)
        th = g.theme
        width,height = surf.get_size()
        cx, cy = self.camera(g, p, (width,height))
        departing = g.ex_state == "liftoff"
        if g.phase == "intro":
            cx, cy = g.start[0] - width/2, g.start[1] - height/2
        elif departing:
            cx,cy = dropship.camera(g,width,height)
        elif g.shake[p.i] > 0:
            cx += random.uniform(-3, 3)
            cy += random.uniform(-3, 3)
        cx, cy = int(cx), int(cy)
        surf.fill(th["edge"])
        shard = th["name"]=="THE SHARD"
        if shard:
            surf.set_clip((-cx,-cy,g.W,g.H))
        tx0, ty0 = cx // 64, cy // 64
        n = len(self.tiles)
        tide = ecology.flood_active(g)
        wave = int(g.t*4)%4
        for ty in range(ty0, (cy + height) // 64 + 1):
            for tx in range(tx0, (cx + width) // 64 + 1):
                if tx < 0 or ty < 0 or tx * 64 >= g.W or ty * 64 >= g.H:
                    continue
                v = ((tx * 73856093) ^ (ty * 19349663) ^ g.seed) % (11 if n==8 else 37)
                tile = self.tiles[v if v < n else (v * 3) % 5]
                if self.pulses:
                    frame = landscapes.hive_frame((g.hive.pulse_time() if g.hive else g.t)-.045*(tx+ty))
                    tile = self.pulses[frame][v%n]
                elif self.sea:
                    tile = self.sea.get((ecology.ocean_cell(tx,ty,tide),wave),tile)
                surf.blit(tile, (tx * 64 - cx, ty * 64 - cy))
                if th["name"]=="NEON CITY":
                    landscapes.street(surf,tx,ty,tx*64-cx,ty*64-cy)
        if shard:
            surf.set_clip(None)
            landscapes.cliff(surf,g,cx,cy,self.stars)
        if g.hive:
            mission_art.terrain(surf,g.hive,cx,cy)
        scenery.terrain(surf,g,cx,cy,self.cache)
        frontier.ground(surf,g,cx,cy)
        # splats
        for sx, sy, sr, col, st in g.splats:
            if -40 < sx - cx < width + 40 and -40 < sy - cy < height + 40:
                age = g.t - st
                c = shade(col, 0.55 if age < 20 else 0.45)
                pygame.draw.ellipse(surf, c, (sx - cx - sr, sy - cy - sr * 0.7, sr * 2, sr * 1.4))
        for job in g.objs:
            if job.kind == "bridge":
                bridge_art.fault(surf, job, cx, cy, t)
        with world_depth.collect(self, cy) as ents:
            field_art.history(self,surf,g,cx,cy,t)
            self.draw_ground_objs(surf, g, cx, cy, t)
            for o in g.objs:
                if not (g.secrets.waiting and o is g.secrets.target):field_art.stage(self,surf,o,cx,cy,t)
            for x,y,state,left in g.plants:
                if -60<x-cx<width+60 and -60<y-cy<height+60:
                    landscapes.flytrap(surf,x-cx,y-cy,state,left,g.t)
        # pickups
        for it in (() if departing or g.phase == "intro" else g.pickups):
            x, y = it["x"] - cx, it["y"] - cy
            if -55<x<width+55 and -30<y<height+54:
                supply_art.idle(self,surf,it,p,x,y)

        # rocks
        for gx in range((cx >> 7) - 1, ((cx + width) >> 7) + 2):
            for gy in range((cy >> 7) - 1, ((cy + height) >> 7) + 2):
                for rx, ry, rr, var in g.rocks.get((gx, gy), ()):
                    s = self.rock(rr, var)
                    surf.blit(s, (rx - cx - s.get_width() // 2, ry - cy - s.get_height() // 2))
        if g.phase == "intro":
            for _, _, draw in sorted(ents, key=lambda item: item[0]):
                draw()
            landing.draw_pods(self, surf, g, cx, cy)
            return cx, cy
        if departing:
            for e in g.enemies:
                if -50 < e.x-cx < width+50 and -50 < e.y-cy < height+50:
                    ents.append((e.y, 0, e))
            for q in g.alive_players():
                if q.i not in g.boarded:
                    ents.append((q.y, 1, q))
            for _, kind, obj in sorted(ents, key=lambda item: item[0]):
                if kind == 2:
                    obj()
                elif kind == 0:
                    self.draw_enemy(surf,obj,cx,cy,t)
                else:
                    self.draw_player(surf,obj,cx,cy,t)
            dropship.draw(self,surf,g,g.ex[0]-cx,g.ex[1]-cy,g.ex_clock)
            return cx,cy
        for x,y,kind,age in g.salvage.opened:
            if -90<x-cx<width+90 and -90<y-cy<height+100:
                self.draw_wreck(surf,x-cx,y-cy,t,False,age)
        for x,y,kind in g.salvage.pods:
            if -70 < x-cx < width+70 and -70 < y-cy < height+90:
                self.draw_wreck(surf,x-cx,y-cy,t,kind=="life" and g.reinf>=9)
        for mate in g.players:
            if mate.respawn:
                age = G.REDEPLOY_TIME - mate.respawn - G.TOUCHDOWN
                landing.draw_pod(self, surf, mate, cx, cy, age, g.theme)
        for key,u,v,owner,left in g.salvage.fields:
            x,y = round(u-cx),round(v-cy)
            if key=="orbital":
                pygame.draw.circle(surf,YELLOW,(x,y),108,1)
                pygame.draw.circle(surf,YELLOW,(x,y),max(2,int(left*140)),2)
                pygame.draw.line(surf,WHITE,(x-12,y),(x+12,y),2)
                pygame.draw.line(surf,WHITE,(x,y-12),(x,y+12),2)
                if left<.16:
                    pygame.draw.line(surf,YELLOW,(x,0),(x,y),13)
                    pygame.draw.line(surf,WHITE,(x,0),(x,y),6)
            else:
                pygame.draw.circle(surf,DARK,(x,y),12)
                for i in range(3):
                    pts = []
                    for j in range(18):
                        angle = i*math.tau/3+j*.18+left*6
                        pts.append((x+(6+5*j)*math.cos(angle),y+(6+5*j)*math.sin(angle)))
                    pygame.draw.lines(surf,(185,114,255),False,pts,2)
        bio_art.ground(self,surf,g,cx,cy)
        for job in g.objs:
            if job.kind=="towers" and not job.done:
                tower_art.network(surf,job,cx,cy,t)
                for e in job.nests:
                    if e.dead and -80<e.x-cx<width+80 and -80<e.y-cy<height+80:
                        tower_art.stump(surf,e.x-cx,e.y-cy,t)
        # entities (sorted by y)
        for e in g.enemies:
            m = 150 if e.kind=="tower" else 50          # towers stand tall
            if -m < e.x - cx < width + m and -m < e.y - cy < height + m:
                ents.append((e.y, 0, e))
        for q in g.players:
            if q.alive:
                ents.append((q.y, 1, q))
        ents.sort(key=lambda a: a[0])
        for _, kind, o in ents:
            if kind == 2:
                o()
            elif kind == 0:
                self.draw_enemy(surf, o, cx, cy, t)
                if getattr(o,"specimen",False) or getattr(o,"hatchling",False):
                    mission_art.mark(self,surf,o,cx,cy)
                if o.frozen:
                    u,v,r = round(o.x-cx),round(o.y-cy),o.r+4
                    pygame.draw.polygon(surf,CYAN,[(u-r,v),(u-r//2,v-r),(u+r//2,v-r),
                        (u+r,v),(u+r//2,v+r),(u-r//2,v+r)],2)
                    pygame.draw.line(surf,WHITE,(u-r//2,v),(u,v-r//2),2)
            else:
                if ecology.wading(g,o):
                    mission_art.ripples(surf,o,cx,cy,t)
                self.draw_player(surf, o, cx, cy, t)
                self.draw_gear(surf, g, o, cx, cy)
        self.draw_shots(surf,g,cx,cy)
        self.draw_extras(surf,g,p,cx,cy,t)
        return cx,cy

    def draw_shots(self,surf,g,cx,cy):
        width,height = surf.get_size()
        # grenades
        for gr in g.nades:
            u = gr[4] / gr[5]
            x = gr[0] + (gr[2] - gr[0]) * u - cx
            y = gr[1] + (gr[3] - gr[1]) * u - cy - math.sin(u * math.pi) * 40
            pygame.draw.circle(surf, (30, 40, 30), (x, y), 5)
            pygame.draw.circle(surf, (130, 220, 100), (x, y), 4)
            pygame.draw.circle(surf, (255, 240, 160), (gr[2] - cx, gr[3] - cy), 7, 1)
        # bullets
        for b in g.bullets:
            x, y = b.x - cx, b.y - cy
            if not (-10 < x < width + 10 and -10 < y < height + 10):
                continue
            if b.enemy:
                pygame.draw.circle(surf, (91,8,42) if b.col==(255,37,79) else (40,90,30), (x,y), 6)
                pygame.draw.circle(surf, b.col, (x, y), 4)
                pygame.draw.circle(surf, (240, 255, 200), (x, y), 2)
            elif b.w == "laser":
                pygame.draw.line(surf, b.col, (x, y), (x - b.vx * 0.04, y - b.vy * 0.04), 3)
                pygame.draw.line(surf, WHITE, (x, y), (x - b.vx * 0.03, y - b.vy * 0.03), 1)
            elif b.w == "flame":
                k = max(0.0, b.life / 0.32)
                r = 3 + int(5 * (1 - k))
                pygame.draw.circle(surf, (255, int(60 + 150 * k), 20), (x, y), r)
            elif b.w == "rocket":
                pygame.draw.line(surf, (255, 200, 90), (x, y), (x - b.vx * 0.035, y - b.vy * 0.035), 4)
                pygame.draw.circle(surf, (255, 90, 90), (x, y), 5)
            else:
                pygame.draw.line(surf, b.col, (x, y), (x - b.vx * 0.022, y - b.vy * 0.022), 3)
                pygame.draw.circle(surf, WHITE, (x, y), 2)
        # explosions
        for ex, ey, er, et in g.booms:
            k = et / 0.35
            x, y = ex - cx, ey - cy
            if -er < x < width + er and -er < y < height + er:
                pygame.draw.circle(surf, (255, int(220 - 160 * k), 40), (x, y), int(er * (0.4 + 0.6 * k)), 0 if k < 0.45 else 3)
                if k < 0.3:
                    pygame.draw.circle(surf, WHITE, (x, y), int(er * 0.45 * (1 - k * 3)))
        # particles
        for q in g.parts:
            x, y = q[0] - cx, q[1] - cy
            if 0 < x < width and 0 < y < height:
                surf.fill(q[6], (x, y, q[7], q[7]))

    def draw_extras(self,surf,g,p,cx,cy,t):
        width,height = surf.get_size()
        focus = p if p.alive or p.respawn else next((q for q in g.players if q.alive),p)
        frontier.sky(self,surf,g,focus,cx,cy)
        for job in g.objs:
            if job.kind=="blackout" and not job.done:
                shade_key=(surf.get_size(),job.step)
                if getattr(self,"dark_key",None)!=shade_key:
                    self.dark_key=shade_key
                    self.dark=pygame.Surface((2*width,2*height),pygame.SRCALPHA)
                    alpha=168-48*job.step
                    self.dark.fill((4,6,25,alpha))
                    for i in range(12,0,-1):
                        pygame.draw.circle(self.dark,(4,6,25,alpha*(i-1)//12),(width,height),76+i*13)
                frontier.shade_view(surf,self.dark,focus.x-cx,focus.y-cy)
        if g.weather.phase=="active":
            self.draw_weather(surf,g,p,cx,cy)
        for mate in g.players:
            if not mate.alive and not mate.respawn:
                self.draw_beacon(surf, g, mate, cx, cy)
        for x,y,kind,age in g.salvage.opened:
            if age<1.5 and -220<x-cx<width+220 and -220<y-cy<height+220:
                self.salvage_burst(surf,x-cx,y-cy,kind,age,g.players,cx,cy)
        supply_art.collect(self,surf,g,cx,cy)
        for job in g.objs:
            if job.kind=="rescue" and not job.done:rescue_art.progress(self,surf,job,cx,cy,t)
            if job.kind=="towers" and not job.done:tower_art.mortars(surf,job,cx,cy,t)
        bio_art.warnings(surf,g,cx,cy)
        hunt_art.warnings(surf,g,cx,cy)
        if g.hive:
            mission_art.hazards(surf,g.hive,cx,cy)
        if p.alive and p.charge is not None:
            mission_art.aim(surf,g,p,cx,cy,G.GRENADE_CHARGE)
        # Ground warnings must stay visible even if the attacking arm is off screen.
        for e in g.enemies:
            if e.kind=="tendril" and e.warning:
                ax,ay,left = e.warning
                center = (ax-cx,ay-cy)
                pygame.draw.circle(surf,RED,center,45,3)
                pygame.draw.circle(surf,YELLOW,center,max(2,int(45*left/.95)),2)
                self.fonts.text(surf,"!",16,WHITE,center,"mc")
        # popups
        for text, x, y, a, col in g.popups:
            sx, sy = x - cx, y - cy
            if 0 < sx < width and 0 < sy < height:
                self.fonts.text(surf, text, 8, col, (sx, sy), "tc")

    def draw_wreck(self,surf,x,y,t,full,age=None):
        frame=0 if age is None else min(12,int(age*42))
        key = ("ui","wreck",frame)
        if key not in self.cache:
            pod = S(52,58)
            landing.capsule(pod,26,51,G.HATCH_OPEN+.29*frame/12 if frame else 0,YELLOW)
            if frame==12:
                pod.fill((142,151,164,255),special_flags=pygame.BLEND_RGBA_MULT)
                pod.fill((10,14,25),(15,18,22,33))
                for j in range(4):
                    pod.fill((43,49,65),(17,22+j*7,18,2))
            pygame.draw.lines(pod,DARK,False,[(18,4),(23,15),(15,22),(26,32)],3)
            self.cache[key] = pygame.transform.rotate(pod,-32)
        d = pygame.draw
        d.ellipse(surf,(37,30,44),(x-36,y-12,72,32))
        for i in range(9):
            if age is not None and age>i*.085:continue
            u = (t*.55+i/9)%1
            d.circle(surf,shade(GREY,.35+.38*u),(x+8+15*u+4*math.sin(i+u*5),y-21-43*u),int(7*u+2))
            surf.fill((69,57,62),(x-21-i*4,y+8+int(8*math.sin(i)),6,4))
        img = self.cache[key]
        surf.blit(img,img.get_rect(center=(x,y-10)))
        if age is not None:return
        glow = WHITE if int(t*3)%2 else YELLOW
        d.polygon(surf,DARK,[(x,y-12),(x+12,y),(x,y+12),(x-12,y)])
        d.polygon(surf,glow,[(x,y-7),(x+7,y),(x,y+7),(x-7,y)],3)
        self.fonts.text(surf,"LIVES FULL" if full else "SALVAGE",8,YELLOW,(x,y+26),"mc")

    def salvage_burst(self,s,x,y,kind,age,players,cx,cy):
        d=pygame.draw
        col={"life":GREEN,"ammo":YELLOW,"warp":MAGENTA,"blade":MAGENTA,
             "orbital":YELLOW,"repair":GREEN,"gravity":MAGENTA}.get(kind,CYAN)
        y-=9
        if age<.58:
            u=age/.58
            d.ellipse(s,shade(col,1-u*.65),(x-67*u,y+10-32*u,134*u,64*u),max(1,int(4-4*u)))
            for i in range(20):
                a=i*2.4
                r=(35+i*17%49)*u
                px=x+math.cos(a)*r
                py=y+math.sin(a)*r*.7-34*u+35*u*u
                d.line(s,WHITE if i%4==0 else col,(px,py),
                       (px+math.cos(a)*6*(1-u),py+math.sin(a)*6*(1-u)),2)
        if age<.16:return
        lift=min(1,(age-.16)/.36)
        v=y-56*(1-(1-lift)**3)
        if age<.65:
            for i in (-1,0,1):
                d.line(s,WHITE if not i else col,(x+i*3,y),(x+i*11,v),2)
        if age<1.12:
            # Split the payload into a stream for each nearby squad member.
            f=max(0,(age-.64)/.48)
            for p in players:
                dx,dy=p.x-cx-x,p.y-cy-v
                if not p.alive or math.hypot(dx,dy)>330:continue
                for i in range(6):
                    q=max(0,min(1,(f-i*.035)*1.22))
                    if not q:continue
                    d.circle(s,WHITE if i==0 else col,(x+dx*q,v+dy*q-29*math.sin(q*math.pi)),max(1,4-i//2))
        if age<.78:
            r=15*min(1,lift*2,(.78-age)/.14)
            pts=[(x,v-r),(x+r,v),(x,v+r),(x-r,v)]
            d.polygon(s,DARK,pts)
            d.lines(s,col,True,pts,2)
            if r>10:
                if kind in ("life","repair"):
                    d.rect(s,WHITE,(x-6,v-2,12,4))
                    d.rect(s,WHITE,(x-2,v-6,4,12))
                elif kind=="shield":
                    d.polygon(s,WHITE,[(x-6,v-5),(x+6,v-5),(x+4,v+3),(x,v+7),(x-4,v+3)],2)
                else:
                    d.polygon(s,WHITE,[(x+3,v-8),(x-5,v+1),(x,v+1),(x-2,v+8),(x+6,v-2),(x+1,v-2)])
        if age>.32:
            label={"life":"+1 REINFORCEMENT","ammo":"INFINITE AMMO","warp":"WARP PACK"}.get(kind)
            if not label:label=SHORT[kind]+" +%ds"%TIMED[kind]
            w=len(label)*8+16
            u=max(w/2,min(s.get_width()-w/2,x))
            h=max(11,y-85-age*8)
            if 0<x<s.get_width() and 0<y<s.get_height():
                d.rect(s,DARK,(u-w/2,h-9,w,18))
                d.rect(s,col,(u-w/2,h-9,w,18),1)
                self.fonts.text(s,label,8,col,(u,h),"mc")

    def draw_gear(self,surf,g,p,cx,cy):
        x,y = p.x-cx,p.y-cy
        if not (-200<x<surf.get_width()+200 and -200<y<surf.get_height()+200):
            return
        timers = g.salvage.timers
        if timers["shield"]:
            pygame.draw.circle(surf,CYAN,(x,y),24,2)
            a = g.t*3
            pygame.draw.arc(surf,WHITE,(x-24,y-24,48,48),a,a+1.7,3)
        if p.decoy:
            u,v = p.decoy[0]-cx,p.decoy[1]-cy
            ghost = self.player_sprite(p.i,0,0,False,p.suit).copy()
            ghost.fill((80,255,255,145),special_flags=pygame.BLEND_RGBA_MULT)
            surf.blit(ghost,ghost.get_rect(center=(u,v)))
            for j in range(-12,15,5):
                surf.fill(CYAN,(u-9,v+j,18,1))
        if timers["drone"] and not p.emp:
            u,v = x+25*math.cos(g.t*2),y-28+7*math.sin(g.t*2)
            if p.gear_cd["drone"]>.29 and p.drone_hit:
                pygame.draw.line(surf,YELLOW,(u,v),(p.drone_hit[0]-cx,p.drone_hit[1]-cy),2)
            surf.fill(DARK,(u-10,v-3,20,6))
            surf.fill(PCOL[p.i],(u-5,v-5,10,10))
            surf.fill(YELLOW,(u-2,v-2,4,4))
        if timers["cryo"] and p.gear_cd["cryo"]>1:
            radius = 15+(1.25-p.gear_cd["cryo"])*600
            for j in range(-6,7):
                ang = p.cryo_angle+j*.1
                pygame.draw.circle(surf,WHITE if j%2 else CYAN,
                    (x+radius*math.cos(ang),y+radius*math.sin(ang)),3)
        if timers["blade"] and p.blade_cd>.15:
            angle = math.atan2(p.face[1],p.face[0]) + 1.32 - 2.64*(p.blade_cd-.15)/.27
            for i in range(5,-1,-1):
                a = angle-i*.09
                end = (x+76*math.cos(a),y+76*math.sin(a))
                pygame.draw.line(surf,shade(CYAN,1-i*.13),(x,y),end,5)
            pygame.draw.line(surf,WHITE,(x,y),end,2)
        if g.salvage.timers["arc"] and p.arc_cd>.49:
            for u,v in p.arcs:
                u,v = u-cx,v-cy
                line = [(x,y),(.65*x+.35*u+6,.65*y+.35*v-7),(.4*x+.6*u-6,.4*y+.6*v+7),(u,v)]
                pygame.draw.lines(surf,(144,93,255),False,line,5)
                pygame.draw.lines(surf,WHITE,False,line,2)
                x,y = u,v

    def gear_status(self,surf,g,p,x,y):
        gear = g.salvage
        tags = []
        if gear.warp:
            tags.append("WARP "+(str(math.ceil(p.warp_cd)) if p.warp_cd else "OK"))
        for k,label in SHORT.items():
            if gear.timers[k]:
                tags.append(label+" "+str(math.ceil(gear.timers[k])))
        if gear.ammo:
            tags.append("INF")
        if tags and not p.hack:
            lines = []
            for tag in tags:
                if not lines or len(lines[-1])+len(tag)>47:
                    lines.append(tag)
                else:
                    lines[-1] += "  "+tag
            for i,text in enumerate(lines):
                box = pygame.Rect(0,0,8*len(text)+16,18)
                box.center = (x,y+18*(i if y<200 else -i))
                surf.fill(DARK,box)
                self.fonts.text(surf,text,8,CYAN,box.center,"mc")

    def draw_beacon(self, surf, g, mate, cx, cy):
        x, y = round(mate.x-cx), round(mate.y-cy)
        color = PCOL[mate.i] if g.can_revive(mate) else GREY
        body = pygame.transform.rotate(self.player_sprite(mate.i,0,0,False,mate.suit),90)
        surf.blit(body, body.get_rect(center=(x,y)))
        if g.can_revive(mate):
            pygame.draw.circle(surf,color,(x,y),G.REVIVE_RADIUS,1)
        # Keep the marker above overlapping troopers and inside the viewport.
        x = max(32,min(surf.get_width()-32,x))
        y = max(40,min(surf.get_height()-40,y-34))
        pygame.draw.rect(surf,DARK,(x-29,y-11,58,24))
        self.fonts.text(surf,mate.name+" +",8,color,(x,y-3),"mc")
        surf.fill(GREY,(x-24,y+5,48,4))
        surf.fill(GREEN,(x-24,y+5,int(48*mate.revive/G.REVIVE_HOLD),4))

    def draw_weather(self,surf,g,p,cx,cy):
        width,height = surf.get_size()
        w = g.weather
        strength = w.intensity
        t = g.t
        dx,dy = w.direction
        d = pygame.draw
        focus = p if p.alive else next((q for q in g.players if q.alive),p)
        px,py = int(focus.x-cx),int(focus.y-cy)
        if w.kind in ("fog","snow","sand"):
            snow = w.kind=="snow"
            sand = w.kind=="sand"
            color = (225,175,105) if sand else (215,235,253) if snow else (77,113,51)
            # Reuse a radial fog mask. Crop it around the player's actual screen
            # position, including near map edges where the camera stops scrolling.
            key = ("weather",w.kind,width,height)
            mask = self.cache.get(key)
            if mask is None:
                mask = self.cache[key] = S(2*width,2*height)
                opacity,outer,inner = (249,136,35) if sand else (222,205,46)
                mask.fill((*color,opacity))
                for r in range(outer,inner,-5):
                    alpha = int(opacity*((r-inner)/(outer-inner))**.78)
                    d.circle(mask,(*color,alpha),(width,height),r)
                d.circle(mask,(*color,0),(width,height),inner)
            mask.set_alpha(int(255*strength))
            frontier.shade_view(surf,mask,px,py)
            if sand:
                for j in range(int(len(self.grains)*strength)):
                    sx,sy,speed = self.grains[j]
                    x = (sx*width+dx*t*speed-cx*.2)%(width+50)-25
                    y = (sy*height+dy*t*speed+8*math.sin(j+t*4)-cy*.2)%(height+50)-25
                    if (x-px)**2+(y-py)**2<35**2:
                        continue
                    tint = (252,218,157) if j%3 else (193,137,81)
                    d.line(surf,tint,(x,y),(x+dx*speed*.045,y+dy*speed*.045),1+j%2)
            elif snow:
                for j in range(int(136*strength)):
                    speed = 150+56*(j%5)
                    x = (j*113+dx*t*speed-cx*.15)%(width+20)-10
                    y = (j*67+t*(dy*speed+91)-cy*.15)%(height+20)-10
                    d.line(surf,WHITE,(x,y),(x+dx*speed*.035,y+(dy*speed+91)*.035),1+j%2)
            else:
                for j in range(int(60*strength)):
                    x = (j*97+math.sin(t+j)*20-cx*.4)%width
                    y = (j*137-t*(11+j%17)-cy*.4)%height
                    d.circle(surf,(174,209,92),(x,y),1+j%3)
            if p.n("visor") and p.alive:
                pulse = int(t*65)%180
                d.circle(surf,(59,178,167),(px,py),pulse,1)
                for e in g.enemies:
                    x,y = e.x-cx,e.y-cy
                    if e.dead or not (-10<x<width+10 and -10<y<height+10):
                        continue
                    r = max(9,e.r+3)
                    for sign in (-1,1):
                        for side in (-1,1):
                            u,v = x+r*sign,y+r*side
                            d.lines(surf,(9,29,48),False,[(u-6*sign,v),(u,v),(u,v-6*side)],4)
                            d.lines(surf,CYAN,False,[(u-6*sign,v),(u,v),(u,v-6*side)],2)
                    d.circle(surf,RED,(x,y),3)
        elif w.kind=="surge":
            for vertical,pos,left in w.lanes:
                u = round(pos-(cx if vertical else cy))
                for side in (-1,1):
                    v = u+side*ecology.ARC_RADIUS
                    d.line(surf,YELLOW if left>0 else CYAN,
                           (v,0) if vertical else (0,v),(v,height) if vertical else (width,v),3)
                length = height if vertical else width
                if left>0:
                    for j in range(0,length,38):
                        self.fonts.text(surf,"!",14,YELLOW,(u,j) if vertical else (j,u),"mc")
                else:
                    for offset in (-14,0,14):
                        pts = []
                        for j in range(0,length+16,14):
                            v = u+offset+round(9*math.sin(j+t*93))
                            pts.append((v,j) if vertical else (j,v))
                        d.lines(surf,CYAN,False,pts,6)
                        d.lines(surf,WHITE,False,pts,2)
        elif w.kind=="wind":
            for j in range(int(72*strength)):
                speed = 280+100*(j%4)
                x = (j*97+dx*t*speed-cx*.3)%(width+64)-32
                y = (j*131+dy*t*speed-cy*.3)%(height+64)-32
                d.line(surf,(241,179,104),(x,y),(x+dx*speed*.06,y+dy*speed*.06))
                d.circle(surf,(252,211,144),(x,y),1+j%2)
        elif w.kind=="meteor":
            for j in range(int(38*strength)):
                x = (j*83+math.sin(t+j)*12-cx*.3)%width
                y = (j*143-t*(28+j%21)-cy*.3)%height
                surf.fill((255,162,54),(x,y,2,3))
            for ax,ay,left in w.meteors:
                x,y = ax-cx,ay-cy
                if not (-100<x<width+100 and -100<y<height+100):
                    continue
                frac = left/IMPACT_TIME
                d.circle(surf,DARK,(x,y),RADIUS,5)
                d.circle(surf,RED if left>.5 else WHITE,(x,y),RADIUS,3)
                d.circle(surf,YELLOW,(x,y),max(2,int(frac*RADIUS)),2)
                for side in (-1,1):
                    d.line(surf,WHITE,(x-8,y-8*side),(x+8,y+8*side),2)
                u,v = x+frac*106,y-frac*246
                d.polygon(surf,(255,78,23),[(u-11,v-4),(u+20,v-51),(u+10,v+6)])
                d.circle(surf,YELLOW,(u,v),13)
                d.circle(surf,(70,36,43),(u,v),10)
                d.circle(surf,(163,72,44),(u+2,v-3),5)

    def weather_banner(self,c,g):
        w = g.weather
        name,_,tip = FORECAST[w.kind]
        if w.phase=="warning":
            label = f"WARNING   {name} IN {math.ceil(w.left)}s   {tip}"
            d = pygame.draw
            d.rect(c,(38,12,21),(0,513,CW,27))
            d.rect(c,YELLOW,(0,513,int(CW*w.left/WARNING),2))
            margin = max(0,(CW-self.fonts.get(16).size(label)[0])//2-13)
            for side in (0,CW-margin):
                for x in range(side,side+margin-8,13):
                    d.line(c,(240,110,47),(x,538),(x+8,517),6)
            self.fonts.text(c,label,16,YELLOW,(CW//2,527),"mc")
        elif w.phase=="active":
            for p in g.players:
                if p.cpu:
                    continue
                width = CW if single_view(g) else VW
                x0 = RIGHT_X if p.i else 0
                gear = []
                if w.kind in ("wind","snow","sand") and p.n("anchors"):
                    gear.append("MAG")
                if w.kind in ("snow","fog","sand") and p.n("visor"):
                    gear.append("ECHO")
                if w.kind=="meteor" and p.n("plating"):
                    gear.append("SHIELD")
                text = f"{name}  {math.ceil(w.left)}s   " + " ".join(gear)
                pygame.draw.rect(c,DARK,(x0,CH-17,width,17))
                self.fonts.text(c,text,8,CYAN if gear else YELLOW,(x0+width//2,CH-9),"mc")
                if w.kind in ("wind","snow","sand"):
                    x,y = x0+30,CH-9
                    dx,dy = w.direction
                    pygame.draw.line(c,WHITE,(x-6*dx,y-6*dy),(x+6*dx,y+6*dy),2)
                    pygame.draw.polygon(c,WHITE,[(x+7*dx,y+7*dy),(x+4*dy,y-4*dx),(x-4*dy,y+4*dx)])

    def draw_ground_objs(self, surf, g, cx, cy, t):
        width,height = surf.get_size()
        th = g.theme
        gx, gy = g.ex
        x, y = gx - cx, gy - cy
        st = g.ex_state
        if -200 < x < width + 200 and -200 < y < height + 200:
            col = {"locked": (120, 124, 150), "ready": CYAN, "countdown": RED, "landing": YELLOW, "open": GREEN, "liftoff": GREEN}.get(st, WHITE)
            pulse = 0.5 + 0.5 * math.sin(t * 5)
            zs = self.zone_surf(col)
            surf.blit(zs, (x - G.ZONE_R, y - G.ZONE_R))
            for k in range(12):
                a = k * math.pi / 6
                pt = (x+math.cos(a)*105,y+math.sin(a)*105)
                pygame.draw.circle(surf,DARK,pt,6)
                pygame.draw.circle(surf,shade(col,.55+.45*pulse),pt,4)
                if st!="locked" and (int(t*8)-k)%6==0:
                    pygame.draw.circle(surf,WHITE,pt,3)
            self.fonts.text(surf, "EXTRACTION", 8, col, (x, y + 34), "tc")

            if st == "ready" and g.ex_hold > 0:
                pygame.draw.rect(surf, (20, 20, 40), (x - 40, y - 44, 80, 8))
                pygame.draw.rect(surf, CYAN, (x - 40, y - 44, int(80 * g.ex_hold), 8))
            if st in ("landing", "open"):
                dropship.draw(self, surf, g, x, y, t)
            if st=="open":
                pygame.draw.circle(surf,GREEN,(x,y),G.BOARD_RADIUS,2)
        if g.vintage:
            world_depth.place(self, g.vintage.y-cy, remote_art.station, self,surf,g.vintage,g.vintage.x-cx,g.vintage.y-cy,t)
        for o in g.objs:
            if g.secrets.waiting and o is g.secrets.target:
                secret_art.beacon(self,surf,g,cx,cy)
                continue
            if o.kind=="core":
                core_art.pad(self,surf,o,cx,cy,t)
                continue
            if isinstance(o,expeditions.Expedition):
                field_art.epic(self,surf,o,cx,cy,t)
                continue
            if isinstance(o,operations.Operation):
                mission_art.operation(self,surf,o,cx,cy,t)
                continue
            if o.kind=="hive":
                continue
            if o.kind=="ancient" and not o.done:
                x,y = o.x-cx,o.y-cy
                if o.phase in ("sealed","rumble","rising"):
                    for radius in (28,40):
                        pygame.draw.circle(surf,(50,21,73),(x,y),radius,5)
                        pygame.draw.circle(surf,(204,105,255),(x,y),radius,2)
                    for i in range(6):
                        a = t*.4+i*math.pi/3
                        pygame.draw.circle(surf,WHITE,(x+34*math.cos(a),y+34*math.sin(a)),3)
                    if o.usable():
                        world_depth.place(self, y, remote_art.station, self, surf, o, x, y, t)
                        self.fonts.text(surf,"ANCIENT SEAL",8,WHITE,(x,y-94),"tc")
                    else:
                        for ax,ay in (o.sites() if o.phase=="rumble" else [(o.x,o.y)]):
                            pygame.draw.circle(surf,MAGENTA,(ax-cx,ay-cy),int(10+o.delay*22),3)
            elif o.kind in ("upload","hack") or o.kind in G.PUZZLES:
                x, y = o.x - cx, o.y - cy
                if -60 < x < width + 60 and -60 < y < height + 96:
                    world_depth.place(self, y, remote_art.station, self, surf, o, x, y, t)

                    if o.kind == "upload" and o.on and not o.done:
                        for k in range(24):
                            a = k * math.pi / 12
                            pygame.draw.rect(surf, YELLOW if o.near else GREY, (x + math.cos(a) * 170, y + math.sin(a) * 170, 3, 3))
                        pygame.draw.rect(surf, (20, 20, 40), (x - 24, y - 34, 48, 7))
                        pygame.draw.rect(surf, YELLOW, (x - 24, y - 34, int(48 * o.prog), 7))


            elif o.kind=="rescue" and not o.done:
                rescue_art.draw(self,surf,o,cx,cy,t)
            elif o.kind == "fuel":
                fuel_art.draw(self, surf, o, cx, cy, t)
            elif o.kind == "power":
                power_art.draw(self, surf, o, cx, cy, t)
            elif o.kind == "samples":
                for sx, sy, taken in o.items:
                    x, y = sx - cx, sy - cy
                    if not taken and -30 < x < width + 30 and -30 < y < height + 30:
                        bob = math.sin(t * 3 + sx) * 3
                        pygame.draw.circle(surf, shade(th["glow"], 0.45), (x, y), 16 + int(2 * math.sin(t * 4)))
                        pygame.draw.polygon(surf, (255, 180, 255), [(x, y - 11 + bob), (x + 7, y + bob), (x, y + 11 + bob), (x - 7, y + bob)])
                        pygame.draw.polygon(surf, WHITE, [(x, y - 7 + bob), (x + 3, y + bob), (x, y + 3 + bob), (x - 3, y + bob)])
                        pygame.draw.polygon(surf, (10, 8, 20), [(x, y - 11 + bob), (x + 7, y + bob), (x, y + 11 + bob), (x - 7, y + bob)], 1)

    def draw_player(self, surf, p, cx, cy, t):
        if p.ride is not None and getattr(p.ride, "hides", True):
            return                      # drawn in the turret
        x, y = p.x - cx, p.y - cy
        d = int(round(math.atan2(p.face[0], -p.face[1]) / (math.pi / 4))) % 8
        if p.inv > 0 and p.pod <= 0 and int(t * 14) % 2 == 0 and p.inv < 1.9:
            return
        surf.blit(self.shadow, (x - 20, y - 2), (0, 0, 40, 20))
        img = self.player_sprite(p.i, d, p.step if p.moving else 0, p.flash > 0, p.suit)
        surf.blit(img, (x - img.get_width() // 2, y - img.get_height() // 2 - 3))
        if p.carry and p.carry.kind=="recorder":
            mission_art.box(surf,x,y-30,(255,148,44))
        elif p.carry and p.carry.kind=="shell":
            cannon_art.shell(surf, x, y - 14)
        elif p.carry and p.carry.kind=="coolant":
            meltdown_art.flask(surf, x, y - 30)
        elif p.carry and p.carry.kind=="relic":
            nightgate_art.relic(surf, x, y - 30, t)
        elif p.carry and p.carry.kind=="cable":
            power_art.plug(surf, x, y - 4)
        elif p.carry:
            ci = self.canister_sprite()
            surf.blit(ci, (x - ci.get_width() // 2, y - 38))
        if p.firing and p.cool > G.WEAPONS[p.weapon]["cd"] - 0.05:
            mx, my = x + p.face[0] * 18, y + p.face[1] * 18
            pygame.draw.circle(surf, WHITE, (mx, my), 4)

    def draw_abyss(self,surf,e,x,y,t):
        d = pygame.draw
        ink,skin,glow = (24,10,44),(114,44,162),(251,121,209)
        if e.hurt>0:
            skin = WHITE
        r = e.r
        d.ellipse(surf,(35,23,33),(x-r-9,y-4,2*r+18,r))
        for j in range(9):
            a = j*math.tau/9
            d.circle(surf,(91,64,59),(x+(r+7)*math.cos(a),y+5+r*.46*math.sin(a)),5)
        rise = min(1,e.t/.6)
        old = surf.get_clip()
        surf.set_clip(old.clip(pygame.Rect(x-r-22,y-2*r-25,2*r+44,3*r+33)))
        v = y+(1-rise)*(r+42)
        if e.kind=="tendril":
            # Curve the tip inward as the strike winds up. The armored base
            # stays on the enemy's collision center throughout the animation.
            curl = 1 if math.cos(e.wob)>0 else -1
            points = []
            for j in range(19):
                f = j/18
                bend = math.sin(f*5.2+t*3+e.wob)*13*f
                u = x+bend+curl*f*f*(19 if e.warning else 11)
                points.append((u,v+9-j*2.65))
            for color,pad in ((ink,3),(skin,0)):
                for j,pt in enumerate(points):
                    d.circle(surf,color,pt,15-j//2+pad)
            for j in range(1,16,3):
                u,h = points[j]
                d.circle(surf,glow,(u+5*curl,h),5)
                d.circle(surf,ink,(u+5*curl,h),2)
            d.circle(surf,RED if e.warning else YELLOW,points[-1],6)
            d.circle(surf,ink,points[-1],3)
        else:
            for side in (-1,1):
                for j in range(4):
                    a = j*9
                    d.polygon(surf,ink,[(x+side*17,v-a),(x+side*50,v-a-16),
                                        (x+side*32,v-a+10)])
            d.ellipse(surf,ink,(x-39,v-48,78,72))
            d.ellipse(surf,skin,(x-35,v-46,70,65))
            for j in range(-2,3):
                d.circle(surf,glow,(x+j*11,v-32+abs(j)*3),4)
            d.ellipse(surf,ink,(x-30,v-25,60,36))
            d.ellipse(surf,(252,191,69),(x-26,v-22,52,30))
            d.ellipse(surf,ink,(x-6+7*math.cos(e.face),v-21+2*math.sin(e.face),12,27))
            d.circle(surf,WHITE,(x-8,v-16),4)
            for j in range(-2,3):
                u = x+j*10
                d.polygon(surf,WHITE,[(u-4,v+12),(u+4,v+12),(u,v+24-abs(j)*2)])
        surf.set_clip(old)
        if getattr(e,"portrait",False):return
        w = 92 if e.kind=="abyss" else 48
        d.rect(surf,ink,(x-w//2-2,y-61,w+4,9))
        d.rect(surf,glow,(x-w//2,y-59,int(w*max(0,e.hp)/e.mhp),5))

    def draw_enemy(self, surf, e, cx, cy, t):
        x, y = e.x - cx, e.y - cy
        if getattr(e,"juvenile",False):
            img=self.enemy_sprite("crawler",e.face,int(e.anim*7)%2,e.hurt>0)
            small=pygame.transform.scale_by(img,.67)
            surf.blit(small,small.get_rect(center=(x,y)))
            return
        if e.kind in station_foes.KINDS:
            station_art.foe(surf,e,x,y,t)
            return
        if e.kind in biosphere.SPEC:
            bio_art.creature(self,surf,e,x,y)
            return
        if e.kind in ("egg","root","organ","heart"):
            mission_art.tissue(self,surf,e,x,y,t)
            return
        if e.kind in G.HUNTS:
            hunt_art.draw(self,surf,e,x,y,t)
            return
        if e.kind in ("tendril","abyss"):
            self.draw_abyss(surf,e,x,y,t)
            return
        if e.kind == "tower":
            tower_art.draw(surf, e, x, y, t)
            return
        if e.kind == "pod":
            tower_art.pod(surf, e, x, y, t)
            return
        if e.kind == "seed":
            tower_art.seed(surf, e, x, y, t)
            return
        if e.kind == "barrier":
            return                      # drawn with the rover
        if e.kind == "nest":
            pulse = 1 + 0.06 * math.sin(e.anim * 3)
            r = int(e.r * pulse)
            pygame.draw.ellipse(surf, (0, 0, 0), (x - r - 4, y - r * 0.6, r * 2 + 8, r * 1.5))
            col = (150, 70, 60) if e.hurt <= 0 else (255, 220, 220)
            pygame.draw.circle(surf, shade(col, 0.6), (x, y), r + 3)
            pygame.draw.circle(surf, col, (x, y - 2), r)
            for k in range(5):
                a = k * 1.26 + 0.4
                hx, hy = x + math.cos(a) * r * 0.55, y + math.sin(a) * r * 0.5
                pygame.draw.circle(surf, (40, 10, 20), (hx, hy), 5)
                pygame.draw.circle(surf, (200, 255, 120), (hx, hy), 2)
            pygame.draw.circle(surf, (10, 8, 20), (x, y - 2), r, 2)
            if getattr(e,"portrait",False):return
            w = int(e.r * 2)
            pygame.draw.rect(surf, (30, 10, 20), (x - w // 2, y - r - 14, w, 5))
            pygame.draw.rect(surf, RED, (x - w // 2, y - r - 14, int(w * max(0, e.hp) / e.mhp), 5))
            return
        sh = int(e.r * 2.4)
        surf.blit(pygame.transform.scale(self.shadow, (sh, int(sh * 0.5))), (x - sh // 2, y - sh // 5)) if False else None
        surf.blit(self.shadow, (x - 20, y - 4), (0, 0, 40, 20)) if e.r < 14 else None
        frame = int(e.anim * (8 if e.kind != "brute" else 5)) % 2
        img = self.enemy_sprite(e.kind, e.face, frame, e.hurt > 0)
        if e.kind == "brute" and e.state == 1 and int(t * 16) % 2:
            img = self.enemy_sprite(e.kind, e.face, frame, True)
        surf.blit(img, (x - img.get_width() // 2, y - img.get_height() // 2))
        if e.kind in ("queen", "brute") and e.hp < e.mhp:
            w = int(e.r * 2)
            pygame.draw.rect(surf, (30, 10, 20), (x - w // 2, y - e.r - 12, w, 5))
            pygame.draw.rect(surf, RED if e.kind == "queen" else YELLOW, (x - w // 2, y - e.r - 12, int(w * max(0, e.hp) / e.mhp), 5))

    # ---- HUD ----------------------------------------------------------------------------------------------------
    def draw_edge_arrows(self, surf, g, p, cx, cy, t):
        if g.station:
            return
        pts = []
        if g.ex_state in ("ready", "countdown", "landing", "open"):
            pts.append(("ex", g.ex[0], g.ex[1]))
        else:
            best = None
            for kind, x, y in g.objective_points():
                d = (x - p.x) ** 2 + (y - p.y) ** 2
                if best is None or d < best[0]:
                    best = (d, kind, x, y)
            if best:
                pts.append((best[1], best[2], best[3]))
        for kind, x, y in pts:
            sx, sy = x - cx, y - cy
            if 10 < sx < VW - 10 and 10 < sy < CH - 10:
                continue
            a = math.atan2(sy - CH / 2, sx - VW / 2)
            ex = VW / 2 + math.cos(a) * 1000
            ey = CH / 2 + math.sin(a) * 1000
            ex = max(24, min(VW - 24, ex))
            ey = max(60, min(CH - 40, ey))
            col = CYAN if kind == "ex" else KIND_COL[kind]
            pts2 = [(ex + math.cos(a) * 12, ey + math.sin(a) * 12), (ex + math.cos(a + 2.5) * 10, ey + math.sin(a + 2.5) * 10),
                    (ex + math.cos(a - 2.5) * 10, ey + math.sin(a - 2.5) * 10)]
            pygame.draw.polygon(surf, (10, 8, 20), [(px + (px - ex) * 0.3, py + (py - ey) * 0.3) for px, py in pts2])
            pygame.draw.polygon(surf, col, pts2)

    def draw_view_hud(self, surf, g, p, t):
        f = self.fonts
        col = PCOL[p.i]
        # panel
        pn = S(VW, 46)
        pn.fill((6, 4, 18, 150))
        surf.blit(pn, (0, 0))
        f.text(surf, p.name, 8, col, (8, 6))
        pygame.draw.rect(surf, (40, 10, 20), (36, 5, 110, 10))
        w = int(108 * max(0, p.hp) / p.mhp)
        pygame.draw.rect(surf, RED if p.hp < 35 else (90, 255, 120), (37, 6, w, 8))
        pygame.draw.rect(surf, WHITE, (36, 5, 110, 10), 1)
        wp = G.WEAPONS[p.weapon]
        f.text(surf, wp["name"], 8, wp["col"], (8, 24))
        if p.weapon != "blaster" and not g.salvage.ammo:
            pygame.draw.rect(surf, (30, 30, 50), (100, 24, 60, 8))
            pygame.draw.rect(surf, wp["col"], (100, 24, int(60 * max(0, min(1.0, p.ammo / max(1, p.ammo_max)))), 8))
        else:
            f.text(surf, "INFINITE", 8, GREY, (100, 24))
        for k in range(p.gcap()):
            if k < p.grenades:
                pygame.draw.circle(surf, (20, 30, 20), (166 + k * 11, 10), 5)
                pygame.draw.circle(surf, (130, 220, 100), (166 + k * 11, 10), 4)
            else:
                pygame.draw.circle(surf, (70, 80, 70), (166 + k * 11, 10), 4, 1)
        # weapon queue: active weapon first, backups behind it, empty slots outlined
        ents = ([[p.weapon, p.ammo, p.ammo_max]] if p.weapon != "blaster" else []) + p.queue
        for k in range(p.slots()):
            x = 176 + k * 26
            box = pygame.Rect(x, 22, 24, 16)
            if k < len(ents):
                w, am, mx = ents[k]
                c1 = G.WEAPONS[w]["col"]
                act = k == 0
                pygame.draw.rect(surf, shade(c1, 0.35 if not act else 0.5), box)
                pygame.draw.rect(surf, WHITE if act else c1, box, 2 if act else 1)
                f.text(surf, G.WEAPONS[w]["name"][0], 8, c1 if not act else WHITE, (x + 12, 25), "tc", shadow=False)
                pygame.draw.rect(surf, c1, (x + 2, 35, int(20 * max(0, min(1.0, am / max(1, mx)))), 2))
            else:
                pygame.draw.rect(surf, (70, 76, 100), box, 1)
        f.text(surf, "K %d" % p.kills, 8, GREY, (VW - 8, 6), "tr")
        if p.flash > 0:
            v = pygame.Surface((VW, CH), pygame.SRCALPHA)
            pygame.draw.rect(v, (255, 0, 0, int(140 * p.flash / 0.2)), (0, 0, VW, CH), 10)
            surf.blit(v, (0, 0))
        if g.ex_state == "countdown":
            f.text(surf, ("EVAC %ds"%math.ceil(g.hive.time_left) if g.hive and g.hive.done else "%d"%math.ceil(g.ex_t)), 24, RED, (VW // 2, 54), "tc")
        self.gear_status(surf,g,p,VW//2,109 if g.ex_state=="countdown" else 55)
        self.draw_interaction(surf,g,p,t)

    def draw_interaction(self,surf,g,p,t):
        f = self.fonts
        ride = getattr(p, "ride", None)
        if p.alive and isinstance(ride, titan.Titan):
            titan_art.cockpit(self, surf, ride, p, t)
            return
        if p.alive and isinstance(ride, arming.Charges):
            arming_art.panel(self, surf, ride, p)
            return
        if p.alive and isinstance(ride, satlock.SatelliteLock):
            if ride.phase == "track":
                satlock_art.screen(self, surf, ride, p, t)
            return
        if p.alive and p.charge is not None:
            self.prompt(surf,"MAX RANGE - RELEASE ACTION" if p.charge>=G.GRENADE_CHARGE else "RELEASE ACTION TO THROW")
        elif p.alive:
            tgt = g.interact_target(p)
            sw = g.swap_target(p)
            if sw is not None and tgt is None and not p.hack:
                self.prompt(surf, "ACTION: SWAP FOR " + G.WEAPONS[sw["w"]]["name"])
            if tgt == "revive":
                self.prompt(surf, "HOLD ACTION TO REINFORCE " + g.players[1-p.i].name)
            elif tgt == "ex":
                self.prompt(surf, PROMPT["ex"])
            elif tgt is not None:
                self.prompt(surf,tgt.prompt() if isinstance(tgt,(operations.Operation,G.RescueObj,station.Console)) else PROMPT[tgt.kind])
            if p.hack:
                if p.hack.freeze:
                    self.draw_mini(surf, p.hack, t)
                else:
                    self.draw_hack(surf, p.hack, t)
        else:
            if p.respawn:
                self.prompt(surf, "DROP POD INBOUND  %ds" % math.ceil(p.respawn))
            elif g.can_revive(p):
                self.prompt(surf, "DOWN! WAITING FOR " + g.players[1-p.i].name)
            else:
                self.prompt(surf, "DOWN! NO REINFORCEMENTS")

    def prompt(self, surf, text):
        w = len(text) * 8 + 20
        r = pygame.Rect(VW // 2 - w // 2, CH - 70, w, 24)
        pygame.draw.rect(surf, (6, 4, 18), r)
        pygame.draw.rect(surf, YELLOW, r, 2)
        self.fonts.text(surf, text, 8, YELLOW, r.center, "mc")

    def draw_hack(self, surf, h, t):
        n = len(h.seq)
        w = n * 34 + 16
        x0 = VW // 2 - w // 2
        r = pygame.Rect(x0, 70, w, 62)
        pygame.draw.rect(surf, (6, 14, 10), r)
        pygame.draw.rect(surf, RED if h.fail_t > 0 else GREEN, r, 2)
        self.fonts.text(surf, "ENTER THE CODE", 8, GREEN, (VW // 2, 76), "tc")
        for i, d in enumerate(h.seq):
            cx, cy = x0 + 8 + i * 34 + 15, 108
            done = i < h.idx
            cur = i == h.idx
            col = (60, 110, 70) if done else (YELLOW if (cur and int(t * 6) % 2 == 0) else WHITE if cur else GREY)
            pygame.draw.rect(surf, (20, 30, 24), (cx - 14, cy - 14, 28, 28))
            pygame.draw.rect(surf, col, (cx - 14, cy - 14, 28, 28), 2)
            self.arrow(surf, d, cx, cy, col)

    @staticmethod
    def arrow(surf, d, cx, cy, col):
        vx, vy = G.DIR_VEC[d]
        px, py = -vy, vx
        pts = [(cx + vx * 9, cy + vy * 9), (cx - vx * 6 + px * 8, cy - vy * 6 + py * 8), (cx - vx * 6 - px * 8, cy - vy * 6 - py * 8)]
        pygame.draw.polygon(surf, col, pts)


    # ---- pop-up puzzle screens --------------------------------------------------------------------------------
    PAD_POS = {"u": (0, -1), "d": (0, 1), "l": (-1, 0), "r": (1, 0)}

    def draw_mini(self, surf, o, t):
        f = self.fonts
        dim = S(VW, CH)
        dim.fill((0, 0, 8, 200))
        surf.blit(dim, (0, 0))
        col = KIND_COL[o.kind]
        bad = o.fail_t>0 if o.kind=="hack" else o.flash>0
        r = pygame.Rect(8, 52, VW - 16, CH - 70)
        pygame.draw.rect(surf, (6, 10, 18), r)
        pygame.draw.rect(surf, RED if bad else col, r, 3)
        title = MINI_TITLE[o.kind]
        f.text(surf, title, 16, col, (VW // 2, r.y + 12), "tc")
        if o.kind=="hack":
            strip = surf.subsurface((0,160,VW,180))
            self.draw_hack(strip,o,t)
            f.text(surf,"FOLLOW THE ARROWS WITH FIRE BUTTONS",8,GREY,(VW//2,390),"mc")
        elif o.kind in remote_ops.ROMS or o.kind=="vintage":
            remote_art.panel(self,surf,o.board,t)
            if o.hacker and o.hacker.since_hit<1.2 and not isinstance(o.g,G.Academy):
                pygame.draw.rect(surf,RED,r,4)
                f.text(surf,"UNDER ATTACK",8,RED,(VW//2,485),"mc")
        elif o.kind in drills.CATALOG:
            drill_art.panel(self,surf,o,t)
        elif o.kind == "math":
            self.mini_math(surf, o, r, t)
        elif o.kind == "memory":
            self.mini_memory(surf, o, r, t)
        elif o.kind == "slide":
            self.mini_slide(surf, o, r, t)
        else:
            self.mini_maze(surf, o, r, t)
        bail = min(1.0, o.bail / 0.8)
        footer = "HOLD ACTION TO QUIT"
        if not isinstance(o.g,G.Academy) and o.hacker:
            key = "KP ." if o.hacker.i else "O"
            footer = ("LB / "+key+"  "+("CLOSE HQ" if o.radio else "RADIO HQ")+"    "+footer)
            if o.radio:
                self.radio_tip(surf,o,t)
        f.text(surf, "QUITTING..." if bail else footer,8,RED if bail else CYAN,(VW//2,r.bottom-16),"tc")
        if bail > 0:
            pygame.draw.rect(surf, RED, (r.x + 20, r.bottom - 6, int((r.w - 40) * bail), 3))

    def radio_tip(self,surf,o,t):
        # Replace only the title, keeping the working puzzle visible and live.
        f = self.fonts
        rect = pygame.Rect(9,5,VW-18,81)
        surf.fill((6,23,37),rect)
        pygame.draw.rect(surf,CYAN,rect,2)
        for j in range(5):
            h = 3+int(9*abs(math.sin(t*7+j)))
            surf.fill(GREEN,(23+4*j,23-h,2,h))
        f.text(surf,"HQ  /  FIELD TIP",10,CYAN,(52,12))
        f.text(surf,MINI_TITLE[o.kind],8,GREY,(VW-20,13),"tr")
        lines = self.wrap(G.lesson_info(o.kind)[1].upper(),31)
        for i,line in enumerate(lines):
            f.text(surf,line,12,WHITE,(VW//2,31+i*16),"tc")

    def pad_arrow(self, surf, d, cx, cy, size, col, fill=None):
        box = pygame.Rect(cx - size, cy - size, size * 2, size * 2)
        if fill:
            pygame.draw.rect(surf, fill, box)
        pygame.draw.rect(surf, col, box, 3)
        self.arrow(surf, d, cx, cy, col)

    def mini_math(self, surf, o, r, t):
        f = self.fonts
        col = KIND_COL["math"]
        for i in range(o.need):
            x = VW // 2 - o.need * 12 + i * 24 + 6
            pygame.draw.rect(surf, col if i < o.streak else (30, 44, 40), (x, r.y + 44, 16, 10))
            pygame.draw.rect(surf, WHITE, (x, r.y + 44, 16, 10), 1)
        k = max(0.0, o.t / o.tmax)
        pygame.draw.rect(surf, (30, 30, 50), (r.x + 20, r.y + 64, r.w - 40, 8))
        pygame.draw.rect(surf, RED if k < 0.3 else YELLOW, (r.x + 20, r.y + 64, int((r.w - 40) * k), 8))
        f.text(surf, o.q + " = ?", 32, WHITE, (VW // 2, r.y + 96), "tc")
        cy = r.y + 270
        for d, v in o.choices.items():
            dx, dy = self.PAD_POS[d]
            cx = VW // 2 + dx * 118
            y = cy + dy * 84
            box = pygame.Rect(cx - 52, y - 28, 104, 56)
            pygame.draw.rect(surf, (14, 24, 28), box)
            pygame.draw.rect(surf, col, box, 2)
            self.arrow(surf, d, box.x + 14, y, col)
            f.text(surf, str(v), 16, WHITE, (box.x + 30, y), "ml")
        f.text(surf, "PRESS THE MATCHING FIRE BUTTON", 8, GREY, (VW // 2, r.bottom - 56), "tc")

    def mini_memory(self, surf, o, r, t):
        f = self.fonts
        col = KIND_COL["memory"]
        for i in range(o.rounds):
            x = VW // 2 - o.rounds * 12 + i * 24 + 6
            pygame.draw.rect(surf, col if i < o.round else (44, 38, 28), (x, r.y + 44, 16, 10))
            pygame.draw.rect(surf, WHITE, (x, r.y + 44, 16, 10), 1)
        msg = {"show": "WATCH THE SIGNAL...", "input": "YOUR TURN! %d/%d" % (o.idx, len(o.seq)), "ok": "GOOD! NEXT ROUND", "fail": "WRONG! WATCH AGAIN"}[o.state]
        f.text(surf, msg, 8, YELLOW if o.state != "fail" else RED, (VW // 2, r.y + 72), "tc")
        cy = r.y + 250
        for d, (dx, dy) in self.PAD_POS.items():
            lit = o.lit == d
            c1 = (255, 240, 160) if lit else shade(col, 0.55)
            self.pad_arrow(surf, d, VW // 2 + dx * 90, cy + dy * 90, 34, c1 if not lit else WHITE, fill=c1 if lit else (30, 26, 18))
        f.text(surf, "REPEAT IT WITH THE FIRE BUTTONS", 8, GREY, (VW // 2, r.bottom - 56), "tc")


    # ---- sliding puzzle pictures (drawn in code, 96x96 pixel art scaled up) ----------------------------------------
    def picture(self, idx):
        key = ("ui", "pic", idx)
        s = self.cache.get(key)
        if s is not None:
            return s
        rng = random.Random(40 + idx)
        b = pygame.Surface((96, 96))
        P = pygame.draw
        if idx == 0:        # rocket over a planet
            for y in range(96):
                b.fill((14 + y // 6, 10 + y // 9, 52 + y // 3), (0, y, 96, 1))
            for _ in range(30):
                b.fill((255, 255, 220), (rng.randrange(96), rng.randrange(70), 1, 1))
            P.circle(b, (230, 120, 60), (20, 96), 34)
            P.circle(b, (250, 160, 90), (20, 96), 34, 3)
            for k in range(3):
                P.line(b, (190, 90, 50), (0, 72 + k * 8), (44, 70 + k * 8), 2)
            P.polygon(b, (255, 90, 90), [(48, 10), (59, 30), (37, 30)])
            P.rect(b, (240, 244, 255), (37, 30, 22, 34))
            P.rect(b, (170, 180, 210), (51, 30, 8, 34))
            P.circle(b, (80, 210, 250), (48, 42), 6)
            P.circle(b, (255, 255, 255), (46, 40), 2)
            P.polygon(b, (255, 90, 90), [(37, 52), (26, 72), (37, 66)])
            P.polygon(b, (255, 90, 90), [(59, 52), (70, 72), (59, 66)])
            P.polygon(b, (255, 210, 70), [(41, 64), (55, 64), (48, 88)])
            P.polygon(b, (255, 140, 40), [(44, 64), (52, 64), (48, 78)])
            P.circle(b, (190, 200, 230), (80, 18), 9)
            P.circle(b, (150, 160, 200), (77, 16), 2)
            P.circle(b, (150, 160, 200), (83, 22), 3)
        elif idx == 1:      # friendly alien
            for y in range(96):
                b.fill((30, 70 + y // 3, 90 + y // 4), (0, y, 96, 1))
            for _ in range(14):
                P.circle(b, (50, 110, 130), (rng.randrange(96), rng.randrange(96)), rng.randrange(2, 6))
            P.line(b, (80, 220, 90), (34, 22), (26, 6), 3)
            P.line(b, (80, 220, 90), (62, 22), (70, 6), 3)
            P.circle(b, (255, 90, 160), (26, 6), 5)
            P.circle(b, (255, 90, 160), (70, 6), 5)
            P.ellipse(b, (90, 220, 100), (14, 18, 68, 70))
            P.ellipse(b, (140, 255, 150), (22, 22, 40, 24))
            for ex in (36, 60):
                P.ellipse(b, (10, 10, 30), (ex - 11, 38, 22, 28))
                P.circle(b, (255, 255, 255), (ex - 4, 44), 4)
            P.arc(b, (10, 40, 20), (32, 62, 32, 20), 3.6, 5.8, 3)
            for sx, sy in ((22, 60), (74, 56), (28, 78), (68, 76)):
                P.circle(b, (60, 180, 80), (sx, sy), 3)
        elif idx == 2:      # ringed planet and moon
            b.fill((10, 8, 30))
            for _ in range(40):
                c = rng.choice(((255, 255, 255), (180, 200, 255), (255, 220, 160)))
                b.fill(c, (rng.randrange(96), rng.randrange(96), 1, 1))
            P.circle(b, (130, 80, 200), (48, 48), 26)
            for k, col in enumerate(((160, 110, 230), (110, 60, 180), (170, 120, 240), (100, 50, 170))):
                P.line(b, col, (24, 34 + k * 9), (72, 34 + k * 9), 5)
            P.circle(b, (130, 80, 200), (48, 48), 26, 2)
            P.ellipse(b, (255, 200, 90), (6, 38, 84, 22), 4)
            P.arc(b, (130, 80, 200), (22, 22, 52, 52), 3.3, 6.1, 5)
            P.circle(b, (200, 210, 230), (80, 80), 9)
            P.circle(b, (160, 170, 200), (77, 78), 2)
            P.circle(b, (160, 170, 200), (83, 83), 2)
        else:               # big bug on the grass
            for y in range(96):
                b.fill((40 + y // 8, 110 + y // 6, 50), (0, y, 96, 1))
            for _ in range(40):
                b.fill((70, 160, 70), (rng.randrange(96), rng.randrange(96), 2, 4))
            for k in range(3):
                for sd in (-1, 1):
                    P.line(b, (110, 30, 30), (48 + sd * 12, 46 + k * 10), (48 + sd * 36, 36 + k * 16), 4)
            P.ellipse(b, (215, 70, 60), (28, 30, 40, 54))
            P.ellipse(b, (120, 30, 30), (36, 48, 24, 28))
            P.circle(b, (230, 90, 80), (48, 28), 13)
            P.circle(b, (255, 255, 120), (42, 26), 4)
            P.circle(b, (255, 255, 120), (54, 26), 4)
            P.circle(b, (20, 10, 10), (42, 26), 1)
            P.circle(b, (20, 10, 10), (54, 26), 1)
            P.line(b, (255, 235, 200), (40, 16), (34, 8), 3)
            P.line(b, (255, 235, 200), (56, 16), (62, 8), 3)
        s = pygame.transform.scale(b, (288, 288))
        self.cache[key] = s
        return s

    def mini_slide(self, surf, o, r, t):
        f = self.fonts
        col = KIND_COL["slide"]
        pic = self.picture(o.pic)
        thumb = pygame.transform.scale(pic, (66, 66))
        surf.blit(thumb, (r.x + 18, r.y + 40))
        pygame.draw.rect(surf, col, (r.x + 18, r.y + 40, 66, 66), 2)
        f.text(surf, "TARGET", 8, GREY, (r.x + 92, r.y + 50))
        f.text(surf, "MOVES %d" % o.moves, 8, WHITE, (r.x + 92, r.y + 72))
        cs = 96
        ox = r.centerx - cs * 3 // 2
        oy = r.y + 118
        pygame.draw.rect(surf, (10, 14, 22), (ox - 4, oy - 4, cs * 3 + 8, cs * 3 + 8))
        for i, v in enumerate(o.tiles):
            x, y = ox + (i % 3) * cs, oy + (i // 3) * cs
            if v == 8 and o.won <= 0:
                pygame.draw.rect(surf, (20, 26, 40), (x + 2, y + 2, cs - 4, cs - 4))
                # one triangle per neighbouring tile, sitting on its side of the gap
                mid = cs // 2
                for d, (dx, dy) in G.DIR_VEC.items():
                    if 0 <= i % 3 - dx < 3 and 0 <= i // 3 - dy < 3:
                        reach = 27 + int(t * 3) % 2 * 3
                        self.arrow(surf, d, x + mid - dx * reach, y + mid - dy * reach, col)
                continue
            surf.blit(pic, (x, y), ((v % 3) * cs, (v // 3) * cs, cs, cs))
            if o.won <= 0:
                pygame.draw.rect(surf, (10, 8, 20), (x, y, cs, cs), 2)
                f.text(surf, str(v + 1), 8, WHITE, (x + 6, y + 6))
        pygame.draw.rect(surf, GREEN if o.won > 0 else col, (ox - 4, oy - 4, cs * 3 + 8, cs * 3 + 8), 3)
        f.text(surf, "PRESS A DIRECTION: SLIDE A TILE THAT WAY", 8, GREY, (VW // 2, r.bottom - 38), "tc")

    def mini_maze(self, surf, o, r, t):
        f = self.fonts
        col = KIND_COL["maze"]
        k = max(0.0, o.t / o.limit)
        pygame.draw.rect(surf, (30, 30, 50), (r.x + 20, r.y + 44, r.w - 40, 8))
        pygame.draw.rect(surf, RED if k < 0.3 else YELLOW, (r.x + 20, r.y + 44, int((r.w - 40) * k), 8))
        cs = min(34, (r.w - 24) // o.cols, (r.h - 130) // o.rows)
        ox = r.centerx - o.cols * cs // 2
        oy = r.y + 64
        pygame.draw.rect(surf, (12, 20, 26), (ox, oy, o.cols * cs, o.rows * cs))
        wall = (80, 100, 130)
        for y in range(o.rows):
            for x in range(o.cols):
                op = o.open[(x, y)]
                px, py = ox + x * cs, oy + y * cs
                if "r" not in op:
                    pygame.draw.line(surf, wall, (px + cs, py), (px + cs, py + cs), 2)
                if "d" not in op:
                    pygame.draw.line(surf, wall, (px, py + cs), (px + cs, py + cs), 2)
        pygame.draw.rect(surf, wall, (ox, oy, o.cols * cs, o.rows * cs), 2)
        h = cs // 2
        pts = [(ox + x * cs + h, oy + y * cs + h) for x, y in o.path]
        if len(pts) > 1:
            pygame.draw.lines(surf, shade(col, 0.6), False, pts, 6)
            pygame.draw.lines(surf, col, False, pts, 2)
        ex, ey = ox + (o.cols - 1) * cs + h, oy + (o.rows - 1) * cs + h
        pygame.draw.rect(surf, (255, 230, 80) if int(t * 4) % 2 else (255, 150, 40), (ex - h + 3, ey - h + 3, cs - 6, cs - 6))
        f.text(surf, "IN", 8, col, (ox + 2, oy - 11))
        f.text(surf, "OUT", 8, YELLOW, (ox + o.cols * cs, oy + o.rows * cs + 4), "tr")
        px, py = pts[-1]
        pygame.draw.circle(surf, WHITE, (px, py), max(4, cs // 3))
        pygame.draw.circle(surf, col, (px, py), max(4, cs // 3), 2)
        f.text(surf, "STICK OR FIRE BUTTONS: ROUTE IT TO OUT", 8, GREY, (VW // 2, r.bottom - 40), "tc")

    # ---- middle strip -----------------------------------------------------------------------------------------------
    def draw_mid(self, c, g, t):
        f = self.fonts
        x0 = VW
        pygame.draw.rect(c, (8, 6, 24), (x0, 0, MIDW, CH))
        pygame.draw.line(c, CYAN, (x0, 0), (x0, CH), 2)
        pygame.draw.line(c, CYAN, (x0 + MIDW - 1, 0), (x0 + MIDW - 1, CH), 2)
        if g.ex_state!="open":
            f.text(c, "PLANET", 8, GREY, (x0 + MIDW // 2, 8), "tc")
            f.text(c, g.pname, 8, YELLOW, (x0 + MIDW // 2, 22), "tc")
        self.draw_map(c,g,t,x0+6,40)
        self.draw_mission_strip(c,g,x0,40+self.mm.get_height()+10)

    def draw_map(self,c,g,t,mx,my):
        if g.station:
            if self.mm_key != (g.level, g.pname, g.seed, False):
                self.build_minimap(g)
            return station_art.map_view(self,c,g,t,mx,my)
        f = self.fonts
        if self.mm_key != (g.level, g.pname, g.seed, ecology.flood_active(g)):
            self.build_minimap(g)
        mm = self.mm
        c.blit(mm, (mx, my))
        k = mm.get_width() / g.W
        for job,a,b,_ in g.changes:
            pygame.draw.rect(c,(97,172,153),(mx+a*k-1,my+b*k-1,3,3))
        for job in g.objs:
            if job.kind=="bridge":
                a,b=mx+job.x*k,my+job.y*k
                pygame.draw.rect(c,(20,11,33),(a-115*k,my,230*k,mm.get_height()))
                if job.done or job.phase=="built":pygame.draw.line(c,YELLOW,(a-115*k,b),(a+115*k,b),2)
        if any(p.n("scanner") for p in g.players):
            for x,y,_ in g.salvage.pods:
                u,v = round(mx+x*k),round(my+y*k)
                pygame.draw.polygon(c,YELLOW,[(u,v-4),(u+4,v),(u,v+4),(u-4,v)],2)
        # extraction
        ex = (mx + g.ex[0] * k, my + g.ex[1] * k)
        ecol = {"locked": (120, 124, 150)}.get(g.ex_state, CYAN if g.ex_state == "ready" else RED if g.ex_state == "countdown" else GREEN)
        pygame.draw.circle(c, ecol, ex, 6, 2)
        f.text(c, "X", 8, ecol, (ex[0] + 1, ex[1] - 4), "tc", shadow=False)
        # objectives
        for kind, x, y in g.objective_points():
            ox, oy = int(mx + x * k), int(my + y * k)
            col = KIND_COL[kind]
            blink = int(t * 3) % 2 == 0
            if kind in G.BOSSES:
                pygame.draw.circle(c, col, (ox, oy), 5)
                pygame.draw.circle(c, WHITE, (ox, oy), 5, 1)
            elif kind in ("nests", "towers"):
                pygame.draw.circle(c, col, (ox, oy), 3)
            elif kind == "samples":
                pygame.draw.polygon(c, col, [(ox, oy - 3), (ox + 3, oy), (ox, oy + 3), (ox - 3, oy)])
            else:
                pygame.draw.rect(c, col, (ox - 3, oy - 3, 7, 7))
                if blink:
                    pygame.draw.rect(c, WHITE, (ox - 3, oy - 3, 7, 7), 1)
        # hunting enemies near players
        for e in g.enemies:
            if e.kind == "nest" or (e.pack and not e.pack.trig):
                continue
            for p in g.players:
                if p.alive and abs(e.x - p.x) < 600 and abs(e.y - p.y) < 600:
                    c.fill((255, 60, 60), (int(mx + e.x * k), int(my + e.y * k), 2, 2))
                    break
        # views + players
        width,height = SINGLE_SIZE if single_view(g) else (VW,CH)
        for p in g.players:
            if not p.cpu:
                cx, cy = self.camera(g, p)
                r = pygame.Rect(mx + cx*k, my + cy*k, width*k, height*k)
                pygame.draw.rect(c, shade(PCOL[p.i], 0.9), r.clip(mm.get_rect(topleft=(mx,my))), 1)
            if p.alive:
                pygame.draw.circle(c, PCOL[p.i], (mx + p.x * k, my + p.y * k), 3)
                pygame.draw.circle(c, WHITE, (mx + p.x * k, my + p.y * k), 3, 1)
            else:
                x,y = round(mx+p.x*k), round(my+p.y*k)
                color = GREEN if p.respawn else RED
                c.fill(color,(x-4,y-1,9,3))
                c.fill(color,(x-1,y-4,3,9))
    def draw_mission_strip(self,c,g,x0,y):
        f = self.fonts
        ecol = {"locked":GREY, "ready":CYAN, "countdown":RED}.get(g.ex_state,GREEN)
        f.text(c, "OBJECTIVES", 8, MAGENTA, (x0 + MIDW // 2, y), "tc")
        y += 16
        for o in g.objs:
            col = (110, 255, 130) if o.done else KIND_COL[o.kind]
            pygame.draw.rect(c, col, (x0 + 8, y + 1, 6, 6))
            f.text(c, G.OBJ_LABEL[o.kind], 8, col if not o.done else (110, 255, 130), (x0 + 18, y))
            st = "GO" if g.secrets.waiting and o is g.secrets.target else o.status()
            if st:
                f.text(c, st, 8, (170, 176, 210) if not o.done else (110, 255, 130), (x0 + 18, y + 10))
            y += 24 if len(g.objs) <= 6 else 19
        # extraction status
        lab = {"locked": "LOCKED", "ready": "READY!", "countdown": "%d" % max(0, int(g.ex_t + 0.99)), "landing": "LANDING", "open": "BOARD!", "liftoff": "GO!", "escape": "TO PAD"}[g.ex_state] if g.ex_state in ("locked", "ready", "countdown", "landing", "open", "liftoff", "escape") else ""
        f.text(c, "EXTRACT", 8, CYAN, (x0 + 8, y + 2))
        f.text(c, lab, 8, ecol, (x0 + 8, y + 14))
        # score block at bottom
        by = CH - 112
        f.text(c, "SCORE", 8, GREY, (x0 + MIDW // 2, by), "tc")
        f.text(c, str(g.score), 8, WHITE, (x0 + MIDW // 2, by + 12), "tc")
        m = g.mult
        f.text(c, "COMBO x%d" % m, 8, YELLOW if m > 1 else GREY, (x0 + MIDW // 2, by + 32), "tc")
        pygame.draw.rect(c, (30, 30, 60), (x0 + 12, by + 46, MIDW - 24, 5))
        if g.combo_t > 0:
            pygame.draw.rect(c, YELLOW, (x0 + 12, by + 46, int((MIDW - 24) * min(1.0, g.combo_t / 3.4)), 5))
        f.text(c, "REINF", 8, GREY, (x0 + 8, by + 60))
        for i in range(min(9, g.reinf)):
            pygame.draw.rect(c, (90, 200, 255), (x0 + 8 + i * 11, by + 74, 8, 10))
        f.text(c, "LV %d" % g.level, 8, GREY, (x0 + 8, by + 92))

    # ---- single human view --------------------------------------------------
    def hud_card(self,c,x,y,w,h,color):
        key = ("ui","card",w,h,color)
        if key not in self.cache:
            panel = S(w,h)
            panel.fill((6,9,24,212))
            pygame.draw.rect(panel,(*shade(color,.45),255),panel.get_rect(),1)
            panel.fill(color,(0,0,3,h))
            self.cache[key] = panel
        c.blit(self.cache[key],(x,y))

    def single_arrow(self,c,g,p,cx,cy):
        if g.station:
            return
        points = [("ex",*g.ex)] if g.ex_state!="locked" else g.objective_points()
        if not points or p.hack:
            return
        kind,x,y = min(points,key=lambda a:(a[1]-p.x)**2+(a[2]-p.y)**2)
        w,h = SINGLE_SIZE
        if cx+6<x<cx+w-6 and cy+6<y<cy+h-6:
            return
        dx,dy = x-cx-w/2,y-cy-h/2
        # Intersect the bearing with the safe area between the HUD cards.
        length = math.hypot(dx,dy) or 1
        dx,dy = dx/length,dy/length
        k = min((CW/2-24)/max(abs(dx),.001),(CH/2-46)/max(abs(dy),.001))
        u,v = CW/2+dx*k,CH/2+dy*k
        if v<214 or v>320:
            u = max(264,min(CW-226,u))
        pts = [(u+dx*13,v+dy*13),(u-dx*9+dy*10,v-dy*9-dx*10),
               (u-dx*9-dy*10,v-dy*9+dx*10)]
        pygame.draw.polygon(c,CYAN if kind=="ex" else KIND_COL[kind],pts)
        pygame.draw.polygon(c,DARK,pts,2)

    def draw_single(self,c,g,t):
        p = g.players[0]
        cx,cy = self.draw_world(self.single_world,g,p,t)
        pygame.transform.scale(self.single_world,(CW,CH),c)
        f = self.fonts
        d = pygame.draw
        if p.flash>0:
            d.rect(c,RED,c.get_rect(),6)
        self.single_arrow(c,g,p,cx,cy)
        # Move corner cards to the opposite side when the camera reaches a
        # world boundary. Never let a fixed HUD panel cover the player.
        focus = p if p.alive else next((q for q in g.players if q.alive),p)
        px = (focus.x-cx)*CW/SINGLE_SIZE[0]
        py = (focus.y-cy)*CH/SINGLE_SIZE[1]
        left = 12
        hy = 175 if px<275 and py<145 else 12
        sy = 310 if px<275 and py>405 else 444
        self.hud_card(c,left,hy,230,100 if g.n==2 else 78,PCOL[0])
        x = left+12
        f.text(c,"P1",12,PCOL[0],(x,hy+12))
        d.rect(c,(66,28,48),(x+33,hy+12,125,12))
        d.rect(c,GREEN if p.hp>35 else RED,(x+33,hy+12,int(125*max(0,p.hp)/p.mhp),12))
        f.text(c,str(math.ceil(max(0,p.hp))),12,WHITE,(left+218,hy+12),"tr")
        wp = G.WEAPONS[p.weapon]
        f.text(c,wp["name"],12,wp["col"],(x,hy+34))
        ammo = str(p.ammo) if p.weapon!="blaster" and not g.salvage.ammo else "INF"
        f.text(c,ammo,12,WHITE,(x+136,hy+34),"tr")
        f.text(c,f"G x{p.grenades}",8,YELLOW,(left+218,hy+36),"tr")
        f.text(c,"QUEUE",8,GREY,(x,hy+57))
        for i in range(min(7,p.slots())):
            u = x+52+i*22
            d.rect(c,(54,71,100),(u,hy+53,19,15),1)
            if i<len(p.queue):
                weapon = G.WEAPONS[p.queue[i][0]]
                f.text(c,weapon["name"][0],8,weapon["col"],(u+9,hy+61),"mc")
        if g.n==2:
            buddy = g.players[1]
            f.text(c,"CPU",8,PCOL[1],(x,hy+79))
            d.rect(c,(69,40,39),(x+34,hy+79,124,8))
            d.rect(c,PCOL[1],(x+34,hy+79,int(124*max(0,buddy.hp)/buddy.mhp),8))
            f.text(c,"UP" if buddy.alive else "DOWN",8,WHITE,(left+218,hy+79),"tr")
        self.hud_card(c,left,sy,230,63,YELLOW)
        f.text(c,f"{g.score:07d}",16,WHITE,(x,sy+10))
        f.text(c,f"x{g.mult}",12,YELLOW,(left+218,sy+12),"tr")
        d.rect(c,(54,49,70),(x,sy+33,206,4))
        d.rect(c,YELLOW,(x,sy+33,int(206*min(1,max(0,g.combo_t/3.4))),4))
        f.text(c,f"KILLS {p.kills}   REINF {g.reinf}",8,WHITE,(x,sy+46))
        if self.mm_key != (g.level, g.pname, g.seed, ecology.flood_active(g)):
            self.build_minimap(g)
        map_x,my = CW-12-MIDW,12
        if px>785 and py<60+self.mm.get_height()+34:
            map_x,my = left,132
        self.hud_card(c,map_x,my,MIDW,self.mm.get_height()+34,CYAN)
        f.text(c,f"{g.level:02d} {g.pname}",8,CYAN,(map_x+60,my+13),"mc")
        self.draw_map(c,g,t,map_x+6,my+25)
        h = 50+len(g.objs)*16
        obj_x,y = CW-12-194,507-h
        if px>710 and py>y-40:
            obj_x,y = left,425-h
        self.hud_card(c,obj_x,y,194,h,MAGENTA)
        done = sum(o.done for o in g.objs)
        f.text(c,f"OBJECTIVES    {done}/{len(g.objs)}",8,MAGENTA,(obj_x+12,y+10))
        for i,o in enumerate(g.objs):
            v = y+28+i*16
            color = GREEN if o.done else KIND_COL[o.kind]
            d.rect(c,color,(obj_x+12,v+1,6,6))
            f.text(c,G.OBJ_LABEL[o.kind],8,color,(obj_x+24,v))
            f.text(c,"DONE" if o.done else "GO" if g.secrets.waiting and o is g.secrets.target else o.status(),8,WHITE,(obj_x+183,v),"tr")
        lab = f"{math.ceil(g.ex_t)}s" if g.ex_state=="countdown" else "TO PAD" if g.ex_state=="escape" else g.ex_state.upper()
        if g.ex_state=="open":
            lab = "IN RING" if g.on_boarding_pad(p) else "BOARD!"
        f.text(c,"EXTRACT",8,CYAN,(obj_x+12,y+h-16))
        f.text(c,lab,8,GREY if g.ex_state=="locked" else YELLOW,(obj_x+183,y+h-16),"tr")
        if g.ex_state=="countdown":
            self.hud_card(c,CW//2-88,10,176,29,RED)
            f.text(c,("EVAC %ds"%math.ceil(g.hive.time_left) if g.hive and g.hive.done else "SHIP IN "+lab),12,WHITE,(CW//2,25),"mc")
        self.gear_status(c,g,p,CW//2,497)
        # Reuse normal terminal, prompt and reinforcement layouts at native scale.
        self.draw_interaction(c.subsurface(((CW-VW)//2,0,VW,CH)),g,p,t)

    def draw(self, c, g, t):
        self.theme(g.theme)
        c.fill(DARK)
        if g.cine:
            cannon_art.cutscene(self, c, g, g.cine)
            return
        if g.dive:
            if g.dive.stage=="secret":return secret_art.draw(self,c,g.dive)
            if g.dive.stage=="tomb":return tomb_art.draw(self,c,g.dive,t)
            if g.dive.stage=="train":return train_art.draw(self,c,g.dive,t)
            if g.dive.stage=="realm":return nightgate_art.draw(self,c,g.dive,t)
            core_art.draw(self,c,g.dive,t)
            return
        if g.phase == "intro":
            self.draw_world(self.single_world, g, g.players[0], t)
            landing.present(self, c, g)
            return
        if g.ex_state == "liftoff":
            self.draw_world(self.departure,g,g.players[0],t)
            pygame.transform.scale(self.departure,(CW,CH),c)
            bars = int(30*min(1,g.ex_clock/.45))
            c.fill(DARK,(0,0,CW,bars))
            c.fill(DARK,(0,CH-bars,CW,bars))
            if g.phase=="gameover":
                self.fonts.text(c,"EXTRACTION MISSED",16,RED,(CW//2,15),"mc")
            return
        if single_view(g):
            self.draw_single(c,g,t)
        else:
            for i,p in enumerate(g.players):
                x = 0 if i == 0 else RIGHT_X
                self.draw_view(c.subsurface((x, 0, VW, CH)), g, p, t)
            self.draw_mid(c,g,t)
        if g.ex_state=="open":
            left = g.boarding_seconds
            color = RED if left<=5 else YELLOW if left<=10 else GREEN
            if single_view(g):
                self.hud_card(c,CW//2-132,7,264,30,color)
                self.fonts.text(c,f"LIFTOFF IN {left:02}s",14,color,(CW//2,22),"mc")
            else:
                self.fonts.text(c,"LIFTOFF",10,WHITE,(CW//2,9),"mc")
                self.fonts.text(c,f"{left:02}s",18,color,(CW//2,27),"mc")
        # banner
        if g.banner_t and not single_view(g) and any(p.hack for p in g.players):
            # Keep alerts between the terminals so neither player's puzzle is obscured.
            lines = self.wrap(g.banner_t[0],13)
            rect = pygame.Rect(VW+3,58,MIDW-6,16+13*len(lines))
            c.fill((6,4,18),rect)
            pygame.draw.rect(c,YELLOW,rect,1)
            for i,line in enumerate(lines):
                self.fonts.text(c,line,8,YELLOW,(CW//2,68+i*13),"tc")
        elif g.banner_t and not (single_view(g) and g.players[0].hack):
            text, left, tot = g.banner_t
            a = min(1.0, left / 0.4, (tot - left) / 0.2 + 0.2)
            size = (12 if len(text)<=31 else 8) if single_view(g) else 16
            w = len(text) * size + 40
            r = pygame.Rect(CW // 2 - w // 2, 60, w, 40)
            if w > CW - 40:
                w = CW - 40
            pygame.draw.rect(c, (6, 4, 18), r)
            pygame.draw.rect(c, YELLOW, r, 2)
            self.fonts.text(c, text, size, YELLOW, r.center, "mc")
        if g.phase=="play" and g.weather.phase!="clear":
            self.weather_banner(c,g)

    def draw_summary(self, c, g, t):
        self.debrief.draw(self,c,g)

    def wrap(self, text, n):
        out, cur = [], ""
        for w in text.split():
            if cur and len(cur) + 1 + len(w) > n:
                out.append(cur)
                cur = w
            else:
                cur = (cur + " " + w) if cur else w
        if cur:
            out.append(cur)
        return out

    def draw_upgrade(self, c, g, cursors, t):
        self.approach.draw(self,c,g,cursors)


TAU_ = math.pi * 2
