"""Buried guardian. Local positions and projectiles keep the surface intact."""
import math


class Guardian:
    def __init__(self,g):
        self.g = g
        self.max_hp = round(680*(1+.55*(g.n-1))*(1+.22*g.core_progress["wins"]))
        self.hp = self.max_hp

    def enter(self,o):
        if not self.g.core_progress.get("encountered"):
            self.g.core_progress["encountered"]=True
            self.g.save_world()
        self.t = self.flash = self.death = 0
        self.x,self.y = 480,172
        self.pos = {p.i:(480+(i-(len(o.crew)-1)/2)*88,405) for i,p in enumerate(o.crew)}
        self.shots,self.orbs,self.rifts = [],[],[]
        self.volley,self.quake = 2.4,3.8
        for p in o.crew:
            p.charge = None
        self.g.sfx("alarm",1)

    def leave(self,o):
        o.stage = "cave"
        o.clock = 0
        o.crew = [p for p in o.crew if p.alive]
        for p in o.crew:
            w = o.walkers[p.i]
            w.cell = w.target = o.sample
            w.fraction = 0
        if not self.hp:
            o.loaded = True
            o.collected_at = 0
            self.g.sfx("success",1)
        else:
            # Step into the adjacent tunnel to avoid instantly re-triggering.
            x,y = o.sample
            exit_cell = next(q for q in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)) if q in o.floor)
            for p in o.crew:
                w = o.walkers[p.i]
                w.cell = w.target = exit_cell

    def hit(self,pi,dmg):
        g = self.g
        g.record_stat(pi,"dealt",min(dmg,self.hp))
        self.hp = max(0,self.hp-dmg)
        self.flash = .07
        if self.hp:return
        g.kills += 1
        g.mission_kills += 1
        g.players[pi].kills += 1
        g.record_stat(pi,"kills")
        g.add_score(6500)
        g.core_progress["wins"] += 1
        g.core_progress["visits"] = 0
        g.save_world()
        g.sfx("boom",1)

    def tick(self,o,dt,inputs):
        g = self.g
        self.t += dt
        self.flash = max(0,self.flash-dt)
        if not self.hp:
            self.death += dt
            if self.death>=1.25:self.leave(o)
            return
        if self.t<1.45:return
        fast = self.hp<self.max_hp*.5
        self.x = 480+125*math.sin((self.t-1.45)*.58)
        self.y = 172+23*math.sin((self.t-1.45)*1.6)
        center = self.x,self.y
        for key in g.salvage.timers:
            g.salvage.timers[key] = max(0,g.salvage.timers[key]-dt)
        for p in o.crew:
            if not p.alive:continue
            p.cool = max(0,p.cool-dt)
            p.inv = max(0,p.inv-dt)
            p.flash = max(0,p.flash-dt)
            x,y = self.pos[p.i]
            inp = (inputs[p.i] or {}) if p.i<len(inputs) else {}
            if p.cpu:
                inp = dict(mx=math.cos(self.t*2),my=(364-y)/75,fx=self.x-x,fy=self.y-y)
            if inp.get("actp") and math.dist((x,y),(480,474))<56:
                self.leave(o)
                return
            if inp.get("wpnp"):g.cycle(p)
            dx,dy = inp.get("mx",0),inp.get("my",0)
            step = dt*186*(1+.08*p.n("speed"))/max(1,math.hypot(dx,dy))
            x = max(65,min(895,x+dx*step))
            y = max(94,min(475,y+dy*step))
            self.pos[p.i] = x,y
            fx,fy = inp.get("fx",0),inp.get("fy",0)
            aim = math.hypot(fx,fy)
            if aim:
                p.face = fx/aim,fy/aim
                if not p.cool:g.shoot(p,origin=(x,y),shots=self.shots)
            if math.dist((x,y),center)<69:
                g.hurt_player(p,16,boss_attack=True)
        living = [p for p in o.crew if p.alive]
        if living and self.t>=self.volley:
            target = self.pos[min(living,key=lambda p:math.dist(self.pos[p.i],center)).i]
            aim = math.atan2(target[1]-self.y,target[0]-self.x)
            count = 4 if fast else 2
            for i in range(-count,count+1):
                a = aim+i*.28
                self.orbs.append((self.x,self.y,186*math.cos(a),186*math.sin(a)))
            self.volley = self.t+(1.5 if fast else 2.05)
            g.sfx("sh_laser",.6)
        if self.t>=self.quake:
            self.rifts.extend((*self.pos[p.i],self.t) for p in living)
            self.quake = self.t+(2.55 if fast else 3.5)
            g.sfx("alarm",.4)
        fresh = []
        for x,y,vx,vy in self.orbs:
            x,y = x+vx*dt,y+vy*dt
            if not (40<x<920 and 60<y<505):continue
            for p in living:
                if math.dist((x,y),self.pos[p.i])<19:
                    g.hurt_player(p,9,boss_attack=True)
                    break
            else:fresh.append((x,y,vx,vy))
        self.orbs = fresh
        for x,y,start in self.rifts[:]:
            if self.t-start>=1:
                self.rifts.remove((x,y,start))
                g.sfx("boom",.6)
                for p in living:
                    if math.dist((x,y),self.pos[p.i])<60:
                        g.hurt_player(p,18,boss_attack=True)
        if not any(p.alive and not p.cpu for p in o.crew):
            # Surface rules handle reinforcements, revival and a squad wipe.
            o.stage = "sealed"
            g.dive = None
            g.banner("CORE LIFT  /  EMERGENCY RETURN",2)
            return
        for b in self.shots[:]:
            b.x += b.vx*dt
            b.y += b.vy*dt
            b.life -= dt
            if math.dist((b.x,b.y),center)<65:
                self.shots.remove(b)
                self.hit(b.pi,b.dmg)
                if not self.hp:return
            elif b.life<=0:self.shots.remove(b)
