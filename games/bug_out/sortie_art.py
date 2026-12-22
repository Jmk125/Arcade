"""Pixel art for the field encounters. Static hulls are drawn once at half resolution."""
from functools import lru_cache
from math import sin, cos
import pygame as pg
import art
from defs import WEAPONS, CW
from art import INK, S, up, outline

d=pg.draw
STEEL=(82,110,145)
EDGE=(168,204,221)
DARK=(36,45,73)
RED=(250,68,72)
GOLD=(255,198,62)
ICE=(85,248,255)
WHITE=(255,255,235)


def panel(s,rect,base,edge=EDGE):
    x,y,w,h=rect
    s.fill(INK,rect)
    s.fill(base,(x+1,y+1,w-2,h-2))
    s.fill(edge,(x+2,y+1,w-4,1))
    s.fill(DARK,(x+1,y+h-3,w-2,2))


@lru_cache(None)
def case(drop,hurt):
    s=S(22,18)
    tint=WEAPONS[drop]["cap"] if drop in WEAPONS else {"+":(255,91,130),"W":ICE,"U":GOLD}.get(drop,GOLD)
    panel(s,(6,0,10,5),STEEL)
    panel(s,(0,3,22,15),STEEL)
    for x in (1,17):
        panel(s,(x,2,4,16),DARK)
        for y in (4,12):
            s.fill(tint,(x,y,4,2))
    s.fill(INK,(5,5,12,11))
    # Stencil the actual drop code onto the front plate.
    s.fill(tint,(6,6,10,9))
    s.blit(pg.transform.scale(art.capsule(drop,0).subsurface((12,6,10,14)),(5,7)),(9,7))
    if hurt:s.fill((145,145,145,0),special_flags=pg.BLEND_RGB_ADD)
    return up(outline(s))


@lru_cache(None)
def chassis():
    s=S(61,27)
    for x in (9,23,37,51):
        for r,c in ((7,INK),(6,DARK),(4,STEEL),(2,INK)):
            d.circle(s,c,(x,20),r)
        s.fill(EDGE,(x-2,17,4,1))
    d.polygon(s,INK,[(1,7),(36,7),(38,0),(48,0),(59,11),(60,18),(1,18)])
    d.polygon(s,(69,121,106),[(2,9),(35,9),(39,2),(47,2),(57,11),(58,16),(2,16)])
    d.polygon(s,ICE,[(40,3),(46,3),(51,8),(37,8)])
    d.line(s,WHITE,(41,3),(46,3))
    for x in (4,14,24,34,44):
        panel(s,(x,10,10,7),(73,117,98),(158,193,134))
        s.fill(GOLD,(x+3,13,4,1))
    for x in (1,55):
        s.fill(INK,(x,11,5,6))
        s.fill(RED if x==1 else WHITE,(x+1,12,3,2))
    for x in range(6,30,3):
        s.fill(INK,(x,8,2,3))
    return up(outline(s))


@lru_cache(None)
def ship():
    s=S(99,42)
    for x in (12,71):
        panel(s,(x,25,16,12),STEEL)
        panel(s,(x+2,34,12,5),DARK)
        s.fill(ICE,(x+4,37,8,2))
    d.polygon(s,DARK,[(0,22),(11,14),(28,12),(38,3),(60,3),(70,12),(91,16),(98,23),(85,29),(15,29)])
    for x in (5,66):
        panel(s,(x,16,28,10),(103,76,139),(195,150,202))
        for j in range(5):
            s.fill(INK,(x+3+j*5,19,3,4))
            s.fill(RED,(x+3+j*5,20,3,1))
    for x in (31,57):
        panel(s,(x,10,11,23),(135,88,133))
        for y in range(13,30,5):
            s.fill(INK,(x+2,y,7,2))
    panel(s,(40,14,19,22),DARK)
    s.fill(INK,(43,16,13,19))
    for y in range(17,35,4):
        s.fill(RED,(44,y,2,1))
        s.fill(RED,(53,y,2,1))
    d.polygon(s,(160,112,173),[(33,12),(40,1),(58,1),(65,12)])
    d.polygon(s,INK,[(37,10),(42,3),(56,3),(61,10)])
    for x in (42,48,54):
        s.fill(GOLD,(x,5,4,4))
    return up(outline(s))


