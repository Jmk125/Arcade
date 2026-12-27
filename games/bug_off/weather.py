"""Per-planet weather. Only the mission clock advances this simulation."""
import math
import random
from ecology import ARC_RADIUS

# Event label, recommended equipment, and safety instructions.
FORECAST = {
    "wind": ("WINDSTORM", "anchors", "MOVE AGAINST THE WIND"),
    "snow": ("BLIZZARD", "visor", "LOW VISIBILITY + GUSTS"),
    "sand": ("SANDSTORM", "visor", "LOW VISIBILITY + GUSTS"),
    "fog": ("SPORE FOG", "visor", "LOW VISIBILITY"),
    "meteor": ("METEOR SHOWER", "plating", "LEAVE THE IMPACT RINGS"),
    "surge": ("POWER SURGE", "speed", "DODGE THE LIT LANES"),
    "flood": ("HIGH TIDE", "fins", "USE THE BRIDGES"),
}
WARNING = 5.0
IMPACT_TIME = 1.65
RADIUS = 52


class Weather:
    def __init__(self,theme,seed):
        self.kind = theme.get("weather")
        self.rng = random.Random(seed ^ 0xA51D)
        self.phase = "clear"
        self.left = self.rng.uniform(22,40)
        self.duration = 0
        self.direction = (0,0)
        self.meteors = []
        self.next_rock = 0
        self.lanes = []
        self.next_arc = 0

    @property
    def intensity(self):
        if self.phase!="active":
            return 0
        return max(0,min(1,self.left,self.duration-self.left))

    def update(self,g,dt):
        if not self.kind:
            return
        if g.ex_state in ("landing","open","liftoff","done"):
            self.phase = "clear"
            self.meteors.clear()
            self.lanes.clear()
            return
        self.left -= dt
        if self.left<=0:
            if self.phase=="clear":
                self.phase = "warning"
                self.left = WARNING
                angle = self.rng.randrange(8)*math.pi/4
                self.direction = math.cos(angle),math.sin(angle)
                g.sfx("weather",1)
            elif self.phase=="warning":
                self.phase = "active"
                self.duration = self.left = self.rng.uniform(20,30)
                self.next_rock = 0
                self.next_arc = 0
                g.sfx("impact" if self.kind=="meteor" else "gust",.75)
            else:
                self.phase = "clear"
                # Events come as often as before: the longer storm comes out of the calm.
                self.left = self.rng.uniform(38,68)-self.duration/2
                self.meteors.clear()
                self.lanes.clear()
        if self.phase=="active" and self.kind=="meteor":
            self.shower(g,dt)
        if self.phase=="active" and self.kind=="surge":
            self.surge(g,dt)

    def surge(self,g,dt):
        self.next_arc -= dt
        if self.next_arc<=0 and self.left>1.6:
            self.next_arc = 2.45
            vertical = self.rng.choice((True,False))
            for p in g.alive_players():
                if p.hack or p.pod:
                    continue
                pos = p.x if vertical else p.y
                if not any(abs(pos-lane[1])<90 for lane in self.lanes):
                    self.lanes.append([vertical,pos,1.25])
        for lane in self.lanes:
            vertical,pos,left = lane
            lane[2] -= dt
            if left>0 and lane[2]<=0:
                g.sfx("sh_laser",.7)
                for p in g.alive_players():
                    if not p.hack and abs((p.x if vertical else p.y)-pos)<=ARC_RADIUS:
                        g.hurt_player(p,20,hazard=True)
        self.lanes = [lane for lane in self.lanes if lane[2]>-.24]

    def drift(self,p):
        if self.kind not in ("wind","snow","sand") or p.hack or p.pod>0:
            return 0,0
        gust = .76+.24*math.sin(self.left*3)
        speed = {"wind":105,"snow":60,"sand":72}[self.kind]*self.intensity*gust
        speed *= .35**p.n("anchors")
        return self.direction[0]*speed,self.direction[1]*speed

    def shower(self,g,dt):
        self.next_rock -= dt
        if self.next_rock<=0 and self.left>IMPACT_TIME+.1:
            self.next_rock = self.rng.uniform(1.30,2.1)
            for p in g.alive_players():
                if p.pod>0 or p.hack:
                    continue
                # Aim at a fixed patch of ground, never chase a player after marking it.
                angle = self.rng.uniform(0,math.tau)
                radius = self.rng.uniform(0,100)
                x = max(20,min(g.W-20,p.x+radius*math.cos(angle)))
                y = max(20,min(g.H-20,p.y+radius*math.sin(angle)))
                if any(math.hypot(x-a,y-b)<RADIUS*1.5 for a,b,_ in self.meteors):
                    continue
                if any(q.hack and math.hypot(q.x-x,q.y-y)<RADIUS+10 for q in g.players):
                    continue
                self.meteors.append([x,y,IMPACT_TIME])
        pending = []
        for x,y,left in self.meteors:
            left -= dt
            if left>0:
                pending.append([x,y,left])
                continue
            g.snd("impact",x,y)
            g.booms.append([x,y,RADIUS,0])
            for q in g.alive_players():
                if q.hack or q.pod>0:
                    continue
                dist = math.hypot(q.x-x,q.y-y)
                if dist<200:
                    g.shake[q.i] = max(g.shake[q.i],.16)
                if dist<RADIUS:
                    g.hurt_player(q,24*(.5**q.n("plating")),hazard=True)
            for _ in range(14):
                a = self.rng.uniform(0,math.tau)
                speed = self.rng.uniform(48,205)
                g.parts.append([x,y,speed*math.cos(a),speed*math.sin(a),.45,.45,
                                self.rng.choice(((255,100,24),(255,215,77))),3])
        self.meteors = pending

    def dodge(self,p,mx,my):
        for x,y,_ in sorted(self.meteors,key=lambda m:m[2]):
            d = math.hypot(p.x-x,p.y-y)
            if d<RADIUS+24:
                if d<1:
                    return 1,0
                return (p.x-x)/d,(p.y-y)/d
        return mx,my
