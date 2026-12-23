"""Rotating field objectives. All sites live in the mission's reserved clearing."""
import math
import biosphere

# Map label, instructions and beacon color.
MISSIONS = {
    "rover": ("ROVER","ESCORT AND PROTECT THE ROVER",(255,184,69)),
    "pipeline": ("PIPELINE","RECONNECT THREE BROKEN PIPES",(89,221,254)),
    "eggs": ("EGGS","BREAK THE EGGS OR KILL THEIR HATCHLINGS",(217,255,93)),
    "recorder": ("BLACK BOX","TAKE THE BLACK BOX TO EXTRACTION",(255,131,61)),
    "artillery": ("CANNON","LOAD TWO SHELLS THEN FIRE ON GREEN",(255,188,72)),
    "breach": ("BREACHES","SEAL THE THREE BUG TUNNELS",(244,124,84)),
    "scientists": ("SCIENCE","LEAD THREE SCIENTISTS TO THE PAD",(118,246,223)),
    "bridge": ("BRIDGE","COLLECT THREE BEAMS AND BUILD A BRIDGE",(246,195,101)),
    "drill": ("DRILL","PROTECT THE ORE DRILL",(120,200,254)),
    "specimen": ("CAPTURE","WEAKEN THE BUG THEN HOLD ACTION TO TRAP IT",(158,255,127)),
    "dishes": ("DISHES","POINT BOTH DISHES AT THE RECEIVER",(210,159,255)),
    "reactor": ("REACTOR","ACTIVATE GENERATORS IN NUMBER ORDER",(122,248,208)),
    "roots": ("ROOTS","SHOOT THE ROOTS TO KILL THE GIANT PLANT",(245,106,168)),
    "district": ("GRID","RESTORE POWER TO THREE DISTRICTS",(78,222,255)),
    "pumps": ("PUMPS","START THREE PUMPS BEFORE THE BASIN FLOODS",(81,244,246)),
    "charges": ("CHARGES","PLANT THREE CHARGES TO REDIRECT THE SHARD",(248,187,58)),
    "temple": ("TEMPLE","EXCAVATE THREE RUINS THEN CLAIM THE RELIC",(255,216,98)),
    "heaters": ("HEATERS","RESTART THE HEATERS TO THAW THE CREW",(139,222,255)),
    "vents": ("VENTS","SEAL THE ERUPTING VENTS",(255,99,48)),
}
LOCAL = dict(zip(("OVERGROWTH","NEON CITY","OCEANIC","THE SHARD","SUNDRIFT","FROSTBITE","CALDERA"),
                 ("roots","district","pumps","charges","temple","heaters","vents")))
GENERAL = tuple(k for k in MISSIONS if k not in LOCAL.values())
STATIONS = {"pipeline":"FIX PIPE","breach":"SEAL BREACH","district":"POWER DISTRICT",
            "pumps":"START PUMP","charges":"ARM CHARGE","temple":"DIG","heaters":"START HEATER",
            "vents":"CAP VENT","bridge":"TAKE BEAM","artillery":"LOAD SHELL"}
STATIC = ("egg","root")


def near(p,point,r):
    return math.hypot(point[0]-p.x,point[1]-p.y)<=r


