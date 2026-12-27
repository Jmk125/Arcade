"""Detention compound, officer sprites and squad decryptor."""
from functools import lru_cache
from math import ceil, sin, cos, tau
from world_depth import place
import pygame as pg
import mission_style as ms
from field_art import plate, tag, INK, RIM, STEEL, WHITE, GOLD, ICE, HOT, LIME
import dropship

d=pg.draw
FLOOR=(46,61,78)
DARK=(20,31,46)
EDGE=(96,121,141)


@lru_cache(None)
def officer(i,step=0):
    """Dress uniform, gold epaulettes, service ribbons and peaked cap."""
    s=pg.Surface((18,23),pg.SRCALPHA)
    skin,tone=[((251,187,129),(178,102,65)),((184,115,77),(121,66,52)),((255,208,158),(197,129,95))][i]
    coat=[(59,112,98),(63,99,155),(116,130,87)][i]
    def b(x,y,w,h,c):s.fill(c,(x,y,w,h))
    for j,x in enumerate((5,10)):
        y=16+int(step==j+1)
        b(x-1,y,5,6,INK);b(x,y,3,4,RIM);b(x,y+4,4,1,EDGE)
    b(2,10,14,8,INK);b(4,10,10,9,INK);b(5,11,8,6,coat)
    for x in (2,13):
        b(x,11,3,5,coat);b(x,11,3,1,GOLD);b(x,15,3,1,GOLD);b(x,16,3,2,skin)
    b(7,11,4,2,WHITE);b(8,12,2,4,INK);b(10,13,3,1,HOT)
    b(10,14,2,1,ICE);b(8,17,2,1,GOLD)
    b(3,4,12,6,INK);b(5,5,8,6,tone);b(5,6,8,4,skin)
    b(3,7,2,2,tone);b(13,7,2,2,tone)
    for x in (6,10):b(x,7,2,1,INK)
    b(8,9,2,1,tone)
    b(2,1,14,4,INK);b(4,0,10,6,INK);b(3,2,12,2,coat)
    b(5,1,8,1,EDGE);b(4,4,10,1,GOLD);b(8,2,2,2,GOLD)
    b(8,2,1,1,WHITE);b(5,5,8,1,INK)
    return pg.transform.scale(s,(36,46))


@lru_cache(1)
def platform():
    s=pg.Surface((368,248),pg.SRCALPHA)
    for m,c in [(0,INK),(4,EDGE),(8,DARK),(13,FLOOR)]:
        a,b=367-m,239-m
        d.polygon(s,c,[(m,24),(24,m),(343,m),(a,24),(a,215),(343,b),(24,b),(m,215)])
    for x in range(22,350,36):
        for y in range(18,228,35):
            s.fill(DARK,(x,y,34,33))
            s.fill((58,74,90),(x+1,y+1,32,30))
            s.fill(RIM,(x+1,y+2,32,26))
            s.fill(EDGE,(x+3,y+3,2,2))
    for x in (11,357):
        for i in range(6):
            plate(s,x,34+34*i,12,26,STEEL)
            s.fill(INK,(x-3,26+34*i,6,11))
    for x in (40,254):
        for y in (8,231):
            for j in range(6):
                u=x+j*12
                d.polygon(s,GOLD,[(u,y+3),(u+5,y-3),(u+11,y-3),(u+6,y+3)])
    for x in (76,184,292):
        d.lines(s,INK,False,[(x,97),(x,170),(184,170)],7)
        d.lines(s,EDGE,False,[(x,97),(x,170),(184,170)],2)
    for rad,c in [(51,INK),(48,STEEL),(45,DARK),(38,FLOOR)]:
        d.circle(s,c,(184,172),rad)
    for i in range(12):
        a=tau*i/12
        d.arc(s,GOLD,(141,129,86,86),a,a+.29,4)
    for x in (169,192):s.fill(STEEL,(x,154,7,36))
    s.fill(STEEL,(174,168,22,7))
    return s


