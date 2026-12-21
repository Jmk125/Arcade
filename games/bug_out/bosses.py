"""Boss fights. Each boss is a small state machine with zones() hit rectangles and a draw(). Arena = the last screen of a stage."""
import math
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


BOSS_CLASSES = dict(mandible=Mandible, spore=Spore, worm=Worm, moth=Moth, colossus=Colossus, tank=Tank, wall=Wall,
                    scorpion=Scorpion, leviathan=Leviathan, overmind=Overmind)
NAMES = {k: v.title for k, v in BOSS_CLASSES.items()}


def make(kind, g):
    return BOSS_CLASSES[kind](g)
