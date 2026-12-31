"""Mirage: canyon forks, moving sand and the guardian's lost pet."""
import math
import random
from catharsis import Court, pos, clamp
from boneyard import capture

NAMES=("GOLDEN EXPANSE","CANYON RUN","SANDSTORM","BENEATH THE SAND","THE COIL",
       "THE DEVOURER","ANUBARK","THE TITAN","JACKAL PURSUIT")
DURATIONS=(0,2,2,5,2,2,11,3,3,10)
RUINS=((-90,65),(88,66),(-68,-40),(70,-45))
FORKS=(650,1900,3150)
LANES=("CACHE","AMBUSH","SHORTCUT")


def key(pilots):
    return "mirage:"+"+".join(sorted(pilots))


class Mission:
    def __init__(self,w,thing):
        self.w,self.thing=w,thing
        self.seed=w.rng.randrange(2**30)
        self.enter(0)

    def enter(self,n):
        w=self.w
        self.section=n
        self.scene=self.elapsed=0
        self.gates=[]
        self.picks=[]
        self.branch=""
        w.encounter=w.boss=None
        w.pending,w.things,w.shots,w.foe_shots,w.blasts=[],[],[],[],[]
        for j,p in enumerate(w.players):
            p.x,p.y,p.z=(j*2-1)*10 if len(w.players)>1 else 0,26,0
            p.speed,p.vx,p.vy=90,0,0
            p.horizon=p.roll=p.roll_time=p.lean=p.cool=p.timer=0
            p.bomb=None
            p.boost,p.boost_locked=1,False
            p.safe=1 if n else 0
            p.lives=max(1,p.lives)
            p.health=100
        if n>=3:
            w.encounter=Battle(w,self.thing,n)
            return
        w.boss_at=(3350,4600,2280)[n]
        def add(z,kind,x,y=24):
            w.pending.append((z,kind,dict(x=x,y=y)))
        if n==0:
            for j in range(5):
                side=(-1)**j
                add(50+j*580,"turret",side*28)
                add(200+j*580,"drone",-side*24,31)
                add(290+j*580,"drone",side*8,26)
            add(180,"poop",-18)
            add(1380,"bone",12)
            add(2400,"poop",22,31)
        elif n==1:
            rng=random.Random(self.seed)
            order=list(LANES)
            rng.shuffle(order)
            for j,z in enumerate(FORKS):
                pair=[order[j],order[(j+1)%3]]
                rng.shuffle(pair)
                self.gates.append((z,"fork",pair))
                self.gates.append((z+590,"split",0))
                self.gates.append((z+910,"arch",rng.choice((-18,18))))
                add(z-250,"mine",rng.choice((-16,16)),26)
            self.gates.insert(0,(310,"arch",0))
        else:
            for j in range(7):
                x=(-1)**j*(15+j%3*7)
                self.gates.append((300+j*287,"beacon",x))
                if j in (1,3,5):
                    add(j*287-120,"drone",-x,26)
            add(1030,"bone",-16)
        w.pending.sort(key=lambda row:row[0])

    def center(self,z):
        x=65*math.sin(z/242)+29*math.cos(z/135)
        for at,side,_ in self.picks:
            x+=side*75*math.sin(math.pi*clamp((z-at)/960,0,1))**2
        return x

    def slope(self,z):
        return self.center(z+1)-self.center(z)

    def bend(self,z):
        if self.section!=1:return 0
        q=self.w.z
        return self.center(z)-self.center(q)-(z-q)*self.slope(q)

    def obstruction(self,shot,start,end):
        # Sweep in short steps so boosted shots cannot skip the narrow dividers.
        steps=max(1,math.ceil((end-start)/5))
        for i in range(steps+1):
            x,y,z=shot.at_z(start+(end-start)*i/steps)
            if abs(x)>=self.width(z):
                return x,y,z
            for gate,kind,arg in self.gates:
                if abs(gate-z)>18:continue
                if kind=="fork" and abs(x)<=8.5:
                    return x,y,z
                if kind=="split" and abs(gate-z)<=11 and abs(y-30)<=6.5:
                    return x,y,z
                if kind=="arch" and abs(gate-z)<=12:
                    dx=abs(x-arg)
                    if 23.5<=dx<=46.5 or (dx<=45.5 and y>=41):
                        return x,y,z

    def tick(self,dt,events):
        w=self.w
        if self.scene:
            n=self.section+1
            before=self.scene
            self.scene+=dt
            if n==6 and before<4<=self.scene:
                events.append(("thunder",None))
            if n==6 and before<9.3<=self.scene or n==9 and before<7.8<=self.scene:
                events.append(("bark",None))
            if self.scene>=DURATIONS[n]:
                if n==9:
                    w.state,w.end_wait="won",0
                    w.score+=6000+500*sum(p.lives for p in w.players)
                    events.append(("won",None))
                else:
                    self.enter(n)
                    data=capture(w)
                    data["seed"]=self.seed
                    events.append(("checkpoint",data))
            return True
        self.elapsed+=dt
        if (w.encounter and w.encounter.remaining<=0) or (not w.encounter and w.z>=w.boss_at):
            self.scene=.001
            events.append(("boom" if w.encounter else "ring",None))
            return True
        if self.section==2 and w.time%4.6<dt:
            events.append(("thunder",None))
        if self.section==1:
            for p in w.players:
                if p.lives and abs(p.x)>self.width(w.z)-3:
                    p.hurt(15,events)
                    p.x=math.copysign(self.width(w.z)-6,p.x)
        return False

    def width(self,z):
        return 57+10*math.cos(z/125)

    def pass_gates(self,old,events):
        w=self.w
        if self.section==1:
            for i in range(int(old//248)+1,int(w.z//248)+1):
                for p in w.players:
                    if p.lives and abs(abs(p.x)-34)<10 and abs(p.y-(85-(w.time*47)%95))<10:
                        p.hurt(15,events)
        for z,kind,arg in self.gates:
            if not old<z<=w.z:continue
            pilots=[p for p in w.players if p.lives]
            if not pilots:return
            if kind=="fork":
                # The lead surviving pilot picks the shared route.
                side=1 if pilots[0].x>=0 else -1
                self.branch=arg[int(side>0)]
                self.picks.append((z,side,self.branch))
                if self.branch=="SHORTCUT":
                    w.boss_at-=165
                elif self.branch=="CACHE":
                    w.spawn("bombs" if len(self.picks)==2 else "bone",dict(x=side*16,y=24),events)
                else:
                    for x in (-27,0,27):
                        w.spawn("drone",dict(x=x,y=32),events)
            for p in pilots:
                if kind=="fork":
                    clear=abs(p.x)>9
                elif kind=="split":
                    clear=abs(p.y-30)>8
                    if clear and p.y>30:
                        w.score+=250
                elif kind=="beacon":
                    clear=abs(p.x-arg)<21
                else:
                    clear=abs(p.x-arg)<23 and p.y<39
                if clear:
                    w.score+=100
                    events.append(("ring",None))
                else:
                    p.hurt(19,events)


class Battle(Court):
    stage=12

    def __init__(self,w,thing,n):
        super().__init__(w,thing)
        self.section=n
        self.phase="fight"
        self.fire=2
        self.next_focus=5
        self.mode=""
        self.beam=None
        self.broken=set()
        self.craters=[]
        self.ruined=set()
        self.chain=[]
        self.strike_at=(0,0)
        self.cycle=-1
        self.pursuit=0
        self.repel={}
        k=1 if len(w.players)==1 else 1.65
        def target(role,i,hp,r):
            u=self.part(role,0,40,0,round(hp*k),r)
            u.index=i
            u.size=r
            u.velocity=(0,0,0)
        if n in (3,4):
            for j in ((2,4,6) if n==3 else (2,4,6,8,10,12)):
                target("scale",j,22 if n==3 else 21,11)
        if n==5:
            for j in range(3):target("organ",j,30,10)
        if n==6:
            for j in range(4):target("obelisk",j,29,11)
        if n==7:
            for j in range(5):target("plate",j,24 if j<4 else 40,12)
        if n==8:target("mask",0,145,15)
        self.total=self.remaining=sum(u.hp for u in self.parts)
        self.position(w,0,[])

    def hit(self,u,power,events):
        if u.dead or not u.radius:return
        damage=min(power,u.hp)
        if u.role!="guardian":self.remaining-=damage
        u.hp-=damage
        u.flash=.1
        if u.hp:
            events.append(("chip",None))
        else:
            u.dead=True
            self.broken.add(u.index)
            self.w.blasts.append([*pos(u),0,1.7])
            self.w.score+=450
            self.w.kills+=1
            events.append(("boom",None))

    def aim_point(self,p,u):
        lead=min(.43,math.dist(pos(p),pos(u))/560)
        return tuple(a+v*lead for a,v in zip(pos(u),u.velocity))

    def fly(self,p,c,dt,events):
        super().fly(p,c,dt,events)
        if self.section==5 and not p.edge:
            d=max(1,math.hypot(p.x,p.z))
            strength=34 if not c.get("boost") else 6
            if self.repel.get(p,0)>self.clock:
                strength=-122
            p.x-=p.x/d*strength*dt
            p.z-=p.z/d*strength*dt
            if d<37 and strength>0:
                self.hurt(p,events,18)
                self.repel[p]=self.clock+.86

    def path(self,t):
        # Each link samples the same path at a delay, including the dive.
        if self.section==3:
            f=t-self.cycle*6.6
            x,z=self.strike_at
            return (x+60*math.sin((f-2.6)*.95),-20+119*math.sin(clamp((f-2.1)/3.3,0,1)*math.pi),
                    z+90*math.sin((f-2.65)*.84))
        a=t*.8
        coil=.5-.5*math.cos(t*.61)
        r=144-83*coil
        return (r*math.sin(a)+self.strike_at[0]*coil,45+27*math.sin(1.7*a),
                r*math.cos(a)+self.strike_at[1]*coil)

    def position(self,p,dt,events):
        n,t,h=self.section,self.clock,self.head
        if n in (3,4):
            if n==3 and int(t/6.6)!=self.cycle:
                self.cycle=int(t/6.6)
                scale=min(1,156/max(1,math.hypot(p.x,p.z)))
                self.strike_at=(p.x*scale,p.z*scale)
            if n==3:
                self.mode="DUST PLUME  /  BREAK AWAY" if t%6.6<2.1 else "HIT EXPOSED SCALES"
                if t%6.6>=5.5 and len(self.craters)<=self.cycle:
                    self.craters.append(self.path(t))
            else:
                if self.cycle<0:
                    self.cycle=0
                    self.strike_at=(p.x*.8,p.z*.8)
                self.mode="DODGE THE TAIL"
            if n==3 and 2.32<=t%6.6<2.32+dt:
                events.append(("thunder",None))
            self.chain=[self.path(t-j*.185) for j in range(16)]
            h.x,h.y,h.z=self.chain[0]
            b=self.chain[1]
            self.yaw=math.atan2(h.x-b[0],h.z-b[2])
            self.pitch=math.atan2(h.y-b[1],math.hypot(h.x-b[0],h.z-b[2]))
        elif n==5:
            h.x,h.y,h.z=0,6,0
            self.mode="BOOST OUT  /  SHOOT THE THROAT"
        elif n==6:
            h.x,h.y,h.z=0,36,78
            self.mode="BREAK THE FOUR OBELISKS"
        elif n==7:
            h.x,h.y,h.z=90*math.sin(t*.28),54+3*math.sin(t*4),43*math.cos(t*.46)
            self.mode="HIT KNEES, SHOULDERS AND CHEST"
            for j,(x,z) in enumerate(RUINS):
                if j not in self.ruined and math.hypot(h.x-x,h.z-z)<44:
                    self.ruined.add(j)
                    self.w.blasts.append([x,24,z,0,3])
                    events.append(("boom",None))
        else:
            self.mode="ROLL!" if t%4>3 else "DESTROY THE MASK"
            d=max(1,math.dist(pos(h),pos(p)))
            speed=152 if t%4>3 else 43 if d>90 else -32
            self.pursuit=math.atan2(p.x-h.x,p.z-h.z)
            h.x+=dt*(speed*math.sin(self.pursuit)+38*math.cos(t))
            h.z+=dt*(speed*math.cos(self.pursuit)+38*math.sin(t))
            h.y+=(clamp(p.y+12*math.sin(t*2),24,87)-h.y)*dt*2
        for u in self.parts:
            old=pos(u)
            j=u.index
            if u.role=="scale":
                u.x,u.y,u.z=self.chain[j]
                u.radius=u.size if u.y>7 else 0
            elif u.role=="organ":
                a=t*.66+j*math.tau/3
                u.x,u.y,u.z=24*math.sin(a),12,24*math.cos(a)
            elif u.role=="obelisk":
                u.x,u.y,u.z=(-117 if j%2 else 117),43,(-72 if j<2 else 112)
            elif u.role=="plate":
                u.x=h.x+(-1 if j%2 else 1)*(19 if j<2 else 34 if j<4 else 0)
                u.y=h.y+(-30+6*math.sin(t*4+j*math.pi) if j<2 else 22 if j<4 else 6)
                u.z=h.z-14
            elif u.role=="guardian":
                u.x,u.y,u.z=87*math.sin(t+j),28,87*math.cos(t+j)
            else:u.x,u.y,u.z=pos(h)
            if dt:u.velocity=tuple(clamp((a-b)/dt,-125,125) for a,b in zip(pos(u),old))

    def stalk(self,p,dt,events):
        t,n,h=self.clock,self.section,self.head
        self.position(p,dt,events)
        if n==6 and int(t/6)>int((t-dt)/6):
            u=self.part("guardian",0,25,0,4,9)
            u.index=100+int(t)
            u.velocity=(0,0,0)
        if self.fire<=0 and h.y>0:
            self.volley()
            self.fire=2.45 if n<6 else 1.9
        if n in (6,7):
            if t%5>=3.4 and self.beam is None:self.beam=pos(p)
            if t%5<3.4:self.beam=None
        for q in self.w.players:
            if not q.lives:continue
            if n in (3,4) and any(v[1]>0 and math.dist(pos(q),v)<20 for v in self.chain):
                self.hurt(q,events,21)
            if n==8 and math.dist(pos(q),pos(h))<27:self.hurt(q,events,22)
            if self.beam and t%5>4.45 and math.dist(pos(q),self.beam)<27:self.hurt(q,events,20)
            for u in self.parts:
                if u.role=="guardian" and math.dist(pos(q),pos(u))<22:self.hurt(q,events)
            if n in (5,6):
                for point in orbit(n,t):
                    if math.dist(pos(q),point)<13:self.hurt(q,events)


def orbit(n,t):
    for i in range(7):
        a=t*.89+i*math.tau/7
        r=68+25*math.sin(i+t*.6)
        yield r*math.cos(a),38+22*math.sin(a*2),r*math.sin(a)
