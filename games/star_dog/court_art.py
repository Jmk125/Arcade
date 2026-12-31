'''Polygon scenery, cast and staged shots for the Kingdom of Catharsis.'''
from functools import lru_cache
import math
import random
import pygame as pg
import view
import twilight
from view import box,gem,flat,solid,draw_model,mix
from dream_mesh import lathe,rim,plate
from twilight import limb,oval
from flight_art import INK,ICE,GOLD,WHITE,STEEL
from catharsis import NAMES,TIPS

D=pg.draw
ORANGE=(238,123,49)
PEACH=(255,190,104)
RUST=(149,54,48)
PINK=(255,113,151)
PURPLE=(103,54,150)
DARK=(47,28,78)
MINT=(118,255,136)
RED=(255,56,74)


def ear(x,y,z,c):
    sign=1 if x>0 else -1
    m=solid([(x-sign*7,y,z-4),(x+sign*5,y-3,z-3),(x,y,z+6),(x+sign*5,y+13,z)],
            [(0,1,2),(0,1,3),(1,2,3),(0,2,3)],c)
    if c!=GOLD:
        m+=flat([(x-sign*4,y,z-4.5),(x+sign*4,y-2,z-4),(x+sign*4,y+9,z-2)],PINK)
    return m


@lru_cache(48)
def cat(expression,crowned=True,statue=False,angry=False):
    coat=GOLD if statue else ORANGE
    stripe=(185,104,37) if statue else RUST
    pale=PEACH if statue else WHITE
    m=oval(0,-9,2,16,18,13,coat)+oval(0,-12,-7,11,13,6,pale)
    for side in (-1,1):
        m+=gem(side*12,-19,0,10,8,10,coat,7)
        m+=oval(side*10,-23,-8,7,4,7,pale)
    m+=lathe(0,-6,0,[(-3,16),(3,16)],GOLD,12,True)
    m+=rim(0,-9,-16,5,GOLD,3)
    m+=oval(0,8,0,20,16,15,coat)
    for sign in (-1,1):
        m+=ear(sign*13,18,0,coat)
        for j in range(3):
            m+=flat([(sign*18,14-j*5,-8),(sign*21,10-j*5,-8),(sign*12,10-j*5,-12)],stripe)
        if angry:
            for j in range(4):
                m+=gem(sign*(19+j%2*2),8-j*5,0,7,5,7,ORANGE,4)
        x=sign*8
        if expression=="sleep" or (expression=="wink" and sign<0):
            m+=limb((x-4,9,-14),(x+4,9,-14),1,1,INK)
        else:
            m+=rim(x,10,-13,5.6,INK,1.5)+rim(x,10,-14.6,4.7,MINT,1)
            m+=gem(x,10,-16,3.5 if expression=="wide" else 1.45,4,1.3,INK,8)
            m+=gem(x-1,12,-17,1,1,1,WHITE)
            m+=limb((sign*3,13,-16),(sign*14,16,-14),1.4,.5,stripe)
        m+=oval(sign*4,4,-13,6,4,4,pale)
        for j in (-1,0,1):
            m+=limb((sign*7,4+j,-17),(sign*24,4+j*4,-16),.44,.18,WHITE)
    for j in (-1,0,1):
        m+=flat([(j*5-2,21,-10),(j*5+2,21,-10),(j*5,15-2*(j==0),-14)],stripe)
    m+=gem(0,6,-17,3,2,2,PINK,4)
    if expression=="open":
        m+=rim(0,0,-16,6,INK,2)+gem(0,-2,-18,4,2,1,PINK)
        for x in (-4,4):
            m+=gem(x,2,-18,1,2.2,1,WHITE)
    if crowned:
        m+=lathe(0,23,0,[(-1,9),(4,10)],GOLD,10,True)
        for x in (-7,0,7):
            m+=gem(x,28,-5,3,5,3,GOLD,4)
            m+=gem(x,31,-5,1.9,2,2,RED if x==0 else ICE)
    return m


@lru_cache(1)
def paw():
    m=oval(0,0,0,10,10,7,PEACH)
    m+=rim(0,-2,-7,5.2,PINK)
    for x in (-6,0,6):
        m+=oval(x,6,0,4,5,6,WHITE)+rim(x,6,-6,2.5,PINK)
    return m


