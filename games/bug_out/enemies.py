"""Bug enemies. Each kind is a small think(g, e, dt) function; all share the Enemy record and Game.phys_move."""
import math
import random

from defs import *

# kind: hp, w, h, score, contact damage?
STATS = {
    "crawler": dict(hp=2, w=28, h=22, score=100),
    "runner": dict(hp=1.5, w=18, h=32, score=150),
    "hopper": dict(hp=4, w=24, h=22, score=200),
    "flyer": dict(hp=1.5, w=26, h=18, score=150),
    "gnat": dict(hp=.6, w=12, h=12, score=50),
    "spitter": dict(hp=5, w=28, h=26, score=250),
    "turret": dict(hp=6, w=28, h=26, score=300),
    "sniper": dict(hp=4, w=22, h=30, score=300),
    "brute": dict(hp=20, w=40, h=38, score=600),
    "nest": dict(hp=16, w=44, h=34, score=500),
    "pillbox": dict(hp=5, w=30, h=26, score=200),
    "carrier": dict(hp=2.5, w=30, h=20, score=200),
}


class Enemy:
    def __init__(self, kind, x, y, extra=None, scale=1.0):
        s = STATS[kind]
        self.kind, self.x, self.y, self.extra = kind, x, y, extra
        self.w, self.h = s["w"]+4, s["h"]+4
        self.hp = self.mhp = s["hp"] * scale
        self.score = s["score"]
        self.vx = self.vy = 0.0
        self.t = random.random() * 3
        self.hurt = 0.0
        self.face = -1
        self.ground = False
        self.rider = None
        self.wall = 0
        self.awake = False
        self.state = 0
        self.timer = random.uniform(.4, 1.6)
        self.invuln = False
        self.base_y = y
        self.dead = False
        self.kids = 0
        self.aim = 0.0
        self.contact = kind not in ("pillbox",)
        self.drop = extra

    @property
    def cy(self):
        return self.y - self.h / 2

    def rect(self):
        return (self.x - self.w / 2, self.y - self.h, self.w, self.h)


