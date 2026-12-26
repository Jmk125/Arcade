"""The big gun: haul five shells, punch in the launch code, guard the barrel, then fire."""
import math

import operations

SHELLS = 5


class Shell:
    """One very heavy shell on a trooper's shoulders."""
    kind = "shell"
    slow, heavy = 0.5, True

    def __init__(self, obj, p, i):
        self.obj, self.p, self.i = obj, p, i

    def drop(self):
        if self.p.carry is self:
            self.p.carry = None
        if self.obj.held.pop(self.i, None):
            self.obj.shells[self.i] = self.p.x, self.p.y + 14


class Launch:
    """The view from orbit. It runs instead of the game until it ends or someone skips it."""
    LENGTH, AWAY, HIT = 7.5, 0.9, 4.4

    def __init__(self, obj):
        self.obj, self.t = obj, 0.0
        self.cache = None

    def tick(self, dt, inputs):
        g = self.obj.g
        was, self.t = self.t, self.t + dt
        if was < self.AWAY <= self.t:
            g.sfx("launch", 1)
        if was < self.HIT <= self.t:
            g.sfx("boom", 1)
            g.sfx("death", 1)
        skip = self.t > 1.0 and any(i and i.get("actp") for i in inputs)
        if self.t >= self.LENGTH or skip:
            g.cine = None
            self.obj.impact()


