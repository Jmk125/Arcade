"""Redline GP's pictures, all drawn in code: the road seen from behind your car, and everything beside it.

`road(surface, race, car)` fills whatever surface it is given, so two players can each have half a screen.
"""
import math
import random

import pygame
import race_art as style

from rules import HALF, SEG

W, H = 480, 270
BACK = 6.0              # how far the camera sits behind your car
HIGH = 2.4              # and above the road
DRAW = 170              # slices of road drawn ahead
NEAR = 1.0

INK, WHITE = (16, 14, 26), (246, 246, 240)
GRASS = ((64, 156, 70), (56, 142, 62))
TARMAC = ((79, 79, 99), (76, 76, 96))
KERB = ((230, 50, 50), (240, 240, 236))
HAZE = (168, 208, 236)

# how each circuit looks
THEMES = {
    "harbour": {"sky": ((60, 130, 224), (168, 208, 236)), "far": (112, 150, 190), "near": (76, 130, 108),
                "grass": GRASS, "tarmac": TARMAC, "haze": HAZE, "plants": ("tree", "tree"), "thick": 0.62,
                "clouds": True, "stars": False},
    "dust": {"sky": ((96, 150, 214), (250, 214, 160)), "far": (190, 120, 96), "near": (204, 146, 92),
             "grass": ((214, 172, 108), (204, 160, 98)), "tarmac": ((104, 88, 98), (101, 85, 95)),
             "haze": (244, 212, 168), "plants": ("cactus", "rock"), "thick": 0.3, "clouds": False, "stars": False},
    "pines": {"sky": ((110, 140, 176), (190, 204, 214)), "far": (104, 124, 148), "near": (52, 92, 80),
              "grass": ((48, 112, 70), (42, 100, 64)), "tarmac": TARMAC, "haze": (176, 192, 204),
              "plants": ("pine", "pine"), "thick": 0.92, "clouds": True, "stars": False},
    "neon": {"sky": ((10, 8, 34), (70, 36, 92)), "far": (40, 30, 70), "near": (24, 20, 46),
             "grass": ((30, 40, 58), (26, 34, 50)), "tarmac": ((48, 44, 77), (45, 41, 74)),
             "haze": (60, 36, 86), "plants": ("lamp", "tower"), "thick": 0.45, "clouds": False, "stars": True},
}

_cache = {}


def _scaled(key, image, w, h):
    w, h = max(1, w), max(1, h)
    k = (key, w, h)
    s = _cache.get(k)
    if s is None:
        if len(_cache) > 900:
            _cache.clear()
        s = _cache[k] = pygame.transform.scale(image, (w, h))
    return s


def _blank(w, h):
    return pygame.Surface((w, h), pygame.SRCALPHA)


# ---- cars ---------------------------------------------------------------------------------------------
make_car = style.car


def _cactus():
    s = _blank(44, 80)
    green, light = (60, 122, 72), (88, 150, 88)
    pygame.draw.rect(s, green, (17, 6, 11, 74), border_radius=5)
    pygame.draw.rect(s, green, (3, 28, 9, 24), border_radius=4)
    pygame.draw.rect(s, green, (3, 44, 18, 9), border_radius=4)
    pygame.draw.rect(s, green, (33, 16, 9, 24), border_radius=4)
    pygame.draw.rect(s, green, (24, 32, 18, 9), border_radius=4)
    pygame.draw.rect(s, light, (20, 10, 3, 66))
    for x,y,h in [(18,12,64),(9,31,18),(38,18,17)]:
        pygame.draw.line(s,(28,78,60),(x+5,y),(x+5,y+h),2)
        pygame.draw.line(s,(145,191,81),(x-3,y),(x-3,y+h),2)
        for j in range(y+5,y+h,10):pygame.draw.line(s,(250,200,119),(x,j),(x+1,j-1))
    pygame.draw.circle(s,(251,72,76),(22,7),4)
    return s


def _board(words, back, front):
    s = _blank(132, 58)
    pygame.draw.rect(s, (70, 72, 82), (16, 36, 6, 22))
    pygame.draw.rect(s, (70, 72, 82), (110, 36, 6, 22))
    pygame.draw.rect(s, back, (0, 0, 132, 40))
    pygame.draw.rect(s, WHITE, (0, 0, 132, 40), 3)
    f = pygame.font.Font(None, 30)
    t = f.render(words, False, front)
    s.blit(t, t.get_rect(center=(66, 21)))
    return s


