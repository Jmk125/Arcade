"""Shuttle-built crossings. The deployment bank is always west of the cut."""
import math
from operations import Operation, near

EDGE = 115
LANE = 31


def layout(g, kinds, points):
    """Reserve an uninterrupted strip and a clear approach on both sides."""
    g.cut = None
    if "bridge" not in kinds:
        return
    i = kinds.index("bridge")
    x = round(g.W * .64)
    y = round(max(800, min(g.H-950, points[i][1])))
    g.cut = points[i] = (x, y)
    g.ex = (round((x+g.W)/2), g.ex[1])
    reserved = [g.start, g.ex, g.cut, (x-211,y)]
    # Re-site objectives whose satellites could fall into the cut. Keep all
    # originally safe points whenever possible, even on a crowded debug map.
    def clearance(pos):
        return min(math.dist(pos, other) for other in reserved)

    for j, pt in enumerate(points):
        if j == i:
            continue
        if abs(pt[0]-x) < 450 or clearance(pt) < 575:
            choices = [(g.rng.uniform(380,g.W-380), g.rng.uniform(420,g.H-670))
                       for _ in range(160)]
            choices.append((380, g.H-800))
            pt = max((pos for pos in choices if abs(pos[0]-x) >= 450), key=clearance)
            points[j] = pt
        reserved.append(pt)


class Bridge(Operation):
    WAIT = 12.0
    RADIUS = 180

    def __init__(self, g, x, y):
        super().__init__(g, x, y, "bridge")
        self.anchor = (x-211, y)
        self.sites = [self.anchor]*3
        self.paused = False

    def points(self):
        return [] if self.done or len(self.fixed)==3 else [self.anchor]

    def targets(self):
        return self.points() if self.phase=="waiting" else []

    def status(self):
        return f"{len(self.fixed)}/3"

    def prompt(self):
        return f"CALL BEAM {len(self.fixed)+1}/3"

    def interact(self, p, held, pressed, dt):
        if p.cpu or not pressed or not self.targets() or not near(p,self.anchor,self.use_r):
            return
        self.phase = "inbound"
        self.timer = self.WAIT
        self.wave = 0
        self.g.banner(f"BEAM {len(self.fixed)+1}/3  /  DEFEND THE BEACON", 2)
        self.g.sfx("beep", .8)

    def update(self, dt):
        if self.done or self.phase != "inbound":
            return
        g = self.g
        self.paused = not any(near(p,self.anchor,self.RADIUS) for p in g.alive_players())
        if self.paused:
            return
        if self.wave <= 0 and self.timer > 3:
            # Offset the wave so ground troops attack from the usable bank.
            g.spawn_wave(self.anchor[0]-100, self.y, 4+len(self.fixed), 235, 300)
            self.wave = 6
        self.wave -= dt
        self.timer = max(0, self.timer-dt)
        if self.timer:
            return
        self.fixed.add(len(self.fixed))
        g.sfx("boom", .7)
        for p in g.alive_players():
            if near(p,self.anchor,400):
                g.shake[p.i] = .2
        if len(self.fixed)==3:
            self.phase = "built"
            self.finish()
        else:
            self.phase = "waiting"
            g.banner(f"BEAM {len(self.fixed)} LOCKED  /  CALL NEXT SHUTTLE", 2)
