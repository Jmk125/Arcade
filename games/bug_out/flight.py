"""Side-scrolling interception. Fighter hulls and powerups last one sortie."""
from math import sin,cos,pi,hypot,atan2
from types import SimpleNamespace as Obj
import pygame as pg
from functools import lru_cache
import orbit as o
import flight_art as fx
from orbit import WHITE,ICE,GOLD,INK,MUTED
from beasts import Rig,STEEL,RED,FIRE,LIME,BONE
from menagerie import jewel,VIOLET,PINK,TEAL
d=pg.draw

@lru_cache(2)
def gas(living):
    # A seamless dust lane, evaluated at quarter resolution only once.
    tile=pg.Surface((240,135),pg.SRCALPHA)
    for x in range(240):
        u=x*pi/120
        for y in range(135):
            wave=y+19*sin(2*u)+9*sin(y*.06+u*5)
            f=sin(wave*.1)+.52*sin(u*7+wave*.17)+.26*sin(u*18-y*.32)
            v=int(clamp(68+67*f,0,193))
            tile.set_at((x,y),(116 if living else 63,21+v//4,110 if living else 174,v))
    return pg.transform.scale(tile,(960,540))


def overlap(a,b):
    return (a.x-b.x)**2+(a.y-b.y)**2 < (a.r+b.r)**2

def clamp(x,lo,hi):
    return max(lo,min(hi,x))

class Flight:
    def __init__(self,a,sector,boss=None,ambush=False):
        self.a,self.rng=a,a.explore
        self.sector,self.boss=sector,boss
        self.t=self.wave=self.timer=self.attack=self.volley=0
        self.limit=32 if ambush else 64
        self.pilots=[Obj(x=128,y=270+(i-.5*(a.run.n-1))*124,i=i,r=12,hp=5,inv=2,cool=0,
                         trail=[],charge=0,buff=0,power=0,color=o.COLORS[p.suit]) for i,p in enumerate(a.run.players[:a.run.n])]
        self.foes,self.shots,self.hostile,self.loot,self.fx=[],[],[],[],[]
        self.parts=[]
        self.big=False
        self.end=0
        self.age=0
        self.points=0
        self.kills=0

    def burst(self,x,y,c):
        self.fx.append(Obj(x=x,y=y,c=c,t=.42))
        self.a.sfx("boom",.36)

    def score(self,i,value):
        self.points+=value
        self.a.run.players[i].score+=value
        self.a.g.add_score(value)

    def damage(self,p):
        if p.inv>0 or p.hp<=0:return
        p.hp-=1
        p.inv=1.6
        self.burst(p.x,p.y,p.color)
        if p.hp<=0:
            if self.a.run.lives>0:
                self.a.run.lives-=1
                p.x,p.y,p.hp,p.inv=98,270,5,3
                p.trail.clear()
            elif not any(v.hp>0 for v in self.pilots):
                self.end=-(self.t+1.7)

    def add(self,kind,x,y):
        r,hp,speed={"rock":(32,4,158),"fighter":(19,2,193),"scrap":(42,6,125),"larva":(21,3,157),
                    "ice":(16,1,241),"gate":(27,999,304)}[kind]
        self.foes.append(Obj(x=x,y=y,base=y,r=r,hp=hp,v=speed,kind=kind,age=0,cool=1.45))

    def spawn(self):
        self.wave+=1
        y=self.rng.randint(114,425)
        k=self.sector
        if k==4:
            gap=clamp(266+139*sin(self.wave*1.25),126,414)
            for v in range(32,540,54):
                if abs(v-gap)>112:self.add("gate",1000,v)
        elif k==2 or self.wave%3==0:
            for j in range(3):self.add("fighter",991+48*j,y+(j-1)*47)
        else:
            for j in range(3 if k==5 else 2):
                self.add(("rock","fighter","fighter","scrap","gate","ice","larva")[k],1007+86*j,self.rng.randint(78,465))
        if self.wave%4==0:self.drop(977,y)
        self.timer=(2.12 if k==4 else 1.55)*max(.76,1-self.a.run.stage*.012)

    def drop(self,x,y):
        self.loot.append(Obj(x=x,y=y,r=19,kind=self.rng.randrange(3)))

    def fire(self,x,y,ang,speed=184,r=6):
        self.hostile.append(Obj(x=x,y=y,r=r,vx=speed*cos(ang),vy=speed*sin(ang)))

    def pilot(self,p,inp,dt):
        # Record the nozzle before movement, then advect the entire wake together.
        nozzle=p.x+o.ENGINE_X*o.FLIGHT_SCALE
        if not p.trail or hypot(nozzle-p.trail[-1][0],p.y-p.trail[-1][1])>=3:
            p.trail.append((nozzle,p.y))
        p.trail=[(x-440*dt,y) for x,y in p.trail if x>p.x-108 and abs(y-p.y)<87]
        p.cool-=dt
        p.inv-=dt
        p.buff=max(0,p.buff-dt)
        dx,dy=inp["mx"],inp["my"]
        speed=312/max(1,hypot(dx,dy))
        p.x=clamp(p.x+dt*speed*dx,24,595 if self.big else 929)
        p.y=clamp(p.y+dt*speed*dy,68,482)
        def shot(v,r,dmg):
            self.shots.append(Obj(x=p.x+23,y=p.y,r=r,vx=611,vy=v,dmg=dmg,i=p.i))
        if inp["fire"]:
            p.charge=min(1,p.charge+dt*.88)
            if p.cool<=0:
                shot(0,5,2 if p.buff and p.power==1 else 1)
                if p.buff and p.power==0:
                    for sign in (-1,1):shot(sign*124,4,1)
                p.cool=.117
                self.a.sfx("sh_r",.29)
        else:
            if p.charge>=1:
                shot(0,18,11)
                self.a.sfx("sh_l")
            p.charge=0
        for v in self.loot[:]:
            if overlap(p,v):
                if v.kind==2:p.hp=min(5,p.hp+2)
                else:p.power,p.buff=v.kind,12
                self.loot.remove(v)
                self.a.sfx("pickup")
                self.score(p.i,100)

    def giant(self,dt):
        self.age+=dt
        b=self.boss
        if not self.big:
            self.big=True
            self.a.sfx("warning")
            scale=1+.6*(len(self.pilots)-1)
            self.parts=[Obj(x=1030,y=270,hp=hp*scale,maxhp=hp*scale,r=r)
                        for hp,r in ((82,50),(13,30),(13,30),(13,30),(13,30))]
            self.attack=1.7
        x=778+max(0,1.55-self.age)*204
        y=262+97*sin(self.age*(1.43 if b==2 else .72))
        if b==2:x-=93*sin(self.age*2)
        self.x,self.y=x,y
        for i,part in enumerate(self.parts):
            if not i:part.x,part.y=x,y
            elif b in (0,1,4):
                part.x=x+(-73 if i%2 else 60)
                part.y=y+(-1 if i<3 else 1)*(79 if i%2 else 103)
            else:
                q=self.age*(1.64 if b==2 else .89)+i*pi/2
                part.x,part.y=x+115*cos(q),y+114*sin(q)
        self.attack-=dt
        if self.attack>0:return
        self.volley+=1
        self.attack=(2.6,2.15,1.64,2.32,2.8)[b]
        targets=[p for p in self.pilots if p.hp>0]
        if not targets:return
        hero=targets[self.volley%len(targets)]
        aim=atan2(hero.y-y,hero.x-x)
        if b==0:
            for j in range(-2,3):self.fire(x-53,y,aim+.26*j,203,15)
        elif b==1:
            for part in self.parts:
                if part.hp>0:
                    for offset in (-.1,.1):self.fire(part.x,part.y,aim+offset,244)
        elif b==2:
            for j in range(-3,4):self.fire(x,y,aim+.17*j,230)
        elif b==3:
            for j in range(16):self.fire(x,y,self.age+j*pi/8,163,9)
        else:
            self.add("larva",x-88,y-36)
            self.add("larva",x-88,y+36)
            for j in (-1,0,1):self.fire(x,y,aim+.22*j)

    def update(self,dt,inputs):
        self.t+=dt
        a=self.a
        for z in self.fx:z.t-=dt
        self.fx=[z for z in self.fx if z.t>0]
        if self.end:
            if self.t>=abs(self.end):
                if self.end<0:a.finish_run()
                else:
                    o.record(a,"CROSSINGS",o.SECTORS[self.sector])
                    if self.big:o.record(a,"BOSSES",o.GIANTS[self.boss])
                    log=a.store.log
                    log["survived"]=log.get("survived",0)+1
                    a.reward="SORTIE CLEARED   +%d"%self.points
                    a.store.save()
                    a.goto("travel")
            return
        if self.t<3:return
        if self.boss is not None and self.t>=47:self.giant(dt)
        elif self.t<self.limit-4:
            self.timer-=dt
            if self.timer<=0:self.spawn()
        elif self.t>=self.limit:
            self.end=self.t+2
            return
        for p in self.pilots:
            if p.hp>0:self.pilot(p,inputs[p.i],dt)
        for e in self.foes:
            e.age+=dt
            e.x-=e.v*dt
            e.cool-=dt
            if e.kind in ("fighter","larva"):
                e.y=e.base+sin(e.age*3)*37
                if e.cool<0 and e.x>145:
                    self.fire(e.x,e.y,pi,218)
                    e.cool=2.35
            if e.kind=="scrap":e.y+=sin(e.age*2)*71*dt
            if e.kind=="ice":e.y+=cos(e.base)*93*dt
        for v in self.loot:v.x-=dt*136
        self.loot=[v for v in self.loot if v.x>-30]
        for bullet in self.shots+self.hostile:
            if self.big and self.boss==3:
                bullet.vy+=clamp((self.y-bullet.y)*2,-240,240)*dt
            bullet.x+=dt*bullet.vx
            bullet.y+=dt*bullet.vy
        for bullet in self.shots:
            for e in self.foes+self.parts[::-1]:
                if e.hp<=0 or not overlap(bullet,e):continue
                bullet.x=1200
                if getattr(e,"kind","")=="gate":break
                if self.big and e is self.parts[0] and any(v.hp>0 for v in self.parts[1:]):break
                e.flash=self.t+.075
                e.hp-=bullet.dmg
                self.a.sfx("hit",.25)
                if e.hp<=0:
                    self.burst(e.x,e.y,GOLD)
                    self.kills+=1
                    self.score(bullet.i,500 if hasattr(e,"maxhp") else 100)
                    if self.kills%7==0:self.drop(e.x,e.y)
                    if self.big and e is self.parts[0]:
                        for i in range(7):
                            self.burst(e.x+109*cos(i*2.4),e.y+72*sin(i*2.4),FIRE)
                        self.score(bullet.i,4000)
                        self.end=self.t+2
                        return
                break
        for p in self.pilots:
            for e in self.foes+self.hostile+self.parts:
                if getattr(e,"hp",1)>0 and overlap(p,e):
                    self.damage(p)
                    if self.end:return
        self.foes=[e for e in self.foes if e.hp>0 and e.x>-60]
        self.shots=[v for v in self.shots if v.x<1000 and -20<v.y<560]
        self.hostile=[v for v in self.hostile if -40<v.x<990 and -30<v.y<570]

    def backdrop(self,s):
        k,t=self.sector,self.t
        x=int(t*23)%960
        for offset in (-x,960-x):s.blit(o.stars(k),(offset,0))
        if k==5:o.planet(s,"isles",739,337,257,t)
        if k in (1,6):
            for offset in (0,960):
                s.blit(gas(k==6),(offset-int(t*46)%960,0))
            if k==6:
                for j in range(2):
                    path=[(u,270+(1 if j else -1)*(209+28*sin(t*2+u*.017))) for u in range(-20,1000,12)]
                    d.lines(s,(62,18,62),False,path,41)
                    for i,(x,y) in enumerate(path[::4]):
                        jewel(s,x,y,int(11+5*sin(t+i)),(149,56,99))
        if k==3:
            for i in range(6):
                x=(i*211-t*42)%1130-86
                y=98+i*59
                d.polygon(s,(38,49,79),[(x-98,y),(x,y-36),(x+55,y+12),(x-22,y+21)])
                for j in range(6):s.fill((105,70,82),(x-60+14*j,y-4,8,4))
        if k==4:
            for i in range(17):
                r=int((i*51+t*184)%867)
                d.circle(s,(32,45,104),(928,270),r,4)
        fx.vista(s,k,t)
        for i in range(106):
            u=(i*347-t*(73+45*(i%4)))%960
            s.fill(MUTED,(u,i*173%540,3+3*(i%4),2))

    def monster(self,s):
        x,y,b=self.x,self.y,self.boss
        a=Rig(196,160,98,80)
        c=(TEAL,STEEL,VIOLET,PINK,(122,59,95))[b]
        for side in (-1,1):
            def pt(u,v):return 98+u,80+side*v
            if b==0:
                a.plate(c,pt(-62,0),pt(-36,48),pt(54,33),pt(85,61),pt(76,0))
                for i in range(7):
                    u=-59+i*8
                    a.plate(BONE,pt(u,17),pt(u+9,17),pt(u+7,3))
                for j in range(6):
                    u=-23+j*14
                    a.plate((23,97,122),pt(u,18),pt(u+10,45),pt(u+21,36),pt(u+7,4))
                a.eye(GOLD,*pt(-29,32),9)
                a.limb(TEAL,[pt(-49,19),pt(-77,39),pt(-92,32+12*sin(self.t*4))],4)
            elif b==1:
                a.plate(STEEL,pt(-87,0),pt(-43,44),pt(64,69),pt(72,0))
                for j in range(9):
                    u=-41+j*12
                    a.plate((62,82,121),pt(u,12),pt(u+10,13),pt(u+16,38),pt(u,35))
                    d.line(a.s,GOLD,pt(u+2,22),pt(u+9,22),2)
            elif b==2:
                for j in range(7):
                    a.plate(c,pt(-48,0),pt(-6,79-j*7),pt(60+18*sin(self.t*5),61-j*8),pt(31,0))
                a.eye(ICE,*pt(-25,16),8)
            elif b==3:
                for j in range(7):
                    d.circle(a.s,c,(98,80),int(31+(j*6+self.t*24)%43),2)
            else:
                for j in range(8):
                    u=-56+j*16
                    a.limb(c,[pt(u,15),pt(u+15,50),pt(u+5,61+8*sin(j+self.t*4))],7)
                a.plate(c,pt(-69,0),pt(-39,54),pt(55,45),pt(70,0))
                for i in range(6):a.eye(LIME,*pt(-30+i*14,32),5)
        if b==2:
            a.s.set_alpha(158+int(84*cos(self.t*4)))
        fx.armor(a,b,self.t)
        a.show(s,x,y)
        locked=any(v.hp>0 for v in self.parts[1:])
        for i,v in enumerate(self.parts):
            if v.hp<=0:continue
            if i:d.line(s,c,(x,y),(v.x,v.y),7)
        for i,v in enumerate(self.parts):
            if v.hp<=0:continue
            fx.light(s,v.x,v.y,GOLD if i else RED,52)
            if i:
                jewel(s,v.x,v.y,v.r,GOLD)
                if b==1:
                    d.line(s,INK,(v.x-12,v.y),(v.x-49,v.y),16)
                    d.line(s,STEEL,(v.x-12,v.y),(v.x-49,v.y),9)
                elif b==3:
                    d.circle(s,INK,(v.x,v.y),18)
                    d.circle(s,ICE,(v.x,v.y),12,2)
                elif b==4:
                    for j in range(3):d.line(s,INK,(v.x-19,v.y+j*9-9),(v.x+19,v.y+j*9-9),5)
                else:d.ellipse(s,INK,(v.x-5,v.y-18,11,36))
            else:
                d.circle(s,INK,(v.x,v.y),v.r)
                for j in range(3):
                    d.arc(s,MUTED if locked else FIRE,(v.x-42,v.y-42,84,84),self.t+j*2.094,self.t+j*2.094+1.55,6)
                jewel(s,v.x,v.y,19,STEEL if locked else RED)
            d.arc(s,WHITE,(v.x-v.r,v.y-v.r,2*v.r,2*v.r),0,2*pi*v.hp/v.maxhp,3)
        if b==0 and self.attack<1.1:
            jewel(s,x-61-172*self.attack,y,18,STEEL)

    def draw(self,s):
        self.backdrop(s)
        f=o.text(self.a,s)
        if self.big and self.end<=0:self.monster(s)
        for e in self.foes:fx.foe(s,e,self.t)
        for z in self.fx:fx.blast(s,z)
        for v in self.loot:
            fx.capsule(s,v,self.t)
            f("SX+"[v.kind],v.x,v.y,14,INK,"mc")
        fx.rounds(s,self)
        for p in self.pilots:
            if p.hp>0:
                fx.wake(s,p,self.t)
                if p.inv<=0 or int(self.t*12)%3:o.ship(s,p.x,p.y,p.color,self.t,o.FLIGHT_SCALE,exhaust=False)
                if p.charge>=1:d.circle(s,GOLD,(p.x+31,p.y),8,3)
                f("P%d"%(p.i+1),p.x,p.y+29,9,p.color,"mc")
            x=21+725*p.i
            o.pane(s,x,9,214,44)
            f("P%d"%(p.i+1),x+10,20,13,p.color)
            for j in range(p.hp):s.fill(p.color,(x+49+j*30,20,26,10))
            s.fill(GOLD,(x+49,36,int(p.charge*146),5))
            if p.buff:f(("SPREAD","DOUBLE")[p.power]+" %02d"%p.buff,x+12,61,10)
        o.pane(s,285,9,390,46)
        f(o.GIANTS[self.boss] if self.big else o.SECTORS[self.sector],480,17,13,GOLD,"tc")
        msg="DESTROY GOLD NODES" if self.big else "TRANSIT  %02d"%(max(0,(47 if self.boss!=None else self.limit)-self.t))
        if self.big and all(v.hp<=0 for v in self.parts[1:]):msg="FIRE ON CORE"
        f(msg,480,37,10,WHITE,"tc")
        f("LIVES %d     +%06d"%(self.a.run.lives,self.points),480,512,12,ICE,"tc")
        if self.t<3 or self.end:
            o.pane(s,126,202,708,122)
            msg="INTERCEPT" if not self.end else "SECTOR CLEAR" if self.end>0 else "FLEET LOST"
            f(msg,480,225,22,GOLD,"tc")
            f("HOLD FIRE FOR CANNONS    RELEASE AT FULL CHARGE" if not self.end else "TARGETS DOWN  %02d"%self.kills,480,274,12,WHITE,"tc")
            if not self.end:f("S  SPREAD       X  DOUBLE DAMAGE       +  REPAIR",480,299,10,ICE,"tc")
