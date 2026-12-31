"""Alternate Crumb Belt ending through the seven portals."""
import math
import crumb

PORTALS=tuple((crumb.END+460+295*j,x,y) for j,(x,y) in enumerate(
    ((-21,28),(18,42),(33,18),(-13,15),(-36,38),(14,45),(0,26))))
RING_KICKS=(70,10,14,18,22,26,30)
EXTRA=PORTALS[-1][0]-crumb.END+650
DRIFT=tuple((370+210*j,x,y) for j,(x,y) in enumerate(
    ((-26,35),(12,16),(36,41),(5,32),(-31,18),(-9,45),(30,21),
     (0,18),(-37,40),(13,44),(33,20),(-17,14),(-28,37),(0,28))))


def debris(i):
    _,x,y=DRIFT[i]
    for sign in (-1,1):
        yield x+sign*45,y,25
        yield x+sign*8,y+sign*36,17


class Rift:
    def __init__(self):
        self.phase="approach"
        self.count=0
        self.clock=self.flash=self.grace=0.
        self.total=self.hp=0
        self.shields=3
        self.saved=False
        self.rock_shield=False
        self.drift=0

    @property
    def in_undertow(self):
        return self.phase in ("jump","drift","fight","escape")

    @property
    def slipstream(self):
        return self.phase=="jump" or (self.phase=="chain" and self.count>0)

    def speed(self,want):
        if self.phase=="chain" and self.count:
            return want+sum(RING_KICKS[:self.count])
        if self.phase=="jump":return 395
        if self.phase=="drift":return want+26
        if self.phase=="fight":return 90
        return want

    def begin(self,w,phase,events):
        self.phase=phase
        self.clock=0
        self.flash=.62
        w.shots.clear()
        w.foe_shots.clear()
        w.things.clear()
        for p in w.players:p.bomb=None
        if phase=="jump":
            w.pending.clear()
            events.extend([("rupture",None),("route_radio",("baxter","Lucy! The whole pack is getting pulled in!"))])
        elif phase=="drift":
            self.origin=w.z
            events.extend([("sonar",None),("route_radio",("penguin","These rocks... they're dreaming too."))])
        elif phase=="fight":
            call=(w.who,"It's shielding its eyes! Wait for an opening!") if self.rock_shield else (
                "bogey","Bogey here! Shoot the eyes, not my ship!")
            events.extend([("thunder",None),("route_radio",call)])
            self.armor=12 if sum(bool(p.lives) for p in w.players)==1 else 17
            self.hp=self.total=6*self.armor
            self.window=-1
            self.fire=2.6
            self.volley=0
            self.hull=self.thing("target",0,20,w.z+124,
                                 role="shield" if self.rock_shield else "captive",
                                 radius=17 if self.rock_shield else 11,rift=True)
            self.eyes=[self.thing("target",0,40,w.z+168,role="eye",radius=0,rift=True) for _ in range(2)]
            w.things.extend([self.hull,*self.eyes])
            self.pose(w)
        elif phase=="escape":
            w.score+=5000
            if self.rock_shield:
                events.append(("route_radio",(w.who,"The way home is clear. Take us out!")))
            elif self.saved:
                w.score+=1000
                events.extend([("rescue_bogey",None),("route_radio",("bogey","I'm free! Bogey, reporting for duty!"))])
            else:
                events.append(("route_radio",("bogey","Squid down. My ship is gone. Try again next flight!")))
            events.append(("detonate",None))
            w.complete_flight(events)
            for j in range(10):
                w.blasts.append([self.x+42*math.sin(j*3),self.y+25*math.cos(j*4),w.z+166+j*4,0,1.6])

    def pose(self,w):
        t=self.clock
        self.x=23*math.sin(t*.62)
        self.y=38+6*math.sin(t*1.22)
        self.hull.x=self.x+20*math.sin(t*1.58)
        self.hull.y=self.y-21+15*max(0,math.sin(t*1.58))**3
        self.hull.z=w.z+128
        window=int((t-1.6)//3)
        if self.rock_shield:
            # The shield crosses the open eye, then drops below both firing lanes.
            phase=math.tau*(t-1.6)/6
            self.hull.x=self.x-18*math.cos(phase-.47)
            self.hull.y=self.y-29*math.sin(phase-.47)**2
        if window!=self.window:
            self.window=window
            self.exposed=self.armor
        for j,eye in enumerate(self.eyes):
            eye.x=self.x+(2*j-1)*20
            eye.y=self.y
            eye.z=w.z+163
            eye.radius=9 if window>=0 and window%2==j and (t-1.6)%3<2.45 and self.exposed else 0

    def hit(self,w,t,power,events,shooter):
        if self.phase!="fight" or not t.radius:return False
        if t is self.hull:
            if self.rock_shield:
                if t.flash<=0:
                    events.append(("clink",None))
                    w.blasts.append([t.x,t.y,t.z-15,0,.35])
                    t.flash=.12
                return True
            if self.grace<=0:
                self.grace=1.25
                self.shields-=1
                events.append(("hurt",None))
                if not self.shields:
                    t.radius=0
                    t.dead=True
                    w.blasts.append([t.x,t.y,t.z,0,1.4])
                    events.extend([("boom",None),("route_radio",("bogey","I'm ejecting! Finish that thing!"))])
                elif self.shields==1:
                    events.append(("route_radio",("bogey","Last shield! Keep your shots on the eyes!")))
                else:events.append(("route_radio",("bogey","Watch your fire! That's my cockpit!")))
            return True
        power=min(power,self.exposed)
        self.exposed-=power
        if not self.exposed:t.radius=0
        self.hp=max(0,self.hp-power)
        t.flash=.12
        events.append(("chip",None))
        if not self.hp:
            self.saved=not self.rock_shield and self.shields>0
            w.kills+=1
            self.begin(w,"escape",events)
        return True

    def step(self,w,old,dt,events,thing):
        self.thing=thing
        self.clock+=dt
        self.flash=max(0,self.flash-dt)
        self.grace=max(0,self.grace-dt)
        if self.phase=="approach" and old<crumb.END<=w.z:
            self.phase="chain"
            events.append(("route_radio",("ollie","Seven strange portals. Can we link them all?")))
        if self.phase=="chain":
            z,x,y=PORTALS[self.count]
            if old<z<=w.z:
                through=[p for p in w.players if p.lives and math.hypot(p.x-x,p.y-y)<13]
                if not through:
                    skip=PORTALS[-1][0]-z
                    w.pending=[(at-skip,k,data) for at,k,data in w.pending]
                    w.boss_at-=skip
                    self.phase="miss"
                    self.clock=0
                    events.append(("clink",None))
                else:
                    self.count+=1
                    self.flash=.27
                    w.score+=200
                    # Apply just the new link immediately, independent of throttle easing.
                    w.speed+=RING_KICKS[self.count-1]
                    for p in w.players:p.speed=w.speed
                    events.append(("ring",None))
                    if self.count==len(PORTALS):
                        self.begin(w,"jump",events)
                        return True
            return False
        if self.phase in ("approach","miss","done"):return False
        if self.phase=="jump":
            if self.clock>3.2:self.begin(w,"drift",events)
        elif self.phase=="drift":
            self.drift=w.z-self.origin
            for j,(z,x,y) in enumerate(DRIFT):
                if old<self.origin+z<=w.z:
                    for p in w.players:
                        if not p.lives:continue
                        if math.hypot(p.x-x,p.y-y)<12:
                            w.score+=200
                            p.health=min(100,p.health+5)
                            events.append(("ring",None))
                        elif any(math.hypot(p.x-u,p.y-v)<r+2 for u,v,r in debris(j)):
                            p.hurt(14,events)
            if self.drift>DRIFT[-1][0]+340:self.begin(w,"fight",events)
        elif self.phase=="fight":
            self.pose(w)
            if self.clock-dt<5.5<=self.clock:
                events.append(("route_radio",("ollie","Roll through the rocks! Save your bombs!")))
            for t in w.things:t.flash=max(0,t.flash-dt)
            self.fire-=dt
            if self.fire<=0:
                targets=[p for p in w.players if p.lives]
                if not targets:return True
                p=targets[self.volley%len(targets)]
                side=(-1)**self.volley
                x,y,z=self.x+side*47,self.y+11,w.z+148
                for j in ((-1,0,1) if self.hp<self.total/2 else (0,)):
                    rock=thing("thrown",x,y,z,radius=8)
                    rock.vx,rock.vy,rock.vz=(p.x+24*j-x)/1.22,(p.y-9*j-y)/1.22,-32
                    rock.life=3
                    w.foe_shots.append(rock)
                self.volley+=1
                events.append(("flyby",None))
                self.fire=1.7 if self.hp<self.total/2 else 2.1
        return True