def _stand():
    s = _blank(190, 100)
    rng = random.Random(4)
    pygame.draw.rect(s, (96, 98, 112), (0, 22, 190, 78))
    pygame.draw.polygon(s, (200, 56, 60), [(0, 24), (190, 24), (178, 4), (12, 4)])
    for row in range(5):
        y = 34 + row * 11
        pygame.draw.rect(s, (70, 72, 86), (4, y + 6, 182, 3))
        for x in range(8, 182, 7):
            if rng.random() < 0.85:
                colour = rng.choice(((250, 220, 80), (80, 170, 250), (240, 90, 90), (240, 240, 240), (120, 220, 130)))
                pygame.draw.rect(s, colour, (x, y, 5, 6))
                pygame.draw.rect(s, (224, 176, 136), (x + 1, y - 3, 3, 3))
    return s


def _marker(number):
    s = _blank(34, 40)
    pygame.draw.rect(s, (80, 82, 90), (15, 24, 4, 16))
    pygame.draw.rect(s, WHITE, (0, 0, 34, 26))
    t = pygame.font.Font(None, 26).render(number, False, INK)
    s.blit(t, t.get_rect(center=(17, 14)))
    return s


class Scenery:
    """What stands where round one lap: slice number -> [(picture, metres from the middle, metres wide)]."""

    def __init__(self, track, theme):
        self.images = {
            "tree": style.palm(), "pine": style.pine(), "stand": _stand(),
            "cactus": _cactus(), "rock": style.mesa(), "lamp": style.lamp(), "tower": style.tower(),
            "redline": _board("REDLINE", (200, 36, 44), WHITE),
            "kane": _board("KANE OIL", (28, 28, 34), (240, 70, 70)),
            "tyres": _board("GRIPTEC", (250, 210, 40), INK),
            "cola": _board("FIZZ UP", (40, 110, 220), WHITE),
            "50": _marker("50"), "100": _marker("100"),
        }
        rng = random.Random(21)
        self.at = {}
        for i in range(0, track.n, 3):
            for side in (-1, 1):
                if rng.random() < theme["thick"]:
                    kind = theme["plants"][(i // 110) % 2]
                    if track.key=="dust" and (i//3)%4==1:kind="rock"
                    if track.key=="neon" and (i//3)%4==2:kind="tower"
                    wide = {"tree": 6.0, "pine": 4.6, "cactus": 3.0, "rock": 11.0, "lamp": 2.6, "tower": 9.0}[kind]
                    self._add(i, kind, side * rng.uniform(17, 38), wide)
        for n, i in enumerate(range(45, track.n, 74)):
            board = ("redline", "kane", "tyres", "cola")[n % 4]
            self._add(i, board, (-1) ** n * 13.5, 8.0)
        for i in range(2, 44, 9):                                       # crowds along the start straight
            self._add(i, "stand", -19.0, 17.0)
            self._add(i, "stand", 19.0, 17.0)
        for i in range(1, track.n):                                      # countdown boards before tight bends
            if abs(track.curve[i]) > 0.04 >= abs(track.curve[i - 1]):
                side = -1 if track.curve[i] > 0 else 1
                self._add((i - 20) % track.n, "100", side * 9.0, 1.9)
                self._add((i - 10) % track.n, "50", side * 9.0, 1.9)

    def _add(self, i, kind, x, wide):
        self.at.setdefault(i, []).append((kind, x, wide))


# ---- the sky ------------------------------------------------------------------------------------------
class Painter:
    def __init__(self, race):
        self.track = race.track
        self.theme = THEMES[race.track.key]
        self.scenery = Scenery(race.track, self.theme)
        self.sky = style.Panorama(race.track.key)
        self.gloom = {}
        self.cars = {c.code: [make_car(c.body, c.stripe, lean) for lean in (-1, 0, 1)] for c in race.cars}
        self.swing = {}
        self.markers = {}
        self.shake = 0.0

    def road(self, surface, race, me, grid_only=False):
        self.markers[me] = None
        track = self.track
        w, h = surface.get_size()
        focal = w / 2.0
        split = h < 200                                 # half a screen: look from a bit further back
        behind = 8.0 if split else BACK
        horizon = int(h * (0.36 if split else 0.46))
        camz = me.dist - behind
        base = int(math.floor(camz / SEG))
        frac = camz / SEG - base
        camx = me.x
        camy = track.height(me.dist) + HIGH
        swing = self.swing.get(me.code, 0.0)
        self.sky.draw(surface, horizon, swing)
        if not split and race.lights <= 0:
            self._flyby(surface, race)

        grass, tarmac, haze = self.theme["grass"], self.theme["tarmac"], self.theme["haze"]
        surface.fill(grass[0], (0, horizon, w, h - horizon))

        bend, x, dx = track.curve, 0.0, -track.curve[base % track.n] * frac
        maxy = h
        seen = []                                      # per slice: (z, road middle, height, clip line)
        for n in range(DRAW):
            i = (base + n) % track.n
            z1 = (n - frac) * SEG
            z2 = z1 + SEG
            x1, x2 = x, x + dx
            y1, y2 = track.y[(i - 1) % track.n], track.y[i]
            x += dx
            dx += bend[i]
            seen.append((z1, x1, x2, y1, y2, maxy))
            if z2 <= NEAR:
                continue
            if z1 < NEAR:
                t = (NEAR - z1) / SEG
                x1, y1, z1 = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, NEAR
            s1, s2 = focal / z1, focal / z2
            sx1, sx2 = w / 2 + (x1 - camx) * s1, w / 2 + (x2 - camx) * s2
            sy1, sy2 = horizon + (camy - y1) * s1, horizon + (camy - y2) * s2
            top, bottom = max(0, int(sy2)), min(maxy, int(math.ceil(sy1)))
            if top >= bottom:
                continue
            fog = max(0.0, (n - DRAW * 0.55) / (DRAW * 0.45)) * 0.75
            band = (i // 3) % 2

            def tone(c):
                return (int(c[0] + (haze[0] - c[0]) * fog), int(c[1] + (haze[1] - c[1]) * fog),
                        int(c[2] + (haze[2] - c[2]) * fog))

            surface.fill(tone(grass[band]), (0, top, w, bottom - top))
            if sy1 > maxy:                              # cut the slice off where nearer ground covers it
                t = (sy1 - maxy) / (sy1 - sy2)
                sx1 += (sx2 - sx1) * t
                s1 += (s2 - s1) * t
                sy1 = maxy

            def strip(a, b, colour):
                pygame.draw.polygon(surface, colour, ((sx1 + a * s1, sy1), (sx1 + b * s1, sy1),
                                                      (sx2 + b * s2, sy2), (sx2 + a * s2, sy2)))

            night = track.key=="neon"
            curb = (style.ICE, style.PINK) if night else KERB
            if n<40:
                strip(-HALF-2.4,HALF+2.4,tone((43,37,61)))
                strip(-HALF-1.9,HALF+1.9,tone((120,114,136)))
            strip(-HALF - 1.3, HALF + 1.3, tone(curb[(i // 2) % 2]))
            strip(-HALF, HALF, tone(tarmac[band]))
            if n < 23:
                for side in (-1,1):
                    def edge(a,b,c):
                        strip(side*a,side*b,c)
                    edge(6.55,7.15,INK)
                    edge(5.95,6.24,(63,60,81) if not night else (89,54,124))
                    edge(8.9,9.3,(38,38,58))
                    edge(9.3,9.85,curb[band] if night else (192,195,208))
                    edge(9.85,10.2,(50,46,69))
                    if i%3==0:edge(10.2,10.65,(251,174,42))
                    if i%4!=1:
                        paint=style.mix(tarmac[band],INK,.14)
                        edge(3.6,3.87,paint)
                        edge(1.34,1.53,paint)
                    if night or race.wet:
                        edge(4.6,4.84,style.mix(tarmac[band],curb[i%2],.25))
                if n<8:
                    for j in range(12):
                        u=((i*131+j*71)%114-57)*.1
                        v=(i*59+j*47)%97*.01
                        scale=s1+(s2-s1)*v
                        px=sx1+(sx2-sx1)*v+u*scale
                        py=sy1+(sy2-sy1)*v
                        if top<=py<bottom:
                            pygame.draw.line(surface,style.mix(tarmac[band],WHITE if j%2 else INK,.13),
                                             (px,py),(px+u*.025*scale,py+1))
            strip(-HALF + 0.35, -HALF + 0.65, tone(WHITE))
            strip(HALF - 0.65, HALF - 0.35, tone(WHITE))
            if n<14 and race.wet:
                for lane in (-5.4,-3.2,3.2,5.4):
                    strip(lane,lane+.18,style.mix(tarmac[band],haze,.25+.1*(i%3)))
            if band == 0:
                for lane in (-HALF / 3, HALF / 3):
                    strip(lane - 0.12, lane + 0.12, tone((200, 200, 204)))
            if i == 0:                                   # chequered start line
                cells = 14
                for k in range(cells):
                    a = -HALF + k * 2 * HALF / cells
                    strip(a, a + 2 * HALF / cells, WHITE if k % 2 else INK)
            maxy = top

        # everything standing up, furthest first
        by_slice = {}
        for car in (() if grid_only else race.cars):
            if car is me:
                continue
            gap = (car.dist - camz + track.length / 2) % track.length - track.length / 2   # lapped cars too
            if 1.5 < gap < (DRAW - 1) * SEG:
                by_slice.setdefault(int((gap + frac * SEG) // SEG), []).append((gap, car))
        for n in range(len(seen) - 1, -1, -1):
            z1, x1, x2, y1, y2, clip = seen[n]
            i = (base + n) % track.n
            if z1 > NEAR:
                scale = focal / z1
                items = self.scenery.at.get(i)
                if i == 0:
                    self._gantry(surface, race, w / 2 + (x1 - camx) * scale, horizon + (camy - y1) * scale,
                                 scale, clip)
                if items:
                    surface.set_clip((0, 0, w, clip))
                    for kind, off, wide in items:
                        image = self.scenery.images[kind]
                        pw = int(wide * scale)
                        if pw < 2:
                            continue
                        ph = pw * image.get_height() // image.get_width()
                        px = w / 2 + (x1 + off - camx) * scale
                        py = horizon + (camy - y1) * scale
                        if px + pw / 2 < 0 or px - pw / 2 > w or pw > w * 2:
                            continue
                        surface.blit(_scaled(kind, image, pw, ph), (int(px - pw / 2), int(py - ph) + 1))
                        if kind == "stand" and pw > 30:
                            pulse = int(race.time*(15 if me.laps_done==race.laps-1 else 6))
                            for j in range(4 if me.laps_done==race.laps-1 else 1):
                                u = int(px + ((pulse*31+j*47)%90-45)*pw/100)
                                v = int(py - (.12+.11*((pulse+j)%5))*ph)
                                surface.fill(WHITE,(u-2,v,5,1))
                                surface.fill(WHITE,(u,v-2,1,5))
                    surface.set_clip(None)
            for gap, car in sorted(by_slice.get(n, ()), key=lambda p: -p[0]):
                t = max(0.0, min(1.0, (gap - z1) / SEG))
                cx, cy = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
                scale = focal / gap
                lean = 0 if abs(car.steer) < 0.4 else (1 if car.steer > 0 else -1)
                surface.set_clip((0, 0, w, clip))
                if car is race.boss and 3 <= scale*2 <= 260:
                    bx = w/2 + (cx + car.x - camx)*scale
                    by = horizon + (camy - cy)*scale - scale*1.12
                    if 0 < bx < w and by < clip:
                        self.markers[me] = round(bx), round(by)
                self._car(surface, car, lean, w / 2 + (cx + car.x - camx) * scale,
                          horizon + (camy - cy) * scale, scale)
                surface.set_clip(None)

        if grid_only:return
        lean = 0 if abs(me.steer) < 0.3 else (1 if me.steer > 0 else -1)
        scale = focal / behind
        jolt = 0
        if (me.rough and me.v > 8) or me.bumped > 0.2:
            jolt = random.choice((-2, 0, 2))
        foot = horizon + HIGH * scale
        self._car(surface, me, lean, w / 2 + jolt, foot + abs(jolt) // 2, scale)
        if me.v>25 and not me.rough:
            # Moving highlights on the rotating slicks.
            for side in (-1,1):
                u=w//2+jolt+int(side*.73*scale)
                for k in range(3):
                    dy=((int(me.dist*6)+5*k)%15+4)*scale/40
                    surface.fill((81,82,104),(int(u-scale*.12),int(foot-dy),max(2,int(scale*.23)),1))
            if race.wet:
                for k in range(16):
                    age=(race.time*4+k*.113)%1
                    side=1 if k%2 else -1
                    x=w//2+side*scale*(.7+age*.5)
                    y=foot+age*18
                    pygame.draw.line(surface,(156,168,193),(x,y),(x+side*age*8,y+age*6))
        if me.rough and me.v > 8:
            for _ in range(10):
                side = random.choice((-1, 1))
                pygame.draw.rect(surface, random.choice(((150, 116, 70), (110, 170, 80))),
                                 (w / 2 + side * random.randrange(22, 55), foot - random.randrange(0, 18), 4, 3))
        elif me.draft:
            for _ in range(6):
                sx, sy = random.randrange(0, w), random.randrange(horizon, h - 20)
                pygame.draw.line(surface, (236, 244, 252), (sx, sy), (sx + (sx - w / 2) * 0.12, sy + 8))
        if me.bumped > 0 or (me.rough and me.v > 45):
            for n in range(12):
                age = (race.time*5+n*.37)%1
                x = w//2 + (-1 if n%2 else 1)*scale*(.7+age*.4)
                y = foot+age*24
                pygame.draw.line(surface,style.GOLD,(x,y),(x+age*6,y+4))
        if me.broken:
            for k in range(9):
                age = (race.time * 2.2 + k / 9.0) % 1.0
                puff = int(5 + age * 18)
                grey = int(60 + age * 120)
                pygame.draw.circle(surface, (grey, grey, grey),
                                   (int(w / 2 + math.sin(k * 2.1 + race.time * 3) * 26 * age),
                                    int(foot - 26 - age * 70)), puff)
        if race.wet:
            for j in range(32):
                age = (me.dist*.05+j*.31)%1
                x = w/2 + (-1 if j%2 else 1)*age*(120+j%6*30)
                surface.fill((119,123,152),(x,horizon+age*(h-horizon),2+j%8,1))
            gloom = self.gloom.get((w, h))
            if gloom is None:
                gloom = self.gloom[(w, h)] = pygame.Surface((w, h), pygame.SRCALPHA)
                gloom.fill((40, 52, 92, 70))
            surface.blit(gloom, (0, 0))
            for j in range(70*h//H):
                x=(j*137-int(race.time*96))%w
                y=(j*79+int(race.time*(305+j%3*48)))%h
                pygame.draw.line(surface,(159,181,209),(x,y),(x-2,y+5+j%7))
        if not race.lights > 0:
            self.swing[me.code] = swing + track.bend(me.dist) * me.v * 0.11

    @staticmethod
    def _flyby(s, r):
        D, t = pygame.draw, r.time
        if r.track.key in ('dust','pines') and 21<r.time%42<26:
            for j in range(5):
                x=int((r.time%42-21)*180)-80-j*72
                s.fill(INK,(x,103,70,17))
                s.fill(style.RED,(x,115,69,3))
                for k in range(8):
                    s.fill(style.GOLD,(x+4+k*8,106,5,5))
        if 9<r.time%33<16:
            x=int((r.time%33-9)*96)-80
            y=81+int(6*math.sin(t*2))
            D.ellipse(s,INK,(x,y,25,10))
            s.fill(style.ICE,(x+16,y+2,6,4))
            D.line(s,INK,(x+4,y+6),(x-14,y-2),3)
            D.line(s,INK,(x+10,y),(x+10,y-5),2)
            a=20*math.sin(t*49)
            D.line(s,INK,(x+10-a,y-5),(x+10+a,y-5),2)
            s.fill(style.RED,(x-15,y-4,3,3))

    def _car(self, surface, car, lean, px, py, scale):
        pw = int(2.0 * scale)
        if pw < 3 or pw > 260:
            return
        image = self.cars[car.code][lean + 1]
        ph = pw * 56 // 100
        if car.failure:
            for j in range(6):
                pygame.draw.circle(surface,(98+j*12,94+j*12,112+j*12),
                                   (px+math.sin(car.dist*.3+j)*scale*.3,py-ph-j*scale*.25),int(scale*.28))
        surface.blit(_scaled((car.code, tuple(car.body), tuple(car.stripe), lean), image, pw, ph), (int(px - pw / 2), int(py - ph) + 2))

        if car.scuffed and pw>22:
            pygame.draw.lines(surface,style.INK,False,[(px-pw*.3,py-ph*.81),(px-pw*.2,py-ph*.62),
                              (px-pw*.24,py-ph*.65),(px-pw*.12,py-ph*.49)],max(1,pw//38))

    def _gantry(self, surface, race, px, py, scale, clip):
        half, high = (HALF + 1.6) * scale, 6.5 * scale
        if half < 6 or half > 2000:
            return
        surface.set_clip((0, 0, surface.get_width(), clip))
        post = max(1, int(0.5 * scale))
        for side in (-1, 1):
            surface.fill((76, 80, 94), (int(px + side * half - post / 2), int(py - high), post, int(high)))
        beam = max(2, int(1.7 * scale))
        top = int(py - high)
        surface.fill((34, 36, 48), (int(px - half), top, int(half * 2), beam))
        lit = 0 if race.lights <= 0 else max(0, min(4, 5 - math.ceil(race.lights)))
        r = max(1, int(0.55 * scale))
        for k in range(4):
            colour = (255, 50, 40) if k < lit else (80, 250, 110) if race.lights <= 0 and race.time < 2 else (70, 40, 44)
            pygame.draw.circle(surface, colour, (int(px + (k - 1.5) * r * 2.8), top + beam // 2), r)
        surface.set_clip(None)
