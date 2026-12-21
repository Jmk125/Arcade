"""Weapons and bullets. Pick up a different weapon to swap; pick up the same one to level it (max 3). Dying drops you back
to the rifle (unless you own WEAPON MEMORY)."""
import math
import random

from defs import *


class Bullet:
    __slots__ = ("x", "y", "vx", "vy", "dmg", "life", "owner", "kind", "pierce", "bounce", "homing", "r", "col", "hit", "splash",
                 "grav", "age", "size", "ang", "mine")

    def __init__(self, x, y, vx, vy, dmg, life, owner, kind, col, r=4):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.dmg, self.life, self.owner, self.kind, self.col, self.r = dmg, life, owner, kind, col, r
        self.pierce = 0
        self.bounce = 0
        self.homing = 0.0
        self.hit = {}
        self.splash = 0
        self.grav = 0.0
        self.age = 0.0
        self.size = 1.0
        self.ang = math.atan2(vy, vx)
        self.mine = False


COOLDOWN = {"R": .20, "S": .40, "M": .085, "L": .30, "F": .06, "H": .36, "B": .26}


def cooldown(p):
    c = COOLDOWN[p.weapon]
    if p.weapon == "M":
        c *= (1.0, .85, .7)[p.wl - 1]
    if p.weapon == "R":
        c *= (1.0, .9, .8)[p.wl - 1]
    c /= 1 + 0.15 * p.perks.get("rate", 0)
    if p.rapid > 0:
        c *= .6
    return c


def muzzle(p):
    ax, ay = p.aim
    if p.prone:
        return p.x + ax * 22, p.y - 9
    if not p.ground and p.rolling:
        return p.x + ax * 12, p.y - 17 + ay * 12
    return p.x + ax * 20, p.y - 23 + ay * 14


def fire(g, p):
    """Spawn bullets for player p's current weapon. Returns the sound name."""
    w, lv = p.weapon, p.wl
    ax, ay = p.aim
    base = math.atan2(ay, ax)
    mx, my = muzzle(p)
    perks = p.perks
    dm = 1 + .2 * perks.get("dmg", 0)
    extra = perks.get("barrel", 0)
    col = WEAPONS[w]["col"]
    out = []

    def add(ang, spd, dmg, life, kind, r=4, **kw):
        b = Bullet(mx, my, math.cos(ang) * spd, math.sin(ang) * spd, dmg * dm, life, p.i, kind, col, r)
        b.pierce = perks.get("pierce", 0) + kw.get("pierce", 0)
        b.bounce = kw.get("bounce", 0) + (2 if perks.get("ricochet") else 0)
        b.homing = kw.get("homing", 0.0)
        b.splash = 38 if perks.get("splash") else 0
        b.size = kw.get("size", 1.0)
        b.grav = kw.get("grav", 0.0)
        out.append(b)
        return b

    if w == "R":
        n = (1, 2, 3)[lv - 1] + extra
        for k in range(n):
            if lv == 3 and n >= 3:
                a = base + math.radians((k - (n - 1) / 2) * 7)
                add(a, 640, 1.0, .9, "bullet")
            else:
                off = (k - (n - 1) / 2) * 9
                bb = add(base, 640, 1.0, .9, "bullet")
                bb.x += -math.sin(base) * off
                bb.y += math.cos(base) * off
        snd = "sh_r"
    elif w == "S":
        n = (3, 5, 7)[lv - 1] + extra * 2
        for k in range(n):
            a = base + math.radians((k - (n - 1) / 2) * (10 if n < 6 else 8))
            add(a, 540, .75 + .1 * lv, .55, "bullet", 4)
        snd = "sh_s"
    elif w == "M":
        n = 1 + extra
        for k in range(n):
            a = base + math.radians(random.uniform(-4, 4) + (k - (n - 1) / 2) * 6)
            add(a, 720, (.55, .6, .7)[lv - 1], .8, "bullet", 3)
        snd = "sh_m"
    elif w == "L":
        n = 1 + (lv >= 3) + extra
        for k in range(n):
            off = (k - (n - 1) / 2) * 12
            bb = add(base, 1100, (2.2, 2.8, 3.4)[lv - 1], .5, "laser", 4, pierce=99, size=1 + .35 * (lv - 1))
            bb.x += -math.sin(base) * off
            bb.y += math.cos(base) * off
        snd = "sh_l"
    elif w == "F":
        n = 1 + extra
        for k in range(n):
            a = base + math.radians(random.uniform(-5, 5) + (k - (n - 1) / 2) * 8)
            add(a, 340 + random.uniform(-30, 30), .5 + .08 * lv, .38 + .05 * lv, "flame", 6, pierce=99, size=1 + .3 * (lv - 1))
        snd = "sh_f"
    elif w == "H":
        n = lv + extra
        for k in range(n):
            a = base + math.radians((k - (n - 1) / 2) * 24)
            add(a, 380, 1.6, 2.2, "missile", 5, homing=5.5)
        snd = "sh_h"
    else:  # B
        n = (1, 2, 3)[lv - 1] + extra
        for k in range(n):
            a = base + math.radians((k - (n - 1) / 2) * 16)
            add(a, 500, 1.3, 1.7, "orb", 5, bounce=3 + lv)
        snd = "sh_b"
    if w=="L" and perks.get("nova"):
        for offset in (-.18,.18):
            add(base+offset,530,1.7,.83,"laser",6,pierce=2)
    g.stats[p.i]['shots']+=len(out)
    g.bullets.extend(out)
    return snd


def step_bullet(g, b, dt):
    """Advance a bullet, bounce / expire on tiles. Returns False when it should be removed."""
    b.age += dt
    b.life -= dt
    if b.life <= 0:
        return False
    if b.homing:
        tgt = g.nearest_enemy(b.x, b.y, 320)
        if tgt:
            want = math.atan2(tgt.cy - b.y, tgt.x - b.x)
            cur = math.atan2(b.vy, b.vx)
            d = (want - cur + math.pi) % math.tau - math.pi
            cur += max(-b.homing * dt, min(b.homing * dt, d))
            sp = math.hypot(b.vx, b.vy)
            b.vx, b.vy = math.cos(cur) * sp, math.sin(cur) * sp
    if b.grav:
        b.vy += b.grav * dt
    b.ang = math.atan2(b.vy, b.vx)
    nx, ny = b.x + b.vx * dt, b.y + b.vy * dt
    lvl = g.lv
    if lvl.tile(int(nx // TILE), int(ny // TILE)) == SOLID:
        if b.bounce > 0:
            b.bounce -= 1
            if lvl.tile(int(nx // TILE), int(b.y // TILE)) == SOLID:
                b.vx = -b.vx
                nx = b.x
            if lvl.tile(int(b.x // TILE), int(ny // TILE)) == SOLID:
                b.vy = -b.vy
                ny = b.y
            if nx == b.x and ny == b.y:
                b.vx, b.vy = -b.vx, -b.vy
        else:
            if b.kind != "flame":
                g.spark(b.x, b.y, b.col, 3)
            return False
    b.x, b.y = nx, ny
    if b.x < g.cam_x - 60 or b.x > g.cam_x + CW + 60 or b.y < g.cam_y - 120 or b.y > g.cam_y + CH + 120:
        return False
    return True