def cell(r,s,x,y,i,age,active,t):
    c=LIME if age>=0 else ICE if active else HOT
    plate(s,x,y,90,85,EDGE)
    ms.armor(s, x-44, y-41, 88, 82, RIM)
    s.fill(INK,(x-36,y-35,72,70))
    s.fill((22,44,60),(x-30,y-28,60,54))
    for j in range(6):s.fill(RIM,(x-29,y-27+10*j,58,1))
    for side in (-1,1):
        a=x+side*39
        plate(s,a,y,12,74,STEEL)
        for j in (-25,0,25):
            s.fill(DARK,(a-4,y+j-8,8,16))
            s.fill(c,(a-2,y+j-5,4,10))
        for j in (-38,38):
            plate(s,a,y+j,16,10,RIM)
            ms.armor(s, a-7, y+j-4, 14, 8, STEEL)
            s.fill(INK, (a-2,y+j-2,4,4))
        for j in (-14,11):
            s.fill(GOLD, (a-3,y+j,6,3))
    plate(s,x,y-37,62,14,RIM)
    r.fonts.text(s,f"CELL 0{i+1}",8,WHITE,(x,y-37),"mc")
    if age<.44:s.blit(officer(i),(x-18,y-25))
    open_by=min(1,max(0,age/.44))
    for side in (-1,1):
        for j in (0,1,2):
            a=x+round(side*(16+j*6+(2-j)*6*open_by))
            s.fill(INK,(a-2,y-28,5,57))
            s.fill(STEEL,(a-1,y-28,2,57))
    if age<0:
        for j in (-23,-16,18):
            d.line(s,c,(x-30,y+j),(x+30,y+j),1)
        plate(s,x,y+34,45,13,DARK)
        if active:
            for j in range(7):
                s.fill(ICE,(x-16+5*j,y+31,3,2+int(4*(1+sin(t*8+j)))))
        else:
            d.rect(s,GOLD,(x-4,y+29,9,8),2)
            s.fill(GOLD,(x-6,y+33,13,6))
            s.fill(INK,(x,y+34,2,4))
    else:
        s.fill(LIME,(x-24,y+33,48,3))


def pad(r,s,x,y,o,t):
    s.blit(platform(),(x-184,y-120))
    for i in range(3):
        age=5 if o is None else o.clock-o.opened[i] if i in o.opened else -1
        place(r, y - 48, cell, r,s,x+(i-1)*108,y-48,i,age,o is not None and o.active==i,t)
    for dx in (-161,161):
        for dy in (-99,99):
            d.circle(s,INK,(x+dx,y+dy),6)
            d.circle(s,ICE if o else LIME,(x+dx,y+dy),3)
    tag(r,s,x-105,y+91,"DET / 07",STEEL)
    tag(r,s,x+105,y+91,"CLEAR" if not o else f"FREE {len(o.opened)}/3",LIME if not o or o.opened else GOLD)


def shuttle(s,x,y,t,fly=False):
    for side in (-1,1):
        a=x+side*46
        d.polygon(s,INK,[(x,y-32),(x+side*69,y+5),(x+side*64,y+24),(x,y+14)])
        d.polygon(s,STEEL,[(x,y-24),(x+side*63,y+6),(x+side*61,y+18),(x,y+9)])
        if fly:dropship.plume(s,a,y+18,t,scale=.53)
        plate(s,a,y,19,43,RIM)
        plate(s,a,y-6,21,12,WHITE)
        s.fill(GOLD,(a-9,y+6,18,6))
    plate(s,x,y-5,48,65,STEEL)
    plate(s,x,y-24,36,18,ICE)
    s.fill(INK,(x-15,y-5,30,33))
    if not fly:
        for j in range(4):plate(s,x,y+21+5*j,28+j*3,4,EDGE)
    else:plate(s,x,y+10,28,28,RIM)


def cleared(r,s,x,y,t,age):
    x,y=round(x),round(y)
    pad(r,s,x,y,None,t)
    if age<3:place(r, float("inf"), shuttle, s,x,y+44-round(age**2*126),t,True)


