"""Field research: call the science shuttle, feed each scientist a specimen, fly them out."""
import math

import operations

# what each scientist wants to study, easiest first, and how much tougher than usual it is
SPECIMENS = (("crawler", "CRAWLER", 6.0), ("spitter", "SPITTER", 5.0), ("brute", "BIG BRUTE", 1.8))
REWARDS = ("health", "grenade", "weapon")


class Research(operations.Operation):
    LANDING, SCAN, TAKEOFF = 3.5, 10.0, 3.0

    def __init__(self, g, x, y, kind="scientists"):
        super().__init__(g, x, y, kind)
        self.phase = "call"
        self.pad = g.free_point(x + 180, y + 10, 40)     # where the shuttle first sets down
        self.sites = [self.pad] * 3                      # where each scientist stands
        self.health = [100.0] * 3
        self.down = [False] * 3
        self.hurt = [9.0] * 3                            # seconds since last bitten
        self.aboard = set()
        self.current = 0
        self.target = None
        self.sample = None                               # where the specimen fell
        self.scan = 0.0
        self.clock = 0.0
        self.raid = 0.0

    # ---- what a trooper can do -----------------------------------------------------------------------------
    def out(self):
        """Scientists on the ground."""
        return self.phase in ("request", "scan", "escort")

    def targets(self):
        if self.done:
            return []
        if self.phase == "call":
            return [(self.x, self.y)]
        return [self.sites[i] for i in range(3) if self.down[i] and self.out()]

    def prompt(self):
        return "ACTION: CALL THE SCIENCE SHUTTLE" if self.phase == "call" else "HOLD ACTION: HELP THEM UP"

    def interact(self, p, held, pressed, dt):
        if p.cpu or not (held or pressed) or self.done:
            return
        g = self.g
        if self.phase == "call":
            if pressed and math.dist((p.x, p.y), (self.x, self.y)) < self.use_r:
                self.phase, self.clock, self.active = "landing", 0.0, True
                g.banner("SCIENCE SHUTTLE INBOUND", 2.5)
                g.sfx("descent", 1)
            return
        if not held or not self.out():
            return
        for i in range(3):
            if self.down[i] and math.dist((p.x, p.y), self.sites[i]) < self.use_r:
                self.progress[i] += dt / 1.5
                if self.progress[i] >= 1.0:
                    self.down[i], self.progress[i], self.health[i] = False, 0.0, 60.0
                    g.sfx("success", 0.7)
                    g.popup("THANK YOU!", *self.sites[i])
                return

    # ---- the run -------------------------------------------------------------------------------------------
    def request(self):
        g = self.g
        kind, name, tough = SPECIMENS[self.current]
        sx, sy = self.sites[self.current]
        for _ in range(12):
            a = g.rng.uniform(0, math.tau)
            x, y = g.free_point(sx + math.cos(a) * 300, sy + math.sin(a) * 260, 24)
            if math.dist((x, y), (sx, sy)) > 200:
                break
        self.target = g.add_enemy(kind, x, y, None, tough)
        self.target.study = self
        self.phase, self.sample, self.scan = "request", None, 0.0
        g.booms.append([x, y, 30, 0.0])
        g.banner("SCIENTIST %d: I NEED A %s!" % (self.current + 1, name), 3)
        g.sfx("beep", 1)

    def walk(self, i, to, stop, dt, speed=185.0):
        x, y = self.sites[i]
        far = math.dist((x, y), to)
        if far <= stop:
            return
        step = min(far - stop, speed * dt) / far
        self.sites[i] = self.g.push_rocks(x + (to[0] - x) * step, y + (to[1] - y) * step, 8)

    def herd(self, dt):
        """Standing scientists trail the nearest trooper in a line; the one at work goes to its sample."""
        g = self.g
        humans = [p for p in g.alive_players() if not p.cpu]
        last = None
        for i in range(3):
            if self.down[i] or i in self.aboard:
                continue
            if self.phase == "scan" and i == self.current:
                self.walk(i, self.sample, 26, dt, 150)
                continue
            if last is None:
                if not humans:
                    continue
                p = min(humans, key=lambda p: math.dist((p.x, p.y), self.sites[i]))
                self.walk(i, (p.x, p.y), 42, dt)
            else:
                self.walk(i, self.sites[last], 28, dt)
            last = i

    def danger(self, dt):
        import game
        g = self.g
        for i in range(3):
            if i in self.aboard or self.down[i]:
                continue
            x, y = self.sites[i]
            biting = sum(1 for e in g.enemies if not e.dead and not e.frozen and game.ENEMY[e.kind]["dmg"] > 0
                         and e is not self.target and math.hypot(e.x - x, e.y - y) < e.r + 14)
            if biting:
                self.health[i] -= min(biting, 3) * 9.0 * (0.75, 1.0, 1.25)[g.diff] * dt
                self.hurt[i] = 0.0
            else:
                self.hurt[i] += dt
                if self.hurt[i] > 3.0:
                    self.health[i] = min(100.0, self.health[i] + 5.0 * dt)
            if self.health[i] <= 0:
                self.health[i], self.down[i], self.progress[i] = 0.0, True, 0.0
                g.banner("SCIENTIST DOWN! HELP THEM UP", 2.5)
                g.sfx("death", 0.8)

    def wants(self, line):
        return not self.done and self.phase == "scan" and not self.down[line]

    def bite_spot(self, line, u):
        x, y = self.sites[line]
        return x + math.cos(u) * 14, y + math.sin(u) * 12

    def bite(self, line, dt):
        pass                    # counted by touch in danger()

    def raiders(self):
        return [e for e in self.g.enemies if not e.dead and getattr(e, "chew", None) and e.chew[0] is self]

    def study(self, dt):
        g, i = self.g, self.current
        if not self.down[i] and math.dist(self.sites[i], self.sample) < 40:
            self.scan += dt / self.SCAN
        self.raid -= dt
        if self.raid <= 0:
            self.raid = 2.4
            if len(self.raiders()) < 3 + g.level // 4:
                a = g.rng.uniform(0, math.tau)
                x, y = g.free_point(self.sample[0] + math.cos(a) * 280, self.sample[1] + math.sin(a) * 250, 10)
                g.add_enemy("crawler", x, y, None).chew = (self, i, a)
        if self.scan < 1.0:
            return
        sx, sy = self.sites[i]
        g.pickups.append(dict(x=sx, y=sy + 26, kind=REWARDS[i], w=g.rng.choice(weapons()), age=0.0, crate=True))
        g.sfx("success", 1)
        self.current += 1
        if self.current < 3:
            self.request()
        else:
            self.phase = "escort"
            g.banner("RESEARCH COMPLETE - ESCORT THEM TO THE PAD", 3.5)

    def update(self, dt):
        if self.done:
            return
        g = self.g
        self.clock += dt
        if self.phase == "call":
            return
        if self.phase == "landing":
            if self.clock >= self.LANDING:
                self.sites = [(self.pad[0] - 30 + 30 * i, self.pad[1] + 46) for i in range(3)]
                self.request()
            return
        if self.phase == "takeoff":
            if self.clock >= self.TAKEOFF:
                self.finish()
            return
        self.herd(dt)
        self.danger(dt)
        if self.phase == "request":
            if self.target.dead:
                self.sample = self.target.x, self.target.y
                self.phase, self.raid = "scan", 0.5
                g.banner("SPECIMEN DOWN - PROTECT THE SCIENTIST", 2.5)
        elif self.phase == "scan":
            self.study(dt)
        elif self.phase == "escort":
            for i in range(3):
                if i not in self.aboard and not self.down[i] and math.dist(self.sites[i], g.ex) < 70:
                    self.aboard.add(i)
                    g.sfx("pickup", 0.8)
            if len(self.aboard) == 3:
                self.phase, self.clock = "takeoff", 0.0
                g.banner("SHUTTLE AWAY - FINE WORK", 3)
                g.sfx("launch", 1)

    # ---- what the HUD shows --------------------------------------------------------------------------------
    def points(self):
        if self.done or self.phase in ("landing", "takeoff"):
            return []
        if self.phase == "call":
            return [(self.x, self.y)]
        fallen = [self.sites[i] for i in range(3) if self.down[i]]
        if fallen:
            return fallen
        if self.phase == "request":
            return [(self.target.x, self.target.y)]
        return [self.sample if self.phase == "scan" else self.g.ex]

    def status(self):
        if self.done:
            return "DONE"
        if self.phase in ("call", "landing", "takeoff"):
            return {"call": "CALL", "landing": "INBOUND", "takeoff": "LIFTOFF"}[self.phase]
        if any(self.down):
            return "MAN DOWN"
        if self.phase == "request":
            return "STUDY %d/3" % (self.current + 1)
        if self.phase == "scan":
            return "SCAN %d%%" % (100 * self.scan)
        return "TO PAD %d/3" % len(self.aboard)


def weapons():
    import game
    return game.WEAPON_ORDER
