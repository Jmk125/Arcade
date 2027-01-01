'''Mission routes and multi-part encounters. All offsets are in flight coordinates.'''
import math
import caldera, crumb, undertow, biscuit

STAGES = (
    ("PLANET BACKYARD","THE NUTCRACKER","Recover the missing tennis balls."),
    ("FROSTBITE PASS","SPECIAL DELIVERY","Dodge the boxes! Blast both tail lights."),
    ("CRUMB BELT","THE VACUUM","Shoot junk for bombs. Launch one when it inhales!"),
    ("MAGMA MUTT","HOT HYDRANT","Break the valves, dodge the jet, then hit the wing guns!"),
    ("TEMPLE OF FETCH","THE SHUFFLER","Follow the ball. Break its cover and shoot the ball."),
    ("BISCUIT STATION","TREAT TRAP","Hit yellow sliders, then shoot the treats!"),
    ("PERPETUAL TWILIGHT","DREAM SHIFTER","Follow the river, then chase the Dream Shifter."),
    ("KINGDOM OF CATHARSIS","RED COLLAR GUARD","Break the palace ambush. Defeat all four Red Collar aces."),
    ("CLOUDBREAK","RED COLLAR SQUADRON","Clear the patrol and defeat all four rival aces."),
    ("NEON HEIGHTS","NIGHT OWL","Search the skyline. Get a clear look to lock on."),
    ("THE BONEYARD","GRAVEKEEPER","Breach the dreadnought and escape the blast."),
    ("TEMPEST","ADMIRAL QUACKERS","Break the blockade. Sink the Unsinkable."),
    ("MIRAGE","ANUBARK","Follow the beacons. Find the Golden Bone."),
    ("EDGE OF SLEEP","SIR WHISKERS","Breach the palace. Wake Lucy."),
)
BRIEFS = (
    (),
    (("ollie","A delivery truck? Up here in the snow?"),("lucy","I knew that doorbell was real! Nobody gets past this porch.")),
    (("penguin","Those aren't moons. Those are crumbs from the couch."),("lucy","That sound... THE VACUUM! Keep it away from Penguin!")),
    (("baxter","That hydrant's coming up behind us!"),("ollie","Who gave a fire hydrant engines?!")),
    (("lucy","I've played this game before. Watch where the ball goes."),("penguin","I'll keep my eyes on it. They're sewn on pretty tight.")),
    (("baxter","That's the orbital biscuit factory!"),("lucy","I'm just going in for ONE biscuit.")),
    (("baxter","Fresh tracks by the river. Something big went through here."),
     ("lucy","I can smell him. Down into the ravine!"),
     ("ollie","Follow the collars. Watch for rockfalls!")),
    (("penguin","Two moons, gold statues and a city of scratching posts..."),
     ("ollie","All-range flight! Steer to turn, brake to hover. Boost plus brake flips you around."),
     ("baxter","Red Collar guards the throne! Watch both flanks.")),
    (("ollie","Red Collar patrol ahead! Use the floating islands for cover."),("lucy","Watch the storm. We lose radar inside it!")),
    (("penguin","Lucy! That owl is stealing the city lights!"),("lucy","Follow the pink trail! Duck behind a tower when the owl aims.")),
    (("baxter","A whole fleet, torn apart. What did this?"),("lucy","Follow the blue lights through the wrecks. Watch those cables!")),
    (("penguin","I heard a distress call from below the clouds!"),("lucy","That sounds suspiciously like my squeaky duck.")),
    (("ollie","Two suns. One ancient city. And something big under the dunes."),("lucy","I smell a bone. Follow me!")),
    (("lucy","That star just opened its eyes."),("penguin","All thirteen worlds are pulling us in!")),
)
ROUTES = (
    (),
    ("patrol","slalom","gates","chase","ridge","patrol","slalom","chase","gates"),
    ("rocks","patrol","rocks","chase","swarm","rocks","gates","chase","rocks"),
    ("ridge","swarm","vents","chase","slalom","vents","ridge","chase","swarm"),
    ("gates","slalom","patrol","chase","gates","ridge","gates","chase","slalom"),
    ("swarm","gates","patrol","chase","swarm","gates","swarm","chase","gates"),
)


