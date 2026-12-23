"""Shared salvage, with a separate clock for each player's automatic gear."""
import math
import biosphere
import random
from weather import RADIUS

TIMED = {"blade": 45, "arc": 40, "repair": 30, "shield": 15, "decoy": 25,
         "orbital": 30, "cryo": 35, "drone": 45, "gravity": 30}
LABELS = {"life": "+1 TEAM REINFORCEMENT", "ammo": "INFINITE AMMO THIS PLANET",
          "warp": "WARP PACK - AUTO DODGE", "blade": "LASER SWORD",
          "arc": "ARC CANNON", "repair": "REPAIR NANITES",
          "shield": "BUBBLE SHIELD", "decoy": "DECOY BEACON", "orbital": "ORBITAL STRIKE",
          "cryo": "CRYO CANNON", "drone": "SENTRY DRONE", "gravity": "GRAVITY BOMB"}
SHORT = dict(blade="SWORD", arc="ARC", repair="HEAL", shield="SHIELD", decoy="DECOY",
             orbital="ORBIT", cryo="CRYO", drone="DRONE", gravity="GRAV")
BUGS = (*biosphere.COMMON,*biosphere.SPEC)
WARP_DELAY = 15


class Salvage:
    def __init__(self, players):
        self.warp = False
        self.ammo = False
        self.timers = dict.fromkeys(TIMED, 0)
        for p in players:
            p.warp_cd = 0
            p.blade_cd = 0
            p.arc_cd = 0
            p.arcs = []

    def scatter(self, g):
        self.ammo = False
        self.pods = []
        self.opened = []
        self.fields = []
        for p in g.players:
            p.decoy = None
            p.gear_cd = dict.fromkeys(("decoy","orbital","gravity","drone","cryo"), 0)
            p.drone_hit = None
            p.cryo_angle = 0
        rng = random.Random(g.seed ^ 0xB06)
        # One guaranteed backup, then draw without repeats until the bag empties.
        bag = []
        for i in range(2 + min(g.level, 10)//2):
            if not bag:
                bag = [k for k in LABELS if k != "life" and not (k == "warp" and self.warp)]
                rng.shuffle(bag)
            kind = bag.pop() if i else "life"
            for _ in range(600):
                x, y = rng.randrange(120,g.W-120), rng.randrange(120,g.H-120)
                if g.in_rock(x,y,50) or any(math.hypot(x-a,y-b)<r+65 for a,b,r in g.exclude):
                    continue
                if any(math.hypot(x-a,y-b)<480 for a,b,_ in self.pods):
                    continue
                if any(math.hypot(x-it["x"],y-it["y"])<90 for it in g.pickups):
                    continue
                self.pods.append((x,y,kind))
                break

    def collect(self, g):
        for pod in self.pods[:]:
            x,y,kind = pod
            if not any(p.alive and not p.hack and math.hypot(p.x-x,p.y-y)<32 for p in g.players):
                continue
            if kind == "life" and g.reinf >= 9:
                continue
            self.pods.remove(pod)
            if kind == "life":
                g.reinf += 1
            elif kind == "warp" and not self.warp:
                self.warp = True
            elif kind == "ammo" and not self.ammo:
                self.ammo = True
            else:
                if kind not in TIMED:
                    kind = "arc"
                self.timers[kind] += TIMED[kind]
            label = LABELS[kind]
            if kind in TIMED:
                label += " +%ds" % TIMED[kind]
            g.banner("SALVAGE  " + label)
            self.opened.append((x,y,kind,0.))
            g.sfx("hatch",.65)

    def tick(self, g, dt):
        # Keep the empty hull for this deployment. Advance once for both views.
        for i,(x,y,kind,age) in enumerate(self.opened):
            if age>=1.5:continue
            if age<.29<=age+dt:g.sfx("pickup",1)
            self.opened[i]=(x,y,kind,age+dt)
        self.update_fields(g, dt)
        for k in self.timers:
            self.timers[k] = max(0, self.timers[k]-dt)
        for p in g.players:
            p.warp_cd = max(0,p.warp_cd-dt)
            p.blade_cd = max(0,p.blade_cd-dt)
            p.arc_cd = max(0,p.arc_cd-dt)
            for key in p.gear_cd:
                p.gear_cd[key] = max(0,p.gear_cd[key]-dt)
            if not p.alive or not self.timers["decoy"]:
                p.decoy = None
            elif not p.gear_cd["decoy"]:
                p.decoy = (p.x,p.y)
                p.gear_cd["decoy"] = 6
            if p.alive:
                self.support(g,p)
            if p.alive and self.timers["repair"]:
                p.hp = min(p.mhp,p.hp+3*dt)

    def support(self, g, p):
        # Only search for targets when a device is ready to fire.
        ready = [k for k in ("drone","orbital","gravity") if self.timers[k] and not p.gear_cd[k] and not (k=="drone" and p.emp)]
        if not ready:
            return
        targets = [e for e in g.enemies if not e.dead and (not e.pack or e.pack.trig)
                   and math.hypot(e.x-p.x,e.y-p.y)<265]
        targets.sort(key=lambda e: (e.x-p.x)**2+(e.y-p.y)**2)
        for key in ready:
            while targets and targets[0].dead:
                targets.pop(0)
            if not targets:
                p.gear_cd[key] = .2
                continue
            e = targets[0]
            if key == "drone":
                p.gear_cd[key] = .38
                p.drone_hit = (e.x,e.y)
                g.dmg_enemy(e,18,p.i)
                g.snd("sh_blaster",p.x,p.y,.28)
            else:
                p.gear_cd[key] = 6 if key=="orbital" else 5
                self.fields.append([key,e.x,e.y,p.i,.72 if key=="orbital" else 1.25])

    def update_fields(self, g, dt):
        pending = []
        for field in self.fields:
            field[4] -= dt
            key,x,y,owner,left = field
            if left <= 0:
                g.explode(x,y,108 if key=="orbital" else 84,
                          155 if key=="orbital" else 110,True,pi=owner,safe=True)
                continue
            pending.append(field)
            if key=="gravity":
                for e in g.enemies:
                    if e.dead or e.kind not in BUGS:
                        continue
                    d = math.hypot(e.x-x,e.y-y)
                    if 0 < d < 155:
                        u = min(1,315*dt/d)
                        e.x,e.y = g.push_rocks(e.x+(x-e.x)*u,e.y+(y-e.y)*u,e.r)
                        if e.pack:
                            e.pack.trig = True
        self.fields = pending

    def evade(self, g, p):
        if p.emp:return False
        if not self.warp or p.warp_cd or p.hack or any(q.revive for q in g.players):
            return False
        if g.ex_state == "open" and math.dist((p.x,p.y),g.ex)<120:
            return False
        # Avoid rocks, fresh meteor strikes and enemies, even at map edges.
        safe = []
        for i in range(12):
            a = i*math.tau/12
            x,y = p.x+170*math.cos(a),p.y+170*math.sin(a)
            if not (24<x<g.W-24 and 24<y<g.H-24) or g.in_rock(x,y,18):
                continue
            if any(math.hypot(x-u,y-v)<RADIUS+15 for u,v,_ in g.weather.meteors):
                continue
            clearance = min((math.hypot(x-e.x,y-e.y)-e.r for e in g.enemies if not e.dead),default=300)
            if clearance>48:
                safe.append((clearance,x,y))
        if not safe:
            return False
        _,x,y = max(safe)
        for u,v in [(p.x,p.y),(x,y)]:
            for i in range(16):
                a = i*math.tau/16
                g.parts.append([u,v,100*math.cos(a),100*math.sin(a),.35,.35,(133,234,255),3])
        p.x,p.y,p.vx,p.vy = x,y,0,0
        p.inv,p.warp_cd = .85,WARP_DELAY
        g.popup("WARP!",x,y-28)
        g.sfx("respawn",.7)
        return True

    def fire(self, g, p):
        if self.timers["cryo"] and not p.gear_cd["cryo"]:
            p.gear_cd["cryo"] = 1.25
            p.cryo_angle = math.atan2(p.face[1],p.face[0])
            for e in g.enemies[:]:
                dx,dy = e.x-p.x,e.y-p.y
                d = math.hypot(dx,dy)
                if not e.dead and d<168+e.r and dx*p.face[0]+dy*p.face[1]>=.82*d:
                    if e.kind in BUGS:
                        e.frozen = 1.6
                    g.dmg_enemy(e,10,p.i)
        if self.timers["blade"] and not p.blade_cd:
            p.blade_cd = .42
            for e in g.enemies[:]:
                dx,dy = e.x-p.x,e.y-p.y
                dist = math.hypot(dx,dy)
                if dist < 76+e.r and dx*p.face[0]+dy*p.face[1] >= .25*dist:
                    g.dmg_enemy(e,48,p.i,kb=(dx,dy,120))
        if self.timers["arc"] and not p.arc_cd:
            targets = [e for e in g.enemies if not e.dead and math.hypot(e.x-p.x,e.y-p.y)<300]
            p.arcs = []
            x,y = p.x,p.y
            for reach in (172,115,115):
                if not targets:
                    break
                e = min(targets,key=lambda q: math.hypot(q.x-x,q.y-y))
                if math.hypot(e.x-x,e.y-y)>reach:
                    break
                targets.remove(e)
                x,y = e.x,e.y
                p.arcs.append((x,y))
                g.dmg_enemy(e,34,p.i)
            p.arc_cd = .65 if p.arcs else .12
