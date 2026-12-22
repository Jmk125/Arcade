"""Boss fights. Each boss is a small state machine with zones() hit rectangles and a draw(). Arena = the last screen of a stage."""
import math
from math import sin,cos,pi
import random

import pygame
import beasts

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

    def hurts_touch(self,tag):
        return self.state!="stun"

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
        beasts.walker(self,s,cx,cy,t)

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
        self.charge_damage = 0
        self.cool = 1.5
        self.rot = 0

    def zones(self):
        return [(self.x - self.r, self.y - self.r, self.r * 2, self.r * 1.7, "body")]

    def hurt(self,g,tag,dmg,owner=None):
        super().hurt(g,tag,dmg,owner)
        if self.cool<.75 and not self.dead:
            self.charge_damage += dmg
            if self.charge_damage>=4:
                self.next_spore=(self.next_spore+1)%3
                self.cool,self.charge_damage,self.exposed=1.85,0,1.
                g.spark(self.x,self.y,(243,86,137),14)
                g.float_text(self.x,self.y-78,"BLOOM BROKEN",(115,248,255))

    def tick(self, g, dt):
        ph2 = self.hp < self.mhp * .5
        self.x = self.bx + math.sin(self.t * .9) * 300
        self.y = 170 + math.sin(self.t * 1.7) * 36
        self.cool -= dt
        self.rot += dt * (1.6 if ph2 else .9)
        if self.cool <= 0:
            self.charge_damage = 0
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
        beasts.bloom(self,s,cx,cy,t)

# ---- 3. BORE WORM: erupts under your feet ---------------------------------------------------------------
class Worm(Boss):
    base_hp = 100
    title = "BORE WORM"
    contact = True

    def init(self, g):
        self.cols = []        # [x, t, state]
        self.cool = 1.0

    def zones(self):
        out = []
        for root,age,state in self.cols:
            if state!="up":
                continue
            spine = beasts.worm_pose(root,age,self.floor)
            x,y = spine[-1]
            if y-42<self.floor:
                out.append((x-44,y-42,88,min(84,self.floor-y+42),"maw"))
            if y>=self.floor:
                continue
            for x,y in spine[:-1]:
                out.append((x-34,y-11,68,min(22,self.floor-y+11),"worm"))
        return out

    def hurt(self,g,tag,dmg,owner=None):
        super().hurt(g,tag,dmg*(1.5 if tag=="maw" else 1),owner)

    def tick(self,g,dt):
        angry = self.hp < self.mhp*.5
        self.cool -= dt
        if self.cool<=0 and not self.cols:
            targets = [p.x for p in g.alive_players()]
            for i in range(3 if angry else 2):
                choices = [clamp(x,self.ax0+100,self.ax1-100) for x in targets]
                choices.extend(self.ax0+j for j in range(110,860,30))
                free = [x for x in choices if all(abs(x-c[0])>=205 for c in self.cols)]
                if free:
                    x = free[0] if free[0] in choices[:len(targets)] else random.choice(free)
                    self.cols.append([x,0.,"warn"])
            g.sfx("warning",.6)
            self.cool = 3.45 if angry else 4.15
        for c in self.cols:
            c[1] += dt
            if c[2]=="warn" and c[1]>=.9:
                c[2],c[1] = "up",0.
                self.exposed = .72
                g.shake = .3
                g.sfx("boom_s")
            elif c[2]=="up":
                if c[1]-dt<1.15<=c[1]:
                    x,y=beasts.worm_pose(c[0],c[1],self.floor)[-1]
                    fan(g,x,y,aim_ang(g,x,y),3 if angry else 1,18,194,"spit",grav=120,r=5)
                if c[1]>=2.33:
                    c[2]="dead"
                    g.spark(c[0],self.floor,(198,138,164),9)
        self.cols = [c for c in self.cols if c[2]!="dead"]

    def draw(self, s, cx, cy, t):
        beasts.worm(self,s,cx,cy,t)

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
                    if not self.exposed:
                        for sign in (-1,1):
                            g.ebullet(self.x,self.y+43,sign*178,0,"needle",r=5)
                        g.sfx("bug_shot")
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
        beasts.moth(self,s,cx,cy,t)

# ---- 5. MAGMA COLOSSUS: slams the floor -----------------------------------------------------------------
class Colossus(Boss):
    base_hp = 130
    title = "MAGMA COLOSSUS"

    def init(self, g):
        self.x = self.ax1 - 120
        self.waves = []
        self.followup = 0
        self.next_attack = "slam"
        self.fist_damage = 0
        self.rocks = []
        self.cool = 1.0
        self.arm = 0.0
        self.mouth = 0.0
        self.right_limit = self.x - 100

    def fist_y(self):
        lift=max(0,1-self.cool/.7) if self.next_attack=="slam" else 0
        return self.floor-120+2*int(self.arm*37-lift*65)

    def zones(self):
        z=[(self.x-120,self.floor-330,240,330,"body")]
        if self.next_attack=="slam" and self.cool<1:
            z.insert(0,(self.x-196,self.fist_y()-40,80,80,"fist"))
        return z

    def hurts_touch(self,tag):
        return tag!="fist"

    def hurt(self,g,tag,dmg,owner=None):
        super().hurt(g,tag,dmg,owner)
        if tag=="fist" and self.next_attack=="slam":
            self.fist_damage+=dmg
            if self.fist_damage>=3:
                g.boom(self.x-156,self.fist_y(),.7)
                self.next_attack,self.cool,self.exposed="rain",2.,1.4
                g.float_text(self.x-156,self.floor-225,"SLAM BROKEN",(115,248,255))

    def vulnerable(self, tag):
        return self.state != "intro" and not self.dead

    def tick(self, g, dt):
        ph2 = self.hp < self.mhp * .5
        self.cool -= dt
        self.arm = max(0, self.arm - dt * 3)
        self.mouth = max(0, self.mouth - dt)
        if self.cool <= 0:
            self.fist_damage = 0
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
        beasts.colossus(self,s,cx,cy,t)
        y = self.floor-cy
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
        return (tag=="dome" or (tag=="hull" and self.exposed>0)) and super().vulnerable(tag)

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
        beasts.tank(self,s,cx,cy,t)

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
        z = [(self.x - 36, self.cn[i]["y"] - 36, 72, 72, "c%d" % i) for i in range(3) if self.cn[i]["hp"] > 0]
        # The backplate must sit behind the sockets, including for diagonal shots.
        if self.open():
            z.append((self.x - 46, self.floor - 286, 92, 92, "core"))
        z.append((self.x + 48, self.floor - 460, 22, 460, "wall"))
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
                for other in self.cn:
                    other["cool"]=max(1.35,other["cool"])
                if self.open():
                    self.exposed=1.
                    g.float_text(self.x-48,self.floor-308,"CORE ONLINE",(115,248,255))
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
        beasts.wall(self,s,cx,cy,t)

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

    def hurt(self,g,tag,dmg,owner=None):
        if tag=="tail" and self.state=="strike":
            self.tail=0
            self.go("idle")
            self.exposed=1.55
            g.spark(self.x+self.face*112,self.floor-50,(255,156,61),12)
        super().hurt(g,tag,dmg,owner)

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
        beasts.walker(self,s,cx,cy,t,True)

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
        self.tent_hp = {}
        self.right_limit = self.ax1 - 240

    def zones(self):
        z = [(self.x - 90, self.y - 80, 180, 160, "head")]
        return z + [(c[0]-34,self.floor-280,68,280,f"arm{i}") for i,c in enumerate(self.slam) if c[2]=="up"]

    def hurt(self,g,tag,dmg,owner=None):
        if tag.startswith("arm"):
            c = self.slam[int(tag[3:])]
            if c[2]!="up":
                return
            self.tent_hp[id(c)]=self.tent_hp.get(id(c),4)-dmg
            if self.tent_hp[id(c)]<=0:
                c[2]="dead"
                self.exposed=1.3
                g.boom(c[0],self.floor-100,1.)
            return
        super().hurt(g,tag,dmg,owner)

    def vulnerable(self, tag):
        return (tag=="head" or tag.startswith("arm")) and super().vulnerable(tag)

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
                self.tent_hp.clear()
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
        beasts.leviathan(self,s,cx,cy,t)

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
        self.last_phase = 1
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
            if ph>self.last_phase:
                self.last_phase=ph
                k="beam" if ph==2 else "tent"
                self.last_move=k
                g.sfx("warning")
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
                beasts.tentacle(s,tx,fy,240,t,(205,55,125))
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


