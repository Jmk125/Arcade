"""Satellite Lock: chase three satellites across the sky from a dish, then steer the orbital laser."""
import math

import operations

LOCKS = 3


def triangle(t):
    return 4 * abs((t - 0.25) % 1 - 0.5) - 1


class SatelliteLock(operations.Operation):
    use_r = 58
    hides = False
    SPEED = 1.1             # crosshair, in sky widths per second
    REACH = 0.23            # how close counts as on target
    HOLD = 2.8              # seconds on target to lock
    FIRE = 9.0              # seconds of laser
    BURN = 74

    def __init__(self, g, x, y, kind="dishes"):
        super().__init__(g, x, y, kind)
        self.sites = [(x - 150, y), (x + 150, y)]
        self.phase = "track"
        self.locked = 0
        self.progress = 0.0
        self.clock = 0.0
        self.riders = {}            # dish number -> trooper
        self.cursor = {}            # player index -> [x, y] on the sky screen
        self.health = {}
        self.aim = [[0.0, 0.3], [0.0, 0.3]]
        self.gunner = None
        self.spot = [x, y]
        self.left = self.FIRE
        self.trail = []             # [x, y, age] scorch marks
        self.wave = 4.0
        self.flash = 0.0
        self.offset = g.rng.uniform(0, 20)

    # ---- the sky ------------------------------------------------------------------------------------------
    def satellite(self, when=None):
        t = (self.clock if when is None else when) + self.offset
        if self.locked == 0:
            return 0.7 * math.sin(0.5 * t), 0.45 * math.sin(0.75 * t + 1)
        if self.locked == 1:
            return 0.72 * triangle(0.12 * t), 0.5 * triangle(0.24 * t + 0.3)
        return 0.68 * math.sin(0.8 * t) + 0.1 * math.sin(2.5 * t), 0.48 * math.cos(1.1 * t)

    def decoys(self):
        if self.locked < 2:
            return []
        t = self.clock + self.offset
        return [(0.68 * math.sin(0.55 * t + 2.2), 0.5 * math.cos(0.75 * t + 1.4)),
                (0.74 * math.cos(0.7 * t + 4.0), 0.46 * math.sin(1.0 * t + 3.0))]

    def on_target(self, p):
        cur = self.cursor.get(p.i)
        return cur is not None and math.dist(cur, self.satellite()) < self.REACH

    # ---- the dishes ---------------------------------------------------------------------------------------
    def targets(self):
        if self.done or self.phase != "track":
            return []
        return [s for i, s in enumerate(self.sites) if i not in self.riders]

    def prompt(self):
        return "ACTION: MAN THE DISH"

    def interact(self, p, held, pressed, dt):
        if p.cpu or not pressed or p.carry is not None or not self.targets():
            return
        i = min((k for k in range(2) if k not in self.riders), key=lambda k: math.dist(self.sites[k], (p.x, p.y)))
        if math.dist(self.sites[i], (p.x, p.y)) >= self.use_r:
            return
        self.riders[i], p.ride, p.release_action = p, self, True
        p.x, p.y = self.sites[i][0], self.sites[i][1] + 30
        p.vx = p.vy = 0.0
        self.cursor[p.i] = [0.0, 0.0]
        self.health[p.i] = p.hp
        self.g.sfx("beep", 1)

    def leave(self, p):
        for i, q in list(self.riders.items()):
            if q is p:
                del self.riders[i]
        self.cursor.pop(p.i, None)
        if p.ride is self:
            p.ride = None
            p.release_action = True

    def focus(self, p):
        """The camera follows the laser for whoever is steering it."""
        return tuple(self.spot) if self.phase == "laser" and p is self.gunner else None

    def ride(self, p, inp, dt):
        if p not in self.riders.values() and p is not self.gunner:
            p.ride = None
            return
        p.vx = p.vy = 0.0
        p.moving = p.firing = False
        mx, my = inp.get("mx", 0.0), inp.get("my", 0.0)
        pressed = inp.get("actp", False)
        if p.release_action:
            p.release_action = inp.get("act", False)
            pressed = False
        if self.phase == "laser":
            p.inv = max(p.inv, 0.2)
            x, y = self.spot[0] + mx * 270 * dt, self.spot[1] + my * 270 * dt
            self.spot = [max(self.x - 430, min(self.x + 430, x)), max(self.y - 330, min(self.y + 330, y))]
            return
        if pressed:
            self.leave(p)
            return
        cur = self.cursor[p.i]
        cur[0] = max(-1.0, min(1.0, cur[0] + mx * self.SPEED * dt))
        cur[1] = max(-1.0, min(1.0, cur[1] + my * self.SPEED * dt))
        if p.hp < self.health.get(p.i, p.hp):           # a bite knocks your hands off the controls
            a = self.g.rng.uniform(0, math.tau)
            cur[0] = max(-1.0, min(1.0, cur[0] + math.cos(a) * 0.22))
            cur[1] = max(-1.0, min(1.0, cur[1] + math.sin(a) * 0.22))
        self.health[p.i] = p.hp

    # ---- the run ------------------------------------------------------------------------------------------
    def points(self):
        if self.done:
            return []
        return [tuple(self.spot)] if self.phase == "laser" else self.targets() or [(self.x, self.y)]

    def status(self):
        if self.done:
            return "DONE"
        return "LASER %ds" % math.ceil(self.left) if self.phase == "laser" else "LOCKS %d/%d" % (self.locked, LOCKS)

    def update(self, dt):
        if self.done:
            return
        g = self.g
        self.clock += dt
        self.flash = max(0.0, self.flash - dt)
        for i, p in list(self.riders.items()):
            if not p.alive or p.ride is not self:
                p.ride = None
                del self.riders[i]
                self.cursor.pop(p.i, None)
        for i in range(2):
            want = self.cursor.get(self.riders[i].i) if i in self.riders else (math.sin(self.clock * 0.4 + i * 3) * 0.5, 0.2)
            for k in range(2):
                self.aim[i][k] += (want[k] - self.aim[i][k]) * min(1.0, 5 * dt)
        self.trail = [[x, y, age + dt] for x, y, age in self.trail if age < 2.5]
        if self.phase == "track":
            self.track(dt)
        elif self.phase == "laser":
            self.laser(dt)

    def track(self, dt):
        g = self.g
        good = sum(self.on_target(p) for p in self.riders.values())
        if good:
            before = int(self.progress * 6)
            self.progress += good * dt / self.HOLD
            if int(self.progress * 6) > before:
                g.sfx("beep", 0.5)
        else:
            self.progress = max(0.0, self.progress - dt * (0.16 if self.riders else 0.08))
        if self.progress >= 1.0:
            self.progress = 0.0
            self.locked += 1
            self.flash = 1.0
            g.sfx("success", 1)
            if self.locked >= LOCKS:
                self.arm(next((p for p in self.riders.values() if self.on_target(p)), next(iter(self.riders.values()))))
                return
            g.banner("SATELLITE %d OF %d LOCKED" % (self.locked, LOCKS), 2.5)
            g.spawn_wave(self.x, self.y, 3 + g.level // 3, 300, 400)
        if self.riders:
            self.wave -= dt
            if self.wave <= 0:
                self.wave = 6.0
                g.spawn_wave(self.x, self.y, 2 + g.level // 3, 320, 430)

    def arm(self, p):
        for q in list(self.riders.values()):
            if q is not p:
                self.leave(q)
        self.riders.clear()
        self.phase, self.gunner, p.ride = "laser", p, self
        self.spot = [self.x, self.y - 60]
        self.g.banner("ORBITAL LASER ONLINE - STEER IT!", 3.5)
        self.g.sfx("alarm", 1)
        self.g.spawn_wave(self.x, self.y, 9 + self.g.level, 150, 360)

    def laser(self, dt):
        g, p = self.g, self.gunner
        self.left -= dt
        x, y = self.spot
        if not self.trail or math.dist(self.trail[-1][:2], (x, y)) > 16:
            self.trail.append([x, y, 0.0])
        for e in list(g.enemies):
            if not e.dead and math.hypot(e.x - x, e.y - y) < self.BURN + e.r:
                g.dmg_enemy(e, 650 * dt, p.i)
        g.shake = [max(s, 0.06) for s in g.shake]
        if int(self.left * 6) != int((self.left + dt) * 6):
            g.booms.append([x + g.rng.uniform(-30, 30), y + g.rng.uniform(-30, 30), 34, 0.0])
            g.snd("boom", x, y, 0.35)
        if self.left <= 0 or not p.alive or p.ride is not self:
            p.ride = None
            p.release_action = True
            self.gunner = None
            self.phase = "spent"
            g.banner("LASER SPENT - UPLINK COMPLETE", 2.5)
            self.finish()