def route(stage):
    result=[]
    def add(z,kind,**kw):
        result.append((z,kind,kw))
    add(60,"say",key="start")
    for j,wave in enumerate(ROUTES[stage]):
        z=180+j*960
        side=(-1)**(stage+j)
        if wave=="chase":
            add(z,"chase",who="baxter" if j==3 else "penguin")
        elif wave=="gates":
            for k in range(3):
                x=side*(k-1)*27
                add(z+k*290,"arch",x=x)
                add(z+k*290+40,"ring",x=x,y=18)
        elif wave=="slalom":
            for k in range(6):
                add(z+k*124,"tree",x=side*(22 if k%2 else -22)+k-3)
        elif wave=="ridge":
            for k in range(5):
                add(z+k*145,"turret",x=side*(k*19-38))
        elif wave in ("rocks","vents"):
            for k in range(9):
                add(z+k*86,"mine",x=((k*37+j*13)%97)-48,y=10+(k*13+j)%38)
        else:
            for k in range(5):
                add(z+k*74,"drone",x=side*(k-2)*19,y=18+(k%2)*21 if wave=="swarm" else 22+abs(k-2)*7)
        if j in (0,3,5,8):
            x,y={0:(-19,31),3:(22,21),5:(-24,35),8:(17,26)}[j]
            add(z+770,"poop",x=x*(-1)**stage,y=y)
        elif j==4:
            add(z+770,"bombs",x=14,y=32)
        else:
            add(z+770,"smallbone",x=side*16,y=24)
    for z,x in ((2380,-9),(5260,10),(9050,0)):
        add(z,"bone",x=x,y=18)
    if stage==1:
        import tundra
        result.extend(tundra.route())
    if stage==2:
        result=[(z+crumb.LENGTH+undertow.EXTRA if z>=4900 else z,k,data) for z,k,data in result]
        result.extend(crumb.patrols())
    if stage==3:
        result=[row for row in result if row[0]+420<caldera.START-150]
        result.extend(caldera.route())
    return sorted(result,key=lambda row:row[0])