class Encounter(Boss):
    """Parts have stable names so a piercing projectile cannot hit one twice."""
    contact = False
    hint = "OPEN FIRE"
    base_hp = 96

    def __init__(self,g):
        self.parts = {}
        self.weak = {}
        self.cool = 1.
        self.cycle = 0
        self.trapped = {}
        self.targets = []
        super().__init__(g)
        self.players=g.players
        self.x,self.y = self.ax0+650,235
        self.setup(g)

    def setup(self,g):
        pass

    def part(self,key,hp):
        self.parts[key] = hp*self.mhp/self.base_hp

    def box(self,key,x,y,w,h):
        return x-w/2,y-h/2,w,h,key

    def vulnerable(self,tag):
        return super().vulnerable(tag) and (self.parts.get(tag,1)>0)

    def hurt(self,g,tag,dmg,owner=None):
        if not self.vulnerable(tag):
            return
        if tag in self.parts:
            self.parts[tag] -= dmg
            self.weak[tag] = self.t+.09
            g.sfx("hit",.4)
            if self.parts[tag]<=0:
                for x,y,w,h,k in self.zones():
                    if k==tag:
                        g.boom(x+w/2,y+h/2,.8)
                        break
                self.broken(g,tag)
            return
        super().hurt(g,tag,dmg,owner)

    def broken(self,g,tag):
        pass

    def standing(self,prefix):
        return [k for k,hp in self.parts.items() if k.startswith(prefix) and hp>0]

    def ledge(self,g,col,up,w,on):
        for i in range(w):
            x,y = g.lv.arena_x0+col+i,ARENA_ROW-up
            tile=ONEWAY if on else AIR
            if g.lv.tile(x,y)!=tile:
                g.lv.set(x,y,tile)
                g.tile_dirty.add((x,y))

    def timer(self,dt,period):
        self.cool-=dt
        if self.cool>0:
            return False
        self.cool=period
        self.cycle+=1
        return True

    def volley(self,g,x,y,count=3,speed=218):
        fan(g,x,y,aim_ang(g,x,y),count,16,speed)
        g.sfx("bug_shot",.6)

    def die(self,g):
        for i in list(self.trapped):
            self.release(g,i)
        super().die(g)

    def catch(self,g,p):
        if p.alive and p.inv<=0 and p.barrier<=0 and p.i not in self.trapped:
            self.trapped[p.i]=[0.,0]
            g.sfx("bug_roar")
            g.float_text(p.x,p.y-72,"TAP FIRE!",(255,227,82))

    def release(self,g,i):
        if self.trapped.pop(i,None)!=None:
            p=g.players[i]
            p.inv=max(p.inv,.95)
            g.spark(p.x,p.cy,(100,244,255),15)

    def control(self,g,p,inp,dt):
        lock=self.trapped.get(p.i)
        if lock is not None:
            lock[0]+=dt
            if inp.get("firep"):
                lock[1]+=1
                g.sfx("hit",.4)
            if lock[1]>=5 or lock[0]>=3.6:
                if lock[1]<5:
                    g.hurt_player(p)
                self.release(g,p.i)
            return dict(mx=0,my=0,fire=False,jump=False,jumpp=False,lock=True)
        return inp

    def draw(self,s,cx,cy,t):
        import menagerie
        menagerie.draw(s,self,cx,cy,t)


class Orchid(Encounter):
    title="ORCHID QUEEN"
    hint="CUT FOUR BLOOMS"

    def setup(self,g):
        self.x,self.y=self.ax0+480,295
        for i in range(4):
            self.part(f"bud{i}",8)
        self.bite=None
        self.eaten=0

    def zones(self):
        return [self.box(f"bud{i}",self.ax0+x,self.floor-40,68,80)
                for i,x in enumerate((130,330,630,830)) if self.parts[f"bud{i}"]>0] or [
                self.box("heart",self.x,self.y,125,134)]

    def tick(self,g,dt):
        opened=not self.standing("bud")
        self.hint="SHOOT HEART" if opened else "CUT FOUR BLOOMS"
        if opened:
            self.y=285+55*math.sin(self.t*1.8)
            if self.hp<self.mhp*.5 and self.eaten<2:
                col=(5,20)[self.eaten]
                self.ledge(g,col,3,5,False)
                g.boom(self.ax0+col*32+80,self.floor-96,1.6)
                self.eaten+=1
        if self.timer(dt,2.55 if opened else 3.25):
            p=g.nearest(self.x,self.y)
            if p:
                self.bite=[p.x,1.15]
            if opened:
                self.volley(g,self.x,self.y)
        if self.bite:
            u,left=self.bite
            self.bite[1]-=dt
            if left>0>=self.bite[1]:
                for p in g.alive_players():
                    if abs(p.x-u)<44 and p.y>self.floor-110:
                        self.catch(g,p)
            if self.bite[1]<-.48:
                self.bite=None
        if self.trapped:
            self.hint="TAP FIRE TO ESCAPE"


