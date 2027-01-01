"""Star Dog's world: the ship, the squirrels and the mission.  No drawing or sound here.

x is left/right, y is height above the ground, z is distance flown.  step() returns a list of
(event, detail) pairs for the screen and the speaker to react to.
"""
import math
from mounts import muzzle_offset
import random
import crew
import tundra
import sorties, ravine, caldera, crumb, undertow
import dreams
import ordnance
import catharsis
import cloudbreak
import neon
import boneyard, tempest, mirage, edge
import temple
import biscuit, express
MISSIONS={4:temple,5:biscuit,9:express,10:boneyard,11:tempest,12:mirage,13:edge}
from pursuit import Pursuit

LIMIT_X, LOW, HIGH = 60.0, 5.0, 56.0
CRUISE, BOOST, BRAKE = 90.0, 170.0, 50.0
SHOT_SPEED, FOE_SHOT = 520.0, 95.0
FULL = 100.0
BOSS_AT = 9400.0        # distance at which the boss appears
THREE_PASS_BOSSES = (0,1,2,3,5,9)


class Thing:
    def __init__(self, kind, x, y, z, **extra):
        self.kind, self.x, self.y, self.z = kind, float(x), float(y), float(z)
        self.hp, self.radius, self.t, self.dead, self.flash = 1, 4.0, 0.0, False, 0.0
        self.vx = self.vy = self.vz = 0.0
        self.__dict__.update(extra)


class Shot:
    canyon=None

    def __init__(self, x, y, z, vx, vy, vz):
        self.x, self.y, self.z, self.vx, self.vy, self.vz = x, y, z, vx, vy, vz
        self.power = self.level = 1
        self.life, self.dead = 2.0, False

    def at_z(self,z):
        dt=(z-self.z)/self.vz
        x=self.x+self.vx*dt
        if self.canyon:
            x-=self.canyon.center(z)
        return x,self.y+self.vy*dt,z


def script():
    """The mission as (distance, kind, details), nearest first."""
    out = []

    def add(at, kind, **kw):
        out.append((at, kind, kw))

    for z,x,y in [(360,-16,37),(2960,16,28),(5550,-20,22),(7940,23,34)]:
        add(z,"poop",x=x,y=y)
    for z,x,y in [(1710,14,30),(3540,-15,20),(4630,18,30),(7410,0,18),(8450,-14,26)]:
        add(z,"smallbone",x=x,y=y)
    add(60, "say", key="start")
    for i, x in enumerate((-24, 0, 24)):
        add(350 + i * 60, "drone", x=x, y=24)
    add(800, "say", key="rings")
    for i in range(4):
        add(850 + i * 170, "ring", x=(-22, 0, 22, 0)[i], y=(18, 30, 18, 24)[i])
    for i in range(5):
        add(1500 + i * 45, "drone", x=-40 + i * 20, y=34)
    add(1900, "say", key="trees")
    for i, x in enumerate((-30, 25, -8, 40, -42, 12, -24, 32)):
        add(2000 + i * 150, "tree", x=x)
    add(2500, "bone", x=0, y=20)
    add(3400, "chase", who="baxter")
    for i in range(6):
        add(4000 + i * 80, "mine", x=(-30, 10, 34, -12, 22, -36)[i], y=(16, 30, 22, 40, 12, 28)[i])
    add(4300, "ring", x=0, y=26)
    for i, x in enumerate((-34, 34, -20, 20)):
        add(4700 + i * 140, "turret", x=x)
    add(5100, "bombs", x=0, y=22)
    for i in range(4):
        add(5500 + i * 40, "drone", x=-36 + i * 24, y=18 + (i % 2) * 18)
    add(5900, "chase", who="penguin")
    for i, x in enumerate((0, -36, 36)):
        add(6600 + i * 260, "arch", x=x)
    add(6900, "bone", x=-36, y=14)
    for i in range(5):
        add(7400 + i * 55, "drone", x=30 - i * 15, y=40 - i * 6)
    add(7900, "chase", who="ollie")
    for i in range(6):
        add(8200 + i * 120, "tree" if i % 2 else "mine", x=(-20, 28, 6, -34, 18, -4)[i], y=24)
    add(8950, "bone", x=0, y=24)
    add(9100, "ring", x=0, y=24)
    out.sort(key=lambda e: e[0])
    return out


