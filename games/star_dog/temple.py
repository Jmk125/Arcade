"""Temple of Fetch. Distances are arc length along each pilot's guided rail."""
import math
from itertools import combinations
from boneyard import capture

ENTRY=4800
HALL=11400
MAZE=22400
GATE=23500
LAYOUTS=tuple(combinations(range(6),3))
HOLD=1890
LAP=3240
ROOMS=("GAUNTLET","CATACOMBS","INFERNO","SENTINEL","FLOODED CRYPT","TREASURY")
TRAPS=(("gate","spikes","gate","beam","spikes","gate"),
       ("pillar","fall","beam","collapse","fall","pillar"),
       ("jet","pendulum","fall","jet","pendulum","jet"),
       ("pillar","beam","pillar","gate","pillar","spikes"),
       ("water","gate","rise","water","rise","gate"),
       ("rotor","laser","rotor","spikes","laser","rotor"))
RUN=4620
NAMES=("ANCIENT APPROACH","INNER TEMPLE","THE LABYRINTH","THE SHUFFLER")
HALLS=("HALL OF THE ANCIENTS","CHAMBER OF CHAINS","SUNKEN SANCTUARY","HALL OF GUARDIANS","CHAMBER OF LIGHT")
SIGNS=("SUN","MOON","STAR","BONE","EYE","PAW")
FORKS=(5720,7880,10040)

def key(pilots):
    return "fetch:"+"+".join(sorted(pilots))

def clamp(x):
    return max(0,min(1,x))