class Echo(Encounter):
    title="ECHO REAPER"
    hint="DROP CRYSTALS"

    def setup(self,g):
        self.light=2.
        self.falling=[]
        self.x,self.y=self.ax0+480,155
        for i in range(3):
            self.part(f"gem{i}",2)

    def zones(self):
        return [self.box(f"gem{i}",self.ax0+200+i*280,104,50,66)
                for i in range(3) if self.parts[f"gem{i}"]>0]+[self.box("body",self.x,self.y,105,104)]

    def broken(self,g,tag):
        self.light=4.
        self.falling.append([self.ax0+200+int(tag[-1])*280,104])

    def tick(self,g,dt):
        self.light=max(0,self.light-dt)
        if self.exposed<=0:
            if self.state=="dive":
                u=min(1,self.st/1.45)
                self.x=self.start+(self.dest-self.start)*u
                self.y=168+247*math.sin(u*math.pi)
                if u>=1:
                    self.go("idle")
            else:
                self.x+=clamp(self.ax0+480+300*math.sin(self.t)-self.x,-165*dt,165*dt)
                self.y+=clamp(154-self.y,-130*dt,130*dt)
                if self.timer(dt,2.6):
                    if self.cycle%2:
                        self.volley(g,self.x,self.y,5,175)
                        gnats(g,self.x,self.y,2)
                    else:
                        self.start=self.x
                        self.dest=self.ax0+(135 if self.x>self.ax0+480 else 825)
                        self.go("dive")
        for gem in self.falling[:]:
            gem[1]+=460*dt
            if abs(gem[0]-self.x)<84 and abs(gem[1]-self.y)<64:
                self.go("idle")
                self.exposed=2.
                self.cool=1.4
                g.boom(*gem,1)
                self.falling.remove(gem)
            elif gem[1]>self.floor:
                self.falling.remove(gem)
        if not self.standing("gem") and self.light<=0:
            for k in self.parts:
                self.part(k,2)
        self.hint="DODGE DIVE" if self.state=="dive" else "DROP CRYSTALS"

    def contact_on(self):
        return self.state=="dive" and not self.dead


class Cryo(Encounter):
    title="CRYOTITAN"
    hint="BREAK ICE"

    def setup(self,g):
        self.x,self.y=self.ax0+720,self.floor-104
        self.ice=0
        self.face=-1
        self.slide={}
        for i in range(3):
            self.part(f"ice{i}",11)

    def zones(self):
        return [self.box(f"ice{i}",self.x,self.floor-40-76*i,160,76)
                for i in range(3) if self.parts[f"ice{i}"]>0] or [self.box("body",self.x,self.y,134,205)]

    def control(self,g,p,inp,dt):
        if not self.dead and self.ice>0 and p.ground and p.i not in self.trapped:
            old=self.slide.get(p.i,0)
            self.slide[p.i]=old+(inp["mx"]-old)*min(1,dt*4)
            inp=dict(inp,mx=self.slide[p.i])
        else:
            self.slide[p.i]=0
        return super().control(g,p,inp,dt)

    def tick(self,g,dt):
        self.ice=max(0,self.ice-dt)
        if self.state=="breath":
            self.hint="JUMP FROST"
            if self.st>=1.05:
                self.ice=3.8
                for p in g.alive_players():
                    if p.y>self.floor-71:
                        self.catch(g,p)
                self.go("idle")
        elif self.state=="charge":
            if self.st>.85:
                self.x+=self.face*365*dt
                if not self.ax0+86<self.x<self.ax1-86:
                    self.exposed=1.5
                    self.go("idle")
        elif self.timer(dt,2.45):
            if not self.standing("ice") and self.cycle%2==0:
                self.face=1 if self.x<self.ax0+480 else -1
                self.go("charge")
                self.hint="EVADE CHARGE"
            else:
                self.go("breath")
        else:
            self.hint="BREAK ICE" if self.standing("ice") else "HIT TITAN"
        if self.trapped:
            self.hint="TAP FIRE / RESCUE"

    def contact_on(self):
        return self.state=="charge" and self.st>.85 and not self.dead


class Furnace(Encounter):
    title="FURNACE SERPENT"
    hint="BAIT A BITE"

    def setup(self,g):
        self.x,self.y=self.ax0+480,350
        self.lava=0
        self.tanks=[self.ax0+160,self.ax0+800]
        self.bite=self.x
        self.spine=[]

    def zones(self):
        return [self.box("head",self.x,self.y,88,78)]+[
            self.box("vent"+str(i),x,y,52,50) for i,(x,y) in enumerate(self.spine) if i%3==1 and y<self.floor]

    def hurt(self,g,tag,dmg,owner=None):
        super().hurt(g,tag,dmg*1.5 if tag.startswith("vent") else dmg,owner)

    def tick(self,g,dt):
        u=self.st
        self.lava=max(0,math.sin((self.t-3.5)*1.32))*114
        for p in g.alive_players():
            if self.lava>12 and p.y>self.floor-self.lava+5:
                g.hurt_player(p)
        if self.state=="idle":
            self.hint="HIT HOT VENTS"
            self.x=self.ax0+480+326*math.sin(u*1.7)
            self.y=362-179*abs(math.sin(u*1.7))
            if u>3.7:
                p=g.nearest(self.x,self.y)
                self.bite=p.x if p else self.tanks[0]
                self.origin=(self.x,self.y)
                self.go("bite")
        elif self.state=="bite":
            self.hint="BAIT COOLANT"
            if u<.7:
                p=g.nearest(self.x,self.y)
                if p:self.bite=p.x
            k=clamp((u-1.25)*2.6,0,1)
            self.x=self.origin[0]+(self.bite-self.origin[0])*k
            self.y=self.origin[1]+(self.floor-55-self.origin[1])*k
            if k>=1:
                if min(abs(self.x-x) for x in self.tanks)<77:
                    self.exposed=2.4
                    g.spark(self.x,self.y,(81,230,255),22)
                else:
                    self.volley(g,self.x,self.y,5)
                self.go("rest")
        elif u>1 and self.exposed<=0:
            self.go("idle")
        self.spine=[(self.x+math.sin(i*.39)*135*clamp((self.ax0+480-self.x)/110,-1,1),
                     self.y+24*(i+1)) for i in range(13)]

    def contact_on(self):
        return self.state=="bite" and self.st>1.25 and not self.dead

    def hurts_touch(self,tag):
        return tag=="head"


