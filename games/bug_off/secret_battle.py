"""Short, self-contained combat sequences. Leave surface coordinates and projectiles untouched."""
import math
from dataclasses import dataclass
from anomalies import scan

LIGHTS = ((222,230),(480,364),(738,230))
WALLS = ((255,70,30,298),(446,228,30,252),(658,70,30,298))
CREW = ((146,190),(814,190))
LOCKERS = ((117,151),(551,389),(837,146))
POD = (480,320)


@dataclass
class Unit:
    x:float
    y:float
    hp:float
    r:int
    role:str
    index:int
    cool:float
    growth:int=0
    flash:float=0
    limit:float=0

    @property
    def pos(self):
        return self.x,self.y


def blocked(x,y):
    return any(u-11<x<u+w+11 and v-11<y<v+h+11 for u,v,w,h in WALLS)


class Battle:
    stage = "secret"

    def __init__(self,director):
        self.director = director
        self.g,self.key = g,k = director.g,director.key
        self.t = self.active = self.end = self.wave = 0.
        self.crew = g.alive_players()
        self.pos = {p.i:(480+(i-(len(self.crew)-1)/2)*90,415) for i,p in enumerate(self.crew)}
        self.gate_cd = {p.i:0 for p in self.crew}
        self.shots,self.orbs,self.mobs,self.zones = [],[],[],[]
        self.fixed,self.boarded = set(),set()
        self.locks = CREW if k=="train" else LOCKERS if k=="derelict" else ()
        self.integrity = 100
        self.power = (1+.38*(len(self.crew)-1))*(1+.16*g.discoveries.get("wins."+k,0))
        self.serial = 0
        self.next = 2.
        self.won = False
        self.bursts=[]
        self.intro = 2.35
        if k=="derelict":self.pos = {p.i:(115+42*p.i,420) for p in self.crew}
        if k=="bridge":
            for x in (263,697):self.add(x,176,245,49,"claw")
        elif k in ("doubles","scientists","specimen"):
            for i in range(len(self.crew) if k=="doubles" else 1):
                self.add(480+110*i,148,290 if k=="doubles" else 412,25,"copy")
        elif k in ("drill","satellite","rover","eclipse","derelict"):
            self.spawn()
        else:
            self.add(480,164,480 if k!="blackout" else 280,52,"boss")
        for p in self.crew:p.charge=None
        # A friendly castaway is scanned on arrival, before its rescue.
        scan(g,k)
        g.sfx("alarm",.85)

    def add(self,x,y,hp,r,role):
        self.serial += 1
        m = Unit(x,y,round(hp*self.power),r,role,self.serial,1+self.serial%4*.52)
        m.limit = m.hp
        self.mobs.append(m)
        return m

    def spawn(self):
        k = self.key
        self.wave += 1
        for i,x in enumerate((138,363,598,824)):
            role = "guard" if k=="drill" and i in (0,3) else "raider"
            if k=="derelict":x = (145,365,544,808)[i]
            self.add(x,105+(i%2)*51,62 if k=="rover" else 34,18,role)

    def exposed(self,m):
        k = self.key
        if k=="blackout":return any(math.dist(m.pos,pt)<105 for pt in LIGHTS)
        if k=="silent":return self.active%4.6<3.35
        if k=="train":return len(self.fixed)==2
        if k=="drill" and m.role!="guard":return not any(q.role=="guard" for q in self.mobs)
        return True

    def move(self,p,inp,dt):
        g,k = self.g,self.key
        x,y = self.pos[p.i]
        p.cool=max(0,p.cool-dt)
        p.inv=max(0,p.inv-dt)
        p.flash=max(0,p.flash-dt)
        if p.cpu:
            enemies = [m for m in self.mobs if self.exposed(m)] or self.mobs
            if enemies:
                q = min(enemies,key=lambda m:math.dist(m.pos,(x,y)))
                inp = dict(mx=math.cos(self.active*1.7),my=(359-y)/60,fx=q.x-x,fy=q.y-y)
            if k=="rover" and p.i not in self.boarded:
                inp = dict(mx=480-x,my=330-y,actp=True)
        if inp.get("wpnp"):g.cycle(p)
        dx,dy = inp.get("mx",0),inp.get("my",0)
        speed = (134 if p.i in self.boarded else 195)*(1+.08*p.n("speed"))
        if k=="portal" and self.active%7>4:speed*=1.45
        step = speed*dt/max(1,math.hypot(dx,dy))
        a,b = max(44,min(916,x+step*dx)),max(96,min(467,y+step*dy))
        if k=="bridge":b=max(221,b)
        if k!="derelict" or not blocked(a,y):x=a
        if k!="derelict" or not blocked(x,b):y=b
        if k=="portal" and self.active>=self.gate_cd[p.i]:
            for gate in (230,730):
                if math.dist((x,y),(gate,160))<42:
                    x,y=960-gate,252
                    self.gate_cd[p.i]=self.active+1
                    p.inv=max(.6,p.inv)
                    g.sfx("hatch",.8)
                    break
        self.pos[p.i] = x,y
        if inp.get("actp"):
            for i,pt in enumerate(self.locks):
                if i not in self.fixed and math.dist(pt,(x,y))<59:
                    self.fixed.add(i)
                    g.sfx("hatch",.8)
            if k=="rover" and math.dist((x,y),(480,330))<81:
                self.boarded.add(p.i)
                g.sfx("hatch",.8)
        fx,fy = inp.get("fx",0),inp.get("fy",0)
        length = math.hypot(fx,fy)
        if not length:return
        p.face = fx/length,fy/length
        if p.cool:return
        if p.i in self.boarded:
            from game import Bullet
            self.shots.append(Bullet(x,y,810*p.face[0],810*p.face[1],74,1.3,pi=p.i,r=9,col=(119,249,255)))
            p.cool=.23
            g.sfx("sh_rocket",.55)
        else:g.shoot(p,origin=(x,y),shots=self.shots)

    def hazards(self,dt):
        k,t = self.key,self.active
        if t>=self.next:
            self.next=t+2.5
            if k=="eggs":
                for x in (58,900):self.add(x,168,12,11,"food")
            if k=="terra":
                for p in self.crew:
                    if p.alive and len(self.mobs)<12:self.add(*self.pos[p.i],20,8,"thorn")
            if k in ("portal","silent"):
                m=self.mobs[0]
                m.x=230 if m.x>=480 else 730
                m.y=150+70*math.sin(t)
            if k in ("bridge","silent","bones","portal"):
                for p in self.crew:
                    if p.alive:self.zones.append((*self.pos[p.i],t))
        for x,y,born in self.zones[:]:
            age=t-born
            if age>1.85:
                self.zones.remove((x,y,born))
            elif age>1.1:
                for p in self.crew:
                    if p.alive and math.dist((x,y),self.pos[p.i])<52:
                        self.g.hurt_player(p,13,boss_attack=True)
                        if k=="bridge":self.pos[p.i]=(480,425)

    def enemy(self,m,dt,living):
        k,t=self.key,self.active
        m.flash=max(0,m.flash-dt)
        p=min(living,key=lambda p:math.dist(m.pos,self.pos[p.i]))
        tx,ty=self.pos[p.i]
        aim=math.atan2(ty-m.y,tx-m.x)
        if m.role=="copy":
            p=self.crew[(m.index-1)%len(self.crew)]
            x,y=self.pos[p.i]
            m.x,m.y=960-x,95+(470-y)*.42
            if k=="specimen":
                m.hp=min(m.limit,m.hp+dt*2*p.n("regen"))
        elif m.role=="claw":
            m.y=176+36*math.sin(t*2+m.index)
        elif m.role=="thorn":
            m.r=min(40,m.r+dt*8)
            if m.r<18:return
        elif m.role=="food":
            boss=self.mobs[0]
            if boss.role!="boss":return
            a=math.atan2(boss.y-m.y,boss.x-m.x)
            m.x+=dt*95*math.cos(a)
            m.y+=dt*95*math.sin(a)
            if math.dist(m.pos,boss.pos)<boss.r:
                self.mobs.remove(m)
                boss.r=min(94,boss.r+8)
                boss.limit+=18
                boss.hp+=18
            return
        elif k in ("satellite","drill") and m.role=="raider":
            angle=math.atan2(POD[1]-m.y,POD[0]-m.x)
            if math.dist(m.pos,POD)<38:self.integrity-=dt*5
            else:
                m.x+=dt*36*math.cos(angle)
                m.y+=dt*36*math.sin(angle)
        elif k=="blackout":
            # Hold enough separation for the player to aim when cornered.
            distance=math.dist(m.pos,(tx,ty))
            step=min(98*dt,distance-67)
            m.x=max(50,min(910,m.x+step*math.cos(aim)))
            m.y=max(105,min(455,m.y+step*math.sin(aim)))
        elif k=="bones":m.hp=min(m.limit,m.hp+dt*7)
        elif k=="train":m.x=480+222*math.sin(t*.8)
        elif k in ("eclipse","rover","derelict"):
            m.y=174+62*math.sin(t*1.5+m.index)
            if k!="derelict":m.x+=dt*82*math.cos(t+m.index)
            m.x=max(62,min(900,m.x))
        if k=="silent" and not self.exposed(m):return
        if math.dist(m.pos,(tx,ty))<m.r+9:
            self.g.hurt_player(p,10,boss_attack=True)
        m.cool-=dt
        if m.cool>0 or m.role=="thorn":return
        spread,speed,cd=(1,168,1.75) if m.role in ("boss","claw") else (0,152,2.9)
        if m.role=="copy":
            from game import WEAPONS
            w=WEAPONS[p.weapon]
            spread,speed,cd=w["n"]//2,min(360,w["spd"]*.43),max(.52,w["cd"]*4)
        if k=="portal":spread=3
        if k=="blackout":spread,speed,cd=0,134,2.0
        if k=="bones":spread=2
        if m.role=="copy":
            cd/=1+.1*p.n("rate")
            if p.weapon=="rocket":spread=1
        m.cool=cd
        for j in range(-spread,spread+1):
            a=aim+j*.24
            self.orbs.append((m.x,m.y,speed*math.cos(a),speed*math.sin(a)))

    def projectiles(self,dt):
        g,k=self.g,self.key
        fresh=[]
        for x,y,vx,vy in self.orbs:
            x,y=x+vx*dt,y+vy*dt
            if not (22<x<938 and 65<y<490) or k=="derelict" and blocked(x,y):continue
            for p in self.crew:
                if p.alive and math.dist((x,y),self.pos[p.i])<18:
                    g.hurt_player(p,3 if p.i in self.boarded else 8,boss_attack=True)
                    break
            else:fresh.append((x,y,vx,vy))
        self.orbs=fresh
        for b in self.shots[:]:
            b.x+=b.vx*dt
            b.y+=b.vy*dt
            b.life-=dt
            if b.life<=0 or k=="derelict" and blocked(b.x,b.y):
                self.shots.remove(b)
                continue
            for m in self.mobs:
                if math.dist((b.x,b.y),m.pos)>m.r+b.r:continue
                self.shots.remove(b)
                if not self.exposed(m):break
                damage=b.dmg
                if k=="specimen":
                    damage*=.92**self.crew[0].n("armor")
                if k=="rover" and b.pi not in self.boarded:damage*=.20
                g.record_stat(b.pi,"dealt",min(damage,m.hp))
                m.hp-=damage
                m.flash=.08
                if m.hp<=0:
                    self.bursts.append((m.x,m.y,self.t,m.r))
                    self.mobs.remove(m)
                    g.sfx("boom",.65)
                    g.record_stat(b.pi,"kills")
                    g.players[b.pi].kills+=1
                    g.kills+=1
                    g.mission_kills+=1
                    if m.role not in ("food","thorn","claw") and k!="satellite":
                        key="kills."+k
                        g.discoveries[key]=g.discoveries.get(key,0)+1
                        g.save_world()
                    if m.role=="boss":self.mobs.clear()
                break

    def tick(self,dt,inputs):
        self.t+=dt
        self.bursts=[p for p in self.bursts if self.t-p[2]<.8]
        if self.end:
            if self.t>=self.end:self.director.resolve(self.won)
            return
        if self.t<self.intro:return
        self.active+=dt
        for key in self.g.salvage.timers:
            self.g.salvage.timers[key]=max(0,self.g.salvage.timers[key]-dt)
        living=[p for p in self.crew if p.alive]
        for p in living:
            self.move(p,(inputs[p.i] or {}) if p.i<len(inputs) else {},dt)
        self.hazards(dt)
        for m in self.mobs[:]:self.enemy(m,dt,living)
        self.projectiles(dt)
        if not any(p.alive and not p.cpu for p in self.crew) or self.integrity<=0:
            self.director.resolve(False)
            return
        if not self.mobs:
            if self.key in ("rover","drill","satellite","eclipse") and self.wave<3:
                self.spawn()
            elif len(self.fixed)==len(self.locks):
                self.won=True
                self.end=self.t+(3 if self.key=="satellite" else 1.4)
                self.g.sfx("success",1)