@lru_cache(1)
def throne():
    m=plate(0,13,22,66,81,10,GOLD)+plate(0,13,19,57,74,7,PURPLE)
    for x in (-32,32):
        m+=box(x,13,21,4,87,5,GOLD)+gem(x,59,21,5,8,5,GOLD)
        m+=plate(x,-17,-9,9,23,37,GOLD)
    m+=plate(0,-29,-14,76,9,50,GOLD)+plate(0,-24,-12,62,6,36,(174,39,99))
    return m


@lru_cache(1)
def yarn():
    m=oval(0,0,0,7,7,7,PINK)
    for j in (-4,-2,0,2,4):
        m+=limb((-4,j-2,-5),(4,j+2,-5),.8,.8,RUST)
    return m


@lru_cache(1)
def fish():
    return (gem(0,0,0,6,3,4,ICE,6)+gem(-6,0,0,3,4,2,PINK,4)
            +gem(3,1,-2,1,1,1,INK)+gem(0,3,0,2,2,1,GOLD))


@lru_cache(1)
def mouse():
    m=gem(0,0,0,5,4,6,STEEL,8)+gem(0,-1,-5,1.5,1,1,PINK)
    for sign in (-1,1):
        m+=rim(sign*4,4,0,3,STEEL)+rim(sign*4,4,-2,2,PINK)
        m+=gem(sign*2,1,-4,1,1,1,RED)
        m+=box(sign*6,0,0,5,1,4,SILVER)
    return m


SILVER=(170,179,222)


@lru_cache(4)
def tower(kind):
    if kind==2:
        m=box(0,26,1,38,44,6,(36,134,186))
        for y in (3,49):
            m+=box(0,y,0,42,4,12,GOLD)
        for x in (-20,20):
            m+=box(x,26,0,3,46,9,STEEL)
        return m
    m=lathe(0,0,0,[(0,10),(53,10)],(174,101,67),7,True)
    for y in range(5,51,6):
        m+=box(0,y,-10,15,2,1,PEACH)
    for y in (3,48):
        m+=plate(0,y,-13,36,6,29,PURPLE)
        m+=box(0,y,-14,34,1,1,GOLD)
    if kind==1:
        m+=gem(0,58,0,10,9,10,GOLD)
        for x in (-6,6):
            m+=ear(x,62,0,GOLD)
    return m


@lru_cache(1)
def sky():
    s=pg.Surface((480,270))
    rng=random.Random(72)
    for y in range(270):
        c=mix((26,11,65),(145,57,170),y/98) if y<98 else mix((145,57,170),(255,168,86),(y-98)/42)
        s.fill(c,(0,y,480,1))
    for _ in range(190):
        s.set_at((rng.randrange(480),rng.randrange(115)),WHITE)
    for x,y,r in [(102,75,24),(373,65,13)]:
        D.circle(s,WHITE,(x,y),r)
        D.circle(s,(106,45,142),(x+r*.38,y-r*.27),r*.92)
    for j in range(2):
        for x in range(-10,490,15):
            y=rng.randrange(94+18*j,138)
            c=PURPLE if not j else DARK
            s.fill(c,(x,y,14,150-y))
            D.polygon(s,c,[(x,y),(x+7,y-16),(x+14,y)])
            s.fill(GOLD,(x+5,y+3,2,6))
    s.fill((39,24,65),(0,149,480,121))
    return s