class Empress(Encounter):
    title="BROOD EMPRESS"
    hint="SEVER TUBES"

    def setup(self,g):
        self.x,self.y=self.ax0+480,164
        self.eggs={}
        for i in range(4):
            self.part(f"tube{i}",7)

    def tubes(self):
        return [(self.ax0+x,self.floor-56) for x in (104,286,674,856)]

    def zones(self):
        z=[self.box(k,*v[:2],36,42) for k,v in self.eggs.items() if self.parts[k]>0]
        z.extend(self.box(f"tube{i}",x,y,49,106) for i,(x,y) in enumerate(self.tubes()) if self.parts[f"tube{i}"]>0)
        return z+[self.box("body",self.x,self.y,150,118)]

    def tick(self,g,dt):
        n=len(self.standing("tube"))
        if n:
            self.hp=min(self.mhp,self.hp+dt*n*.48)
            self.x=self.ax0+480+185*math.sin(self.t*1.3)
        else:
            self.hint="DODGE BROOD"
            self.y=min(self.floor-68,self.y+dt*280)
            self.x+=clamp(self.ax0+480+346*math.sin(self.t)-self.x,-240*dt,240*dt)
        if self.timer(dt,1.9 if n else 2.5):
            key=f"egg{self.cycle}"
            self.part(key,2)
            self.eggs[key]=[self.x,self.y+50,3.25,self.cycle%3]
            self.volley(g,self.x,self.y,3)
        for key,v in list(self.eggs.items()):
            v[1]=min(self.floor-20,v[1]+dt*186)
            v[2]-=dt
            if v[2]<=0 or self.parts[key]<=0:
                if self.parts[key]>0:
                    from enemies import Enemy
                    e=Enemy(("crawler","hopper","flyer")[v[3]],v[0],v[1],None,g.scale)
                    e.awake=True
                    g.enemies.append(e)
                del self.eggs[key],self.parts[key]

    def contact_on(self):
        return not self.standing("tube") and not self.dead

    def hurts_touch(self,tag):
        return tag=="body"


class Assimilator(Encounter):
    title="ASSIMILATOR"

    def setup(self,g):
        self.arms={}
        for i in range(2):
            self.part(f"arm{i}",13)
        self.x,self.y=self.ax0+640,self.floor-113

    def mounts(self):
        return [(self.x-126,self.y-58),(self.x+109,self.y+35)]

    def zones(self):
        return [self.box(f"arm{i}",x,y,62,66) for i,(x,y) in enumerate(self.mounts())
                if self.parts[f"arm{i}"]>0]+[self.box("body",self.x,self.y,144,152)]

    def broken(self,g,tag):
        x,y=self.mounts()[int(tag[-1])]
        self.arms[tag]=[x,y,7.]

    def copy_shot(self,g,x,y,p):
        weapon=p.weapon
        a=aim_ang(g,x,y)
        if weapon=="S":
            fan(g,x,y,a,5,14,201)
        elif weapon=="L":
            for j in range(6):
                g.ebullet(x,y,cos(a)*(250+34*j),sin(a)*(250+34*j),"needle")
        elif weapon=="F":
            fan(g,x,y,a,6,11,150,"spit",grav=85,r=9,life=1.3)
        else:
            for j in range(3 if weapon=="M" else 1):
                speed=222+54*j
                shot=g.ebullet(x,y,speed*cos(a),speed*sin(a),"orb" if weapon in "BH" else "bolt")
                if weapon=="H":shot.homing=.85
                if weapon=="B":shot.bounce=3

    def tick(self,g,dt):
        self.x=self.ax0+565+201*sin(self.t*.9)
        self.y=self.floor-118+22*cos(self.t*3)
        live=g.alive_players()
        for key,arm in list(self.arms.items()):
            arm[0]+=sin(self.t*3+int(key[-1]))*dt*93
            arm[1]=min(self.floor-45,arm[1]+dt*115)
            arm[2]-=dt
            if arm[2]<=0:
                g.boom(*arm[:2],.7)
                del self.arms[key]
        if not live:return
        self.hint="COPY "+"+".join(p.weapon for p in live)
        if self.timer(dt,1.85):
            for i,(x,y) in enumerate(self.mounts()):
                k=f"arm{i}"
                if self.parts[k]>0:
                    self.copy_shot(g,x,y,live[i%len(live)])
                elif k in self.arms:
                    self.volley(g,*self.arms[k][:2],1)
            if not self.standing("arm"):
                self.exposed=.75
                self.volley(g,self.x,self.y,3)


class Scarab(Encounter):
    title="SCARAB GUARDIAN"
    hint="HIT SWITCHES"

    def setup(self,g):
        self.x,self.y=self.ax0+480,225
        self.switches=[self.ax0+126,self.ax0+834]
        self.turn=0
        self.angle=0
        self.pillars=False
        self.restore=0

    def zones(self):
        if self.exposed:return [self.box("eye",self.x,self.y,104,116)]
        return [self.box(f"switch{i}",u,self.floor-36,58,72) for i,u in enumerate(self.switches)
                if not self.turn & (1<<i)]+[self.box("shield",self.x,self.y,176,166)]

    def vulnerable(self,tag):
        return tag!="shield" and super().vulnerable(tag)

    def hurt(self,g,tag,dmg,owner=None):
        if tag.startswith("switch"):
            self.turn|=1<<int(tag[-1])
            g.sfx("hit")
            if self.turn==3:
                self.exposed=4.5
                self.cool=1.8
        elif tag=="eye" and self.exposed:
            super().hurt(g,tag,dmg,owner)

    def tick(self,g,dt):
        self.angle+=(self.turn*pi/2-self.angle)*min(1,dt*5)
        if not self.exposed and self.turn==3:self.turn=0
        if self.timer(dt,2.35):
            self.pillars=not self.pillars
            for col in (8,18):
                self.ledge(g,col,3,4,self.pillars)
            self.volley(g,self.x,self.y,5)


