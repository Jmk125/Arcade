"""Grand Slam Stadium rules. Base bits run from first (1) to third (4)."""
import math


class Stadium:
    def __init__(self):
        self.bases = self.runs = self.innings = self.hits = 0
        self.by_inning = []
        self.pitch_side = 1
        self.final = 0
        self.jackpot = 50000
        self.burst = 0
        self.feed = dict(x=292, y=610, out=(0,900))

    def update(self, g, dt):
        if self.final and g.state == "play":
            self.final = max(0, self.final-dt)
            if not self.final:
                self.innings = self.bases = 0
                self.by_inning.clear()
                g.loop += 1
                g.say(["WORLD CHAMPS", f"{self.runs} RUNS"], 2, urgent=True)
                g.sfx("organ")
        if g.time < self.burst and int(g.time*6) != int((g.time-dt)*6):
            g.spark(g.rnd.randrange(98,490), g.rnd.randrange(110,350),
                    g.rnd.choice([g.table.pal["accent"], (255,230,100), (115,240,255)]), 26, 580)

    def hit(self, g, b, bases):
        if g.tilted or getattr(b,"next_hit",0) > g.time:
            return
        b.next_hit = g.time+.25
        self.hits += 1
        # Advance existing runners and the batter in a single operation.
        result = ((self.bases << 1) | 1) << (bases-1)
        self.bases = result & 7
        runs = bin(result >> 3).count("1")
        self.runs += runs
        name = ("SINGLE","DOUBLE","TRIPLE","HOME RUN")[bases-1]
        points = (1000,2500,5000,15000)[bases-1] + 10000*runs
        if runs == 4:
            name = "GRAND SLAM"
            points += 100000
        if self.final:
            points += self.jackpot
            self.jackpot += 25000
            g.sfx("jackpot")
        elif runs:
            self.innings += 1
            self.by_inning.append(runs)
        if g.multiball and not self.final:
            points *= 2
        g.add(points,b.x,b.y-40)
        g.spark(b.x,b.y,g.table.pal["accent2"],14)
        g.say([name, f"{runs} RUNS" if runs else f"{points:,}"],1.3,urgent=True)
        if runs:
            self.burst = g.time+1.2
            g.sfx("crowd")
        if bases == 4:
            g.sfx("organ")
            g.shake = .6
        if self.innings == 9 and not self.final:
            self.final = 55
            self.jackpot = 50000
            if not g.multiball:
                g.start_multiball(self.feed)
            g.save_left = max(g.save_left,15)
            self.burst = g.time + 4
            g.say(["WORLD","CHAMPIONSHIP"],2.3,urgent=True)
            g.sfx("organ")
        elif self.bases == 7 and not g.multiball:
            g.start_multiball(self.feed)
            g.say(["GRAND SLAM","MULTIBALL"],2,urgent=True)
            g.sfx("crowd")
            self.burst = g.time+2

    def sensors(self, g, b):
        if 504 <= b.y <= 515 and abs(b.x-150)<30 and b.vy < -450:
            b.state = "ramp"
            b.distance = b.section = 0
            b.ramp_speed = 950
            b.trail.clear()
            g.sfx("eject")
        elif b.vy > 0 and 545 < b.y < 610 and abs(b.x-292)<38 and not any(other.state=="pitch" for other in g.balls):
            self.wind_up(g,b)
        elif getattr(b,"first_pitch",False) and b.vy>0 and b.x<555 and 350<b.y<545:
            # The opening pitch feeds from the outfield to the mound.
            b.first_pitch = False
            b.state = "feed"
            b.trail.clear()

    def wind_up(self,g,b):
        b.first_pitch = False
        if any(other.state=="pitch" for other in g.balls):
            b.state = "play"
            b.vx,b.vy = -380,850
            return
        b.state = "pitch"
        b.pitch_time = 1.05
        b.x,b.y = 292,610
        b.vx = b.vy = 0
        b.trail.clear()
        g.sfx("lock")

    def move(self,g,b,dt):
        if b.state == "feed":
            d = math.hypot(292-b.x,610-b.y)
            if d <= 900*dt:
                self.wind_up(g,b)
            else:
                b.x += (292-b.x)*900*dt/d
                b.y += (610-b.y)*900*dt/d
        elif b.state == "pitch":
            b.pitch_time -= dt
            if b.pitch_time <= 0:
                self.pitch_side *= -1
                b.state = "play"
                b.vx,b.vy = self.pitch_side*230, 770
                g.sfx("pitch")

    def rows(self):
        return [("INNING", "active", f"{min(9,self.innings+1)} / 9"),
                ("RUNS", "done", str(self.runs)), ("HITS","done",str(self.hits)),
                ("ON BASE","next"," ".join(f"{i+1}B" if self.bases & (1<<i) else "--" for i in range(3))),
                ("WORLD CHAMPIONSHIP","active" if self.final else "todo",
                 f"{math.ceil(self.final)}s" if self.final else f"{self.innings}/9")]

    def objective(self):
        if self.final:
            return f"NEXT JACKPOT  {self.jackpot:,}", self.final/55
        if self.bases == 7:
            return "SMASH CENTER FOR A GRAND SLAM", 1
        return "SCORE A RUN TO WIN THE INNING", self.innings/9
