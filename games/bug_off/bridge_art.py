"""Bridge construction and the continuous rift under it."""
from functools import lru_cache
import math
import random
import pygame as pg
import dropship
import mission_style as ms
from bridge import EDGE, LANE

d = pg.draw
INK, ICE, GOLD = ms.INK, ms.ICE, ms.GOLD
CYAN = (69, 227, 255)
GREEN = (87, 250, 149)
ORANGE = (249, 110, 36)
ROWS = (-22, 0, 22)


@lru_cache(maxsize=1)
def cliffs():
    """One wrapped strip with offset shelves fading into the abyss."""
    rng = random.Random(799)
    s = pg.Surface((EDGE*2+24, 1024))
    s.set_colorkey((255,0,255))
    s.fill((255,0,255))
    d.rect(s, (8,7,21), (12,0,EDGE*2,1024))
    for side in (-1,1):
        for level,col in enumerate(((18,15,39),(33,25,56),(54,42,75),(85,66,96),(130,99,108))):
            for y in range(0,1024,16):
                reach = 77-level*19+rng.randrange(-7,10)
                lip = 9 if level<4 else rng.randrange(3,12)
                u = 12 if side<0 else s.get_width()-12
                pts = [(u+side*lip,y),(u-side*reach,y),(u-side*(reach+6),y+10),
                       (u-side*(reach-3),y+20),(u+side*lip,y+20)]
                for offset in (0,-1024) if y>=1008 else (0,):
                    poly = [(a,b+offset) for a,b in pts]
                    d.polygon(s, col, poly)
                    d.lines(s, tuple(c*3//4 for c in col), False, poly[1:4], 3)
                    if level>=2:
                        d.line(s, tuple(c+16 for c in col),poly[0],poly[1],2)
                        d.rect(s, INK, (u-side*(reach-2),y+offset+3,3,5))
        # Broken ledges jut into the cut. Smaller, dimmer shards recede
        # toward the middle, leaving a continuous strip of darkness.
        for _ in range(155):
            depth = rng.randrange(6,69)
            u = s.get_width()//2 + side*(EDGE-depth)
            v = rng.randrange(24,1000)
            w,h = rng.randrange(5,16), rng.randrange(4,13)
            color = (121,92,105) if depth<21 else (75,56,86) if depth<42 else (40,30,62)
            d.polygon(s, (20,16,36), [(u-w,v),(u,v+h*2),(u+w,v),(u,v-h)])
            d.polygon(s, color, [(u-w,v),(u-w//2,v-h),(u+w,v-h//2),(u+w//2,v+3)])
            d.line(s,tuple(c+20 for c in color),(u-w,v),(u-w//2,v-h),2)
    return s


def fault(s, o, cx, cy, t):
    x,y = round(o.x-cx), round(o.y-cy)
    if not -165<x<s.get_width()+165:
        return
    for v in range(-(int(cy) % 1024), s.get_height(), 1024):
        s.blit(cliffs(), (x-EDGE-12,v))
    for i in range(int(cy)//23-1, int(cy+s.get_height())//23+3):
        u = x+round(39*math.sin(i*43.1+t*.3))
        v = i*23-cy+int(17*math.sin(t*.8+i))
        d.rect(s,(102,85,153) if i%5==0 else (54,46,98),(u,v,2,3))
    if not -90<y<s.get_height()+90:
        return
    count = 3 if o.done else len(o.fixed)
    for side in (-1,1):
        u = x+side*127
        ms.armor(s, u-16, y-55, 32,110,ms.STEEL)
        for j,v in enumerate(ROWS):
            d.rect(s,INK,(u-12,y+v-8,24,16))
            d.rect(s,GREEN if j<count else GOLD,(u-6,y+v-3,12,6))
        for v in (-45,45):
            ms.collar(s,u,y+v,9,GOLD)
    for v in ROWS[:count]:
        girder(s,x,y+v)
    if count == 3:
        for i in range(20):
            u=x-120+i*12
            d.rect(s, INK, (u,y-LANE,12,2*LANE))
            d.rect(s, (93,114,137), (u+1,y-29,10,58))
            d.rect(s, ICE, (u+1,y-24,2,48))
            if i%3==0:
                d.rect(s, ICE, (u,y-1,10,3))
            for v in (-31,26):
                d.rect(s, GOLD if i%2 else INK, (u,y+v,12,5))
        for side in (-1,1):
            d.rect(s,GREEN,(x+side*122-2,y-30,4,60))


def girder(s,x,y):
    d.rect(s, INK, (x-135,y-12,270,24))
    d.rect(s, (132,58,30), (x-132,y-9,264,18))
    for i in range(16):
        u = x-128+i*16
        sign = 1 if i%2 else -1
        d.line(s,GOLD,(u,y-7*sign),(u+16,y+7*sign),3)
    for v in (-9,6):
        d.rect(s, ORANGE,(x-134,y+v,268,4))
        d.rect(s, GOLD,(x-134,y+v,268,1))
    for v in (-126,-78,78,126):
        ms.armor(s,x+v-6,y-10,12,20,ms.STEEL)
        d.rect(s, INK,(x+v-2,y-2,5,5))


def draw(r,s,o,cx,cy,t):
    if o.done:
        return
    u,v = int(o.anchor[0]-cx), int(o.anchor[1]-cy)
    if not -500<u<s.get_width()+210 or not -220<v<s.get_height()+700:
        return
    n = len(o.fixed)
    active = o.phase=="inbound"
    color = ORANGE if o.paused else CYAN if active else GOLD
    if active:
        d.circle(s,color,(u,v),o.RADIUS,2)
    d.circle(s,INK,(u,v),38)
    d.circle(s,ms.DARK,(u,v),35)
    d.circle(s,color,(u,v),32,2)
    ms.armor(s,u-21,v-19,42,38,ms.STEEL)
    d.rect(s,INK,(u-16,v-14,32,22))
    for i in range(3):
        d.rect(s,GREEN if i<n else color if i==n else ms.DARK,(u-13+i*10,v-10,6,14))
    label = "RETURN TO ZONE" if o.paused else f"DEFEND  {math.ceil(o.timer)}s" if active else f"CALL BEAM {n+1}/3"
    d.rect(s,INK,(u-66,v-72,132,21),0,4)
    r.fonts.text(s,label,8,color,(u,v-62),"mc")
    if not active:
        return
    d.rect(s,INK,(u-62,v-50,124,10))
    d.rect(s,color,(u-60,v-48,round(120*(1-o.timer/o.WAIT)),6))
    if o.timer>5:
        return
    x,y = round(o.x-cx),round(o.y-cy)+ROWS[n]
    approach = max(0,(o.timer-3)/2)**2
    depart = max(0,1-o.timer)**2
    sy = y-146-round(approach*620+depart*640)
    by = y-round(65*min(1,max(0,(o.timer-1)/2))+approach*620)
    if o.timer>1:
        for side in (-1,1):
            for col,width in ((INK,5),(ICE,2)):
                d.line(s,col,(x+side*62,sy+14),(x+side*78,by),width)
    for side in (-1,1):
        dropship.plume(s,x+side*53,sy+42,t,.45+depart*.55)
    if "shuttle" not in r.cache:
        r.cache["shuttle"] = dropship.hull()
    s.blit(r.cache["shuttle"],(x-96,sy-94))
    girder(s,x,by)
    if .55<o.timer<1.05:
        for side in (-1,1):
            for i in range(10):
                a = t*12+i*7
                d.line(s,GOLD,(x+side*126,by),(x+side*126+math.cos(a)*24,by+math.sin(a)*21),2)