def kingdom(s,cam,t,e=None):
    s.blit(sky(),(0,0))
    if not e:
        for i in range(14):
            d=30+(i*32-cam.z)%430
            y=135+cam.y*300/d
            D.line(s,PURPLE,(0,y),(480,y))
        for sign in (-1,1):
            D.line(s,GOLD,(240,135),(240+(sign*52-cam.x)*5,270),3)
        for j in range(7,0,-1):
            z=(int(cam.z//58)+j)*58
            for side in (-1,1):
                kind=(z//58+side)%3
                x=side*82
                draw_model(s,cam,tower(kind),x,0,z)
                if kind==2:
                    for k in range(2):
                        draw_model(s,cam,fish(),x+10*math.sin(t+k*3),18+k*16,z-8)
                else:
                    draw_model(s,cam,cat("normal",False,True),x,68,z,scale=.65)
        return

@lru_cache(2)
def carton(opened):
    m=plate(0,0,-10,29,25,23,(188,111,58))
    m+=box(0,0,-11,4,24,1,PEACH)+box(8,-4,-11,8,6,1,WHITE)
    if opened:
        m+=box(0,12,0,26,1,19,INK)
    return m


@lru_cache(1)
def hair():
    m=gem(0,0,0,8,8,8,(102,49,48),7)
    for j in range(7):
        m+=gem(math.sin(j)*5,math.cos(j)*5,-3,3,3,3,(163,80,57))
    return m


def feline(s,cam,x,y,z,t,expression,crown=True,angry=False,yaw=0,scale=1):
    prev=(x+10*scale,y-18*scale,z+4*scale)
    for i in range(7):
        nxt=(x+(17+i*2.3+math.sin(i*.65+t*4)*4)*scale,y+(-23+i*5)*scale,z+3*scale)
        draw_model(s,cam,limb(prev,nxt,3*scale,3*scale,ORANGE if i%2 else RUST),0,0,0)
        prev=nxt
    draw_model(s,cam,cat(expression,crown,False,angry),x,y,z,yaw=yaw,scale=scale)


def intro(app):
    e=app.world.encounter
    t=e.clock
    cam=view.Camera()
    cam.y=1+37*min(1,t/3)
    cam.z=-106+20*min(1,t/6)
    s=app.screen
    s.blit(sky(),(0,0))
    draw_model(s,cam,throne(),0,30,0)
    feline(s,cam,0,30+math.sin(t*3)*.4,0,t,"sleep" if t<5.7 else "wink" if t<6.65 else "normal")
    app.panel((0,213,480,57),237)
    line=next(text for end,text in [(1.9,"BAXTER   /   Lucy. Please don't."),(3.2,"LUCY   /   ..."),
        (5.7,"BAXTER   /   Seriously. Don't."),(6.65,"LUCY   /   WOOF!"),(99,"SIR WHISKERS   /   How profoundly irritating.")] if t<end)
    app.text(line,22,WHITE,(240,238))
    app.text("THE ROYAL COURT",18,GOLD,(240,14))


def ending(app):
    t=app.world.end_wait
    s=app.screen
    cam=view.Camera()
    cam.y=27
    cam.z=-94
    if t<7:
        s.blit(sky(),(0,0))
        draw_model(s,cam,throne(),0,31,30)
        fall=min(1,t*1.65,max(0,3.2-t))
        walk=max(0,t-4)
        x=-max(0,walk-.84)*35
        y=30-fall*18-5*math.sin(min(1,max(0,t-3))*math.pi)
        draw_model(s,cam,cat("sleep" if fall else "normal",False),x,y,0,roll=fall*1.52,
                   pitch=.3*math.sin(min(1,max(0,t-3))*math.pi),yaw=-min(1,walk))
        draw_model(s,cam,box(0,0,0,16,22,15,STEEL),32,12,0)
        f=max(0,t-4.75)
        if f<.7:
            draw_model(s,cam,lathe(0,0,0,[(-7,4),(-3,7),(4,4),(8,5)],ICE,9,True),
                       32+f*26,31-48*f*f,-3,roll=f*4)
        else:
            for j in range(10):
                draw_model(s,cam,gem(0,0,0,2,2,2,ICE),49+math.cos(j*4)*9,3,-4+j)
        if 2.45<t<4.35:
            reach=math.sin((t-2.45)*math.pi/1.9)
            for side in (-1,1):
                draw_model(s,cam,limb((x+side*9,21,-9),(x+side*15,12,-12-19*reach),4,3,PEACH),0,0,0)
        if 3.8<t<5:
            draw_model(s,cam,limb((x,19,0),(31,31,-3),3,2,ORANGE),0,0,0)
            draw_model(s,cam,paw(),31,31,-4,scale=.5)
        line="LUCY   /   I DID IT!" if t<3 else "BAXTER   /   Wait a second..." if t<5 else "SIR WHISKERS   /   Oops."
    else:
        twilight.epilogue(app)
        s.fill((25,21,50),(305,0,158,115))
        s.blit(twilight.sky(),(312,0),(256,0,143,106))
        s.set_clip((312,0,142,106))
        draw_model(s,cam,cat("normal",False),44,44,0,scale=.61)
        s.set_clip(None)
        s.fill(STEEL,(302,106,162,9))
        line="BAXTER   /   He does that every night."
    s.fill(INK,(0,213,480,57))
    app.text(line,22,WHITE,(240,238))
