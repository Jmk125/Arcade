"""The deep drill: spin it up, nurse it through three faults from its console, and strike loot."""
import math

import operations

KEYS = "urdl"
FAULTS = ((0.25, "heat"), (0.50, "jam"), (0.75, "rock"))


class Drill(operations.Operation):
    use_r = 48
    hides = False                   # the trooper at the console stays on screen
    RUN = 34.0                      # seconds of actual drilling
    HULL = 56
    BREACH = 4.0
    CODE = 6
    VENTS, TURNS, BEATS = 3, 16, 8
    BEAT = 1.05

    def __init__(self, g, x, y, kind="drill"):
        super().__init__(g, x, y, kind)
        self.terminal = x + 134, y + 62
        self.phase = "start"
        self.code = [g.rng.choice(KEYS) for _ in range(self.CODE)]
        self.typed = 0
        self.typer = None
        self.depth = self.clock = self.spin = 0.0
        self.faults = list(FAULTS)
        self.vents = self.beats = 0
        self.needle = 0.0
        self.zone = 0.7
        self.flash = 0.0            # >0 after a good input, <0 after a bad one
        self.grip = 0.0             # jam: how fast the bit is being worked
        self.last_key = None
        self.turning = 0            # jam: +1 clockwise, -1 the other way
        self.key, self.beat, self.struck = "u", 0.0, False
        self.wave = self.raid = 3.0
        self.loot = 0

    # ---- console -------------------------------------------------------------------------------------------
    def asking(self):
        return self.phase in ("start", "stall", "heat", "jam", "rock")

    def targets(self):
        if self.done or not self.asking() or self.typer:
            return []
        return [self.terminal]

    def prompt(self):
        return {"start": "ACTION: ENTER START CODE", "stall": "ACTION: REBOOT THE DRILL",
                "heat": "ACTION: VENT THE STEAM", "jam": "ACTION: FREE THE BIT",
                "rock": "ACTION: BOOST THE PRESSURE"}.get(self.phase, "")

    def interact(self, p, held, pressed, dt):
        if p.cpu or not pressed or not self.targets():
            return
        self.typer, p.ride, p.release_action = p, self, True
        p.vx = p.vy = 0.0
        self.typed, self.last_key, self.turning = 0, None, 0
        self.g.sfx("beep", 1)

    def leave(self):
        if self.typer:
            self.typer.ride = None
            self.typer.release_action = True
            self.typer = None

    def ride(self, p, inp, dt):
        """At the console the fire directions and action work the panel; moving steps away."""
        if p is not self.typer:
            p.ride = None
            return
        p.vx = p.vy = 0.0
        p.moving = p.firing = False
        pressed = inp.get("actp", False)
        if p.release_action:
            p.release_action = inp.get("act", False)
            pressed = False
        if math.hypot(inp.get("mx", 0), inp.get("my", 0)) > 0.5:
            self.leave()
            return
        for key in inp.get("fp", ()):
            self.press(key)
            if self.typer is not p:
                return
        if pressed and self.phase == "heat":
            self.vent()

    def good(self):
        self.flash = 0.25
        self.g.sfx("beep", 1)

    def bad(self):
        self.flash = -0.25
        self.g.sfx("death", 0.35)

    def press(self, key):
        if self.phase in ("start", "stall"):
            if key != self.code[self.typed]:
                self.typed = 0
                self.bad()
                return
            self.typed += 1
            self.good()
            if self.typed >= self.CODE:
                first = self.phase == "start"
                self.hp = 100.0
                self.resume("DRILL RUNNING - DEFEND IT!" if first else "DRILL REBOOTED")
                if first:
                    self.g.spawn_wave(self.x, self.y, 3 + self.g.level // 3, 320, 420)
        elif self.phase == "jam":
            # roll the four directions round in a circle, either way
            if self.last_key is not None and key in KEYS:
                step = (KEYS.index(key) - KEYS.index(self.last_key)) % 4
                way = 1 if step == 1 else -1 if step == 3 else 0
                if way and self.turning in (0, way):
                    self.turning = way
                    self.grip = min(1.0, self.grip + 1.0 / self.TURNS)
                    self.g.sfx("beep", 0.5)
                    if self.grip >= 0.999:
                        self.resume("BIT IS FREE!")
                elif way:
                    self.turning = way
            self.last_key = key
        elif self.phase == "rock":
            if self.struck:
                return
            self.struck = True
            if key == self.key:
                self.beats += 1
                self.good()
                if self.beats >= self.BEATS:
                    self.resume("PRESSURE BOOSTED - BREAKING THROUGH!")
            else:
                self.beats = max(0, self.beats - 1)
                self.bad()

    def vent(self):
        if abs(self.needle - self.zone) > 0.11:
            self.vents = max(0, self.vents - 1)
            self.bad()
            return
        self.vents += 1
        self.good()
        g = self.g
        for e in list(g.enemies):                       # a scalding blast
            if not e.dead and math.hypot(e.x - self.x, e.y - self.y) < 210:
                g.dmg_enemy(e, 60, self.typer.i if self.typer else -1)
        self.zone = g.rng.uniform(0.18, 0.82)
        if self.vents >= self.VENTS:
            self.resume("TEMPERATURE NORMAL")

    def resume(self, text):
        self.phase, self.active = "drill", True
        self.leave()
        self.g.banner(text, 2.5)
        self.g.sfx("success", 1)

    # ---- the run -------------------------------------------------------------------------------------------
    def points(self):
        if self.done or self.phase == "breach":
            return []
        return [self.terminal] if self.asking() else [(self.x, self.y)]

    def status(self):
        if self.done:
            return "DONE"
        return {"start": "START", "stall": "STALLED", "heat": "OVERHEAT", "jam": "JAMMED", "rock": "HARD ROCK",
                "breach": "STRIKE!"}.get(self.phase, "DRILL %d%%" % (100 * self.depth))

    def update(self, dt):
        if self.done:
            return
        g = self.g
        self.clock += dt
        self.flash = max(0.0, self.flash - dt) if self.flash > 0 else min(0.0, self.flash + dt)
        if self.typer and (not self.typer.alive or self.typer.ride is not self):
            self.typer.ride = None
            self.typer = None
        if self.phase == "start":
            return
        near = self.typer or any(math.dist((p.x, p.y), (self.x, self.y)) < 340 for p in g.alive_players())
        if self.phase == "drill":
            if near:
                self.spin += dt * 11
                self.depth = min(1.0, self.depth + dt / self.RUN)
            if self.faults and self.depth >= self.faults[0][0]:
                self.fault(self.faults.pop(0)[1])
            elif self.depth >= 1.0:
                self.strike()
                return
        elif self.phase == "heat":
            self.needle = 0.5 + 0.5 * math.sin(self.clock * 2.7)
        elif self.phase == "jam":
            self.grip = max(0.0, self.grip - 0.1 * dt)
            self.spin += dt * 9 * self.grip
        elif self.phase == "rock":
            self.beat += dt
            self.spin += dt * 2
            if self.beat >= self.BEAT:
                self.beat, self.struck = 0.0, False
                self.key = g.rng.choice([k for k in KEYS if k != self.key])
        elif self.phase == "breach":
            self.spin += dt * 20
            self.geyser(dt)
            return
        self.defend(dt, near)

    def fault(self, kind):
        g = self.g
        self.phase, self.active = kind, False
        self.vents = self.beats = 0
        self.grip, self.beat, self.struck = 0.0, 0.0, False
        g.banner({"heat": "OVERHEATING! GET TO THE CONSOLE", "jam": "THE BIT IS JAMMED! GET TO THE CONSOLE",
                  "rock": "HARD ROCK! GET TO THE CONSOLE"}[kind], 3)
        g.sfx("alarm", 1)
        g.shake = [0.6 for _ in g.shake]
        self.burrow(3 + g.level // 3)

    def burrow(self, n):
        """Bugs tear up out of the ground around the machine."""
        g = self.g
        for _ in range(n):
            a = g.rng.uniform(0, math.tau)
            far = g.rng.uniform(150, 220)
            x, y = g.free_point(self.x + math.cos(a) * far, self.y + math.sin(a) * far, 10)
            g.add_enemy("crawler", x, y, None).chew = (self, 0, a)
            g.booms.append([x, y, 24, 0.0])

    def defend(self, dt, near):
        g = self.g
        for e in g.enemies:
            if e.dead or e.frozen or e.kind in ("egg", "root", "nest", "tower", "pod", "seed", "barrier"):
                continue
            dx, dy = e.x - self.x, e.y - self.y
            far = math.hypot(dx, dy)
            if far < e.r + self.HULL:
                if self.phase != "stall":
                    self.hp -= 3.0 * dt
                if 0.01 < far < self.HULL and e.r < 24:
                    e.x, e.y = self.x + dx / far * self.HULL, self.y + dy / far * self.HULL
        if self.hp <= 0 and self.phase != "stall":
            self.hp = 0.0
            if self.phase != "drill":                   # the fault it was on still needs doing afterwards
                self.faults.insert(0, (0.0, self.phase))
            self.leave()
            self.phase, self.active, self.typed = "stall", False, 0
            g.banner("DRILL WRECKED! REBOOT IT AT THE CONSOLE", 3.5)
            g.sfx("death", 1)
        if not near:
            return
        self.wave -= dt
        if self.wave <= 0:
            self.wave = 5.0
            g.spawn_wave(self.x, self.y, 2 + g.level // 3, 300, 400)
        self.raid -= dt
        if self.raid <= 0:
            self.raid = 5.5
            if len(self.raiders()) < 5:
                self.burrow(2)

    def wants(self, line):
        return not self.done and self.phase not in ("start", "breach")

    def bite_spot(self, line, u):
        return self.x + math.cos(u) * 62, self.y + math.sin(u) * 48

    def bite(self, line, dt):
        pass                        # damage is counted for anything touching the hull

    def raiders(self):
        return [e for e in self.g.enemies if not e.dead and getattr(e, "chew", None) and e.chew[0] is self]

    # ---- the payoff ----------------------------------------------------------------------------------------
    def strike(self):
        g = self.g
        self.phase, self.active, self.clock = "breach", False, 0.0
        self.leave()
        g.banner("BREAKTHROUGH! CRYSTAL CAVERN!", 3.5)
        g.sfx("boom", 1)
        g.sfx("success", 1)
        g.shake = [1.2 for _ in g.shake]
        g.explode(self.x, self.y, 420, 300, safe=True)

    def geyser(self, dt):
        g = self.g
        kinds = ("weapon", "health", "weapon", "grenade", "weapon", "health", "weapon", "grenade", "weapon", "health")
        while self.loot < len(kinds) and self.clock >= 0.3 + self.loot * 0.28:
            a = self.loot * math.tau / len(kinds) + 0.3
            far = 140 + 40 * (self.loot % 2)
            x, y = g.free_point(self.x + math.cos(a) * far, self.y + math.sin(a) * far * 0.8, 16)
            g.pickups.append(dict(x=x, y=y, kind=kinds[self.loot], w=g.rng.choice(operations_weapons()),
                                  age=0.0, crate=True))
            g.booms.append([x, y, 22, 0.0])
            g.sfx("pickup", 0.8)
            self.loot += 1
        if self.clock >= self.BREACH:
            self.finish()


def operations_weapons():
    import game
    return game.WEAPON_ORDER
