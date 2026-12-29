'''Secret exit selection and isolated, non-lethal bonus game simulation.'''
import math
from types import SimpleNamespace as Obj

NAMES = ("STARLIGHT DETOUR","MOON BOUNCE","MONEY TRUCK","BOWLING ALLEY",
         "PAPER FACTORY","ROOFTOP RUN","GHOST TOWN","TREASURE COAST",
         "PINBALL PARADISE","WARP ZONE")
WEIGHTS = (15,13,13,12,12,10,9,8,6,2)
HINTS = ("FOLLOW THE GEMS / 20 FOR A BIKE","A JUMP / A AGAIN TO FLIP / CATCH STARS",
         "CHASE THE CASH / JUMP TIRES AND CRATES","STEER INTO PINS / CHAIN STRIKES",
         "X / B THROW LEFT / RIGHT / HIT SWITCHES",
         "A JUMP GAPS / TAKE THE HIGH ROOFS",
         "Y REVEAL / X OR B THROW AT GHOSTS","A HOP GAPS / X OR B OPEN CHESTS",
         "BOUNCE INTO DELIVERY TO START MULTIBALL",
         "A JUMP / COLLECT 8 BIKE PARTS ACROSS RUNS")
GOALS = (20,10,12,65,8,10,7,8,8,7)
SECONDS = (1200/139,18,19,19,20,20,21,20,21,18)
WIDTH = 480


def choose(rng, previous=-1):
    weights = [w if i!=previous else 0 for i,w in enumerate(WEIGHTS)]
    return rng.choices(range(len(weights)),weights)[0]


def begin(g,index=None,practice=False):
    index = choose(g.rng,g.last_stage) if index is None else index
    g.practice=practice
    g.last_stage=index
    g.detour=0.
    g.detour_count=0
    g.stage=Stage(g,index)
    g.events.clear()
    g.emit("cheer")


