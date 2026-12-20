"""The living planet encounter. All coordinates and effects are in world space."""
import math
from operations import near

ORGANS = ("LUNGS","BRAIN","STOMACH","BROOD SAC","ADRENAL")
TINT = {"LUNGS":(155,246,142),"BRAIN":(214,148,255),"STOMACH":(248,194,71),
        "BROOD SAC":(255,158,202),"ADRENAL":(255,119,66),"HEART":(255,74,107)}


class Hive:
    kind = "hive"

    def __init__(self,g):
        self.g = g
        self.rank = g.hive_wins+1
        self.pulse = self.dead_time = 0
        self.done = False
        self.phase = "organs"
        self.timer = self.volley = self.shock = self.lash = 0
        self.pools,self.rings,self.tendrils = [],[],[]
        self.scars = []
        self.heart = None
        self.organs = {}
        self.frenzy = False
        self.time_left = 90.
        # Spread organs away from other objectives, the landing pad and each other.
        for name in ("HEART",*g.rng.sample(ORGANS,min(5,2+self.rank))):
            def clearance(pt):
                return min(math.dist(pt,(a,b))-r*.55 for a,b,r in g.exclude)
            pts = [(g.rng.uniform(190,g.W-190),g.rng.uniform(190,g.H-190)) for _ in range(100)]
            x,y = max(pts,key=clearance)
            g.exclude.append((x,y,275 if name=="HEART" else 130))
            if name=="HEART":
                self.x,self.y=x,y
            else:
                e = self.part(name,x,y)
                self.organs[name] = e
                g.make_pack(x,y,3+self.rank,290,spread=135)

    def part(self,name,x,y):
        g = self.g
        scale = (.85,1.,1.2)[g.diff]*(1+.35*(self.rank-1))
        e = g.add_enemy("heart" if name=="HEART" else "organ",x,y,None,scale/g.hpm)
        e.organ = name
        e.boss_attack = True
        return e

    def usable(self):
        return False

    def active(self,name):
        return name in self.organs and not self.organs[name].dead

    def points(self):
        if self.phase=="organs":
            return [(e.x,e.y) for e in self.organs.values() if not e.dead]
        return [] if self.done or self.phase=="sealed" else [(self.x,self.y)]

    def status(self):
        if self.done:
            return "DEAD"
        if self.phase=="heart":
            return f"R{self.rank} {math.ceil(max(0,self.heart.hp)*100/self.heart.mhp)}%"
        if self.phase=="organs":
            return f"{len(self.points())} ORGANS"
        return self.phase.upper()

    def hint(self):
        return {"organs":"DESTROY THE MARKED ORGANS","sealed":"CLEAR OTHER TASKS TO UNSEAL HEART",
                "rising":"FOLLOW THE VEINS TO THE HEART","heart":"SHOOT THE HEART AND DODGE THE RINGS",
                "dying":"EVACUATE THE DYING HIVE"}[self.phase]

    def pulse_time(self):
        return self.pulse

    def hazard(self,kind,point,delay):
        x,y = point
        self.pools.append([kind,x,y,delay])
        self.g.snd("alert",x,y,.65)

    def hazards(self,dt):
        g = self.g
        for pool in self.pools[:]:
            kind,x,y,left = pool
            pool[3] -= dt
            if pool[3]>0:
                continue
            if left>0:
                g.snd("impact",x,y)
                if kind=="collapse":
                    self.scars.append((x,y))
            duration = {"gas":3.4,"acid":5,"collapse":.38}[kind]
            if pool[3]<-duration:
                self.pools.remove(pool)
                continue
            for p in g.alive_players():
                if not p.hack and near(p,(x,y),65 if kind=="gas" else 48):
                    g.hurt_player(p,{"gas":5,"acid":7,"collapse":21}[kind],hazard=True)

    def defenses(self,dt):
        g = self.g
        self.frenzy = self.active("ADRENAL") and g.t%14>=10
        for name,e in self.organs.items():
            if e.dead:
                continue
            e.cd -= dt
            if e.cd>0:
                continue
            p,d = g.nearest(e.x,e.y)
            if not p:
                continue
            if name=="LUNGS":
                for q in g.alive_players():
                    if not q.hack:
                        self.hazard("gas",(q.x,q.y),1.65)
                e.cd = 16
            elif name=="STOMACH" and d<520:
                self.hazard("acid",(p.x,p.y),1.2)
                e.cd = 4
            elif name=="BRAIN":
                g.spawn_wave(p.x,p.y,2+self.rank,315,405)
                e.cd = 18
            elif name=="BROOD SAC" and d<650 and len(g.enemies)<120:
                g.spawn_wave(e.x,e.y,3,55,90)
                e.cd = 7
            else:
                e.cd = 1

    def update(self,dt):
        g = self.g
        self.timer -= dt
        rate = 1.65 if self.phase in ("heart","rising") else 1
        if self.done:
            rate = .8/(1+.3*self.dead_time)
        before = self.pulse
        self.pulse += dt*rate
        if int(before/1.48)!=int(self.pulse/1.48):
            g.sfx("heartbeat",.58 if self.phase=="heart" else .25/(1+self.dead_time))
        self.hazards(dt)
        if self.done:
            if g.ex_state=="countdown":
                self.time_left = g.ex_t+33
            elif g.ex_state=="landing":
                self.time_left = 33-g.ex_clock
            else:
                self.time_left = max(0,30-g.ex_clock)
            self.dead_time = 90-self.time_left
            if self.timer<=0 and g.ex_state=="countdown":
                for p in g.alive_players():
                    if not near(p,g.ex,165):
                        self.hazard("collapse",(p.x,p.y),1.6)
                self.timer = 4.5
            return
        if self.phase=="organs":
            self.defenses(dt)
            if not self.points():
                self.phase = "sealed"
                self.pools.clear()
                if any(not o.done for o in g.objs if o is not self):
                    g.banner("CLEAR TASKS TO UNSEAL HEART",3)
        if self.phase=="sealed" and all(o.done or o is self for o in g.objs):
            self.phase,self.timer = "rising",2
            g.shake = [.75,.75]
            g.banner("PLANETARY HEART EXPOSED!",3)
            g.sfx("alarm",1)
        elif self.phase=="rising" and self.timer<=0:
            self.heart = self.part("HEART",self.x,self.y)
            self.phase = "heart"
            self.volley,self.shock,self.lash = 1,2,3
        elif self.phase=="heart":
            if self.heart.dead:
                self.phase,self.done = "dying",True
                self.rings.clear()
                self.tendrils.clear()
                self.timer = 3
                g.hive_wins += 1
                g.objective_done(self)
                g.ex_state,g.ex_t,g.ex_wave = "countdown",57.,3.
                g.banner("PLANETARY ORGAN FAILURE! EVACUATE - 90s",4)
                g.sfx("boom",1)
                g.shake = [.8,.8]
                return
            self.attack(dt)

    def attack(self,dt):
        from game import Bullet
        g = self.g
        p,d = g.nearest(self.x,self.y)
        if p and d<570:
            speed = 1+.1*min(7,self.rank-1)+(.28 if self.heart.hp<self.heart.mhp*.5 else 0)
            self.shock -= dt*speed
            self.volley -= dt*speed
            self.lash -= dt*speed
            if self.volley<=0:
                self.volley = 2.55
                a = math.atan2(p.y-self.y,p.x-self.x)
                for j in range(-3,4):
                    angle = a+j*.26
                    g.bullets.append(Bullet(self.x,self.y,198*math.cos(angle),198*math.sin(angle),
                                           12,2.8,True,0,0,(255,37,79),-1,"boss_acid",5))
                g.snd("spit",self.x,self.y)
            if self.shock<=0:
                self.shock = 4.8
                self.rings.append([32,math.atan2(p.y-self.y,p.x-self.x)+.55,set()])
                g.snd("impact",self.x,self.y)
            if self.lash<=0:
                self.lash = 3.4
                for q in g.alive_players():
                    if near(q,(self.x,self.y),430):
                        self.tendrils.append([q.x,q.y,1.05])
        for ring in self.rings[:]:
            ring[0] += dt*112
            if ring[0]>430:
                self.rings.remove(ring)
                continue
            for q in g.alive_players():
                dx,dy = q.x-self.x,q.y-self.y
                angle = math.remainder(math.atan2(dy,dx)-ring[1],math.pi)
                if abs(math.hypot(dx,dy)-ring[0])<11 and abs(angle)>.33 and q.i not in ring[2]:
                    ring[2].add(q.i)
                    g.hurt_player(q,14,boss_attack=True)
        for strike in self.tendrils[:]:
            x,y,left = strike
            strike[2] -= dt
            if left>0>=strike[2]:
                for q in g.alive_players():
                    if near(q,(x,y),43):
                        g.hurt_player(q,23,boss_attack=True)
                g.snd("bite",x,y)
            if strike[2]<-.32:
                self.tendrils.remove(strike)