def floor_ahead(g, e, dirn):
    tx = int((e.x + dirn * (e.w / 2 + 6)) // TILE)
    ty = int((e.y + 4) // TILE)
    return g.lv.tile(tx, ty) in STANDS or g.lv.tile(tx, ty + 1) in STANDS


def wall_ahead(g, e, dirn):
    tx = int((e.x + dirn * (e.w / 2 + 3)) // TILE)
    return g.lv.tile(tx, int((e.y - 6) // TILE)) == SOLID


def think_crawler(g, e, dt):
    e.t += dt
    if e.ground:
        sp = 50 + 6 * min(8, g.stage)
        if e.wall or wall_ahead(g, e, e.face) or not floor_ahead(g, e, e.face):
            e.face = -e.face
        e.vx = e.face * sp
    e.vy = min(900, e.vy + 1800 * dt)
    g.phys_move(e, dt, e.w / 2, e.h)


def think_runner(g, e, dt):
    p = g.nearest(e.x, e.y)
    e.t += dt
    e.timer -= dt
    if p is None:
        e.vx = 0
    else:
        dx = p.x - e.x
        e.face = 1 if dx > 0 else -1
        dist = abs(dx)
        if dist > 230 and e.state == 0:
            e.vx = e.face * (105 + 6 * min(8, g.stage))
        elif dist < 130:
            e.vx = -e.face * 80
        else:
            e.vx = 0
        if e.vx and (not floor_ahead(g, e, 1 if e.vx > 0 else -1)):
            if e.ground and g.lv.tile(int((e.x + (e.vx > 0 or -1) * 70) // TILE), int(e.y // TILE) + 1) in STANDS:
                e.vy = -560                      # hop small gaps
            else:
                e.vx = 0
        if e.vx and e.ground and wall_ahead(g, e, 1 if e.vx > 0 else -1):
            e.vy = -640
        if e.timer <= 0:
            e.timer = random.uniform(1.4, 2.6) / (1 + .03 * g.stage)
            ang = math.atan2(p.y - 18 - (e.y - 22), dx)
            g.ebullet(e.x + e.face * 12, e.y - 22, math.cos(ang) * 230, math.sin(ang) * 230, "bolt")
            g.sfx("bug_shot", .5)
    e.vy = min(900, e.vy + 1800 * dt)
    g.phys_move(e, dt, e.w / 2, e.h)


def think_hopper(g, e, dt):
    p = g.nearest(e.x, e.y)
    e.t += dt
    if e.ground:
        e.vx = 0
        e.timer -= dt
        if e.timer <= 0 and p:
            e.timer = random.uniform(.9, 1.6)
            e.face = 1 if p.x > e.x else -1
            e.vx = e.face * random.uniform(120, 190)
            e.vy = -random.uniform(480, 620)
            e.ground = False
    e.vy = min(900, e.vy + 1700 * dt)
    keep = e.vx
    g.phys_move(e, dt, e.w / 2, e.h)
    if not e.ground and e.wall == 0:
        e.vx = keep


def think_flyer(g, e, dt):
    e.t += dt
    if not e.awake:
        e.awake = True
        e.vx = -random.uniform(120, 190)
        if e.x < g.cam_x + CW / 2:
            e.vx = -e.vx
    e.x += e.vx * dt
    e.y = e.base_y + math.sin(e.t * 3.2) * 46
    e.face = 1 if e.vx > 0 else -1
    e.timer -= dt
    p = g.nearest(e.x, e.y)
    if p and e.timer <= 0 and abs(p.x - e.x) < 260 and e.kind == "flyer":
        e.timer = 99
        ang = math.atan2(p.y - 20 - e.y, p.x - e.x)
        g.ebullet(e.x, e.y, math.cos(ang) * 210, math.sin(ang) * 210, "bolt")
    if e.x < g.cam_x - 120 or e.x > g.cam_x + CW + 160:
        e.dead = True


def think_gnat(g, e, dt):
    e.t += dt
    p = g.nearest(e.x, e.y)
    if p:
        ang = math.atan2(p.y - 18 - e.cy, p.x - e.x)
        cur = math.atan2(e.vy, e.vx) if (e.vx or e.vy) else ang
        d = (ang - cur + math.pi) % math.tau - math.pi
        cur += max(-3 * dt, min(3 * dt, d))
        e.vx, e.vy = math.cos(cur) * 150, math.sin(cur) * 150
    e.x += e.vx * dt
    e.y += e.vy * dt + math.sin(e.t * 12) * .6
    e.h = 12
    e.life = getattr(e, "life", 6.0) - dt
    if e.life <= 0:
        e.dead = True


def think_spitter(g, e, dt):
    e.t += dt
    p = g.nearest(e.x, e.y)
    e.timer -= dt
    if p:
        e.face = 1 if p.x > e.x else -1
    if e.timer <= 0 and p and abs(p.x - e.x) < 520:
        T = .85
        dx, dy = p.x - e.x, (p.y - 20) - (e.y - 22)
        gv = 700.0
        vx, vy = dx / T, (dy - .5 * gv * T * T) / T
        g.ebullet(e.x, e.y - 22, vx, vy, "spit", grav=gv, r=6)
        g.sfx("bug_spit", .6)
        e.timer = random.uniform(1.8, 2.8) / (1 + .03 * g.stage)
        e.state = 1
        e.hurt = max(e.hurt, 0)
    if e.state:
        e.state = max(0, e.state - dt * 4)
    e.vy = min(900, e.vy + 1800 * dt)
    g.phys_move(e, dt, e.w / 2, e.h)


def think_turret(g, e, dt):
    e.t += dt
    p = g.nearest(e.x, e.y)
    if p:
        want = math.atan2(p.y - 20 - (e.y - 16), p.x - e.x)
        d = (want - e.aim + math.pi) % math.tau - math.pi
        e.aim += max(-2.2 * dt, min(2.2 * dt, d))
    e.timer -= dt
    if e.timer <= 0 and p and abs(p.x - e.x) < 560:
        e.state = 3                                   # burst of 3
        e.timer = random.uniform(2.0, 3.0) / (1 + .03 * g.stage)
    if e.state > 0:
        e.kids -= dt
        if e.kids <= 0:
            e.kids = .14
            e.state -= 1
            g.ebullet(e.x + math.cos(e.aim) * 18, e.y - 16 + math.sin(e.aim) * 18, math.cos(e.aim) * 250, math.sin(e.aim) * 250, "bolt")
            g.sfx("bug_shot", .5)
    e.vy = min(900, e.vy + 1800 * dt)
    g.phys_move(e, dt, e.w / 2, e.h)


def think_sniper(g, e, dt):
    e.t += dt
    p = g.nearest(e.x, e.y)
    if p:
        e.face = 1 if p.x > e.x else -1
    e.timer -= dt
    if e.state == 0:
        if e.timer <= 0 and p and abs(p.x - e.x) < 620:
            e.state = 1
            e.timer = .75
    elif e.state == 1:                               # telegraph
        if p:
            e.aim = math.atan2(p.y - 22 - (e.y - 22), p.x - e.x)
        if e.timer <= 0:
            g.ebullet(e.x, e.y - 22, math.cos(e.aim) * 420, math.sin(e.aim) * 420, "needle", r=4)
            g.sfx("bug_snipe", .6)
            e.state = 0
            e.timer = random.uniform(2.2, 3.2) / (1 + .03 * g.stage)
    e.vy = min(900, e.vy + 1800 * dt)
    g.phys_move(e, dt, e.w / 2, e.h)


def think_brute(g, e, dt):
    e.t += dt
    p = g.nearest(e.x, e.y)
    e.timer -= dt
    e.vy = min(900, e.vy + 1800 * dt)
    if e.state == 0:                                  # lumber
        if p:
            e.face = 1 if p.x > e.x else -1
            e.vx = e.face * 45
            if wall_ahead(g, e, e.face) or not floor_ahead(g, e, e.face):
                e.vx = 0
            if abs(p.x - e.x) < 280 and abs(p.y - e.y) < 90 and e.timer <= 0:
                e.state, e.timer, e.vx = 1, .55, 0
    elif e.state == 1:                                # wind-up
        e.vx = 0
        if e.timer <= 0:
            e.state, e.timer = 2, .9
            g.sfx("bug_roar", .7)
    elif e.state == 2:                                # charge
        e.vx = e.face * 300
        if wall_ahead(g, e, e.face) or not floor_ahead(g, e, e.face) or e.timer <= 0:
            e.state, e.timer, e.vx = 3, .8, 0
            if wall_ahead(g, e, e.face):
                g.shake = .25
    else:                                             # dazed
        e.vx = 0
        if e.timer <= 0:
            e.state, e.timer = 0, random.uniform(.8, 1.6)
    g.phys_move(e, dt, e.w / 2, e.h)


def think_nest(g, e, dt):
    e.t += dt
    e.timer -= dt
    e.vy = min(900, e.vy + 1800 * dt)
    g.phys_move(e, dt, e.w / 2, e.h)
    if e.timer <= 0 and e.kids < 3 and abs(g.cam_x + CW / 2 - e.x) < CW / 2 + 40:
        e.timer = random.uniform(3.0, 4.5)
        e.kids += 1
        k = Enemy("crawler" if random.random() < .6 else "hopper", e.x + random.choice((-14, 14)), e.y, None, g.scale)
        k.awake = True
        k.parent = e
        g.enemies.append(k)
        g.sfx("spawn", .5)


def think_pillbox(g, e, dt):
    e.t += dt
    e.timer -= dt
    on = abs(g.cam_x + CW / 2 - e.x) < CW / 2
    if e.timer <= 0:
        e.state = 1 - e.state if on else 0
        e.timer = 1.1 if e.state else 1.4
    e.invuln = not e.state
    e.vy = min(900, e.vy + 1800 * dt)
    g.phys_move(e, dt, e.w / 2, e.h)


def think_carrier(g, e, dt):
    e.t += dt
    if not e.awake:
        e.awake = True
        e.vx = -random.uniform(90, 120)
    e.x += e.vx * dt
    e.y = e.base_y + math.sin(e.t * 2.4) * 40
    if e.x < g.cam_x - 140:
        e.dead = True


THINK = dict(crawler=think_crawler, runner=think_runner, hopper=think_hopper, flyer=think_flyer, gnat=think_gnat, spitter=think_spitter,
             turret=think_turret, sniper=think_sniper, brute=think_brute, nest=think_nest, pillbox=think_pillbox, carrier=think_carrier)
FLYING = ("flyer", "gnat", "carrier")
