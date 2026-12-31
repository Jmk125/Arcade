"""The Edge of Sleep. Section boundaries are the only write points for retries."""
import math
from catharsis import Court, pos, clamp, wrap, along, RADIUS, aim
from cloudbreak import RoyalBattle, Battle, wide_turn, advance_ship
from boneyard import capture, restore

NAMES=("DREAMSTORM","LAST STAND","ROYAL ARMADA","SHIELD ARRAY","THE BREACH",
       "NIGHTMARE DESCENT","SEVEN HALLS","THE EMPEROR","THE PREDATOR","THE NIGHTMARE")
LENGTH={0:14400,2:13600,4:4950,5:12400,6:14000}
# Each entry is a flight beat, with the obstacles in encounter order.
MEMORIES=(
    ("FROSTBITE",1,"rift rocks rocks rift"),
    ("CRUMB BELT",2,"rocks rocks fork rocks"),
    ("MAGMA MUTT",3,"fire fire lightning fire"),
    ("TEMPLE",4,"stairs door stairs fork"),
    ("STATION",5,"laser fan laser door"),
    ("THE VOID",None,"yarn rift lightning rift"))
HALLS=(
    ("MIRRORS","mirror mirror mirror"),
    ("CLOCKWORK","fan fan fan"),
    ("THE VAULT","fork door fork"),
    ("YARN MILL","yarn yarn yarn"),
    ("THE BELFRY","seal seal seal"),
    ("HIGH TIDE","river stairs river"),
    ("CROWN ROOM","laser mirror seal"))
ROUTES={
    0:[(name,kinds) for name,_,kinds in MEMORIES],
    2:[("VANGUARD","guns guns guns"),("CROSSFIRE","laser guns laser guns"),
       ("GUN DECK","guns guns guns guns"),("FLAGSHIP","rift guns rift")],
    4:[("HANGAR","door fire door"),("TURBINES","fan laser fan"),("EXIT","fire fire door")],
    5:[("REENTRY","rocks fire rocks"),("STORM EYE","lightning lightning lightning"),
       ("SPIRES","stairs mirror stairs mirror"),("PINK RIVER","river river yarn river")],
    6:HALLS}

LINES=(
 (("penguin","Lucy... I don't think this place is supposed to exist."),
  ("lucy","Our old worlds! Follow the rifts!")),
 (("ace","Turn back. That's your last warning."),("lucy","Pack, break formation!")),
 (("ace","You don't understand. We weren't trying to stop you."),
  ("lucy","Then what were you doing?"),("ace","Keeping HIM in."),
  ("baxter","The whole royal fleet is moving!"),("ace","Red Collar, cover their approach!")),
 (("penguin","Three generators. Take out the satellites for a clear shot."),),
 (("ace","Shields down. Through the hangar!"),("ollie","Sixty seconds until she blows. Move!")),
 (("lucy","I know that smell. We're getting close."),("baxter","Stay clear of the pink rivers!")),
 (("ollie","Gold doors hide supplies. I'll cover the stairs!"),
  ("baxter","Go get him, Lucy. We've got your back."),("penguin","Remember... he only has nine lives.")),
 (("whiskers","I own every dream in this system."),("lucy","You're sitting in my spot.")),
 (("whiskers","No crown. No rules."),("lucy","Where did he go?")),
 (("whiskers","Sleep forever, little dog."),("lucy","I can hear somebody calling me.")))
TRACKS=("fracture","armada","armada","armada","afterburn","fracture","throne","throne","eclipse","eclipse")


def key(pilots):
    return "edge:"+"+".join(sorted(pilots))


