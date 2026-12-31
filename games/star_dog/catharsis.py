'''Kingdom of Catharsis. World-space free flight inside the palace.'''
import math
from mounts import muzzle_offset
from collections import deque

NAMES = ("THE SWAT","LASER POINTER","HAIRBALLS","CARDBOARD","YARNAGEDDON",
         "THE ZOOMIES","MIDNIGHT","THE POUNCE","FINAL HISS")
TIPS = ("Dodge the swat. Shoot the pink toe beans!",
        "Aim at a mine. Brake to hold the red dot!",
        "Shoot the hairballs, then fire into his open mouth.",
        "Watch for twitching ears. Break the right box.",
        "Cut the glowing knots before the web closes.",
        "Dodge the rush. Hit the bell when he stops!",
        "Track the eyes. Fire when lightning strikes!",
        "Roll on NOW or boost clear. Shoot the bell!",
        "Break the crown's curse. Hit the bell between attacks!")


def route():
    waves=[]
    for i in range(4):
        z=i*1120
        for j in range(4):
            waves.append((z+70+j*70,"drone",dict(x=(-30,-10,10,30)[j],y=17+(i+j)%2*16)))
        if i in (0,2):
            waves.append((z+345,"poop",dict(x=-23 if i==0 else 23,y=35 if i==0 else 19)))
        waves.extend([(z+520,"arch",dict(x=(-1)**i*17)),
                      (z+580,"ring",dict(x=(-1)**i*17,y=20)),
                      (z+700,"mine",dict(x=22 if i%2 else -22,y=32)),
                      (z+830,"mine",dict(x=-12 if i%2 else 12,y=18)),
                      (z+950,"bone",dict(x=(-1)**i*15,y=24))])
    return waves


RADIUS=345
TURN_TIME=1.28


def ease(f):
    f=max(0,min(1,f))
    return f*f*(3-2*f)


def ship_pose(p):
    """During a boundary turn the chase camera pans separately from the fighter."""
    if not p.edge:
        return p.heading,p.pitch,p.roll
    f=1-p.edge/TURN_TIME
    _,_,_,heading,pitch,roll,delta=p.entry
    loop=ease(f/.77)
    right=ease((f-.55)/.42)
    return (heading+(delta-math.copysign(math.pi,delta))*ease(f),
            pitch+(math.pi-pitch)*loop,roll*(1-loop)+math.pi*right)


def begin_turn(p,delta,events,manual=False):
    p.entry=(*pos(p),p.heading,p.pitch,wrap(p.roll),delta)
    p.manual_turn=manual
    p.turn_rate=p.pitch_rate=p.roll_time=0
    p.edge=TURN_TIME
    p.dot=None
    events.append(("roll",None))


def boundary_turn(p,dt):
    p.tilt_camera(0,dt)
    p.edge=max(0,p.edge-dt)
    f=1-p.edge/TURN_TIME
    x,y,z,heading,pitch,roll,delta=p.entry
    p.heading=heading+delta*ease(f)
    p.pitch=pitch*(1-ease(f/.56))
    p.roll=p.lean=0
    # Pull up at the perimeter, then accelerate along the inward heading.
    u=max(0,(f-.43)/.57)
    distance=21*u*u
    if p.manual_turn:
        # Leave enough room for the exit even when reversing close to the rim.
        distance=min(distance,max(0,getattr(p.world.encounter,"radius",RADIUS)-math.hypot(x,z)))
    p.x=x+math.sin(heading+delta)*distance
    p.z=z+math.cos(heading+delta)*distance
    p.y=y+min(34,103-y)*ease(f/.8)
    p.speed=58*u
    if not p.edge:
        p.heading=wrap(p.heading)



def pos(o):
    return o.x,o.y,o.z


def wrap(a):
    return (a+math.pi)%math.tau-math.pi


def facing(p):
    c=math.cos(p.pitch)
    return math.sin(p.heading)*c,math.sin(p.pitch),math.cos(p.heading)*c


def clamp(x,lo,hi):
    return max(lo,min(x,hi))


def aim(p,point):
    """Return range, signed horizontal error and elevation error."""
    x,y,z=point
    x,y,z=x-p.x,y-p.y,z-p.z
    return math.hypot(x,y,z),wrap(math.atan2(x,z)-p.heading),math.atan2(y,math.hypot(x,z))-p.pitch


def along(p,d):
    return tuple(a+d*b for a,b in zip(pos(p),facing(p)))


