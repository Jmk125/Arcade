"""Tempest: blockade, carrier, submarine and Admiral Quackers' escape craft."""
import math
from catharsis import Court, clamp, pos, aim
from boneyard import capture

NAMES=("THE BLOCKADE","THE UNSINKABLE","GOING UNDER","RUBBER DUCK")
DURATION=(6,6,6,5,10)


def key(pilots):
    return "tempest:"+"+".join(sorted(pilots))


def route():
    waves=[]
    for i in range(5):
        z=i*1020
        sign=(-1)**i
        waves.append((z+10,"turret",dict(x=sign*27)))
        for j in range(3):
            waves.append((z+260+j*24,"mine",dict(x=sign*(j*14-27),y=12+4*j)))
        waves.append((z+610,("poop","bone","bombs","smallbone","poop")[i],dict(x=(-18,18,-23,-18,22)[i],y=21+i*3)))
    return waves


class Mission:
    def __init__(self,w,thing):
        self.w,self.thing=w,thing
        self.section=0
        self.scene=.001
        self.elapsed=0
        self.sinking=[]
        self.spouts=[(1180,32),(2850,-26),(4790,24)]
        self.bridges=[1800,3960]
        self.subs=[(860,-35),(2530,34),(4370,-42)]
        w.boss_at=5400

    def enter(self,n):
        self.section=n
        self.scene=self.elapsed=0
        w=self.w
        if not n:
            return
        for p in w.players:
            p.lives=max(2,p.lives)
            p.health=100
            p.safe=p.boost=1
            p.boost_locked=False
        w.encounter=Battle(w,self.thing,n)

    def destroyed(self,t,events):
        w=self.w
        if t.kind=="turret":
            self.sinking.append((t.x,t.z,w.time))
        if t.kind=="mine":
            for m in w.things:
                if not m.dead and m.kind=="mine" and math.dist(pos(t),pos(m))<34:
                    w.strike(m,m.hp,events)

    def tick(self,dt,events):
        w=self.w
        if self.scene:
            before=self.scene
            self.scene+=dt
            cues=((2.1,4.7),(2.3,4),(1,4),(1,3),(2,8.1))[self.section]
            for i,cue in enumerate(cues):
                if before<cue<=self.scene:
                    events.append(((("radio","thunder"),("sonar","bark"),("boom","sonar"),
                                    ("boom","squeak"),("ring","squeak"))[self.section][i],None))
            if self.scene>=DURATION[self.section]:
                if self.section==4:
                    w.state,w.end_wait="won",0
                    w.score+=5000+500*sum(p.lives for p in w.players)
                    events.append(("won",None))
                else:
                    self.enter(self.section)
                    if self.section:
                        events.append(("checkpoint",capture(w)))
            return True
        if (w.encounter and not w.encounter.remaining) or (not self.section and w.z>=w.boss_at):
            self.section+=1
            self.scene=.001
            events.append(("boom",None))
            return True
        self.elapsed+=dt
        if self.section:
            return False
        if self.elapsed%7<dt:
            events.append(("thunder",None))
        for x,z,start in self.sinking:
            if w.time-start-dt<.55<=w.time-start:
                w.blasts.append([x,6,z,0,2])
                events.append(("boom",None))
        for z,x in self.subs:
            if 0<=z-w.z-245<w.speed*dt:
                w.throw(self.thing("launcher",x,2,z),0,104)
        for p in w.players:
            if p.lives:
                if p.y<10:
                    p.vx*=max(0,1-3*dt)
                    p.y+=dt*5
                for z,x in self.spouts:
                    if abs(z-w.z)<120:
                        p.vx+=clamp((x-p.x)*8,-270,270)*dt
        return False

    def pass_gates(self,old,events):
        for p in self.w.players:
            if not p.lives:
                continue
            if any(old<z<=self.w.z for z in self.bridges) and (p.y>32 or abs(p.x)>48):
                p.hurt(24,events)
            if any(old<z<=self.w.z and abs(p.x-x)<15 for z,x in self.spouts):
                p.hurt(19,events)