class Mission:
    def __init__(self,w,thing):
        self.w,self.thing=w,thing
        self.elapsed=0
        self.enter(0)

    def enter(self,n):
        w=self.w
        self.section=n
        self.scene=.001
        self.age=0
        self.gates=[]
        self.secret=False
        self.vault_until=0
        w.encounter=w.boss=None
        w.things,w.pending,w.shots,w.foe_shots,w.blasts=[],[],[],[],[]
        w.boss_at=LENGTH.get(n,1)
        for i,p in enumerate(w.players):
            p.x,p.y,p.z=(2*i-1)*11 if len(w.players)>1 else 0,30,0
            p.speed,p.vx,p.vy=90,0,0
            p.safe,p.health,p.boost,p.boost_locked=2,100,1,False
            p.lives=max(p.lives,3 if n>=7 else 2)
            p.bomb=None
            p.horizon=p.roll=p.roll_time=p.lean=p.cool=p.timer=p.edge=0
        if n==1:w.encounter=LastStand(w,self.thing)
        elif n==3:w.encounter=Array(w,self.thing)
        elif n>=7:w.encounter=Emperor(w,self.thing,n)
        else:
            self.timer=60.
            self.opened=set()
            self.cannons=0
            self.w.wave_section=-1
            self.build()
            if n==4:
                self.retry=dict(capture(w),elapsed=self.elapsed,pack=dict(w.wingmen))

    def beat(self,z):
        return min(len(ROUTES[self.section])-1,int(max(0,z)*len(ROUTES[self.section])/LENGTH[self.section]))

    def build(self):
        w,n=self.w,self.section
        beats=ROUTES[n]
        span=w.boss_at/len(beats)
        for i,(_,sequence) in enumerate(beats):
            kinds=sequence.split()
            for j,kind in enumerate(kinds):
                z=round(span*(i+(j+.86)/len(kinds))) - 100
                side=(-1)**(i+j)
                x=side*(16,32,7,23)[(j+i)%4]
                y=(22,39,29,17)[(j+2*i)%4]
                if kind=="guns":x,y=side*43,30
                if kind=="seal":x,y=side*15,30
                self.gates.append((z,kind,x,y))
                def queue(k,**kw):
                    w.pending.append((z-420,k,kw))
                if kind in ("seal","guns"):
                    queue("battery" if kind=="guns" else "lock",x=x,y=y,gate=z)
                elif kind in ("rift","door"):
                    queue("ring",x=x,y=y)
                elif kind in ("stairs","river","fire"):
                    queue("ring",x=x,y=y+10)
                elif kind in ("laser","lightning","rocks"):
                    queue("ring",x=-side*25,y=30)
            if n in (0,2,5) and i in (1,3):
                w.pending.append((round(span*i),"chase",dict(who="baxter" if i==1 else "ollie")))
            if i<len(beats)-1:
                w.pending.append((round(span*(i+1))-420,("bone","poop","bombs","smallbone")[i%4],dict(x=0,y=29)))
        w.pending.sort(key=lambda a:a[0])

    def aperture(self,z,x):
        return 28*math.sin(self.w.time*1.15+z)

    def destroyed(self,t,events):
        if getattr(t,"style",None)=="lock":
            self.opened.add(t.gate)
            events.append(("ring",None))
            self.w.score+=150
        elif getattr(t,"style",None)=="battery":
            self.cannons+=1
            if self.cannons==6:
                self.w.score+=1200
                events.append(("tip","Flagship silenced! +1200"))

    def next(self,events):
        self.enter(self.section+1)
        data=capture(self.w)
        data.update(pack=dict(self.w.wingmen),elapsed=self.elapsed)
        events.append(("checkpoint",data))

    def tick(self,dt,events):
        if self.scene:
            self.scene+=dt
            if self.section==5 and self.scene-dt<1.24<=self.scene:events.append(("detonate",None))
            if self.section in (8,9) and self.scene-dt<.5<=self.scene:events.append(("rupture",None))
            if self.scene>len(LINES[self.section])*2.85:
                self.scene=0
                events.append(("flyby",None))
            return True
        if self.section==4:
            self.timer=max(0.,self.timer-dt)
            if self.timer<=0 and self.w.z+self.w.speed*dt<self.w.boss_at:
                events.append(("detonate",None))
                restore(self.w,self.retry)
                events.append(("tip","Breach collapsed! Retrying the escape."))
                return True
        self.elapsed+=dt
        self.age+=dt
        if self.w.encounter and self.w.encounter.finished:
            self.next(events)
            return True
        return False

    def pass_gates(self,old,events):
        w=self.w
        for gate in self.gates:
            z,kind,x,y=gate
            if not old<z<=w.z:continue
            for p in w.players:
                if not p.lives:continue
                dx,dy=p.x-x,p.y-y
                safe=abs(dx)<19 and abs(dy)<14
                if kind=="mirror":safe=abs(p.x-self.aperture(z,x))<19 and abs(dy)<14
                elif kind=="seal":safe=z in self.opened or abs(dx)>24
                elif kind=="fork":
                    safe=abs(abs(p.x)-32)<19
                    if safe and p.x>0 and self.section==6:
                        self.secret=True
                        self.vault_until=z+330
                        p.health=100
                        p.level=min(4,p.level+1)
                        events.append(("tip","Hidden vault! Shields and lasers restored." ))
                elif kind=="fan":safe=abs(dx*math.cos(w.time*2)+dy*math.sin(w.time*2))>6
                elif kind in ("river","stairs","fire"):safe=p.y>y
                elif kind in ("laser","lightning"):safe=abs(p.x-x)>7 or p.rolling()
                elif kind=="yarn":safe=math.hypot(p.x-38*math.sin(w.time*2),dy)>14
                elif kind=="rocks":safe=abs(dx)>15
                elif kind=="guns":safe=True
                if not safe:p.hurt(15,events)
                else:w.score+=30
        if w.z>=w.boss_at:
            self.next(events)


