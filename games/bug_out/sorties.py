"""Optional field encounters. Positions are world pixels, anchored to a level section."""
import math
import random
from defs import TILE, CW, AIR, ONEWAY, clamp, DROP_WEAPONS
from enemies import Enemy
from weapons import Bullet

WIDTH = dict(transport=30, fortress=32, rover=58, collapse=30, warden=34)


def schedule(seed,stage):
    # Each five-stage cycle uses two shuffled passes, without duplicates on a stage.
    rng = random.Random(seed ^ (0xAB72 + (stage-1)//5))
    deck = list(WIDTH)
    rng.shuffle(deck)
    i = (stage-1)*2 % 5
    return deck[i],deck[(i+1)%5]


class Section:
    def __init__(self,kind,start,row):
        self.kind = kind
        self.x,self.y = start*TILE,row*TILE
        self.end = self.x+WIDTH[kind]*TILE
        self.age = -1
        self.units = []
        self.down = False
        self.wave = 0
        self.cache = DROP_WEAPONS[start%len(DROP_WEAPONS)]
        self.rover = Rover(self) if kind=="rover" else None

    def unit(self,g,kind,dx,dy=0,role=None,drop=None):
        e = Enemy(kind,self.x+dx,self.y-dy,drop,g.scale)
        e.field,e.role = self,role
        e.awake=True
        self.units.append(e)
        g.enemies.append(e)
        return e

    def start(self,g):
        if self.kind=="fortress":
            for dx,dy in ((394,0),(490,96),(586,192)):
                e=self.unit(g,"pillbox",dx,dy,"node")
                e.hp=e.mhp=3*g.scale
            for dx,dy in ((657,0),(722,96)):
                self.unit(g,"turret",dx,dy,"battery")
        elif self.kind=="warden":
            e=self.unit(g,"brute",675,0,"warden")
            e.hp=e.mhp=(26 if g.run.n==1 else 39)*g.scale
            e.w,e.h,e.score=68,76,1500
            e.timer=1.2
        elif self.rover:
            for dx,kind in [(560,"crawler"),(725,"brute"),(975,"turret"),(1170,"hopper"),
                            (1290,"brute"),(1510,"turret"),(1660,"runner")]:
                self.unit(g,kind,dx)
        elif self.kind=="collapse":
            g.sfx("warning")
        elif self.kind=="transport":
            g.sfx("warning",.45)

    def killed(self,g,e):
        if e.role=="node":
            if not any(u.role=="node" and not u.dead for u in self.units):
                self.down=True
                for u in self.units:
                    if not u.dead:
                        u.dead=True
                        g.boom(u.x,u.cy,1.3)
                for i in range(4):
                    g.boom(self.x+430+i*65,self.y-35-i*41,1.5)
                g.add_score(1000)
                g.float_text(e.x,e.y-60,"BASTION DOWN +1000")
                g.drop_item("W",e.x,e.cy)
            return True
        if e.role=="warden":
            self.down=True
            g.boom(e.x,e.cy,2)
            g.float_text(e.x,e.y-90,"CACHE UNLOCKED")
            self.unit(g,"pillbox",796,0,drop=self.cache)
            return True
        return False

    def update(self,g,dt,inputs):
        if self.age<0:
            # The vehicle needs room to board. Scripted reveals should start
            # when the action is visible, including with a trailing partner.
            if self.kind!="rover" and g.cam_x+CW<self.x+570:
                return
            if not any(p.x>=self.x-180 for p in g.alive_players()):
                return
            self.age=0
            self.start(g)
        if self.end<g.cam_x-100:
            return
        self.age+=dt
        if self.rover:
            self.rover.update(g,dt,inputs)
        elif self.kind=="transport":
            if self.wave<4 and self.age>=1.55+self.wave*.55:
                k=("runner","crawler","hopper","runner")[self.wave]
                e=self.unit(g,k,530+30*(self.wave%2),42)
                e.vx=-70
                self.wave+=1
                g.sfx("spawn",.4)
        elif self.kind=="collapse":
            if self.wave<3 and self.age>=1.35+self.wave*.42:
                # Falling wreckage makes a new high road. Leave the low road intact.
                start = self.x//TILE+6+self.wave*5
                row = self.y//TILE-(3,6,3)[self.wave]
                for col in range(start,start+5):
                    if g.lv.tile(col,row)==AIR:
                        g.lv.set(col,row,ONEWAY)
                        g.tile_dirty.add((col,row))
                g.boom((start+2)*TILE,row*TILE,1.6)
                g.shake=.18
                if self.wave==1:
                    self.unit(g,"pillbox",428,192,drop="W")
                if self.wave==2:
                    self.unit(g,"turret",666)
                self.wave+=1

    def guard(self,g,e,dt):
        # Telegraph a charge, then fire a fan after braking.
        p=g.nearest(e.x,e.y)
        e.timer-=dt
        if not p:return
        if e.state==0:
            e.face=1 if p.x>e.x else -1
            if e.timer<=0:
                e.state,e.timer=1,.78
                g.sfx("warning",.4)
        elif e.state==1 and e.timer<=0:
            e.state,e.timer=2,.82
        elif e.state==2:
            e.x=clamp(e.x+e.face*360*dt,self.x+115,self.end-150)
            if e.timer<=0:
                e.state,e.timer=3,.5
                g.boom(e.x,e.y-6,.6)
        elif e.state==3 and e.timer<=0:
            a=math.atan2(p.cy-e.cy,p.x-e.x)
            for j in (-1,0,1):
                g.ebullet(e.x,e.cy,204*math.cos(a+j*.26),204*math.sin(a+j*.26))
            e.state,e.timer=0,1.3 if e.hp>e.mhp/2 else .65


class Rover:
    def __init__(self,section):
        self.section=section
        self.x,self.y=section.x+145,section.y
        self.crew=[]
        self.hp=8
        self.inv=self.cool=self.flash=0
        self.aim=0
        self.done=False
        self.moving=False

    def exit(self,p):
        self.crew.remove(p)
        self.aim=0
        p.inv=max(1,p.inv)
        p.y=self.y
        p.vy=0
        p.ground=True
        p.prone=False

    def damage(self,g):
        if self.inv>0 or not self.crew:return
        self.inv=.65
        self.hp-=1
        g.spark(self.x,self.y-27,(255,155,82),8)
        if self.hp<=0:
            g.boom(self.x,self.y-30,2.3)
            self.finish(g)

    def finish(self,g):
        self.done=True
        for p in self.crew[:]:
            self.exit(p)

    def update(self,g,dt,inputs):
        if self.done:return
        self.inv-=dt
        self.cool-=dt
        self.flash-=dt
        self.moving=False
        for p in g.players:
            if not p.alive and p not in self.crew:continue
            cmd=inputs[p.i]
            if p in self.crew:
                if not p.alive or cmd.get("jumpp"):
                    self.exit(p)
            elif (p.alive and abs(p.x-self.x)<88 and abs(p.y-self.y)<48
                  and cmd.get("lock") and cmd.get("my",0)>0):
                self.crew.append(p)
                p.rider=None
                p.prone=False
                g.sfx("pickup")
        if not self.crew:return
        driver,gunner=self.crew[0],self.crew[-1]
        drive,aim=inputs[driver.i],inputs[gunner.i]
        old=self.x
        self.x=clamp(self.x+drive["mx"]*260*dt,max(g.cam_x+62,self.section.x+85),
                     min(g.cam_x+CW-62,self.section.end-90))
        self.moving=self.x!=old
        for i,p in enumerate(self.crew):
            p.x,p.y=self.x+22-i*42,self.y
            p.vx=p.vy=0
            p.inv=max(0,p.inv-dt)
            p.barrier=max(0,p.barrier-dt)
            p.rapid=max(0,p.rapid-dt)
            p.cool=max(0,p.cool-dt)
            p.ground=True
        mx,my=aim["mx"],aim["my"]
        if aim.get("lock") and my>0:
            mx,my=0,0
        if mx or my:
            # Keep the barrel above the hood.
            self.aim=math.atan2(my,mx) if my<=0 else (math.pi-.36 if mx<0 else .36)
        if aim["fire"] and self.cool<=0:
            dx,dy=math.cos(self.aim),math.sin(self.aim)
            # Slight downward convergence on ground targets.
            if abs(dy)<.01:
                targets=[e for e in g.enemies if not e.dead and e.contact
                         and 30<(e.x-self.x)*dx<650 and abs(e.cy-self.y)<78]
                if targets:
                    target=min(targets,key=lambda e:abs(e.x-self.x))
                    dy=(target.cy-self.y+48)/abs(target.x-self.x)
            b=Bullet(self.x+dx*44,self.y-48+dy*44,dx*710,dy*710,5,1,gunner.i,"missile",(255,191,67),7)
            b.splash=62
            g.bullets.append(b)
            g.stats[gunner.i]["shots"]+=1
            self.cool,self.flash=.17,.09
            g.sfx("sh_h",.7)
        for e in g.enemies:
            if e.dead or not e.contact or abs(e.x-self.x)>58+e.w/2 or abs(e.cy-self.y+24)>36:continue
            if self.inv<=0:
                g.damage_enemy(e,10,driver.i)
                self.damage(g)
        if self.x>=self.section.end-91 and self.crew:
            self.finish(g)
            g.float_text(self.x,self.y-65,"DISEMBARK")