class Pilot:
    def __init__(self, world, who):
        self.world, self.who = world, who
        self.level = 1
        self.boosting=False
        self.ice=self.freeze_timer=self.shatter=0.
        self.surge=0.
        self.hit_time=-10.
        self.flow_offset=0.
        self.last_volley = (-1.0, 1)
        self.toast, self.timer = "", 0.0
        self.x, self.y, self.z = 0.0, 22.0, 0.0
        self.vx = self.vy = 0.0
        self.speed = CRUISE
        self.health, self.lives, self.bombs, self.boost = FULL, 3, 3, 1.0
        self.lean = 0.0
        self.horizon = 0.0
        self.roll, self.roll_dir, self.roll_time = 0.0, 0, 0.0
        self.safe, self.cool, self.bomb = 0.0, 0.0, None
        self.boost_locked = False

    # ---- the player -------------------------------------------------------
    def hurt(self, amount, events):
        if not self.lives or self.safe > 0 or self.world.state != "fly":
            return
        was = self.health
        self.health -= round(amount*(1+getattr(self.world,"rank",0)*.04))
        self.safe = 0.9
        self.hit_time=self.world.time
        events.append(("hurt", amount))
        if self.health <= 0:
            self.ice=self.freeze_timer=0.
            self.lives -= 1
            self.level=1
            self.bomb=None
            self.last_volley=(-1,1)
            self.timer=0
            events.append(("laser_reset",self.who))
            self.world.blasts.append([self.x, self.y, self.z, 0.0, 2.0])
            events.append(("boom", None))
            if self.lives <= 0:
                self.health = 0
                if not any(p.lives for p in self.world.players):
                    self.world.state = "over"
                    events.append(("over", None))
            else:
                self.health, self.safe, self.x, self.y = FULL, 3.0, 0.0, 24.0
                self.world.foe_shots.clear()
                events.append(("say", "down"))
        elif was > 30 >= self.health:
            events.append(("say", "low"))
        elif was >= 75 > self.health:
            events.append(("say", "hit"))

    def rolling(self):
        return self.roll_time > 0

    def volley(self,events):
        self.cool=(0,.17,.17,.12,.09)[self.level]
        if getattr(self,"sugar",0):
            self.cool=.075
            self.last_volley=(self.world.time,4)
            events.append(("nova",None))
            return self.muzzles()
        self.last_volley=(self.world.time,self.level)
        events.append((("","laser","twin","super","nova")[self.level],None))
        return self.muzzles()

    def muzzles(self):
        if getattr(self,'sugar',0):return (-3,0,3)
        return (0,) if self.level==1 else (-2.6,2.6)

    def fire(self, events):
        aim = self.aim_at()
        for off in self.volley(events):
            self.world.shots.append(self.laser_path(off,aim))

    def laser_path(self,off,aim):
        """Build the same launch ray for the guns and the range markers."""
        dx,dy,dz=muzzle_offset(off,self.roll,self.vx/62*.18,self.vy/46*.22) if off else (0,-.6,4)
        sx,sy,sz=self.x+dx,self.y+dy,self.z+dz
        vx,vy=self.vx*1.6,self.vy*1.6
        if aim:
            t=max(.05,(aim.z-sz)/SHOT_SPEED)
            vx,vy=(aim.x-sx)/t,(aim.y-sy)/t
        shot=Shot(sx,sy,sz,vx,vy,SHOT_SPEED+self.speed)
        shot.owner=self
        if self.world.stage==12 and self.world.mission.section==1:
            # Fly a straight world-space line along the launch tangent, even
            # after the pilot turns or chooses a different fork.
            canyon=shot.canyon=self.world.mission
            shot.x+=canyon.center(sz)
            shot.vx+=shot.vz*canyon.slope(self.z)
            if aim:
                shot.vx=(aim.x+canyon.center(aim.z)-shot.x)*shot.vz/(aim.z-sz)
        shot.level=self.level
        shot.power=2 if self.level>=3 else 1
        if getattr(self,'sugar',0):shot.level,shot.power,shot.overloaded=4,3,True
        return shot

    def range_marks(self):
        aim=self.aim_at()
        rays=[self.laser_path(off,aim) for off in self.muzzles()]
        for distance in (75,150):
            yield [ray.at_z(self.z+distance) for ray in rays],aim is not None

    def aim_at(self):
        if not self.world.aim_assist:
            return None
        ray=self.laser_path(0,None)
        best, score = None, 1.0
        for t in self.world.things:
            if hasattr(t,"passage") and t.passage!=self.passage:continue
            if getattr(t,'role',None)=='captive':continue
            if t.dead or not t.radius or t.kind not in ("target","drone", "mine", "chaser", "turret", "boss", "paw", "boulder"):
                continue
            d = t.z - self.z
            if not 25 < d < 330:
                continue
            x,y,_=ray.at_z(t.z)
            miss = math.hypot(t.x-x,t.y-y)
            off = miss / (t.radius + 5.0)
            if off < score:
                if ray.canyon and ray.canyon.obstruction(self.laser_path(0,t),ray.z,t.z):
                    continue
                best, score = t, off
        return best

    def use_bomb(self,events,arena=None):
        if self.bomb is not None:
            self.bomb.explode(self,events)
        elif self.bombs>0:
            self.bombs-=1
            self.bomb=ordnance.Bomb(self,arena)
            events.append(("flyby",None))
            if not arena:events.append(("say","bomb"))

    def drive(self,dt,boost,brake):
        # Both maneuvers share the capacitor. Release after exhausting it.
        if not (boost or brake) and self.boost>.3:
            self.boost_locked=False
        use=(boost or brake) and not self.boost_locked and self.boost>0
        self.boosting=bool(use and boost)
        # Integrate excess speed so passing particles never jump on throttle changes.
        if use:
            self.flow_offset+=dt*(1.15 if self.boosting else -.5)
        if use:
            self.boost=max(0,self.boost-dt*.55)
            if not self.boost:self.boost_locked=True
        else:
            self.boost=min(1,self.boost+dt*.3)
        return use

    def slingshot(self,events,roll=False):
        self.surge=.78
        if roll and not self.rolling():
            self.spin(0,1 if self.vx>=0 else -1,events)

    def throttle(self, dt, boost=False, brake=False, **unused):
        use=self.drive(dt,boost,brake)
        want = (BOOST if boost else BRAKE) if use else CRUISE
        if self.world.stage==1:want*=1-.32*self.ice
        if self.world.stage==3:
            heat=caldera.heat(self.world.z)
            if heat:
                # A short brake pulse still buys time without cancelling the surge.
                want=CRUISE+90*heat+(want-CRUISE)*(1-.55*heat)
                self.flow_offset+=dt*heat
                self.boosting |= heat>.4 and want>CRUISE+50
        if self.world.stage==6 and self.world.encounter:
            want+=45+50*min(1,self.world.encounter.burst*2)
        elif self.world.boss and not self.world.boss.dead:
            want = CRUISE
        self.surge=max(0,self.surge-dt)
        if self.surge:
            self.boosting=True
            self.flow_offset+=dt*1.5
        return want

    def spin(self,dt,roll,events):
        self.roll_time=max(0,self.roll_time-dt)
        if roll and not self.roll_time:
            self.roll_dir,self.roll_time=roll,.55
            events.append(("roll",None))
        progress=1-self.roll_time/.55
        self.roll=self.lean+(self.roll_dir*math.tau*3*progress if self.rolling() else 0)

    def tilt_camera(self,steer,dt):
        # The camera follows steering, never the ship's barrel-roll angle.
        target=max(-5.0,min(5.0,steer*3.6))
        self.horizon+=(target-self.horizon)*(1-math.exp(-dt*6.5))
        if not target and abs(self.horizon)<.06:self.horizon=0.

    def bank_turn(self, steer, bank, dt):
        # The bumper owns roll. Steering into the bank still tightens the turn.
        hard = steer * bank > 0
        lean = bank * 1.18 if bank else steer * .46
        self.lean += (lean - self.lean) * min(1, dt * 12)
        turn=steer * (1.6 if hard else 1)
        self.tilt_camera(turn,dt)
        return turn

    def fly(self, dt, events, steer=0, climb=0, roll=0, fire=False, bomb=False, bank=0, **unused):
        self.timer = max(0, self.timer-dt)
        # steering
        turn = self.bank_turn(steer, bank, dt)
        dx,dy=turn*62,climb*46
        if self.world.stage==1:
            tundra.weather(self,dt,roll,events)
            if not self.lives:return
            dx=dx*(1-.35*self.ice)+tundra.wind(self.z)
            dy=dy*(1-.38*self.ice)-12*self.ice
        response=9
        if self.world.stage==5:
            if self.world.mission.section==3:response=3.4
            if self.world.mission.section==4 and not self.world.mission.holding:
                dx-=self.x*.34
                dy+=(30-self.y)*.32
        self.vx += (dx-self.vx) * min(1.0, dt * response)
        self.vy += (dy-self.vy) * min(1.0, dt * response)
        extra=crumb.expansion(self.z) if self.world.stage==2 else 0
        width=LIMIT_X+36*extra
        if self.world.stage==1:width+=24*tundra.cold(self.z)
        self.x = max(-width, min(width, self.x + self.vx * dt))
        self.y = max(LOW-22*extra, min(HIGH+22*extra, self.y + self.vy * dt))
        self.safe = max(0.0, self.safe - dt)

        self.spin(dt,roll,events)
        if self.world.stage==4 and not bank:
            self.roll+=.47*temple.bank(self)
        self.cool -= dt
        if fire and self.cool <= 0:
            self.fire(events)
        if bomb:
            self.use_bomb(events)

    def touch(self,t,events):
        dx, dy = self.x - t.x, self.y - t.y
        if t.kind == "tree":
            if abs(dx) < 6.5 and self.y < t.tall or math.hypot(dx, self.y - t.tall) < 11:
                self.hurt(22, events)
        elif t.kind == "arch":
            leg = 16 < abs(dx) < 25 and self.y < 36
            beam = abs(dx) < 25 and 30 < self.y < 40
            if leg or beam:
                self.hurt(22, events)
            elif abs(dx) <= 16 and self.y <= 30:
                self.world.score += 150
                events.append(("ring", None))
        elif math.hypot(dx, dy) < t.radius + 3.5:
            if t.kind in ("biscuit","ultimate"):
                self.world.mission.snack(self,t,events)
            elif t.kind == "ring":
                t.dead = True
                self.health = min(FULL, self.health + 12)
                self.world.score += 200
                events.append(("ring", None))
            elif t.kind == "poop":
                t.dead = True
                if self.level < 4:
                    self.level += 1
                    self.toast = ("TWIN LASERS","SUPER TWINS","NOVA TWINS")[self.level-2]
                else:
                    self.world.score += 300
                    self.toast = "MAX  +300"
                self.timer = 2
                events.extend([("pickup",None),("say","poop")])
            elif t.kind in ("bone","smallbone"):
                t.dead = True
                self.health = min(FULL, self.health + (45 if t.kind=="bone" else 20))
                events.append(("pickup", None))
                events.append(("say", "bone"))
            elif t.kind == "bombs":
                t.dead = True
                self.bombs = min(5, self.bombs + 1)
                events.append(("pickup", None))
            elif t.kind in ("drone", "mine", "turret"):
                t.dead = True
                self.world.blasts.append([t.x, t.y, t.z, 0.0, 1.0])
                events.append(("boom", None))
                self.hurt(20, events)

    def move_bomb(self,dt,events):
        if self.bomb is not None:
            self.bomb.step(self,dt,events)