class LastStand(RoyalBattle):
    finished=False
    def __init__(self,w,thing):
        super().__init__(w,thing)
        self.transmission=self.answer=None
        self.silence=0
        self.banter=8
        for t in self.parts:t.hp=t.max_hp=round(t.hp*1.55)
        for x in (-110,110):
            t=self.part("satellite",x,52,-9,12,12)
            t.k=6
            t.cool=4

    def stalk(self,p,dt,events):
        # Satellites are stationary defenses, never part of the ace roster.
        fixed=[t for t in self.parts if t.role=="satellite"]
        self.parts=[t for t in self.parts if t.role!="satellite"]
        super().stalk(p,dt,events)
        self.parts.extend(fixed)
        for t in fixed:fire(self,t,p,dt)
        for t in self.parts:
            if t.role=="fighter" and t.k<4 and self.clock%12<2:
                t.cool=min(t.cool,.65)

    def hit(self,t,power,events):
        if t.role=="satellite":return damage(self,t,power,events)
        return super().hit(t,power,events)


def fire(e,t,p,dt):
    t.cool-=dt
    if t.cool>0 or t.dead:return
    t.cool=3.8
    s=e.thing("orb",*pos(t),life=4)
    s.velocity=tuple((b-a)*108/max(1,math.dist(pos(t),pos(p))) for a,b in zip(pos(t),pos(p)))
    e.w.foe_shots.append(s)


def damage(e,t,power,events):
    if t.dead:return False
    t.hp-=power
    t.flash=.1
    if t.hp<=0:
        t.dead=True
        e.w.score+=350
        e.w.kills+=1
        e.w.blasts.append([*pos(t),0,1.8])
        events.append(("boom",None))
    return True


class Array(Court):
    stage=13
    finished=False
    def __init__(self,w,thing):
        super().__init__(w,thing)
        self.phase="fight"
        self.fire=0
        self.next_focus=5
        self.remaining=self.total=3
        for j in range(6):
            a=j*math.pi/3+.52
            t=self.part("satellite" if j%2 else "generator",155*math.sin(a),33+j*6,155*math.cos(a),
                        10 if j%2 else 75*len(w.players),12 if j%2 else 19)
            t.cool=j+1
            t.max_hp=t.hp
    def stalk(self,p,dt,events):
        for t in self.parts:fire(self,t,p,dt)
    def hit(self,t,power,events):
        if damage(self,t,power,events) and t.dead and t.role=="generator":
            self.remaining-=1
            self.finished=not self.remaining
        return True


