"""The Boneyard campaign. All section changes happen between simulation ticks."""
import math
from catharsis import Court, pos, clamp

NAMES=("GHOST FLEET","THE GRAVEKEEPER","SIEGE","THE BREACH","REACTOR","ESCAPE")
LENGTH={0:4900,3:3650,5:2400}
SCENES=(0,5,10,4,3,4,6)
PERCH=(-110,42,105)


def key(pilots):
    return "yard:"+"+".join(sorted(pilots))


def capture(w):
    return dict(section=w.mission.section,score=w.score,kills=w.kills,
                gear={p.who:[p.level,p.bombs] for p in w.players})


def restore(w,data):
    w.score,w.kills=data["score"],data["kills"]
    for p in w.players:
        p.level,p.bombs=data["gear"][p.who]
    if "seed" in data:
        w.mission.seed=data["seed"]
    if w.stage==4:
        w.mission.broken.update(data.get("broken",()))
        if "broken" in data:w.mission.tried.update(data.get("tried",()))
    if w.stage==13:
        w.wingmen.update(data["pack"])
        w.mission.elapsed=data["elapsed"]
    w.mission.enter(data["section"])


class Mission:
    def __init__(self,w,thing):
        self.w,self.thing=w,thing
        self.enter(0)

    def enter(self,n):
        w=self.w
        self.section=n
        self.scene=0
        self.timer=28.
        self.elapsed=0.
        self.gates=[]
        w.encounter=w.boss=None
        w.pending,w.things,w.shots,w.foe_shots,w.blasts=[],[],[],[],[]
        w.boss_at=LENGTH.get(n,1)
        for i,p in enumerate(w.players):
            p.x,p.y,p.z=(-10 if i==0 else 10) if len(w.players)>1 else 0,29,0
            p.speed,p.vx,p.vy=90,0,0
            p.horizon=p.roll=p.roll_time=p.lean=p.cool=p.timer=0
            p.bomb=None
            p.boost,p.boost_locked=1,False
            p.safe=1
            if not p.lives:
                p.lives=1
            p.health=100
        if n in (1,2,4):
            w.encounter=Battle(w,self.thing,n)
            return
        for j,z in enumerate(range(520,w.boss_at-120,460 if n==0 else 390)):
            side=(-1)**j
            role=("hull","arc","hull")[j%3] if not n else ("door","fan","arc")[j%3]
            if n==5:
                role=("collapse","fan","door")[j%3]
            self.gates.append((z,side*(18+j%3*6),role))
            if n==0:
                w.pending.append((z-410,"drone",dict(x=-side*32,y=22+j%3*7)))
        if n!=5:
            w.pending.extend([(390,"poop",dict(x=-18,y=27)),(1580,"bone",dict(x=19,y=22)),
                              (2640,"poop",dict(x=24,y=31))])
            if not n:
                w.pending.extend([(3700,"bombs",dict(x=-14,y=38)),(4200,"smallbone",dict(x=8,y=22))])
            w.pending.sort(key=lambda row:row[0])

    def transition(self,events):
        self.scene=.001
        events.append(("boom",None))

    def tick(self,dt,events):
        w=self.w
        if self.scene:
            before=self.scene
            self.scene+=dt
            cues={0:(1.3,),1:(2,2.8,3.5,6.2),2:(2,),3:(1.6,),4:(1.8,),5:(.8,1.6,2.5,3.8)}
            for cue in cues[self.section]:
                if before<cue<=self.scene:
                    events.append(("boom" if self.section in (1,4,5) else "ring",None))
            n=self.section+1
            if self.scene>=SCENES[n]:
                if n==6:
                    w.state,w.end_wait="won",0
                    w.score+=5000+500*sum(p.lives for p in w.players)
                    events.append(("won",None))
                else:
                    self.enter(n)
                    events.append(("checkpoint",capture(w)))
            return True
        self.elapsed+=dt
        if w.encounter:
            if w.encounter.remaining<=0:
                self.transition(events)
                return True
            return False
        if w.z>=w.boss_at:
            self.transition(events)
            return True
        if self.section==5:
            self.timer-=dt
            if self.timer<=0:
                w.state,w.end_wait="over",0
                events.extend([("boom",None),("over",None)])
                return True
        return False

    def pass_gates(self,old,events):
        for z,x,role in self.gates:
            if old<z<=self.w.z:
                for p in self.w.players:
                    if not p.lives:
                        continue
                    if abs(p.x-x)<21 or (role=="arc" and p.rolling()):
                        self.w.score+=125
                        events.append(("ring",None))
                    else:
                        p.hurt(32 if role=="collapse" else 24,events)


