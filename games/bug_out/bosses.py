"""Boss fights. Each boss is a small state machine with zones() hit rectangles and a draw(). Arena = the last screen of a stage."""
import math
import random

import pygame

from defs import *

D = pygame.draw
INK = (10, 8, 20)
WHITE = (255, 255, 255)


def sh(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


def aim_ang(g, x, y):
    p = g.nearest(x, y)
    if not p:
        return math.pi / 2
    return math.atan2(p.cy - y, p.x - x)


def fan(g, x, y, ang, n, spread, speed, kind="bolt", **kw):
    for k in range(n):
        a = ang + math.radians((k - (n - 1) / 2) * spread)
        g.ebullet(x, y, math.cos(a) * speed, math.sin(a) * speed, kind, **kw)


def ring(g, x, y, n, speed, off=0.0, kind="bolt"):
    for k in range(n):
        a = off + k * math.tau / n
        g.ebullet(x, y, math.cos(a) * speed, math.sin(a) * speed, kind)


def gnats(g, x, y, n):
    from enemies import Enemy
    for _ in range(n):
        e = Enemy("gnat", x + random.uniform(-20, 20), y + random.uniform(-20, 20), None, g.scale)
        e.awake = True
        e.vx, e.vy = random.uniform(-80, 80), random.uniform(-80, 20)
        g.enemies.append(e)


class Boss:
    contact = True
    base_hp = 100
    title = "BOSS"

    def __init__(self, g):
        n = sum(1 for p in g.players if not p.out)
        self.mhp = self.hp = self.base_hp * g.scale * (1 + .5 * (n - 1))
        self.dead = False
        self.t = 0.0
        self.hurt_t = 0.0
        self.state = "intro"
        self.st = 0.0
        self.ax0 = g.lv.arena_x0 * TILE
        self.ax1 = self.ax0 + CW
        self.floor = ARENA_ROW * TILE
        self.hits = 0
        self.exposed = 0.
        self.last_move = None
        self.right_limit = None
        self.init(g)

    @property
    def alive(self):
        return not self.dead

    def init(self, g):
        pass

    def go(self, s, st=0.0):
        self.state, self.st = s, st

    def zones(self):
        return []

    def vulnerable(self, tag):
        return self.state != "intro" and not self.dead

    def hurts_touch(self, tag):
        return True

    def contact_on(self):
        return self.contact and self.state != "intro" and not self.dead

    def frac(self):
        return max(0.0, self.hp / self.mhp)

    def rect(self):
        zs = self.zones()
        if not zs:
            return (self.ax0 + 300, self.floor - 200, 300, 200)
        x0 = min(z[0] for z in zs)
        y0 = min(z[1] for z in zs)
        x1 = max(z[0] + z[2] for z in zs)
        y1 = max(z[1] + z[3] for z in zs)
        return (x0, y0, x1 - x0, y1 - y0)

    def choose_move(self, options):
        choices = [v for v in options if v != self.last_move]
        self.last_move = random.choice(choices or options)
        return self.last_move

    def hurt(self, g, tag, dmg, owner=None):
        self.hp -= dmg * (2 if self.exposed>0 else 1)
        self.hurt_t = .07
        self.hits += 1
        if owner is not None and owner >= 0 and self.hits % 4 == 0:
            g.players[owner].score += 10
            g.add_score(10)
        g.sfx("hit", .35)
        if self.hp <= 0 and not self.dead:
            self.die(g)

    def die(self, g):
        self.dead = True
        for p in g.players:
            if p.alive:
                p.score += 5000
        g.add_score(5000)
        g.float_text(self.ax0 + CW / 2, 200, "BOSS DOWN +5000", (255, 240, 120))

    def update(self, g, dt):
        self.t += dt
        self.st += dt
        self.exposed = max(0,self.exposed-dt)
        self.hurt_t = max(0, self.hurt_t - dt)
        if self.dead:
            return
        if self.state == "intro":
            if self.st > 1.6:
                self.go("idle")
            self.tick_intro(g, dt)
            return
        self.tick(g, dt)

    def tick_intro(self, g, dt):
        pass

    def tick(self, g, dt):
        pass

    def flash(self):
        return self.hurt_t > 0

    def draw(self, surf, cx, cy, t):
        pass


def blit_flash(c, f):
    return WHITE if f else c


# ---- 1. MANDIBLE: charging beetle -----------------------------------------------------------------------
class Mandible(Boss):
    base_hp = 85
    title = "MANDIBLE"

    def init(self, g):
        self.x = self.ax1 - 200
        self.y = self.floor
        self.face = -1
        self.vx = 0
        self.w, self.h = 170, 92
        self.rear = 0

    def zones(self):
        return [(self.x - self.w / 2, self.y - self.h, self.w, self.h, "body")]

    def tick_intro(self, g, dt):
        pass

    def tick(self, g, dt):
        p = g.nearest(self.x, self.y)
        ph2 = self.hp < self.mhp * .5
        sp = 1.3 if ph2 else 1.0
        if self.state == "idle":
            if p:
                self.face = 1 if p.x > self.x else -1
            self.x += self.face * 60 * sp * dt
            if self.st > 1.6:
                self.go(self.choose_move(("windup","spit","windup")))
        elif self.state == "spit":
            if self.st > .5 and not getattr(self, "_s", 0):
                self._s = 1
                a = aim_ang(g, self.x, self.y - 70)
                fan(g, self.x + self.face * 70, self.y - 70, a, 3, 16, 260 * sp, "spit", grav=450, r=6)
                g.sfx("bug_spit")
            if self.st > 1.0:
                self._s = 0
                self.go("idle")
        elif self.state == "windup":
            if p and self.st<.18:
                self.face = 1 if p.x > self.x else -1
            if self.st > .8 / sp:
                self.go("charge")
                g.sfx("bug_roar")
        elif self.state == "charge":
            self.x += self.face * 430 * sp * dt
            if self.x < self.ax0 + 100 or self.x > self.ax1 - 100:
                self.x = clamp(self.x, self.ax0 + 100, self.ax1 - 100)
                g.shake = .4
                g.sfx("boom_s")
                if ph2:
                    gnats(g, self.x, self.y - 100, 2)
                    ring(g, self.x, self.y - 60, 6, 170)
                self.exposed = 1.25
                self.go("stun")
        elif self.state == "stun":
            if self.exposed<=0:
                self.go("idle")
        self.x = clamp(self.x, self.ax0 + 100, self.ax1 - 100)

    def draw(self, s, cx, cy, t):
        x, y = self.x - cx, self.y - cy
        f = self.flash()
        body, dk, hi = blit_flash((70, 140, 70), f), blit_flash((30, 70, 50), f), blit_flash((130, 210, 110), f)
        fc = self.face
        step = int(t * (14 if self.state == "charge" else 6)) % 2
        for k in range(3):
            for sd in (-1, 1):
                lx = x + (k - 1) * 46
                D.line(s, INK, (lx, y - 36), (lx + sd * 38 + (step if k % 2 else -step) * 6, y), 8)
                D.line(s, dk, (lx, y - 36), (lx + sd * 38 + (step if k % 2 else -step) * 6, y), 4)
        rise = 14 if self.state == "windup" else 0
        D.ellipse(s, INK, (x - 90, y - 108 - rise, 180, 100))
        D.ellipse(s, body, (x - 86, y - 104 - rise, 172, 92))
        D.ellipse(s, hi, (x - 70, y - 100 - rise, 110, 30))
        for j in range(4):
            D.arc(s,dk,(x-76+j*8,y-94-rise+j*8,152-j*16,75-j*7),3.45,6,5)
        D.line(s, dk, (x, y - 104 - rise), (x, y - 14), 4)
        # Overlapping wing cases with a segmented luminous seam.
        for side in (-1,1):
            for j in range(3):
                u=x+side*(14+j*22)
                v=y-78-rise+j*4
                D.polygon(s,dk,[(u-9,v),(u+9,v),(u+8,v+35),(u,v+45),(u-8,v+35)])
                D.line(s,hi,(u-5,v+5),(u+4,v+5),4)
                D.circle(s,(212,253,101),(u,v+19),4)
        hx = x + fc * 78
        D.ellipse(s, INK, (hx - 30, y - 92 - rise, 60, 60))
        D.ellipse(s, dk, (hx - 27, y - 89 - rise, 54, 54))
        D.lines(s,INK,False,[(hx-fc*14,y-78-rise),(hx+fc*13,y-83-rise),(hx+fc*35,y-103-rise)],8)
        D.lines(s,hi,False,[(hx-fc*14,y-78-rise),(hx+fc*13,y-83-rise),(hx+fc*35,y-103-rise)],4)
        D.circle(s, (255, 230, 80), (hx + fc * 8, y - 70 - rise), 8)
        D.circle(s, INK, (hx + fc * 10, y - 70 - rise), 3)
        for sd in (-1, 1):
            pts = [(hx + fc * 24, y - 58 - rise + sd * 6), (hx + fc * 60, y - 54 - rise + sd * 20), (hx + fc * 30, y - 44 - rise + sd * 6)]
            D.polygon(s, INK, [(a - 2, b) for a, b in pts])
            D.polygon(s, (240, 230, 190), pts)
        if self.state == "windup" and int(t * 20) % 2:
            D.rect(s, (255, 80, 80), (x - 6, y - 128, 12, 12))


# ---- 2. SPORE MOTHER: floating bloom --------------------------------------------------------------------
class Spore(Boss):
    base_hp = 90
    title = "SPORE MOTHER"
    contact = True

    def init(self, g):
        self.x = self.ax0 + CW / 2
        self.y = 190
        self.bx = self.x
        self.r = 64
        self.next_spore = 0
        self.cool = 1.5
        self.rot = 0

    def zones(self):
        return [(self.x - self.r, self.y - self.r, self.r * 2, self.r * 1.7, "body")]

    def tick(self, g, dt):
        ph2 = self.hp < self.mhp * .5
        self.x = self.bx + math.sin(self.t * .9) * 300
        self.y = 170 + math.sin(self.t * 1.7) * 36
        self.cool -= dt
        self.rot += dt * (1.6 if ph2 else .9)
        if self.cool <= 0:
            k = self.next_spore
            self.next_spore = (k+1)%3
            self.exposed = .65
            if k == 0:
                ring(g, self.x, self.y, 12 if ph2 else 8, 150, self.rot)
            elif k == 1:
                a = aim_ang(g, self.x, self.y)
                fan(g, self.x, self.y + 20, a, 5, 18, 220)
            else:
                gnats(g, self.x, self.y + 40, 3 if ph2 else 2)
                g.sfx("spawn")
            self.cool = 1.5 if ph2 else 2.1

    def draw(self, s, cx, cy, t):
        x, y = self.x - cx, self.y - cy
        f = self.flash()
        for k in range(8):
            a = k * math.tau / 8 + self.rot * .4
            px, py = x + math.cos(a) * 62, y + math.sin(a) * 50
            D.circle(s, INK, (px, py), 22)
            D.circle(s, blit_flash((255, 120, 190), f), (px, py), 19)
            D.arc(s,(177,44,115),(px-17,py-17,34,34),3.2,5.8,5)
            D.rect(s,WHITE,(px-10,py-12,6,4))
            D.circle(s, blit_flash((255, 200, 230), f), (px, py), 8)
        for k in range(4):
            tx = x + (k - 1.5) * 26
            pts = [(tx, y + 40 + j * 12) for j in range(7)]
            pts = [(px + math.sin(t * 3 + j + k) * 7, py) for j, (px, py) in enumerate(pts)]
            D.lines(s, INK, False, pts, 7)
            D.lines(s, (60, 170, 80), False, pts, 3)
        D.circle(s, INK, (x, y), 46)
        D.circle(s, blit_flash((90, 190, 90), f), (x, y), 43)
        D.circle(s, blit_flash((250, 235, 120), f), (x, y), 28)
        pr = 9 + 3 * math.sin(t * 6)
        D.circle(s, INK, (x + math.cos(t) * 5, y + math.sin(t * 1.3) * 3), pr)
        D.circle(s,WHITE,(x-8,y-9),5)
        D.circle(s,WHITE,(x+3,y-6),2)


# ---- 3. BORE WORM: erupts under your feet ---------------------------------------------------------------
class Worm(Boss):
    base_hp = 100
    title = "BORE WORM"
    contact = True

    def init(self, g):
        self.cols = []        # [x, t, state]
        self.cool = 1.0
        self.rocks = 0.0

    def zones(self):
        out = []
        for c in self.cols:
            if c[2] == "up":
                h = min(300, c[1] * 1400) if c[1] < .25 else 300
                out.append((c[0] - 40, self.floor - h, 80, h, "worm"))
        return out

    def tick(self, g, dt):
        ph2 = self.hp < self.mhp * .5
        self.cool -= dt
        if self.cool <= 0:
            n = 3 if ph2 else 2
            for p in sorted([p for p in g.players if p.alive], key=lambda p: random.random())[:n]:
                self.cols.append([clamp(p.x, self.ax0 + 60, self.ax1 - 60), 0.0, "warn"])
            while len(self.cols) < n:
                self.cols.append([random.uniform(self.ax0 + 80, self.ax1 - 80), 0.0, "warn"])
            self.cool = 3.4 if not ph2 else 2.8
        for c in self.cols:
            c[1] += dt
            if c[2] == "warn" and c[1] > .9:
                c[2], c[1] = "up", 0.0
                self.exposed = .7
                g.shake = .3
                g.sfx("boom_s")
                if ph2:
                    fan(g, c[0], self.floor - 300, -math.pi / 2, 5, 28, 190, "spit", grav=380)
            elif c[2] == "up" and c[1] > 1.5:
                c[2] = "dead"
        self.cols = [c for c in self.cols if c[2] != "dead"]

    def draw(self, s, cx, cy, t):
        f = self.flash()
        fy = self.floor - cy
        for c in self.cols:
            x = c[0] - cx
            if c[2] == "warn":
                if int(t * 14) % 2:
                    D.polygon(s, (255, 80, 60), [(x - 30, fy), (x + 30, fy), (x, fy - 18)])
                D.rect(s, (255, 90, 60), (x - 40, fy - 4, 80, 4))
                continue
            h = min(300, c[1] * 1400) if c[1] < .25 else 300
            seg = int(h // 26)
            for j in range(seg):
                yy = fy - j * 26
                w = 44 - (j // 6) * 2
                D.rect(s, INK, (x - w - 2, yy - 28, 2 * w + 4, 30))
                D.rect(s, blit_flash((150, 100, 190), f), (x - w, yy - 26, 2 * w, 26))
                D.line(s, blit_flash((90, 56, 130), f), (x - w, yy - 13), (x + w, yy - 13), 2)
            hy = fy - h
            D.ellipse(s, INK, (x - 50, hy - 36, 100, 62))
            D.ellipse(s, blit_flash((190, 130, 220), f), (x - 46, hy - 32, 92, 54))
            for z in (-1,1):
                for i in range(3):
                    u=x+z*(25+i*6)
                    D.line(s,(91,47,124),(u,hy-17+i*3),(u+z*5,hy-4+i*3),4)
                D.circle(s,INK,(x+z*16,hy-12),10)
                D.polygon(s,(244,213,170),[(x+z*32,hy+5),(x+z*25,hy+24),(x+z*21,hy+6)])
            D.circle(s, (255, 230, 90), (x - 16, hy - 12), 7)
            D.circle(s, (255, 230, 90), (x + 16, hy - 12), 7)
            D.polygon(s, WHITE, [(x - 20, hy + 8), (x - 10, hy + 8), (x - 15, hy + 20)])
            D.polygon(s, WHITE, [(x + 10, hy + 8), (x + 20, hy + 8), (x + 15, hy + 20)])


# ---- 4. FROST MOTH: sweeping flyer ----------------------------------------------------------------------
class Moth(Boss):
    base_hp = 95
    title = "FROST MOTH"

    def init(self, g):
        self.x = self.ax1 - 150
        self.y = 140
        self.tx, self.ty = self.x, self.y
        self.vx = self.vy = 0
        self.face = -1
        self.cool = 0

    def zones(self):
        return [(self.x - 60, self.y - 36, 120, 70, "body")]

    def tick(self, g, dt):
        ph2 = self.hp < self.mhp * .5
        sp = 1.35 if ph2 else 1.0
        if self.state == "idle":
            self.x += (self.tx - self.x) * min(1, 2.6 * dt)
            self.y += (self.ty - self.y) * min(1, 2.6 * dt)
            if self.st > .2 and abs(self.x - self.tx) < 20:
                self.go(self.choose_move(("fan","dive")))
                self.face = 1 if self.x < self.ax0 + CW / 2 else -1
        elif self.state == "fan":
            if self.st > .4 and not getattr(self, "_f", 0):
                self._f = 1
                a = aim_ang(g, self.x, self.y)
                fan(g, self.x, self.y + 20, a, 7 if ph2 else 5, 15, 230, "needle", r=4)
                g.sfx("bug_shot")
            if self.st > 1.0:
                self._f = 0
                self.pick()
        elif self.state == "dive":
            p = g.nearest(self.x, self.y)
            if self.st < .7:
                if self.st<.33:
                    if p:
                        self.tx = p.x
                    self.x += (self.tx-self.x)*min(1,5*dt)
                self.y -= 40 * dt
            elif self.st < 1.5:
                self.y += 520 * sp * dt
                if self.y > self.floor - 70:
                    self.y = self.floor - 70
                    self.exposed = .55
            elif self.st < 1.9:
                pass
            else:
                self.y -= 300 * dt
                if self.y <= 150:
                    if ph2:
                        ring(g, self.x, self.y, 10, 170)
                    self.pick()
        self.x = clamp(self.x, self.ax0 + 70, self.ax1 - 70)

    def pick(self):
        self.tx = random.choice((self.ax0 + 120, self.ax0 + CW / 2, self.ax1 - 120))
        self.ty = random.choice((120, 160, 210))
        self.go("idle")

    def draw(self, s, cx, cy, t):
        x, y = self.x - cx, self.y - cy
        f = self.flash()
        flap = math.sin(t * (14 if self.state == "dive" else 8)) * 30
        for sd in (-1, 1):
            pts = [(x + sd * 14, y - 6), (x + sd * 110, y - 60 - flap), (x + sd * 130, y + 10 - flap * .4), (x + sd * 70, y + 44), (x + sd * 14, y + 22)]
            D.polygon(s, INK, [(px + sd * 2, py) for px, py in pts])
            D.polygon(s, blit_flash((190, 230, 255), f), pts)
            D.polygon(s, blit_flash((120, 170, 230), f), [pts[0], pts[1], pts[2], (x + sd * 50, y + 8)], 0)
            D.circle(s, (255, 255, 255), (x + sd * 86, y - 8 - flap * .5), 8)
        D.ellipse(s, INK, (x - 24, y - 34, 48, 76))
        D.ellipse(s, blit_flash((235, 245, 255), f), (x - 21, y - 31, 42, 70))
        for j in range(4):
            D.lines(s,(85,132,192),False,[(x-16,y-12+j*10),(x,y-6+j*10),(x+16,y-12+j*10)],4)
        for z in (-1,1):
            D.line(s,INK,(x+z*7,y-42),(x+z*27,y-71),4)
            D.circle(s,(95,238,255),(x+z*27,y-71),6)
        D.circle(s, INK, (x, y - 34), 20)
        D.circle(s, blit_flash((220, 240, 255), f), (x, y - 34), 17)
        D.circle(s, (255, 90, 120), (x - 7, y - 36), 5)
        D.circle(s, (255, 90, 120), (x + 7, y - 36), 5)
        for sd in (-1, 1):
            D.line(s, WHITE, (x + sd * 6, y - 48), (x + sd * 22, y - 74), 3)


# ---- 5. MAGMA COLOSSUS: slams the floor -----------------------------------------------------------------
class Colossus(Boss):
    base_hp = 130
    title = "MAGMA COLOSSUS"

    def init(self, g):
        self.x = self.ax1 - 120
        self.waves = []
        self.followup = 0
        self.next_attack = "slam"
        self.rocks = []
        self.cool = 1.0
        self.arm = 0.0
        self.mouth = 0.0
        self.right_limit = self.x - 100

    def zones(self):
        return [(self.x - 120, self.floor - 330, 240, 330, "body")]

    def vulnerable(self, tag):
        return self.state != "intro" and not self.dead

    def tick(self, g, dt):
        ph2 = self.hp < self.mhp * .5
        self.cool -= dt
        self.arm = max(0, self.arm - dt * 3)
        self.mouth = max(0, self.mouth - dt)
        if self.cool <= 0:
            k = self.next_attack
            self.next_attack = random.choice([attack for attack in ("slam","spit","rain") if attack!=k])
            if k == "slam":
                self.arm = 1.0
                g.shake = .4
                g.sfx("boom_s")
                self.waves.append([self.x - 130, -1])
                if ph2:
                    self.followup = .94
            elif k == "spit":
                self.mouth = .8
                self.exposed = .8
                a = aim_ang(g, self.x - 60, self.floor - 250)
                fan(g, self.x - 90, self.floor - 250, a, 4 if ph2 else 3, 14, 280, "spit", grav=520, r=6)
                g.sfx("bug_spit")
            else:
                for _ in range(5 if ph2 else 3):
                    self.rocks.append([random.uniform(self.ax0 + 60, self.x - 160), 0.0])
            self.cool = 2.0 if ph2 else 2.7
        if self.followup>0:
            self.followup -= dt
            if self.followup<=0:
                self.waves.append([self.x-130,-1])
                g.sfx("boom_s")
        for w in self.waves:
            w[0] -= 330 * dt
        self.waves = [w for w in self.waves if w[0] > self.ax0 - 40]
        for r in self.rocks:
            r[1] += dt
            if r[1] > 1.0 and len(r) == 2:
                r.append(1)
                g.ebullet(r[0], g.cam_y - 20, 0, 420, "rock", grav=500, r=9)
        self.rocks = [r for r in self.rocks if r[1] < 1.2]
        for pl in g.players:
            if pl.alive and pl.inv <= 0 and pl.barrier <= 0:
                for w in self.waves:
                    if abs(pl.x - w[0]) < 22 and pl.y > self.floor - 30:
                        g.hurt_player(pl)

    def draw(self, s, cx, cy, t):
        x, y = self.x - cx, self.floor - cy
        f = self.flash()
        rock, glow = blit_flash((70, 30, 28), f), blit_flash((255, 150, 40), f)
        D.rect(s, INK, (x - 124, y - 334, 248, 336))
        D.rect(s, rock, (x - 120, y - 330, 240, 330))
        for j in range(6):
            D.line(s, glow, (x - 100 + j * 36, y - 20), (x - 80 + j * 30 + (j % 2) * 20, y - 200 - j * 10), 3)
        D.ellipse(s, INK, (x - 70, y - 380, 140, 100))
        D.ellipse(s, rock, (x - 66, y - 376, 132, 92))
        for j in (-1,1):
            D.lines(s,INK,False,[(x+j*42,y-367),(x+j*25,y-351),(x+j*10,y-348)],8)
            D.lines(s,glow,False,[(x+j*54,y-324),(x+j*36,y-317),(x+j*25,y-303)],4)
        D.rect(s,INK,(x-31,y-316,50,12))
        for j in range(5):
            D.rect(s,glow,(x-28+j*9,y-313,5,6))
        D.circle(s, (255, 240, 120), (x - 28, y - 340), 10)
        D.circle(s, (255, 240, 120), (x + 12, y - 340), 10)
        mh = 14 + int(self.mouth * 24)
        D.rect(s, INK, (x - 40, y - 314, 70, mh))
        D.rect(s, glow, (x - 36, y - 312, 62, max(2, mh - 4)))
        arm_y = y - 120 + int(self.arm * 90)
        D.line(s, INK, (x - 100, y - 240), (x - 160, arm_y), 36)
        D.line(s, rock, (x - 100, y - 240), (x - 160, arm_y), 28)
        D.circle(s, INK, (x - 160, arm_y), 30)
        D.circle(s, glow, (x - 160, arm_y), 22)
        for w in self.waves:
            wx = w[0] - cx
            D.polygon(s, INK, [(wx - 18, y), (wx + 18, y), (wx + 8, y - 44), (wx - 8, y - 44)])
            D.polygon(s, (255, 170, 50), [(wx - 14, y), (wx + 14, y), (wx + 5, y - 38), (wx - 5, y - 38)])
        for r in self.rocks:
            if len(r) == 2:
                D.polygon(s, (255, 90, 60), [(r[0] - cx - 20, y), (r[0] - cx + 20, y), (r[0] - cx, y - 8)])


# ---- 6. HIVE TANK: armoured walker, weak dome -----------------------------------------------------------
class Tank(Boss):
    base_hp = 105
    title = "HIVE TANK"

    def init(self, g):
        self.x = self.ax1 - 220
        self.face = -1
        self.cool = 1.5
        self.aim = math.pi
        self.burst = 0

    def zones(self):
        return [(self.x - 95, self.floor - 70, 190, 70, "hull"), (self.x - 34, self.floor - 118, 68, 50, "dome")]

    def vulnerable(self, tag):
        return tag == "dome" and self.state != "intro" and not self.dead

    def hurt(self, g, tag, dmg, owner=None):
        super().hurt(g, tag, dmg, owner)

    def tick(self, g, dt):
        ph2 = self.hp < self.mhp * .5
        p = g.nearest(self.x, self.floor)
        if p and self.state=="idle":
            self.aim = math.atan2(p.cy - (self.floor - 100), p.x - self.x)
        if self.state == "idle":
            self.x += self.face * (70 if not ph2 else 100) * dt
            if self.x < self.ax0 + 160:
                self.face = 1
            if self.x > self.ax1 - 160:
                self.face = -1
            self.cool -= dt
            if self.cool <= 0:
                self.burst = 4 if ph2 else 3
                self.cool = 2.4
                self.go("fire")
        elif self.state == "fire":
            if self.st > .55 and self.burst > 0 and self.st > getattr(self, "_n", 0):
                self._n = self.st + .22
                self.burst -= 1
                g.ebullet(self.x + math.cos(self.aim) * 40, self.floor - 100 + math.sin(self.aim) * 40, math.cos(self.aim) * 290, math.sin(self.aim) * 290, "bolt")
                g.sfx("bug_shot", .6)
            if self.burst <= 0 and self.st > 1.2:
                self._n = 0
                self.exposed = 1.25
                if ph2 or random.random() < .5:
                    for sd in (-1, 1):
                        g.ebullet(self.x + sd * 40, self.floor - 120, sd * 160, -380, "spit", grav=520, r=6)
                self.go("idle")

    def draw(self, s, cx, cy, t):
        x, y = self.x - cx, self.floor - cy
        f = self.flash()
        hull, dk = blit_flash((120, 90, 150), f), blit_flash((60, 40, 90), f)
        step = int(t * 6) % 2
        for k in range(4):
            lx = x - 70 + k * 46
            D.line(s, INK, (lx, y - 40), (lx - 14 + step * 8 * (1 if k % 2 else -1), y), 9)
            D.line(s, dk, (lx, y - 40), (lx - 14 + step * 8 * (1 if k % 2 else -1), y), 5)
        D.ellipse(s, INK, (x - 100, y - 90, 200, 80))
        D.ellipse(s, hull, (x - 96, y - 86, 192, 72))
        for i in range(-3,4):
            u=x+21*i
            D.rect(s,INK,(u-8,y-68,17,28))
            D.rect(s,(255,143,61),(u-6,y-66,13,4))
            for j in range(3):
                D.rect(s,(79,99,121),(u-6,y-59+6*j,13,3))
        for k in range(5):
            D.line(s, dk, (x - 76 + k * 38, y - 80), (x - 70 + k * 38, y - 26), 3)
        dome = blit_flash((255, 120, 150), f) if self.state != "intro" else dk
        D.ellipse(s, INK, (x - 38, y - 124, 76, 56))
        D.ellipse(s, dome, (x - 34, y - 120, 68, 48))
        D.circle(s, (255, 240, 200), (x + math.cos(self.aim) * 8, y - 98 + math.sin(self.aim) * 6), 6)
        gx, gy = x + math.cos(self.aim) * 50, y - 100 + math.sin(self.aim) * 50
        D.line(s, INK, (x, y - 100), (gx, gy), 12)
        D.line(s, dk, (x, y - 100), (gx, gy), 7)
        if self.state != "intro" and int(t * 3) % 2:
            D.polygon(s, (255, 230, 90), [(x - 6, y - 144), (x + 6, y - 144), (x, y - 132)])


# ---- 7. SENTRY WALL: three cannons then the core --------------------------------------------------------
class Wall(Boss):
    base_hp = 100
    title = "SENTRY WALL"
    contact = False

    def init(self, g):
        self.x = self.ax1 - 130
        self.right_limit = self.x - 120
        self.cn = [dict(y=self.floor - 360, hp=1.0), dict(y=self.floor - 230, hp=1.0), dict(y=self.floor - 100, hp=1.0)]
        for c in self.cn:
            c["mhp"] = c["hp"] = 28 * g.scale * (1 + .5 * (sum(1 for p in g.players if not p.out) - 1))
            c["cool"] = random.uniform(.5, 1.5)
            c["aim"] = math.pi
            c["hurt"] = 0
        self.core_hp = self.base_hp * g.scale * (1 + .5 * (sum(1 for p in g.players if not p.out) - 1))
        self.core_mhp = self.core_hp
        self.mhp = self.hp = sum(c["mhp"] for c in self.cn) + self.core_mhp
        self.core_cool = 1

    def frac(self):
        return max(0.0, (sum(max(0, c["hp"]) for c in self.cn) + max(0, self.core_hp)) / self.mhp)

    def open(self):
        return all(c["hp"] <= 0 for c in self.cn)

    def zones(self):
        z = [(self.x - 28, self.cn[i]["y"] - 26, 56, 52, "c%d" % i) for i in range(3) if self.cn[i]["hp"] > 0]
        z.append((self.x - 40, self.floor - 300, 80, 120, "core"))
        z.append((self.x - 70, self.floor - 460, 140, 460, "wall"))
        return z

    def vulnerable(self, tag):
        if self.state == "intro" or self.dead:
            return False
        if tag == "wall":
            return False
        if tag == "core":
            return self.open()
        return True

    def hurts_touch(self, tag):
        return False

    def contact_on(self):
        return False

    def hurt(self, g, tag, dmg, owner=None):
        if tag == "core":
            self.core_hp -= dmg*(2 if self.exposed>0 else 1)
            self.hurt_t = .07
            g.sfx("hit", .35)
            if self.core_hp <= 0 and not self.dead:
                self.die(g)
        else:
            c = self.cn[int(tag[1])]
            c["hp"] -= dmg
            c["hurt"] = .07
            g.sfx("hit", .35)
            if c["hp"] <= 0:
                g.boom(self.x, c["y"], 1.6)
                g.shake = .3
        if owner is not None and owner >= 0:
            self.hits += 1
            if self.hits % 5 == 0:
                g.players[owner].score += 10

    def tick(self, g, dt):
        for c in self.cn:
            c["hurt"] = max(0, c["hurt"] - dt)
            if c["hp"] <= 0:
                continue
            p = g.nearest(self.x, c["y"])
            if p and c["cool"]>.48:
                want = math.atan2(p.cy - c["y"], p.x - self.x)
                d = (want - c["aim"] + math.pi) % math.tau - math.pi
                c["aim"] += max(-1.6 * dt, min(1.6 * dt, d))
            c["cool"] -= dt
            if c["cool"] <= 0:
                c["cool"] = random.uniform(1.4, 2.2)
                g.ebullet(self.x + math.cos(c["aim"]) * 30, c["y"] + math.sin(c["aim"]) * 30, math.cos(c["aim"]) * 270, math.sin(c["aim"]) * 270, "bolt")
                g.sfx("bug_shot", .5)
        if self.open():
            self.core_cool -= dt
            if self.core_cool <= 0:
                self.core_cool = 1.8
                self.exposed = .7
                a = aim_ang(g, self.x, self.floor - 240)
                fan(g, self.x - 30, self.floor - 240, a, 5, 16, 250)
                if random.random() < .5:
                    gnats(g, self.x - 40, self.floor - 240, 2)

    def draw(self, s, cx, cy, t):
        x, y = self.x - cx, self.floor - cy
        f = self.flash()
        D.rect(s, INK, (x - 74, y - 464, 148, 466))
        D.rect(s, (70, 76, 100), (x - 70, y - 460, 140, 460))
        for j in range(0, 460, 46):
            D.line(s, (46, 50, 72), (x - 70, y - j), (x + 70, y - j), 3)
            for r in range(3):
                D.circle(s, (130, 140, 170), (x - 56 + r * 56, y - j - 8), 3)
        for i, c in enumerate(self.cn):
            cy_ = c["y"] - cy
            if c["hp"] <= 0:
                D.circle(s, (30, 20, 20), (x - 6, cy_), 22)
                if int(t * 8 + i) % 2:
                    D.circle(s, (255, 120, 40), (x - 6, cy_ - 6), 5)
                continue
            col = WHITE if c["hurt"] > 0 else (170, 90, 200)
            D.circle(s, INK, (x - 6, cy_), 28)
            D.circle(s, col, (x - 6, cy_), 24)
            for i in range(8):
                a=i*math.pi/4
                D.circle(s,INK,(x-6+19*math.cos(a),cy_+19*math.sin(a)),3)
            gx, gy = x - 6 + math.cos(c["aim"]) * 36, cy_ + math.sin(c["aim"]) * 36
            D.line(s, INK, (x - 6, cy_), (gx, gy), 14)
            D.line(s, (110, 70, 140), (x - 6, cy_), (gx, gy), 8)
            D.rect(s, INK, (x - 30, cy_ - 42, 48, 7))
            D.rect(s, (255, 90, 90), (x - 28, cy_ - 40, int(44 * c["hp"] / c["mhp"]), 3))
        cy2 = self.floor - 240 - cy
        D.rect(s, INK, (x - 44, cy2 - 64, 88, 128))
        if self.open():
            col = WHITE if self.hurt_t > 0 else (255, 70, 120)
            D.ellipse(s, col, (x - 36, cy2 - 52, 72, 104))
            D.circle(s, (255, 240, 200), (x - 4, cy2), 16 + int(3 * math.sin(t * 8)))
            D.circle(s, INK, (x - 4, cy2), 6)
        else:
            D.rect(s, (50, 56, 80), (x - 40, cy2 - 60, 80, 120))
            D.line(s, (255, 90, 90), (x - 30, cy2 - 40), (x + 30, cy2 + 40), 3)
            D.line(s, (255, 90, 90), (x + 30, cy2 - 40), (x - 30, cy2 + 40), 3)


# ---- 8. SAND SCORPION -----------------------------------------------------------------------------------
class Scorpion(Boss):
    base_hp = 115
    title = "SAND SCORPION"

    def init(self, g):
        self.x = self.ax1 - 220
        self.face = -1
        self.hidden = False
        self.tail = 0.0
        self.w, self.h = 150, 66
        self.tx = self.x

    def zones(self):
        if self.hidden:
            return []
        z = [(self.x - self.w / 2, self.floor - self.h, self.w, self.h, "body")]
        if self.state=="strike" and .6<=self.st<1.1:
            tx = self.x + self.face * 112
            z.append((tx - 18, self.floor - 140, 36, 140, "tail"))
        return z

    def vulnerable(self, tag):
        return tag in ("body", "tail") and self.state != "intro" and not self.dead and not self.hidden

    def tick(self, g, dt):
        ph2 = self.hp < self.mhp * .5
        p = g.nearest(self.x, self.floor)
        if self.state == "idle":
            if p:
                self.face = 1 if p.x > self.x else -1
                self.x += self.face * (95 if ph2 else 75) * dt
            if self.st > 1.5:
                dist = abs(p.x - self.x) if p else 999
                self.go("strike" if dist < 280 else random.choice(("burrow", "spray")))
        elif self.state == "strike":
            previous = self.tail
            self.tail = min(1,self.st/.6)
            if previous<1 and self.tail==1:
                g.sfx("boom_s", .5)
            if self.st > 1.4:
                self.exposed = .9
                self.tail = 0
                self.go("idle")
        elif self.state == "spray":
            if self.st > .5 and not getattr(self, "_s", 0):
                self._s = 1
                fan(g, self.x + self.face * 70, self.floor - 90, -math.pi / 2 + self.face * .4, 6 if ph2 else 4, 22, 260, "spit", grav=520, r=6)
                g.sfx("bug_spit")
            if self.st > 1.1:
                self._s = 0
                self.go("idle")
        elif self.state == "burrow":
            if self.st < .5:
                pass
            elif self.st < 1.5:
                self.hidden = True
                if p:
                    self.x += (p.x - self.x) * min(1, 2.2 * dt)
            elif self.st < 2.0:
                if int(self.st * 20) % 2:
                    g.spark(self.x, self.floor, (230, 200, 130), 2)
            else:
                self.hidden = False
                g.shake = .35
                g.sfx("boom_s")
                ring(g, self.x, self.floor - 40, 8, 220)
                self.go("idle")
        self.x = clamp(self.x, self.ax0 + 90, self.ax1 - 90)

    def draw(self, s, cx, cy, t):
        x, y = self.x - cx, self.floor - cy
        f = self.flash()
        if self.hidden:
            if self.st > 1.5 and int(t * 16) % 2:
                D.polygon(s, (255, 90, 60), [(x - 30, y), (x + 30, y), (x, y - 20)])
            for k in range(6):
                D.circle(s, (230, 200, 130), (x + math.sin(t * 9 + k) * 40, y - 3 - (k % 3) * 3), 5)
            return
        body, dk = blit_flash((200, 120, 60), f), blit_flash((110, 60, 36), f)
        fc = self.face
        step = int(t * 8) % 2
        for k in range(4):
            lx = x - 48 + k * 32
            D.line(s, INK, (lx, y - 26), (lx + (-14 if k % 2 else 14) * fc * (1 if step else -1) * .6, y), 7)
            D.line(s, dk, (lx, y - 26), (lx + (-14 if k % 2 else 14) * fc * (1 if step else -1) * .6, y), 3)
        D.ellipse(s, INK, (x - 78, y - 74, 156, 56))
        D.ellipse(s, body, (x - 74, y - 70, 148, 48))
        D.ellipse(s, blit_flash((250, 180, 100), f), (x - 50, y - 68, 80, 14))
        for i in range(-2,3):
            u=x+i*18
            D.lines(s,dk,False,[(u-4,y-60),(u+1,y-44),(u-3,y-28)],5)
            D.circle(s,(254,196,90),(u+7,y-42),4)
        hx = x + fc * 70
        D.circle(s, INK, (hx, y - 46), 22)
        D.circle(s, body, (hx, y - 46), 19)
        D.circle(s, (255, 240, 120), (hx + fc * 8, y - 52), 5)
        for sd in (-1, 1):
            D.line(s, INK, (hx, y - 42 + sd * 8), (hx + fc * 40, y - 36 + sd * 22), 10)
            D.circle(s, INK, (hx + fc * 42, y - 36 + sd * 22), 12)
            D.circle(s, dk, (hx + fc * 42, y - 36 + sd * 22), 8)
        # tail arcs over the back
        bx = x - fc * 70
        reach = self.tail if self.st<1.1 else max(0,(1.4-self.st)/.3)*self.tail
        tip = bx+fc*(32+150*reach)
        pts = [(bx+(tip-bx)*j/10,y-52-92*math.sin(j*math.pi/20)) for j in range(11)]
        if self.state=="strike" and .6<=self.st<1.1:
            pts.append((tip,y-6))

        D.lines(s, INK, False, pts, 12)
        D.lines(s, body, False, pts, 7)
        for point in pts[:-1:2]:
            D.circle(s,dk,point,9)
            D.circle(s,body,point,6)
        D.circle(s, (255, 90, 90), pts[-1], 8)


# ---- 9. ABYSS LEVIATHAN ---------------------------------------------------------------------------------
class Leviathan(Boss):
    base_hp = 150
    title = "ABYSS LEVIATHAN"

    def init(self, g):
        self.x = self.ax1 - 90
        self.y = 260
        self.cool = 1.0
        self.mouth = 0
        self.slam = []
        self.right_limit = self.ax1 - 240

    def zones(self):
        z = [(self.x - 90, self.y - 80, 180, 160, "head")]
        return z + [(c[0] - 34, self.floor - 280, 68, 280, "tent") for c in self.slam if c[2] == "up"]

    def vulnerable(self, tag):
        return tag == "head" and self.state != "intro" and not self.dead

    def tick(self, g, dt):
        ph2 = self.hp < self.mhp * .5
        self.y = 250 + math.sin(self.t * (1.4 if ph2 else .9)) * 120
        self.mouth = max(0, self.mouth - dt)
        self.cool -= dt
        if self.cool <= 0:
            k = self.choose_move(("fan","bubbles","tent"))
            if k!="tent":
                self.exposed = .6
            if k == "fan":
                self.mouth = .6
                a = aim_ang(g, self.x - 60, self.y)
                fan(g, self.x - 80, self.y, a, 7 if ph2 else 5, 14, 270)
                g.sfx("bug_shot")
            elif k == "bubbles":
                self.mouth = .6
                for _ in range(3):
                    b = g.ebullet(self.x - 80, self.y + random.uniform(-30, 30), -random.uniform(110, 170), random.uniform(-60, 60), "orb", r=8, life=7)
            else:
                for p in [p for p in g.players if p.alive][:2 if ph2 else 1]:
                    self.slam.append([clamp(p.x, self.ax0 + 60, self.right_limit - 20), 0.0, "warn"])
            self.cool = 1.6 if ph2 else 2.3
        for c in self.slam:
            c[1] += dt
            if c[2] == "warn" and c[1] > .9:
                c[2], c[1] = "up", 0
                g.shake = .3
                g.sfx("boom_s")
            elif c[2] == "up" and c[1] > 1.1:
                c[2] = "dead"
        self.slam = [c for c in self.slam if c[2] != "dead"]

    def draw(self, s, cx, cy, t):
        x, y = self.x - cx, self.y - cy
        f = self.flash()
        for c in self.slam:
            tx = c[0] - cx
            fy = self.floor - cy
            if c[2] == "warn":
                if int(t * 14) % 2:
                    D.rect(s, (255, 90, 60), (tx - 34, fy - 4, 68, 4))
            else:
                D.rect(s, INK, (tx - 38, fy - 284, 76, 286))
                D.rect(s, blit_flash((40, 150, 160), f), (tx - 34, fy - 280, 68, 280))
                for j in range(0, 280, 36):
                    D.circle(s, (160, 255, 240), (tx, fy - j - 14), 8)
        for j in range(6):
            D.circle(s, INK, (x + 70 + j * 40, y + math.sin(t * 2 + j) * 26 + j * 12), 38 - j * 3)
            D.circle(s, blit_flash((30, 120, 140), f), (x + 70 + j * 40, y + math.sin(t * 2 + j) * 26 + j * 12), 34 - j * 3)
        D.ellipse(s, INK, (x - 98, y - 88, 196, 176))
        D.ellipse(s, blit_flash((40, 140, 160), f), (x - 94, y - 84, 188, 168))
        D.ellipse(s, blit_flash((90, 210, 210), f), (x - 70, y - 78, 120, 40))
        for i in range(3):
            u=x+15+i*18
            D.arc(s,INK,(u-16,y-31,32,77),-1.1,1.1,6)
            D.arc(s,(119,255,224),(u-20,y-31,32,77),-.9,.9,3)
        mh = 18 + int(self.mouth * 60)
        D.ellipse(s, INK, (x - 96, y - 6, 70, mh))
        D.ellipse(s, (255, 90, 120), (x - 90, y - 2, 58, max(4, mh - 8)))
        for k in range(5):
            D.polygon(s, WHITE, [(x - 90 + k * 12, y - 4), (x - 82 + k * 12, y - 4), (x - 86 + k * 12, y + 8)])
        D.circle(s, INK, (x - 40, y - 38), 16)
        D.circle(s, (255, 240, 120), (x - 42, y - 38), 12)
        D.circle(s, INK, (x - 46, y - 38), 5)
        for k in range(4):
            D.circle(s, (120, 255, 235), (x + 10 + k * 22, y - 56 + (k % 2) * 8), 5)


# ---- 10. THE OVERMIND -----------------------------------------------------------------------------------
def brain_shell(flash):
    import art
    def make_shell():
        # Left cranial plates mirrored around the central eye socket.
        rows = [
            ".........kkkkkkk",
            ".....k.kkhhhpplk",
            "....kfkphppplppl",
            "...kffkpplllplpp",
            "..kffkplphhplphp",
            "..kfkdlhppplplpp",
            ".kkkdklplllplllp",
            ".kmdmkkppppppppp",
            "kmhhdmkkdddddddd",
            "kmdldmdkkkkkkkkk",
            "kmlldmdk........",
            "kmdmdmmk........",
            "kmmdddmk........",
            "kdhmdmmk........",
            "kdmmdmmk........",
            "kddmdmdk........",
            ".kmdddmkk.......",
            ".kkmdmdkkkkkkkkk",
            "..kddmdkdlllllld",
            "..kkmdmdkkdddddk",
            "...kkmdmdkkkkkkk",
            "....kkdmdkfkkfff",
            "......kkkffk.kkk",
            "........kfk.....",
            "........kk......"]
        pal=dict(k=INK,m=(156,41,109),d=(86,23,85),l=(201,59,122),
                 h=(255,183,192),p=(255,114,165),f=(255,225,165))
        left=art.S(16,len(rows))
        for j,row in enumerate(rows):
            for i,key in enumerate(row):
                if key in pal:
                    left.set_at((i,j),blit_flash(pal[key],flash))
        shell=art.S(32,len(rows))
        shell.blit(left,(0,0))
        shell.blit(pygame.transform.flip(left,True,False),(16,0))
        return art.up(shell,6)
    return art.cached(("brain",flash),make_shell)


class Overmind(Boss):
    BEAM_SPANS = ((100,245),(351,800))
    base_hp = 240
    title = "THE OVERMIND"

    def init(self, g):
        self.x = self.ax0 + CW / 2
        self.y = 190
        self.bx = self.x
        self.cool = 1.5
        self.rot = 0
        self.beam = None
        self.slam = []

    def phase(self):
        return 1 if self.hp > self.mhp * .66 else 2 if self.hp > self.mhp * .33 else 3

    def zones(self):
        return [(self.x - 85, self.y - 70, 170, 130, "brain")] + [(c[0] - 30, self.floor - 240, 60, 240, "tent") for c in self.slam if c[2] == "up"]

    def vulnerable(self, tag):
        return tag == "brain" and self.state != "intro" and not self.dead

    def tick(self, g, dt):
        ph = self.phase()
        if not self.beam:
            self.x += (self.bx+math.sin(self.t*(.5+.15*ph))*260-self.x)*min(1,dt*6)
            self.y = 190 + math.sin(self.t * 1.3) * 30
        self.rot += dt * (.8 + .4 * ph)
        self.cool -= dt
        if self.beam:
            self.beam[1] += dt
            if 1.0<self.beam[1]<=2.0:
                a = self.beam[0] + (self.beam[1] - 1.0) * self.beam[2]
                # Leave a safe pocket inside the sweep. Test the visible ray directly.
                for p in g.players:
                    if not p.alive or p.inv>0 or p.barrier>0:
                        continue
                    dx,dy = p.x-self.x,p.cy-self.y
                    along = dx*math.cos(a)+dy*math.sin(a)
                    if any(lo<=along<=hi for lo,hi in self.BEAM_SPANS) and abs(dx*math.sin(a)-dy*math.cos(a))<14:
                        g.hurt_player(p)
            if self.beam[1] > 2.0:
                self.beam = None
                self.exposed = 1.2
                self.cool = 1.55
        if self.cool <= 0 and not self.beam:
            opts = [("ring", 3), ("fan", 3), ("gnat", 2)]
            if ph >= 2:
                opts += [("beam", 3), ("tent", 3)]
            if ph >= 3:
                opts += [("double", 3)]
            k = self.choose_move([move for move,weight in opts for _ in range(weight)])
            if k == "ring":
                ring(g, self.x, self.y + 10, 14, 160, self.rot)
                ring(g, self.x, self.y + 10, 14, 110, self.rot + .2)
            elif k == "fan":
                fan(g, self.x, self.y + 30, aim_ang(g, self.x, self.y), 7, 14, 250)
            elif k == "gnat":
                gnats(g, self.x, self.y + 20, 3 + ph)
                g.sfx("spawn")
            elif k == "beam":
                base = aim_ang(g, self.x, self.y)
                self.beam = [base - .55, 0.0, 1.1 * random.choice((-1, 1))]
                if self.beam[2] < 0:
                    self.beam[0] = base + .55
            elif k == "tent":
                for p in [p for p in g.players if p.alive][:2]:
                    self.slam.append([clamp(p.x, self.ax0 + 60, self.ax1 - 60), 0.0, "warn"])
            elif k == "double":
                ring(g, self.x, self.y, 18, 170, self.rot)
                gnats(g, self.x, self.y, 3)
            self.cool = {1: 2.4, 2: 2.0, 3: 1.5}[ph]
        for c in self.slam:
            c[1] += dt
            if c[2] == "warn" and c[1] > .9:
                c[2], c[1] = "up", 0
                g.shake = .3
                g.sfx("boom_s")
            elif c[2] == "up" and c[1] > 1.0:
                c[2] = "dead"
        self.slam = [c for c in self.slam if c[2] != "dead"]

    def draw(self, s, cx, cy, t):
        x, y = self.x - cx, self.y - cy
        f = self.flash()
        ph = self.phase()
        for c in self.slam:
            tx = c[0] - cx
            fy = self.floor - cy
            if c[2] == "warn":
                if int(t * 14) % 2:
                    D.rect(s, (255, 90, 60), (tx - 30, fy - 4, 60, 4))
            else:
                D.rect(s, INK, (tx - 34, fy - 244, 68, 246))
                D.rect(s, blit_flash((200, 60, 140), f), (tx - 30, fy - 240, 60, 240))
                for j in range(0, 240, 30):
                    D.circle(s, (255, 190, 230), (tx, fy - j - 14), 7)
        if self.beam and self.beam[1] > .0:
            a = self.beam[0] + max(0, self.beam[1] - 1.0) * self.beam[2]
            for lo,hi in self.BEAM_SPANS:
                start = (x+lo*math.cos(a),y+lo*math.sin(a))
                end = (x+hi*math.cos(a),y+hi*math.sin(a))
                if self.beam[1]<=1:
                    D.line(s,(255,126,149),start,end,3)
                else:
                    D.line(s,(255,60,100),start,end,10)
                    D.line(s,WHITE,start,end,4)
                D.circle(s,(89,255,192),end if lo==100 else start,6)

        for k in range(8):
            a = k * math.tau / 8 + self.rot * .5
            pts = [(x + math.cos(a + math.sin(t * 2 + j) * .12) * (50 + j * 16), y + 20 + math.sin(a) * (30 + j * 8)) for j in range(6)]
            for j,point in enumerate(pts):
                D.circle(s,INK,point,17-j)
                D.circle(s,(114,23,92),point,14-j)
                D.rect(s,(255,123,193),(point[0]-6,point[1]-8,9,4))
                if j==5:
                    D.circle(s,(255,202,124),point,5)
        s.blit(brain_shell(f),(x-96,y-80))

        for z in (-1,1):
            for i in range(3):
                u=x+z*(61-i*7)
                v=y-26+i*28
                D.circle(s,(103,23,88),(u,v),12)
                D.circle(s,(246,145,190),(u,v),8)
                D.circle(s,INK,(u-z*3,v),5)
                D.circle(s,WHITE,(u-3,v-3),2)


        D.ellipse(s, INK, (x - 40, y - 28, 80, 52))
        D.ellipse(s, WHITE, (x - 36, y - 24, 72, 44))
        for sign in (-1,1):
            D.lines(s,INK,False,[(x+sign*40,y-39),(x+sign*24,y-36),(x,y-21)],8)
            D.lines(s,(254,172,191),False,[(x+sign*40,y-42),(x+sign*24,y-39),(x,y-24)],3)
        irisx = x + math.cos(t * .8) * 10
        D.circle(s, (255, 70 if ph > 1 else 200, 110), (irisx, y - 2), 17)
        D.circle(s, INK, (irisx, y - 2), 8)
        D.circle(s,WHITE,(irisx-5,y-10),4)


BOSS_CLASSES = dict(mandible=Mandible, spore=Spore, worm=Worm, moth=Moth, colossus=Colossus, tank=Tank, wall=Wall,
                    scorpion=Scorpion, leviathan=Leviathan, overmind=Overmind)
NAMES = {k: v.title for k, v in BOSS_CLASSES.items()}


def make(kind, g):
    return BOSS_CLASSES[kind](g)
