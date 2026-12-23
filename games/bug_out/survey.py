"""Timed detours reuse the on-foot collision, damage and shared-life rules."""
import pygame as pg
from math import sin,cos
import engine,levelgen,orbit,beyond,art
from enemies import Enemy
from cabinet import ICE,INK,GOLD,WHITE
from menagerie import jewel,PINK,LIME,VIOLET
from defs import TILE,ARENA_ROW,WEAPONS
d=pg.draw
BIOS=("wreck","ruins","rogue","hive","wreck","archive","array","fracture")
GOALS=(3,3,4,6,4,5,1,12)
LOCATIONS=((742,445),(226,349),(480,253),(734,349),(134,445),(455,445))


class Survey:
    def __init__(self,index):
        self.i=index
        self.left=(42,42,48,39,45,49,35,51)[index]
        self.duration=self.left
        self.progress=0
        self.target=None
        self.wave=0
        self.cool=1
        self.next=0

    def spawn(self,g,kind,x,y):
        e=Enemy(kind,x,y,None,g.scale)
        e.awake=True
        if self.i==7:
            e.echo=True
            e.hp*=1.2
        g.enemies.append(e)

    def hit(self,g,b):
        if self.i not in (1,3) or not self.target:return False
        x,y,hp=self.target
        if abs(x-b.x)>31 or abs(y-b.y)>34:return False
        self.target[2]-=b.dmg
        g.spark(x,y,GOLD,5)
        if self.target[2]<=0:self.collect(g)
        return True

    def collect(self,g):
        g.spark(*self.target[:2],ICE,22)
        self.progress+=1
        self.target=None
        self.next=g.t+1.5
        g.sfx("pickup")

    def update(self,g,dt):
        self.left=max(0,self.left-dt)
        self.cool-=dt
        if self.cool<=0:
            self.wave+=1
            self.cool=1.6 if self.i in (6,7) else 3.3
            x=904 if self.wave%2 else 55
            if self.i==6:
                g.ebullet(x,420,221 if x<100 else -221,0,"bolt")
                g.ebullet(480,95,0,193,"bolt")
            if len(g.enemies)<7:
                kind=("runner","hopper","crawler","flyer")[self.wave%4]
                self.spawn(g,kind,x,207 if kind=="flyer" else 478)
        if self.i==6:self.progress=int(self.left<=0 and bool(g.alive_players()))
        elif self.i==7:self.progress=g.kills
        elif self.progress<GOALS[self.i]:
            if not self.target and g.t>=self.next:
                x,y=LOCATIONS[(self.progress+self.i)%6]
                self.target=[x,y,7 if self.i==1 else 4]
                self.appeared=g.t
            if self.target:
                x,y,_=self.target
                if self.i==3 and g.t-self.appeared>6:
                    self.spawn(g,"hopper",x,y)
                    self.target=None
                    self.progress=max(0,self.progress-1)
                    g.sfx("warning")
                elif self.i not in (1,3) and any(abs(p.x-x)<42 and abs(p.cy-y)<53 for p in g.alive_players()):
                    self.collect(g)
        self.won=self.progress>=GOALS[self.i]
        if self.won or not self.left:g.done=True

    def scenery(self,s,g):
        t=g.t
        if self.i in (0,4):
            for u in range(0,960,160):
                d.lines(s,(26,32,57),False,[(u,480),(u,122),(u+76,72),(u+159,122),(u+159,480)],17)
                for j in range(5):
                    s.fill((39,49,71),(u,146+j*70,13,48))
                s.fill((56,76,98),(u,95,160,6))
                if self.i==4:
                    d.rect(s,(12,37,53),(u+36,153,85,150))
                    d.rect(s,LIME,(u+39,156,80,143),3)
                    for j in range(9):
                        d.circle(s,(56,123,93),(u+48+j*7,286-int(t*31+j*25)%125),4)
                    jewel(s,u+78,216+9*sin(t*2+u),19,VIOLET)
        if self.i==7:
            for j in range(8):
                d.circle(s,(103,53,114),(480,262),int((t*55+43*j)%344),3)
        if self.i==5:
            d.polygon(s,INK,[(416,480),(448,157),(480,96),(512,157),(544,480)])
            for j in range(5):jewel(s,480,171+j*58,15,GOLD if j<self.progress else VIOLET)

    def draw(self,s,g,fonts):
        t=g.t
        if self.i==0:
            s.blit(art_dark(),(0,0))
            for u in range(82,960,186):
                if int(t*7+u)%5:
                    d.polygon(s,(114,44,58),[(u,139),(u-30,78),(u+30,78)])
                    s.fill(GOLD,(u-20,77,40,3))
        if self.i==7:
            for e in g.enemies:
                d.circle(s,PINK,(e.x,e.cy),31,2)
        if self.target:
            x,y,hp=self.target
            d.circle(s,ICE,(x,y),int(36+5*sin(t*6)),2)
            if self.i==2:
                s.blit(art.up(art.hero(0,0,(1,0),1,"stand",suit=4)),(x-24,y-18))
            elif self.i==3:
                d.ellipse(s,PINK,(x-23,y-33,46,66))
                jewel(s,x,y,16,LIME)
            elif self.i==1:
                d.line(s,ICE,(x,y+32),(x,y-32),7)
                d.arc(s,GOLD,(x-26,y-40,52,45),3.14,6.28,7)
            else:
                d.rect(s,INK,(x-19,y-24,38,48))
                jewel(s,x,y,16,GOLD if self.i!=4 else LIME)
                s.fill(ICE,(x-11,y+17,22,3))
            fonts.text(s,"FIRE" if self.i in (1,3) else "REACH",10,GOLD,(x,y-59),"tc")
        s.fill(INK,(249,5,462,82))
        orbit.pane(s,249,5,462,82)
        fonts.text(s,beyond.SITES[self.i],14,GOLD,(480,14),"tc")
        fonts.text(s,beyond.TASKS[self.i],10,WHITE,(480,40),"tc")
        fonts.text(s,"%02d SEC    %d / %d    LIVES %d"%(self.left,self.progress,GOALS[self.i],g.run.lives),11,ICE,(480,63),"tc")


