"""Meltdown: start the reactor, then hold its temperature in the green while it charges."""
import math

import operations

RODS = 3
COLD, HOT = 25.0, 75.0          # the charge only climbs between these
POUR = 28.0                     # degrees one coolant flask takes off


class Coolant:
    """A flask of coolant on its way to the core."""
    kind = "coolant"
    slow, heavy = 0.8, False

    def __init__(self, p):
        self.p = p

    def drop(self):
        if self.p.carry is self:
            self.p.carry = None


class Reactor(operations.Operation):
    use_r = 46
    CHARGE = 45.0               # seconds in the green
    HEAT = 2.0                  # degrees a second with every rod seated
    PER_ROD = 1.7

    def __init__(self, g, x, y, kind="reactor"):
        super().__init__(g, x, y, kind)
        self.phase = "off"
        self.tank = g.free_point(x - 235, y + 70, 30)
        self.rods = [g.free_point(x + math.cos(a) * 170, y + math.sin(a) * 145, 22)
                     for a in (-0.3, math.pi + 0.3, math.pi / 2)]
        self.up = [False] * RODS
        self.push = [0.0] * RODS
        self.temp = 40.0
        self.charge = 0.0
        self.next_rod = 6.0
        self.wave = 2.0
        self.raid = 4.0
        self.hiss = 0.0
        self.blast = 0.0
        self.melted = 0

    # ---- what a trooper can do -----------------------------------------------------------------------------
    def targets(self):
        if self.done:
            return []
        if self.phase == "off":
            return [(self.x, self.y + 46)]
        return [self.tank] + [self.rods[i] for i in range(RODS) if self.up[i]]

    def prompt(self):
        if self.phase == "off":
            return "ACTION: START THE REACTOR"
        near = [p for p in self.g.alive_players() if not p.cpu and math.dist((p.x, p.y), self.tank) < self.use_r]
        return "ACTION: TAKE COOLANT" if near else "HOLD ACTION: PUSH THE ROD DOWN"

    def interact(self, p, held, pressed, dt):
        if p.cpu or not (held or pressed) or self.done:
            return
        g = self.g
        if self.phase == "off":
            if pressed and math.dist((p.x, p.y), (self.x, self.y + 46)) < self.use_r:
                self.phase, self.active = "run", True
                g.banner("REACTOR ONLINE - KEEP IT IN THE GREEN!", 3)
                g.sfx("alarm", 1)
                g.spawn_wave(self.x, self.y, 3 + g.level // 3, 320, 420)
            return
        if math.dist((p.x, p.y), self.tank) < self.use_r:
            if pressed and p.carry is None:
                p.carry = Coolant(p)
                g.sfx("pickup", 1)
            return
        for i in range(RODS):
            if held and self.up[i] and math.dist((p.x, p.y), self.rods[i]) < self.use_r:
                self.push[i] += dt / 0.8
                if self.push[i] >= 1.0:
                    self.up[i], self.push[i] = False, 0.0
                    g.sfx("boom", 0.4)
                    g.popup("ROD SEATED", *self.rods[i])
                return

    # ---- the run -------------------------------------------------------------------------------------------
    def rate(self):
        """How fast the core is heating right now."""
        return self.HEAT + self.PER_ROD * sum(self.up) + 1.2 * len(self.chewing())

    def chewing(self):
        return [e for e in self.raiders() if math.hypot(e.x - self.x, e.y - self.y) < 96]

    def raiders(self):
        return [e for e in self.g.enemies if not e.dead and getattr(e, "chew", None) and e.chew[0] is self]

    def wants(self, line):
        return not self.done and self.phase == "run"

    def bite_spot(self, line, u):
        return self.x + math.cos(u) * 66, self.y + math.sin(u) * 52

    def bite(self, line, dt):
        pass                    # anything clinging to the core heats it, counted in rate()

    def points(self):
        if self.done:
            return []
        if self.phase == "off":
            return [(self.x, self.y)]
        up = [self.rods[i] for i in range(RODS) if self.up[i]]
        return up + ([self.tank] if self.temp > 55 else []) or [(self.x, self.y)]

    def status(self):
        if self.done:
            return "DONE"
        if self.phase == "off":
            return "START"
        return "CHARGE %d%%  %d DEG" % (100 * self.charge, self.temp)

    def update(self, dt):
        self.hiss = max(0.0, self.hiss - dt)
        self.blast = max(0.0, self.blast - dt)      # the shockwave outlives the objective
        if self.done:
            return
        g = self.g
        if self.phase != "run":
            return
        if not any(math.dist((p.x, p.y), (self.x, self.y)) < 560 for p in g.alive_players()):
            return                                  # it idles while nobody is around
        for p in g.alive_players():
            if isinstance(p.carry, Coolant) and math.dist((p.x, p.y), (self.x, self.y)) < 82:
                p.carry = None
                self.temp = max(0.0, self.temp - POUR)
                self.hiss = 1.0
                g.sfx("hatch", 0.8)
                g.popup("COOLED", self.x, self.y - 90)
        for i in range(RODS):
            if not any(math.dist((p.x, p.y), self.rods[i]) < self.use_r for p in g.alive_players()):
                self.push[i] = max(0.0, self.push[i] - dt)
        self.next_rod -= dt
        if self.next_rod <= 0:
            self.next_rod = g.rng.uniform(7.0, 10.0)
            down = [i for i in range(RODS) if not self.up[i]]
            if down:
                self.up[g.rng.choice(down)] = True
                g.sfx("alarm", 0.5)
                g.popup("ROD EJECTED!", self.x, self.y - 100)
        before = self.temp
        self.temp += self.rate() * dt
        if before <= HOT < self.temp:
            g.banner("TOO HOT! COOL IT DOWN", 2)
            g.sfx("alarm", 0.8)
        if self.temp >= 100:
            self.meltdown()
            return
        if COLD <= self.temp <= HOT:
            self.charge = min(1.0, self.charge + dt / self.CHARGE)
        if self.charge >= 1.0:
            self.discharge()
            return
        self.wave -= dt
        if self.wave <= 0:
            self.wave = 7.0
            g.spawn_wave(self.x, self.y, 2 + g.level // 3, 320, 430)
        self.raid -= dt
        if self.raid <= 0:
            self.raid = 6.0
            if len(self.raiders()) < 3:
                a = g.rng.uniform(0, math.tau)
                x, y = g.free_point(self.x + math.cos(a) * 260, self.y + math.sin(a) * 240, 10)
                g.add_enemy("crawler", x, y, None).chew = (self, 0, a)

    def meltdown(self):
        g = self.g
        self.melted += 1
        self.temp = 50.0
        self.charge = max(0.0, self.charge - 0.25)
        self.up, self.push = [False] * RODS, [0.0] * RODS
        self.next_rod = 8.0
        self.blast = 1.2
        g.banner("MELTDOWN! THE CHARGE DROPPED", 3)
        g.shake = [1.0 for _ in g.shake]
        for p in g.alive_players():
            if math.dist((p.x, p.y), (self.x, self.y)) < 200:
                g.hurt_player(p, 30, hazard=True)
        g.explode(self.x, self.y, 230, 200, safe=True)

    def discharge(self):
        g = self.g
        self.blast, self.temp = 1.6, 40.0
        self.up = [False] * RODS
        g.banner("FULL POWER! DISCHARGE!", 3)
        g.shake = [1.0 for _ in g.shake]
        g.sfx("boom", 1)
        g.explode(self.x, self.y, 480, 420, safe=True)
        for p in g.alive_players():
            if isinstance(p.carry, Coolant):
                p.carry = None
        self.finish()
