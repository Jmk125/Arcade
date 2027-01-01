"""Neon Heights. Night Owl hunts the avenues between the relay towers."""
import math
from catharsis import Court, pos, clamp, aim, in_sights

RADIUS=920
BLOCK=216
TRAIL_SECONDS=8.25
# Each block is centred between two through streets. The widest towers
# leave a 60-unit alley, just wider than the owl's outstretched wings.
TOWERS=tuple((108+i*BLOCK,420+72*((i*5+j*3)%5),108+j*BLOCK,
              (56,67,78,72)[(i*7+j*3+i*j)%4])
             for i in range(-5,5) for j in range(-5,5)
             if math.hypot(108+i*BLOCK,108+j*BLOCK)<1080)
DISTRICTS=("NORTHEAST","NORTHWEST","SOUTH")
# Clockwise block, long shuttle down a cross street, then a figure eight.
PATHS=(
    ((1,1),(1,2),(2,2),(2,1)),
    ((-3,1),(-1,1),(-1,2),(-1,1)),
    ((0,-2),(1,-2),(1,-1),(0,-1),(0,-2),(-1,-2),(-1,-3),(0,-3)),
)


def patrol(index,t):
    points=PATHS[index]
    step=t/(5.6,6.4,4.1)[index]
    j=int(step)%len(points)
    a,b=points[j],points[(j+1)%len(points)]
    f=step%1
    # The first owl rests at the rooftop corners before its next dash.
    if index==0:f=max(0,(f-.34)/.66)
    f=f*f*(3-2*f)
    x,z=(BLOCK*(v+(u-v)*f) for v,u in zip(a,b))
    y=(45+12*math.sin(t*.8),49+29*math.cos(t*.56),53+36*math.sin(t*.94))[index]
    return x,y,z,math.atan2(b[0]-a[0],b[1]-a[1])


def route():
    waves=[]
    for i in range(4):
        z=i*970
        sign=(-1)**i
        for j in range(4):
            waves.append((z+j*85,"drone",dict(x=sign*(j*18-30),y=18+j*8)))
        waves.append((z+410,"ring",dict(x=sign*31,y=31)))
        waves.append((z+520,"mine",dict(x=-sign*30,y=18)))
        kind=("poop","bone","bombs","poop")[i]
        waves.append((z+780,kind,dict(x=sign*22,y=22+i*5)))
    return waves


def blocked(a,b):
    for x,h,z,r in TOWERS:
        if x-r>max(a[0],b[0]) or x+r<min(a[0],b[0]) or z-r>max(a[2],b[2]) or z+r<min(a[2],b[2]):continue
        lo,hi=0,1
        for v,u,left,right in zip(a,b,(x-r,-4,z-r),(x+r,h,z+r)):
            if abs(u-v)<.0001:
                if not left<=v<=right:
                    lo=2
                    break
            else:
                near,far=sorted(((left-v)/(u-v),(right-v)/(u-v)))
                lo,hi=max(lo,near),min(hi,far)
        if lo<=hi:
            return True
    return False