def art_dark():
    from menagerie import veil
    return veil((4,4,18),105)


def start(a,index):
    g=a.g=engine.Game(a.run,BIOS[index],"mandible",a.audio)
    g.site=Survey(index)
    g.sections=[]
    g.rover=None
    g.crystals={}
    g.shafts={}
    g.lv=levelgen.Level(30,g.biome,g.stage,"mandible")
    levelgen.style_floor(g.lv,0,30,ARENA_ROW)
    for col,h,n in ((4,3,6),(12,6,6),(20,3,6)):
        levelgen.style_ledge(g.lv,col,col+n,ARENA_ROW-h)
    g.cam_x=g.max_cam=g.cam_y=g.max_cam_y=0
    g.lifts=[]
    g.bridges=[]
    g.weather.left=999
    g.state="play"
    for p in g.players:p.x,p.y=89+p.i*68,480
    a.r.reset_level()
    a.audio.play_music(g.biome)
    a.goto("run")


def finish(a):
    g=a.g
    i=g.site.i
    a.reward="SIGNAL LOST"
    a.message="The transmission went silent."
    a.story_title=beyond.SITES[i]
    for p in a.run.players[:a.run.n]:p.out=False
    if g.site.won:
        orbit.record(a,"DISCOVERIES",beyond.SITES[i])
        a.reward=beyond.PRIZES[i]
        a.message=beyond.note(a) or "Coordinates already decoded."
        if i==1:a.charted=True
        if i==2:a.run.lives+=1
        if i==3:g.add_score(5000)
        for p in a.run.players[:a.run.n]:
            if i in (0,6):
                p.equip_special("L" if i==6 else "H",3)
                if i==6:p.perks["nova"]=1
            if i in (4,5,7):a.apply_perk(p,{4:"dmg",5:"ward",7:"plate"}[i])
        if i in (4,5,6):orbit.record(a,"ARTIFACTS",{4:"STAR LENS",5:"AEGIS",6:"NOVA CANNON"}[i])
    a.store.save()
    a.goto("discovery")


def offer(a,s):
    s.blit(orbit.stars(3),(0,0))
    f=orbit.text(a,s)
    i=a.site_i
    orbit.planet(s,BIOS[i],196,280,135,a.t)
    orbit.ship(s,226+41*sin(a.t),169,ICE,a.t,1.6,
               history=lambda age:(226+41*sin((a.t-age)),169))
    orbit.pane(s,386,61,546,411)
    f("UNSCHEDULED STOP",414,93,12,ICE)
    f(beyond.SITES[i],414,134,20,GOLD)
    f(beyond.TASKS[i],414,188,12)
    f("REWARD   /   "+beyond.PRIZES[i],414,224,12,ICE)
    f("SHARED LIVES   /   "+str(Survey(i).left)+" SEC",414,254,11,WHITE)
    for j,label in enumerate(("INVESTIGATE","CONTINUE")):
        f(("> " if a.choice==j else "  ")+label,414,312+51*j,16,GOLD if a.choice==j else WHITE)
    f("UP / DOWN   SELECT     FIRE   CONFIRM",414,432,10)
