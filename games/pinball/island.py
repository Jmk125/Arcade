"""Moving targets, ball capture and expedition progress for Dinosaur Island."""
import math


class Island:
    summon_hits = 2

    @property
    def awake(self):
        return self.tags >= self.summon_hits

    def __init__(self):
        self.feeds = self.tags = self.rides = 0
        self.final = self.eruption = self.cave_ready = 0
        self.jackpot = 50000
        self.side = 1
        self.mouth = dict(x=292, y=455, out=(0,1050))
        self.open = False
        self.summoned_at = 0
        self.runners = []
        self.chew = 0
        self.reset_pending = False

    def update(self,g,dt):
        t = g.time
        if self.final and g.state == "play":
            self.final = max(0,self.final-dt)
            if not self.final:
                self.feeds = self.tags = self.rides = 0
                self.reset_pending = True
                g.loop += 1
                g.say(["YOU SURVIVED","NEXT ISLAND"],2,urgent=True)
        if self.reset_pending and not any(b.state=="play" and abs(b.y-582)<32 for b in g.balls):
            for panel in g.table.drops:
                panel.active = True
            g.table.cave_gate.active = True
            self.reset_pending = False
        self.chew = max((b.hold for b in g.balls if b.state=="swallowed"),default=0)
        # Lunges bring the mouth closer to the flippers during Extinction.
        reach = max(0,math.sin(t*3)) if self.final else 0
        self.mouth["x"] = 292 + 36*math.sin(1.55*t) + (9*math.sin(32*t) if self.chew else 0)
        self.mouth["y"] = 455 + 95*reach
        self.open = self.awake and not self.chew and (self.final>0 or (t-self.summoned_at)%4 < 3.25)
        self.runners = []
        for i,(y,rate) in enumerate(((674,119),(365,-103))):
            span = 264 if i==0 else 360
            phase = (t*rate + i*212) % (2*span)
            x = 292-span/2+min(phase,2*span-phase)
            self.runners.append((x,y,rate if phase<span else -rate))
        if (self.final or t<self.eruption) and int(t*8)!=int((t-dt)*8):
            g.spark(430,251,(255,97,28),9,470)
            if self.final:
                g.spark(292,798,(255,186,47),6,330)

    def release(self,g,b):
        b.state = "play"
        b.x,b.y = self.mouth["x"],self.mouth["y"]+36
        self.side *= -1
        b.vy = 1280 if self.final else 960
        b.vx = (292+self.side*63-b.x)*b.vy/(990-b.y)
        b.safe_until = g.time+.48
        b.trail.clear()
        g.spark(b.x,b.y,(186,255,104),12)
        g.sfx("pitch")

    def move(self,g,b,dt):
        if b.state=="swallowed":
            b.hold -= dt
            b.x,b.y = self.mouth["x"],self.mouth["y"]
            if b.hold<=0:
                # Only a swallowed ball ends a visit. The two extra
                # multiball serves also call release() and must not reset hits.
                self.release(g,b)
                self.tags = 0
                self.open = False
                self.chew = 0

    def check_final(self,g):
        if self.final or self.feeds<3 or not self.rides:
            return False
        self.final = 45
        self.jackpot = 100000
        g.start_multiball(self.mouth)
        g.say(["EXTINCTION","45 SECONDS"],2.4,urgent=True)
        g.sfx("lava")
        g.shake = 1
        return True

    def swallow(self,g,b):
        b.state = "swallowed"
        b.hold = self.chew = .8 if self.final else 1.12
        b.vx = b.vy = 0
        self.open = False
        g.sfx("roar")
        g.shake = .65
        if self.final or g.multiball:
            g.add(self.jackpot,b.x,b.y)
            g.say(["JACKPOT",f"{self.jackpot:,}"],1.4,urgent=True)
            self.jackpot += 25000
            g.sfx("jackpot")
            return
        self.feeds += 1
        g.add(10000,b.x,b.y)
        if self.feeds%3==0:
            if not self.check_final(g):
                self.jackpot = 50000
                g.start_multiball(self.mouth)
                g.say(["FEED FRENZY","MULTIBALL"],2,urgent=True)
        else:
            g.say(["CHOMP!",f"FEED {self.feeds%3}/3"],1.2,urgent=True)

    def summit(self,g,b):
        b.state = "play"
        b.vx,b.vy = -620,770
        if g.tilted:
            return
        self.rides += 1
        self.eruption = g.time+2
        g.add(75000 if self.final else 25000,b.x,b.y)
        g.sfx("lava")
        g.shake = .75
        g.say(["VOLCANO","ERUPTION"],1.5,urgent=True)
        self.check_final(g)

    def sensors(self,g,b):
        x,y = b.x,b.y
        if not g.table.cave_gate.active and 544<=y<=554 and b.vy < -300:
            if abs(x-446)<49:
                b.state = "ramp"
                b.distance = b.section = 0
                b.ramp_speed = 850
                b.trail.clear()
                g.sfx("launch")
                return
            if abs(x-134)<47 and g.time>=self.cave_ready:
                self.cave_ready = g.time+18
                g.save_left = max(g.save_left,10)
                g.add(5000,x,y)
                g.say(["FOSSIL CAVE","10S SAVE"],1.5,urgent=True)
                g.sfx("saved")
                b.vx,b.vy = 325,810
                return
        if getattr(b,"safe_until",0)>g.time:
            return
        dx,dy = x-self.mouth["x"],y-self.mouth["y"]
        if self.awake and abs(dx)<47 and abs(dy)<24 and (b.vy < -120 or self.final):
            if self.open:
                self.swallow(g,b)
            elif b.vy<0:
                b.vy = max(700,-b.vy*.72)
                b.safe_until = g.time+.18
                g.sfx("post")
            return
        # Resolve against each moving body in its own reference frame.
        for cx,cy,speed in self.runners:
            dx,dy = x-cx,y-cy
            if dx*dx+dy*dy>=34**2:
                continue
            dist = math.hypot(dx,dy) or 1
            nx,ny = dx/dist,dy/dist
            impact = -((b.vx-speed)*nx+b.vy*ny)
            if impact<=0:
                continue
            b.x,b.y = cx+nx*35,cy+ny*35
            b.vx += 1.65*impact*nx
            b.vy += 1.65*impact*ny
            if impact>140 and g.time>=getattr(b,"tag_ready",0):
                b.tag_ready = g.time+.3
                self.tags += 1
                g.add(30000 if self.final else 5000,x,y)
                g.spark(x,y,(255,221,91),15)
                g.sfx("bumper")
                if self.tags == self.summon_hits:
                    self.summoned_at = g.time
                    self.open = True
                    g.shake = .8
                    g.spark(self.mouth["x"],self.mouth["y"],(174,235,74),32)
                    g.sfx("roar")
                    g.say(["REX AWAKENS","FEED REX!"],2,urgent=True)
                else:
                    g.say(["STAMPEDE",f"{self.tags} TAGGED"],1)
                self.check_final(g)
            return

    def rows(self,g):
        down = sum(not p.active for p in g.table.drops)
        # The first feed proves Stampede was completed this round.
        stampede = self.summon_hits if self.feeds else self.tags
        goals = [("STAMPEDE",stampede,self.summon_hits),("FEEDING FRENZY",self.feeds,3),
                 ("ELECTRIC FENCE",down,3),("VOLCANO RAMP",self.rides,1)]
        rows = [(name,"done" if n>=goal else "next",f"{min(n,goal)}/{goal}") for name,n,goal in goals]
        if not self.awake and not self.feeds:
            rows[1] = ("FEEDING FRENZY","todo","LOCKED")
        rows.append(("EXTINCTION","active" if self.final else "todo",
                     f"{math.ceil(self.final)}s" if self.final else "LOCKED"))
        return rows

    def objective(self,g):
        if not self.awake and (self.feeds<3 or self.final or g.multiball):
            return "HIT RUNNING DINOS TO WAKE REX",self.tags/self.summon_hits
        if self.final:
            return f"EXTINCTION  {math.ceil(self.final)}s  FEED REX",self.final/45
        if g.multiball:
            return "SHOOT OPEN JAWS FOR JACKPOT",None
        if self.feeds<3:
            return "FEED REX TO START MULTIBALL",self.feeds/3
        if g.table.cave_gate.active:
            return "DROP THE RIGHT FENCE",None
        if not self.rides:
            return "CLIMB THE RIGHT VOLCANO RAMP",None
        return "EXTINCTION READY",1