class NightOwl(Court):
    stage=9
    radius=RADIUS

    def __init__(self,w,thing):
        super().__init__(w,thing)
        self.phase="fight"
        self.fire=2
        self.next_focus=5
        self.total=self.remaining=78*len(w.players)
        self.owl=self.part("owl",0,52,0,self.total,15)
        self.trail=[]
        self.previous=None
        self.warning=None
        self.angle=0
        self.found=False
        self.district=w.boss_round-1
        self.offset=w.rng.uniform(0,18)
        self.owl.x,self.owl.y,self.owl.z,self.yaw=patrol(self.district,self.offset)
        self.head.x,self.head.y,self.head.z=pos(self.owl)
        self.owl.radius=0

        self.ambush=None
        self.next_ambush=5
        self.next_patrol=.6
        self.wave=0
        self.mounts=[]
        for x,h,z,r in TOWERS:
            if math.hypot(x,z)>890:continue
            i,j=x//BLOCK,z//BLOCK
            if (i-j)%3==2:continue
            # Mount the battery on the face overlooking the nearer avenue.
            dx,dz=(-math.copysign(1,x),0) if (i+j)%2==0 else (0,-math.copysign(1,z))
            self.mounts.append((x+dx*(r+9),31+(i*17+j*13)%48,z+dz*(r+9),math.atan2(dx,dz)))
        if w.boss_round==1:w.disabled_batteries=set()
        self.disabled=getattr(w,"disabled_batteries",set())

    def guide(self,p):
        if not self.w.aim_assist:return
        for t in sorted(self.parts,key=lambda t:(t!=self.owl,math.dist(pos(p),pos(t)))):
            if (not t.dead and t.radius and in_sights(p,pos(t),t.radius)
                    and not blocked(pos(p),pos(t))):return t

    def deploy(self,p):
        # Send an interceptor down the nearest through street. Never spawn
        # inside a block or directly on top of the other pilot.
        x,z=round(p.x/BLOCK)*BLOCK,round(p.z/BLOCK)*BLOCK
        horizontal=abs(p.x-x)>abs(p.z-z)
        if max(abs(p.x-x),abs(p.z-z))<25:
            horizontal=abs(math.sin(p.heading))>abs(math.cos(p.heading))
        sign=math.copysign(1,math.sin(p.heading) if horizontal else math.cos(p.heading))
        for side in (sign,-sign):
            a,b=(p.x+side*320,z) if horizontal else (x,p.z+side*320)
            if math.hypot(a,b)>RADIUS or any(q.lives and math.hypot(a-q.x,b-q.z)<160 for q in self.w.players):continue
            t=self.part("interceptor",a,clamp(p.y+10,26,82),b,3,10)
            t.yaw=math.atan2(-side,0) if horizontal else (math.pi if side>0 else 0)
            speed=63+7*self.district
            t.vx,t.vz=speed*math.sin(t.yaw),speed*math.cos(t.yaw)
            t.life=9
            t.cool=.65
            t.lock=None
            return

    def defenses(self,dt,events):
        live=[p for p in self.w.players if p.lives]
        if not live:return
        if not self.found and self.clock>=self.next_patrol:
            self.deploy(live[self.wave%len(live)])
            self.wave+=1
            self.next_patrol=self.clock+7-1.1*self.district
        active={t.mount for t in self.parts if t.role=="battery"}
        if not self.found:
            for mount in self.mounts:
                if mount in active or mount in self.disabled:continue
                if min(math.dist(pos(p),mount[:3]) for p in live)>430:continue
                t=self.part("battery",*mount[:3],5,10)
                t.mount=mount
                t.yaw=mount[3]
                t.cool=1.1
                t.lock=None
        for t in self.parts:
            if t is self.owl or t.dead:continue
            gun=t.role=="battery"
            if not gun:
                t.x+=dt*t.vx
                t.z+=dt*t.vz
                t.y+=dt*13*math.sin(2*self.clock)
                t.life-=dt
                if t.life<=0 or math.hypot(t.x,t.z)>RADIUS+30:t.dead=True
            near=min(live,key=lambda p:math.dist(pos(t),pos(p)))
            d=math.dist(pos(t),pos(near))
            if gun and d>475:t.dead=True
            if self.found or t.dead:
                t.lock=None
                continue
            t.cool-=dt
            if t.cool>0:continue
            if t.lock is None:
                if not 40<d<265 or near.edge:continue
                if gun and (near.x-t.x)*math.sin(t.yaw)+(near.z-t.z)*math.cos(t.yaw)<0:continue
                if not gun and (near.x-t.x)*t.vx+(near.z-t.z)*t.vz<0:continue
                if blocked(pos(t),pos(near)):continue
                if any(getattr(u,"victim",None) is near and getattr(u,"lock",None) for u in self.parts):continue
                t.lock=pos(near)
                t.victim=near
                t.cool=.82 if gun else .38
            else:
                gap=max(1,math.dist(pos(t),t.lock))
                shot=self.thing("orb",*pos(t),life=2,laser=True)
                shot.velocity=tuple((b-a)*185/gap for a,b in zip(pos(t),t.lock))
                self.w.foe_shots.append(shot)
                t.lock=None
                t.cool=3.4-.35*self.district if gun else 1.55
                events.append(("clink",None))

    def visible(self,p):
        d,a,b=aim(p,pos(self.owl))
        return (p.lives and not p.edge and d<285 and abs(a)<.78
                and abs(b)<(.33 if len(self.w.players)>1 else .46)
                and not blocked(pos(p),pos(self.owl)))

    def fly(self,p,c,dt,events):
        super().fly(p,c,dt,events)
        # Slide along the facade instead of snapping the pilot's heading.
        for x,h,z,r in TOWERS:
            dx,dz=p.x-x,p.z-z
            if abs(dx)<r+5 and abs(dz)<r+5:
                if abs(dx)>abs(dz):p.x=x+math.copysign(r+5,dx)
                else:p.z=z+math.copysign(r+5,dz)
                p.speed=min(p.speed,32)


    def aim_point(self,p,target):
        # Lead the fast turn across the avenue if the player already has a lock.
        if target is not self.owl:
            travel=min(.5,math.dist(pos(p),pos(target))/560)
            return target.x+target.vx*travel,target.y,target.z+target.vz*travel
        if self.previous is None:
            return pos(target)
        travel=min(.38,math.dist(pos(p),pos(target))/560)
        return tuple(a+(a-b)*travel/self.delta for a,b in zip(pos(target),self.previous))

    def hit(self,t,power,events):
        if t.dead or not self.remaining:return
        if t is not self.owl:
            t.hp-=power
            t.flash=.09
            if t.hp<=0:
                t.dead=True
                if t.role=="battery":self.disabled.add(t.mount)
                self.w.kills+=1
                self.w.score+=250 if t.role=="battery" else 150
                self.w.blasts.append([*pos(t),0,1.3])
                events.append(("boom",None))
            else:events.append(("chip",None))
            return
        if not self.found:
            return
        self.remaining=max(0,self.remaining-power)
        t.flash=.09
        if self.remaining:
            events.append(("chip",None))
        else:
            self.w.blasts.append([*pos(t),0,4])
            t.dead=True
            self.w.strike(self.head,1,events)

    def stalk(self,p,dt,events):
        self.delta=max(.001,dt)
        if self.clock-dt<.25<=self.clock:
            events.append(("route_radio",(
                ("baxter","Radar's blank. Search the northeast blocks!"),
                ("penguin","Lost him! Try the northwest avenues."),
                ("ollie","He vanished again! Check the south side.")
            )[self.district]))
        owl=self.owl
        fast=self.district==2 or self.remaining<self.total/2
        self.angle+=dt*(.61 if fast else .4)
        self.previous=pos(owl)
        # Keep a visible wake during the hunt without granting a target lock.
        if not self.trail or self.clock-self.trail[0][0]>=.06:
            self.trail.insert(0,(self.clock,self.previous))
        while self.clock-self.trail[-1][0]>TRAIL_SECONDS:
            self.trail.pop()
        owl.x,owl.y,owl.z,self.yaw=patrol(self.district,self.offset+self.clock)
        if self.district==1 and self.found:
            # Intercept from the rear when the avenue behind the pilot is clear.
            target=(p.x-105*math.sin(p.heading),p.y+7,p.z-105*math.cos(p.heading))
            # Blend back to patrol along the same clear line, without teleporting.
            route=pos(owl)
            if self.ambush is None and self.clock>=self.next_ambush and math.dist(route,target)<230 and not blocked(route,target):
                self.ambush=(self.clock,target,route)
            if self.ambush:
                at,goal,origin=self.ambush
                elapsed=self.clock-at
                blend=math.sin(math.pi*min(1,elapsed/6))**2
                owl.x,owl.y,owl.z=(u+(v-u)*blend for u,v in zip(origin,goal))
                self.offset-=dt
                if elapsed>=6:
                    self.ambush=None
                    self.next_ambush=self.clock+8
        self.head.x,self.head.y,self.head.z=pos(owl)
        if not self.found:
            self.fire=2
            if any(self.visible(q) for q in self.w.players):
                self.found=True
                owl.radius=15
                events.append(("sonar",None))
                events.append(("route_radio",("lucy","Got him! Stay on that white trail!")))
        self.defenses(dt,events)
        if not self.found or math.dist(pos(p),pos(owl))>465 or blocked(pos(p),pos(owl)):
            self.fire=max(1,self.fire)
            self.warning=None
        if self.fire<.85 and self.warning is None:
            self.warning=pos(p)
        if self.fire<=0:
            width=self.w.boss_round+1
            for j in range(-width,width+1):
                target=list(self.warning)
                target[0]+=j*10
                target[1]+=j*(7 if fast else 0)
                shot=self.thing("orb",*pos(owl),life=3)
                d=max(1,math.dist(pos(owl),target))
                shot.velocity=tuple((b-v)*175/d for v,b in zip(pos(owl),target))
                self.w.foe_shots.append(shot)
            self.warning=None
            self.fire=1.65 if fast else 2.6
        for s in self.w.shots+self.w.foe_shots:
            if blocked(pos(s),tuple(x+dt*v for x,v in zip(pos(s),s.velocity))):
                s.dead=True