class Operation:
    use_r = 52
    freeze = False

    def __init__(self,g,x,y,kind):
        self.g,self.kind,self.x,self.y = g,kind,x,y
        self.done = self.active = False
        self.sites = [(x-145,y+60),(x,y-125),(x+145,y+60)]
        self.fixed = set()
        self.timer = self.wave = self.elapsed = 0.
        self.progress = [0.]*4
        self.parts = []
        self.carrier = None
        self.hp = 100.
        self.start = (x,y)
        self.phase = "waiting"
        if kind in ("eggs","roots"):
            for pos in self.sites:
                self.parts.append(g.add_enemy("egg" if kind=="eggs" else "root",*pos,None))
            self.timer = 20.
        elif kind=="specimen":
            e = g.add_enemy("brute",x,y,None)
            e.specimen = True
            self.parts = [e]
        elif kind=="dishes":
            self.sites = [(x-130,y),(x+130,y)]
            self.angles = [g.rng.choice([1,2,3]),g.rng.choice([0,1,3])]
        elif kind=="reactor":
            g.rng.shuffle(self.sites)
        elif kind=="scientists":
            self.guides = [None]*3
        elif kind=="artillery":
            self.sites = [(x-106,y+50),(x+106,y+50)]
        elif kind=="rover":
            self.path=None
            self.index=0
        elif kind=="bridge":
            self.sites=[(x-226,y+168),(x-252,y-118),(x-155,y-259)]
        if kind not in ("eggs","specimen","rover","drill"):
            g.make_pack(x,y,min(7,2+g.level//2),320,spread=140)

    def plan_route(self):
        import campaign
        self.path=campaign.route(self.g,self.start) or [self.start]

    def finish(self):
        finales={"bridge":("BUILDING BRIDGE",8),"artillery":("INCOMING STRIKE",3),
                 "pipeline":("PRESSURIZING",8),"breach":("CLEAR THE BREACH",5),
                 "reactor":("DEFEND REACTOR",10),"dishes":("UPLINK",6),
                 "specimen":("CONTAINMENT",6),"scientists":("SHUTTLE AWAY",4),
                 "recorder":("DECRYPTING",5),"district":("RESTORING POWER",6),
                 "temple":("OPENING VAULT",5),"vents":("PURGING VENTS",5)}
        if self.kind in finales and self.phase!="finale" and not self.done:
            title,self.timer=finales[self.kind]
            self.phase="finale"
            self.duration=self.timer
            self.anchor={"bridge":(self.x-145,self.y),"recorder":self.g.ex,
                         "scientists":self.g.ex}.get(self.kind,(self.x,self.y))
            self.g.banner(title,2)
            if self.timer>=6:self.g.spawn_wave(*self.anchor,5,210,295)
            return
        if not self.done:
            if self.g.secrets.finish(self):return
            self.done = True
            self.g.objective_done(self)

    def drop(self):
        if self.carrier:
            self.x,self.y = self.carrier.x,self.carrier.y
            self.carrier.carry = self.carrier = None

    def remaining(self):
        return [i for i in range(len(self.sites)) if i not in self.fixed]

    def points(self):
        if self.done:
            return []
        if self.phase=="finale":return [self.anchor]
        if self.kind=="bridge" and not self.remaining():return [(self.x-145,self.y)]
        if self.parts:
            return [(e.x,e.y) for e in self.parts if not e.dead]
        if self.kind=="scientists":
            idle = [self.sites[i] for i in self.remaining() if not self.guides[i]]
            return idle or [self.g.ex]
        if self.kind=="recorder" and self.carrier:
            return [self.g.ex]
        if self.kind in ("rover","drill","recorder") or not self.remaining():
            return [(self.x,self.y)]
        if self.kind=="reactor":
            return [self.sites[len(self.fixed)]]
        return [self.sites[i] for i in self.remaining()]

    def status(self):
        if self.done:
            return "DONE"
        k = self.kind
        if self.phase=="finale":return f"{math.ceil(self.timer)}s"
        if k in ("rover","drill"):
            return f"{int(self.hp)} HP" if self.active else "START"
        if k=="specimen":
            return "TRAP!" if self.weakened() else "WEAKEN"
        if k=="recorder":
            return "TO PAD" if self.carrier else "RECOVER"
        if k in ("eggs","roots"):
            return f"{len(self.points())} LEFT"
        if k in ("reactor","pumps") and self.timer:
            return f"{len(self.fixed)}/3 {math.ceil(self.timer)}s"
        if k=="scientists" and all(self.guides[i] for i in self.remaining()):
            return "TO PAD"
        if not self.remaining():
            return {"bridge":"BUILD","artillery":"AIM","temple":"RELIC"}.get(k,"ARMED")
        return f"{len(self.fixed)}/{len(self.sites)}"

    def weakened(self):
        return self.parts[0].hp<=self.parts[0].mhp*.3

    def targets(self):
        if self.done or self.kind in ("eggs","roots") or self.phase in ("fuse","finale"):
            return []
        if self.kind=="specimen":
            return self.points() if self.weakened() else []
        if self.kind=="recorder" and self.carrier:
            return []
        if self.kind in ("drill","rover") and self.active:
            return []
        if self.kind=="scientists":
            return [self.sites[i] for i in self.remaining() if not self.guides[i]]
        if self.kind=="reactor":
            return [self.sites[i] for i in self.remaining()]
        return self.points()

    def usable(self):
        return bool(self.targets())

    def prompt(self):
        if not self.remaining():
            return {"artillery":"ACTION WHEN AIM IS GREEN","bridge":"HOLD ACTION TO BUILD",
                    "temple":"ACTION TO TAKE RELIC"}.get(self.kind,"STAND CLEAR")
        return {"rover":"ACTION TO START ROVER","drill":"ACTION TO START DRILL",
                "recorder":"ACTION TO TAKE BLACK BOX","scientists":"ACTION TO RECRUIT",
                "specimen":"HOLD ACTION TO TRAP","dishes":"ACTION TO ROTATE DISH",
                "reactor":f"ACTION ON GENERATOR {len(self.fixed)+1}"}.get(
                    self.kind,"HOLD ACTION: "+STATIONS.get(self.kind,""))

    def aimed(self):
        return abs(math.sin(self.elapsed*2.4))<.32

    def interact(self,p,held,pressed,dt):
        if p.cpu or not (held or pressed):
            return
        sites = self.targets()
        if not sites:
            return
        pt = min(sites,key=lambda xy:math.dist(xy,(p.x,p.y)))
        if not near(p,pt,self.use_r):
            return
        g,k = self.g,self.kind
        i = self.sites.index(pt) if pt in self.sites else 3
        if k in ("drill","rover","reactor","dishes","recorder","scientists") or (
                i==3 and k in ("artillery","temple")):
            if not pressed:
                return
        else:
            if not held:
                return
            self.progress[i] += dt/(1.8 if k in ("breach","bridge") else 1.15)
            if self.progress[i]<1:
                return
        g.sfx("beep",.8)
        if k in ("rover","drill"):
            self.active = True
            self.wave = 0.
            if k=="rover" and self.path is None:self.plan_route()
            g.banner("PROTECT THE "+k.upper()+"!",1.6)
            return
        if k=="recorder":
            if p.carry:
                g.banner("DELIVER CARGO FIRST")
                return
            p.carry,self.carrier = self,p
            g.banner("BLACK BOX - RETURN TO THE PAD")
            return
        if k=="scientists":
            self.guides[i] = p
            g.popup("FOLLOWING",*pt)
            return
        if k=="specimen":
            self.x,self.y=pt
            self.parts[0].dead = True
            self.finish()
            return
        if i==3:
            if k=="artillery":
                if not self.aimed():
                    g.popup("MISSED - TRY AGAIN",self.x,self.y)
                    return
                self.gunner=p.i
            self.finish()
            return
        if k=="dishes":
            self.angles[i] = (self.angles[i]+1)%4
            if self.angles[i]!=2*i:
                return
        if k=="reactor" and i!=len(self.fixed):
            self.fixed.clear()
            self.timer = 0
            g.banner("WRONG ORDER - START AT 1",1.5)
            return
        if k in ("pumps","reactor") and not self.fixed:
            self.timer = 24 if k=="pumps" else 18
            if k=="pumps":
                g.weather.phase,g.weather.left = "clear",self.timer+1
        self.fixed.add(i)
        if not self.remaining():
            if k=="charges":
                self.phase,self.timer = "fuse",3.
                g.banner("CHARGES ARMED - STAND CLEAR",2)
            elif k in ("artillery","bridge","temple"):
                g.banner({"artillery":"FIRE THE CANNON","bridge":"BUILD AT THE CROSSING",
                          "temple":"RECOVER THE RELIC"}[k],1.8)
            else:
                if k=="pumps":
                    g.weather.phase,g.weather.left = "clear",65
                self.finish()

    def protect(self,dt):
        if not self.active:
            return
        g = self.g
        close = any(near(p,(self.x,self.y),150) for p in g.alive_players())
        if self.kind=="drill" or close:
            self.elapsed += dt
        if self.kind=="rover":
            if close:
                travel=dt*92
                while travel>0 and self.index<len(self.path):
                    x,y=self.path[self.index]
                    d=math.hypot(x-self.x,y-self.y)
                    if d>travel:
                        self.x+=(x-self.x)*travel/d
                        self.y+=(y-self.y)*travel/d
                        break
                    self.x,self.y=x,y
                    self.index+=1
                    travel-=d
                    if self.index in (len(self.path)//3,2*len(self.path)//3):
                        self.active=False
                        g.spawn_wave(x,y,4,160,230)
                        g.banner("AMBUSH - RESTART ROVER")
                        return
        self.wave -= dt
        if self.wave<=0:
            self.wave = 4.2
            g.spawn_wave(self.x,self.y,3,200,285)
        for e in g.enemies:
            if e.kind in ("crawler","brute","spitter",*biosphere.SPEC) and not e.dead and not e.frozen and near(e,(self.x,self.y),e.r+25):
                self.hp -= 10*dt
        if self.hp<=0:
            self.hp,self.elapsed,self.active = 100,0,False
            g.banner("OFFLINE - RESTART "+self.kind.upper())
        elif self.kind=="drill" and self.elapsed>=28 or self.kind=="rover" and self.index>=len(self.path):
            self.finish()
        elif self.kind=="drill" and self.elapsed>=14 and self.phase=="waiting":
            self.phase="deep"
            self.active=False
            g.banner("HARD ROCK - RESTART DRILL")

    def update(self,dt):
        if self.done:
            return
        g,k = self.g,self.kind
        if self.phase=="finale":
            if self.duration<6 or any(near(p,self.anchor,185) for p in g.alive_players()):
                self.timer-=dt
            if self.timer<=0:
                if k=="artillery":g.explode(self.x,self.y-180,162,280,True,pi=self.gunner,safe=True)
                if k=="breach":
                    for pt in self.sites:g.explode(*pt,105,220,safe=True)
                self.finish()
            return
        self.wave -= dt if k not in ("drill","rover") else 0
        if k in ("drill","rover"):
            self.protect(dt)
        elif k in ("roots","eggs"):
            if not self.points():
                self.finish()
                return
            if any(near(p,self.start,350) for p in g.alive_players()):
                self.active = True
            if self.active and (k=="eggs" or any(near(p,self.start,420) for p in g.alive_players())):
                self.timer -= dt
                if k=="eggs" and self.timer<=0 and self.phase!="hatched":
                    babies = []
                    for egg in self.parts:
                        if not egg.dead:
                            egg.dead = True
                            for offset in (-16,16):
                                babies.append(g.add_enemy("crawler",egg.x+offset,egg.y,None))
                                babies[-1].hatchling = True
                    self.parts,self.phase = babies,"hatched"
                    g.banner("HATCHED! HUNT THE BROOD")
                elif k=="roots" and self.wave<=0:
                    self.wave = 4
                    g.spawn_wave(self.x,self.y,2,62,110)
        elif k=="recorder" and self.carrier:
            if near(self.carrier,g.ex,90):
                self.drop()
                self.finish()
        elif k=="scientists":
            for i in self.remaining():
                p = self.guides[i]
                if p is None:
                    continue
                x,y = self.sites[i]
                if not p.alive:
                    self.guides[i] = None
                    continue
                if near(p,g.ex,88) and math.dist((x,y),g.ex)<140:
                    self.fixed.add(i)
                else:
                    distance = math.hypot(p.x-x,p.y-y)
                    step = max(0,min(distance-23-10*i,200*dt))/max(1,distance)
                    self.sites[i] = x+(p.x-x)*step,y+(p.y-y)*step
            if not self.remaining():
                self.finish()
        elif k in ("pumps","reactor") and self.fixed:
            self.timer -= dt
            if self.timer<=0:
                self.timer = 0
                self.fixed.clear()
                self.progress = [0.]*4
                if k=="pumps":
                    g.weather.phase,g.weather.left = "warning",5
                    g.sfx("weather",1)
                g.banner("TIME OUT - RESTART "+k.upper())
        elif self.phase=="fuse":
            self.timer -= dt
            if self.timer<=0:
                for x,y in self.sites:
                    g.explode(x,y,60,70,True,True)
                self.finish()
        elif k in ("vents","breach") and self.wave<=0:
            self.wave = 5
            for i in self.remaining():
                x,y = self.sites[i]
                if any(near(p,(x,y),330) for p in g.alive_players()):
                    if k=="breach":
                        g.spawn_wave(x,y,1,16,45)
                    else:
                        g.explode(x,y,53,22,False,True)
        elif k=="artillery":
            self.elapsed += dt
