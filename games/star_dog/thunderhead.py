"""Cloudbreak's opening: a free-flight storm fed by five Red Collar generators.

Fly close to a lightning strike (not into it) to charge, then fire at a generator.  With all five
down the sky clears and the squadron arrives.
"""
import math
from catharsis import pos, along, in_sights, clamp

AREA = 600                      # the storm's arena is much wider than the duel's
SITES = ((60, 52, 430), (440, 38, 135), (265, 72, -345), (-300, 34, -325), (-455, 64, 130))
FULL_CHARGE = 3
WARN = 1.35                     # seconds of crackle before a strike
HIT, NEAR = 10, 30              # horizontal distance: hurts / charges
CLEARING = 3.2                  # seconds for the sky to open afterwards
REACH = 240                     # longest discharge
DARK = .92                      # stays this dark until the last generator falls


class Generator:
    radius = 13

    def __init__(self, x, y, z):
        self.x, self.y, self.z = x, y, z
        self.dead = False


class Strike:
    def __init__(self, x, z, owner):
        self.x, self.z, self.owner = x, z, owner
        self.y = owner.y
        self.age = 0.0
        self.done = False


class Storm:
    def __init__(self, battle):
        self.b = battle
        self.gens = [Generator(*at) for at in SITES]
        self.strikes, self.arcs = [], []          # arcs: (from, to, seconds left)
        self.charge = [0] * len(battle.w.players)
        self.next_strike = [2.5 + i * .8 for i in range(len(battle.w.players))]
        self.clock = self.flash = 0.0
        self.dry = 0.0                            # time since anyone gained charge
        self.clearing = None
        self.shown = False                        # the approach cutscene
        self.dark = DARK
        self.said = set()

    # ---- state --------------------------------------------------------------
    def down(self):
        return sum(g.dead for g in self.gens)

    def jammed(self):
        return self.down() > 0 and self.clearing is None

    def near(self):
        """The charge zone widens a little for anyone who is struggling."""
        return NEAR + clamp((self.dry - 25) * .5, 0, 16)

    def charge_of(self, p):
        return self.charge[self.b.w.players.index(p)]

    def lock(self, p):
        """The generator a charged pilot would hit by firing now."""
        if self.charge_of(p) < FULL_CHARGE or self.clearing is not None:
            return None
        choices = [(math.dist(pos(p), pos(g)), i, g) for i, g in enumerate(self.gens)
                   if not g.dead and in_sights(p, pos(g), g.radius + 6)]
        choices = [c for c in choices if c[0] < REACH]
        return min(choices)[2] if choices else None

    def say(self, key, who, line):
        if key not in self.said:
            self.said.add(key)
            self.b.friendly_call(who, line)

    # ---- simulation ---------------------------------------------------------
    def pilot(self, p, command, events):
        g = command.get("fire") and not p.edge and self.lock(p)
        if g:
            self.discharge(p, g, events)

    def discharge(self, p, g, events):
        self.charge[self.b.w.players.index(p)] = 0
        g.dead = True
        self.arcs.append((pos(p), pos(g), .45))
        self.flash = .35
        w = self.b.w
        w.blasts.append([*pos(g), 0, 2.4])
        w.score += 500
        events.append(("thunder", None))
        events.append(("boom", None))
        n = self.down()
        if n < len(self.gens):
            who, line = (("baxter", "One down! ...and there goes the radar."),
                         ("ollie", "Two down! They're hiding in the clouds."),
                         ("lucy", "Three! Keep catching that lightning."),
                         ("baxter", "Four down! Just one more!"))[n - 1]
            self.say(n, who, line)
        else:
            self.say("last", "penguin", "That's the last one. Look at the sky!")
            self.clearing = CLEARING
            self.strikes.clear()
            w.foe_shots.clear()

    def step(self, p, dt, events):
        w = self.b.w
        self.clock += dt
        self.flash = max(0, self.flash - dt)
        self.arcs = [(a, b, t - dt) for a, b, t in self.arcs if t > dt]
        if self.clearing is not None:
            self.clearing -= dt
            self.dark = DARK * clamp(self.clearing / CLEARING, 0, 1)
            if self.clearing <= 0:
                for t in self.b.parts:
                    t.dead = True
                self.b.remaining = 4
                self.b.scramble(p)                # ends the storm and brings in the squadron
                events.append(("bark", None))
            return
        self.dry += dt
        if self.clock > 1:
            self.say("start", "penguin", "Five generators! They're making the storm!")
        if self.clock > 9:
            self.say("hint", "ollie", "Fly close to the lightning. Close, not into it!")
        self.fizzle(dt, events)
        for i, q in enumerate(w.players):
            if not q.lives:
                continue
            self.next_strike[i] -= dt
            if self.next_strike[i] <= 0:
                full = self.charge[i] >= FULL_CHARGE
                self.next_strike[i] = 5.5 if full else 3.0
                self.strikes.append(self.aim_at(q))
        for s in self.strikes:
            s.age += dt
            if s.age >= WARN and not s.done:
                s.done = True
                self.land(s, events)
        self.strikes = [s for s in self.strikes if s.age < WARN + .45]

    def aim_at(self, q):
        """Beside the flight path: flying straight is safe, steering toward it charges."""
        rng = self.b.w.rng
        ahead = q.speed * WARN
        side = rng.choice((-1, 1)) * rng.uniform(34, 46)
        x = q.x + math.sin(q.heading) * ahead + math.cos(q.heading) * side
        z = q.z + math.cos(q.heading) * ahead - math.sin(q.heading) * side
        r = math.hypot(x, z)
        if r > AREA - 14:
            x, z = x * (AREA - 14) / r, z * (AREA - 14) / r
        return Strike(x, z, q)

    def land(self, s, events):
        self.flash = .18
        events.append(("thunder", None))
        for i, q in enumerate(self.b.w.players):
            if not q.lives:
                continue
            d = math.hypot(q.x - s.x, q.z - s.z)
            if d < HIT:
                self.b.hurt(q, events, 12)
            elif d < self.near() and self.charge[i] < FULL_CHARGE:
                self.charge[i] += 1
                self.dry = 0.0
                self.arcs.append(((s.x, q.y, s.z), pos(q), .25))
                events.append(("relic", None))
                if self.charge[i] == FULL_CHARGE:
                    self.say("full", "lucy", "Charged up! Line up a generator and fire!")

    def fizzle(self, dt, events):
        """Ordinary lasers splash off a generator's shield."""
        for shot in self.b.w.shots:
            for g in self.gens:
                if g.dead or shot.dead:
                    continue
                step = [v * dt for v in shot.velocity]
                back = [a - s for a, s in zip(pos(shot), step)]
                length = max(.001, sum(s * s for s in step))
                k = clamp(sum((c - a) * s for c, a, s in zip(pos(g), back, step)) / length, 0, 1)
                if math.dist(pos(g), [a + s * k for a, s in zip(back, step)]) < g.radius:
                    shot.dead = True
                    events.append(("clink", None))
                    self.say("fizzle", "penguin", "Lasers just bounce off! We need more juice!")