class Cannon(operations.Operation):
    use_r = 44
    hides = False               # the trooper at the console stays on screen
    RAISE = 20.0

    def __init__(self, g, x, y, kind="artillery"):
        super().__init__(g, x, y, kind)
        rng = g.rng
        self.phase = "load"
        self.terminal = x + 150, y + 74
        self.monument = x, y + 180          # campaign puts the crater 180 above this: on the gun
        turn = rng.uniform(0, math.tau)
        self.shells = {}                    # shell number -> where it lies
        for i in range(SHELLS):
            a = turn + i * math.tau / SHELLS + rng.uniform(-0.25, 0.25)
            far = rng.uniform(250, 340)
            self.shells[i] = g.free_point(x + math.cos(a) * far, y + math.sin(a) * far, 24)
        self.held = {}                      # shell number -> Shell
        self.loaded = 0
        self.code = [rng.choice("urdl") for _ in range(SHELLS)]
        self.typed = 0
        self.typer = None
        self.elev = self.off = self.clock = 0.0
        self.cranking = False
        self.raid = 2.0
        self.clank = 0.0

    # ---- what a trooper can do -----------------------------------------------------------------------------
    def targets(self):
        if self.done:
            return []
        if self.phase == "load":
            return list(self.shells.values())
        if self.phase == "code":
            return [] if self.typer else [self.terminal]
        if self.phase == "raise":
            return [(self.x, self.y)] if self.off > 0.02 else []
        if self.phase == "ready":
            return [self.terminal]
        return []

    @property
    def reach(self):
        return 84 if self.phase == "raise" else 44

    use_r = reach

    def prompt(self):
        return {"load": "ACTION: LIFT THE SHELL", "code": "ACTION: ENTER LAUNCH CODE",
                "raise": "HOLD ACTION: CRANK IT BACK", "ready": "ACTION: FIRE!"}.get(self.phase, "")

    def interact(self, p, held, pressed, dt):
        if p.cpu or not (held or pressed) or not self.targets():
            return
        g = self.g
        if self.phase == "load":
            if pressed and p.carry is None:
                i = min(self.shells, key=lambda k: math.dist(self.shells[k], (p.x, p.y)))
                if math.dist(self.shells[i], (p.x, p.y)) < self.use_r:
                    del self.shells[i]
                    self.held[i] = p.carry = Shell(self, p, i)
                    p.release_action = True
                    g.sfx("pickup", 1)
                    g.banner("HEAVY! GET IT TO THE CANNON  (ACTION SETS IT DOWN)", 2.5)
        elif self.phase == "code":
            if pressed:
                self.typer, p.ride, p.release_action = p, self, True
                p.vx = p.vy = 0.0
                g.sfx("beep", 1)
        elif self.phase == "raise":
            if held:
                self.cranking = True
                self.off = max(0.0, self.off - 0.55 * dt)
        elif self.phase == "ready" and pressed:
            self.phase = "fired"
            p.release_action = True
            g.cine = Launch(self)

    def ride(self, p, inp, dt):
        """Typing at the console: the fire directions are the keys."""
        if p is not self.typer:
            p.ride = None
            return
        p.vx = p.vy = 0.0
        p.moving = p.firing = False
        if p.release_action:
            p.release_action = inp.get("act", False)
        elif inp.get("actp"):
            self.leave()
            return
        for key in inp.get("fp", ()):
            if key == self.code[self.typed]:
                self.typed += 1
                self.g.sfx("beep", 1)
            else:
                self.typed = 0
                self.g.sfx("death", 0.4)
                self.g.popup("WRONG KEY", *self.terminal)
            if self.typed >= SHELLS:
                self.leave()
                self.phase = "raise"
                self.g.banner("ARMED! GUARD THE GUN WHILE IT TAKES AIM", 3)
                self.g.sfx("alarm", 1)
                self.g.spawn_wave(self.x, self.y, 4 + self.g.level // 3, 330, 420)
                return

    def leave(self):
        if self.typer:
            self.typer.ride = None
            self.typer.release_action = True
            self.typer = None

    # ---- the run -------------------------------------------------------------------------------------------
    def points(self):
        if self.done or self.phase in ("fired", "after"):
            return []
        if self.phase == "load":
            return [(self.x, self.y)] if self.held else list(self.shells.values())
        if self.phase in ("code", "ready"):
            return [self.terminal]
        return [(self.x, self.y)]

    def status(self):
        if self.done:
            return "DONE"
        if self.phase == "load":
            return "SHELLS %d/%d" % (self.loaded, SHELLS)
        if self.phase == "raise":
            return "OFF AIM" if self.off > 0.35 else "AIMING %d%%" % (100 * self.elev)
        return {"code": "ENTER CODE", "ready": "FIRE!"}.get(self.phase, "FIRED")

    def update(self, dt):
        if self.done:
            return
        g = self.g
        self.clank = max(0.0, self.clank - dt)
        if self.typer and (not self.typer.alive or self.typer.ride is not self):
            self.typer.ride = None
            self.typer = None
        if self.phase == "load":
            for i, shell in list(self.held.items()):
                p = shell.p
                if p.alive and math.dist((p.x, p.y), (self.x, self.y)) < 76:
                    del self.held[i]
                    p.carry = None
                    self.loaded += 1
                    self.clank = 0.6
                    g.sfx("boom", 0.5)
                    g.banner("SHELL %d OF %d LOADED - CODE KEY UNLOCKED" % (self.loaded, SHELLS), 2.5)
                    g.spawn_wave(self.x, self.y, 2 + g.level // 3, 320, 420)
            if self.loaded >= SHELLS:
                self.phase = "code"
                g.banner("LOADED! ENTER THE CODE AT THE CONSOLE", 3)
                g.sfx("success", 1)
        elif self.phase == "raise":
            if self.off <= 0.35:
                self.elev = min(1.0, self.elev + dt / self.RAISE)
            self.send_raiders(dt)
            self.cranking = False
            if self.elev >= 1.0:
                self.phase, self.off = "ready", 0.0
                g.banner("ON TARGET - HIT THE BIG RED BUTTON!", 3)
                g.sfx("success", 1)
        elif self.phase == "after":
            self.clock += dt
            if self.clock >= 1.6:
                self.finish()

    def impact(self):
        g = self.g
        self.phase, self.clock = "after", 0.0
        g.shake = [1.2 for _ in g.shake]
        g.explode(self.x, self.y, 750, 700, safe=True)
        g.banner("DIRECT HIT!", 2.5)

    # ---- bugs that knock the gun off aim (see Game.upd_enemies) -----------------------------------------------
    def wants(self, line):
        return not self.done and self.phase == "raise"

    def bite_spot(self, line, u):
        return self.x + math.cos(u) * 66, self.y + math.sin(u) * 46

    def bite(self, line, dt):
        before = self.off
        self.off = min(1.0, self.off + 0.11 * dt)
        if before <= 0.35 < self.off:
            self.g.banner("KNOCKED OFF AIM! CRANK IT BACK", 2.5)
            self.g.sfx("alarm", 1)

    def raiders(self):
        return [e for e in self.g.enemies if not e.dead and getattr(e, "chew", None) and e.chew[0] is self]

    def send_raiders(self, dt):
        self.raid -= dt
        if self.raid > 0:
            return
        g = self.g
        duo = len(g.alive_players()) > 1
        self.raid = 3.4 if duo else 4.2
        for _ in range(min(3 if duo else 2, (7 if duo else 4) - len(self.raiders()))):
            a = g.rng.uniform(0, math.tau)
            x, y = g.free_point(self.x + math.cos(a) * 370, self.y + math.sin(a) * 370, 10)
            g.add_enemy("crawler", x, y, None).chew = (self, 0, a)