class Horror(Encounter):
    title="ABYSSAL HORROR"
    hint="HIT SUCKERS"

    def setup(self,g):
        self.x,self.y=self.ax0+480,215
        self.ink=0
        self.pull=0
        for i in range(5):
            self.part(f"arm{i}",10)

    def limbs(self):
        points=[(self.ax0,350),(self.ax0+275,0),(self.ax0+480,self.floor),
                (self.ax0+685,0),(self.ax1,350)]
        for i,(x,y) in enumerate(points):
            if self.parts[f"arm{i}"]<=0:continue
            u=x+(138 if i==0 else -138 if i==4 else 60*sin(self.t*1.9+i))
            v=(151 if i in (1,3) else 326)+72*cos(self.t*1.7+i)
            yield i,x,y,u,v

    def zones(self):
        return [self.box(f"arm{i}",u,v,76,76) for i,x,y,u,v in self.limbs()] or [
            self.box("head",self.x,self.y,202,188)]

    def tick(self,g,dt):
        self.ink=max(0,self.ink-dt)
        self.pull=max(0,self.pull-dt)
        if not self.standing("arm"):
            self.y=min(350,self.y+dt*134)
            self.hint="RESIST PULL" if self.pull else "HIT THE JAWS"
            if self.pull:
                for p in g.alive_players():
                    if abs(p.x-self.x)<64:
                        g.hurt_player(p)
                    elif not p.prone:
                        p.x+=math.copysign(dt*119,self.x-p.x)
        if self.timer(dt,2.45):
            if self.standing("arm"):
                if self.cycle%2:self.ink=1.7
                self.volley(g,self.x,self.y,4)
            else:
                self.pull=1.65
                ring(g,self.x,self.y,10,150)

    def contact_on(self):
        return self.state!="intro" and not self.dead


class Mimic(Encounter):
    title="THE MIMIC"
    hint="BAIT INTO ACID"

    def setup(self,g):
        self.clones={}
        self.memory={0:[],1:[]}
        self.x,self.y=self.ax0+480,275
        self.pools=(self.ax0+262,self.ax0+596)
        self.burn=0

    def zones(self):
        if self.exposed or not self.clones:return [self.box("body",self.x,self.y,128,116)]
        return [self.box(f"copy{i}",x,y-32,56,64) for i,(x,y,_,_) in self.clones.items()]

    def tick(self,g,dt):
        self.burn=max(0,self.burn-dt)
        self.clones.clear()
        for p in g.alive_players():
            history=self.memory[p.i]
            history.append((self.t,p.x,p.y,p.suit,p.fire_anim>.06))
            while len(history)>1 and history[1][0]<self.t-.72:history.pop(0)
            _,px,y,suit,firing=history[0]
            x=self.ax0+self.ax1-px
            self.clones[p.i]=(x,y,suit,firing)
            if y>=self.floor-6 and any(abs(x-u)<34 for u in self.pools) and not self.burn:
                self.exposed=1.8
                self.burn=4.
                g.spark(x,y,(172,247,63),15)
                super().hurt(g,"body",3)
        if self.timer(dt,1.15):
            if self.cycle%5==0:self.exposed=1.35
            if not self.exposed:
                for x,y,suit,firing in self.clones.values():
                    self.volley(g,x,y-38,3 if firing else 1)


class Deck:
    def __init__(self,b,i):
        self.b=b
        self.w=180
        self.x=b.ax0+i*240
        self.y=self.py=b.floor-90
        self.dx=0
        self.collapse=None

    def update(self,dt):
        self.py=self.y
        self.dx=0
        if self.b.dead or self.b.state!="idle":return
        self.dx=-91*dt
        self.x+=self.dx
        if self.collapse is not None:
            self.collapse+=dt
            if self.collapse>.85:self.y+=dt*300
        if self.x+self.w<self.b.ax0:
            self.x+=1200
            self.y=self.py=self.b.floor-90
            self.collapse=None


class Dreadnought(Encounter):
    title="DREADNOUGHT"
    hint="SHOOT MOUNTS"

    def setup(self,g):
        self.x,self.y=self.ax0+528,153
        self.deck=[Deck(self,i) for i in range(5)]
        g.lifts.extend(self.deck)
        for k in ("gun0","gun1","missile","engine0","engine1"):
            self.part(k,10)
        self.bombs=[]
        self.scroll=0

    def vulnerable(self,tag):
        if self.state=="wreck":
            return tag=="reactor" and not self.dead
        return self.state=="idle" and tag in self.parts and super().vulnerable(tag)

    def hurt(self,g,tag,dmg,owner=None):
        if tag=="reactor" and owner is not None and g.players[owner].y>self.floor-75:
            return
        super().hurt(g,tag,dmg,owner)

    def mounts(self):
        for i,k in enumerate(("engine0","gun0","missile","gun1","engine1")):
            if self.parts[k]>0:yield k,self.x+(i-2)*106,self.y+51

    def zones(self):
        if self.state=="wreck":return [self.box("reactor",self.x,self.y-68,83,82)]
        return [self.box(k,x,y,68,58) for k,x,y in self.mounts()]

    def tick(self,g,dt):
        if self.state=="idle":
            self.scroll+=dt*91
            self.x=self.ax0+480+124*sin(self.t)
            self.y=156+14*cos(self.t*2)
            if not any(self.mounts()):
                self.go("crash")
                self.start=self.x,self.y
                self.hint="SHIP FALLING"
                self.bombs.clear()
                g.lifts[:]=[l for l in g.lifts if l not in self.deck]
                for p in g.players:
                    if p.rider in self.deck:p.rider=None
                return
            if self.timer(dt,1.55):
                for k,x,y in self.mounts():
                    if k.startswith("gun"):self.volley(g,x,y,1)
                    if k=="missile":
                        for p in g.alive_players():self.bombs.append([p.x,1.1])
            for p in g.alive_players():
                if p.rider in self.deck and p.rider.collapse is None:p.rider.collapse=0
                if p.ground and p.y>=self.floor-1:
                    p.x=max(self.ax0+15,p.x-dt*91)
                    if p.x<self.ax0+24:g.hurt_player(p)
            for bomb in self.bombs[:]:
                bomb[1]-=dt
                if bomb[1]<=0:
                    g.ebullet(bomb[0],self.y+50,0,440,"rock",r=11)
                    self.bombs.remove(bomb)
        elif self.state=="crash":
            u=min(1,self.st/1.65)
            self.x=self.start[0]+(self.ax0+592-self.start[0])*u
            self.y=self.start[1]+(self.floor-84-self.start[1])*u*u
            if u>=1:
                g.shake=.65
                g.boom(self.x,self.y,2)
                self.go("wreck")
                self.hint="CLIMB WRECK"
                self.ledge(g,9,3,18,True)
                self.ledge(g,15,6,7,True)
        elif self.timer(dt,1.65):
            self.volley(g,self.x,self.y-24,5,186)