def draw(r,s,o,cx,cy,t):
    x,y=round(o.x-cx),round(o.y-cy)
    if not s.get_rect().inflate(410,580).collidepoint(x,y):return
    pad(r,s,x,y,o,t)
    py=y+52
    if o.phase in ("drop","decrypt","evac"):
        a,b=o.points()[0]
        d.circle(s,HOT if o.paused else ICE,(round(a-cx),round(b-cy)),o.RADIUS,2)
    if o.phase=="call":
        plate(s,x,py,29,34,RIM)
        plate(s,x,py-7,24,15,ICE)
        for j in range(3):d.arc(s,ICE,(x-13-j*6,py-31-j*6,26+j*12,26+j*12),.8,2.34,2)
    if o.phase in ("drop","collect"):
        a=py-round(95*min(o.left,2.5)**2)
        if o.phase=="collect":a-=round(3*sin(t*4))
        d.circle(s,GOLD,(x,py),28,2)
        if o.left<2.5:
            if o.phase=="drop":
                for j in (-14,14):dropship.plume(s,x+j,a+12,t,scale=.27)
            plate(s,x,a,47,34,STEEL)
            plate(s,x,a,36,22,DARK)
            for j in (-18,18):s.fill(GOLD,(x+j-3,a-15,6,31))
            d.circle(s,ICE,(x-7,a),6,3)
            s.fill(ICE,(x-2,a-1,14,3));s.fill(ICE,(x+8,a,3,5))
    if o.phase=="evac":
        place(r, float("inf"), shuttle, s,x,y+44-round(60*min(o.left,3)**2),t,True)
    if o.phase=="board":place(r, y+44, shuttle, s,x,y+44,t)
    for i,start in o.opened.items():
        age=o.clock-start
        if age<.44:continue
        u=min(1,(age-.44)/1.1)
        a=x+round((i-1)*108*(1-u)+(-1 if i==0 else 1)*(99 if i!=2 else 139)*u)
        b=y-48+round(99*u)
        v=0
        if o.phase=="board":
            v=min(1,max(0,(o.BOARD-o.left-i*.66)/1.35))
            a=round(a+(x-a)*min(1,v*1.35))
            b=round(b+26*sin(v*3.14)-5*v)
        if v<1:
            step=1+int(t*9)%2 if u<1 or v else 0
            img=officer(i,step)
            if v>.75:img=pg.transform.scale_by(img,1-(v-.75)*2.9)
            place(r, b, s.blit, img,img.get_rect(center=(a,b)))


def progress(r,s,o,cx,cy,t):
    x,y=round(o.x-cx),round(o.y-cy)
    if not s.get_rect().inflate(500,420).collidepoint(x,y):return
    if o.phase in ("drop","decrypt","evac"):
        a,b=o.points()[0]
        seconds={"drop":o.DROP,"decrypt":o.UNLOCK,"evac":o.EVAC}[o.phase]
        label={"drop":"DROP ETA","evac":"EVAC ETA","decrypt":"DECRYPT"}[o.phase]
        c=HOT if o.paused else ICE
        label="RETURN TO ZONE" if o.paused else f"{label}  {ceil(o.left)}s"
        a,b=round(a-cx),round(b-cy)
        a=max(76,min(s.get_width()-76,a))
        b=max(24,min(s.get_height()-38,b-65))
        tag(r,s,a,b,label,c)
        s.fill(INK,(a-71,b+8,142,11))
        s.fill(RIM,(a-68,b+10,136,6))
        s.fill(c,(a-68,b+10,round(136*(1-o.left/seconds)),6))
    elif o.phase=="ready":
        for i in range(3):
            if i not in o.opened:
                a=x+(i-1)*108
                d.lines(s,GOLD,False,[(a-7,y+8),(a,y+2),(a+7,y+8)],3)
    else:
        label={"call":"CALL DECRYPTOR","collect":"TAKE DECRYPTOR","board":"BOARDING"}[o.phase]
        tag(r,s,x,y+94,label,ICE)
