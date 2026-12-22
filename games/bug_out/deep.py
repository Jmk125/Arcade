"""Expedition scenery and traversal effects. Art RNG never touches level generation."""
import math, random
from math import sin,cos,pi
from functools import lru_cache
import pygame as pg
from defs import BIOMES, TILE, CW, CH, AIR, ONEWAY, SOLID
from beasts import INK, GOLD, WHITE, CYAN, FIRE
d=pg.draw
WORLDS=("hollow","rogue","fracture","array","archive")


class Raft:
    walk_across=True
    def __init__(self,x,y,n):
        self.home=self.x=x*TILE
        self.y=self.py=y*TILE
        self.w=n*TILE
        self.dx=self.t=0

    def update(self,dt):
        self.t+=dt
        x=self.home+25*sin(self.t*1.3+self.home)
        self.dx=x-self.x
        self.x=x


def setup(g):
    g.shafts={}
    g.bridges=[]
    if g.biome=="hollow":
        end=g.lv.arena_x0*TILE
        for i,x in enumerate(range(260,end-135,343)):
            g.shafts[x]=i%3!=1
        for x in (160,480,800):g.shafts[end+x]=x==480
    if g.biome in ("array","fracture"):
        for y,row in enumerate(g.lv.tiles):
            x=0
            while x<g.lv.arena_x0:
                start=x
                while x<g.lv.arena_x0 and row[x]==ONEWAY:x+=1
                if x-start>=4 and all(any(g.lv.tile(i,j)==SOLID for j in range(y+1,g.lv.h))
                                      for i in range(start,x)):
                    if g.lv.relay and start<=g.lv.relay[0][0]//TILE<x:
                        continue
                    if g.biome=="fracture":
                        g.lifts.append(Raft(start,y,x-start))
                        for i in range(start,x):row[i]=AIR
                    elif (start+y)%2==0:
                        g.bridges.append([start,x,y,True])
                x+=1


def shift(g):
    for bridge in g.bridges:
        x,end,y,on=bridge
        active=(g.t+x)%7<5.3 or g.weather.phase!="clear"
        if active!=on:
            bridge[3]=active
            for i in range(x,end):
                g.lv.set(i,y,ONEWAY if active else AIR)
                g.tile_dirty.add((i,y))


def sun_stop(lv,col):
    for row in range(lv.h):
        if lv.tile(col,row) in (SOLID,ONEWAY):
            return row*TILE
    return lv.h*TILE