class Battle(Court):
    stage=10

    def __init__(self,w,thing,section):
        super().__init__(w,thing)
        self.section=section
        self.phase="fight"
        self.next_focus=5
        self.fire=2
        self.armor=0
        self.plating=0
        self.mode="HUNT"
        self.head.y=50
        k=len(w.players)
        if section==1:
            for sign in (-1,1):
                self.part("wing",sign*30,47,0,36*k,11).side=sign
            self.core=self.part("chest",0,46,0,86*k,0)
        elif section==2:
            for x,z in ((-101,-30),(101,-30),(-101,75),(101,75)):
                self.part("generator",x,41,z,32*k,12)
            for x,z in ((-32,-84),(32,-84),(0,112)):
                self.part("gun",x,38,z,21*k,10)
        else:
            for j in range(2):
                self.part("ring",0,50,0,44*k,12 if j==0 else 0).index=j
            self.core=self.part("core",0,50,0,82*k,0)
        for part in self.parts:
            part.maximum=part.hp
        self.total=self.remaining=sum(t.hp for t in self.parts)

    def refresh_health(self):
        # Count shielded parts too. Summing live HP avoids residual fractions
        # from wing repair and gives exactly zero when the last part dies.
        self.remaining=sum(t.hp for t in self.parts if not t.dead)

    def hit(self,t,power,events):
        if t.dead or not t.radius:
            return
        if t.role=="chest" and self.plating:
            self.plating=max(0,self.plating-power)
            events.append(("clink",None))
            return
        t.hp=max(0,t.hp-power)
        t.dead=t.hp<=1e-9
        self.refresh_health()
        t.flash=.1
        if not t.dead:
            events.append(("chip",None))
            return
        self.w.score+=700
        self.w.kills+=1
        self.w.blasts.append([*pos(t),0,2])
        events.append(("boom",None))
        if self.section==1 and t.role=="wing" and not any(u.role=="wing" and not u.dead for u in self.parts):
            self.core.radius=14
            self.armor=self.clock+8
        if self.section==4 and t.role=="ring":
            if t.index==0:
                next(u for u in self.parts if u.role=="ring" and u.index==1).radius=12
            else:
                self.core.radius=17

    def shoot(self,source,p,speed,scrap=False):
        d=max(1,math.dist(source,pos(p)))
        s=self.thing("orb",*source,life=5)
        s.velocity=tuple((v-a)*speed/d for a,v in zip(source,pos(p)))
        s.scrap=scrap
        self.w.foe_shots.append(s)

    def stalk(self,p,dt,events):
        # Bomb damage runs before enemy movement and repairs in the same tick.
        if not self.remaining:
            return
        t=self.clock
        h=self.head
        if self.section==1:
            exposed=self.core.radius>0
            landing=t%14>9 and not exposed
            self.mode="REPAIR" if landing else "HUNT"
            goal=PERCH if landing else (115*math.sin(t*.55),54+18*math.sin(t),90*math.cos(t*.41))
            for attr,v in zip("xyz",goal):
                old=getattr(h,attr)
                setattr(h,attr,old+clamp(v-old,-100*dt,100*dt))
            self.yaw=math.atan2(p.x-h.x,p.z-h.z)
            for part in self.parts:
                if part.role=="wing" and not part.dead:
                    a=part.side*31
                    part.x=h.x+math.cos(self.yaw)*a
                    part.y=h.y-4+5*math.sin(t*4)
                    part.z=h.z-math.sin(self.yaw)*a
                    if landing and math.dist(pos(h),PERCH)<5:
                        heal=min(part.maximum-part.hp,dt*2)
                        part.hp+=heal
                        self.refresh_health()
            self.core.x,self.core.y,self.core.z=h.x,h.y-6,h.z
            if exposed and not self.core.dead:
                self.mode="SALVAGING" if self.armor-t<2 else "CHEST"
                if t>=self.armor:
                    heal=min(self.core.maximum-self.core.hp,12*len(self.w.players))
                    self.core.hp+=heal
                    self.refresh_health()
                    self.armor=t+10
                    self.plating=8*len(self.w.players)
            if self.plating:
                self.mode="ARMORED"
            if self.fire<=0 and not landing:
                self.shoot((h.x,h.y-12,h.z),p,110,True)
                self.fire=1.3 if exposed else 2.1
        elif self.section==2:
            if self.fire<=0:
                for gun in self.parts:
                    if gun.role=="gun" and not gun.dead:
                        self.shoot(pos(gun),p,118)
                self.fire=2.1
        else:
            for ring in self.parts:
                if ring.role=="ring":
                    a=t*(.78 if ring.index==0 else -1.1)
                    r=57 if ring.index==0 else 37
                    ring.x,ring.y,ring.z=r*math.cos(a),50+r*.62*math.sin(a),r*.785*math.sin(a)
            if self.fire<=0:
                self.volley()
                self.fire=1.7