def in_sights(p,point,radius):
    delta=[b-a for a,b in zip(pos(p),point)]
    d=sum(a*b for a,b in zip(delta,facing(p)))
    return d>0 and math.dist(along(p,d),point)<radius+d*.115


class Court:
    stage=7
    total=9

    def __init__(self,w,thing):
        self.w,self.thing=w,thing
        self.head=w.boss=thing("boss",0,32,0,radius=0,hp=1)
        w.things=[self.head]
        w.shots.clear()
        w.foe_shots.clear()
        w.blasts.clear()
        self.remaining=9
        self.life=0
        self.phase="intro"
        self.clock=0.
        self.parts=[]
        self.mines=[]
        self.focus=0
        self.yaw=0
        self.mode="STALK"
        self.mark=None
        self.lock=None
        self.flash=self.stun=0
        if w.boss_round>1:return  # Preserve the pilots’ positions during reinforcements.
        for i,p in enumerate(w.players):
            p.bomb=None
            p.x,p.y,p.z=(i*2-1)*22 if len(w.players)>1 else 0,32,-158
            p.horizon=0.
            p.heading=math.atan2(-p.x,158)
            p.lean=p.speed=p.pitch=p.vx=p.vy=p.roll=p.roll_time=0.
            p.turn_rate=p.pitch_rate=0.
            p.edge=p.cool=0.
            p.wake=deque(maxlen=48)
            p.reversing=False
            p.dot=None

    def part(self,role,x,y,z,hp,r=8):
        t=self.thing("target",x,y,z,radius=r,hp=hp,role=role)
        self.parts.append(t)
        return t

    def start(self,events):
        self.life+=1
        self.clock=self.stun=self.flash=0.
        self.phase="fight"
        self.fire=2.5 if self.life==7 else 1.
        self.parts=[]
        self.mode="STALK"
        self.mark=self.lock=None
        self.open=False
        self.swipe=0
        self.side=-1
        self.next_focus=4
        self.w.shots.clear()
        self.w.foe_shots.clear()
        self.focus=next(i for i,p in enumerate(self.w.players) if p.lives)
        for p in self.w.players:
            p.bomb=p.dot=None
        events.append(("tip",TIPS[self.life-1]))
        k=len(self.w.players)
        h=self.head
        if self.life==1:
            for side in (-1,1):
                self.part("paw",side*27,23,-12,7*k,10).side=side
        elif self.life==2:
            self.mines=[(-65,29,28),(65,43,-28)]
        elif self.life==4:
            h.x,h.y,h.z=0,31,0
            for x in (-56,0,56):
                self.part("box",x,31,0,6*k,14)
            self.correct=self.w.rng.choice(self.parts)
        elif self.life==5:
            for x,z,y in ((-62,-62,24),(62,-62,49),(-62,62,49),(62,62,24)):
                self.part("knot",x,y,z,5*k,9)
        else:
            self.weak=self.part("mouth" if self.life==3 else "bell",h.x,h.y,h.z,
                                {3:10,6:8,7:8,8:8,9:28}[self.life]*k,0)

    def advance(self,events):
        self.remaining-=1
        self.w.score+=600
        self.w.foe_shots.clear()
        self.w.shots.clear()
        self.parts=[]
        events.append(("boom",None))
        self.clock=0.
        self.phase="shift"
        if self.remaining==0:
            self.w.strike(self.head,1,events)

    def hit(self,t,power,events):
        if t.dead or not t.radius or self.phase!="fight":
            return False
        if t.role=="box" and power==8:
            return False
        t.flash=.085
        t.hp-=power
        if t.hp>0:
            events.append(("chip",None))
            return True
        t.dead=True
        self.w.blasts.append([*pos(t),0,1])
        events.append(("boom",None))
        if t.role=="hair":
            return True
        if t.role=="box" and t!=self.correct:
            self.volley()
        elif t.role=="box" or not any(not p.dead and p.role!="hair" for p in self.parts):
            self.advance(events)
        return True

    def hurt(self,p,events,damage=14):
        if p.lives and not p.edge and not p.rolling():
            lives=p.lives
            p.hurt(damage,events)
            if p.lives and p.lives<lives:
                h=self.head
                p.wake.clear()
                p.x,p.y,p.z=0,45,170 if h.z<=0 else -170
                p.heading=math.atan2(h.x,h.z-p.z)
                p.pitch=p.speed=p.turn_rate=p.pitch_rate=0

    def guide(self,p):
        if not self.w.aim_assist:
            return None
        choices=[(math.dist(pos(p),pos(t)),i,t) for i,t in enumerate(self.parts)
                 if t.radius and not t.dead and in_sights(p,pos(t),t.radius)]
        return min(choices)[2] if choices else None

    def aim_point(self,p,target):
        return pos(target)

    def firing_line(self,p):
        target=self.guide(p)
        return (self.aim_point(p,target),True) if target else (along(p,440),False)

    def fly(self,p,c,dt,events):
        if p.edge:
            p.boosting=False
            p.reversing=c.get("brake",False) and c.get("boost",False)
            p.safe=max(0,p.safe-dt)
            p.cool=max(0,p.cool-dt)
            boundary_turn(p,dt)
            if self.life==2:
                p.dot=along(p,120)
            return
        turn=p.bank_turn(c.get("steer",0),c.get("bank",0),dt)
        brake=c.get("brake",False)
        reverse=brake and c.get("boost",False)
        if reverse and not p.reversing:
            p.reversing=True
            begin_turn(p,math.pi,events,manual=True)
            return
        p.reversing=reverse
        use=p.drive(dt,c.get("boost",False) and not brake,brake)
        boost=p.boosting
        brake=brake and use
        # Ease into the turn. Settle faster on release so short aiming taps stay precise.
        yaw=turn*(2.05 if brake else 1.58)
        pitch=c.get("climb",0)*1.16
        p.turn_rate+=(yaw-p.turn_rate)*(1-math.exp(-dt*(9 if yaw else 16)))
        p.pitch_rate+=(pitch-p.pitch_rate)*(1-math.exp(-dt*(11 if pitch else 18)))
        p.heading=wrap(p.heading+p.turn_rate*dt)
        p.pitch=clamp(p.pitch+p.pitch_rate*dt,-1.47,1.47)
        p.speed+=((0 if brake else 136 if boost else 58)-p.speed)*min(1,8*dt)
        p.x,p.y,p.z=along(p,p.speed*dt)
        p.y=clamp(p.y,9,103)
        if p.y in (9,103) and not brake:
            p.pitch*=max(0,1-dt*4)
        r=math.hypot(p.x,p.z)
        boundary=getattr(self,"radius",RADIUS)
        if r>boundary:
            p.x,p.z=p.x*boundary/r,p.z*boundary/r
            outward=math.atan2(p.x,p.z)
            if math.cos(outward-p.heading)>0:
                offset=wrap(outward-p.heading)
                delta=.55*offset-math.copysign(math.pi,offset)
                begin_turn(p,delta,events)
                p.dot=along(p,120) if self.life==2 else None
                return
        p.safe=max(0,p.safe-dt)
        p.spin(dt,c.get("roll",0),events)
        p.cool-=dt
        if self.life==2:
            p.dot=next((m for m in self.mines if in_sights(p,m,12)),along(p,120))
            x,y,z=p.dot
            r=max(1,math.hypot(x,z)/RADIUS)
            p.dot=(x/r,clamp(y,18,90),z/r)
            return
        if c.get("fire") and p.cool<=0:
            end,_=self.firing_line(p)
            for offset in p.volley(events):
                dx,dy,dz=muzzle_offset(offset,p.roll,p.heading,p.pitch) if offset else (0,0,0)
                a=(p.x+dx,p.y+dy,p.z+dz)
                shot=self.thing("bolt",*a,life=.95,power=2 if p.level>=3 else 1,level=p.level)
                shot.velocity=tuple((b-v)*560/max(1,math.dist(a,end)) for v,b in zip(a,end))
                self.w.shots.append(shot)
        if c.get("bomb"):
            p.use_bomb(events,self)

    def volley(self,hair=False):
        h=self.head
        p=self.w.players[self.focus]
        d=max(1,math.dist(pos(p),pos(h)))
        width=self.w.round_number()
        for off in ((0,) if hair else [i*.17 for i in range(-width,width+1)]):
            a=math.atan2(p.x-h.x,p.z-h.z)+off
            speed=108 if hair else 130
            flat=math.hypot(p.x-h.x,p.z-h.z)/d*speed
            t=self.part("hair",*pos(h),2,8) if hair else self.thing("orb",*pos(h))
            t.velocity=(math.sin(a)*flat,(p.y-h.y)/d*speed,math.cos(a)*flat)
            t.life=4
            if not hair:
                self.w.foe_shots.append(t)

    def projectiles(self,dt,events):
        w=self.w
        defenders=w.players+getattr(self,"allies",[])
        for s in w.shots+w.foe_shots+[t for t in self.parts if t.role=="hair"]:
            if s.dead:
                continue
            start=pos(s)
            move=[v*dt for v in s.velocity]
            s.x,s.y,s.z=[a+b for a,b in zip(start,move)]
            s.life-=dt
            hits=[]
            # Wingman lasers are restricted to their assigned fighter.
            targets=self.parts if s.kind=="bolt" else defenders
            if hasattr(s,"assigned"):targets=(s.assigned,)
            for t in targets:
                if s.kind=="bolt" and (t.dead or not t.radius) or not getattr(t,"lives",1):
                    continue
                f=clamp(sum((v-a)*b for v,a,b in zip(pos(t),start,move))/max(.0001,sum(b*b for b in move)),0,1)
                if math.dist(pos(t),[a+b*f for a,b in zip(start,move)])<getattr(t,"radius",6):
                    hits.append((f,t))
            if hits:
                t=min(hits,key=lambda hit:hit[0])[1]
                s.dead=True
                if s.kind=="bolt":
                    self.hit(t,s.power,events)
                else:
                    self.hurt(t,events,getattr(s,"damage",11))
                if self.phase!="fight" or w.state!="fly":
                    return
            if s.life<=0:
                s.dead=True
        w.shots=[s for s in w.shots if not s.dead]
        w.foe_shots=[s for s in w.foe_shots if not s.dead]
        self.parts=[t for t in self.parts if not t.dead]

    def stalk(self,p,dt,events):
        h=self.head
        n=self.life
        t=self.clock
        self.swipe=0
        self.open=False
        self.mode="STALK"
        dx,dz=p.x-h.x,p.z-h.z
        distance=math.hypot(dx,dz)
        self.yaw=math.atan2(-dx,-dz)
        if n==4:
            if self.fire<=0:
                self.volley()
                self.fire=2.8
            return
        if n==2:
            if t<2.25:
                self.mode="AIM"
                h.y=31-3*t
            else:
                self.mode="POUNCE"
                if self.lock is None:
                    self.lock=p.dot or along(p,120)
                    self.takeoff=pos(h)
                    events.append(("roll",None))
                f=min(1,(t-2.25)/.55)
                h.x,h.y,h.z=[a+(b-a)*f for a,b in zip(self.takeoff,self.lock)]
                h.y+=math.sin(f*math.pi)*35
                if f>=1:
                    if self.lock in self.mines:
                        self.mines.remove(self.lock)
                        self.w.blasts.append([*self.lock,0,1.6])
                        events.append(("boom",None))
                        if not self.mines:
                            self.advance(events)
                            return
                    else:
                        self.hurt(p,events)
                    self.focus=(self.focus+1)%len(self.w.players)
                    self.clock=0
                    self.lock=None
            return

        speed=54
        side=math.sin(t*1.4)*19
        if n==8:
            f=t%5
            if f<2.15:
                self.mode="FLANK"
                # Chase the selected pilot's six rather than attaching to its camera.
                x=p.x-85*math.sin(p.heading)
                z=p.z-85*math.cos(p.heading)
                length=max(1,math.hypot(x-h.x,z-h.z))
                k=min(1,dt*215/length)
                h.x+=(x-h.x)*k
                h.z+=(z-h.z)*k
                h.y+=(p.y-h.y)*min(1,dt*4)
            elif f<2.8:
                self.mode="ROLL NOW" if f>2.34 else "POUNCE"
                if self.mark is None:
                    self.mark=pos(p)
                    self.takeoff=pos(h)
                k=(f-2.15)/.65
                h.x,h.y,h.z=[a+(b-a)*k for a,b in zip(self.takeoff,self.mark)]
                h.y+=28*math.sin(k*math.pi)
            elif self.mark is not None:
                if p.edge or p.rolling() or math.dist(pos(p),self.mark)>52:
                    self.stun=2.16
                    events.append(("clink",None))
                else:
                    self.hurt(p,events,21)
                self.mark=None
            else:
                self.mode="STUNNED" if self.stun else "RECOVER"
                # Overshoot on a miss, exposing the bell ahead of the pilot.
                h.x+=math.sin(p.heading)*dt*75
                h.z+=math.cos(p.heading)*dt*75
                h.y+=(35-h.y)*dt*2
        else:
            if n==6:
                speed=165 if t%5<3 else 0
                side=80 if speed else 0
                self.mode="RUSH" if speed else "RESTING"
            if n==7:
                speed=73
                if self.fire<=0:
                    self.volley()
                    self.fire=2.5
                self.flash=1.1 if self.fire<1.12 else 0
            if n in (1,9):
                self.side=1 if int(t/1.6)%2 else -1
                self.swipe=max(0,math.sin(math.pi*clamp((t%1.6-.72)/.8,0,1)))
                speed=109 if self.swipe>.2 else 63
                self.mode="SWAT" if self.swipe>.2 else "STALK"
            if n in (3,9):
                self.open=t%4>=2.25
                if not self.open and self.fire<=0:
                    self.volley(True)
                    self.fire=.74
            if n in (5,9) and t%2.6<dt:
                self.volley()
            if n==5:
                self.web=(t%4)/4
                if t%4>=4-dt:
                    for pilot in self.w.players:
                        if any(math.hypot(pilot.x-u.x,pilot.z-u.z)<30 for u in self.parts):
                            self.hurt(pilot,events)
            if n in (3,7,5) and distance<85:
                speed=-16
            if n in (1,9) and distance<44:
                speed=-12
            if n==6 and distance<54 and speed:
                side=135
            h.x+=(speed*dx-side*dz)*dt/max(1,distance)
            h.z+=(speed*dz+side*dx)*dt/max(1,distance)
            h.y+=(clamp(p.y+6,28,83)-h.y)*min(1,dt*1.7)
            for pilot in self.w.players:
                if math.dist(pos(h),pos(pilot))<23 and speed>0:
                    self.hurt(pilot,events)
            r=math.hypot(h.x,h.z)
            if r>RADIUS-12:
                h.x,h.z=h.x*(RADIUS-12)/r,h.z*(RADIUS-12)/r

        if n in (1,9):
            for sign in (-1,1):
                if n==1 and not any(t.side==sign for t in self.parts):
                    continue
                u=self.paw(sign)
                if sign==self.side and self.swipe>.25:
                    for pilot in self.w.players:
                        if math.dist(pos(pilot),u)<26:
                            self.hurt(pilot,events)
                if n==1:
                    target=next(t for t in self.parts if t.side==sign)
                    target.x,target.y,target.z=u
                    target.radius=0 if sign==self.side and self.swipe>.36 else 10
        if n in (3,6,7,8,9):
            u=self.weak
            u.x,u.y,u.z=h.x,h.y+(1 if n==3 else -9),h.z
            exposed=(n==3 and self.open or n==6 and not speed or
                     n==7 and self.flash>0 or n==8 and self.stun>0 or n==9)
            u.radius=11 if exposed else 0

    def paw(self,sign):
        h=self.head
        f=self.swipe if sign==self.side else 0
        x,z=sign*(27-20*f),-13-51*f
        sn,cs=math.sin(self.yaw),math.cos(self.yaw)
        return h.x+x*cs+z*sn,h.y-8,h.z+z*cs-x*sn

    def step(self,dt,commands,events):
        self.clock+=dt
        w=self.w
        if self.phase!="fight":
            if self.phase=="intro" and self.clock-dt<5.7<=self.clock:
                events.append(("bark",None))
            if self.clock>=(8.3 if self.phase=="intro" else 1.2):
                self.start(events)
            return
        self.fire-=dt*(1+.12*(w.round_number()-1))
        self.stun=max(0,self.stun-dt)
        for t in self.parts:
            t.flash=max(0,t.flash-dt)
        for p,c in zip(w.players,commands):
            if p.lives:
                p.wake.append((w.time-dt,pos(p),ship_pose(p),p.speed))
                self.fly(p,c,dt,events)
                p.move_bomb(dt,events)
                if self.phase!="fight" or w.state!="fly":return
        if self.phase!="fight":
            return
        live=[i for i,p in enumerate(w.players) if p.lives]
        if self.focus not in live:
            self.focus=live[0]
            self.mark=None
        if self.clock>self.next_focus and self.life not in (2,8):
            self.focus=live[(live.index(self.focus)+1)%len(live)]
            self.next_focus+=5
        self.stalk(w.players[self.focus],dt,events)
        h=self.head
        r=math.hypot(h.x,h.z)
        limit=getattr(self,"radius",RADIUS)+16
        if r>limit and self.life!=2:
            h.x,h.z=h.x*limit/r,h.z*limit/r
        if w.state=="fly" and self.phase=="fight":
            self.projectiles(dt,events)
