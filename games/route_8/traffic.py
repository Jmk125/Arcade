"""The ride between towns: no papers, just get through the traffic.  No drawing in here."""
import math
import road_events as extra
from rules import Route, Thing

LANES = (-81, -27, 27, 81)           # the left two come at you, the right two go your way
HIGHWAY = 108                        # half the width of the tarmac
LENGTH = 5200.0


# Indexed by the destination, starting with the return trip to Maple Park.
APPROACHES = (
    ("PARKWAY", "tire", "leaves"),
    ("COAST RUN", "buoy", "wash"),
    ("METRO LOOP", "bollard", "oil"),
    ("FARM ROAD", "barrel", "mud"),
    ("SUMMIT RUN", "rock", "slush"),
)
PATCHES = {"leaves":"sand", "wash":"sprinkler", "oil":"ice", "mud":"sand", "slush":"apples"}
ROLLERS = {"tire":46, "buoy":36, "barrel":30}
LOCAL = {kind for _,a,b in APPROACHES for kind in (a,b)}
ROWSIZE = 5
SWEEP = 25


class Traffic(Route):
    half = HIGHWAY - 6

    def _build(self):
        self.length = LENGTH
        self.wait = 1.6              # seconds until the next vehicle
        self.coins = self.coins_out = 0
        self.crashes = 0
        self.destination = self.town % len(APPROACHES)
        self.highway, obstacle, patch = APPROACHES[self.destination]
        self.rows, self.sweeps = [], 0
        deck = []
        if self.players == 2:
            self.riders[0].u, self.riders[1].u = 16, 46
        else:
            self.riders[0].u = 27
        v = 620.0
        while v < LENGTH - 300:      # coins come in short lines down a lane, road works in between
            u = self.rng.choice(LANES)
            self.rows.append([0]*self.players)
            for i in range(ROWSIZE):
                coin = Thing("coin",u,v+i*26)
                coin.row = len(self.rows)-1
                self.things.append(coin)
                self.coins_out += 1
            v += 260
            u = self.rng.choice(LANES)
            if not deck:
                deck = [obstacle,patch,self.rng.choice(("cone","pothole"))]
                self.rng.shuffle(deck)
            kind = deck.pop()
            if kind in ROLLERS:
                u = self.rng.choice((-48,48))
            for i in range(3 if kind == "cone" else 1):
                self.things.append(Thing(kind, u + (i - 1) * 14 * (kind == "cone"), v + i * 8))
            v += self.rng.uniform(150, 260) * self.ease

        extra.initialize(self)

    def _collect(self, rider, coin):
        coin.gone = True
        self.coins += 1
        self.wallet += 1
        row = self.rows[coin.row]
        row[rider.number] += 1
        if sum(row) == ROWSIZE:
            self.sweeps += 1
            rider.score += 25
            for player, count in zip(self.riders,row):
                player.score += count*SWEEP
            self.emit("cheer",coin.u,coin.v,"SWEEP! +%d" % (SWEEP*ROWSIZE))
        else:
            self._score(rider.number,25,"catch",coin.u,coin.v)

    @property
    def row_progress(self):
        # Keep the oldest reachable row visible until the trailing rider passes.
        rear = self.cam+min(r.lead for r in self.riders)
        for th in self.things:
            if th.kind=="coin" and not th.gone and th.v+14>=rear:
                return sum(self.rows[th.row])
        return 0

    def _approach(self, th):
        # Distance-based warnings give both riders the same view of a hazard.
        gap = th.v - self.cam - max(r.lead for r in self.riders)
        th.phase = max(0., min(1., (222-gap)/120))
        if th.kind in ROLLERS:
            th.u = th.origin + th.side*ROLLERS[th.kind]*math.sin((th.v-self.cam-60)/84)


    def _local_hit(self, r, th):
        if r.z > 7:
            return
        if th.kind in PATCHES:
            if r.effect_time <= 0:
                self.emit("thud",r.u,th.v,th.kind.upper()+"!")
                r.drift = -th.side if th.kind=="wash" else (r.lean or -th.side)*.52
            r.effect = PATCHES[th.kind]
            r.effect_time = .25 if th.kind!="oil" else .38
        elif th.phase >= 1:
            self.crash(r)
            if th.kind in ROLLERS:
                th.gone = True

    @property
    def ease(self):
        return max(0.6, 1.0 - 0.1 * (self.town - 1))

    def _spawn(self):
        rng = self.rng
        u = rng.choice(LANES)
        v = self.cam + 440
        if any(t.u == u and t.kind in ("car", "parked", "truck") and abs(t.v - v) < 120 for t in self.things):
            return
        kind = "car" if u < 0 else "truck" if rng.random() < 0.3 else "parked"
        car = Thing(kind, u, v, rng.randrange(4))
        car.vv = -55.0 if u < 0 else 70.0
        self.things.append(car)

    def throw(self, r, side):
        if self.detour is not None:self.stage.action(self,r,side)

    def ring(self,r):
        if self.detour is not None:self.stage.action(self,r,"bell")
        else:super().ring(r)

    def hop(self,r):
        if self.detour is not None and self.stage.index:
            self.stage.action(self,r,"hop")
        elif r.launch and r.air>.18:
            r.trick=True
        else:
            super().hop(r)

    def crash(self, r):
        if self.cargo==r.number:
            self.cargo=None
            self.emit("thud",r.u,self.cam+r.lead,"PACKAGE LOST")
        self.crashes += 1
        super().crash(r)

    def step(self, dt, steer):
        if self.over:
            return
        if self.detour is not None:
            extra.bonus_step(self,dt,steer)
            return
        self.t += dt
        extra.events(self,dt)
        up = [s[1] for r, s in zip(self.riders, steer) if r.down <= 0]
        target = 150 + 45 * (sum(up) / len(up) if up else -0.8)
        if any(r.boost for r in self.riders):target+=36
        self.speed += (target - self.speed) * min(1.0, dt * (7 if 0 in self.mods and target<self.speed else 3))
        self.cam += self.speed * dt
        for r, (x, y) in zip(self.riders, steer):
            self._ride(r, dt, x, y)
            if r.launch and not r.air:
                r.launch=False
                if r.trick:
                    self.tricks+=1
                    extra.award(self,r,150,"TRICK +150")
                    r.trick=False
        self._bump()
        self.wait -= dt
        if self.wait <= 0 and self.cam < self.length - 600:
            self.wait = self.rng.uniform(0.45, 0.95) * self.ease
            self._spawn()
        cars = [t for t in self.things if t.kind in extra.CARS]
        for th in self.things:
            th.v += th.vv * dt
            if th.kind in ("runner","police"):
                th.u=-54-27*math.cos((self.cam-th.origin)/113)
        for th in self.things:
            if th.gone:
                continue
            if th.kind in extra.SPECIAL:
                extra.collect(self,th)
                if self.detour is not None:return
                continue
            if th.kind in LOCAL:
                self._approach(th)
                w,l = (19,16) if th.kind in PATCHES else (11,11)
                # Don't spring a hazard on the rider from beneath a vehicle.
                if -20 < th.v-self.cam < 340 and any(
                    abs(c.u-th.u)<Thing.SIZE[c.kind][0]+w and
                    abs(c.v-th.v)<Thing.SIZE[c.kind][1]+l for c in cars
                ):
                    th.gone = True
                    continue
            else:
                w,l = Thing.SIZE[th.kind]
            for r in self.riders:
                if th.gone or r.down > 0 or abs(r.u - th.u) > w or abs(self.cam + r.lead - th.v) > l:
                    continue
                if th.kind == "coin":
                    self._collect(r,th)
                elif th.kind in LOCAL:
                    if r.safe<=0:
                        self._local_hit(r,th)
                elif r.safe <= 0 and not (r.launch and r.z>14) and not (th.kind in Thing.LOW and r.z > 7):
                    self.crash(r)
        for r in self.riders:extra.passing(self,r,cars,dt)
        for th in self.things:       # traffic knocks cones out of its way
            if th.kind == "cone" and any(abs(c.u - th.u) < 28 and abs(c.v - th.v) < Thing.SIZE[c.kind][1] for c in cars):
                th.gone = True
        self.things = [t for t in self.things if not t.gone and t.v > self.cam - 120]
        if not self.over and self.cam >= self.length:
            self.over = "finished"
            if self.cargo is not None:
                extra.award(self,self.riders[self.cargo],750,"DELIVERED +750")
            if not self.crashes:
                self.bonus = 1000
            self.emit("cheer")

    def tally(self):
        return self.coins, self.coins_out
