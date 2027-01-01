"""Midnight Express. All cars and both pilots share the same pursuit clock."""
from math import sin, cos
from boneyard import capture

NAMES=("NEON HEIGHTS","MIDNIGHT EXPRESS","DRONE HANGAR","NIGHT OWL")
CARS=("REAR DEFENSE","CARGO","SHIELD GRID","DRONE HANGAR","REACTOR","LOCOMOTIVE")
ORDERS=("BREAK BOTH GUNS","CUT THE CLAMPS","FLANK BOTH EMITTERS","FIRE THROUGH OPEN DOORS","HIT THE LIT VENTS","DISABLE BOTH ENGINES")
PA=("Please remain seated while under attack.","Unsecured baggage is not our responsibility.",
    "Downtown service discontinued. We apologize.","Next stop... Central Station.",
    "Next stop... darkness.","I can hear your heartbeat, little dog.")
INTRO=((1400,"baxter","Something's been following us."),(2020,"lucy","I haven't seen anything."),
       (2600,"baxter","Exactly."),(3810,"ollie","Armored express! Get behind that train!"))
REVEAL=((3,"ollie","Well... that takes care of that."),(8,"penguin","Wait. What's in that last car?"),
        (17,"lucy","Oh, you've GOT to be kidding me."))
START=4800
COMMUTER_SPEED=55
CAR_SPACING=46
SIDELINE=52

def key(pilots):
    return "express_"+"_".join(pilots)

def rail(z):
    return 23*sin(z*.005),26+8*sin(z*.007)

class Mission:
    def __init__(self,w,thing):
        self.w,self.thing=w,thing
        self.section=self.car=0
        self.clock=self.crash=0
        self.parts=[]
        self.falls=[]
        self.tunnels=[]
        self.silence=False
        self.next_hazard=0
        w.boss_at=START+16000

    def enter(self,n):
        if not n:return
        w=self.w
        w.pending.clear()
        for p in w.players:p.z=START+(8000 if n==2 else 0)
        if n==3:
            self.section=n
            w.spawn_boss([])
        else:self.start(3 if n==2 else 0,[])

    def start(self,i,events):
        w=self.w
        self.car=i
        # Portals are world landmarks. A destroyed car never removes the roof.
        if i in (2,4):
            entrance=w.z+760
            self.tunnels.append((entrance,entrance+1050))
        self.clock=0
        self.shortcut=False
        self.gate=w.z+720 if i in (1,3,5) else None
        self.parts=[]
        self.next_fire=10
        self.next_hazard=w.z+(1150 if self.gate else 700)
        if i in (0,3):
            self.section=1+i//3
            events.append(("checkpoint",capture(w)))
        events.append(("radio",None))
        for side in (-1,1):
            t=self.thing("turret",0,30,w.z+390,device="train",side=side,
                         hp=(24,15,19,15,13,30)[i]*len(w.players),radius=0)
            self.parts.append(t)
            w.things.append(t)
        if i in (1,3,5):
            w.spawn("bone",dict(x=0,y=33),events)

    def distance(self):
        lead=min(5,(self.w.time-self.shortcut_time)*2) if self.shortcut else 0
        return 110+max(0,320-17*(self.clock+lead))

    def move(self,t,dt,events):
        i,k,a=self.car,t.side,self.clock
        t.z=self.w.z+self.distance()
        x,y=rail(t.z)
        t.x=x+k*(14,13,24,8,12,14)[i]
        t.y=y+(8*sin(1.6*a+k) if not i else 1)
        exposed=(i!=3 or a%6>2.5) and (i!=4 or (a+2*k)%8<4)
        if i==2:exposed=any(p.lives and k*(p.x-x)>14 for p in self.w.players)
        t.radius=10 if exposed and self.distance()<165 else 0

    def destroyed(self,t,events):
        if self.car==1:self.drop("crate",t.x,t.y,t.z)
        if all(q.dead for q in self.parts):
            w=self.w
            from rules import FULL
            for p in w.players:
                if p.lives:p.health=min(FULL,p.health+25)
            self.falls.append((w.time,*rail(t.z),t.z))
            events.append(("rupture",None))
            w.blasts.append([*rail(t.z),t.z,0,2.8])
            if self.car<5:self.start(self.car+1,events)
            else:
                self.crash=.001
                self.silence=True
                w.foe_shots.clear()
                w.shots.clear()
                for p in w.players:p.bomb=None

    def drop(self,kind,x,y,z):
        self.falls.append((self.w.time,x,y,z,kind))

    def tick(self,dt,events):
        w=self.w
        if w.encounter or not self.section:return False
        a=self.clock
        self.clock+=dt
        if self.car==0 and a<6:
            for p in w.players:p.safe=max(p.safe,.1)
        if self.crash:
            old=self.crash
            self.crash+=dt
            self.silence=True
            for at,who,line in REVEAL:
                if old<at<=self.crash:events.append(("route_radio",(who,line)))
            for at in (1.8,11,13,15):
                if old<at<=self.crash:events.append(("rupture",None))
            if self.crash>=20:
                self.silence=False
                self.section=3
                self.crash=0
                events.append(("checkpoint",capture(w)))
                w.spawn_boss(events)
            return True
        self.tunnels=[pair for pair in self.tunnels if pair[1]>w.z-180]
        if a<7<=self.clock and self.car not in (0,3):
            for side in (-1,1):
                w.spawn("drone",dict(x=side*23,y=23+side*9),events)
        if a>=self.next_fire:
            self.next_fire=a+(2.8,5,4,6,3,2.4)[self.car]
            if self.car==3:
                for side in (-1,1):w.spawn("drone",dict(x=side*32,y=38),events)
            else:
                for q in self.parts:
                    if not q.dead and q.z-w.z<270:w.throw(q,4)
        return False

    def pass_gates(self,old,events):
        w=self.w
        if not self.section:
            for at,who,line in INTRO:
                if old<at<=w.z:events.append(("route_radio",(who,line)))
            if w.z>=START:self.start(0,events)
            return
        if self.gate and old<self.gate<=w.z:
            # Both pilots benefit if either takes the opening through the building.
            if any(p.lives and abs(p.x-41)<13 and 19<p.y<45 for p in w.players):
                self.shortcut=True
                self.shortcut_time=w.time
                events.append(("tip","SHORTCUT!  +500"))
                events.append(("ring",None))
                w.score+=500
        if self.gate and w.z>self.gate+390:self.gate=None
        if w.z>=self.next_hazard:
            self.next_hazard=w.z+900
            k=("sign","crate","commuter","support","arc","commuter")[self.car]
            if k=="commuter":
                side=(-1)**int(self.clock/6)
                self.drop(k,side*SIDELINE,30,w.z+515)
            else:self.drop(k,w.x,30,w.z+410)
        for obj in self.falls[:]:
            stamp,x,y,z,*kind=obj
            if kind==["commuter"]:
                front=z-COMMUTER_SPEED*(w.time-stamp)
                if front+3*CAR_SPACING<w.z-80:self.falls.remove(obj)
                elif front-20<=w.z<=front+2*CAR_SPACING+22:
                    for p in w.players:
                        if p.lives and abs(p.x-x)<15 and abs(p.y-y)<12:p.hurt(12,events)
            elif z<w.z-70:self.falls.remove(obj)
            elif kind and old<z<=w.z:
                k=kind[0]
                for p in w.players:
                    if not p.lives:continue
                    hit=(p.y>36 if k=="sign" else p.y<24 if k=="arc" else
                         abs(p.x-x)<9 if k=="support" else
                         abs(p.x-x)<13 and abs(p.y-y)<12)
                    if hit:p.hurt(12,events)
