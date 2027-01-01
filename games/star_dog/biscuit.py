"""Biscuit Station: rail distances are shared; route choices belong to the pilot."""
import math
from boneyard import capture

START=(0,4000,9000,16100,21100,26200)
NAMES=("ORBITAL APPROACH","MAINTENANCE","BISCUIT FACTORY","GRAVITY FAILURE","VACUUM PACKAGING","TREAT TRAP")
DIVE=6470
FORK=4630
MERGE=6090
LAB=11100
TRAIN=12500
STOPS=((3480,"generator"),(8060,"lock"),(15600,"gravity"),(25450,"turbine"))
TARGETS={"generator":"BREAK GENERATORS","lock":"SHOOT DOOR CONTROL","gravity":"DISABLE THE CORE","turbine":"DESTROY TURBINES"}
PA=((160,"Attention. Unauthorized canine detected."),
    (3970,"Maintenance hatch open. Please wipe paws."),
    (6200,"Shaft ahead. This is not a dog park."),
    (9070,"Please refrain from consuming station inventory."),
    (12480,"Freight express. Next stop: obedience school."),
    (14500,"Inventory discrepancy. Missing biscuits: 47,382."),
    (17200,"Gravity offline. Crumbs are now airborne."),
    (19800,"Management has been notified."),
    (21250,"Initiating emergency vacuum packaging."),
    (24700,"Warning. Do not package the dog."))
RADIO=((2660,"ollie","Three generators. Watch the repair drones!"),
       (4400,"lucy","Left or right? Both smell amazing!"),
       (8770,"penguin","Three biscuits! Overload cracks red shields!"),
       (12150,"baxter","Hit a red shield to stun the whole patrol!"),
       (15750,"penguin","You just disabled artificial gravity!"),
       (16150,"baxter","Lucy, what are you doing?!"),
       (16550,"lucy","There are treats EVERYWHERE!"),
       (20650,"ollie","Vacuum's spooling up! Brace for suction!"),
       (23900,"baxter","Take out both turbines!"))
MACHINES=("roller","press","arm","oven","scanner","mixer","seal")
GATES=((4980,"fork"),(5300,"fork"),(5800,"fork"),(6860,"arc"),(7280,"fan"),(7660,"weld"),
       (8690,"ring"))+tuple((9380+j*304,k) for j,k in enumerate(MACHINES))+(
       (11700,"press"),(12100,"arm"),(13960,"oven"),(14300,"scanner"),(14700,"mixer"),
       (21440,"ring"),(22180,"fan"),(22900,"seal"),(23550,"ring"),(24350,"fan"))

def key(pilots):
    return "biscuit:"+"+".join(sorted(pilots))

def pose(w,p,z,kind):
    if kind=="fork":
        kind=("weld" if p.lane<0 else "arc") if z==5300 else ("fan" if p.lane<0 else "ring")
    t=w.time+z*.017
    if kind=="ring":return kind,34*math.cos(t),30+13*math.sin(t)
    if kind in ("fan","mixer"):return kind,t*(.77 if kind=="fan" else -1.14),0
    if kind in ("arc","scanner"):return kind,0,30+20*math.sin(t*1.6)
    if kind=="weld":return kind,46*math.sin(t),0
    if kind=="press":return kind,0,44+17*math.sin(2*t)
    if kind=="arm":return kind,44*math.sin(t),34+12*math.cos(t)
    if kind=="roller":return kind,0,30+10*math.sin(t)
    if kind=="seal":return kind,27*math.sin(t),0
    return kind,0,18+24*(.5+.5*math.sin(2*t))

def collision(w,p,z,kind):
    k,x,y=pose(w,p,z,kind)
    if k=="ring":return math.hypot(p.x-x,p.y-y)>24
    if k in ("fan","mixer"):
        r=math.hypot(p.x,p.y-30)
        a=math.atan2(p.y-30,p.x)-x
        return r<12 or abs(math.sin(a))*r<8
    if k in ("arc","scanner"):return abs(p.y-y)<5
    if k=="weld":return abs(p.x-x)<7
    if k=="press":return p.y>y-3
    if k=="arm":return abs(p.x-x)<12 and p.y>y-11
    if k=="roller":return abs(p.y-y)>13
    if k=="seal":return abs(p.x-x)>21
    return p.y<y

