"""Air combat over the floating relay stations."""
import math
from collections import deque

RIVALS=("lucy","baxter","ollie","penguin")
from catharsis import RADIUS, Court, pos, aim, along, clamp, wrap, in_sights
import thunderhead

SPEED=(52,43,82,32,38,49)


def advance_ship(ship,speed,dt,radius=RADIUS):
    ship.x+=math.sin(ship.heading)*speed*dt
    ship.z+=math.cos(ship.heading)*speed*dt
    r=math.hypot(ship.x,ship.z)
    if r>radius:
        ship.x*=radius/r
        ship.z*=radius/r


def wide_turn(ship,slot,clock,turn,speed,rate,patrol=False,pursuing=False,radius=RADIUS):
    # Leave room for a banked turn, including Rocket's larger turn circle.
    r=math.hypot(ship.x,ship.z)
    if r>radius-speed/rate-6:
        return wrap(math.atan2(-ship.x,-ship.z)-ship.heading)
    if pursuing:return turn
    # Separate the pairs on the first merge, then rotate their destinations.
    # The pursuing fighter follows its opponent instead of the waypoint.
    phase=clock+slot*.85
    run=int(phase//19)
    if patrol or (clock>1.6+slot*.48 and phase%19<10+slot*.6):
        angle=slot*math.pi/2+.68+run*1.08
        if patrol:angle+=clock*.18
        x,z=.88*radius*math.sin(angle),.88*radius*math.cos(angle)
        if math.hypot(x-ship.x,z-ship.z)>36:
            return wrap(math.atan2(x-ship.x,z-ship.z)-ship.heading)
    return turn


NAMES=("ACE","BANDIT","ROCKET","DUCHESS","PATROL","DECOY")
RADIO=("You're flying in my sky, pup.","Which one is the real me?",
       "CAN'T CATCH ME! CAN'T CATCH ME!","Mind the missiles, darling.")
ISLANDS=((-87,40,-34),(83,57,57),(12,36,165),(147,42,-112))
STORM=(-130,120)

# Reply to the actual transmission, even when an ace interrupts the rotation.
REPLIES={
    "brothers":(0,"Mom wants you back in one piece, Rocket."),
    "patrol":("lucy","You heard him, pack. Let's play!"),
    "storm":("ollie","Forget radar. Follow the trails!"),
    "clone":("baxter","Three targets. One big ego."),
    "seek":("penguin","Return to sender! Bank hard!"),
}
CHAT_REPLIES=(
    ("lucy","You lead. I love a good chase!"),
    ("baxter","Yep. The cloud was faster."),
    ("ollie","Did somebody say biscuits?"),
    ("penguin","I'm a flightless bird. What's your excuse?"),
    ("ollie","Tail spotted. Going for it!"),
    ("penguin","Both. I've got twin lasers."),
    ("lucy","I prefer the biscuits!"),
    ("baxter","Lucy, did we forget to sit?"),
    ("lucy","One more game. Fetch!"),
    ("ollie","Great! I skipped my nap."),
    ("baxter","Ask the last guy who hit an island."),
    ("penguin","I'll aim for the engine, then."),
)
HIT_REPLIES=(("lucy","Pack, keep the pressure on!"),
             ("baxter","Easy. You smell like trouble."),
             ("penguin","I've got two bad wings. Adapt."),
             ("ollie","A little mud will cover that!"))
LOSS_REPLIES=(("baxter","One down. Watch the flanks!"),
              ("ollie","Two left! Stay on them!"),
              ("lucy","Last one. Let's bring it home!"))


def route():
    waves=[]
    for n in range(4):
        z=n*890
        for i in (-1,0,1):
            waves.append((z+60,"drone",dict(x=i*24,y=25+9*abs(i))))
        waves.append((z+390,"ring",dict(x=(-1)**n*16,y=26)))
        kind,x,y=(("poop",-21,33),("bone",12,17),("bombs",-25,21),("poop",23,36))[n]
        waves.append((z+710,kind,dict(x=x,y=y)))
        if n==1:
            waves.append((z+790,"chase",dict(who="baxter")))
    return waves


def blocked(a,b,islands=ISLANDS):
    delta=[y-x for x,y in zip(a,b)]
    for center in islands:
        f=clamp(sum((v-x)*d for x,v,d in zip(a,center,delta))/max(.001,sum(d*d for d in delta)),0,1)
        if math.dist(center,[x+d*f for x,d in zip(a,delta)])<19:
            return True
    return False


class Battle(Court):
    stage=8
    squadron=True
    islands=ISLANDS
    total=7

    def __init__(self,w,thing):
        super().__init__(w,thing)
        self.phase="fight"
        # Standalone simulations default to Cloudbreak first, palace second.
        self.tier=3 if w.stage==13 else getattr(w,"ace_tier",2 if self.stage==7 else 1)
        self.remaining=self.total
        self.wave=1
        self.next_clone=8
        self.transmission=None
        self.answer=None
        self.escort_waves=0
        self.allies=[]
        self.silence=0
        self.calls=set()
        self.banter=4*(w.boss_round-1)
        self.next_chat=1.5
        self.down=0
        self.fire=0
        self.next_focus=5
        for i in range(self.total-4):
            self.spawn(4,(i-1)*43,35+abs(i-1)*9,64+abs(i-1)*32)
        # First visit: a generator storm hides the squadron. Later visits keep one jamming cloud.
        first=w.stage==8 and w.boss_round==1
        self.cloud=not first
        self.storm=thunderhead.Storm(self) if first else None
        if first:self.radius=thunderhead.AREA

    @property
    def transmission(self):
        return self._transmission

    @transmission.setter
    def transmission(self,message):
        self.radio_start=self.clock
        self._transmission=message

    def say(self,k,line,key,priority=False):
        if key in self.calls or (not priority and self.clock<self.silence):
            return False
        self.calls.add(key)
        self.transmission=(k,line,self.clock+2.65)
        if key in REPLIES:
            self.answer=REPLIES[key]
        elif key[0]=="chat":
            self.answer=CHAT_REPLIES[key[1]]
        elif key[0]=="hurt":
            self.answer=HIT_REPLIES[k]
        else:
            self.answer=LOSS_REPLIES[self.down-1]
        self.silence=self.clock+6.2
        return True

    def reply(self):
        if not self.answer or self.clock<self.transmission[2]+.14:return
        who,line=self.answer
        self.answer=None
        live=[q.who for q in self.w.players if q.lives]
        if isinstance(who,int):
            if any(t.k==who and not t.dead for t in self.parts):
                self.transmission=(who,line,self.clock+2.8)
            return
        if who not in live and not any(a.lives and a.who==who for a in self.allies) and not self.w.wingmen.get(who,False):
            if not live:return
            who=live[0]
            line="Copy that. Stay sharp, pack!"
        self.transmission=(who,line,self.clock+2.8)

    def chatter(self,p):
        if self.clock<self.silence:return
        alive=[t.k for t in self.parts if not t.dead and t.k<4]
        if not alive:return
        if self.stage==8 and self.cloud and math.hypot(p.x-STORM[0],p.z-STORM[1])<59:
            if self.say(alive[0],"Radar's out. Watch the clouds!","storm"):return
        if self.clock<self.next_chat:return
        lines=(("Break high! I'll take the lead.","Keep them off my tail!","Hold formation. No more games."),
               ("Did you just shoot a cloud?","Left? Right? Better guess fast.","I could do this all day."),
               ("Last one down buys biscuits!","Too slow! Eat my contrails!","Who needs brakes anyway?"),
               ("Do try to keep up, dear.","Such dreadful manners!","You'll scuff my paint."))
        if self.banter==4 and 0 in alive and 2 in alive:
            if self.say(2,"Hey, big brother! Watch this!","brothers"):
                self.next_chat=self.clock+10
                return
        for _ in range(12):
            i=self.banter%12
            self.banter+=1
            k=i%4
            if k in alive and self.say(k,lines[k][i//4],("chat",i)):
                self.next_chat=self.clock+10
                break

    def deploy(self,p):
        # The approach can cost a rescue bonus. Repaired fighters still join the duel.
        for j,who in enumerate(self.w.wingmen):
            side=(-1,1,-1)[j]
            offset=(18,18,36)[j]
            x=p.x+side*offset*math.cos(p.heading)+26*math.sin(p.heading)
            z=p.z-side*offset*math.sin(p.heading)+26*math.cos(p.heading)
            a=self.thing("wing",x,p.y+6+j*5,z,who=who,hp=77,lives=1,radius=8,
                         heading=p.heading,pitch=0,roll=0,edge=0,speed=55,spin=0,
                         cool=1+j*.3,wake=deque(maxlen=60),world=self.w,
                         last_volley=(-10,2),called=False,target=None)
            self.allies.append(a)

    def friendly_call(self,who,line):
        self.transmission=(who,line,self.clock+2.6)
        self.answer=None
        self.silence=self.clock+3.4

    def hurt(self,p,events,damage=14):
        if p not in self.allies:
            return super().hurt(p,events,damage)
        if not p.lives or p.spin>.32:return
        p.hp=max(0,p.hp-damage)
        p.flash=.14
        if not p.hp:
            p.lives=0
            self.w.wingmen[p.who]=False
            self.w.blasts.append([*pos(p),0,1.2])
            events.append(("boom",None))
            self.friendly_call(p.who,"I'm hit! Pulling out!")
        elif p.hp<=33 and not p.called:
            p.called=True
            self.friendly_call(p.who,"I can't shake them! Cover me!")
        elif p.hp in (55,22):
            p.spin=.68

    def fly_pack(self,dt):
        foes={RIVALS[t.k]:t for t in self.parts if not t.dead and t.k<4}
        patrols=[t for t in self.parts if not t.dead and t.k==4]
        for a in self.allies:
            if not a.lives:continue
            a.wake.append((self.w.time-dt,pos(a),(a.heading,a.pitch,a.roll),a.speed))
            a.flash=max(0,a.flash-dt)
            a.cool-=dt
            a.spin=max(0,a.spin-dt)
            t=a.target=foes.get(a.who)
            if t is None and patrols:
                t=a.target=min(patrols,key=lambda u:math.dist(pos(a),pos(u)))
                patrols.remove(t)
            slot=RIVALS.index(a.who)
            d,angle,elevation=aim(a,pos(t)) if t else (300,0,0)
            turn=wrap(angle+2.35) if d<39 else angle
            if self.clock<1.1:turn=0
            a.speed=68 if d>110 else 43
            # When the pursuer reverses, break away into open sky instead of
            # locking both pilots into an endless tight turning circle.
            if t and t.k<4 and t.pounce>1.3 and abs(angle)>1.25:
                turn=.35*math.sin(self.clock*2.8+slot)
                a.speed=69
            turn=wide_turn(a,slot,self.clock,turn,a.speed,2.1,patrol=t is None,pursuing=t is not None)
            bank=clamp(turn*1.6,-1,1)
            a.heading+=bank*dt*2.1
            a.roll=bank*.61+math.tau*a.spin/.68
            advance_ship(a,a.speed,dt)
            height=(t.y if t else 26+slot*16)+9*math.sin(self.clock*1.4+slot)
            for x,y,z in self.islands:
                if math.hypot(x-a.x,z-a.z)<52:height=max(height,y+43)
            a.pitch=clamp((height-a.y)*.045,-.65,.65)
            a.y=clamp(a.y+math.sin(a.pitch)*a.speed*dt,14,98)
            if not t or a.cool>0 or abs(angle)>.45 or abs(elevation)>.65 or d>205 or blocked(pos(a),pos(t),self.islands):continue
            a.cool=.48
            a.last_volley=(self.w.time,2)
            lead=SPEED[t.k]*d/420
            end=(t.x+lead*math.sin(t.heading),t.y,t.z+lead*math.cos(t.heading))
            bolt=self.thing("bolt",*pos(a),life=.65,level=2,power=2,assigned=t)
            bolt.velocity=tuple((b-v)*420/max(1,math.dist(pos(a),end)) for v,b in zip(pos(a),end))
            self.w.shots.append(bolt)

    def spawn(self,k,x,y,z):
        t=self.part("fighter",x,y,z,(75,58,45,60,7,1)[k]*(1.4 if len(self.w.players)>1 else 1),10)
        if k<4:t.hp=math.ceil(t.hp*1.5)
        t.max_hp=t.hp
        t.k=k
        t.heading=math.pi
        t.cool=1.5+len(self.parts)*.52
        t.pitch=t.bank=t.roll=0
        t.evade=t.pounce=t.burst=0
        t.next_break=2.5+k*.35
        t.on_tail=False
        t.warned=-40
        t.trail=[]
        t.spawn_id=len(self.parts)
        return t

    def guide(self,p):
        t=self.storm and self.storm.lock(p) or super().guide(p)
        return None if t and blocked(pos(p),pos(t),self.islands) else t

    def hit(self,t,power,events):
        if t.dead:
            return
        if self.tier==3 and t.k<4 and .17<t.evade<.71 and power<=2:
            # The center of a barrel roll deflects lasers, but bombs still work.
            events.append(("clink",None))
            return
        t.hp-=power*.65 if t.k<4 and power==2 else power
        t.flash=.12
        if t.k<4 and 0<t.hp<t.max_hp*.45:
            self.say(t.k,("Armor's gone! Cover me!","How'd you find the real me?",
                          "Hey! That was my good wing!","My paint job!")[t.k],("hurt",t.k))
        if t.hp>0:
            events.append(("chip",None))
            return
        t.dead=True
        self.w.blasts.append([*pos(t),0,1.6])
        events.append(("boom",None))
        if t.k!=5:
            if t.k<4 or self.wave==1:
                self.remaining-=1
            self.w.score+=750 if t.k<4 else 150
            self.w.kills+=1
        if t.k<4 and self.remaining:
            self.down+=1
            survivor=next(u.k for u in self.parts if u.k<4 and not u.dead)
            line=(("Just you and me, pup.","One last trick, then.","Solo run! Full throttle!","Allow me to finish this.")[survivor]
                  if self.remaining==1 else NAMES[t.k]+(" is down! Split up!" if self.down==1 else " lost! Close ranks!"))
            self.say(survivor,line,("lost",t.k),True)
            for a in self.allies:
                if a.lives and a.who==RIVALS[t.k]:
                    self.answer=(a.who,"Thanks for the cover! I'm clear!" if a.called else "My six is clear. On patrol!")
        if not self.remaining and t.k<4:
            for other in self.parts:
                other.dead=True
            self.last_ace=t.k
            self.w.strike(self.head,1,events)

    def fly(self,p,c,dt,events):
        super().fly(p,c,dt,events)
        if self.storm:self.storm.pilot(p,c,events)

    def scramble(self,p):
        if self.storm:self.regroup()
        self.storm=None
        self.wave=2
        self.clock=0
        self.silence=0
        self.transmission=self.answer=None
        self.w.foe_shots.clear()
        self.deploy(p)
        self.formation(p)

    def regroup(self):
        """The duel is fought back in the middle, at its usual size."""
        self.__dict__.pop("radius",None)
        players=self.w.players
        for i,q in enumerate(players):
            q.x,q.y,q.z=(i*2-1)*22 if len(players)>1 else 0,32,-158
            q.heading=math.atan2(-q.x,158)
            q.pitch=q.roll=q.turn_rate=q.pitch_rate=q.edge=0
            q.wake.clear()

    def formation(self,p):
        for i in range(4):
            a=p.heading+(i-1.5)*.89
            self.spawn(i,math.sin(a)*135,39+10*(i%2),math.cos(a)*135)

    def intercept(self,t,q,dt,d,angle):
        if getattr(self,"tier",2)==1:
            # Broad attack passes. Break away before a head-on collision.
            return (wrap(angle+2.25) if d<55 else angle),SPEED[t.k]*.9,1.32,8*math.sin(self.clock+t.k)
        # A pursued ace breaks across the chaser, then aims for its six.
        behind=math.cos(q.heading)* (t.z-q.z)+math.sin(q.heading)*(t.x-q.x)
        t.pounce=max(0,t.pounce-dt)
        t.evade=max(0,t.evade-dt)
        if self.clock>=t.next_break and ((abs(angle)>1.95 and d<155) or t.flash or
                                         self.clock>t.next_break+3):
            t.next_break=self.clock+14+t.k*.8
            t.evade=.88
            t.break_side=1 if angle>=0 else -1
            t.pounce=6.8 if q in self.allies else 4.9
            t.burst=0
        t.on_tail=t.pounce>0 and behind<-.78*d and d<150 and abs(angle)<.55
        if t.on_tail and q in self.allies and self.clock-t.warned>24 and self.clock>=self.silence-2.2:
            self.friendly_call(q.who,NAMES[t.k]+" on my tail! Get them off me!")
            t.warned=self.clock
        speed=SPEED[t.k]
        rate=2.5 if t.k==2 else 1.48
        if t.evade:
            # A climbing break, followed by a run at the target’s tail.
            return t.break_side*1.4,94,3.2,23*math.sin(math.pi*t.evade/.88)
        if t.pounce:
            gap=(62,74,50,91)[t.k]
            x=q.x-gap*math.sin(q.heading)-t.x
            z=q.z-gap*math.cos(q.heading)-t.z
            heading=math.atan2(x,z) if math.hypot(x,z)>20 else math.atan2(q.x-t.x,q.z-t.z)
            turn=wrap(heading-t.heading)
            speed=clamp(q.speed+(d-gap)*.7,24,106 if t.k==2 else 91)
            if d<gap*.65:speed=24
            return turn,speed,2.95,5
        turn=wrap(angle+2.25) if d<(120 if t.k==3 else 48) else angle
        if t.k==1:turn+=math.sin(self.clock*1.8)*.85
        return turn,speed,rate,14*math.sin(self.clock+t.spawn_id)

    def stalk(self,p,dt,events):
        w=self.w
        if self.remaining==4 and self.wave==1 and not self.storm:
            self.scramble(p)
            events.append(("bark",None))
        self.reply()
        if self.storm:
            self.storm.step(p,dt,events)
        if self.wave==2 and self.remaining:
            # Escort pairs approach from the edges. Only aces count toward victory.
            if self.stage==8 and ((self.escort_waves==0 and self.clock>=14) or
                    (self.escort_waves==1 and self.remaining<=2 and self.clock>=32)):
                self.escort_waves+=1
                for side in (-1,1):
                    a=p.heading+side*(1.85 if self.escort_waves==1 else .58)
                    escort=self.spawn(4,203*math.sin(a),69,203*math.cos(a))
                    escort.heading=a+math.pi
            self.chatter(p)
            self.fly_pack(dt)
        elif self.clock>1 and not self.storm:
            self.say(0,"Patrol, intercept those fighters!","patrol")
        pilots=[q for q in w.players if q.lives]
        for q in pilots:
            for center in self.islands:
                d=math.dist(pos(q),center)
                if d<23:
                    q.x,q.y,q.z=[v+(x-v)*23/max(.01,d) for x,v in zip(pos(q),center)]
                    q.heading=math.atan2(q.x-center[0],q.z-center[2])
                    q.speed=0
        pack=pilots+[a for a in self.allies if a.lives]
        for t in list(self.parts):
            if t.dead:
                continue
            k=t.k
            if k<4:
                q=min(pack,key=lambda a:(a.who!=RIVALS[k],math.dist(pos(a),pos(t))))
            else:
                q=pack[(t.spawn_id+int(self.clock/9))%len(pack)]
            t.target=q
            d,angle,_=aim(t,pos(q))
            t.cool-=dt
            t.trail=([pos(t)]+t.trail)[:18]
            if self.tier>=2 and k==1 and self.clock>self.next_clone:
                self.say(1,"Three of me. Lucky you!","clone")
                self.next_clone+=12
                for sign in (-1,1):
                    self.spawn(5,t.x+sign*15,t.y,t.z).heading=t.heading+sign
            if k==5 and len(t.trail)==18 and t.cool<-4:
                t.dead=True
                continue
            turn=angle
            speed,rate,height=SPEED[k],1.48,14*math.sin(self.clock+t.spawn_id)
            if k<4:
                turn,speed,rate,height=self.intercept(t,q,dt,d,angle)
            elif k==4:
                if self.clock<2:turn=0
                elif d<48:turn=wrap(angle+2.25)
            else:turn=1.3
            turn=wide_turn(t,k if k<4 else t.spawn_id%4,self.clock,turn,speed,rate,
                           pursuing=bool(t.pounce or t.on_tail),radius=getattr(self,'radius',RADIUS))
            t.bank=clamp(turn,-1,1)
            t.heading+=t.bank*dt*rate
            t.roll=t.bank*.65
            if t.evade and self.tier==3:
                t.roll+=t.break_side*math.tau*2*(1-t.evade/.88)
            advance_ship(t,speed,dt,getattr(self,'radius',RADIUS))
            t.y+=(clamp(q.y+height,16,89)-t.y)*dt
            for x,y,z in self.islands:
                if math.hypot(x-t.x,z-t.z)<42:
                    t.y+=dt*4*(y+32-t.y)
            if k!=5 and not t.evade and t.cool<=0 and abs(angle)<.65 and d<245 and not blocked(pos(t),pos(q),self.islands):
                t.cool=(1.25,2,1.65,3,2.5)[k]/(1+.18*(w.boss_round-1))
                if k==4 and (self.wave==2 or self.storm):t.cool=4.5
                if t.on_tail and k!=3:
                    if t.burst<2:
                        t.cool=.18
                        t.burst+=1
                    else:
                        t.burst=0
                        t.cool=2.6
                else:t.burst=0
                elite=self.tier==3 and k<4
                shot=self.thing("orb",*pos(t),life=3,laser=True,damage=17 if elite else 11)
                t.last_volley=(w.time,4 if elite else 3)
                t.world=w
                end=pos(q)
                if q in self.allies or t.on_tail:
                    lead=d/140*q.speed*.85
                    end=(q.x+lead*math.sin(q.heading),q.y,q.z+lead*math.cos(q.heading))
                shot.velocity=tuple((b-a)*140/max(1,math.dist(pos(t),end)) for a,b in zip(pos(t),end))
                if k==3 and self.tier>=2:
                    shot.seek=q
                    self.say(3,"Special delivery, darling!","seek")
                w.foe_shots.append(shot)
        for s in w.shots+w.foe_shots:
            if hasattr(s,"seek") and s.life>1.75:
                d=max(1,math.dist(pos(s),pos(s.seek)))
                s.velocity=tuple(v+(110*(b-a)/d-v)*dt*4 for a,b,v in zip(pos(s),pos(s.seek),s.velocity))
            if blocked(pos(s),tuple(x+dt*v for x,v in zip(pos(s),s.velocity)),self.islands):
                s.dead=True


class RoyalBattle(Battle):
    """Four palace guards attack in pairs, without Cloudbreak patrols or weather."""
    stage=7
    total=4
    islands=()

    def __init__(self,w,thing):
        super().__init__(w,thing)
        self.banter=4
        self.scramble(next(p for p in w.players if p.lives))
        self.transmission=(0,"Nobody gets past the throne!",2.65)
        self.answer=("lucy","Then we'll go over it!")
        self.silence=6.2

    def formation(self,p):
        for i,(x,y,z) in enumerate(((-72,34,56),(72,34,56),(-148,68,-53),(148,68,-53))):
            t=self.spawn(i,x,y,z)
            t.heading=math.atan2(p.x-x,p.z-z)
