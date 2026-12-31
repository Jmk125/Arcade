'''Perpetual Twilight. A continuous pursuit with renewable slalom runs.'''
import math

FORMS = ("STAG", "RABBIT", "RACCOON")
CUES = ("Through the trees! Hit the glowing antlers.",
        "Follow the real rabbit. Look for the glowing tail!",
        "Over the rooftops! Watch out for flying trash.")


class Pursuit:
    stage = 6
    pull = False

    def __init__(self,w,thing,events):
        self.w,self.thing=w,thing
        self.head=w.boss=thing("boss",0,20,w.z+92,radius=0)
        self.target=thing("target",0,32,w.z+92,radius=0)
        w.things.extend((self.head,self.target))
        self.form=0
        self.form_hp=[hp*len(w.players) for hp in (21,24,27)]
        self.total=sum(self.form_hp)
        self.remaining=self.total
        self.hp=self.form_hp[0]
        self.gap=92
        self.gates=[]
        self.epoch=w.z
        self.terrain=[(-10000,0)]
        self.message=""
        self.timer=0
        self.burst=0
        self.start(events)

    def start(self,events):
        self.phase="run"
        self.clock=0
        self.target.radius=0
        self.shot_time=1
        self.toss=0
        self.gates=[]
        self.next_z=self.w.z+550
        self.count=0
        self.burst=0
        events.append(("tip",CUES[self.form]))

    def biome(self,z):
        return next(n for at,n in reversed(self.terrain) if z>=at)

    def course(self,events):
        w=self.w
        if self.next_z-w.z<510 and self.gap>180:
            i=self.count
            x=(18,-22,13,30,-18,-30,9,-12)[i%8]
            y=((24,29,21,34),(17,39,18,35),(35,21,40,26))[self.form][i%4]
            self.gates.append((self.next_z,x,y,i))
            self.next_z+=238-self.form*10
            self.count+=1
        while self.gates and self.gates[0][0]<=w.z:
            z,x,y,i=self.gates.pop(0)
            best=0
            for p in w.players:
                if not p.lives:
                    continue
                dx,dy=abs(p.x-x),abs(p.y-y)
                if dx<17 and dy<14:
                    best=max(best,1)
                    if math.hypot(dx,dy)<9:
                        best=2
                        p.slingshot(events,roll=True)
                        p.health=min(100,p.health+12)
                        p.boost=min(1,p.boost+.3)
                else:
                    p.hurt(13,events)
            if best:
                self.gap=max(93,self.gap-17)
                w.score+=100*best
                self.burst=.8 if best==2 else 0
                self.message="COLLAR BOOST" if best==2 else "CLEAN PASS"
                events.append(("ring",None))
            else:
                self.gap=min(495,self.gap+52)
                self.message="LOST GROUND"
            self.timer=.85

    def tick(self,dt,events):
        w,h=self.w,self.head
        self.clock+=dt
        self.timer=max(0,self.timer-dt)
        self.burst=max(0,self.burst-dt)
        if self.phase=="morph":
            h.z=w.z+self.gap
            self.target.z=h.z
            if self.clock>=1.6:
                self.form+=1
                self.hp=self.form_hp[self.form]
                self.start(events)
            return
        if self.phase=="run":
            f=min(1,max(0,(self.clock-1.6)/2.8))
            self.gap=92+406*f*f
            if f>=1:
                self.phase="chase"
        elif self.phase=="chase":
            self.gap=max(94,min(498,self.gap-(16+(w.speed-90)*.35)*dt))
        if self.phase in ("run","chase"):
            self.course(events)
            if self.phase=="chase" and self.gap<=116 and not self.gates:
                self.phase="attack"
                self.clock=0
                self.timer=0
                events.append(("tip",("Antlers! Fire now!","Only one tail glows!","Shoot the striped tail!")[self.form]))
        if self.phase=="attack":
            self.gap=max(88,self.gap-dt*25)
            if self.clock>12:
                self.start(events)
        t=h.t
        h.z=w.z+self.gap
        h.x=(21,28,25)[self.form]*math.sin(t*(.68,1.05,.86)[self.form])
        jump=max(0,math.sin(t*1.86))**3
        h.y=(13,13,21)[self.form]+(8,22,10)[self.form]*jump+abs(math.sin(t*9))*1.4
        a=self.target
        a.x,a.y,a.z=h.x,h.y+(17,0,4)[self.form],h.z+(6,-8,-10)[self.form]
        a.radius=(10,8,9)[self.form] if self.phase=="attack" else 0
        if self.form==2 and self.gap<200 and self.phase=="attack":
            self.shot_time-=dt
            if self.shot_time<=0:
                self.shot_time=1.25-.18*self.form
                w.throw(h,3,76)
                w.foe_shots[-1].trash=self.toss%3
                self.toss+=1

    def hit(self,t,power,events):
        if not t.radius or self.phase!="attack":
            return False
        amount=min(self.hp,power)
        self.hp-=amount
        self.remaining-=amount
        t.flash=.10
        events.append(("chip",None))
        if self.hp==0:
            h=self.head
            w=self.w
            t.radius=0
            w.blasts.append([h.x,h.y,h.z,0,1.4])
            events.append(("boom",None))
            if self.form==2:
                t.dead=True
                w.strike(h,1,events)
            else:
                self.phase="morph"
                self.clock=0
                self.terrain.append((w.z+155,self.form+1))
                w.score+=1500
                w.foe_shots.clear()
        return True
