"""Shard charges: each one is armed by stopping a sweeping marker in the green, three times over."""
import math

import operations

# (half width of the green zone, sweeps per second across the line), easiest first
STAGES = ((0.13, 0.70), (0.095, 0.95), (0.065, 1.20))


class Charges(operations.Operation):
    hides = False               # the trooper stays on screen while working

    def __init__(self, g, x, y, kind="charges"):
        super().__init__(g, x, y, kind)
        self.workers = {}       # charge number -> [trooper, stage, clock]
        self.flash = {}         # charge number -> seconds; positive for a hit, negative for a miss

    def targets(self):
        if self.done or self.phase == "fuse":
            return []
        return [self.sites[i] for i in self.remaining() if i not in self.workers]

    def prompt(self):
        return "ACTION: ARM THE CHARGE"

    def marker(self, i):
        _, stage, clock = self.workers[i]
        return 1.0 - abs((clock * STAGES[stage][1]) % 2.0 - 1.0)

    def interact(self, p, held, pressed, dt):
        if p.cpu or not pressed or p.carry is not None:
            return
        free = [i for i in self.remaining() if i not in self.workers
                and math.dist(self.sites[i], (p.x, p.y)) < self.use_r]
        if not free:
            return
        i = min(free, key=lambda k: math.dist(self.sites[k], (p.x, p.y)))
        self.workers[i] = [p, 0, 0.0]
        self.progress[i] = 0.0
        p.ride, p.release_action = self, True
        p.vx = p.vy = 0.0
        self.g.sfx("beep", 1)

    def job(self, p):
        return next((i for i, w in self.workers.items() if w[0] is p), None)

    def leave(self, i):
        p = self.workers.pop(i)[0]
        if p.ride is self:
            p.ride = None
            p.release_action = True

    def ride(self, p, inp, dt):
        """Fire stops the marker; moving steps away (and the charge starts over)."""
        i = self.job(p)
        if i is None:
            p.ride = None
            return
        p.vx = p.vy = 0.0
        p.moving = p.firing = False
        if math.hypot(inp.get("mx", 0), inp.get("my", 0)) > 0.5:
            self.progress[i] = 0.0
            self.leave(i)
            return
        if inp.get("fp") and abs(self.flash.get(i, 0.0)) <= 0:
            self.stop(i)

    def stop(self, i):
        g = self.g
        work = self.workers[i]
        p, stage = work[0], work[1]
        if abs(self.marker(i) - 0.5) <= STAGES[stage][0]:
            work[1] += 1
            self.flash[i] = 0.3
            g.sfx("beep", 1)
        else:
            work[1] = max(0, stage - 1)          # a miss costs one step, not the whole charge
            self.flash[i] = -0.45
            g.sfx("death", 0.4)
            g.popup("MISSED!", *self.sites[i])
        work[2] = 0.0
        self.progress[i] = work[1] / len(STAGES)
        if work[1] < len(STAGES):
            return
        self.leave(i)
        self.fixed.add(i)
        g.sfx("success", 1)
        if self.remaining():
            g.banner("CHARGE ARMED - %d TO GO" % len(self.remaining()), 2)
            g.spawn_wave(*self.sites[i], 3 + g.level // 3, 260, 380)
        else:
            self.phase, self.timer = "fuse", 3.0
            g.banner("CHARGES ARMED - STAND CLEAR", 2)

    def update(self, dt):
        for i in list(self.flash):
            v = self.flash[i]
            self.flash[i] = max(0.0, v - dt) if v > 0 else min(0.0, v + dt)
        for i, work in list(self.workers.items()):
            if not work[0].alive or work[0].ride is not self:
                work[0].ride = None
                del self.workers[i]
                self.progress[i] = 0.0
            else:
                work[2] += dt
        super().update(dt)