class Mission:
    def __init__(self,w,thing):
        self.w,self.thing=w,thing
        self.section=0
        self.lab=False
        self.holding=None
        self.message=""
        self.timer=0
        self.queue=[]
        w.boss_at=START[-1]
        w.pending=[]
        for p in w.players:
            p.lane=1
            p.turns=[]
            p.snacks=0
            p.sugar=0
        def add(z,k,x,y,hp=2,r=9):
            self.queue.append((z,k,x,y,hp,r))
        for j in range(8):
            add(650+300*j,"fighter",(-1)**j*(24+6*(j%3)),16+27*(j%2))
        # Keep the first three treats in each group on a flyable line.
        for at,x in ((1420,-16),(2700,16),(7440,9),(10240,12),(13500,-12)):
            for j in range(3):add(at+j*65,"biscuit",x,28,1,9)
        # Patrols intercept pilots immediately downstream of treat runs.
        for at,side in ((1670,1),(2950,-1),(4540,1),(7730,-1),(9520,1),
                        (10580,-1),(12260,1),(13780,-1),(15240,1),
                        (16820,-1),(17800,1),(19500,-1),(22200,1),(24000,-1)):
            add(at,"warden",side*16,30,14,11)
            for j in (-1,1):
                add(at+105+j*34,"sentry",-side*23,30+j*13,3,8)
        for at in (400,890,1950,2290,6180,8550,9120,10030,11110,11460,12820,14220):
            add(at,"sentry",(-1)**(at//10)*24,32,3,8)
        for x,y in ((-39,19),(0,46),(39,19)):add(3650,"generator",x,y,7,12)
        add(3670,"repair",25,48,3)
        add(8250,"lock",0,28,5,11)
        add(10860,"key",-48,43,3,8)
        for j in range(6):add(12850+j*170,"train",(-1)**j*34,18+22*(j%2),5,14)
        for j in range(4):add(13000+j*240,"guard",0,27,2)
        add(15780,"gravity",0,31,8,14)
        add(15760,"repair",-32,20,3)
        for j in range(17):add(16600+j*246,"crate",(-1)**j*(j*13%41),12+j*17%31,3,12)
        for j in range(7):add(21700+490*j,"barrier",0,30,3,18)
        for side in (-1,1):add(25620,"turbine",side*32,30,10,17)
        for j,z in enumerate((980,8720,15100,24200)):
            w.pending.append((z-420,"poop",dict(x=(-1)**j*23,y=30)))
        for z in (2240,6020,12450,18700,25980):add(z,"bone",22,29)
        for z in (4250,9210,11950,14850,16400,17300,18200,19100,20000,21800,23800,24900):
            for j in range(3):
                # A pilot holding the line through a triplet earns an overload.
                add(z+j*77,"biscuit",18*math.sin(z+j*.20),27+8*math.cos(z+j*.2),1,8)
        self.queue.sort()

    def enter(self,n):
        self.section=n
        w=self.w
        for p in w.players:p.z=START[n]
        w.pending=[q for q in w.pending if q[0]>w.z]
        self.queue=[q for q in self.queue if q[0]>w.z]
        if n==5:w.spawn_boss([])

    def name(self):
        if self.lab and LAB<=self.w.z<LAB+1100:return "RESTRICTED LAB"
        if TRAIN<=self.w.z<TRAIN+1450:return "FREIGHT EXPRESS"
        if DIVE<=self.w.z<DIVE+1200:return "VERTICAL SHAFT"
        return NAMES[self.section]

    def announce(self,text,events):
        self.message,self.timer=text,3.65
        events.append(("radio",None))

    def tick(self,dt,events):
        w=self.w
        self.timer=max(0,self.timer-dt)
        for p in w.players:p.sugar=max(0,p.sugar-dt)
        if self.holding and not any(not t.dead and getattr(t,"device",None)==self.holding for t in w.things):
            self.holding=None
            events.append(("ring",None))
        return False

    def destroyed(self,t,events):
        w=self.w
        if t.device=="key":
            self.lab=True
            self.announce("Restricted lab unlocked. Test subjects missing.",events)
            self.queue.append((LAB+670,"ultimate",0,29,1,14))
        if t.device=="train":
            w.things.append(self.thing("biscuit",t.x,t.y,t.z+25,radius=12))
        if t.device in ("gravity","generator","turbine"):
            events.append(("rupture",None))
            w.blasts.append([t.x,t.y,t.z,0,2.2])

    def snack(self,p,t,events):
        t.dead=True
        p.snacks+=1
        self.w.score+=100
        events.append(("pickup",None))
        if p.snacks>=3 or t.kind=="ultimate":
            p.snacks=0
            p.sugar=max(p.sugar,16 if t.kind=="ultimate" else 8)
            p.toast,p.timer="TREAT OVERLOAD",1.5
            events.append(("bark",None))

    def discharge(self,t,events):
        # Only an overloaded bolt can short the network. Missed treats never lock a gate.
        t.shield=False
        for other in self.w.things:
            if getattr(other,"device",None) in ("sentry","warden","guard","fighter") and abs(other.z-t.z)<350:
                other.stun=2.5
                other.fire=1
        events.append(("rupture",None))
        self.w.blasts.append([t.x,t.y,t.z,0,1.5])

    def move(self,t,dt,events):
        w=self.w
        d=t.z-w.z
        k=t.device
        if k in ("warden","sentry"):
            heavy=k=="warden"
            t.stun=max(0,t.stun-dt)
            if t.stun:return
            t.x=t.home+(9 if heavy else 17)*math.sin(t.t*1.8+t.base)
            t.y=t.base+6*math.sin(t.t*2)
            if 145<d<240 and t.t<4.2:
                t.z+=w.speed*dt*.64
            t.fire-=dt
            if t.fire<=0 and 72<d<306:
                w.throw(t,4)
                w.foe_shots[-1].skin=5
                t.fire=1.45 if heavy else 2.1
            return
        if k=="repair":
            t.x=t.home+13*math.sin(t.t*1.5)
            t.fire-=dt
            choices=[q for q in w.things if getattr(q,"device","") in ("gravity","generator") and not q.dead and q.hp<q.cap]
            t.link=min(choices,key=lambda q:q.hp) if choices else None
            if t.fire<=0 and t.link:
                t.link.hp+=1
                t.fire=1.3
        if k=="train":
            t.z+=24*dt
        if k=="crate":
            t.x=t.home+13*math.sin(t.t)
            t.y=t.base+8*math.cos(t.t*1.3)
        if k in ("fighter","generator","turbine","guard"):
            if t.stun:
                t.stun=max(0,t.stun-dt)
                return
            if k=="fighter":t.x=t.home+17*math.sin(t.t*1.5)
            if k=="guard":t.x=18*math.sin(t.t*2)
            t.fire-=dt
            if t.fire<=0 and 65<d<300:
                w.throw(t,6)
                t.fire=2.7 if k=="generator" else 1.9
                w.foe_shots[-1].skin=5

    def pass_gates(self,old,events):
        w=self.w
        if w.encounter:return
        z=w.z
        for n,at in enumerate(START[1:],1):
            if old<at<=z:
                self.section=n
                events.append(("checkpoint",capture(w)))
                if n==5:
                    w.things.clear()
                    w.shots.clear()
                    w.foe_shots.clear()
                    w.spawn_boss(events)
                    return
        for at,line in PA:
            if old<at<=z:self.announce(line,events)
        for at,who,text in RADIO:
            if old<at<=z:events.append(("route_radio",(who,text)))
        for at,k,x,y,hp,r in self.queue[:]:
            if at>z+465:continue
            self.queue.remove((at,k,x,y,hp,r))
            if self.lab and LAB<at<LAB+1100 and k=="sentry":continue
            if k in ("biscuit","ultimate","bone","poop"):
                obj=self.thing(k,x,y,at,radius=r)
            else:
                obj=self.thing("turret",x,y,at,device=k,hp=hp,cap=hp,radius=r,home=x,base=y,
                               fire=1+abs(x)*.02,link=None,stun=0,shield=k=="warden")
            w.things.append(obj)
        for stop,k in STOPS:
            if old<stop<=z and any(getattr(t,"device",None)==k and not t.dead for t in w.things):
                self.holding=k
        for p in w.players:
            if not p.lives:continue
            if z<FORK:p.lane=1 if p.x>=0 else -1
            p.turns=[(FORK+30,p.lane),(MERGE-420,-p.lane)] if z<START[4] else [(21500,1),(22400,-1),(23300,-1),(24300,1)]
            for at,k in GATES:
                if old<at<=z and not (self.lab and LAB<at<LAB+1100) and collision(w,p,at,k):
                    p.hurt(12,events)
            if self.section==4:
                p.boosting=True
                p.flow_offset+=.01*(z-old)

# Treat Trap. Auxiliary guns and repair units are optional, never part of boss HP.
def install(e):
    w=e.w
    e.tools=[]
    e.unfold=0
    for x,y in ((-36,-12),(-11,-12),(16,12)):
        e.part(x,y,6,"slider").radius=8
    if w.boss_round>=2:
        for role,x,y in (("hatch",33,-15),("mechanic",-43,17)):
            q=e.thing("target",x,31+y,e.head.z-16,role=role,hp=5,dx=x,dy=y,radius=8,
                      fire=1.4,link=None,slide=0)
            e.tools.append(q)
            w.things.append(q)

def mechanism(e,dt):
    w,h=e.w,e.head
    if w.boss_round<2:return
    phase=h.t
    e.unfold=min(1,phase*.55) if w.boss_round==3 else 0
    # Pause briefly at each socket, then swing both arms across one another.
    mix=(1+math.sin(phase*.92)*1.5)*.5
    f=max(0,min(1,mix))
    coords=((-36,-12),(-11,-12),(16,12))
    for j,q in enumerate(e.parts):
        x,y=coords[j]
        if j:
            u,v=coords[3-j]
            x+=(u-x)*f
            y+=(v-y)*f+(1 if j==2 else -1)*14*math.sin(f*math.pi)
        q.dx=x+(j-1)*13*e.unfold
        q.dy=y
        q.dz=-11
    for q in e.tools:
        if q.dead:continue
        q.x=h.x+q.dx+(12*math.sin(phase*1.5) if q.role=="mechanic" else 13*e.unfold)
        q.y=h.y+q.dy
        q.z=h.z-22
        q.fire-=dt
        if q.role=="mechanic":
            q.link=next((u for u in e.parts if not u.dead and u.hp<(6 if u.role=="slider" else 8)*e.mult),None)
            if q.link and q.fire<=0:
                q.link.hp+=1
                e.remaining+=1
                q.fire=1.45
        else:
            if w.boss_round==3 and q.fire<.6:q.role="cannon"
            if q.role=="cannon":
                q.slide=min(1,q.slide+dt*3)
                if q.fire<=0:
                    for offset in (-22,0,22):
                        w.throw(q,0,110)
                        w.foe_shots[-1].skin=5
                        w.foe_shots[-1].vx+=offset
                    q.fire=2.3

def tool_hit(e,q,power,events):
    if q.role=="hatch":
        q.role="cannon"
        q.fire=.6
        events.append(("clink",None))
        return True
    q.hp-=power
    q.flash=.13
    if q.hp<=0:
        q.dead=True
        e.w.blasts.append([q.x,q.y,q.z,0,1])
        e.w.score+=250
        events.append(("boom",None))
    else:events.append(("chip",None))
    return True