class Encounter:
    def __init__(self,w,thing,events):
        self.w,self.stage,self.thing=w,w.stage,thing
        self.head=w.boss=thing("boss",0,31,w.z+260,radius=0,hp=1)
        w.things.append(self.head)
        self.parts=[]
        self.round=0
        self.fire=1.6 if self.stage==1 else 2.5
        self.pull=False
        self.mult=2*len(w.players)
        self.phase="guards"
        self.total=(48,1,56,46,42)[self.stage-1]*self.mult
        if self.stage==2:
            self.phase="spit"
            self.total=1
            self.clock=self.sent=0
        elif self.stage==3:
            self.phase="valves"
            self.clock=self.pitch=self.spin=0
            self.fire=1.4
            for side in (-1,1):
                self.part(32*side,0,16,"guard")
        elif self.stage==4:
            self.shuffle()
        elif self.stage==5:
            biscuit.install(self)
        else:
            for sign in (-1,1):
                self.part(sign*25,-6,10,"guard")
        self.remaining=self.total
        events.extend([("boss",None),("tip",STAGES[self.stage][2])])

    def part(self,x,y,hp,role):
        t=self.thing("target",x,31+y,self.head.z-3,radius=7.5,hp=hp*self.mult,
                     dx=x,dy=y,role=role,slide=0)
        self.parts.append(t)
        self.w.things.append(t)
        return t

    def shuffle(self):
        self.reveal=(2.65,2.25,3.0)[self.round]
        self.phase="show"
        self.clock=0
        self.parts=[]
        self.jump=None
        self.transferred=False
        self.misses=0
        self.fire=2.4
        self.slots=((-32,0),(0,0),(32,0)) if not self.round else (
            (-36,-11),(0,-11),(36,-11),(-19,16),(19,16))
        for x,y in self.slots:
            t=self.part(x,y,6,"cup")
            t.radius=t.dz=0
        self.secret=self.w.rng.choice(self.parts)
        self.swaps=[]
        order=list(self.parts)
        for i in range((3,5,6)[self.round]):
            # Trade levels on every exchange. The ball moves first.
            a=order.index(self.secret) if not i else self.w.rng.randrange(len(order))
            b=self.w.rng.choice([j for j in range(len(order)) if j!=a and
                                 (not self.round or (j<3)!=(a<3))])
            self.swaps.append((order[a],order[b],self.slots[a],self.slots[b]))
            order[a],order[b]=order[b],order[a]
        if self.round==2:
            mid=list(self.parts)
            for a,b,_,_ in self.swaps[:3]:
                i,j=mid.index(a),mid.index(b)
                mid[i],mid[j]=b,a
            x=self.slots[mid.index(self.secret)][0]
            self.destination=self.w.rng.choice([p for p,(u,_) in zip(mid,self.slots) if abs(x-u)>=35])

    def animate_cups(self,dt,events):
        self.clock+=dt
        if self.clock<self.reveal:return
        self.phase="shuffle"
        elapsed=self.clock-self.reveal
        speed=(.84,.87,.76)[self.round]
        # Pause the swaps while the real orb leaps between the covers.
        if self.round==2 and elapsed>=3*speed:
            f=(elapsed-3*speed)/1.1
            if f<1:
                if not self.jump:events.append(("ring",None))
                self.jump=(self.secret,self.destination,f)
            elif not self.transferred:
                self.transferred=True
                self.secret=self.destination
                self.jump=None
            elapsed-=min(1.1,elapsed-3*speed)
        pos=elapsed/speed
        for i,(a,b,(x,y),(u,v)) in enumerate(self.swaps):
            if i>pos:break
            f=min(1,pos-i)
            arc=math.sin(math.pi*f)
            f=(1-math.cos(math.pi*f))*.5
            a.dx,b.dx=x+(u-x)*f,u+(x-u)*f
            a.dy,b.dy=y+(v-y)*f,v+(y-v)*f
            if self.round:
                a.dz,b.dz=-28*arc,28*arc
            else:
                a.dy+=13*arc
                b.dy-=13*arc
        if pos>=len(self.swaps):
            self.phase="choose"
            self.clock=0
            for t in self.parts:t.radius=11

    def retaliation(self,t,events):
        self.misses+=1
        # Aimed fan with clear gaps between lanes at the player's depth.
        width=min(4,self.misses+self.round)
        for j in range(-width,width+1):
            self.w.throw(t,0,90+10*self.round)
            s=self.w.foe_shots[-1]
            s.skin=4
            s.vx+=j*21
            if self.round==2:s.vy+=(-1)**j*9
        events.append(("rupture",None))

    def loose_ball(self,dt):
        self.clock+=dt
        t=self.secret
        f=self.clock
        blend=min(1,f/.85)
        t.dx=self.origin[0]*(1-blend)+blend*43*math.sin(f*1.65)
        t.dy=self.origin[1]*(1-blend)+blend*17*math.sin(f*3.3)
        t.dz=-26-23*math.sin(f*2.2)
        t.radius=14 if f>.7 else 0

    def tick(self,dt,events):
        h,w=self.head,self.w
        h.z=w.z+max(152,260-h.t*60)
        if self.stage==2:return self.vacuum(dt,events)
        if self.stage==3:return self.hydrant(dt,events)
        if self.stage==5:biscuit.mechanism(self,dt)
        if self.stage==1:
            h.x=math.sin(h.t*.64)*16
            h.y=30+math.sin(h.t*1.5)*3
        if self.phase in ("show","shuffle"):
            self.animate_cups(dt,events)
        elif self.phase=="tennis":
            self.loose_ball(dt)
        elif self.phase=="choose":
            self.clock+=dt
        for p in self.parts:
            p.x,p.y,p.z=h.x+p.dx,h.y+p.dy,h.z-3+getattr(p,'dz',0)
            if p.role=="treat":
                p.slide=min(1,p.slide+dt*2.6)
                if p.slide>=1:
                    p.radius=7
        if self.phase in ("show","shuffle"):
            return
        self.fire-=dt
        if self.fire>0:
            return
        extra=w.round_number()-1
        self.fire=(1.55,1.8,2.1,2.6,1.6)[self.stage-1]/(1+.12*extra)
        spread={1:25,3:48,5:18}.get(self.stage,0)
        count={1:3,3:5,5:2}.get(self.stage,1)+2*extra
        spread+=extra*14
        for i in range(count):
            off=spread*(2*i/max(1,count-1)-1)
            w.throw(self.secret if self.phase=='tennis' else h,4,85 if self.stage==1 else 105)
            shot=w.foe_shots[-1]
            shot.vx+=off
            shot.skin=self.stage

    def intake(self):
        h=self.head
        return h.x+9*math.sin(h.t*1.6),h.y-15,h.z-32

    def vacuum(self,dt,events):
        w,h=self.w,self.head
        self.clock+=dt
        h.x,h.y=19*math.sin(h.t*.57),41+6*math.sin(h.t)
        x,y,z=self.intake()
        if self.phase=="spit":
            count=3+2*w.boss_round
            if self.sent<count and self.clock>=.75+self.sent*.65:
                i=self.sent
                live=[p for p in w.players if p.lives]
                p=live[i%len(live)]
                t=self.part(0,0,1,"junk")
                t.hp=1
                t.x,t.y,t.z=x,y,z
                t.vz=(z-w.z)/1.65
                t.vx=(p.x-x+(-1)**i*(14 if i%3 else 0))/1.65
                t.vy=(p.y-y)/1.65
                t.variant=i%3
                self.sent+=1
                events.append(("flyby",None))
                if 0<i<w.boss_round:
                    w.spawn("drone",dict(x=(-1)**i*38,y=34),events)
                    w.things[-1].z=h.z-9
            if self.clock>2+count*.65:
                self.phase="inhale"
                self.pull=True
                self.clock=0
                events.append(("clink",None))
        else:
            for p in w.players:
                if not p.lives or p.rolling():continue
                p.x+=(x-p.x)*dt*1.05
                p.y+=(y-p.y)*dt*1.05
                if self.clock>1.35 and math.hypot(p.x-x,p.y-y)<10:
                    p.hurt(13,events)
            if self.clock>4 and not any(p.bomb for p in w.players):
                self.clock=self.sent=0
                self.phase="spit"
                self.pull=False
        for t in self.parts:
            if t.dead:continue
            t.x+=t.vx*dt
            t.y+=t.vy*dt
            t.z=w.z+t.vz*(1.65-t.t)
            if t.t>=1.65:
                for p in w.players:
                    if p.lives and not p.rolling() and math.hypot(p.x-t.x,p.y-t.y)<9:
                        p.hurt(12,events)
                t.dead=True
        self.parts=[t for t in self.parts if not t.dead]

    def swallow(self,p,dt,events):
        bomb=p.bomb
        dest=self.intake()
        bomb.tail=bomb.xyz
        f=min(1,dt*255/max(.01,math.dist(dest,bomb.xyz)))
        bomb.xyz=tuple(a+(b-a)*f for a,b in zip(bomb.xyz,dest))
        if f<1:return
        p.bomb=None
        self.pull=False
        self.remaining=0
        self.w.blasts.append([*dest,0,3.6,"bomb"])
        events.append(("bomb_blast",None))
        self.w.strike(self.head,1,events)

    def hydrant(self,dt,events):
        w,h=self.w,self.head
        self.clock+=dt
        self.fire-=dt
        if self.phase in ("charge","jet"):
            if not self.tracked.lives:
                self.tracked=next(p for p in w.players if p.lives)
            # The nozzle has a limited slew rate. Banking across it outruns the stream.
            goal=self.tracked.x,self.tracked.y
            rate=(35 if self.phase=="charge" else 24)+4*w.boss_round
            f=min(1,rate*dt/max(.001,math.dist(self.aim,goal)))
            self.aim=tuple(a+(b-a)*f for a,b in zip(self.aim,goal))
        if self.phase=="valves":
            h.x=12*math.sin(h.t*.7)
            h.y=29+4*math.sin(h.t)
        elif self.phase=="pivot":
            f=min(1,self.clock/1.15)
            self.pitch=math.pi*.5*f*f*(3-2*f)
            if f==1:
                self.phase="charge"
                self.clock=0
                live=[p for p in w.players if p.lives]
                self.tracked=live[(w.boss_round-1)%len(live)]
                self.aim=(self.tracked.x,self.tracked.y)
                events.append(("clink",None))
        elif self.phase=="charge":
            if self.clock-dt<1.6<=self.clock:events.append(("sonar",None))
            if self.clock>2.25:
                self.phase="jet"
                self.clock=0
                events.append(("rupture",None))
        elif self.phase=="jet":
            for p in w.players:
                if p.lives and not p.rolling() and math.dist((p.x,p.y),self.aim)<13:
                    p.hurt(24,events)
            if self.clock>1.65:
                self.phase="guns"
                self.clock=0
                self.fire=.48
                for side in (-1,1):
                    self.part(side*32,0,12,"gun")
        if self.phase=="guns":
            self.spin+=dt*(.65+.13*w.boss_round)*(-1 if w.boss_round==2 else 1)
            h.x*=max(0,1-dt*2)
            h.y+=(30-h.y)*dt*2
        for t in self.parts:
            if t.dead:continue
            t.x=h.x+t.dx*math.cos(self.spin)
            t.y=h.y-t.dx*math.sin(self.spin)
            t.z=h.z-(13 if t.role=="gun" else 4)
            if self.fire<=0:
                w.throw(t,3,145 if self.phase=="guns" else 110)
                w.foe_shots[-1].skin=3
        if self.fire<=0:
            self.fire=(1.5 if self.phase=="valves" else .61)/(1+.18*(w.boss_round-1))

    def hit(self,t,power,events,shooter=None):
        if not t.radius or t.dead:
            return False
        if self.stage==5 and t in self.tools:return biscuit.tool_hit(self,t,power,events)
        if t.role=="junk":
            t.dead=True
            self.w.blasts.append([t.x,t.y,t.z,0,.8])
            if shooter and shooter.bombs<5:
                shooter.bombs+=1
                shooter.toast,shooter.timer="+1 BOMB",1.2
                events.append(("pickup",None))
            else:events.append(("boom",None))
            return True
        damage=min(power,t.hp)
        t.hp-=damage
        if t.role!="cup" or t is self.secret:
            self.remaining-=damage
        t.flash=.1
        if t.hp:
            events.append(("chip",None))
            return True
        w=self.w
        events.append(("boom",None))
        w.blasts.append([t.x,t.y,t.z,0,1])
        if t.role=="slider":
            t.role,t.hp,t.radius="treat",8*self.mult,0
            return True
        if t.role=="cup" and t is self.secret:
            t.role,t.hp,t.radius="orb",6*self.mult,7
            self.phase="orb"
            for part in self.parts:
                if part!=t:
                    part.dead=True
            return True
        t.dead=True
        if t.role=="cup":
            if self.round:self.retaliation(t,events)
            self.fire=1.6 if self.round else 0
            return True
        if t.role=="orb":
            self.round+=1
            if self.round<3:
                self.shuffle()
                return True
            self.phase="tennis"
            self.clock=0
            self.origin=t.dx,t.dy
            t.role,t.hp,t.radius,t.dead="tennis",10*self.mult,0,False
            self.parts=[t]
            self.fire=2.5
            events.extend([("squeak",None),("route_radio",("lucy","Wait. Is that MY tennis ball?!"))])
            return True
        if all(p.dead for p in self.parts):
            if self.phase=="valves":
                self.phase="pivot"
                self.clock=0
                events.append(("flyby",None))
            elif self.phase=="guards" and self.stage!=5:
                self.phase="core"
                self.part(0,6,28,"core")
                events.append(("tip","Core exposed! Fire at the flashing center!"))
            else:
                w.strike(self.head,1,events)
        return True
