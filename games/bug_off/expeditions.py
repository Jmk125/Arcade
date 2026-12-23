"""Multi-stage expeditions. All interactions use the ordinary Action button."""
import math
from operations import Operation,near
from campaign import MISSIONS


class Expedition(Operation):
    def __init__(self,g,x,y,kind):
        super().__init__(g,x,y,kind)
        self.monument=self.start
        self.step=0
        self.task="survey"
        self.charge=0
        self.followers=[]
        self.guiding=None
        self.reticle=None
        self.clock=0
        self.pulse=0
        self.parts=[]
        self.sites=[(x-246,y+110),(x,y-246),(x+246,y+110)]
        if kind=="bones":
            self.sites=[(x-248+i*124,y+65*math.sin(i*1.35)) for i in range(5)]
        elif kind in ("demo","train","satellite"):
            self.sites=[(x-225,y+132)] if kind=="demo" else [self.start]
        elif kind=="hunt":
            self.sites=[(x-240,y+112),(x-86,y-165),(x+169,y-102)]
        elif kind in ("terra","evac","blackout"):
            self.sites=[g.free_point(x+dx,y+dy,45) for dx,dy in ((-370,260),(0,-365),(375,210))]
        if kind=="train":
            self.task="raid"
        if kind=="orbitalgun":
            self.parts=[g.add_enemy("root",*pt,None,1.25) for pt in self.sites]
            self.task="shields"

    def instructions(self):
        if self.task!="survey":
            return {"raid":"STOP ENGINE","shields":"SHOOT SHIELDS","drive":"CLEAR DEFENSES",
                    "salvage":"TAKE CARGO","defend":"HOLD THE ZONE","boss":"KILL BEAST","deliver":"INSTALL CHARGE",
                    "authorize":"CALL STRIKE","fuse":"GET CLEAR","impact":"GET CLEAR","retrieve":"SCAN CORE",
                    "return":"INSERT RELIC","escort":"LEAD TO SHUTTLE","seal":"SEAL PORTAL","rebuild":"RECONSTRUCT",
                    "sabotage":"SABOTAGE GUN","ignite":"START TITAN","landing":"DEFEND SHUTTLE"}[self.task]
        return {"orbital":"MARK TARGET","titan":["REPAIR LEGS","MOUNT WEAPONS","REPAIR CORE"][min(2,self.step)],
                "evac":"RECRUIT COLONY","hunt":"SCAN TRACKS","terra":"BOOT STATION","portal":"TAKE RELIC",
                "demo":"TAKE CHARGE","blackout":"POWER DISTRICT","bones":"SCAN FOSSIL","satellite":"TRACK IMPACT"}.get(self.kind,"ACTIVATE")

    def status(self):
        if self.done:return "DONE"
        if self.timer>0:return str(math.ceil(self.timer))+"s"
        if self.task=="survey":return f"{self.step}/{len(self.sites)}"
        return self.task.upper()

    def caption(self):
        if self.done:return "DONE"
        if self.timer>0:return self.instructions()+" "+str(math.ceil(self.timer))
        return self.instructions()

    def points(self):
        if self.done:return []
        if self.task in ("shields","boss","drive"):
            return [(e.x,e.y) for e in self.parts if not e.dead]
        if self.task=="survey":return [self.sites[self.step]]
        if self.task=="raid":return [(self.x,self.y)]
        if self.task=="defend" and self.kind in ("terra","blackout"):return [self.sites[self.step]]
        return [self.start]

    def targets(self):
        if self.task in ("shields","drive","boss","defend","impact","fuse","escort","landing"):return []
        return self.points()

    def usable(self):return bool(self.targets())

    def prompt(self):return "HOLD ACTION  "+self.instructions()

    def goto(self,task,seconds=0):
        self.task,self.timer,self.charge=task,seconds,0
        self.wave=1.5
        self.g.banner(self.instructions(),2)
        self.g.sfx("beep",.8)

    def advance(self):
        self.fixed.add(self.step)
        self.step+=1
        if self.step<len(self.sites):
            self.goto("survey")
            self.g.make_pack(*self.sites[self.step],3,240,spread=100)
            return
        k=self.kind
        if k in ("terra","blackout","evac"):
            self.finish()
        elif k=="hunt":
            self.parts=[self.g.add_enemy("brute",*self.start,None,5)]
            self.parts[0].guide_key="beast"
            self.goto("boss")
        elif k=="portal":
            self.goto("defend",16)
        else:
            self.goto({"titan":"ignite","orbital":"authorize","bones":"rebuild"}[k])

    def interact(self,p,held,pressed,dt):
        if p.cpu or not held or not self.targets() or not near(p,self.targets()[0],self.use_r):return
        self.charge+=dt
        if self.charge<1.45:return
        self.charge=0
        k,g=self.kind,self.g
        if self.task=="raid":
            self.monument=self.start=(self.x,self.y)
            self.parts=[g.add_enemy("spitter",self.x+dx,self.y-44,None,1.6) for dx in (-75,75)]
            self.goto("drive")
        elif self.task=="deliver" or self.task=="sabotage":
            self.goto("fuse",8)
            g.sfx("alarm",1)
        elif self.task=="authorize":
            g.spawn_wave(*self.start,7,45,154)
            self.goto("fuse",5)
        elif self.task=="ignite":self.goto("defend",15)
        elif self.task=="return":self.advance()
        elif self.task in ("seal","retrieve","rebuild","salvage"):
            self.finish()
        elif self.task=="survey":
            if k=="satellite":self.goto("impact",10)
            elif k=="demo":self.goto("deliver")
            elif k=="portal":self.goto("return")
            elif k=="evac":
                self.followers=[self.sites[self.step]]*3
                self.guiding=p
                self.goto("escort")
            elif k in ("terra","blackout"):self.goto("defend",7)
            else:self.advance()

    def update(self,dt):
        if self.done:return
        g,k=self.g,self.kind
        self.clock+=dt
        self.wave-=dt
        near_site=any(near(p,self.start,500) for p in g.alive_players())
        if self.task=="raid":
            self.x=self.start[0]+235*math.sin(self.clock*.22)
        elif self.task in ("shields","drive","boss"):
            if all(e.dead for e in self.parts):
                if self.task=="boss":
                    self.finish()
                else:
                    self.reticle=None
                    self.goto("salvage" if self.task=="drive" else "sabotage")
                return
            if self.task=="boss":
                e=self.parts[0]
                if self.pulse<2 and e.hp/e.mhp<(.68,.34)[self.pulse]:
                    e.x,e.y=self.sites[self.pulse]
                    self.pulse+=1
                    g.spawn_wave(e.x,e.y,4,75,160)
                    g.banner("BEAST FLED - FOLLOW THE SIGNAL")
        elif self.task=="escort":
            p=self.guiding
            if not p.alive:
                if not g.alive_players():return
                p=self.guiding=min(g.alive_players(),key=lambda q:math.dist(self.followers[0],(q.x,q.y)))
            for i,(x,y) in enumerate(self.followers):
                d=math.hypot(p.x-x,p.y-y)
                f=min(1,185*dt/max(1,d))
                if d>18+i*15:self.followers[i]=(x+(p.x-x)*f,y+(p.y-y)*f)
            if near(p,self.start,75) and all(math.dist(pt,self.start)<118 for pt in self.followers):
                self.goto("landing",6)
        elif self.task in ("landing","defend"):
            pt=self.points()[0]
            if any(near(p,pt,177) for p in g.alive_players()):
                self.timer-=dt
            else:return
            if self.timer<=0:
                if k=="titan":self.finish()
                elif k=="portal":self.goto("seal")
                else:
                    self.followers=[]
                    self.advance()
                return
        elif self.task in ("fuse","impact"):
            self.timer-=dt
            if self.timer<=0:
                g.explode(*self.start,225,560 if k=="orbital" else 98,False,k!="orbital",safe=k=="orbital")
                if k=="satellite":
                    self.goto("retrieve")
                    g.spawn_wave(*self.start,6,156,210)
                else:self.finish()
                return
        if self.task in ("defend","landing","escort") and self.wave<=0:
            self.wave=4.5
            g.spawn_wave(*(self.followers[0] if self.followers else self.points()[0]),3,202,299)
        if k=="orbitalgun" and self.task=="shields":
            if self.reticle and self.wave<=0:
                g.explode(*self.reticle,80,26,False,True)
                self.reticle=None
                self.wave=3
            elif not self.reticle and near_site and self.wave<=0:
                target=min(g.alive_players(),key=lambda p:math.dist(self.start,(p.x,p.y)))
                self.reticle=target.x,target.y
                self.wave=2.2
                g.snd("beep",*self.start)