class Emperor(Court):
    order=(1,5,2,8,4,7,3,6,9)
    finished=False
    total=9
    def __init__(self,w,thing,n):
        super().__init__(w,thing)
        self.remaining=9-(n-7)*3
        self.mines=[]
        self.start([])

    def start(self,events):
        self.mines=[]
        self.life=self.order[9-self.remaining]-1
        super().start(events)
        self.velocity=(0,0,0)
        self.trail=[]
        self.rush=None
        self.beam=None
        self.gravity=[]
        self.web=0
        self.exposed=False
        # Keep one pilot targeted for the entire attack, including recovery.
        self.next_focus=math.inf if self.life in (8,9,2) else 4
        self.head.y=51
        if self.life==2:
            self.mines=[(-150,31,85),(160,67,-72),(-95,79,-166),(90,34,182)]
        if self.life==4:
            for j,cat in enumerate(self.parts):
                cat.orbit=j*math.tau/3
        if self.life==5:
            for j,mouse in enumerate(self.parts):mouse.orbit=j*math.pi/2
        for t in self.parts:
            t.hp*=5
            if t.role=="box":t.hp=15*len(self.w.players)
        if self.life==9:
            # The shell and its bell are gone. Only the pilot can take damage.
            self.parts=[]
            self.allies=[]
            self.weak=Battle.spawn(self,2,0,52,176)
            self.weak.hp=self.weak.max_hp=105 if len(self.w.players)==1 else 154
            self.weak.radius=12
            self.weak.cool=.85
            self.head.x,self.head.y,self.head.z=pos(self.weak)
            self.phase="eject"
            self.mode="MERGE"
            self.duel_line=0
            self.duel_radio=None
            self.capacity=self.health()
            self.w.blasts.clear()
            events.append(("rupture",None))
            return
        self.capacity=self.health()
        self.yaw=math.atan2(self.head.x-self.w.players[self.focus].x,self.head.z-self.w.players[self.focus].z)
        self.place_targets(0)
        self.mode="STALK"

    def step(self,dt,commands,events):
        if self.phase!="eject":
            return super().step(dt,commands,events)
        self.clock+=dt
        if self.clock-dt<1.6<=self.clock:events.append(("detonate",None))
        if self.clock-dt<4.2<=self.clock:events.append(("flyby",None))
        if self.clock>=6.4:
            self.phase="fight"
            self.clock=0
            for i,p in enumerate(self.w.players):
                p.x,p.y,p.z=(2*i-1)*21 if len(self.w.players)>1 else 0,52,-176
                p.heading=math.atan2(-p.x,352)
                p.pitch=p.turn_rate=p.pitch_rate=p.lean=p.horizon=p.roll=p.roll_time=0
                p.edge=p.cool=p.speed=0
                p.boost,p.boost_locked,p.boosting,p.reversing=1,False,False,False
                p.wake.clear()
            events.append(("bark",None))

    def duel(self,p,dt):
        ace=self.weak
        lines=((.6,p.who,"Where are we?"),
               (3.4,"whiskers","I was hoping you knew."),
               (7.0,"whiskers","Do you hear that?"),
               (9.8,p.who,"Someone's calling my name."),
               (13.0,"whiskers","Then you'd better wake up."))
        if self.duel_line<len(lines):
            at,who,msg=lines[self.duel_line]
            if self.clock>=at and (self.duel_line<2 or ace.hp<=self.capacity*.55):
                if not self.duel_radio or self.clock-self.duel_radio[0]>=2.7:
                    self.duel_radio=(self.clock,who,msg)
                    self.duel_line+=1
        d,angle,_=aim(ace,pos(p))
        turn,speed,rate,height=Battle.intercept(self,ace,p,dt,d,angle)
        # Extend after a close pass, then reverse for another attack.
        if d<64 and not ace.evade and not ace.pounce:
            self.extend_until=self.clock+1.35
        extending=self.clock<getattr(self,"extend_until",0) and not ace.pounce
        if extending:
            turn,speed=0,106
        turn=wide_turn(ace,2,self.clock,turn,speed,rate,pursuing=True)
        ace.bank=clamp(turn,-1,1)
        ace.heading+=ace.bank*dt*rate
        ace.roll=ace.bank*.65
        if ace.evade:ace.roll+=ace.break_side*math.tau*(1-ace.evade/.88)
        before=pos(ace)
        ace.trail=([before]+ace.trail)[:32]
        advance_ship(ace,speed,dt)
        ace.y+=(clamp(p.y+height,16,92)-ace.y)*dt
        ace.motion=tuple((b-a)/dt for a,b in zip(before,pos(ace)))
        ace.pitch=math.atan2(ace.motion[1],speed)
        self.head.x,self.head.y,self.head.z=pos(ace)
        self.mode=("BREAK TURN" if ace.evade else "ON YOUR SIX" if ace.on_tail
                   else "PURSUIT" if ace.pounce else "BREAKAWAY" if extending else "MERGE")
        ace.cool-=dt
        if not ace.evade and ace.cool<=0 and abs(angle)<.52 and d<265:
            target=along(p,min(.68,d/210)*p.speed*.75)
            shot=self.thing("orb",*pos(ace),life=2,laser=True)
            shot.velocity=tuple((b-a)*195/max(1,math.dist(pos(ace),target))
                                for a,b in zip(pos(ace),target))
            self.w.foe_shots.append(shot)
            ace.world=self.w
            ace.last_volley=(self.w.time,3)
            ace.burst=(ace.burst+1)%3
            ace.cool=.16 if ace.burst else (1.1 if ace.hp<self.capacity/2 else 1.65)

    def health(self):
        if self.life==2:return len(self.mines)
        if self.life==4:return max(0,self.correct.hp)
        return sum(max(0,t.hp) for t in self.parts if t.role!="hair" and not t.dead)

    def advance(self,events):
        for j in range(5):
            a=math.tau*j/5
            h=self.head
            self.w.blasts.append([h.x+17*math.sin(a),h.y+6*j-12,h.z+17*math.cos(a),0,1.5])
        super().advance(events)
        self.finished=self.remaining in (6,3)
        for p in self.w.players:
            if p.lives:p.health=min(100,p.health+30)

    def local(self,x,y,z):
        h=self.head
        sn,cs=math.sin(self.yaw),math.cos(self.yaw)
        return h.x+x*cs+z*sn,h.y+y,h.z+z*cs-x*sn

    def steer(self,goal,speed,dt):
        # Brake into a waypoint and retain momentum when a pilot changes course.
        h=self.head
        delta=[b-a for a,b in zip(pos(h),goal)]
        # Leave room to outturn the suit and line up a return pass.
        k=min(1.05,speed/max(1,math.hypot(*delta)))
        blend=1-math.exp(-dt*2.6)
        self.velocity=tuple(v+(k*d-v)*blend for d,v in zip(delta,self.velocity))
        h.x,h.y,h.z=[x+v*dt for x,v in zip(pos(h),self.velocity)]
        r=max(1,math.hypot(h.x,h.z)/(RADIUS-42))
        h.x,h.z=h.x/r,h.z/r
        h.y=clamp(h.y,32,94)

    def face(self,target,dt):
        h=self.head
        angle=math.atan2(h.x-target[0],h.z-target[2])
        self.yaw+=clamp(wrap(angle-self.yaw),-1.8*dt,1.8*dt)

    def place_targets(self,dt):
        t,n=self.clock,self.life
        for part in self.parts:
            last=pos(part)
            if part.role=="hair":continue
            if n==1:
                part.x,part.y,part.z=self.paw(part.side)
                part.radius=11
            elif n==4:
                a=part.orbit+.23*t
                part.x,part.y,part.z=154*math.sin(a),52+24*math.sin(2*a),154*math.cos(a)
            elif n==5:
                a=part.orbit+.37*t
                part.x,part.y,part.z=self.local(77*math.sin(a),23*math.cos(a*2),77*math.cos(a))
            else:
                scale=1.55 if self.w.mission.section==9 else 1
                part.x,part.y,part.z=self.local(0,(-9 if n!=3 else 2)*scale,-17*scale)
                part.radius=(14 if scale>1 else 11) if self.exposed else 0
            part.motion=tuple((b-a)/dt for a,b in zip(last,pos(part))) if dt else (0,0,0)

    def aim_point(self,p,target):
        lead=min(.55,math.dist(pos(p),pos(target))/560)
        return tuple(x+lead*v for x,v in zip(pos(target),getattr(target,"motion",(0,0,0))))

    def leap(self,p,dt,events):
        # Commit to a world-space attack lane. Stepping out of it always works.
        n=self.life
        f=self.clock%6
        if f<1.9:
            self.mode="FLANK  P%d"%(self.focus+1)
            x,y,z=along(p,-110)
            # Bank around the wing instead of passing through the chase camera.
            wide=(1 if int(self.clock/6)%2 else -1)*(45+104*math.sin(math.pi*f/1.9))
            x+=wide*math.cos(p.heading)
            z-=wide*math.sin(p.heading)
            self.steer((x,y+24,z),115,dt)
            self.face(pos(p),dt)
            self.rush=None
        elif f<2.8:
            if not self.rush:
                start=pos(self.head)
                x,y,z=along(p,85)
                r=max(1,math.hypot(x,z)/(RADIUS-30))
                self.rush=start,(x/r,clamp(y,26,92),z/r)
                events.append(("clink",None))
            self.mode="ROLL NOW"
            self.face(self.rush[1],dt)
        elif f<3.55 and self.rush:
            self.mode="POUNCE"
            a,b=self.rush
            u=(f-2.8)/.75
            self.head.x,self.head.y,self.head.z=[x+(y-x)*u for x,y in zip(a,b)]
            self.velocity=(0,0,0)
            for q in self.w.players:
                if math.dist(pos(q),pos(self.head))<31:self.hurt(q,events,21)
        else:
            self.rush=None
            self.mode="BELL EXPOSED"
            self.exposed=True
            self.face(pos(p),dt)


    def stalk(self,p,dt,events):
        n,t,h=self.life,self.clock,self.head
        self.swipe=0
        self.exposed=self.open=False
        if n in (8,9) and int(t/6)>int((t-dt)/6):
            live=[i for i,q in enumerate(self.w.players) if q.lives]
            self.focus=live[(live.index(self.focus)+1)%len(live)]
            p=self.w.players[self.focus]
        if n==9:return self.duel(p,dt)
        if n==2:
            # The laser pointer lures him. Missing a mine only hurts nearby ships.
            if t<2.5:
                self.steer(along(p,120),50,dt)
                self.face(pos(p),dt)
                return
            if self.lock is None:
                self.lock=p.dot or along(p,120)
                self.takeoff=pos(h)
                events.append(("roll",None))
            self.face(self.lock,dt)
            u=clamp((t-2.5)/.85,0,1)
            h.x,h.y,h.z=[a+(b-a)*u for a,b in zip(self.takeoff,self.lock)]
            h.y+=math.sin(math.pi*u)*26
            if u>=1:
                if self.lock in self.mines:
                    self.mines.remove(self.lock)
                    self.w.blasts.append([*self.lock,0,2])
                    events.append(("boom",None))
                else:
                    for q in self.w.players:
                        if math.dist(pos(q),pos(h))<32:self.hurt(q,events)
                self.clock=0
                self.velocity=(0,0,0)
                self.lock=None
                self.focus=(self.focus+1)%len(self.w.players)
                if not self.mines:self.advance(events)
            return
        if n==8:
            self.leap(p,dt,events)
        else:
            self.rush=None
            # Offset from the pilot's heading, not the screen or arena center.
            a=p.heading
            dist={1:57,3:145,4:130,5:175,6:145,7:105}[n]
            side=math.sin(.61*t)*(38 if n==1 else 96)
            x,y,z=along(p,dist)
            goal=(x+side*math.cos(a),p.y+10+23*math.sin(t*.8),z-side*math.sin(a))
            self.steer(goal,63 if n in (1,7) else 47,dt)
            self.face(pos(p),dt)
            if n==1:
                self.side=1 if int(t/2.6)%2 else -1
                self.swipe=max(0,math.sin(math.pi*clamp((t%2.6-1.35)/.92,0,1)))
                self.mode="SWAT" if self.swipe else "STALK"
                if self.swipe and any(q.side==self.side for q in self.parts):
                    for q in self.w.players:
                        if math.dist(pos(q),self.paw(self.side))<25:self.hurt(q,events)
            elif n==5:
                self.web=(t%4)/4
                self.mode="DISABLE THE MICE"
                if self.web<dt/4:
                    for q in self.w.players:
                        if any(math.dist(pos(q),pos(m))<32 for m in self.parts):self.hurt(q,events)
            elif n==4:
                self.mode="FIND THE REAL ONE"
                h.x,h.y,h.z=pos(self.correct)
            elif n==7:
                self.flash=1 if t%4>1.65 else 0
                self.mode="EYES IN THE DARK" if not self.flash else "BELL EXPOSED"
                self.exposed=bool(self.flash)
            elif n==3:
                self.gravity=[(160*math.sin(t*.37+i),49+23*math.sin(t+i),160*math.cos(t*.37+i)) for i in (0,math.pi)]
                for q in self.w.players:
                    if q.edge or not q.lives:continue
                    for center in self.gravity:
                        d=math.dist(pos(q),center)
                        force=dt*max(0,47-d*.38)/max(10,d)
                        q.x,q.y,q.z=[v+(b-v)*force for v,b in zip(pos(q),center)]
                        if d<17:self.hurt(q,events,12)
                self.exposed=self.open=t%5>2.1
                self.mode="FIRE INTO MOUTH" if self.open else "GRAVITY WELLS"
            elif n==6:
                self.beam=t*1.05
                self.exposed=t%6>3.4
                self.mode="BELL EXPOSED" if self.exposed else "SWEEP" if t%6>1 else "BEAM CHARGING"
                if 1<t%6<=3.4:
                    for q in self.w.players:
                        dx,dz=q.x-h.x,q.z-h.z
                        if abs(dx*math.cos(self.beam)-dz*math.sin(self.beam))<7 and abs(q.y-h.y)<9:
                            self.hurt(q,events,15)
            if self.fire<=0 and n in (3,4,5,7):
                if n!=3 or not self.open:self.volley(n==3)
                self.fire={3:.9,4:3,5:3,7:2.8}[n]
        self.place_targets(dt)
        if n in (8,9,7) and (not self.trail or t-self.trail[-1][0]>.05):
            self.trail.append((t,pos(h)))
            self.trail=self.trail[-14:]
