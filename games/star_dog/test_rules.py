"""Checks for Star Dog's rules.  Run: python test_rules.py"""
import unittest

from rules import FULL, Thing, World


def run(world, seconds, pilot=None, dt=1 / 60):
    events = []
    for _ in range(int(seconds / dt)):
        events += world.step(dt, **(pilot(world) if pilot else {}))
        if world.state != "fly":
            break
    return events


def temple_pilot(p):
    from temple import door,FORKS
    w=p.world
    m=w.mission
    for f in FORKS:
        if 0<f-p.z<300:
            return direct(p,26,26)
    if 0<m.gate-p.z<530:
        return direct(p,*door(next(i for i in m.crystals if i not in m.broken)))
    if p.passage is not None and p.z>m.gate+1700:
        targets=[t for t in w.things if getattr(t,"passage",None)==p.passage and not t.dead]
        for role in ("guardian","relay","core"):
            for t in targets:
                if getattr(t,"relic",None)==role:return direct(p,t.x,t.y)
    hazards=[g for g in m.nearby(p) if 0<g[0]-p.z<210]
    if hazards:
        _,kind,x,y=min(hazards)
        if kind=="gate":return direct(p,0,16)
        if kind=="spikes":return direct(p,0,48)
        if kind=="beam":return direct(p,0,46 if y<30 else 13)
        return direct(p,-40 if x>0 else 40,30)
    return ace(w)


def direct(p,x,y):
    return dict(steer=max(-1,min(1,(x-p.x)/13)),climb=max(-1,min(1,(y-p.y)/10)),fire=True)


def ace(world):
    """A simple computer pilot: line up with the nearest squirrel and keep firing."""
    targets = [t for t in world.things if t.kind in ("chaser", "paw", "boss", "drone", "turret")
               and 30 < t.z - world.z < 300]
    order = {"chaser": 0, "paw": 1, "boss": 2, "drone": 3, "turret": 4}
    targets.sort(key=lambda t: (order[t.kind], t.z))
    steer = climb = 0.0
    if targets:
        t = targets[0]
        steer = max(-1.0, min(1.0, (t.x - world.x) / 10))
        climb = max(-1.0, min(1.0, (t.y - world.y) / 10))
    return {"steer": steer, "climb": climb, "fire": True}


def street_pilot(p):
    import math
    from catharsis import pos,aim,clamp
    from neon import blocked,BLOCK
    e=p.world.encounter
    goal=pos(e.owl)
    if blocked(pos(p),goal) or math.dist(pos(p),goal)>255:
        # Follow the nearest street to an intersection in the target's district.
        x,z=round(p.x/BLOCK)*BLOCK,round(p.z/BLOCK)*BLOCK
        gx,gz=round(goal[0]/BLOCK)*BLOCK,round(goal[2]/BLOCK)*BLOCK
        if abs(p.x-x)>19:
            x=gx
        elif abs(p.z-z)>19:
            z=gz
        elif x!=gx:x=gx
        else:z=gz
        goal=(x,48,z)
    d,a,b=aim(p,goal)
    return dict(steer=clamp(a*4,-1,1),climb=clamp(b*4,-1,1),
                bank=(1 if a>0 else -1) if abs(a)>.7 else 0,
                brake=abs(a)>.65 or d<90,fire=True,
                roll=int(not e.found and any(getattr(s,"laser",False) and
                         math.dist(pos(s),pos(p))<75 for s in e.w.foe_shots)))


def weave(w):
    import crumb
    row=next((r for r in crumb.ROWS if r[0]+15>w.z),None)
    if not row:return {}
    x,y=row[2:4]
    if row[1]=="sweep":x=53 if row[4]%2 else -53
    return dict(steer=max(-1,min(1,(x-w.x)/9)),climb=max(-1,min(1,(y-w.y)/8)))


def glacier(p):
    import tundra
    gate=next((g for g in tundra.COURSE if g[0]>p.z),None)
    x,y=gate[2:] if gate else (0,25)
    return dict(steer=max(-1,min(1,(x-p.x)/9-tundra.wind(p.z)/62)),
                climb=max(-1,min(1,(y-p.y)/8+p.ice*.27)),fire=True,roll=int(p.ice>.68))


def magma(w,p,risky=True):
    import caldera as c
    z=w.z
    f=c.fork(z) or c.fork(z+190)
    side=(f[1] if risky else -f[1]) if f else 0
    x=c.lane(max(f[0],min(f[0]+c.SPAN-1,z+35)) if f else z+22,side)
    y=30
    for at,k,kind in c.GATES:
        if side==k and 0<at-z<255:y=30 if kind=="rubble" else 16 if kind=="high" else 45
    return dict(steer=max(-1,min(1,(x-p.x)/8)),climb=max(-1,min(1,(y-p.y)/8)),fire=True)


def chase(w,p):
 e=w.encounter
 if not e:
  import ravine
  g=ravine.next_gate(w.z)
  x,y=ravine.line(g) if g and g[0]-w.z<180 else (ravine.center(w.z+25),28)
  return dict(steer=max(-1,min(1,(x-p.x)/10)),climb=max(-1,min(1,(y-p.y)/8)),fire=True)
 elif e.gates:
  _,x,y,_=e.gates[0]
 else:
  x,y=e.target.x,e.target.y
 return dict(steer=max(-1,min(1,(x-p.x)/11)),climb=max(-1,min(1,(y-p.y)/9)),
             fire=e.phase=="attack",boost=e.phase=="chase" and not e.gates)


def royal(w,p):
    from catharsis import aim, pos, clamp
    e=w.encounter
    if not e:
        return ace(w)
    if e.phase!="fight":
        return {}
    n=e.life
    goal=pos(e.head)
    fire=True
    if n==2:
        goal=e.mines[0]
        fire=False
    elif n==4:
        goal=pos(e.correct)
        fire=e.clock>1
    elif n in (1,5):
        if e.parts:
            goal=pos(e.parts[0])
    else:
        goal=pos(e.weak)
        fire=bool(e.weak.radius)
        if n==3 and not fire:
            hair=next((t for t in e.parts if t.role=="hair"),None)
            if hair:
                goal=pos(hair)
                fire=True
    if w.stage==13:
        target=next((t for t in e.parts if pos(t)==goal),None)
        if target:goal=e.aim_point(p,target)
    d,turn,climb=aim(p,goal)
    import math
    dodge=(n==8 and 2.46<e.clock%5<2.6 or n==6 and e.clock%5<3 or
           n!=8 and any(math.dist(pos(p),pos(t))<36 for t in w.foe_shots))
    steer=clamp(turn*4,-1,1)
    return dict(steer=steer,climb=clamp(climb*5,-1,1),
                bank=(1 if steer>0 else -1) if abs(steer)>.85 else 0,
                brake=p.boost>=.4 and (d<140 or abs(turn)>.75 or n in (2,8)),
                fire=fire,roll=int(dodge))


class WhiskersWorld(World):
    """Exercise the reserved nine-life encounter independently of the campaign."""
    def spawn_boss(self,events):
        from catharsis import Court
        self.encounter=Court(self,Thing)