def tag(s,f,x,y,msg,c=GOLD):
    w=8*len(msg)+12
    s.fill(INK,(x-w//2,y,w,16))
    f.text(s,msg,8,c,(x,y+4),"tc",shadow=False)


def scenery(s,g,cx,cy,f):
    if g.site:return
    for z in g.sections:
        x,y=int(z.x-cx),int(z.y-cy)
        if x>CW or z.end<cx:continue
        t=max(0,z.age)
        if z.kind=="transport" and 0<=z.age<5.5:
            h=max(0,1-t/1.4,(t-3.8)/1.5)
            u,v=x+545+int(110*h),y-91-int(440*h*h)+int(4*sin(t*6))
            for dx in (-59,59):
                for w,c in ((11,(45,164,240)),(6,ICE),(3,WHITE)):
                    d.polygon(s,c,[(u+dx-w,v+24),(u+dx+w,v+24),(u+dx,v+42+int(9*sin(43*t))+w)])
            s.blit(ship(),(u-100,v-44))
            if h<.04:
                d.polygon(s,DARK,[(u-16,v+25),(u+16,v+25),(u+28,y),(u-28,y)])
                for j in range(5):
                    s.fill(STEEL,(u-15-j*2,v+33+11*j,30+j*4,3))
            if t<1.4:tag(s,f,x+500,y-55,"DROP INBOUND",RED)
        elif z.kind=="fortress":
            for i in range(6):
                u=x+350+i*63
                h=45+(i*17)%36 if z.down else 235
                panel(s,(u,y-h,64,h),DARK,STEEL)
                for j in range(18,h-16,44):
                    panel(s,(u+7,y-j-22,50,25),(48,62,93),STEEL)
                    for k in range(4):
                        s.fill(INK,(u+13+k*10,y-j-16,6,11))
                if not z.down:
                    panel(s,(u+9,y-h-16,45,18),STEEL)
                    s.fill(RED,(u+16,y-h-12,30,4))
            if not z.down and z.age>=0:
                count=sum(not e.dead and e.role=="node" for e in z.units)
                tag(s,f,x+495,y-278,"BREAK NODES  "+str(3-count)+"/3")
        elif z.kind=="collapse":
            for i in range(3):
                u=x+(6+i*5)*32
                target=y-(3,6,3)[i]*32
                a=min(1,max(0,(t-.8-i*.42)/.55))
                v=int(target-182*(1-a*a))
                # Fractured gantries mark where the upper walkway used to be.
                for off in (26,130):
                    mast=u+off
                    top=int(v+22) if a<1 else y-(26+off%23)
                    s.fill(INK,(mast-8,top,16,y-top))
                    s.fill(STEEL,(mast-6,top,12,y-top))
                    for yy in range(y-15,top,-20):
                        s.fill(DARK,(mast-4,yy,8,11))
                        s.fill(RED if a<1 and int(t*10)%2 else GOLD,(mast-4,yy,8,3))
                    panel(s,(mast-14,y-18,28,18),STEEL)
                if a<1:
                    for off in (23,137):
                        d.line(s,INK,(u+off,0),(u+off,v),6)
                        d.line(s,STEEL,(u+off,0),(u+off,v),2)
                    panel(s,(u,v,160,24),DARK)
                    for k in range(10):
                        d.line(s,GOLD,(u+8+k*15,v+6),(u+2+k*15,v+15),5)
            if t<2.2:tag(s,f,x+420,y-53,"SUPPORT FAILURE",RED)
        elif z.kind=="warden":
            u=x+796
            if not z.down:
                panel(s,(u-30,y-59,60,59),DARK)
                for off in (-20,0,20):s.fill(RED,(u+off-2,y-48,5,41))
                tag(s,f,u,y-62,"LOCKED",RED)


def warden(s,e,x,y,t,f):
    flip=e.face
    # Scalloped plates and two forward scythes frame the charged eye.
    for i in (-1,1):
        u=x+38*i
        v=y-41+int(6*sin(8*t+i))
        d.lines(s,INK,False,[(x,y-53),(u,v-24),(u+10*i,v),(u-6*i,v+16)],12)
        d.lines(s,GOLD,False,[(x,y-53),(u,v-24),(u+10*i,v),(u-6*i,v+16)],6)
    img=art.cached(("warden",flip,bool(e.hurt)),lambda:pg.transform.scale(
        art.enemy("brute",1,flip,e.hurt>0),(90,80)))
    s.blit(img,(x-45,y-80))
    for r,c in ((12,INK),(9,RED),(5,WHITE if e.state==1 else GOLD)):
        d.circle(s,c,(x+flip*13,y-44),r)
    if e.state==1:
        for i in range(5):
            u=x+flip*(64+i*30)
            d.lines(s,RED,False,[(u,y-26),(u+flip*9,y-18),(u,y-10)],4)
    tag(s,f,x,y-112,"VAULT WARDEN")
    s.fill(INK,(x-50,y-95,100,8))
    s.fill(RED,(x-48,y-93,int(96*e.hp/e.mhp),4))


def vehicle(s,g,cx,cy,f):
    r=g.rover
    if not r or r.done or g.site:return
    x,y=round(r.x-cx),round(r.y-cy)
    if not -70<x<CW+70:return
    s.blit(chassis(),(x-63,y-58))
    for dx in (-42,-14,14,42):
        a=r.x/13
        d.line(s,EDGE,(x+dx-5*cos(a),y-14-5*sin(a)),(x+dx+5*cos(a),y-14+5*sin(a)),3)
    u,v=x+48*cos(r.aim),y-48+48*sin(r.aim)
    for w,c in ((15,INK),(9,STEEL),(3,EDGE)):
        d.line(s,c,(x,y-48),(u,v),w)
    for radius,c in ((19,INK),(15,STEEL),(9,DARK),(5,RED if r.inv>0 else ICE)):
        d.circle(s,c,(x,y-48),radius)
    if r.flash>0:d.circle(s,GOLD,(u,v),10)
    if r.moving:
        for i in range(6):
            q=(g.t*2.6+i/6)%1
            d.circle(s,(145,135,118),(x-48-q*53,y-4-q*18-4*sin(i)),int(5*(1-q)))
    if not r.crew:
        tag(s,f,max(108,min(CW-108,x)),y-106,"DOWN + LOCK TO BOARD",ICE)
    else:
        driver,gunner=r.crew[0].i+1,r.crew[-1].i+1
        label=f"P{driver} DRIVE   P{gunner} GUN" if driver!=gunner else f"P{driver} DRIVE + FIRE"
        tag(s,f,max(100,min(CW-100,x)),y-121,label,ICE)
        for i in range(8):s.fill(GOLD if i<r.hp else DARK,(x-43+11*i,y-99,9,5))
        tag(s,f,CW//2,505,"JUMP EXIT" + ("    DOWN + LOCK JOIN" if g.run.n==2 and len(r.crew)==1 else ""))