class WildBoss(Encounter):
    """A marked attack locks onto the nearest player's current position."""
    def mark(self,g,delay):
        p=g.nearest(self.x,self.y)
        if p:
            self.targets.append([p.x,p.cy,delay])

    def strikes(self,g,dt):
        for target in self.targets[:]:
            x,y,left=target
            target[2]-=dt
            if left>0>=target[2]:
                self.strike(g,x,y)
            if target[2]<-.28:
                self.targets.remove(target)

    def force(self,p):
        return 0

    def remove_deck(self,g,deck):
        if deck in g.lifts:
            g.lifts.remove(deck)
        for obj in g.players+g.items:
            if getattr(obj,"rider",None) is deck:
                obj.rider=None

    def die(self,g):
        for deck in getattr(self,"decks",[]):
            self.remove_deck(g,deck)
        self.targets.clear()
        super().die(g)


class Hollow(WildBoss):
    title="HOLLOW KING"
    hint="CUT GROWTHS"

    def setup(self,g):
        self.x,self.y=self.ax0+615,self.floor-173
        self.walk=False
        for i in range(4):
            self.part(f"growth{i}",8)

    def growths(self):
        for i,(dx,dy) in enumerate(((-122,44),(119,55),(-85,-56),(74,-79))):
            k=f"growth{i}"
            if self.parts[k]>0:
                yield k,self.x+dx,self.y+dy

    def zones(self):
        return [self.box(k,x,y,59,59) for k,x,y in self.growths()] or [
            self.box("heart",self.x,self.y,96,102)]

    def strike(self,g,x,y):
        g.boom(x,self.floor,.7)
        for p in g.alive_players():
            if abs(p.x-x)<50 and p.y>self.floor-90:
                if self.cycle%2:self.catch(g,p)
                else:g.hurt_player(p)

    def tick(self,g,dt):
        self.walk=self.frac()<.45
        if not self.standing("growth"):
            self.hint="RUN AND FIRE" if self.walk else "HIT HEART"
        if self.walk:
            p=g.nearest(self.x,self.y)
            if p:
                self.x+=clamp(p.x-self.x,-88*dt,88*dt)
                self.y=self.floor-165-18*abs(sin(self.t*6))
                for hero in g.alive_players():
                    if abs(hero.x-self.x)<72:g.hurt_player(hero)
        if self.timer(dt,1.65 if self.walk else 2.65):
            self.mark(g,1.)
            self.volley(g,self.x,self.y,3,164)
        self.strikes(g,dt)


class Huntsman(WildBoss):
    title="THE HUNTSMAN"
    hint="SEVER LEGS"

    def setup(self,g):
        self.x,self.y=self.ax0+480,155
        self.phase=0
        self.web={}
        self.sacs={}
        for i in range(8):self.part(f"leg{i}",4)

    def legs(self):
        for i in range(8):
            k=f"leg{i}"
            side=1 if i>=4 else -1
            if self.parts[k]>0:
                yield k,self.x+side*(96+25*(i%4)),self.y-84+52*(i%4)+10*sin(self.t*7+i)

    def zones(self):
        z=[self.box(k,x,y,42,46) for k,x,y in self.legs()]
        z.extend(self.box(k,x,y,46,55) for k,(x,y,_) in self.sacs.items())
        return z+[self.box("pilot" if self.frac()<.4 else "body",self.x,self.y,112,111)]

    def broken(self,g,tag):
        if tag in self.sacs:self.sacs.pop(tag)
        if tag.startswith("leg"):self.exposed=1.1

    def strike(self,g,x,y):
        for p in g.alive_players():
            if abs(p.x-x)<53:self.web[p.i]=self.t+1.9

    def control(self,g,p,inp,dt):
        if self.web.get(p.i,0)>self.t:
            return dict(inp,mx=inp["mx"]*.25,jumpp=False)
        return inp

    def tick(self,g,dt):
        pilot=self.frac()<.4
        self.phase+=dt*(.32+.08*len(self.standing("leg")))
        self.x=self.ax0+480+320*sin(self.phase)
        self.y=141+198*abs(sin(self.phase))**8
        if pilot:self.hint="HIT THE PILOT"
        if self.timer(dt,1.7 if pilot else 2.35):
            self.mark(g,.9)
            self.volley(g,self.x,self.y,5 if pilot else 2)
            k=f"sac{self.cycle}"
            self.part(k,3)
            self.sacs[k]=[self.x,227,3.6]
        for k,v in list(self.sacs.items()):
            v[2]-=dt
            if v[2]<=0:
                self.sacs.pop(k)
                self.parts.pop(k)
                from enemies import Enemy
                e=Enemy("hopper",v[0],v[1],None,g.scale)
                e.awake=True
                e.spiderling=True
                g.enemies.append(e)
        self.strikes(g,dt)


class Stalker(WildBoss):
    title="RAIN STALKER"
    hint="WATCH THE RAIN"

    def setup(self,g):
        self.x,self.y=self.ax0+703,285
        self.start=self.end=self.x
        self.flash_until=0
        self.pull={}
        self.depth=1

    def zones(self):
        return [self.box("body",self.x,self.y,143*self.depth,105*self.depth)]

    def hurt(self,g,tag,dmg,owner=None):
        self.flash_until=self.t+.55
        super().hurt(g,tag,dmg,owner)

    def force(self,p):
        if self.pull.get(p.i,0)>self.t:return clamp((self.x-p.x)*5,-425,425)
        return 0

    def strike(self,g,x,y):
        for p in g.alive_players():
            if abs(p.x-x)<45 and abs(p.cy-y)<65:self.pull[p.i]=self.t+.46

    def tick(self,g,dt):
        rage=self.frac()<.35
        self.hint="DODGE LUNGE" if rage else "WATCH THE RAIN"
        if self.state=="leap":
            u=min(1,self.st/(.62 if rage else 1.1))
            self.x=self.start+(self.end-self.start)*u
            self.depth=1-.48*sin(pi*u)
            self.y=285-161*sin(pi*u)
            if u>=1:self.go("idle")
        elif self.timer(dt,1.1 if rage else 2.1):
            self.mark(g,.82)
            self.volley(g,self.x,self.y,5 if rage else 2)
        elif self.targets and self.targets[0][2]<-.23:
            self.start=self.x
            self.end=self.ax0+(173 if self.x>self.ax0+480 else 787)
            self.go("leap")
        for p in g.alive_players():
            if self.pull.get(p.i,0)>self.t and abs(p.x-self.x)<87:g.hurt_player(p)
        self.strikes(g,dt)