class Rules(unittest.TestCase):
    def test_debug_sequence(self):
        from flight_debug import code, CODE
        prefix=()
        for direction in ("up","right","up")+CODE:
            prefix=code(prefix,{direction:True})
            prefix=code(prefix,{direction:False})
        self.assertEqual(prefix,CODE)
        self.assertFalse(code(CODE[:4],{"fire":True}))

    def test_debug_phase_spawns(self):
        import flight_debug
        for pilots in (("lucy",),("lucy","baxter")):
            for stage,options in enumerate(flight_debug.ROUTES):
                for name,kind,n in options:
                    with self.subTest(pilots=pilots,stage=stage,name=name):
                        w=World(stage=stage,pilots=pilots)
                        flight_debug.position(w,kind,n)
                        if kind=="ending":
                            self.assertEqual(w.state,"won")
                            continue
                        w.step(1/60)
                        self.assertEqual(w.state,"fly")
                        if kind=="life":self.assertEqual(w.encounter.life,flight_debug.edge.Emperor.order[n])
                        if kind=="section":self.assertEqual(w.mission.section,n)
                        if kind=="door":self.assertTrue(all(p.passage==n for p in w.players))
                        if kind=="shuffle":self.assertEqual(w.encounter.round,n)
                        if kind=="aces":self.assertEqual(w.encounter.tier,n)
                        if kind=="boss":self.assertEqual(w.boss_round,n)

    def test_mirage(self):
        import math
        from catharsis import aim, pos, clamp
        def pilot(w,p):
            m=w.mission
            if m.scene:return {}
            if not w.encounter:
                x,y=0,26
                if not m.section:
                    x=-18 if w.z<780 else 22 if w.z>2500 else 9
                else:
                    for z,kind,arg in m.gates:
                        if z<=w.z:continue
                        if kind=='fork':x=30 if arg[1]!='AMBUSH' else -30
                        elif kind=='split':y=49
                        else:x=arg
                        break
                return dict(steer=clamp((x-p.x)/12,-1,1),climb=clamp((y-p.y)/9,-1,1),fire=True,boost=int(w.time)%4<2)
            e=w.encounter
            targets=[u for u in e.parts if not u.dead and u.radius and u.role!='guardian']
            if not targets:targets=[e.head]
            d,x,y=min([aim(p,pos(t)) for t in targets],key=lambda a:abs(a[1])+abs(a[2])+a[0]/300)
            dodge=any(math.dist(pos(p),pos(s))<37 for s in w.foe_shots)
            return dict(steer=clamp(6*x,-1,1),climb=clamp(7*y,-1,1),fire=True,brake=True,roll=int(dodge or bool(e.beam) and 4.36<e.clock%5<4.41))

        for crew in (("lucy",),("lucy","ollie")):
            w=World(stage=12,pilots=crew,seed=42)
            saved=[]
            for _ in range(21000):
                events=w.step(1/60,**pilot(w,w),second=pilot(w,w.players[-1]))
                saved.extend(data["section"] for k,data in events if k=="checkpoint")
                if w.state!="fly":
                    break
            self.assertEqual(saved,list(range(1,9)))
            self.assertEqual(w.state,"won")

    def test_canyon_laser_keeps_launch_direction(self):
        w=World(stage=12)
        m=w.mission
        m.enter(1)
        w.z=720
        w.aim_assist=False
        m.picks=[(650,1,"CACHE")]
        shot=w.laser_path(0,None)
        for z in (795,870):
            x,_,_=shot.at_z(z)
            self.assertAlmostEqual(x+m.bend(z),w.x+m.bend(724))
        m.picks.append((760,-1,"SHORTCUT"))
        w.z=800
        self.assertAlmostEqual(shot.at_z(940)[0]+m.center(940),
                               shot.x+shot.vx*(940-shot.z)/shot.vz)

    def test_canyon_blocks_lasers(self):
        w=World(stage=12)
        m=w.mission
        m.enter(1)
        w.aim_assist=False
        m.gates=[(60,"fork",None)]
        target=Thing("drone",0,26,80,hp=1,radius=10)
        w.things=[target]
        w.fire([])
        w.move_shots(.15,[])
        self.assertFalse(target.dead)
        self.assertFalse(w.shots)
        self.assertTrue(w.blasts)
        m.gates=[(60,"arch",0)]
        w.fire([])
        w.move_shots(.15,[])
        self.assertTrue(target.dead)
        w.x=45
        w.vx=60
        w.fire([])
        w.move_shots(.24,[])
        self.assertFalse(w.shots)
        self.assertGreaterEqual(abs(w.blasts[-1][0]),m.width(w.blasts[-1][2]))

    def test_mirage_pyramid_shell(self):
        import mirage_art
        from collections import Counter
        edges=Counter()
        for points,_,_ in mirage_art.pyramid():
            for a,b in zip(points,points[1:]+points[:1]):
                if a[1]==b[1]==-1:
                    continue  # Open underside below the sand.
                edges[a,b]+=1
        for (a,b),count in edges.items():
            self.assertEqual(count,1)
            self.assertEqual(edges[b,a],1)

    def test_mirage_forks(self):
        import boneyard
        from mirage import LANES
        w=World(stage=12,seed=31)
        m=w.mission
        m.enter(1)
        saved=dict(boneyard.capture(w),seed=m.seed)
        retry=World(stage=12,seed=53)
        boneyard.restore(retry,saved)
        self.assertEqual(m.gates,retry.mission.gates)
        tested=set()
        for z,k,pair in m.gates:
            if k!="fork":continue
            for lane,side in zip(pair,(-1,1)):
                m.enter(1)
                w.z,w.x=z,side*30
                m.pass_gates(z-1,[])
                self.assertEqual(m.branch,lane)
                tested.add(lane)
                if lane=="CACHE":self.assertEqual(w.things[0].kind,"bone")
                if lane=="AMBUSH":self.assertEqual(len(w.things),3)
                if lane=="SHORTCUT":self.assertLess(w.boss_at,4600)
        self.assertEqual(tested,set(LANES))

    def test_tempest(self):
        from catharsis import aim, pos, clamp
        import math
        for crew in (("lucy",),("lucy","baxter")):
            w=World(stage=11,pilots=crew,seed=42)
            saved=[]
            sounds=set()
            def fly(p):
                if w.mission.scene:
                    return {}
                e=w.encounter
                if not e:
                    return dict(fire=True,boost=True)
                targets=[aim(p,pos(u)) for u in e.parts if not u.dead and u.radius]
                d,x,y=min(targets or [aim(p,pos(e.head))],
                          key=lambda a:abs(a[1])+abs(a[2])+a[0]/300)
                dodge=any(math.dist(pos(p),pos(s))<38 for s in w.foe_shots)
                return dict(steer=clamp(x*6,-1,1),climb=clamp(y*7,-1,1),
                            fire=True,brake=True,roll=int(dodge or bool(e.beam) and 4.04<e.clock%5<4.08))
            for _ in range(18000):
                events=w.step(1/60,**fly(w),second=fly(w.players[-1]))
                saved.extend(data["section"] for name,data in events if name=="checkpoint")
                sounds.update(name for name,_ in events)
                if w.state!="fly":
                    break
            self.assertEqual(saved,[1,2,3])
            self.assertTrue({"squeak","sonar","won"}<=sounds)
            self.assertEqual(w.state,"won")

    def test_tempest_last_shot_during_beam(self):
        import pygame
        import storm_art
        from all_range import Chase, line
        w=World(stage=11)
        w.mission.enter(3)
        e=w.encounter
        e.clock=3.7
        w.step(1/60)
        self.assertIsNotNone(e.beam)
        e.hit(e.parts[0],999,[])
        e.projectiles(1/60,[])
        self.assertFalse(e.parts)
        storm_art.arena(pygame.Surface((480,270)),Chase(w,270),w,e,
                        lambda *a,**kw: None,line)
        w.step(1/60)
        self.assertEqual(w.mission.section,4)

    def test_tempest_systems(self):
        w=World(stage=11)
        w.mission.enter(1)
        e=w.encounter
        for t in e.parts:
            if t.role in ("runway","radar"):
                e.hit(t,100,[])
        run(w,4,lambda _:dict(brake=True))
        self.assertFalse(any(t.role=="fighter" for t in e.parts))
        self.assertFalse(any(hasattr(s,"seek") for s in w.foe_shots))
        for section in (2,3):
            w.mission.enter(section)
            e=w.encounter
            e.hit(e.parts[0],99,[])
            self.assertEqual(e.total,e.remaining)

    def test_boneyard(self):
        from catharsis import aim, pos, clamp
        for crew in (("lucy",), ("lucy","ollie")):
            w=World(stage=10,pilots=crew)
            checkpoints=[]
            def command(p):
                if w.mission.scene:
                    return {}
                if not w.encounter:
                    x=next((g[1] for g in w.mission.gates if g[0]>w.z),0)
                    return dict(steer=clamp((x-p.x)/12,-1,1),fire=True,boost=True)
                targets=[aim(p,pos(t)) for t in w.encounter.parts if not t.dead and t.radius]
                if not targets:
                    return {}
                _,x,y=min(targets,key=lambda a:abs(a[1])+abs(a[2])+a[0]/300)
                return dict(steer=clamp(5*x,-1,1),climb=clamp(6*y,-1,1),fire=True,brake=True)
            for _ in range(18000):
                events=w.step(1/60,**command(w),second=command(w.players[-1]))
                checkpoints.extend(v["section"] for k,v in events if k=="checkpoint")
                if w.state!="fly":
                    break
            self.assertEqual(checkpoints,[1,2,3,4,5])
            self.assertEqual(w.state,"won")

    def test_boneyard_bomb_on_repair_frame(self):
        for pilots in (("lucy",),("lucy","baxter")):
            w=World(stage=10,pilots=pilots)
            w.mission.enter(1)
            e=w.encounter
            left,right,chest=e.parts
            for wing in (left,right):
                e.hit(wing,wing.hp,[])
            e.hit(chest,chest.hp-6,[])
            w.x,w.y,w.z=chest.x,chest.y,chest.z-45
            w.heading=w.pitch=0
            w.step(1/60,bomb=True)
            self.assertFalse(chest.dead)
            e.clock=e.armor-.005
            w.step(1/60,bomb=True)
            self.assertTrue(chest.dead)
            self.assertEqual((chest.hp,e.remaining,e.plating),(0,0,0))
            w.step(1/60)
            self.assertTrue(w.mission.scene)

    def test_boneyard_partial_wing_repair(self):
        from boneyard import PERCH
        w=World(stage=10)
        w.mission.enter(1)
        e=w.encounter
        left,right,chest=e.parts
        e.clock=11
        e.head.x,e.head.y,e.head.z=PERCH
        e.hit(left,left.hp,[])
        e.hit(right,10,[])
        e.stalk(w,1/60,[])
        self.assertEqual(left.hp,0)
        self.assertGreater(right.hp,26)
        self.assertEqual(e.remaining,right.hp+chest.hp)
        e.hit(right,100,[])
        self.assertEqual(e.remaining,chest.hp)
        e.hit(chest,100,[])
        self.assertEqual(e.remaining,0)
        w.step(1/60)
        self.assertTrue(w.mission.scene)

    def test_escape_retry(self):
        import boneyard
        w=World(stage=10)
        w.mission.enter(5)
        w.level,w.score,w.bombs=2,1500,1
        saved=boneyard.capture(w)
        w.mission.timer=.01
        w.step(1/60)
        self.assertEqual(w.state,"over")
        retry=World(stage=10)
        boneyard.restore(retry,saved)
        self.assertEqual((retry.level,retry.score,retry.bombs),(2,1500,1))
        self.assertEqual((retry.mission.section,retry.mission.timer),(5,28))

    def test_palace_guard(self):
        self.check_dogfight(7)

    def storm(self,pilots=("lucy",)):
        w=World(stage=8,pilots=pilots,seed=42)
        w.spawn_boss([])
        return w,w.encounter,w.encounter.storm

    def test_thunderhead_charge_and_damage(self):
        import thunderhead
        w,e,storm=self.storm()
        p=w.players[0]
        p.safe=0
        storm.land(thunderhead.Strike(p.x+20,p.z,p),[])
        self.assertEqual(storm.charge_of(p),1)
        self.assertEqual(p.health,FULL)
        storm.land(thunderhead.Strike(p.x+90,p.z,p),[])
        self.assertEqual(storm.charge_of(p),1)
        storm.land(thunderhead.Strike(p.x,p.z,p),[])
        self.assertLess(p.health,FULL)
        self.assertEqual(storm.charge_of(p),1)
        for _ in range(5):storm.land(thunderhead.Strike(p.x+20,p.z,p),[])
        self.assertEqual(storm.charge_of(p),3)

    def test_thunderhead_needs_a_charge(self):
        from catharsis import pos
        import math
        w,e,storm=self.storm()
        p,g=w.players[0],storm.gens[0]
        p.x,p.y,p.z,p.heading,p.pitch=g.x,g.y,g.z-80,0,0
        self.assertIsNone(storm.lock(p))
        bolt=e.thing("bolt",g.x,g.y,g.z-4,life=1)
        bolt.velocity=(0,0,560)
        w.shots.append(bolt)
        events=[]
        storm.fizzle(1/60,events)
        self.assertTrue(bolt.dead)
        self.assertFalse(g.dead)
        self.assertIn(("clink",None),events)
        storm.charge[0]=3
        self.assertIs(storm.lock(p),g)
        storm.pilot(p,dict(fire=True),[])
        self.assertTrue(g.dead)
        self.assertEqual(storm.charge_of(p),0)
        self.assertTrue(storm.jammed())

    def test_thunderhead_clears_into_the_squadron(self):
        import entrance,math,thunderhead
        for pilots in (("lucy",),("lucy","baxter")):
            w,e,storm=self.storm(pilots)
            p=w.players[0]
            # Shooting down the whole patrol must not bring the aces in early.
            for t in list(e.parts):e.hit(t,100,[])
            e.stalk(p,.016,[])
            self.assertFalse(entrance.ready(w))
            self.assertEqual(len(storm.gens),5)
            self.assertEqual(e.radius,thunderhead.AREA)
            for g in storm.gens:
                self.assertIsNone(storm.clearing)
                self.assertEqual(storm.dark,thunderhead.DARK)
                storm.charge[0]=3
                storm.discharge(p,g,[])
            self.assertFalse(entrance.ready(w))
            for _ in range(240):
                if not e.storm:break
                e.stalk(p,1/60,[])
            self.assertIsNone(e.storm)
            self.assertTrue(entrance.ready(w))
            self.assertFalse(hasattr(e,"radius"))
            self.assertLess(math.hypot(p.x,p.z),170)
            self.assertEqual([t.k for t in e.parts if not t.dead],[0,1,2,3])
            self.assertEqual(e.remaining,4)

    def test_thunderhead_approach_plays_once(self):
        import entrance
        w,e,storm=self.storm()
        self.assertIs(entrance.storm_ahead(w),storm)
        storm.shown=True
        self.assertIsNone(entrance.storm_ahead(w))
        self.assertIsNone(entrance.storm_ahead(World(stage=8)))

    def test_thunderhead_only_on_the_first_visit(self):
        w=World(stage=8,seed=42)
        w.boss_round=2
        w.spawn_boss([])
        self.assertIsNone(w.encounter.storm)
        self.assertTrue(w.encounter.cloud)

    def test_cloudbreak(self):
        self.check_dogfight(8)

    def test_neon_defenses(self):
        from catharsis import pos
        w=World(stage=9)
        w.spawn_boss([])
        e=w.encounter
        e.clock=1
        e.defenses(.01,[])
        fighter=next(t for t in e.parts if t.role=="interceptor")
        gun=next(t for t in e.parts if t.role=="battery")
        e.hit(fighter,3,[])
        self.assertTrue(fighter.dead)
        w.x,w.y,w.z=pos(gun)
        import math
        w.x+=80*math.sin(gun.yaw)
        w.z+=80*math.cos(gun.yaw)
        gun.cool=0
        e.defenses(.01,[])
        self.assertEqual(gun.lock,pos(w))
        e.defenses(.85,[])
        self.assertTrue(any(getattr(s,"laser",False) for s in w.foe_shots))
        e.hit(gun,5,[])
        self.assertEqual(e.remaining,e.total)
        self.assertFalse(e.found)
        self.assertEqual(w.kills,2)
        w.boss_round=2
        w.spawn_boss([])
        e=w.encounter
        e.defenses(.01,[])
        self.assertNotIn(gun.mount,[t.mount for t in e.parts if t.role=="battery"])
        e.found=True
        e.clock=9
        e.defenses(.1,[])
        self.assertFalse(any(t.role=="interceptor" for t in e.parts))

    def test_owl_wake_before_lock(self):
        for fps in (30,60):
            w=World(stage=9)
            w.spawn_boss([])
            e=w.encounter
            for _ in range(9*fps):w.step(1/fps,brake=True)
            self.assertFalse(e.found)
            self.assertFalse(e.owl.radius)
            self.assertGreater(e.clock-e.trail[-1][0],8.15)
            self.assertLessEqual(e.clock-e.trail[-1][0],8.25)

    def test_owl_search(self):
        import neon, math
        from catharsis import pos
        w=World(stage=9)
        w.aim_assist=True
        for stage in range(3):
            w.boss_round=stage+1
            w.spawn_boss([])
            e=w.encounter
            self.assertFalse(e.found)
            self.assertFalse(e.trail)
            self.assertFalse(e.owl.radius)
            self.assertIsNone(e.guide(w))
            e.hit(e.owl,99,[])
            self.assertEqual(e.remaining,e.total)
            for j in range(400):
                point=neon.patrol(stage,j/10)[:3]
                self.assertFalse(neon.blocked(point,point))
            x,y,z=pos(e.owl)
            w.x,w.y,w.z=x,y,z
            if x%216==0:w.z-=70;w.heading=0
            else:w.x-=70;w.heading=math.pi/2
            w.pitch=0
            e.stalk(w,1/60,[])
            self.assertTrue(e.found)
            self.assertEqual(e.owl.radius,15)

    def test_express_checkpoints(self):
        import boneyard
        for n in (1,2,3):
            w=World(stage=9,pilots=("lucy","baxter"))
            w.mission.enter(n)
            saved=boneyard.capture(w)
            resumed=World(stage=9,pilots=("lucy","baxter"))
            boneyard.restore(resumed,saved)
            self.assertEqual(resumed.mission.section,n)
            self.assertEqual(bool(resumed.encounter),n==3)
            if n<3:
                self.assertEqual(resumed.mission.car,3*(n-1))
                self.assertEqual(len(resumed.mission.parts),2)
                self.assertFalse(resumed.strike(resumed.mission.parts[0],999,[]))

    def test_express_tunnel_persists(self):
        w=World(stage=9)
        m=w.mission
        m.enter(1)
        m.start(2,[])
        entry,end=m.tunnels[0]
        self.assertGreater(entry-w.z,560)
        w.z=entry+100
        m.start(3,[])
        m.tick(.01,[])
        self.assertEqual(m.tunnels,[(entry,end)])
        w.z=end+200
        m.tick(.01,[])
        self.assertFalse(m.tunnels)

    def test_neon_heights(self):
        from neon import blocked
        self.assertTrue(blocked((108,103,0),(108,103,216)))
        self.assertFalse(blocked((0,52,-420),(0,52,620)))
        self.check_dogfight(9)

    def check_dogfight(self,stage):
        import math
        from catharsis import aim, clamp, pos
        for pilots in (("lucy",),("lucy","baxter")):
            w=World(stage=stage,pilots=pilots,seed=42)
            seen=set()
            def fly(p):
                if not w.encounter:
                    if stage==9 and w.mission.parts:
                        targets=[q for q in w.mission.parts if not q.dead]
                        if targets:
                            q=next((t for t in targets if t.radius),targets[0])
                            return direct(p,q.x,q.y)
                    return dict(boost=True,fire=True)
                targets=[t for t in w.encounter.parts if not t.dead]
                seen.update(getattr(t,'k',t.role) for t in targets)
                storm=getattr(w.encounter,'storm',None)
                if storm:
                    # Charge from a warned strike, then line up a generator.
                    if storm.clearing is not None:return {}
                    if storm.charge_of(p)<3:
                        marks=[s for s in storm.strikes if not s.done and s.owner is p]
                        if not marks:return {}
                        _,x,_=aim(p,(marks[0].x+17,p.y,marks[0].z))
                        return dict(steer=clamp(x*4,-1,1))
                    goal=min((g for g in storm.gens if not g.dead),key=lambda g:math.dist(pos(p),pos(g)))
                    d,x,y=aim(p,pos(goal))
                    return dict(steer=clamp(x*4,-1,1),climb=clamp(y*5,-1,1),brake=d<80 or abs(x)>1,fire=True)
                if stage==9:return street_pilot(p)
                if not targets:
                    return {}
                d,x,y=min((aim(p,pos(t)) for t in targets),
                          key=lambda u:abs(u[1])+abs(u[2])+u[0]/260)
                return dict(steer=clamp(x*4,-1,1),climb=clamp(y*5,-1,1),
                            brake=d<110 or abs(x)>1,fire=True)
            for _ in range(36000):
                w.step(1/60,**fly(w),second=fly(w.players[-1]))
                if w.state!="fly":
                    break
            self.assertTrue(set(range(4 if stage==7 else 5))<=seen if stage in (7,8) else {'owl','battery','interceptor'}<=seen)
            self.assertEqual(w.state,"won")
            self.assertEqual(w.encounter.remaining,0)

    def test_supply_spacing(self):
        from rules import CRUISE
        for stage in (0,1,2,3,4,5,7,8,9):
            route=World(stage=stage).pending
            supplies=[z for z,k,_ in route if k in ("bone","smallbone","poop","bombs")]
            upgrades=[(z,data["x"]) for z,k,data in route if k=="poop"]
            self.assertGreaterEqual(len(upgrades),2)
            for a,b in zip(supplies,supplies[1:]):
                self.assertGreaterEqual(b-a,4*CRUISE,stage)
            for (a,x),(b,y) in zip(upgrades,upgrades[1:]):
                self.assertGreaterEqual(b-a,20*CRUISE,stage)
                self.assertLess(x*y,0,stage)

    def test_red_collar_reveal_and_radio(self):
        import entrance
        w=World(stage=8,seed=42)
        w.spawn_boss([])
        e=w.encounter
        e.storm=None
        self.assertFalse(entrance.ready(w))
        for patrol in e.parts:e.hit(patrol,100,[])
        e.stalk(w.players[0],.016,[])
        self.assertTrue(entrance.ready(w))
        e.clock=2
        e.chatter(w.players[0])
        self.assertIsNotNone(e.transmission)
        ace=next(t for t in e.parts if t.k==0)
        e.hit(ace,200,[])
        self.assertNotEqual(e.transmission[0],ace.k)
        self.assertIn("ACE",e.transmission[1])
        w.boss_round=2
        self.assertFalse(entrance.ready(w))

    def test_red_collar_escorts_and_replies(self):
        w=World(stage=8,seed=42)
        w.spawn_boss([])
        e=w.encounter
        e.storm=None
        for patrol in e.parts:e.hit(patrol,100,[])
        e.stalk(w.players[0],.016,[])
        aces=[t for t in e.parts if t.k<4]
        self.assertEqual([t.k for t in aces],[0,1,2,3])
        self.assertEqual(len(e.allies),3)
        self.assertEqual([t.target.who for t in aces],["lucy","baxter","ollie","penguin"])
        self.assertFalse(any(t.k==4 and not t.dead for t in e.parts))
        e.clock=14
        e.next_chat=16
        e.next_clone=20
        e.stalk(w.players[0],.016,[])
        escorts=[t for t in e.parts if t.k==4 and not t.dead]
        self.assertEqual(len(escorts),2)
        e.hit(escorts[0],100,[])
        self.assertEqual(e.remaining,4)
        for i,who in enumerate(("lucy","baxter","ollie","penguin")):
            e.clock=16+12*i
            e.chatter(w.players[0])
            e.clock+=3
            e.reply()
            self.assertEqual(e.transmission[0],who)
        for t in aces[:2]:e.hit(t,500,[])
        e.stalk(w.players[0],.016,[])
        self.assertEqual(len([t for t in e.parts if t.k==4 and not t.dead]),3)
        for t in aces[2:]:e.hit(t,500,[])
        self.assertEqual(w.state,"won")
        self.assertEqual(w.boss_round,1)
        self.assertEqual(e.remaining,0)

    def test_free_wingman_only_pursues_patrols(self):
        w=World(stage=8)
        w.spawn_boss([])
        e=w.encounter
        e.storm=None
        for t in e.parts:e.hit(t,100,[])
        e.stalk(w,1/60,[])
        baxter=next(a for a in e.allies if a.who=="baxter")
        e.hit(baxter.target,100,[])
        e.fly_pack(1/60)
        self.assertIsNone(baxter.target)
        patrol=e.spawn(4,0,40,80)
        e.fly_pack(1/60)
        self.assertIs(baxter.target,patrol)
        # An ace between the wingman's laser and its patrol must take no damage.
        ace=next(t for t in e.parts if t.k==0)
        ace.x,ace.y,ace.z=0,40,60
        hp=ace.hp
        w.shots=[Thing("bolt",0,40,40,velocity=(0,0,400),life=1,power=2,assigned=patrol)]
        e.projectiles(.11,[])
        self.assertEqual(ace.hp,hp)
        self.assertLess(patrol.hp,patrol.max_hp)

    def test_pack_coop_and_reassignment(self):
        w=World(stage=8,pilots=("ollie","penguin"),seed=42)
        w.spawn_boss([])
        e=w.encounter
        e.storm=None
        for t in e.parts:e.hit(t,100,[])
        e.stalk(w.players[0],.016,[])
        self.assertEqual([a.who for a in e.allies],["lucy","baxter"])
        aces={t.k:t for t in e.parts if t.k<4}
        self.assertIs(aces[2].target,w.players[0])
        self.assertIs(aces[3].target,w.players[1])
        lucy,baxter=e.allies
        e.hurt(baxter,[],100)
        e.hit(aces[0],500,[])
        e.stalk(w.players[0],.016,[])
        self.assertIsNot(aces[1].target,baxter)
        self.assertIsNone(lucy.target)
        self.assertFalse(w.wingmen["baxter"])

    def test_cloudbreak_cover(self):
        from cloudbreak import blocked
        self.assertTrue(blocked((-87,40,-100),(-87,40,100)))
        self.assertFalse(blocked((-87,95,-100),(-87,95,100)))

    def test_bumper_gestures(self):
        from main import Bumpers
        for side in (-1,1):
            a,b=Bumpers(),Bumpers()
            up=dict(rollL=False,rollR=False)
            key=dict(rollL=side<0,rollR=side>0)
            other=dict(rollL=side>0,rollR=side<0)
            self.assertEqual(a.read(key,key,0),(side,0))
            self.assertEqual(a.read(key,up,500),(side,0))
            a.read(up,up,520)
            self.assertEqual(a.read(key,key,560),(side,0))
            a.read(up,up,610)
            self.assertEqual(b.read(key,key,640),(side,0))
            self.assertEqual(a.read(key,key,710),(0,side))
            self.assertEqual(a.read(key,up,730),(side,0))
            a.read(up,up,750)
            self.assertEqual(a.read(key,key,800),(side,0))
            self.assertEqual(a.read(other,other,870),(-side,0))

    def test_brake_release_and_roll_hold(self):
        for stage in (0,8):
            w=World(stage=stage)
            if stage:w.spawn_boss([])
            w.step(1/60,roll=1)
            for _ in range(40):w.step(1/60,bank=1,brake=True)
            self.assertFalse(w.rolling())
            self.assertGreater(w.roll,1)
            self.assertLess(w.boost,.7)
            for _ in range(120):w.step(1/60,brake=True)
            self.assertTrue(w.boost_locked)
            self.assertGreater(w.speed,40)
            for _ in range(80):w.step(1/60)
            self.assertFalse(w.boost_locked)
            w.step(1/60,boost=True)
            self.assertTrue(w.boosting)

    def test_boss_proxy_cannot_skip_live_parts(self):
        for stage in (1,2,3,4,5,7,8,9):
            w=World(stage=stage)
            w.spawn_boss([])
            self.assertFalse(w.strike(w.boss,999,[]),stage)
            self.assertEqual(w.boss_health(),1)
            self.assertFalse(w.retreat)
            self.assertEqual(w.state,"fly")

    def test_squadron_progression(self):
        for tier in (1,2,3):
            w=World(stage=13 if tier==3 else 7)
            if tier==3:
                w.mission.enter(1)
            else:
                w.ace_tier=tier
                w.spawn_boss([])
            e=w.encounter
            self.assertEqual(e.tier,tier)
            t=next(t for t in e.parts if t.k==0)
            e.clock=4
            t.x,t.y,t.z=w.x,w.y,w.z+65
            w.heading=t.heading=0
            e.stalk(w,.016,[])
            self.assertEqual(bool(t.evade),tier>=2)
            t.evade=.46
            hp=t.hp
            e.hit(t,2,[])
            self.assertEqual(t.hp==hp,tier==3)
            t.evade=0
            t.z=w.z-65
            t.cool=0
            e.stalk(w,.016,[])
            shot=next(s for s in w.foe_shots if getattr(s,"laser",False))
            self.assertEqual(shot.damage,17 if tier==3 else 11)
            w.foe_shots=[shot]
            shot.x,shot.y,shot.z=w.x,w.y,w.z
            w.safe=0
            hp=w.health
            e.projectiles(.001,[])
            self.assertEqual(hp-w.health,shot.damage)

    def test_ace_reversal(self):
        w=World(stage=7)
        w.spawn_boss([])
        e=w.encounter
        t=next(t for t in e.parts if t.k==0)
        e.clock=4
        t.x,t.y,t.z=w.x,w.y,w.z+65
        w.heading=t.heading=0
        e.stalk(w,.016,[])
        self.assertGreater(t.evade,0)
        t.evade=0
        t.z=w.z-65
        t.cool=0
        e.stalk(w,.016,[])
        self.assertTrue(t.on_tail)
        self.assertEqual(t.burst,1)
        self.assertTrue(w.foe_shots)

    def test_horizon(self):
        import view,pygame
        w=World(stage=8,pilots=("lucy","baxter"))
        w.spawn_boss([])
        for _ in range(35):
            w.step(1/60,steer=1,bank=1,second=dict(steer=-1))
        self.assertTrue(4<w.horizon<=5)
        self.assertTrue(-3.6<=w.players[1].horizon<-3)
        for _ in range(60):w.step(1/60)
        self.assertEqual(w.horizon,0)
        w.step(1/60,roll=1)
        self.assertEqual(w.horizon,0)
        for h in (135,270):
            s=pygame.Surface((480,h))
            for angle in (-5,-3.6,3.6,5):
                s.fill("white")
                s.fill("red",(369,h//2-1,3,3))
                view.tilt_scene(s,angle)
                x,y,_=view.tilt_point((370,h//2,1),angle,h)
                self.assertEqual(s.get_at((round(x),round(y))).g,0)
                for u in (0,479):
                    for v in (0,h-1):self.assertEqual(s.get_at((u,v)).r,255)

    def test_bank_on_rails(self):
        for direction in (-1,1):
            speeds=[]
            for bank in (0,-direction,direction):
                w=World()
                run(w,.3,lambda _: dict(steer=direction,bank=bank))
                speeds.append(w.vx*direction)
            self.assertAlmostEqual(speeds[0],speeds[1])
            self.assertAlmostEqual(speeds[2],1.6*speeds[0])

    def test_bank_held_through_direction_change(self):
        for stage in (0,8):
            for side in (-1,1):
                w=World(stage=stage)
                if stage:w.spawn_boss([])
                run(w,.3,lambda _:dict(bank=side,steer=side))
                for _ in range(24):
                    w.step(1/60,bank=side,steer=-side)
                    self.assertGreater(w.roll*side,1)
                self.assertLess((w.turn_rate if stage else w.vx)*side,0)
                run(w,.35)
                self.assertAlmostEqual(w.roll,0,delta=.02)

    def test_trigger_braking(self):
        from unittest.mock import Mock, patch
        import main, pygame
        with patch.object(main.Controls,"scan"), patch.object(pygame.key,"get_pressed",return_value=dict.fromkeys(
                [k for m in (main.KEYS,main.P1_KEYS,main.P2_KEYS) for keys in m.values() for k in keys],False)):
            controls=main.Controls()
            axes=[{},{}]
            for values in axes:
                pad=Mock()
                pad.get_button.return_value=False
                pad.get_axis.side_effect=lambda axis,v=values:v.get(axis,0)
                controls.pads.append((None,pad))
            controls.poll()
            for trigger in (pygame.CONTROLLER_AXIS_TRIGGERLEFT,pygame.CONTROLLER_AXIS_TRIGGERRIGHT):
                axes[1][trigger]=32767
                controls.poll(0)
                self.assertFalse(controls.held["brake"])
                controls.poll(1)
                self.assertTrue(controls.held["brake"])
                controls.poll()
                self.assertTrue(controls.held["brake"])
                axes[1][trigger]=120
                controls.poll()
                self.assertFalse(controls.held["brake"])
            controls.pads[0][1].get_button.side_effect=lambda b:b==pygame.CONTROLLER_BUTTON_Y
            controls.poll()
            self.assertTrue(controls.held["brake"])

    def test_debug_jump_keeps_controls_usable(self):
        from unittest.mock import Mock
        import controls_menu as menu, flight_debug
        changed={"1":{"fire":"b","bomb":"a"}}
        for saved,expected in (({},menu.DEFAULTS),({"buttons":changed},{**menu.DEFAULTS,**changed["1"]})):
            app=Mock()
            app.save_data=saved
            app.world.players=[]
            flight_debug.Selector().launch(app)
            self.assertEqual(menu.bindings(app.save_data,0),expected)

    def test_buttons_are_set_per_player(self):
        from unittest.mock import Mock, patch
        import controls_menu as menu, main, pygame
        data={"flip":True}
        self.assertTrue(menu.flipped(data,1))
        menu.flip(data,1)
        self.assertEqual((menu.flipped(data,0),menu.flipped(data,1)),(True,False))
        menu.assign(data,1,"fire","b")
        self.assertEqual((menu.bindings(data,1)["fire"],menu.bindings(data,1)["bomb"]),("b","a"))
        self.assertEqual(menu.bindings(data,0),menu.DEFAULTS)
        with patch.object(main.Controls,"scan"), patch.object(pygame.key,"get_pressed",return_value=dict.fromkeys(
                [k for m in (main.P1_KEYS,main.P2_KEYS) for keys in m.values() for k in keys],False)):
            pad=main.Controls()
            stick=Mock()
            stick.get_numbuttons.return_value=11
            stick.get_numaxes.return_value=stick.get_numhats.return_value=0
            stick.get_button.side_effect=lambda n:n==1
            pad.pads=[(None,None),(stick,None)]
            pad.pads[0]=pad.pads[1]
            pad.block=False
            pad.binds=menu.bindings(data,1)
            pad.poll(1)
            self.assertTrue(pad.held["fire"])
            self.assertFalse(pad.held["bomb"])

    def test_controls_screen_asks_for_a_button(self):
        from unittest.mock import Mock
        import controls_menu as menu, main
        held=[0]
        stick=Mock()
        stick.get_numbuttons.return_value=11
        stick.get_button.side_effect=lambda n:n in held
        app=Mock()
        app.save_data={}
        for seat,pad in enumerate((app.controls,app.partner)):
            pad.pads_for.return_value=[(stick,None)] if seat==0 else []
            pad.held=dict.fromkeys(main.ACTIONS,False)
            pad.pressed=dict(pad.held)
        screen=menu.Screen("title")
        app.controls.pressed["fire"]=True
        screen.update(app,.02)
        app.controls.pressed["fire"]=False
        screen.update(app,.02)              # the choosing press is still down
        self.assertNotIn("buttons",app.save_data)
        held.clear();screen.update(app,.02)
        held.append(2);screen.update(app,.02)
        binds=menu.bindings(app.save_data,0)
        self.assertEqual((binds["fire"],binds["boost"]),("x","a"))
        self.assertIsNone(screen.waiting[0])
        app.controls.pressed["bomb"]=True
        screen.update(app,.02)
        app.go.assert_called_once_with("title")

    def test_bank_after_roll(self):
        for stage in (7,8):
            w=World(stage=stage,pilots=("lucy","ollie"))
            w.spawn_boss([])
            a,b=w.players
            start_a,start_b=a.heading,b.heading
            for i in range(42):
                w.step(1/60,steer=-1,bank=-1,roll=-1 if i==0 else 0,
                       second=dict(steer=1))
                if i==5:
                    self.assertTrue(a.rolling())
            self.assertFalse(a.rolling())
            self.assertAlmostEqual(start_a-a.heading,1.6*(b.heading-start_b))
            self.assertLess(a.roll,-1)
            self.assertLess(b.roll,.5)

    def test_solo_pilot_selection(self):
        import main, crew
        from unittest.mock import Mock
        a=main.App.__new__(main.App)
        a.debug=main.flight_debug.Selector()
        a.controls,a.partner,a.audio=Mock(),Mock(),Mock()
        a.t=0
        a.save_data={}
        a.pilots=["lucy","baxter"]
        def press(key):
            a.controls.pressed=dict.fromkeys(main.ACTIONS,False)
            a.controls.pressed[key]=True
            a.update(1/60)
        self.assertNotIn("whiskers",a.roster())
        self.assertNotIn("bogey",a.roster())
        a.save_data["whiskers"]=True
        a.save_data["bogey"]=True
        for i,who in enumerate(crew.CREW):
            a.go("title")
            press("fire")
            self.assertEqual(a.mode,"select")
            self.assertEqual(list(crew.CREW)[a.choices[0]],crew.LEADER)
            for _ in range(i):press("right")
            press("fire")
            self.assertEqual(a.pilots,[who])
            self.assertEqual(a.mode,"route")

    def test_edge_of_sleep(self):
        from rules import World
        import boneyard,finale
        from catharsis import aim,pos,clamp
        import math
        w=World(stage=13,seed=42)
        m=w.mission
        w.level=4;w.rank=13;w.aim_assist=False
        for n in range(10):
            for i in range(60*310):
                e=w.encounter
                if n>=7:cmd=royal(w,w)
                elif e:
                    goals=[t for t in e.parts if not t.dead and t.role!='satellite']
                    cmd={}
                    if goals:
                        d,x,y=min((aim(w,pos(t)) for t in goals),key=lambda a:abs(a[1])+abs(a[2])+a[0]/260)
                        cmd=dict(steer=clamp(x*4,-1,1),climb=clamp(y*5,-1,1),brake=d<110 or abs(x)>1,fire=True)
                else:
                    x,y=0,28
                    for z,k,g,h in m.gates:
                        if 0<z-w.z<320:
                            x,y=g,h
                            if k in ('rocks','lightning','laser','fan'):x=-32 if g>=0 else 32
                            if k in ('fire','stairs','river'):y=52
                            if k=='fork':x=32
                            break
                    cmd=dict(steer=clamp((x-w.x)*.1,-1,1),climb=clamp((y-w.y)*.1,-1,1),fire=True)
                events=w.step(1/60,**cmd)
                if w.state!='fly' or m.section!=n:break
        
            if n<9:
                data=dict(events)["checkpoint"]
                restored=World(stage=13)
                boneyard.restore(restored,data)
                self.assertEqual(restored.mission.section,n+1)
                self.assertEqual(restored.wingmen,w.wingmen)
                self.assertEqual(restored.score,w.score)
                self.assertEqual(restored.level,w.level)
        self.assertEqual(w.state,"won")
        self.assertTrue(finale.triggered(w,events))

    def test_whiskers_commits_to_lane_and_exposes_bell(self):
        w=World(stage=13)
        w.mission.enter(8)
        e=w.encounter
        e.clock=2
        e.stalk(w,1/60,[])
        lane=e.rush
        self.assertIsNotNone(lane)
        self.assertEqual(e.weak.radius,0)
        w.x+=120
        e.clock=3
        e.stalk(w,1/60,[])
        self.assertEqual(e.rush,lane)
        self.assertEqual(w.health,FULL)
        e.clock=4
        e.stalk(w,1/60,[])
        self.assertGreater(e.weak.radius,0)
        self.assertEqual((e.weak.x,e.weak.y,e.weak.z),e.local(0,-9,-17))

    def test_whiskers_pointer_does_not_damage_distant_pilot(self):
        w=World(stage=13)
        w.mission.enter(7)
        e=w.encounter
        e.remaining=7
        e.start([])
        w.safe=0
        w.dot=(0,45,130)
        e.clock=3.4
        e.stalk(w,1/60,[])
        self.assertEqual(w.health,FULL)
        self.assertEqual(len(e.mines),4)

    def test_last_life_is_a_duel(self):
        w=World(stage=13)
        w.mission.enter(9)
        w.mission.scene=0
        e=w.encounter
        e.remaining=1
        e.start([])
        self.assertEqual(e.phase,"eject")
        run(w,6,lambda w:dict(fire=True))
        self.assertFalse(w.shots or w.foe_shots)
        run(w,1.5)
        self.assertEqual(e.phase,"fight")
        self.assertEqual([part.role for part in e.parts],["fighter"])
        self.assertTrue(any(s.laser for s in w.foe_shots))
        run(w,5)
        self.assertEqual(e.health(),e.capacity)
        self.assertFalse(e.allies)

    def test_whiskers_coop_from_checkpoints(self):
        for n in (7,8,9):
            w=World(stage=13,pilots=("lucy","baxter"))
            w.mission.enter(n)
            w.mission.scene=0
            for _ in range(60*180):
                w.step(1/60,**royal(w,w),second=royal(w,w.players[1]))
                if w.state!="fly" or w.mission.section!=n:break
            if n==9:self.assertEqual(w.state,"won")
            else:self.assertEqual(w.mission.section,n+1)

    def test_edge_escape_retries_only_breach(self):
        w=World(stage=13,pilots=("lucy","ollie"))
        m=w.mission
        w.score=200
        m.enter(4)
        m.scene=0
        w.score+=100
        m.timer=.01
        events=w.step(1/60)
        self.assertIn(("detonate",None),events)
        self.assertEqual((m.section,w.score,w.z,m.timer),(4,200,0,60))
        self.assertTrue(m.scene)
        self.assertTrue(all(p.z==0 for p in w.players))

    def test_edge_armada_and_seals(self):
        w=World(stage=13)
        m=w.mission
        m.enter(2)
        events=[]
        for z,k,kw in w.pending:
            if k=="battery":
                w.spawn(k,kw,events)
                w.strike(w.things[-1],3,events)
        self.assertGreaterEqual(m.cannons,6)
        self.assertEqual(sum(name=="tip" for name,_ in events),1)
        m.enter(6)
        _,kind,kw=next(q for q in w.pending if q[1]=="lock")
        w.spawn(kind,kw,events)
        w.strike(w.things[-1],2,events)
        self.assertIn(kw["gate"],m.opened)
        w.x,w.y,w.z,w.safe=kw["x"],kw["y"],kw["gate"],0
        m.pass_gates(w.z-1,events)
        self.assertEqual(w.health,FULL)
        m.opened.clear()
        m.pass_gates(w.z-1,events)
        self.assertLess(w.health,FULL)

    def test_map_after_mission(self):
        import main, somnia
        from unittest.mock import Mock
        a=main.App.__new__(main.App)
        a.debug=main.flight_debug.Selector()
        a.controls,a.partner,a.audio=Mock(),Mock(),Mock()
        a.t=0
        a.pilots=["lucy"]
        a.menu=lambda options:"SYSTEM MAP"
        a.save=lambda:None
        a.save_data={}
        for stage,expected in ((0,1),(3,4),(2,4),(12,1)):
            a.stage=stage
            a.world=World(stage=stage)
            a.world.state="won"
            somnia.complete(a)
            a.go("over")
            a.follow=lambda dt:None
            a.update(1/60)
            self.assertEqual((a.mode,a.i),("route",expected))
            self.assertEqual(a.save_data["port"],stage)
        a.world.state="over"
        a.go("over")
        a.update(1/60)
        self.assertEqual(a.i,12)
        a.save_data["cleared"]=list(range(13))
        self.assertEqual(somnia.next_planet(a),13)
        a.save_data.update(port=13,cleared=list(range(14)))
        self.assertEqual(somnia.next_planet(a),0)

    def test_map_navigation(self):
        import somnia
        for count in (13,14):
            for i in range(count):
                for key in ("up","down","left","right"):
                    hit={k:k==key for k in ("up","down","left","right")}
                    dest=somnia.navigate(i,hit,count)
                    self.assertIn(dest,range(count))
                    if key=="right":self.assertEqual(dest,(i+1)%count)
                    if key=="down" and i+7<count:self.assertEqual(dest,i+7)

    def test_edge_unlock(self):
        from types import SimpleNamespace
        import somnia
        a=SimpleNamespace(save_data=dict(cleared=list(range(12))),stage=12,
                          world=World(stage=12),save=lambda:None)
        self.assertFalse(somnia.unlocked(a))
        somnia.complete(a)
        self.assertTrue(somnia.unlocked(a))
        self.assertNotIn("whiskers",a.save_data)
        a.stage=13
        somnia.complete(a)
        self.assertTrue(a.save_data["whiskers"])

    def test_finale_only_on_final_blow(self):
        import finale
        w=World(stage=1)
        w.spawn_boss([])
        for wave in range(3):
            events=[]
            for t in list(w.encounter.parts):
                w.strike(t,t.hp,events)
            core=w.encounter.parts[-1]
            w.strike(core,core.hp,events)
            self.assertEqual(finale.triggered(w,events),wave==2)
            run(w,2.5)
        self.assertFalse(finale.triggered(w,[]))
        for stage,section in ((10,4),(11,3),(12,5),(12,8)):
            w=World(stage=stage)
            w.mission.enter(section)
            self.assertFalse(finale.triggered(w,[]))
            w.encounter.remaining=0
            self.assertTrue(finale.triggered(w,[]))
            w.step(1/60)
            self.assertFalse(finale.triggered(w,[]))

    def test_partial_stick_across_menu_threshold(self):
        from unittest.mock import Mock, patch
        import main
        stick=Mock()
        stick.get_numaxes.return_value=2
        stick.get_numhats.return_value=stick.get_numbuttons.return_value=0
        keys=dict.fromkeys((k for group in main.KEYS.values() for k in group),False)
        with patch.object(main.Controls,"scan"), patch.object(main.pygame.key,"get_pressed",return_value=keys):
            c=main.Controls()
            c.block=False
            c.pads=[(stick,None)]
            for x in (.1,.49,.51,-.51,1):
                stick.get_axis.side_effect=[x,0]
                c.poll()
                self.assertAlmostEqual(c.x,0 if x==.1 else (x-(.18 if x>0 else -.18))/.82)
                self.assertEqual(c.held["right"],x>.5)

    def test_vertical_coop(self):
        import pygame, main, view, caldera
        app=main.App.__new__(main.App)
        app.screen=pygame.Surface((480,270))
        app.cam=view.Camera()
        app.stage=3
        w=app.world=World(stage=3,pilots=("lucy","baxter"))
        self.assertFalse(app.split_route())
        w.z=caldera.FORKS[0][0]
        self.assertTrue(app.split_route())
        original=app.screen,app.cam
        def paint(i,p):
            app.screen.fill((90+100*i,0,0))
            app.screen.fill((0,255,0),(240,0,1,270))
        app.vertical_views(paint)
        self.assertEqual(original,(app.screen,app.cam))
        for y in (0,269):
            for i in (0,1):
                self.assertEqual(app.screen.get_at((i*240+10,y)).r,90+i*100)
                self.assertEqual(app.screen.get_at((i*240+120,y)).g,255)
        w.lives=0
        self.assertFalse(app.split_route())

    def test_shallow_crossing_on_split_screen(self):
        import pygame, view
        if not view.zbuffer.raster:
            self.skipTest("native depth buffer unavailable")
        parent=pygame.Surface((500,280))
        s=parent.subsurface((10,140,480,135))
        for reverse in (False,True):
            parent.fill(0)
            faces=[]
            for slope,col in [(0,(0,0,255)),(.2,(255,0,0))]:
                points=[(x,y,100+slope*x/20) for x,y in
                        [(-20,-10),(20,-10),(20,10),(-20,10)]]
                view.submit(faces,points,col,300,67.5,True)
            if reverse:faces.reverse()
            view.paint_faces(s,faces)
            self.assertEqual(s.get_at((210,67)).r,255)
            self.assertEqual(s.get_at((270,67)).b,255)
            self.assertEqual(parent.get_at((220,67)).r,0)
            self.assertFalse(parent.get_locked())

    def test_native_and_python_drawing_match(self):
        import pygame, view
        maker=view.zbuffer.model_maker
        if not maker:
            self.skipTest("native renderer unavailable")
        def picture(native):
            view.zbuffer.model_maker=maker if native else None
            cam=view.Camera()
            cam.x,cam.y,cam.z=0,8,0
            s=pygame.Surface((480,270),0,32)
            view.begin_scene(cam)
            view.draw_model(s,cam,view.box(0,0,0,20,12,30,(200,120,60)),-4,8,16,yaw=.4,roll=.3)
            view.draw_model(s,cam,view.boss_head(),14,10,90,pitch=.2,tint=(255,255,255))
            view.draw_model(s,cam,view.tree(30),-40,0,300,scale=1.4)
            view.draw_model(s,cam,view.ring((255,90,70)),0,10,60)
            view.end_scene(s,cam)
            view.draw_model(s,cam,view.acorn(4),6,4,40)
            return pygame.image.tobytes(s,"RGB")
        try:
            self.assertEqual(picture(True),picture(False))
        finally:
            view.zbuffer.model_maker=maker

    def test_ready_built_renderer_is_current(self):
        import hashlib
        from pathlib import Path
        here=Path(__file__).resolve().parent
        source=(here/"raster.c").read_bytes().replace(b"\r\n",b"\n")
        name="raster-AMD64-%s.dll"%hashlib.sha256(source).hexdigest()[:16]
        self.assertTrue((here/"native"/name).exists(),"raster.c changed: rebuild native/"+name)

    def test_crossing_panels(self):
        import pygame, view
        cam=view.Camera()
        cam.x=cam.y=cam.z=0
        s=pygame.Surface((480,270))
        deck=view.flat([(-12,-8,-100),(48,-32,50),(48,32,50),(-12,8,-100)],(255,0,0))
        wall=view.flat([(-24,-16,0),(24,-16,0),(24,16,0),(-24,16,0)],(0,0,255))
        models=[(deck,150),(wall,100)]
        for order in (models,models[::-1]):
            s.fill(0)
            view.begin_scene(cam)
            for model,z in order:
                view.draw_model(s,cam,model,0,0,z)
            view.end_scene(s,cam)
            self.assertGreater(s.get_at((185,135)).r,0)
            self.assertGreater(s.get_at((300,135)).b,0)

    def test_turn_ramps_up_and_settles(self):
        w=World(stage=7)
        w.spawn_boss([])
        p=w.players[0]
        w.step(1/60,steer=1)
        initial=p.turn_rate
        for _ in range(45):
            w.step(1/60,steer=1)
        self.assertTrue(0<initial<p.turn_rate/3)
        for _ in range(30):
            w.step(1/60)
        self.assertLess(abs(p.turn_rate),.01)

    def test_independent_flight(self):
        w=World(stage=7,pilots=("lucy","ollie"))
        w.spawn_boss([])
        e=w.encounter
        a,b=w.players
        for _ in range(45):
            w.step(1/60,steer=-1,boost=True,climb=.4,second={"steer":1,"brake":True})
        self.assertLess(a.heading,0)
        self.assertGreater(b.heading,0)
        self.assertGreater(a.z,b.z+30)
        self.assertGreater(a.y,b.y)
        self.assertEqual(len(e.allies),2)

    def test_exhaust_history(self):
        w=World(stage=8,pilots=("lucy","ollie"))
        w.spawn_boss([])
        partner=w.players[1]
        for _ in range(90):
            w.step(1/60,steer=.5,second=dict(brake=True))
        self.assertLessEqual(len(w.wake),48)
        self.assertNotEqual(w.wake[0][1],w.wake[-1][1])
        self.assertEqual(partner.wake[0][1],partner.wake[-1][1])
        w.encounter.hurt(w,[],FULL)
        self.assertFalse(w.wake)
        self.assertTrue(partner.wake)

    def test_boundary_loop(self):
        import math
        from catharsis import RADIUS, ship_pose
        for stage in (7,8,9):
            w=World(stage=stage,pilots=("lucy","ollie"))
            w.spawn_boss([])
            boundary=getattr(w.encounter,"radius",RADIUS)
            w.x,w.z,w.heading,w.speed=0,boundary-.1,0,58
            partner=w.players[1]
            initial=partner.heading
            w.step(1/60)
            self.assertGreater(w.edge,0)
            self.assertAlmostEqual(w.heading,0)
            height=w.y
            w.encounter.hurt(w,[])
            self.assertEqual(w.health,FULL)
            for j in range(80):
                before=w.heading
                w.step(1/60,second=dict(steer=.3))
                self.assertLess(abs(math.remainder(w.heading-before,math.tau)),.08)
                self.assertLessEqual(math.hypot(w.x,w.z),boundary+.001)
                if j==29:
                    self.assertAlmostEqual(ship_pose(w)[1],math.pi/2,delta=.1)
            self.assertFalse(w.edge)
            self.assertGreater(w.y,height)
            self.assertLess(w.z,boundary-18)
            self.assertGreater(partner.heading,initial)
            self.assertLess(math.cos(w.heading),-.99)

    def test_patrol_rescue(self):
        w=World()
        run(w,1)
        hunter=next(t for t in w.things if getattr(t,"style",None)=="hunter")
        events=[]
        w.strike(hunter,2,events)
        self.assertEqual(w.score,350)
        self.assertTrue(any(name=="tip" for name,_ in events))
        run(w,4)
        self.assertFalse(hunter.lead.dead)
        self.assertTrue(all(w.wingmen.values()))

    def test_patrol_crossfire(self):
        w=World()
        run(w,1)
        hunter=next(t for t in w.things if getattr(t,"style",None)=="hunter")
        run(w,4)
        self.assertTrue(hunter.lead.dead and hunter.dead)
        self.assertEqual((w.kills,w.score,w.health),(0,0,FULL))
        self.assertTrue(all(w.wingmen.values()))

    def second_wave(self,stage):
        w=World(stage=stage,seed=42)
        w.pending=[]
        run(w,5.2)
        return w

    def test_carrier_intercept(self):
        for intercept in (False,True):
            w=self.second_wave(2)
            if intercept:
                w.strike(next(t for t in w.things if t.style=="carrier"),6,[])
                self.assertEqual(w.score,400)
            run(w,2)
            self.assertEqual(sum(t.style=="dart" for t in w.things),0 if intercept else 2)

    def test_link_interrupt(self):
        for interrupt in (False,True):
            w=self.second_wave(9)
            if interrupt:
                w.strike(next(t for t in w.things if t.style=="link"),2,[])
            run(w,2.2)
            self.assertEqual(len(w.foe_shots),0 if interrupt else 6)

    def test_raider_and_helix_rewards(self):
        w=self.second_wave(1)
        w.strike(next(t for t in w.things if t.style=="raider"),3,[])
        self.assertEqual(sum(t.kind=="bone" for t in w.things),1)
        w=self.second_wave(0)
        for t in w.things:
            if t.style=="helix":
                w.strike(t,1,[])
        self.assertEqual((w.score,w.kills),(700,3))

    def test_intercept_bomber(self):
        w=World(stage=2)
        w.pending=[]
        run(w,.5)
        bomber=next(t for t in w.things if t.style=="bomber")
        w.strike(bomber,4,[])
        run(w,2.5)
        self.assertFalse(any(t.kind=="mine" for t in w.things))
        w=World(stage=2)
        w.pending=[]
        run(w,3)
        self.assertEqual(sum(t.kind=="mine" for t in w.things),2)

    def test_banked_twin_lasers(self):
        import math
        for stage in (0,8):
            w=World(stage=stage)
            if stage:
                w.spawn_boss([])
            p=w.players[0]
            p.level=3
            p.lean=p.roll=math.pi/2
            if stage:
                p.heading=.7
                w.encounter.fly(p,{"fire":True},0,[])
            else:
                p.fire([])
            left,right=w.shots
            self.assertAlmostEqual(left.x,right.x)
            self.assertAlmostEqual(left.z,right.z)
            self.assertAlmostEqual(left.y-right.y,5.2)

    def test_both_range_boxes_match_fired_bolts(self):
        for speed in (50,90,170):
            for level in (1,2,3,4):
                for assisted in (False,True):
                    w=World(pilots=("lucy","ollie"))
                    p=w.players[1]
                    w.aim_assist=assisted
                    p.speed,p.level,p.vx,p.vy=speed,level,55,-23
                    p.roll=-1.1
                    w.things=[Thing("drone",p.x+20,p.y-6,p.z+140,radius=7)]
                    marks=list(p.range_marks())
                    p.fire([])
                    self.assertEqual(len(marks),2)
                    self.assertEqual(len(w.shots),1 if level==1 else 2)
                    for distance,(points,locked) in zip((75,150),marks):
                        self.assertEqual(locked,assisted)
                        self.assertEqual(len(points),len(w.shots))
                        for shot,(x,y,z) in zip(w.shots,points):
                            self.assertEqual(z,p.z+distance)
                            dt=(z-shot.z)/shot.vz
                            self.assertAlmostEqual(shot.x+shot.vx*dt,x)
                            self.assertAlmostEqual(shot.y+shot.vy*dt,y)

    def test_manual_aim(self):
        from rules import Thing
        w=World()
        w.things=[Thing("drone",4,w.y,w.z+110,radius=6)]
        w.aim_assist=False
        w.fire([])
        self.assertEqual(w.shots[-1].vx,0)
        w.aim_assist=True
        w.fire([])
        self.assertGreater(w.shots[-1].vx,0)

        w=World(stage=7)
        w.spawn_boss([])
        e=w.encounter
        e.parts=[Thing("target",w.x+5,w.y,w.z+110,radius=6)]
        w.heading=w.pitch=0
        for enabled in (False,True):
            w.aim_assist=enabled
            w.cool=0
            e.fly(w,dict(fire=True),1/60,[])
            self.assertEqual(w.shots[-1].velocity[0]>0,enabled)

    def test_flight_reversal(self):
        import math
        w=World(stage=7)
        w.spawn_boss([])
        initial=w.heading
        for turn in range(2):
            w.step(1/60,brake=True,boost=True)
            self.assertTrue(w.edge and w.manual_turn)
            for _ in range(95):
                before=w.heading
                w.step(1/60,brake=True,boost=True)
                self.assertLess(abs(math.remainder(w.heading-before,math.tau)),.08)
            self.assertFalse(w.edge)
            self.assertAlmostEqual(math.cos(w.heading-initial),(-1,1)[turn])
            w.step(1/60)

    def test_catharsis(self):
        for pilots in (("lucy",),("penguin","ollie")):
            w=WhiskersWorld(seed=42,stage=7,pilots=pilots)
            seen=set()
            for _ in range(12000):
                w.step(1/60,**royal(w,w),second=royal(w,w.players[-1]))
                if w.encounter:
                    seen.add(w.encounter.life)
                if w.state!="fly":
                    break
            self.assertEqual(seen,set(range(10)))
            self.assertEqual(w.state,"won")
            self.assertEqual(w.boss_health(),0)

    def test_pointer_alternates_and_requires_a_mine(self):
        w=WhiskersWorld(stage=7,pilots=("lucy","baxter"))
        w.spawn_boss([])
        e=w.encounter
        e.life=1
        e.start([])
        for _ in range(172):
            w.step(1/60,fire=True,second=dict(fire=True))
        self.assertFalse(w.shots)
        self.assertEqual(e.focus,1)
        self.assertEqual(len(e.mines),2)
        self.assertFalse(w.strike(w.boss,99,[]))

    def test_roll_required_for_pounce(self):
        w=WhiskersWorld(stage=7)
        w.spawn_boss([])
        e=w.encounter
        e.life=7
        e.start([])
        run(w,3)
        self.assertLess(w.health,FULL)
        self.assertFalse(e.weak.radius)
        run(w,4.55,lambda _:dict(brake=True))
        w.step(1/60,roll=1)
        run(w,.4)
        self.assertTrue(e.weak.radius)

    def test_undertow_isolation(self):
        import audio,sortie_art
        from types import SimpleNamespace
        from unittest.mock import patch
        w=World(stage=2)
        w.z=1640*10+400-540  # midway through an active fleet flyby
        app=SimpleNamespace(world=w,cam=None,screen=None)
        for phase in ("jump","drift","fight","escape"):
            w.rift.phase=phase
            self.assertEqual(audio.score_for(w),"undertow")
            with patch.object(sortie_art,"cruiser") as ship:
                sortie_art.broadside(app)
                ship.assert_not_called()
        for phase in ("done","miss","chain"):
            w.rift.phase=phase
            self.assertEqual(audio.score_for(w),"salvage")

    def test_ravine_before_pursuit(self):
        import ravine,audio
        w=World(stage=6)
        warnings=0
        for _ in range(6600):
            events=w.step(1/60,**chase(w,w))
            warnings+=events.count(("thunder",None))
            if w.encounter:break
            self.assertEqual(audio.score_for(w),"aurora")
        self.assertGreaterEqual(w.z,ravine.LENGTH)
        self.assertEqual(warnings,4)
        self.assertEqual(w.encounter.phase,"run")
        self.assertEqual(audio.score_for(w),"intercept")
        self.assertEqual(w.lives,3)

    def test_ravine_safe_lines_and_hazards(self):
        import ravine
        w=World(stage=6)
        for gate in ravine.COURSE:
            z,kind,side,_=gate
            w.x,w.y=ravine.line(gate)
            self.assertTrue(ravine.clear(gate,w),gate)
            w.x=ravine.center(z)-side*22
            w.y=42 if kind in ("under","grotto") else 15
            self.assertFalse(ravine.clear(gate,w),gate)

    def test_perpetual_twilight(self):
        for pilots in (("lucy",),("baxter","ollie")):
            w=World(stage=6,pilots=pilots)
            attacks=set()
            for _ in range(14000):
                w.step(1/60,**chase(w,w),second=chase(w,w.players[-1]))
                if w.encounter and w.encounter.phase=="attack":
                    attacks.add(w.encounter.form)
                if w.state!="fly":
                    break
            self.assertEqual(attacks,{0,1,2})
            self.assertEqual(w.state,"won")
            self.assertEqual(w.boss_health(),0)

    def test_twilight_misses_and_second_chance(self):
        w=World(stage=6)
        w.z=w.boss_at
        w.pending=[]
        w.step(1/60)
        e=w.encounter
        e.phase="chase"
        e.gap=240
        e.gates=[(w.z,40,40,0)]
        w.step(1/60)
        self.assertLess(w.health,FULL)
        self.assertGreater(e.gap,240)
        self.assertFalse(w.strike(e.target,10,[]))
        e.gates=[]
        e.gap=100
        w.step(1/60)
        w.strike(e.target,1,[])
        e.clock=12
        w.step(1/60)
        self.assertEqual(e.phase,"run")
        self.assertEqual(e.hp,20)
        self.assertEqual(w.state,"fly")

    def empty(self):
        world = World()
        world.pending = []
        return world

    def test_laser_progression(self):
        w = self.empty()
        for level, damage in [(1,[1]),(2,[1,1]),(3,[2,2]),(4,[2,2]),(4,[2,2])]:
            self.assertEqual(w.level, level)
            w.shots.clear()
            w.fire([])
            self.assertEqual([s.power for s in w.shots], damage)
            w.touch(Thing("poop",w.x,w.y,w.z), [])

    def test_volley_cadence(self):
        for stage in (0,8):
            counts=[]
            for level, sound in enumerate(("laser","twin","super","nova"),1):
                w=World(stage=stage)
                w.pending=[]
                if stage:w.spawn_boss([])
                w.level=level
                events=run(w,1,lambda _:dict(fire=True))
                counts.append(events.count((sound,None)))
                self.assertTrue(w.shots)
                self.assertTrue(all(s.power==(2 if level>=3 else 1) for s in w.shots))
            self.assertEqual(counts[0],counts[1])
            self.assertLess(counts[1],counts[2])
            self.assertLess(counts[2],counts[3])

    def test_team_supplies_and_bombs(self):
        w = World(pilots=("penguin","ollie"))
        a,b = w.players
        self.assertEqual(set(w.wingmen), {"lucy","baxter"})
        w.things.append(Thing("poop",b.x,b.y,2))
        w.step(1/60,bomb=True,second=dict(bomb=True))
        self.assertEqual((a.level,b.level),(1,2))
        self.assertEqual((a.bombs,b.bombs),(2,2))
        b.health = 10
        for kind,value in [("smallbone",30),("bone",75),("ring",87),("bone",FULL)]:
            b.touch(Thing(kind,b.x,b.y,b.z),[])
            self.assertEqual(b.health,value)
        self.assertEqual(a.health,FULL)

    def test_surviving_wingman(self):
        w = World(pilots=("baxter","lucy"))
        a,b = w.players
        a.lives = b.lives = 1
        a.hurt(FULL,[])
        w.step(1/60,second=dict(steer=1,fire=True))
        self.assertEqual(w.state,"fly")
        self.assertGreater(b.x,11)
        self.assertTrue(w.shots)
        b.hurt(FULL,[])
        self.assertEqual(w.state,"over")

    def test_stays_in_bounds(self):
        world = self.empty()
        run(world, 4, lambda w: {"steer": 1, "climb": -1})
        self.assertEqual((world.x, world.y), (60.0, 5.0))

    def test_laser_downs_a_mine(self):
        world = self.empty()
        world.things.append(Thing("mine", 0, 22, 120, hp=2, radius=5.5))
        run(world, 1, lambda w: {"fire": True})
        self.assertEqual(world.kills, 1)

    def test_roll_bats_acorns_away(self):
        for roll, expected in ((0, FULL - 11), (1, FULL)):
            world = self.empty()
            world.throw(Thing("drone", 0, 22, 60))
            run(world, 0.8, lambda w: {"roll": roll})
            self.assertEqual(world.health, expected)

    def test_manual_bomb(self):
        w=self.empty()
        w.bombs=1
        target=Thing("mine",36,22,80,hp=12,radius=5)
        w.things.append(target)
        w.step(1/60,bomb=True)
        run(w,.15)
        self.assertGreater(w.bomb.xyz[2],w.z+20)
        self.assertEqual(target.hp,12)
        w.step(1/60,bomb=True)
        self.assertIsNone(w.bomb)
        self.assertEqual((w.bombs,target.hp),(0,4))
        run(w,.2)
        self.assertEqual(target.hp,4)

    def test_arena_bomb_and_death(self):
        w=World(stage=8,pilots=("lucy","ollie"))
        w.spawn_boss([])
        a,b=w.players
        a.level=b.level=4
        w.step(1/60,bomb=True,second=dict(bomb=True))
        self.assertTrue(a.bomb and b.bomb)
        w.step(1/60,bomb=True)
        self.assertIsNone(a.bomb)
        self.assertIsNotNone(b.bomb)
        b.safe=0
        b.hurt(200,[])
        self.assertIsNone(b.bomb)
        self.assertEqual((a.level,b.level),(4,1))

    def test_bomb_timeout(self):
        w=self.empty()
        w.step(1/60,bomb=True)
        run(w,1.4)
        self.assertIsNone(w.bomb)
        self.assertTrue(w.blasts)

    def test_bark_bomb(self):
        world = self.empty()
        for x in (-20, 0, 20):
            world.things.append(Thing("mine", x, 22, 130, hp=2, radius=5.5))
        world.step(1 / 60, bomb=True)
        run(world, 1.2)
        self.assertEqual((world.kills, world.bombs), (3, 2))

    def test_ignored_wingman_goes_home(self):
        world = self.empty()
        world.spawn("chase", {"who": "baxter"}, [])
        events = run(world, 10)
        self.assertIn(("lost", "baxter"), events)
        self.assertFalse(world.wingmen["baxter"])

    def test_three_ships_then_over(self):
        world = self.empty()
        for _ in range(3):
            world.safe = 0
            world.hurt(FULL, [])
        self.assertEqual(world.state, "over")

    def test_delivery_repairs_and_escalates(self):
        w=World(stage=1)
        w.pending=[]
        w.spawn_boss([])
        for n in range(1,4):
            fight=w.encounter
            self.assertEqual(w.boss_round,n)
            self.assertAlmostEqual(w.boss_health(),(4-n)/3)
            fight.fire=0
            fight.tick(.01,[])
            self.assertEqual(len(w.foe_shots),1+2*n)
            for light in list(fight.parts):
                w.strike(light,light.hp,[])
            core=fight.parts[-1]
            self.assertEqual(core.role,"core")
            w.strike(core,core.hp,[])
            self.assertAlmostEqual(w.boss_health(),(3-n)/3)
            if n<3:
                self.assertEqual(w.state,"fly")
                self.assertFalse(w.foe_shots)
                run(w,1.2)
                self.assertGreater(w.boss.z-w.z,330)
                run(w,1.25)
        self.assertEqual(w.state,"won")

    def test_treat_sliders(self):
        world = World(stage=5)
        world.spawn_boss([])
        for wave in range(1,4):
            self.assertEqual(world.boss_round,wave)
            for t in world.encounter.parts:
                world.strike(t,12,[])
                self.assertFalse(world.strike(t,100,[]))
                world.encounter.tick(.5,[])
                self.assertEqual(t.role,"treat")
                world.strike(t,16,[])
            if wave<3:
                self.assertTrue(world.retreat)
                run(world,2.5)
        self.assertEqual(world.state,"won")

    def test_shuffle_rounds(self):
        world = World(stage=4)
        world.spawn_boss([])
        fight = world.encounter
        for stage in range(3):
            self.assertEqual(len(fight.parts),3 if stage==0 else 5)
            original=fight.secret
            self.assertFalse(world.strike(fight.secret,10,[]))
            for i in range(90):
                fight.tick(.1,[])
            self.assertEqual(fight.phase,"choose")
            self.assertEqual(original is fight.secret,stage!=2)
            self.assertEqual(len(set(t.y for t in fight.parts)),1 if stage==0 else 2)
            wrong = next(t for t in fight.parts if t!=fight.secret)
            health = world.boss_health()
            before=len(world.foe_shots)
            world.strike(wrong,12,[])
            self.assertEqual(len(world.foe_shots)>before,stage>0)
            self.assertEqual(world.boss_health(),health)
            world.strike(fight.secret,12,[])
            self.assertEqual(fight.phase,"orb")
            world.strike(fight.secret,12,[])
        self.assertEqual(fight.phase,"tennis")
        self.assertGreater(world.boss_health(),0)
        fight.tick(1,[])
        world.strike(fight.secret,20,[])
        self.assertEqual(world.boss_health(),0)
        self.assertEqual(world.state,"won")

    def test_vacuum_resupply_after_missed_window(self):
        w=World(stage=2,pilots=("lucy","ollie"))
        w.pending=[]
        w.spawn_boss([])
        e=w.encounter
        partner=w.players[1]
        w.bombs=partner.bombs=0
        for p in w.players:p.safe=100
        run(w,6)
        self.assertTrue(e.pull)
        run(w,4.6)
        self.assertFalse(e.pull)
        self.assertEqual(w.boss_health(),1)
        junk=e.parts[0]
        w.strike(junk,1,[],partner)
        self.assertEqual((w.bombs,partner.bombs),(0,1))
        run(w,4.5)
        self.assertTrue(e.pull)
        partner.use_bomb([])
        run(w,.9)
        self.assertTrue(w.retreat)
        self.assertAlmostEqual(w.boss_health(),2/3)

    def test_vacuum_bombs_only_during_inhale(self):
        w=World(stage=2)
        w.pending=[]
        w.spawn_boss([])
        w.use_bomb([])
        run(w,2)
        self.assertEqual(w.boss_health(),1)
        self.assertFalse(w.retreat)
        self.assertIsNone(w.bomb)

    def test_collar_roll_is_per_pilot(self):
        w=World(stage=6,pilots=("lucy","baxter"))
        w.z=w.boss_at
        w.pending=[]
        w.step(1/60)
        e=w.encounter
        e.gates=[(w.z,w.x,w.y,0)]
        e.course([])
        self.assertTrue(w.rolling())
        self.assertFalse(w.players[1].rolling())
        self.assertGreater(e.burst,0)
        run(w,1)
        self.assertFalse(w.rolling())

    def test_portal_wind_breaks_on_miss(self):
        import undertow
        w=World(stage=2)
        w.pending=[]
        w.rift.phase="chain"
        z,w.x,w.y=undertow.PORTALS[0]
        w.z=z-1
        w.step(1/60)
        self.assertEqual(w.speed,160)
        run(w,1.5)
        self.assertTrue(w.boosting)
        self.assertEqual(w.boost,1)
        w.z=undertow.PORTALS[1][0]-1
        w.step(1/60)
        self.assertEqual(w.rift.phase,"miss")
        self.assertFalse(w.boosting)
        run(w,1.5)
        self.assertAlmostEqual(w.speed,90,delta=.1)

    def test_full_speed_ring_course(self):
        import crumb,undertow
        for fps in (30,60):
            w=World(stage=2)
            w.z=crumb.END-1
            w.pending=[]
            for _ in range(20*fps):
                _,x,y=undertow.PORTALS[w.rift.count]
                w.step(1/fps,steer=max(-1,min(1,(x-w.x)/9)),
                       climb=max(-1,min(1,(y-w.y)/8)))
                if w.rift.phase in ("miss","jump"):break
            self.assertEqual(w.rift.phase,"jump")
            self.assertAlmostEqual(w.speed,280)

    def test_portal_link_and_rescue(self):
        import crumb,undertow
        w=World(stage=2,pilots=("lucy","baxter"))
        w.z=crumb.END-1
        w.pending=[q for q in w.pending if q[0]>w.z]
        w.step(1/60)
        r=w.rift
        for i,(z,x,y) in enumerate(undertow.PORTALS):
            w.z=z-1
            p=w.players[i%2]
            p.x,p.y=x,y
            w.step(1/60)
            self.assertEqual(r.count,i+1)
            self.assertAlmostEqual(w.speed,(160,170,184,202,224,250,280)[i])
            self.assertTrue(all(q.boosting and q.speed==w.speed for q in w.players))
        self.assertEqual(r.phase,"jump")
        self.assertFalse(w.pending)
        run(w,3)
        self.assertTrue(all(q.boosting for q in w.players))
        run(w,.4)
        self.assertEqual(r.phase,"drift")
        self.assertFalse(any(q.boosting for q in w.players))
        w.z=r.origin+undertow.DRIFT[-1][0]+341
        w.step(1/60)
        self.assertEqual(r.phase,"fight")
        self.assertFalse(w.strike(r.eyes[0],4,[]))
        events=[]
        for j in range(6):
            r.clock=1.8+j*3
            r.pose(w)
            self.assertTrue(w.strike(r.eyes[j%2],100,events))
            self.assertEqual(r.hp,r.armor*(5-j))
        self.assertEqual(events.count(("rescue_bogey",None)),1)
        self.assertEqual(events.count(("won",None)),1)
        self.assertEqual(w.state,"won")
        self.assertFalse(w.boss)
        self.assertFalse(w.pending)

    def test_undertow_replay_shield(self):
        import finale,math
        w=World(stage=2)
        r=w.rift
        r.thing=Thing
        r.rock_shield=True
        events=[]
        r.begin(w,"fight",events)
        self.assertEqual(r.hull.role,"shield")
        for j in range(6):
            eye=r.eyes[j%2]
            r.clock=2.05+j*3
            r.pose(w)
            self.assertLess(math.hypot(eye.x-r.hull.x,eye.y-r.hull.y),r.hull.radius)
            self.assertTrue(w.strike(r.hull,100,events))
            self.assertEqual(r.hp,r.armor*(6-j))
            r.clock+=1.3
            r.pose(w)
            self.assertGreater(math.hypot(eye.x-r.hull.x,eye.y-r.hull.y),r.hull.radius+eye.radius)
            self.assertTrue(w.strike(eye,100,events))
        self.assertEqual(w.state,"won")
        self.assertFalse(finale.triggered(w,events))
        self.assertNotIn(("rescue_bogey",None),events)
        self.assertEqual(events.count(("won",None)),1)

    def test_rift_miss_and_captive_fire(self):
        import crumb,undertow
        w=World(stage=2)
        w.z=crumb.END-1
        w.pending=[q for q in w.pending if q[0]>w.z]
        w.step(1/60)
        w.z=undertow.PORTALS[0][0]-1
        w.step(1/60)
        self.assertEqual(w.rift.phase,"miss")
        self.assertAlmostEqual(w.boss_at-w.z,4900,delta=500)
        self.assertGreater(w.pending[0][0],w.z)
        events=[]
        w.rift.begin(w,"fight",events)
        for _ in range(3):
            w.rift.grace=0
            w.strike(w.rift.hull,2,events)
            w.strike(w.rift.hull,2,events)
        r=w.rift
        self.assertEqual(r.phase,"fight")
        self.assertEqual(r.hp,r.total)
        self.assertEqual(w.boss_health(),1)
        self.assertFalse(r.hull.radius)
        for j in range(6):
            r.clock=1.8+j*3
            r.pose(w)
            self.assertTrue(w.strike(r.eyes[j%2],100,events))
        self.assertEqual(r.hp,0)
        self.assertEqual(r.phase,"escape")
        self.assertFalse(w.rift.saved)
        self.assertEqual(w.state,"won")
        self.assertNotIn(("rescue_bogey",None),events)

    def test_crumb_timing_and_tunnel(self):
        import crumb
        sweep=next(r for r in crumb.ROWS if r[1]=="sweep")
        x,y=sweep[2:4]
        self.assertFalse(crumb.contact(sweep,0,x,y,sweep[0]))
        self.assertTrue(any(crumb.contact(sweep,t,x,y,sweep[0]) for t in (3,4,5)))
        bore=next(r for r in crumb.ROWS if r[1]=="bore")
        z,_,x,y,_=bore
        w=World(stage=2,pilots=("lucy","ollie"))
        w.z=z
        w.x,w.y=x,y
        w.players[1].x,w.players[1].y=x+29,y
        crumb.fly(w,z-1,[])
        self.assertEqual(w.health,FULL)
        self.assertLess(w.players[1].health,FULL)
        self.assertTrue(crumb.blocked(w,x+29,y,z))
        self.assertFalse(crumb.blocked(w,x,y,z))

    def test_crumb_space_and_patrols(self):
        import crumb
        w=World(stage=2)
        patrols=[q for q in w.pending if q[2].get("patrol")]
        self.assertEqual(len(patrols),3*len(crumb.PATROLS))
        w.z=crumb.START+400
        for _ in range(120):w.fly(1/60,[],steer=1,climb=-1)
        self.assertEqual((w.x,w.y),(96,-17))
        w.fire([])
        w.move_shots(1/60,[])
        self.assertTrue(w.shots)
        w.z=crumb.END+120
        w.fly(1/60,[])
        self.assertEqual((w.x,w.y),(60,5))
        for row in crumb.ROWS:
            if row[1]!="sweep":continue
            path=[crumb.crossing(row,t) for t in range(10)]
            self.assertTrue(path==sorted(path) or path==sorted(path,reverse=True))
            self.assertEqual(path[4],0)

    def test_crumb_flight(self):
        import crumb
        w=World(stage=2)
        w.pending=[]
        w.z=crumb.START
        w.time=0
        while w.z<crumb.END and w.state=="fly":
            w.step(1/60,**weave(w))
        self.assertGreaterEqual(w.z,crumb.END)
        self.assertEqual(w.lives,3)
        self.assertGreaterEqual(w.score,350*sum(row[1]=="bore" for row in crumb.ROWS))

    def test_tundra_freeze_and_roll(self):
        import tundra
        w=World(stage=1,pilots=("lucy","ollie"))
        p,q=w.players
        for pilot in (p,q):
            pilot.z=tundra.START+1300
            for _ in range(740):tundra.weather(pilot,1/60,0,[])
            self.assertEqual(pilot.ice,1)
            self.assertLess(pilot.health,FULL)
        self.assertLess(p.throttle(.016),70)
        p.fly(.016,[],roll=-1)
        self.assertEqual(p.ice,0)
        self.assertGreater(p.shatter,0)
        self.assertEqual(q.ice,1)
        q.z=tundra.END
        q.fly(.016,[])
        self.assertEqual(q.ice,0)
        self.assertEqual(q.throttle(.016),90)

    def test_tundra_course(self):
        import tundra
        for g in tundra.COURSE:
            self.assertFalse(tundra.blocked(g,*g[2:],3))
        for fps in (30,60):
            w=World(stage=1)
            w.z=tundra.START-350
            w.pending=[q for q in w.pending if q[0]>w.z]
            for _ in range(115*fps):
                w.step(1/fps,**glacier(w))
                if w.encounter:break
            self.assertTrue(w.encounter)
            self.assertEqual(w.lives,3)
            self.assertGreater(w.kills,0)
            self.assertEqual(w.ice,0)
            self.assertAlmostEqual(w.speed,90,places=2)

    def test_caldera_fire_lane(self):
        import caldera as c
        for weapon in ("none","laser","bomb"):
            w=World(stage=3,pilots=("lucy","ollie"))
            w.pending=[]
            w.aim_assist=False
            rock=w.rockfalls[5390,0]
            w.z=rock.z-145
            for p in w.players:
                p.x,p.y=rock.x,30
            for frame in range(80):
                w.step(1/60,fire=weapon=="laser",bomb=weapon=="bomb" and frame==0)
                if w.z>=rock.z:break
            self.assertTrue(rock.dead)
            self.assertEqual([p.health for p in w.players],[FULL-15 if weapon=="none" else FULL]*2)
            self.assertEqual(w.score,0 if weapon=="none" else 150)
            self.assertEqual(w.kills,0)

    def test_caldera_edges_and_rockfall(self):
        import caldera as c
        for start,_,_ in c.FORKS:
            for edge,sign in ((start,1),(start+c.SPAN,-1)):
                for index,side in enumerate((-1,1)):
                    self.assertAlmostEqual(c.bounds(edge-sign*.001)[index],
                                           c.bounds(edge+sign*.001,side)[index],places=3)
        drop=c.ROCKS[0]
        at,side,_,_=drop
        for clearance in (0,16):
            w=World(stage=3)
            w.channel=side
            w.z=at+1
            w.x,w.y=c.boulder(drop,at)
            w.y+=clearance
            c.fly(w,at-1,[])
            self.assertEqual(w.health,FULL if clearance else FULL-13)

    def test_caldera_split_and_rejoin(self):
        import caldera as c
        w=World(stage=3,pilots=("lucy","ollie"))
        w.z=4500
        w.pending=[q for q in w.pending if q[0]>=4500]
        choices=set()
        lines=[]
        peak=0
        for _ in range(6400):
            events=w.step(1/60,**magma(w,w),second=magma(w,w.players[1],False))
            lines.extend(v for k,v in events if k=="route_radio")
            peak=max(peak,w.speed)
            f=c.fork(w.z)
            if f:
                self.assertEqual((w.channel,w.players[1].channel),(f[1],-f[1]))
                choices.add(f[0])
            if w.encounter:break
        self.assertEqual(lines,[(who,line) for _,who,line in c.COMMS])
        self.assertAlmostEqual(peak,180)
        self.assertAlmostEqual(w.speed,90)
        self.assertEqual(len(choices),len(c.FORKS))
        self.assertTrue(w.encounter)
        self.assertTrue(all(p.lives==3 for p in w.players))

    def test_hydrant_tracks_then_rotates(self):
        w=World(stage=3,pilots=("lucy","ollie"))
        w.pending=[]
        w.spawn_boss([])
        e=w.encounter
        for t in list(e.parts):w.strike(t,t.hp,[])
        run(w,1.25)
        self.assertEqual(e.phase,"charge")
        point=e.aim
        w.x=32
        w.players[1].x=-55
        run(w,.2)
        self.assertTrue(point[0]<e.aim[0]<w.x)
        run(w,2.1)
        self.assertEqual(e.phase,"jet")
        self.assertLess(w.health,FULL)
        self.assertEqual(w.players[1].health,FULL)
        w.x=-30
        run(w,.25)
        self.assertTrue(w.x<e.aim[0]<32)
        run(w,1.4)
        guns=[t for t in e.parts if not t.dead]
        self.assertEqual([t.role for t in guns],["gun","gun"])
        self.assertNotEqual(guns[0].y,guns[1].y)
        w.strike(guns[0],guns[0].hp,[])
        self.assertFalse(w.retreat)
        w.strike(guns[1],guns[1].hp,[])
        self.assertTrue(w.retreat)
        self.assertAlmostEqual(w.boss_health(),2/3)

    def test_temple_isolated_rooms(self):
        import temple,ordnance
        w=World(stage=4,pilots=("lucy","baxter"))
        m=w.mission
        m.enter(2)
        a,b=w.players
        for p,i in zip(w.players,m.crystals):p.x,p.y=temple.door(i)
        w.z=m.gate-1
        w.step(1/60)
        w.z=m.gate+temple.HOLD-1
        w.step(1/60)
        self.assertTrue(m.holding)
        self.assertTrue(m.separate())
        at=w.z
        a.x,a.y=-35,20
        a.fire([])
        for _ in range(20):w.step(1/60)
        self.assertEqual(w.z,at)
        relays=[t for t in w.things if t.relic=="relay" and t.x==-35]
        self.assertEqual([t.hp for t in relays],[2,3])
        bomb=ordnance.Bomb(b,None)
        self.assertTrue(all(t.passage==b.passage for t in bomb.targets(w)))
        a.safe=0
        a.hurt(200,[])
        self.assertEqual(a.passage,m.crystals[0])
        self.assertTrue(m.holding)
        a.lives=0
        for t in w.things:
            if t.passage==b.passage and t.relic in ("relay","core"):w.strike(t,99,[])
        w.step(1/60)
        self.assertFalse(m.holding)
        self.assertEqual(m.broken,{b.passage})

    def test_temple_passages(self):
        import temple,boneyard
        from rules import World
        for i in range(len(temple.LAYOUTS)):
            w=World(stage=4,pilots=("lucy","baxter"))
            m=w.mission
            m.seed=i
            m.enter(2)
            for pair in (sorted(set(range(6))-set(m.crystals))[:2],m.crystals[:2],m.crystals[2:]*2):
                for pilot,room in zip(w.players,pair):pilot.x,pilot.y=temple.door(room)
                w.z=m.gate-1
                w.step(1/60)
                w.z=m.gate+temple.HOLD-1
                w.step(1/60)
                cores=[t for t in w.things if getattr(t,"relic",None)=="core"]
                self.assertEqual(len(cores),len(set(pair)&set(m.crystals)))
                for t in cores:
                    w.strike(t,99,[])
                    self.assertFalse(t.dead)
                    for q in w.things:
                        if getattr(q,"relic",None)=="relay" and q.passage==t.passage:w.strike(q,3,[])
                    w.strike(t,10,[])
                if len(m.broken)==3:
                    w.step(.9)
                    self.assertTrue(m.escape)
                    break
                self.assertFalse(m.escape)
                w.z=m.gate+temple.LAP-626
                w.step(1/60)
            self.assertEqual(m.broken,set(m.crystals))
            for n in (1,2,3):
                events=[]
                m.save(n,events)
                restored=World(stage=4,pilots=("lucy","baxter"))
                boneyard.restore(restored,events[0][1])
                self.assertEqual(restored.mission.seed,i)
                self.assertEqual(restored.mission.tried,m.tried)
                self.assertEqual(restored.mission.section,n)
                self.assertEqual(bool(restored.encounter),n==3)

    def test_station_gates(self):
        import biscuit
        for stop,kind in biscuit.STOPS:
            w=World(stage=5)
            m=w.mission
            m.enter(sum(stop>=at for at in biscuit.START)-1)
            w.z=stop
            m.pass_gates(stop-1,[])
            self.assertEqual(m.holding,kind)
            targets=[q for q in w.things if getattr(q,"device",None)==kind]
            for q in targets:
                self.assertEqual(m.holding,kind)
                w.strike(q,20,[])
                m.tick(.01,[])
            self.assertIsNone(m.holding)

    def test_patrol_overload(self):
        w=World(stage=5)
        w.z=1400
        w.mission.queue=[row for row in w.mission.queue if row[0]>w.z]
        w.mission.pass_gates(w.z-1,[])
        guard=next(t for t in w.things if getattr(t,"device",None)=="warden")
        sentry=next(t for t in w.things if getattr(t,"device",None)=="sentry")
        w.x,w.y=guard.x,guard.y
        w.level=4
        for overloaded in (False,True):
            if overloaded:
                for snack in [t for t in w.things if t.kind=="biscuit"]:
                    w.mission.snack(w,snack,[])
                self.assertEqual(w.sugar,8)
            shot=w.laser_path(0,None)
            shot.z=guard.z-1
            w.shots=[shot]
            w.sugar=0  # The effect belongs to the shot even after expiry.
            w.move_shots(.01,[])
            self.assertEqual(guard.dead,overloaded)
            self.assertEqual(sentry.stun>0,overloaded)

    def test_station_lab(self):
        w=World(stage=5)
        m=w.mission
        m.enter(2)
        w.z=10600
        m.pass_gates(w.z-1,[])
        key=next(t for t in w.things if getattr(t,"device",None)=="key")
        w.strike(key,5,[])
        self.assertTrue(m.lab)
        w.z=11500
        m.pass_gates(w.z-1,[])
        m.snack(w,next(t for t in w.things if t.kind=="ultimate"),[])
        self.assertEqual(w.sugar,16)
        m.tick(17,[])
        self.assertEqual(w.sugar,0)

    def test_new_dreams(self):
        import crumb
        for stage in range(1,6):
            for pilots in (("lucy",), ("penguin","ollie")):
                w = World(stage=stage,pilots=pilots)
                for _ in range(40000 if stage in (4,5) else 18000 if stage in (1,2,3) else 12000):
                    cmd=magma(w,w) if stage==3 and w.z>4700 else ace(w)
                    if stage==1 and w.z>9250:cmd=glacier(w)
                    if stage==2 and 5100<w.z<crumb.END:cmd=weave(w)
                    if stage==4:cmd=temple_pilot(w)
                    if w.encounter:
                        part=next((t for t in w.encounter.parts if t.radius and not t.dead),None)
                        cmd={}
                        if part:
                            cmd=dict(steer=max(-1,min(1,(part.x-w.x)/10)),
                                     climb=max(-1,min(1,(part.y-w.y)/10)),fire=True)
                        if stage==2 and w.encounter.pull:
                            cmd=dict(bomb=not w.bomb and not w.retreat)
                        if stage==3 and w.encounter.phase=="guns" and part:
                            # Lead the moving gun by roughly a quarter radian.
                            import math
                            angle=w.encounter.spin+.25*(-1 if w.boss_round==2 else 1)
                            cmd=dict(steer=max(-1,min(1,(part.dx*math.cos(angle)-w.x)/10)),
                                     climb=max(-1,min(1,(30-part.dx*math.sin(angle)-w.y)/10)),fire=True)
                        if stage==3 and w.encounter.phase=="charge":
                            cmd=dict(steer=-1 if w.encounter.aim[0]>=0 else 1)
                    other=glacier(w.players[-1]) if stage==1 and w.z>9250 and not w.encounter else cmd
                    w.step(1/60,**cmd,second=other)
                    if w.state!="fly":
                        break
                self.assertEqual(w.state,"won",(stage,pilots))

    def test_mission_can_be_won(self):
        world = World()
        run(world, 420, ace)
        self.assertEqual(world.state, "won", f"z={world.z:.0f} lives={world.lives} boss={world.boss_health():.2f}")


if __name__ == "__main__":
    unittest.main()