def door(i):
    return (i%3-1)*44,45-29*(i//3)

def choice(x,y):
    return (3 if y<30.5 else 0)+(0 if x<-22 else 2 if x>22 else 1)

def bank(p):
    return sum(d*math.sin(math.pi*clamp((p.z-z)/300)) for z,d in p.turns)

def pose(g,w):
    z,kind,x,y=g
    d=z-w.z
    if kind=="pendulum":
        a=.82*math.sin(w.time*1.8+z)
        return x+76*math.sin(a),98-76*math.cos(a)
    if kind=="rise":y=52*clamp(1-d/185)
    if kind=="laser":y=30+19*math.sin(w.time*2)
    if kind=="fall":
        y=18+72*clamp(d/190)
    if kind=="gate":
        y+=27*clamp(d/210)
    if kind=="spikes":
        y*=clamp(1.4-d/240)
    return x,y

def impact(g,w,x,y):
    _,kind,_,_=g
    u,v=pose(g,w)
    if kind=="rotor":
        a=w.time*1.6
        return abs(x*math.sin(a)-(y-30)*math.cos(a))<6
    if kind=="water":return abs(x-u)<21
    if kind=="rise":return abs(x-u)<13 and y<v+3
    if kind=="laser":return abs(y-v)<5
    if kind=="jet":return (x-u)*u>-900 and abs(y-v)<10
    if kind=="pillar":return abs(x-u)<12
    if kind=="collapse":return abs(x-u*(1-y/86))<11
    if kind=="beam":return abs(y-v)<10 and abs(x-u)<54
    if kind=="gate":return y>v-3
    if kind=="spikes":return y<v+3 and abs(x-u)<42
    if kind=="pendulum" and y>v and abs(x-u*(98-y)/(98-v))<5:return True
    return math.hypot(x-u,y-v)<16

class Mission:
    def __init__(self,w,thing):
        self.w,self.thing=w,thing
        self.seed=w.rng.randrange(len(LAYOUTS))
        self.broken=set()
        self.silence=self.quake=0
        self.holding=False
        self.tried=set()
        self.vaults=set()
        self.section=0
        self.gate=GATE
        self.escape=None
        self.end=GATE+LAP+RUN
        w.boss_at=self.end+600
        w.pending=[q for q in w.pending if q[0]<3900 and q[1]!="say"]
        self.fixed=[(3640,"beam",-32,21),(4040,"beam",34,42)]
        self.talk={60:("lucy","There! The lost Temple of Fetch!"),
            3740:("baxter","Are we seriously flying into that?"),
            ENTRY:("lucy","I smell something in here."),
            5330:("ollie","Pick a side. The rail takes the turn!"),
            6790:("penguin","Blast the cracked stone for treasure!"),
            HALL:("baxter","Those pillars are coming down!"),
            HALL+2200:("ollie","Watch the swing. Slip past the chains!"),
            HALL+6600:("lucy","The statues are shooting at us!"),
            HALL+8870:("penguin","Remember the three seals. Find their crystals!"),
            MAZE:("ollie","Six doors. Break all three power crystals!")}
        self.spawns=[]
        for p in w.players:
            p.path=0
            p.turns=[]
            p.branch=[]
            p.passage=None
        for i,f in enumerate(FORKS):
            self.fixed.extend([(f+520,"gate",0,32),(f+945,"spikes",0,27)])
            self.spawns.extend([(f+1330,"crack",0,30),(f+1860,"drone",25,23)])
        for i in range(5):
            start=HALL+2200*i
            for j in range(7):
                z=start+325+j*260
                side=(-1)**(j+i)
                kind=("collapse","pendulum","beam","pillar","fall")[i]
                x=side*(46,16,32,25,24)[i]
                self.fixed.append((z,kind,x,17+27*(j%2)))
                if i==3 or (i==0 and j%3==1):
                    self.spawns.append((z+120,"guardian",-side*39,19))
                elif j in (1,5):
                    self.spawns.append((z+120,"drone",-side*28,34))
            self.spawns.append((start+2120,("bone","bombs","poop","bone","smallbone")[i],0,28))

    def open_vault(self,t,events):
        f=min(FORKS,key=lambda v:abs(v+1330-t.z))
        self.vaults.add(f)
        for j,kind in enumerate(("smallbone","poop","bombs")):
            self.w.things.append(self.thing(kind,(j-1)*17,28,t.z+200,radius=11))
        events.append(("tip","Treasure room! Pick your prize!"))

    def enter(self,n):
        w=self.w
        self.section=n
        w.z=(0,ENTRY,MAZE,w.boss_at)[n]
        for p in w.players:p.z=w.z
        w.pending.clear()
        self.spawns=[s for s in self.spawns if s[0]>w.z]
        if n==2:
            self.talk[MAZE+115]=("penguin","Find: "+", ".join(SIGNS[i] for i in self.crystals if i not in self.broken))
            if len(self.broken)==3:
                self.silence=.8
                self.talk.pop(MAZE+115)
        if n==3:w.spawn_boss([])

    @property
    def crystals(self):
        return LAYOUTS[self.seed]

    def begin_passage(self,p,i):
        p.passage=i
        self.aim_passage(p,i)
        kinds=TRAPS[i]
        p.branch=[]
        for j,kind in enumerate(kinds):
            x=(-1)**j*24
            if kind=="gate":x=0
            p.branch.append((self.gate+350+225*j,kind,x,22+15*(j%2)))
        if len(self.broken)>=2:
            p.branch.extend([(self.gate+470,"collapse",-44,0),(self.gate+1370,"fall",39,0)])

    def place(self,i,role,x,y,offset,hp,r):
        gun=role in ("guardian","sentry","fighter")
        t=self.thing("turret",x,y,self.gate+offset,hp=hp,radius=r,
                     relic=role,passage=i,fire=.8 if gun else 999,home_x=x)
        self.w.things.append(t)
        return t

    def populate(self,i):
        for j in range(4+len(self.broken)):
            role=("sentry","rubble","sentry","fighter","rubble","guardian")[i]
            self.place(i,role,(-1)**j*34,16+28*(j%2),475+222*j,2,9)
        if i in self.crystals and i not in self.broken:
            for x,y in ((-35,20),(0,51),(35,20)):
                self.place(i,"relay",x,y,HOLD+142,3,10)
            self.place(i,"core",0,25,HOLD+179,10,15)
            for side in (-1,1):
                self.place(i,"guardian",side*52,43,HOLD+196,4,10)
        elif i not in self.tried:
            for x,kind in ((-30,"bone"),(0,"poop"),(30,"bombs")):
                self.w.things.append(self.thing(kind,x,28,self.gate+HOLD-36,radius=12,passage=i))
            self.place(i,"cache",0,34,HOLD+157,5,14)

    def shield(self,i):
        return sum(t.relic=="relay" for t in self.w.things if not t.dead and
                   getattr(t,"passage",None)==i and hasattr(t,"relic"))

    def strike(self,t,power,events):
        w=self.w
        i=t.passage
        if t.relic=="core" and self.shield(i):
            events.append(("clink",None))
            return True
        t.hp-=power
        t.flash=.12
        if t.hp>0:
            events.append(("chip",None))
            return True
        t.dead=True
        w.score+=150
        if t.relic!="core" or len(self.broken)<2:
            w.blasts.append([t.x,t.y,t.z,0,2.3 if t.relic=="core" else 1.2,None,i])
            events.append(("boom",None))
        if t.relic=="cache":
            for p in w.players:
                if p.lives and p.passage==i:
                    p.health=min(100,p.health+35)
                    p.bombs=min(5,p.bombs+1)
                    p.toast,p.timer="CACHE  +35  BOMB",2
            w.score+=500
        if t.relic!="core":return True
        self.broken.add(i)
        self.tried.add(i)
        w.score+=1200
        self.quake=1.1
        for q in w.things:
            if getattr(q,"passage",None)==i:q.dead=True
        w.foe_shots[:]=[s for s in w.foe_shots if getattr(s,"passage",None)!=i]
        self.save(2,events)
        if len(self.broken)==3:
            self.silence=.8
            self.last_core=t.x,t.y,t.z
            self.holding=True
            w.foe_shots.clear()
        else:
            events.extend([("rupture",None),("route_radio",("lucy","One down! Watch the ceiling!" if len(self.broken)==1 else "Two down! One more crystal!"))])
        return True

    def start_escape(self,events):
        w=self.w
        self.holding=False
        self.escape=w.z
        if hasattr(self,"last_core"):
            x,y,z=self.last_core
            w.blasts.append([x,y,z,0,4.8,"bomb"])
            for j in range(8):
                w.blasts.append([x+26*math.cos(j*.785),y+20*math.sin(j*.785),z-18,0,1.8])
        self.quake=1.4
        self.end=w.z+RUN
        w.boss_at=self.end+600
        self.clear_rooms()
        events.extend([("detonate",None),("route_radio",("ollie","Lucy! Those crystals held this place together!"))])
        self.talk.update({w.z+345:("lucy","Oh."),w.z+550:("baxter","OH?!?"),w.z+830:("penguin","EVERYBODY OUT!")})
        for j in range(16):
            self.fixed.append((w.z+390+246*j,("collapse","gate","fall","beam")[j%4],(-1)**j*(41 if j%4==0 else 16),31))
        for p in w.players:p.turns=[(w.z+250+640*j,(-1)**j) for j in range(6)]

    def clear_rooms(self):
        w=self.w
        w.things[:]=[q for q in w.things if not hasattr(q,"passage")]
        w.shots.clear()
        w.foe_shots.clear()
        for p in w.players:
            p.passage=None
            p.branch=[]
            p.bomb=None

    def tick(self,dt,events):
        self.quake=max(0,self.quake-dt)
        if self.silence:
            self.silence=max(0,self.silence-dt)
            if not self.silence:self.start_escape(events)
            return True
        if self.broken and not self.escape and self.section==2 and int(self.w.time/7)!=int((self.w.time-dt)/7):
            self.quake=.47
        if self.holding:
            active={p.passage for p in self.w.players if p.lives}
            self.holding=bool(active.intersection(self.crystals)-self.broken)
        return False

    def name(self):
        z=self.w.z
        if self.escape and z>=self.escape:return "ESCAPE  /  FULL THRUST"
        if HALL<=z<MAZE:return HALLS[int((z-HALL)//2200)]
        return NAMES[self.section]

    def save(self,n,events):
        self.section=n
        events.append(("checkpoint",dict(capture(self.w),seed=self.seed,broken=sorted(self.broken),tried=sorted(self.tried))))

    def nearby(self,p):
        z=self.w.z
        return [g for group in (self.fixed,p.branch) for g in group if -80<g[0]-z<550]

    def aim_passage(self,p,i):
        p.path=1 if i in (1,2,5) else -1
        p.turns=[(self.gate+(100,660,1160,2250)[j],p.path) for j in range(4)]

    def separate(self):
        z=self.w.z
        if self.w.players[0].passage is not None:return len({p.passage for p in self.w.players})>1
        return any(0<=z-f<1270 for f in FORKS) or self.section==2 and z>=self.gate and not self.escape

    def pass_gates(self,old,events):
        w=self.w
        if w.encounter:return
        z=w.z
        live=[p for p in w.players if p.lives]
        if old<ENTRY<=z:self.save(1,events)
        if old<MAZE<=z:self.save(2,events)
        for at,line in self.talk.items():
            if old<at<=z:events.append(("route_radio",line))
        for at,kind,x,y in self.spawns[:]:
            if at-420>z:continue
            self.spawns.remove((at,kind,x,y))
            if kind in ("guardian","crack"):
                t=self.thing("turret",x,y,at,radius=11,hp=3,fire=.75 if kind=="guardian" else 999,relic=kind)
                w.things.append(t)
            else:w.spawn(kind,dict(x=x,y=y),events)
        for f in FORKS:
            if f-420<z<f:
                for p in live:
                    side=1 if p.x>=0 else -1
                    p.turns=[(f+45,side),(f+765,-side)]
            if old<f<=z:
                for p in live:
                    p.path=1 if p.x>=0 else -1
                    p.turns=[(f+45,p.path),(f+765,-p.path)]
                    p.branch=[(f+402,"pillar",p.path*21,0),(f+683,"fall",-p.path*20,0)]
                    if abs(p.x)<6:p.hurt(9,events)
                events.append(("flyby",None))
        if not self.escape and 0<self.gate-z<420:
            for p in live:
                i=choice(p.x,p.y)
                self.aim_passage(p,i)
        if not self.escape and old<self.gate<=z:
            for p in live:
                i=choice(p.x,p.y)
                x,y=door(i)
                if abs(x-p.x)>19 or abs(y-p.y)>12:p.hurt(8,events)
                self.begin_passage(p,i)
            for i in sorted({p.passage for p in live}):self.populate(i)
            events.append(("ring",None))
        if not self.escape and old<self.gate+HOLD<=z:
            rooms={p.passage for p in live if p.lives}
            self.tried.update(rooms-set(self.crystals))
            self.holding=bool(rooms.intersection(self.crystals)-self.broken)
            if self.holding:events.append(("route_radio",("baxter","Blast the three gold relays, then the crystal!")))
        if not self.escape and old<self.gate+LAP-625<=z:
            self.clear_rooms()
            self.save(2,events)
            self.gate+=LAP
            self.end+=LAP
            w.boss_at+=LAP
            events.append(("route_radio",("penguin","Still glowing: "+", ".join(SIGNS[i] for i in self.crystals if i not in self.broken))))
        for p in live:
            for g in self.nearby(p):
                if old<g[0]<=z and impact(g,w,p.x,p.y):p.hurt(13,events)
        if self.escape and z<self.end:
            for p in live:
                p.boosting=True
                p.flow_offset+=.013*(z-old)
            if int(z/340)!=int(old/340):events.append(("rupture",None))
        if self.escape and old<self.end-280<=z:
            events.extend([("rupture",None),("route_radio",("baxter","Daylight! Punch it!"))])
        if z>=w.boss_at and w.state=="fly":
            self.save(3,events)
            w.spawn_boss(events)