class Roc(WildBoss):
    title="THUNDER ROC"
    hint="DODGE FEATHERS"

    def setup(self,g):
        self.x,self.y=self.ax0+480,146
        self.rods=[]
        self.wind=0
        self.hot=None

    def zones(self):
        return [self.box("chest",self.x,self.y,128,110)]

    def force(self,p):
        return self.wind if not p.prone else 0

    def strike(self,g,x,y):
        self.rods.append([x,1.75])

    def tick(self,g,dt):
        rage=self.frac()<.38
        if self.state=="dive":
            u=min(1,self.st/(1.32 if rage else 1.8))
            self.x=self.ax0+480+self.side*390*cos(pi*u)
            self.y=148+263*sin(pi*u)
            if u>=1:
                self.side*=-1
                if rage and not self.second:
                    self.second=True
                    self.go("dive")
                else:self.go("idle")
        else:
            self.x+=clamp(self.ax0+480+355*sin(self.t)-self.x,-dt*255,dt*255)
            if self.timer(dt,1.8):
                if self.cycle%3==0:
                    self.side=1 if self.x>self.ax0+480 else -1
                    self.second=False
                    self.go("dive")
                else:
                    self.mark(g,.85)
                    self.volley(g,self.x,self.y,3)
                    self.hot=(5 if self.cycle%2 else 20,self.t+1.25)
        self.wind=0 if self.state=="dive" else 105*sin(self.t*4)
        self.hint="DODGE DIVE" if self.state=="dive" else "DUCK FOR WIND"
        self.strikes(g,dt)
        for rod in self.rods[:]:
            rod[1]-=dt
            if rod[1]<-.32:self.rods.remove(rod)
        for p in g.alive_players():
            if any(left<0 and abs(p.x-x)<32 for x,left in self.rods):g.hurt_player(p)
            if self.hot:
                col,when=self.hot
                if 0<self.t-when<1 and abs(p.y-self.floor+96)<4 and 0<p.x-self.ax0-col*32<160:
                    g.hurt_player(p)

    def contact_on(self):
        return self.state=="dive" and not self.dead


class SkyDeck:
    def __init__(self,b,i):
        self.b,self.i=b,i
        self.w=104
        self.dx=0
        self.x,self.y=b.position(i)
        self.py=self.y

    def update(self,dt):
        self.py=self.y
        x,self.y=self.b.position(self.i)
        self.dx=x-self.x
        self.x=x


class Skybreaker(WildBoss):
    title="SKYBREAKER"
    hint="BREAK CANNONS"

    def setup(self,g):
        self.decks=[SkyDeck(self,i) for i in range(6)]
        self.charge={}
        for deck in self.decks:self.part(f"gun{deck.i}",8)
        self.x,self.y=self.position(6)
        self.x+=45

    def position(self,i):
        return self.ax0+73+i*111+63*sin(self.t), self.floor-92+18*sin(self.t*2-i*.75)

    def zones(self):
        return [self.box("gun"+str(a.i),a.x+52,a.y+44,93,78) for a in self.decks
                if a.i not in self.charge] or ([] if self.decks else [self.box("head",self.x,self.y,118,110)])

    def broken(self,g,tag):
        self.charge[int(tag[-1])]=self.t+1.3

    def tick(self,g,dt):
        if self.decks:
            x,y=self.position(6)
            self.x,self.y=x+45,y+25
            for a in self.decks[:]:
                if a not in g.lifts:
                    a.update(dt)
                    g.lifts.append(a)
                if a.i in self.charge:
                    left=self.charge[a.i]-self.t
                    if left<.52:
                        for p in g.alive_players():
                            if p.rider is a:g.hurt_player(p)
                    if left<=0:
                        g.boom(a.x+52,a.y,1)
                        self.remove_deck(g,a)
                        self.decks.remove(a)
            if self.decks and self.timer(dt,1.5):
                for a in self.decks:
                    if a.i not in self.charge and (a.i+self.cycle)%2:
                        self.volley(g,a.x+52,a.y+43,1,154)
        else:
            self.hint="HIT THE HEAD"
            self.x+=clamp(self.ax0+480+345*sin(self.t*2)-self.x,-310*dt,310*dt)
            self.y+=clamp(235+104*cos(self.t*3)-self.y,-268*dt,268*dt)
            if self.timer(dt,1.26):self.volley(g,self.x,self.y,5)

    def vulnerable(self,tag):
        return (tag in self.parts or (tag=="head" and not self.decks)) and super().vulnerable(tag)


class Architect(WildBoss):
    title="STORM ARCHITECT"
    hint="SHATTER STONES"

    def setup(self,g):
        self.x,self.y=self.ax0+480,211
        for i in range(6):self.part(f"rock{i}",5)
        self.field=self.ax0+240
        self.decks=[SkyDeck(self,i) for i in range(5)]
        self.next_loss=0

    def position(self,i):
        return self.ax0+65+i*179+39*sin(self.t+i),self.floor-90+20*sin(self.t*1.4+i*2)

    def rocks(self):
        for i in range(6):
            k=f"rock{i}"
            if self.parts[k]>0:
                a=i*pi/3+self.t
                yield k,self.x+157*cos(a),self.y+111*sin(a)

    def zones(self):
        return [self.box(k,x,y,68,68) for k,x,y in self.rocks()] or [self.box("core",self.x,self.y,110,115)]

    def force(self,p):
        if self.frac()<.4:return clamp((self.x-p.x)*.47,-106,106)
        return 0

    def strike(self,g,x,y):
        g.boom(x,y,.7)
        for p in g.alive_players():
            if abs(p.x-x)<53 and abs(p.cy-y)<74:g.hurt_player(p)

    def tick(self,g,dt):
        for a in self.decks:
            if a not in g.lifts:
                a.update(dt)
                g.lifts.append(a)
        self.field=self.ax0+480+304*sin(self.t*.72)
        self.y=213+35*sin(self.t*2)
        if not self.standing("rock"):self.hint="HIT CORE"
        if self.frac()<.4:
            self.hint="AVOID VORTEX"
            if len(self.decks)>2 and self.t>=self.next_loss:
                a=self.decks.pop(0 if len(self.decks)%2 else -1)
                self.remove_deck(g,a)
                g.boom(a.x+52,a.y,1.3)
                self.next_loss=self.t+2.5
            for p in g.alive_players():
                if p.y>=self.floor-4 and abs(p.x-self.x)<153:g.hurt_player(p)
        if self.timer(dt,1.55 if self.frac()<.4 else 2.44):
            self.mark(g,1.18)
            self.volley(g,self.x,self.y,3)
        self.strikes(g,dt)