def sheltered(g,p):
    return sun_stop(g.lv,int(p.x//TILE))+TILE <= p.y-20


def eclipse(g):
    return g.state=="play" and g.t%19>16.4


def lit(g,x):
    return not eclipse(g) and any(opened and abs(x-u)<78 for u,opened in g.shafts.items())


def shoot(g,b):
    if b.vy>=0 or abs(b.y-g.cam_y-81)>22:return False
    for x,opened in g.shafts.items():
        if not opened and abs(x-b.x)<44:
            g.shafts[x]=True
            g.spark(x,b.y,GOLD,24)
            g.sfx("boom_s")
            return True
    return False


@lru_cache(6)
def sky(b):
    r=random.Random(b)
    s=pg.Surface((480,270))
    p=BIOMES[b]
    for y in range(270):
        s.fill(tuple(int(c+(v-c)*y/270) for c,v in zip(*p["sky"])),(0,y,480,1))
    for i in range(550):
        x,y=r.randrange(480),r.randrange(270)
        s.set_at((x,y),r.choice([(94,98,145),WHITE,(80,67,98)]))
    if b=="hollow":
        d.circle(s,(75,88,121),(339,54),31)
        d.circle(s,(14,14,36),(332,60),30)
    elif b=="rogue":
        for i in range(2100):
            x=r.randrange(480)
            y=int(120-.21*x+20*sin(x*.023)+r.gauss(0,14))
            if 0<y<270:s.set_at((x,y),r.choice([(56,64,121),(87,103,154),WHITE]))
    elif b=="array":
        for j in range(142,0,-1):
            d.circle(s,(255,236-j//2,142-j//2),(324,114),j)
        for i in range(12):
            d.arc(s,(215,89,31),(80,31+i*15,465,51),.2,2.9,2)
        for i in range(3):
            d.arc(s,(45,31,59),(105-i*29,28+i*32,441+i*30,113),3,6.25,10)
    elif b=="fracture":
        for j in range(102,0,-1):d.circle(s,(255,216-j,121-j),(292,144),j)
        for i in range(17):
            q=i*.37
            def pt(v,z):return 292+v*cos(q+z),144+v*sin(q+z)
            d.polygon(s,(74,33,56),[pt(67,.03),pt(117,.07),pt(122,.32),pt(80,.34)])
            d.line(s,FIRE,pt(67,.03),pt(80,.34),2)
    else:
        for j in range(7):
            d.circle(s,(76,54,114),(240,127),40+j*17,2)
        d.circle(s,INK,(240,127),49)
        d.circle(s,GOLD,(240,127),51,2)
    return pg.transform.scale(s,(CW,CH))


@lru_cache(10)
def strip(b,near):
    s=pg.Surface((480,270),pg.SRCALPHA)
    r=random.Random(b+str(near))
    c=BIOMES[b]["near" if near else "far"]
    if b=="hollow":
        for i in range(0,480,12):
            y=r.randrange(17,69) if near else r.randrange(36,126)
            d.polygon(s,c,[(i-21,0),(i+23,0),(i,y)])
            d.polygon(s,(23,23,35),[(i-7,4),(i+1,y),(i+7,13)])
        for x in range(14,480,86):
            h=r.randrange(27,89)
            d.line(s,c,(x,0),(x,h),2)
            d.lines(s,(88,72,66),False,[(x-9,0),(x-7,h),(x+7,h),(x+9,0)])
            s.fill((81,60,44),(x-10,h,22,9))
            s.fill((132,94,53),(x-11,h,24,2))
            for i in range(4):
                d.line(s,(173,130,39),(x-10+i*6,h+3),(x-13+i*6,h+7),2)
            for j in range(3):s.fill(GOLD,(x-7+j*5,h+4,2,1))
            if not near:
                d.lines(s,c,False,[(x-14,270),(x+12,109),(x+37,270)],7)
                for j in range(8):s.fill(c,(x-6,130+j*17,29,3))
    if b=="fracture":
        for i in range(9):
            x=r.randrange(0,470)
            y=r.randrange(68,142)
            d.polygon(s,c,[(x-15,y),(x+19,y+5),(x+5,y+19)])
            for j in range(4):
                u=x+j*7-11
                h=r.randrange(8,27)
                s.fill(c,(u,y-h,6,h+4))
                s.fill(FIRE,(u+2,y-h+4,2,2))
    for i in range(0,480,14):
        y=r.randrange(167,236) if near else r.randrange(119,199)
        if b=="rogue":
            s.fill(c,(i,y,14,270-y))
            for j in range(6):
                s.fill((49,95,125),(i+4,y+6+j*8,3,4))
            s.fill((106,157,190),(i,y,14,3))
            d.polygon(s,(76,120,160),[(i,y),(i+6,y-15),(i+13,y)])
        elif b in ("array","archive"):
            s.fill(c,(i,y,13,270-y))
            for j in range(3):
                s.fill(BIOMES[b]["glow"],(i+3,y+5+8*j,4,1))
            if b=="archive":d.polygon(s,c,[(i,y),(i+7,y-31),(i+13,y)])
        else:
            d.polygon(s,c,[(i-25,270),(i,y),(i+29,y+23),(i+41,270)])
            if b=="hollow":
                d.line(s,(32,104,110),(i,y+7),(i+4,y-8),2)
                d.circle(s,(85,198,191),(i+4,y-9),2)
            else:
                d.polygon(s,c,[(i,y-93),(i+15,y-106),(i+22,y-87),(i+5,y-71)])
    return pg.transform.scale(s,(CW,CH))


@lru_cache(1)
def beam():
    s=pg.Surface((184,540),pg.SRCALPHA)
    for w,a in ((91,20),(73,30),(54,42),(33,51)):
        d.polygon(s,(255,230,168,a),[(92-w//2,0),(92+w//2,0),(92+w,540),(92-w,540)])
    return s


def background(s,g,cx,cy):
    b,t=g.biome,g.t
    s.blit(sky(b),(0,0))
    if b=="rogue":
        for i in range(36):
            pts=[(x,96+31*sin(t*.58+x*.009)+20*cos(x*.016)+i) for x in range(0,980,14)]
            d.lines(s,(18+i,63+i*4,119+i*2),False,pts,2)
    if b=="array":
        for j in range(28):
            a=t*.13+j*pi/14
            x,y=648+340*cos(a),228+124*sin(a)
            d.rect(s,INK,(x-24,y-9,48,18))
            d.line(s,GOLD,(x-21,y),(x+21,y),2)
    for layer,rate in enumerate((.13,.36)):
        offset=int(cx*rate)%CW
        for x in (-offset,CW-offset):s.blit(strip(b,layer),(x,0))
    if b=="hollow":
        for x,on in g.shafts.items():
            u=x-cx
            if not -100<u<1060:continue
            if not on:
                d.polygon(s,(83,65,60),[(u-46,0),(u+48,0),(u+22,94),(u-19,94)])
                d.lines(s,GOLD,False,[(u-21,63),(u+6,75),(u-6,88),(u+8,98)],4)
            elif not eclipse(g) and getattr(g.boss,"dark",{}).get(x,0)<=getattr(g.boss,"t",0):
                s.blit(sky(b),(u-40,0),(max(0,min(880,u-40)),0,80,75))
                for sign in (-1,1):
                    d.polygon(s,(22,22,36),[(u+sign*40,0),(u+sign*26,43),(u+sign*39,77)])
                d.line(s,(255,218,154),(u-27,42),(u+27,42),2)
                s.blit(beam(),(u-92,0))
                for j in range(6):
                    v=round(u-30+11*j+4*sin(j+t))
                    d.line(s,(144,129,89),(v,49),(v+1,66))
                for j in range(52):
                    v=(j*83+t*29)%515
                    s.fill((210,196,158),(u+53*sin(j*79+t*.7),v,2,2))
    for x,end,y,on in g.bridges:
        if not on or (g.t+x)%7>4.4:
            d.line(s,CYAN if not on else GOLD,(x*TILE-cx,y*TILE-cy),(end*TILE-cx,y*TILE-cy),2)


@lru_cache(1)
def mask():
    return pg.Surface((480,270),pg.SRCALPHA)


def lighting(s,g,cx,cy):
    shade=mask()
    shade.fill((2,4,16,191 if eclipse(g) else 54))
    for p in g.alive_players():
        x,y=(p.x-cx)/2,(p.cy-cy)/2
        q=math.atan2(p.aim[1],p.aim[0])
        for radius,a in ((121,24),(84,0)):
            pts=[(x,y)]+[(x+radius*cos(q+j*.07),y+radius*sin(q+j*.07)) for j in range(-5,6)]
            d.polygon(shade,(255,234,156,20+a),pts)
        d.circle(shade,(0,0,0,0),(x,y),23)
    s.blit(pg.transform.scale(shade,(CW,CH),full_mask()),(0,0))

@lru_cache(1)
def full_mask():
    return pg.Surface((CW,CH),pg.SRCALPHA)