class World(Pilot):
    def __init__(self, seed=1, pilots=("lucy",), stage=0):
        if len(pilots) not in (1,2) or len(set(pilots))!=len(pilots) or not set(pilots)<=crew.CREW.keys():
            raise ValueError("Choose one or two distinct pilots")
        super().__init__(self,pilots[0])
        self.players = [self] + [Pilot(self,who) for who in pilots[1:]]
        if len(self.players)==2:
            self.x,self.players[1].x = -11,11
        self.crossings={}
        self.rockfalls=caldera.rockfalls(Thing) if stage==3 else {}
        self.rift=undertow.Rift() if stage==2 else None
        self.score,self.kills,self.time = 0,0,0.0
        self.rng = random.Random(seed)
        self.things, self.shots, self.foe_shots, self.blasts = [], [], [], []
        self.boss_round=1
        self.retreat=0.0
        self.wave_section=-1
        self.aim_assist=True
        self.stage,self.encounter=stage,None
        routes={0:script,6:ravine.route,7:catharsis.route,8:cloudbreak.route,9:neon.route,10:list,11:tempest.route,12:list,13:list}
        self.pending=routes[stage]() if stage in routes else dreams.route(stage)
        self.boss_at={1:tundra.BOSS,2:BOSS_AT+crumb.LENGTH+undertow.EXTRA,3:caldera.BOSS,6:ravine.LENGTH,7:5100,8:4000,9:4300}.get(stage,BOSS_AT)
        self.wingmen = {who: True for who in crew.pack(pilots) if who not in pilots}
        self.boss, self.state, self.end_wait = None, "fly", 0.0
        self.boost_locked = False
        self.mission=None
        if stage in MISSIONS:
            self.mission=MISSIONS[stage].Mission(self,Thing)

    # ---- spawning ---------------------------------------------------------
    def spawn(self, kind, kw, events):
        ahead = self.z + 420
        if kind == "say":
            events.append(("say", kw["key"]))
        elif kind in ("battery","lock"):
            self.things.append(Thing("turret",kw["x"],kw["y"],kw["gate"],style=kind,
                                     gate=kw["gate"],hp=3 if kind=="battery" else 2,
                                     radius=10,side=1 if kw["x"]>0 else -1,fire=0,yaw=0,roll=0))
        elif kind == "drone":
            self.things.append(Thing("drone", kw["x"], kw["y"], ahead, hp=1, radius=6.5, home=(kw["x"], kw["y"]),
                                     fire=self.rng.uniform(1.0, 2.4), phase=self.rng.uniform(0, 6.28)))
            if kw.get("patrol"):self.things[-1].patrol=True
            if "channel" in kw:self.things[-1].channel=kw["channel"]
        elif kind == "mine":
            self.things.append(Thing("mine", kw["x"], kw.get("y", 24), ahead, hp=2, radius=5.5))
        elif kind == "ring":
            self.things.append(Thing("ring", kw["x"], kw["y"], ahead, radius=9.0))
        elif kind in ("bone", "smallbone", "poop", "bombs"):
            self.things.append(Thing(kind, kw["x"], kw["y"], ahead, radius=8.0))
        elif kind == "tree":
            self.things.append(Thing("tree", kw["x"], 0, ahead, radius=7.0, tall=self.rng.uniform(46, 66)))
        elif kind == "arch":
            self.things.append(Thing("arch", kw["x"], 0, ahead, radius=0.0))
        elif kind == "turret":
            self.things.append(Thing("turret", kw["x"], 4, ahead, hp=3, radius=7.0, fire=1.2))
        elif kind == "chase":
            who = list(self.wingmen)[crew.WINGMEN.index(kw["who"]) % len(self.wingmen)]
            if self.wingmen[who]:
                side = -1 if self.rng.random() < 0.5 else 1
                self.things.append(Thing("friend", side * 20, 26, self.z + 130, radius=0.0, who=who, side=side))
                self.things.append(Thing("chaser", side * 20, 26, self.z + 105, hp=3, radius=7.5, who=who,
                                         left=9.0))
                events.append(("help", who))

    def spawn_boss(self, events):
        if self.stage==9:
            self.encounter=neon.NightOwl(self,Thing)
            return
        if self.stage==8:
            self.encounter=cloudbreak.Battle(self,Thing)
            return
        if self.stage==7:
            self.encounter=cloudbreak.RoyalBattle(self,Thing)
            return
        if self.stage:
            self.encounter=dreams.Encounter(self,Thing,events)
            return
        z = self.z + 260
        head = Thing("boss", 0, 34, z, hp=60, radius=19.0, fire=2.0)
        paws = [Thing("paw", side * 30, 22, z - 12, hp=28, radius=10.5, side=side, fire=1.0 + side * 0.4)
                for side in (-1, 1)]
        self.boss = head
        self.things.append(head)
        self.things.extend(paws)
        self.boss_total = head.hp + sum(p.hp for p in paws)
        events.append(("say", "boss"))
        events.append(("boss", None))

    def paws(self):
        return [t for t in self.things if t.kind == "paw" and not t.dead]

    def round_number(self):
        if self.stage==13:return max(1,min(3,self.mission.section-6))
        if self.stage==4:return min(3,self.encounter.round+1)
        if self.stage==6:return self.encounter.form+1 if self.encounter else 1
        if self.stage==7:return max(1,(self.encounter.life+2)//3)
        if self.stage==10:return {1:1,2:2,4:3}.get(self.mission.section,1)
        if self.stage==11:return self.mission.section
        if self.stage==12:return (self.mission.section-3)%3+1
        return self.boss_round

    def regroup(self,dt,commands,events):
        # Keep piloting between passes. Discard outgoing shots before repairs.
        self.retreat=max(0,self.retreat-dt)
        free=self.stage in (8,9)
        if not free:
            self.z+=self.speed*dt
            f=1-self.retreat/2.4
            h=self.boss
            h.z=self.z+self.departure+(260-self.departure)*f+158*math.sin(math.pi*f)**2
            h.x=self.leave_x*(1-f)
            h.y=self.leave_y+(31-self.leave_y)*f
            h.t+=dt
            h.flash=0
        for p,c in zip(self.players,commands):
            if not p.lives:continue
            c=dict(c,fire=False,bomb=False)
            if free:
                self.encounter.fly(p,c,dt,events)
            else:
                p.z=self.z
                p.fly(dt,events,**c)
        if not self.retreat:
            self.boss_round+=1
            self.things=[]
            self.spawn_boss([])  # No repeat intro or warning over the returning ship.
            for p in self.players:
                if p.lives:
                    p.health=min(FULL,p.health+25)
                    p.safe=max(p.safe,1)
            events.append(("ring",None))

    def boss_health(self):
        if self.rift and self.rift.phase=="fight":
            return self.rift.hp/self.rift.total
        if not self.boss:
            return 0.0
        if self.encounter:
            fraction=max(0,self.encounter.remaining/self.encounter.total)
        else:
            fraction=(max(0,self.boss.hp)+sum(max(0,p.hp) for p in self.paws()))/self.boss_total
        if self.stage in THREE_PASS_BOSSES:
            return (3-self.boss_round+fraction)/3
        return fraction

    # ---- damage to them ---------------------------------------------------
    def strike(self, t, power, events, shooter=None):
        if self.stage==9 and hasattr(t,"device") and not t.radius:return False
        if self.retreat:return False
        if self.stage==4 and hasattr(t,"passage") and not t.dead and hasattr(t,'relic'):
            return self.mission.strike(t,power,events)
        if t.kind=="boulder" and not t.dead:
            caldera.shatter(self,t,power,events)
            return True
        if t.kind=="target":
            if getattr(t,"rift",False):return self.rift.hit(self,t,power,events,shooter)
            if self.stage==2:
                return self.encounter.hit(t,power,events,shooter)
            return self.encounter.hit(t,power,events)
        if t.dead or t.kind not in ("drone", "mine", "chaser", "turret", "boss", "paw"):
            return False
        # Multipart bosses have a one-HP proxy for triggering their finish.
        # A direct hit on that proxy must never bypass the actual targets.
        if t.kind=="boss" and self.encounter and self.encounter.remaining>0:
            return False
        if t.kind=="boss" and self.stage==13:
            if self.mission.section<9:
                self.encounter.finished=True
                return True
        if t.kind == "boss" and self.paws():
            events.append(("clink", None))              # the paws guard the head
            return True
        t.hp -= power
        t.flash = 0.12
        if t.hp > 0:
            events.append(("chip", None))
            return True
        if t.kind=="boss" and self.stage in THREE_PASS_BOSSES and self.boss_round<3:
            self.retreat=2.4
            self.departure=t.z-self.z
            self.leave_x,self.leave_y=t.x,t.y
            t.radius=0
            self.shots.clear()
            self.foe_shots.clear()
            for p in self.players:p.bomb=None
            if self.encounter:
                self.encounter.parts=[]
                self.encounter.pull=False
            if self.stage not in (8,9):
                self.blasts.append([t.x,t.y,t.z,0,2.2])
            events.append(("boom",None))
            return True
        t.dead = True
        self.blasts.append([t.x, t.y, t.z, 0.0, 3.0 if t.kind == "boss" else 1.0])
        events.append(("boom", None))
        self.kills += 1
        if getattr(t,"relic",None)=="crack":
            self.mission.open_vault(t,events)
        sorties.destroyed(self,t,events)
        if self.stage in (5,9) and hasattr(t,'device'):self.mission.destroyed(t,events)
        if self.stage==13:
            self.mission.destroyed(t,events)
        self.score += {"drone": 100, "mine": 60, "turret": 200, "chaser": 300, "paw": 1000, "boss": 5000}[t.kind]
        if getattr(t,"style",None)=="hunter" and not t.lead.dead:
            self.score+=250
            events.append(("tip","Patrol saved!  +250"))
        if self.stage==11:
            self.mission.destroyed(t,events)
        if t.kind == "chaser":
            events.append(("saved", t.who))
        elif t.kind == "paw" and not self.paws():
            events.append(("say", "boss_head"))
        elif t.kind == "boss":
            self.complete_flight(events)
        elif self.kills % 9 == 0:
            events.append(("say", "praise"))
        return True

    def complete_flight(self,events):
        self.state, self.end_wait = "won", 0.0
        self.score += 500 * sum(self.wingmen.values()) + 500 * sum(p.lives for p in self.players)
        self.foe_shots.clear()
        events.append(("won", None))

    # ---- one frame --------------------------------------------------------
    def step(self, dt, steer=0.0, climb=0.0, fire=False, bomb=False, boost=False, brake=False, roll=0, second=None, bank=0):
        events = []
        self.time += dt
        for b in self.blasts:
            b[3] += dt
        self.blasts = [b for b in self.blasts if b[3] < 0.7]
        if self.state != "fly":
            self.end_wait += dt
            if self.rift and self.rift.phase=="escape":
                self.rift.clock=self.end_wait
                self.rift.flash=max(0,self.rift.flash-dt)
            if self.state == "won" and self.stage not in (7,8,9,10,11,12):
                self.z += self.speed * dt
                for p in self.players:
                    p.z = self.z
                    p.y += (34 - p.y) * dt
            return events

        if self.mission and self.mission.tick(dt,events):
            return events
        commands = [dict(steer=steer,climb=climb,fire=fire,bomb=bomb,boost=boost,brake=brake,roll=roll,bank=bank),second or {}]
        if self.retreat:
            self.regroup(dt,commands,events)
            return events
        if self.stage in (7,8,9,10,11,12,13) and self.encounter:
            self.encounter.step(dt,commands,events)
            return events
        active = [(p,c) for p,c in zip(self.players,commands) if p.lives]
        want = sum(p.throttle(dt,**cmd) for p,cmd in active)/len(active)
        if self.stage==4 and self.mission.escape and not self.encounter:
            run=self.z-self.mission.escape
            want+=68*temple.clamp(run/2600)*temple.clamp((self.mission.end+400-self.z)/500)
        if self.stage==5 and self.mission.section==4:want+=65
        if self.stage==9 and self.mission.car==5:want+=min(65,self.mission.clock*4)
        if self.rift:want=self.rift.speed(want)
        self.speed += (want-self.speed)*min(1,dt*5)
        if self.stage in (4,5) and self.mission.holding:self.speed=0
        old_z=self.z
        self.z += self.speed*dt
        for p,cmd in active:
            p.z,p.speed = self.z,self.speed
            p.fly(dt,events,**cmd)

        if self.mission:
            self.mission.pass_gates(old_z,events)
            if self.stage==13 and self.mission.scene:return events
            if self.state!='fly':
                return events
        if self.rift and not self.boss:
            in_rift=self.rift.step(self,old_z,dt,events,Thing)
            if self.rift.slipstream:
                # Shared warp wind follows the link, without draining either boost meter.
                for p,_ in active:
                    p.boosting=True
                    p.flow_offset+=dt*(1.35+.1*self.rift.count)
            if in_rift:
                if self.state=="fly":
                    self.move_shots(dt,events)
                    for p in self.players:p.move_bomb(dt,events)
                return events
        # the mission
        while self.pending and self.pending[0][0] <= self.z:
            _, kind, kw = self.pending.pop(0)
            self.spawn(kind, kw, events)
        if self.stage==1 and not self.boss:
            tundra.fly(self,old_z,events)
            if self.state!="fly":return events
        if self.stage==2 and not self.boss:
            crumb.fly(self,old_z,events)
            if self.state!="fly":return events
        if self.stage==3 and not self.boss:
            caldera.fly(self,old_z,events)
            if self.state!="fly":return events
        if self.boss is None and self.stage==6:
            ravine.fly(self,old_z,events)
            if self.state!="fly":return events
            if self.z>=self.boss_at:
                self.things.clear()
                self.shots.clear()
                self.foe_shots.clear()
                self.encounter=Pursuit(self,Thing,events)
        elif not self.mission and self.boss is None and self.z >= self.boss_at and not self.pending:
            self.spawn_boss(events)
            if self.stage in (7,8,9):
                return events

        sorties.schedule(self,Thing,events)
        self.move_things(dt, events)
        if self.state != "fly":
            return events
        self.move_shots(dt, events)
        for p in self.players:
            p.move_bomb(dt, events)
        self.things = [t for t in self.things if not t.dead and t.z > self.z - 30]
        return events

    def throw(self, t, spread=0.0, speed=FOE_SHOT):
        """An acorn aimed at where the player is now."""
        target = self.rng.choice([p for p in self.players if p.lives]) if len(self.players)>1 else self
        if hasattr(t,"passage"):
            pilots=[p for p in self.players if p.lives and p.passage==t.passage]
            if not pilots:return
            target=self.rng.choice(pilots)
        dz = t.z - self.z
        arrive = max(0.3, dz / (speed + self.speed))
        vx = (target.x - t.x) / arrive + self.rng.uniform(-spread, spread)
        origin_y=t.y+13 if self.stage==12 and t.kind=='turret' else t.y
        vy = (target.y - origin_y) / arrive + self.rng.uniform(-spread, spread)
        self.foe_shots.append(Shot(t.x, origin_y, t.z - 4, vx, vy, -speed))
        self.foe_shots[-1].life = 6.0
        if hasattr(t,"passage"):self.foe_shots[-1].passage=t.passage

    def move_things(self, dt, events):
        for t in list(self.things):
            t.t += dt
            t.flash = max(0.0, t.flash - dt)
            d = t.z - self.z
            if getattr(t,"relic",None)=="fighter":
                t.x=t.home_x+18*math.sin(t.t*2)
            if t.kind=="mine" and self.stage==7:
                t.x+=math.cos(t.t*2)*dt*21
            if hasattr(t,"device"):
                self.mission.move(t,dt,events)
            elif hasattr(t,"style"):
                sorties.move(self,t,dt,events)
            elif t.kind == "drone":
                if getattr(t,"patrol",False):
                    t.z-=6*dt
                elif d > 130 and t.t < 6:                 # close in, then hang about in front for a while
                    t.z += 15 * dt
                elif t.t < 6:
                    t.z += self.speed * dt
                t.x = t.home[0] + math.sin(t.t * 1.7 + t.phase) * 11
                if hasattr(t,"channel"):
                    t.x=caldera.lane(t.z,t.channel or 1)+8*math.sin(t.t*1.7+t.phase)
                t.y = max(LOW, t.home[1] + math.cos(t.t * 2.3 + t.phase) * 6)
                t.fire -= dt
                if t.fire <= 0 and 60 < d < 260:
                    t.fire = self.rng.uniform(1.8, 3.2)
                    self.throw(t, 8)
            elif t.kind == "turret":
                t.fire -= dt
                if t.fire <= 0 and 60 < d < 250:
                    t.fire = 1.5
                    self.throw(t, 5)
            elif t.kind == "friend":
                chased = any(c.kind == "chaser" and c.who == t.who and not c.dead for c in self.things)
                t.z += self.speed * dt
                if chased:
                    t.x = math.sin(t.t * 1.4) * 26 * t.side
                    t.y = 26 + math.sin(t.t * 2.1) * 9
                else:                                   # climbs away, free
                    t.x += t.side * 40 * dt
                    t.y += 30 * dt
                    t.z += 60 * dt
                    if t.y > 90:
                        t.dead = True
                continue
            elif t.kind == "chaser":
                lead = next((f for f in self.things if f.kind == "friend" and f.who == t.who), None)
                t.z += self.speed * dt
                if lead:
                    t.x += (lead.x - t.x) * min(1.0, dt * 3)
                    t.y += (lead.y - t.y) * min(1.0, dt * 3)
                t.left -= dt
                if t.left <= 0:
                    t.dead = True
                    self.wingmen[t.who] = False
                    events.append(("lost", t.who))
            elif t.kind in ("target","boulder"):
                continue
            elif t.kind=="boss" and self.encounter:
                self.encounter.tick(dt,events)
                continue
            elif t.kind == "boss":
                t.z = self.z + max(150.0, 260 - t.t * 55)
                t.x = math.sin(t.t * 0.55) * 22
                t.y = 32 + math.sin(t.t * 1.1) * 6
                t.fire -= dt
                if t.fire <= 0 and t.t > 2:
                    open_face = not self.paws()
                    t.fire = (1.5 if open_face else 3.2) / (1+.12*(self.boss_round-1))
                    wings=self.boss_round if open_face else self.boss_round-1
                    for off in range(-7*wings,7*wings+1,7):
                        self.throw(t, 3)
                        self.foe_shots[-1].vx += off
            elif t.kind == "paw":
                head = self.boss
                t.z = head.z - 14
                t.x = head.x + t.side * (38 + math.sin(t.t * 1.3) * 6)
                t.y = head.y - 12 + math.sin(t.t * 2.0 + t.side) * 10
                t.fire -= dt
                if t.fire <= 0 and t.t > 2:
                    t.fire = 1.9
                    self.throw(t, 6)

            # flying into things
            was, now = d + self.speed * dt, t.z - self.z
            if not (now <= 2.0 < was + 2.0):
                continue
            for p in sorted(self.players,key=lambda p: math.hypot(p.x-t.x,p.y-t.y)):
                if hasattr(t,"passage") and t.passage!=p.passage:continue
                if p.lives and not t.dead:
                    p.touch(t,events)
            if self.state != "fly":
                return

    def move_shots(self, dt, events):
        floor=-30 if self.stage==2 and crumb.expansion(self.z) else 0
        for s in self.shots:
            old = s.z
            s.x, s.y, s.z = s.x + s.vx * dt, s.y + s.vy * dt, s.z + s.vz * dt
            s.life -= dt
            wall=s.canyon.obstruction(s,old,s.z) if s.canyon else None
            if self.stage==1 and tundra.obstruction(old,s.z,s.x,s.y):wall=(s.x,s.y,s.z)
            if self.stage==2 and crumb.blocked(self,s.x,s.y,s.z):wall=(s.x,s.y,s.z)
            if self.stage==3 and caldera.blocked(s.x,s.z):wall=(s.x,s.y,s.z)
            for t in self.things:
                if hasattr(t,"passage") and t.passage!=getattr(s.owner,"passage",None):continue
                if wall and t.z>=wall[2]:
                    continue
                if t.dead or s.dead or not old - 4 <= t.z <= s.z + 4:
                    continue
                k = 0.0 if s.z == old else max(0.0, min(1.0, (t.z - old) / (s.z - old)))
                px,py,_=s.at_z(old+k*(s.z-old))
                if t.kind == "tree":
                    s.dead = abs(px - t.x) < 4 and py < t.tall
                elif t.radius and math.hypot(px - t.x, py - t.y) < t.radius:
                    power=s.power
                    if self.stage==5 and getattr(t,"shield",False):
                        if getattr(s,"overloaded",False):
                            self.mission.discharge(t,events)
                            power=t.hp
                        else:
                            power=1
                    s.dead = self.strike(t, power, events, getattr(s,"owner",None))
            if wall and not s.dead:
                s.dead=True
                self.blasts.append([*wall,0,.32])
            if s.life <= 0 or s.y < floor or s.z - self.z > 420:
                s.dead = True
        self.shots = [s for s in self.shots if not s.dead]

        for s in self.foe_shots:
            old = s.z - (self.z - self.speed * dt)
            s.x, s.y, s.z = s.x + s.vx * dt, s.y + s.vy * dt, s.z + s.vz * dt
            s.life -= dt
            if self.stage==1 and tundra.obstruction(s.z,s.z-s.vz*dt,s.x,s.y):
                s.dead=True
                continue
            if (self.stage==3 and caldera.blocked(s.x,s.z)) or (self.stage==2 and crumb.blocked(self,s.x,s.y,s.z)):
                s.dead=True
                continue
            if s.z - self.z <= 2.0 < old + 2.0: 
                target = next((p for p in self.players if p.lives and (not hasattr(s,"passage") or s.passage==p.passage) and math.hypot(s.x-p.x,s.y-p.y)<getattr(s,'radius',5)),None)
                if not target:
                    continue
                s.dead = True
                if target.rolling():
                    events.append(("clink", None))      # a barrel roll bats acorns away
                else:
                    target.hurt(11, events)
            if s.life <= 0 or s.z < self.z - 25 or s.y < floor:
                s.dead = True
        self.foe_shots = [s for s in self.foe_shots if not s.dead]