class Excavator(WildBoss):
    title="THE EXCAVATOR"
    hint="BREAK TREADS"

    def setup(self,g):
        self.x,self.y=self.ax1-145,self.floor-94
        self.face=-1
        for i in (-1,1):self.part(str(i),13)

    def zones(self):
        return [self.box(str(i),self.x+62*i,self.y+48,105,68) for i in (-1,1)
                if self.parts[str(i)]>0] or [self.box("motor",self.x,self.y,125,105)]

    def contact_on(self):
        return self.state=="bore" and not self.dead

    def tick(self,g,dt):
        if self.state=="bore":
            self.hint="JUMP DRILL"
            self.x+=self.face*dt*(396 if self.frac()<.5 else 314)
            for p in g.alive_players():
                if abs(p.x-self.x-135*self.face)<53 and p.y>self.floor-105:
                    g.hurt_player(p)
            if not self.ax0+65<self.x<self.ax1-65:
                self.go("tunnel")
                g.shake=.28
                g.boom(self.x,self.y,1)
        elif self.state=="tunnel":
            self.x+=dt*460*self.face
            if self.st>.72:
                self.face*=-1
                self.go("return")
        elif self.state=="return":
            self.x+=dt*415*self.face
            if self.ax0+140<self.x<self.ax1-140:
                self.go("idle")
                self.exposed=1.25
                self.cool=.2
        else:
            self.hint="BREAK TREADS" if self.standing("") else "HIT MOTOR"
            if self.timer(dt,1.5):self.volley(g,self.x,self.y,3)
            if self.st>2.5:self.go("bore")


class Eater(WildBoss):
    title="LIGHT EATER"
    hint="OPEN SKYLIGHTS"

    def setup(self,g):
        self.x,self.y=self.ax0+480,208
        self.dark={}
        self.lit=False

    def zones(self):
        return [self.box("maw",self.x,self.y,139,132)]

    def vulnerable(self,tag):
        return self.lit and super().vulnerable(tag)

    def tick(self,g,dt):
        self.x=self.ax0+480+319*sin(self.t*1.13)**3
        self.y=231+77*cos(self.t*2)
        lights=getattr(g,"shafts",{}) or {self.ax0+480:True}
        self.lit=any(opened and abs(self.x-x)<108 and self.dark.get(x,0)<=self.t
                     for x,opened in lights.items())
        self.hint="FIRE NOW" if self.lit else "OPEN SKYLIGHTS"
        if self.timer(dt,2.5):
            self.volley(g,self.x,self.y,5)
            live=[x for x in lights if self.ax0<x<self.ax1 and lights[x] and self.dark.get(x,0)<=self.t]
            if len(live)>1:
                x=min(live,key=lambda x:abs(self.x-x))
                self.dark[x]=self.t+4
                g.spark(x,98,(172,96,245),16)


class Sleeper(WildBoss):
    title="THE SLEEPER"
    hint="BREAK SEALS"

    def setup(self,g):
        self.x,self.y=self.ax0+480,225
        for i in range(5):self.part(str(i),7)
        self.waves=[]

    def seals(self):
        for i in range(5):
            if self.parts[str(i)]>0:
                yield str(i),self.x+145*(i-2),self.floor-57-33*(i%2)

    def zones(self):
        return [self.box(k,x,y,78,97) for k,x,y in self.seals()] or [
            self.box("pupil",self.x,self.y,158,145)]

    def tick(self,g,dt):
        awake=not self.standing("")
        if awake:
            self.hint="JUMP SHOCKWAVE"
            self.x=self.ax0+480+217*sin(self.st*1.1)
            self.y=235+71*cos(self.t*2)
        if self.timer(dt,1.9 if awake else 3.1):
            self.mark(g,1)
            self.volley(g,self.x,self.y,5 if awake else 2,159)
        self.strikes(g,dt)
        for wave in self.waves:
            wave[0]+=wave[1]*dt
            for p in g.alive_players():
                if abs(p.x-wave[0])<28 and p.y>self.floor-38:g.hurt_player(p)
        self.waves=[w for w in self.waves if self.ax0<w[0]<self.ax1]

    def strike(self,g,x,y):
        g.shake=.24
        self.waves.extend([[x,-217],[x,217]])
        g.boom(x,self.floor,1)


class Curator(WildBoss):
    title="THE LAST CURATOR"
    hint="ERASE THE KEYS"

    def setup(self,g):
        self.x,self.y=self.ax0+480,243
        self.ghosts=[]
        for i in range(5):self.part(str(i),10)

    def keys(self):
        for i in range(5):
            q=i*pi*.4+self.t
            if self.parts[str(i)]>0:
                yield str(i),self.x+256*cos(q),self.y+153*sin(q)

    def zones(self):
        return [self.box(k,x,y,70,74) for k,x,y in self.keys()] or [
                self.box("memory",self.x,self.y,118,158)]

    def tick(self,g,dt):
        if not self.standing(""):
            self.hint="DODGE ECHOES"
            self.x=self.ax0+480+273*sin(self.t*1.5)
        if self.timer(dt,2.2 if self.frac()>.45 else 1.4):
            for p in g.alive_players():
                self.ghosts.append([p.x,p.cy,1.15])
            self.volley(g,self.x,self.y,4)
        for z in self.ghosts[:]:
            z[2]-=dt
            if z[2]<=0:
                self.ghosts.remove(z)
                for i in range(8):
                    q=i*pi/4
                    g.ebullet(z[0],z[1],153*cos(q),153*sin(q))
                g.spark(*z[:2],(255,188,70),18)


WILD = dict(excavator=Excavator,eater=Eater,sleeper=Sleeper,curator=Curator,hollow=Hollow,huntsman=Huntsman,stalker=Stalker,roc=Roc,skybreaker=Skybreaker,architect=Architect)
NEW = dict(**WILD,orchid=Orchid,echo=Echo,cryo=Cryo,furnace=Furnace,empress=Empress,
           assimilator=Assimilator,scarab=Scarab,horror=Horror,mimic=Mimic,dread=Dreadnought)

BOSS_CLASSES = dict(**NEW, mandible=Mandible, spore=Spore, worm=Worm, moth=Moth, colossus=Colossus, tank=Tank, wall=Wall,
                    scorpion=Scorpion, leviathan=Leviathan, overmind=Overmind)
NAMES = {k: v.title for k, v in BOSS_CLASSES.items()}


def make(kind, g):
    return BOSS_CLASSES[kind](g)
