"""Non-solid supports are rendered behind terrain. Only the bright lip is solid."""
from functools import lru_cache
from math import sin, cos, pi
import pygame as pg
from defs import *
from art import sh, INK, up
from beasts import GOLD
d=pg.draw

@lru_cache(128)
def span(b,n,k):
    p=BIOMES[b]
    w=16*n
    h=158
    s=pg.Surface((w,h),pg.SRCALPHA)
    c=p["plat"]
    dark=sh(c,.43)
    light=p["cap"]
    m=w//2
    def beam(a,z,t,col):
        d.line(s,INK,a,z,t+2)
        d.line(s,col,a,z,t)
    if k==BRIDGE:
        for x in range(5,w,32):
            d.lines(s,dark,False,[(x,5),(x+8,13),(x+22,14),(x+32,5)],2)
            for u in range(x,x+30,8):s.fill(c,(u,1,6,6))
    elif b=="hollow":
        beam((0,8),(w,8),4,(89,66,44))
        for i in range(0,w,24):
            d.lines(s,dark,False,[(i,4),(i+11,17),(i+23,4)],4)
            s.fill(GOLD,(i,8,8,3))
            if i%72==0:
                beam((i+9,10),(i+9,h),4,dark)
                for j in range(16,155,11):s.fill((147,104,53),(i+6,j,7,2))
    elif b=="archive":
        for j in range(0,w,16):
            u=j+8
            d.polygon(s,dark,[(j,2),(u,30),(u+8,2)])
            d.line(s,light,(u,5),(u,17),2)
            d.circle(s,GOLD,(u,24),2)
    elif b=="array":
        for j in range(0,w,14):
            d.line(s,GOLD,(j,5),(j+9,5),2)
            d.polygon(s,dark,[(j,6),(j+14,6),(j+8,14)])
    elif b=="rainforest":
        for side in (-1,1):
            d.lines(s,dark,False,[(m,158),(m+side*6,49),(m+side*9,28),(m+side*(m-7),4)],9)
            d.line(s,c,(m+side*5,31),(m+side*(m-4),4),2)
        for i in range(5):beam((m-8+i*4,29),(m-13+i*7,158),2,sh(c,.39+.06*i))
        for x in range(4,w,10):
            y=10+x*13%27
            d.line(s,dark,(x,4),(x,y))
            d.polygon(s,sh(light,.58),[(x,y),(x+5,y-6),(x+4,y)])
    elif b=="jungle":
        beam((m,6),(m+4,h),10,(96,70,67))
        for x in range(1,w,7):d.line(s,(214,134,81),(x,3),(m,21),2)
        d.ellipse(s,(166,46,76),(0,-11,w,23))
        for x in range(3,w,12):d.circle(s,(255,212,124),(x,5),3)
    elif b=="cavern":
        for x in range(0,w,16):
            v=15+(x*37%25)
            u=x+int(15*sin(x))
            d.polygon(s,dark,[(x-8,2),(x+15,2),(u+7,v),(u,v+12)])
            d.polygon(s,c,[(x-8,2),(x,4),(u,v+12)])
            d.line(s,(128,202,219),(x,4),(u,v+9))
        for x in range(9,w,67):
            d.line(s,dark,(x,3),(x,h),5)
            d.line(s,c,(x,3),(x,h),1)
    elif b in ("isles","fracture"):
        for x in range(0,w,8):
            length=int(11+(x*29%13)+min(45,m)*sin(pi*x/w))
            s.fill(sh(dark,1+.38*cos(x)),(x,2,8,length))
            s.fill(sh(c,.85),(x,4,2,length-5))
            s.fill(light,(x,8,6,2))
            if x%24==0:d.polygon(s,c,[(x,12+length),(x+5,15+length),(x,20+length)])
    elif b in ("frozen","rogue"):
        for x in range(0,w,9):
            length=9+x*23%31
            d.polygon(s,(78,151,202),[(x-3,2),(x+10,2),(x+4,length)])
            d.line(s,light,(x,3),(x+4,length))
    elif b=="magma":
        for x in range(0,w,17):
            length=13+x*3%16
            s.fill((65,38,51),(x,0,16,length))
            s.fill((107,58,64),(x,3,6,length-4))
            d.line(s,(249,81,28),(x+14,3),(x+14,length//2))
        for x in range(12,w,51):
            s.fill((49,32,44),(x-6,4,13,h))
            s.fill((87,43,38),(x-4,5,4,h))
            for y in range(15,h,19):d.line(s,(27,19,30),(x-6,y),(x+5,y+4),3)
    elif b=="ruins":
        for x in (5,w-6):
            for y in range(5,h,8):s.fill(dark,(x-5,y,10,7))
        d.arc(s,c,(1,3,w-2,66),0,3.142,6)
        for x in range(1,w,10):s.fill(c,(x,2,9,7))
    elif b in ("hive","abyss"):
        for x in range(5,w,12):
            pts=[(x,4),((x+m)//2,17+x%13),(m,40),(m+int(5*sin(x)),h)]
            d.lines(s,dark,False,pts,6)
            d.lines(s,c,False,pts,2)
            d.circle(s,light,(x,6),3)
        if b=="abyss":
            for x in range(5,w,19):
                d.lines(s,(181,91,129),False,[(x,2),(x+6,16),(x,25)],3)
    else:
        for x in range(0,w,24):
            beam((x,4),(x+12,16),3,dark)
            beam((x+12,16),(x+24,4),3,dark)
        beam((0,16),(w,16),3,dark)
        for x in (8,w-9):
            beam((x,16),(x,h),5,dark)
            for y in range(20,h,18):s.fill(p["glow"],(x-1,y,2,6))
        if b=="core":
            d.lines(s,p["glow"],False,[(8,7),(m,24),(w-9,7)],2)
    if k==CRUMBLE:
        s.fill((0,0,0,0),(0,17,w,h))
    return up(s.subsurface(s.get_bounding_rect().union(pg.Rect(0,0,w,1))))

def draw(s,g,cx,cy):
    lv=g.lv
    for y,row in enumerate(lv.tiles):
        v=y*TILE-cy
        if v>CH or v<-316:continue
        x=max(0,cx//TILE)
        while x>0 and row[x] in ONEWAYS and row[x-1]==row[x]:x-=1
        end=min(lv.w,(cx+CW)//TILE+1)
        while x<end:
            k=row[x]
            start=x
            x+=1
            if k not in ONEWAYS:continue
            while x<lv.w and row[x]==k:x+=1
            u=start*TILE-cx
            dy=0
            if lv.biome=="hive":dy=round(3*sin(g.t*3+start))
            if lv.biome=="rainforest" and any(p.alive and p.ground and abs(p.y-y*TILE)<2 and start*TILE<p.x<x*TILE for p in g.players):dy=4
            if lv.biome=="magma" and k==CRUMBLE:
                dy=int(g.sink_depth(start,y))
                s.fill((255,180,63),(u,v+dy,(x-start)*TILE,5))
            s.blit(span(lv.biome,x-start,k),(u,v+dy+(5 if k==CRUMBLE and lv.biome=="magma" else 0)))
            if lv.biome=="wreck" and k==ONEWAY and live(g,start,y):
                d.lines(s,(119,238,255),False,[(u+i,v-3-int(8*abs(sin(g.t*40+i)))) for i in range(0,(x-start)*32+1,6)],3)
    for x,y,until in getattr(g,"crystals",{}).values():
        if until:continue
        d.polygon(s,(105,226,255),[(x-cx,y-cy-21),(x-cx+12,y-cy),(x-cx,y-cy+20),(x-cx-12,y-cy)],3)

def live(g,x,y):
    return (g.t+x*.4+y)%9>7.4 and g.state=="play"