class Stage:
    def __init__(self,g,index):
        self.index=index
        self.time=0.
        self.duration=SECONDS[index]
        self.start_score=sum(r.score for r in g.riders)
        self.items=[]
        self.shots=[]
        self.pilots=[]
        self.groups={}
        self.letters=set()
        self.multi=self.reveal=self.open=0
        self.message=""
        self.flash=0
        self.speed=116
        self.truck=240
        self.first_contact={}
        self.multiball_started=False
        self.result=None
        self.entry=[(r.u,r.lead,r.down,r.safe,r.air,r.z,r.launch,r.trick,r.bell) for r in g.riders]
        for r in g.riders:
            r.air=r.z=r.down=r.safe=0
            r.bell=0
            r.launch=r.trick=False
            self.pilots.append(Obj(x=240 if len(g.riders)==1 else 218+44*r.number,
                y=209,z=0,vz=0,dx=0,stun=0,cool=0,flip=False,combo=0))
        if index==0:return
        rng=g.rng
        def put(kind,x,at,**kw):
            self.spawn(kind,x,208-at*self.speed,**kw)
        if index==1:
            for i in range(40):
                at=1.5+i*.4
                put("star",240+int(92*math.sin(i*.45)),at,h=(0,29,54,29)[i%4])
                if i%6==1:put("crater",rng.randint(150,330),at-.35)
        if index==2:
            self.lanes=[240]+[rng.choice((132,186,240,294,348)) for _ in range(23)]
            self.next_drop=.3
        if index==3:
            for i in range(7):
                center=rng.randint(168,312)
                for row in range(4):
                    for j in range(row+1):
                        put("pin",center+(j-row/2)*16,1.6+i*2.1+row*.145,group=i)
            for i in range(100):
                put("pin",159+i%10*18,16+i//10*.15,group=7)
        if index in (4,6,7):
            for i in range(26):
                at=1.6+i*.69
                x=(64 if i%2==0 else 416)
                if index==4:
                    kind=("switch","target","vault","target","target")[i%5]
                    if i%4==2:put("roller",rng.choice((144,240,336)),at)
                    if i%6==4:put("press",rng.choice((144,240,336)),at)
                elif index==6:
                    kind="specter" if i==23 else "hidden" if i%3==1 else "ghost"
                else:
                    kind="chest"
                    if i%3==1:put("tentacle",rng.choice((163,316)),at)
                    if i%6==3:put("gap",rng.choice((163,316)),at)
                put(kind,x,at,group=i//2)
            if index==7:
                for i in range(7):
                    x=rng.choice((163,316))
                    put("map",x,1+i*2.6)
                    put("ruby",x,1.48+i*2.6)
        if index==5:
            for i in range(10):
                at=1.65+i*1.8
                put("gap",240,at)
                put("awning",168,at-.32)
                put("sign",168,at+.34)
                put("ledge",168,at+.47)
                put("star",315,at+.6)
                put("ruby",168,at+.60)
        if index==8:
            for i in range(24):
                put("letter",240+int(73*math.sin((i%8)*.81)),1.5+i*.74,group=i%8)
                put("bumper",rng.choice((120,360)),1.6+i*.74)
                if i%2:put("gate",240,1.92+i*.74)
        if index==9:
            for i in range(41):
                put("part" if i%6==3 else "ruby",240+round(98*math.sin(i*.52)),1.6+i*.38)
                if i%5==2:put("glitch",rng.randint(145,340),1.8+i*.38)

    def spawn(self,kind,x,y,h=0,group=0,dx=0,dy=0):
        self.items.append(Obj(kind=kind,x=x,y=y,h=h,group=group,dx=dx,dy=dy,
                              gone=False,fall=0,owner=None,base=x))

    def action(self,g,r,key):
        p=self.pilots[r.number]
        if p.stun:return
        if key=="hop":
            if not p.z and not p.vz:
                p.vz=178 if self.index==1 else 234
                g.emit("hop")
            elif self.index==1:p.flip=True
        elif key=="bell" and self.index==6 and not r.bell:
            self.reveal=2.2
            r.bell=2.6
            g.emit("bell")
        elif key in (-1,1) and self.index in (4,6,7) and p.cool<=0:
            self.shots.append(Obj(x=p.x,y=p.y-12,dx=key*590,owner=r.number))
            p.cool=.17
            g.emit("throw")

    def say(self,msg):
        self.message,self.flash=msg,.85

    def points(self,g,i,value,msg="",coin=True):
        g.riders[i].score+=value
        if coin:g.wallet+=1
        if msg:self.say(msg)
        g.emit("catch")

    def hit(self,g,a,i):
        k=a.kind
        p=self.pilots[i]
        if k=="pin":
            if a.fall:return
            a.fall=.065
            a.owner=i
            self.groups[a.group]=self.groups.get(a.group,0)+1
            n=self.groups[a.group]
            self.first_contact.setdefault(a.group,self.time)
            if n==(100 if a.group==7 else 10):
                spare=self.time-self.first_contact[a.group]>.4
                msg="MEGA STRIKE!" if n==100 else "SPARE!" if spare else "STRIKE!"
                self.points(g,i,100 if spare else 200,msg)
            self.points(g,i,10,coin=n%10==0)
        else:
            a.gone=True
            if k=="map":
                self.say("X MARKS THE RUBY")
            if k=="switch":
                self.open=3
                self.say("VAULT OPEN")
            if k in ("hidden","ghost","specter"):
                self.groups[a.group]=self.groups.get(a.group,0)+1
                if self.groups[a.group]==2:self.points(g,i,150,"HOUSE CLEARED!")
            if k=="letter":
                self.letters.add(a.group)
                if len(self.letters)==8 and not self.multiball_started:
                    self.multiball_started=True
                    self.multi=6
                    self.say("MULTIBALL!")
                    for j in range(18):self.spawn("silver",135+j%6*42,-j*20,dx=100*(-1)**j)
            if k=="part" and not g.practice and g.parts<8:
                g.parts=min(8,g.parts+1)
                if g.parts==8 and g.paint!=4:
                    g.paint=4
                    for rider in g.riders:rider.paint=4
                    self.say("GALAXY RIDER!")
                else:self.say("BIKE PART %d/8"%g.parts)
            value={"case":600,"specter":500,"vault":250,"ruby":125,"sign":150,"part":200,"chest":125}.get(k,50)
            self.points(g,i,value,"JACKPOT!" if k in ("case","specter") else "")
        g.detour_count+=1

    def update(self,g,dt,steer):
        self.time+=dt
        self.flash=max(0,self.flash-dt)
        self.multi=max(0,self.multi-dt)
        self.open=max(0,self.open-dt)
        self.reveal=max(0,self.reveal-dt)
        g.detour+=self.speed*dt
        if self.index==2:
            j=int(self.time)
            self.truck=self.lanes[j]+(self.lanes[j+1]-self.lanes[j])*min(1,(self.time-j)*1.7)
            if self.time>=self.next_drop and self.time<17.6:
                n=round(self.next_drop/.47)
                self.spawn("case" if n==35 else ("cash","cash","tire","cash","crate")[n%5],
                           self.truck,78,dx=g.rng.choice((-30,0,30)))
                self.next_drop+=.47
        for i,(p,(x,y)) in enumerate(zip(self.pilots,steer)):
            r=g.riders[i]
            r.bell=max(0,r.bell-dt)
            p.cool=max(0,p.cool-dt)
            p.stun=max(0,p.stun-dt)
            if p.stun:x=y=0
            r.lean=x
            push=0
            if self.index==4 and p.z<5:
                direction=1 if 194<p.x<287 else -1
                p.y=max(130,min(238,p.y+direction*dt*32))
                push=24*math.sin(self.time*3)
            p.x=max(104,min(376,p.x+(x*200+p.dx+push)*dt))
            p.dx*=max(0,1-5*dt)
            p.y=max(130,min(238,p.y-y*130*dt))
            gravity=230 if self.index==1 else 345 if self.index==9 and int(self.time/3)%2 else 670
            if p.z or p.vz:
                p.vz-=gravity*dt
                p.z=max(0,p.z+p.vz*dt)
                if not p.z:
                    p.vz=0
                    if not p.flip:p.combo=0
                    if p.flip:
                        p.combo=min(4,p.combo+1)
                        self.points(g,i,40*p.combo,"FLIP X%d"%p.combo,False)
                        p.flip=False
            if self.index==7 and 210<p.x<270 and p.z<5:
                p.x=205 if p.x<240 else 275
                p.stun=.24
        for a in self.items:
            a.y+=(self.speed+a.dy)*dt
            a.x+=a.dx*dt
            if a.kind=="target":a.x=a.base+30*math.sin(self.time*4+a.group)
            if a.kind=="glitch":a.x=a.base+int(28*math.sin(self.time*6))
            if a.kind=="tire":a.h=abs(14*math.sin(self.time*8))
            if a.kind=="silver" and not 100<a.x<380:a.dx*=-1
            if a.fall:
                a.fall-=dt
                if a.fall<=0:
                    a.gone=True
                    for b in self.items:
                        if b.kind=="pin" and b.group==a.group and not b.gone and not b.fall and abs(a.x-b.x)<21 and 0<a.y-b.y<20:
                            self.hit(g,b,a.owner)
        for shot in self.shots:
            shot.x+=shot.dx*dt
            for a in self.items:
                if a.gone or abs(a.x-shot.x)>21 or abs(a.y-shot.y)>21:continue
                if (a.kind=="hidden" and not self.reveal) or (a.kind=="vault" and not self.open):continue
                if a.kind in ("ghost","hidden","specter","switch","target","vault","chest"):
                    self.hit(g,a,shot.owner)
                    shot.x=-100
                    break
        self.shots=[b for b in self.shots if 0<b.x<WIDTH]
        for a in self.items:
            if a.gone or a.fall or a.y<90:continue
            k=a.kind
            if k in ("ghost","hidden","specter","target","switch","vault","chest"):continue
            for i,p in enumerate(self.pilots):
                w=145 if k=="gap" and self.index==5 else 45 if k in ("gap","sign","awning","roller","ledge","press") else 19
                if abs(p.y-a.y)>15 or abs(p.x-a.x)>w or p.stun:continue
                if k in ("gap","roller","glitch","tentacle","crate","tire","ledge","press"):
                    if k=="press" and math.sin(self.time*5)<0:continue
                    if p.z<13:
                        p.stun=.48
                        p.combo=0
                        self.say("STUMBLE!")
                    continue
                if k=="awning" or k=="crater":
                    if p.z<8:
                        p.vz=353 if k=="awning" else 205
                        a.gone=True
                    break
                if k=="bumper":
                    p.dx=500 if p.x<240 else -500
                    self.say("BOUNCE!")
                if k=="gate":
                    p.dx=185*math.cos(self.time*6)
                    self.points(g,i,50,"SPIN!",False)
                if k=="star" and self.index==1 and abs(p.z-a.h)>26:continue
                if k=="sign" and p.z<10:continue
                if k=="ruby" and self.index==5 and p.z<10:continue
                self.hit(g,a,i)
                break
        self.items=[a for a in self.items if not a.gone and a.y<302]

    def finish(self,g):
        won=g.detour_count>=GOALS[self.index] if self.index!=8 else len(self.letters)==8
        if won and not g.practice and g.spares<8:
            g.spares+=1
            g.emit("cheer",0,g.cam+150,"BONUS BIKE!")
        self.result=sum(r.score for r in g.riders)-self.start_score
        g.detour=None
        for r,state in zip(g.riders,self.entry):
            r.u,r.lead,r.down,r.safe,r.air,r.z,r.launch,r.trick,r.bell=state
            r.safe=max(r.safe,2.2)
            r.lean=0