class Battle(Court):
    stage=11

    def __init__(self,w,thing,n):
        super().__init__(w,thing)
        self.section=n
        self.phase="fight"
        self.fire=2
        self.next_focus=5
        self.launch=3
        self.depth=0
        self.ping=0
        self.echo=None
        self.beam=None
        self.facing=math.pi
        self.jaw=0
        self.k=1 if len(w.players)==1 else 1.6
        def system(role,x,y,z,hp,r):
            part=self.part(role,x,y,z,round(hp*self.k),r)
            part.offset=(x,y,z)
            part.maximum=part.hp
            return part
        if n==1:
            for side in (-1,1):
                for end in (-1,1):
                    system("gun",side*30,18,end*61,13,9)
                system("battery",side*32,20,-4,17,9)
            system("radar",19,42,31,15,9)
            system("runway",-7,13,4,21,14)
        elif n==2:
            for side in (-1,1):
                system("hatch",side*21,12,0,42,11)
        else:
            system("squeaker",0,0,0,105,12)
        self.total=self.remaining=sum(t.hp for t in self.parts)
        self.position(0,w.players[0])

    def fly(self,p,c,dt,events):
        super().fly(p,c,dt,events)
        if p.y<14 and not p.edge:
            p.speed*=max(0,1-1.5*dt)

    def aim_point(self,p,target):
        t=self.clock
        lead=min(.53,math.dist(pos(p),pos(target))/560)
        u=t+lead
        if target.role=="hatch":
            return 108*math.sin(u*.4)+target.offset[0],17,90*math.cos(u*.28)
        if target.role=="squeaker":
            return (target.x+100*(math.sin(u*.47)-math.sin(t*.47)),
                    52+11*math.sin(u*1.7),target.z+66*(math.cos(u*.53)-math.cos(t*.53)))
        return pos(target)

    def hit(self,t,power,events):
        if t.dead or not t.radius:
            return
        amount=min(t.hp,power)
        t.hp-=amount
        if t.role!="fighter":
            self.remaining-=amount
        t.flash=.1
        events.append(("squeak" if t.role=="squeaker" else "chip",None))
        if not t.hp:
            t.dead=True
            self.w.kills+=1
            self.w.score+=500
            self.w.blasts.append([*pos(t),0,1.6])
            events.append(("boom",None))

    def position(self,t,p):
        h=self.head
        if self.section==1:
            h.x,h.y,h.z=48*math.sin(t*.23),1.2*math.sin(t*2),14*math.sin(t*.33)
        elif self.section==2:
            self.depth=clamp(min((t%8-4)*2,(8-t%8)*2),0,1)
            h.x,h.y,h.z=108*math.sin(t*.4),-26+31*self.depth,90*math.cos(t*.28)
        else:
            h.x,h.y,h.z=100*math.sin(t*.47),40+11*math.sin(t*1.7),66*math.cos(t*.53)
            if t%5<4 or self.beam is None:
                self.facing=math.atan2(p.x-h.x,p.z-h.z)
            self.jaw=clamp(min((t%5-1.65)*3,(4.92-t%5)*4),0,1)
        for u in self.parts:
            if u.role=="fighter":
                continue
            x,y,z=u.offset
            if u.role=="squeaker":
                x,y,z=26*math.sin(self.facing),12,26*math.cos(self.facing)
                u.radius=12 if self.jaw>.65 else 0
            if u.role=="hatch":
                u.radius=11 if self.depth>.75 else 0
            u.x,u.y,u.z=h.x+x,h.y+y,h.z+z

    def shot(self,u,p,homing=False):
        d=max(1,math.dist(pos(p),pos(u)))
        s=self.thing("orb",*pos(u),life=4)
        s.velocity=tuple((b-a)*125/d for a,b in zip(pos(u),pos(p)))
        if homing:
            s.seek=p
        self.w.foe_shots.append(s)

    def stalk(self,p,dt,events):
        t=self.clock
        self.position(t,p)
        h=self.head
        if self.section==1:
            for q in self.w.players:
                if abs(q.x-h.x)<41 and abs(q.z-h.z)<86:
                    q.y=max(q.y,h.y+17)
            systems={u.role for u in self.parts if not u.dead}
            self.launch-=dt
            if "runway" in systems and self.launch<=0 and sum(u.role=="fighter" for u in self.parts)<3:
                self.launch=5
                u=self.part("fighter",h.x-7,17,h.z+40,4,8)
                u.born=t
            for u in self.parts:
                if u.role=="fighter":
                    a=t-u.born
                    u.x,u.y,u.z=h.x-7+103*math.sin(a),17+min(45,a*27),h.z+40-130*math.sin(a*.8)
                    if a>12:
                        u.dead=True
            if self.fire<=0:
                sources=[u for u in self.parts if u.role in ("gun","battery","fighter") and not u.dead]
                for i,u in enumerate(sources):
                    if (i+int(t))%2==0 or len(sources)==1:
                        self.shot(u,p,u.role=="battery" and "radar" in systems)
                self.fire=2.05
            for s in self.w.foe_shots:
                if hasattr(s,"seek") and "radar" in systems and s.life>2.6:
                    d=max(1,math.dist(pos(s.seek),pos(s)))
                    s.velocity=tuple(v+dt*3*(115*(b-a)/d-v) for a,b,v in zip(pos(s),pos(s.seek),s.velocity))
        elif self.section==2:
            self.ping-=dt
            if self.ping<=0:
                self.ping=1.45
                self.echo=(h.x,0,h.z)
                if self.depth<.75:
                    events.append(("sonar",None))
            if self.depth>.75 and self.fire<=0:
                for u in self.parts:
                    if not u.dead:self.shot(u,p,False)
                self.fire=2.15
        else:
            if t%5>=3.35:
                if self.beam is None:
                    self.beam=pos(p)
                if 4.12<t%5<4.65:
                    start=pos(self.parts[0])
                    axis=[b-a for a,b in zip(start,self.beam)]
                    for q in self.w.players:
                        f=clamp(sum((b-a)*v for a,b,v in zip(start,pos(q),axis))/max(1,sum(v*v for v in axis)),0,2)
                        if math.dist(pos(q),[a+v*f for a,v in zip(start,axis)])<14:
                            self.hurt(q,events,26)
            else:
                self.beam=None
            if self.fire<=0:
                self.volley()
                self.fire=3.25
