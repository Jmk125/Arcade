'''Projected scenery and keyed boss sprites for Lucy's dreams.'''
import math
import random
from functools import lru_cache
import pygame as pg
import view
import dream_mesh
import twilight
import court_art
from flight_art import INK,ICE,GOLD,WHITE,STEEL
from dreams import STAGES

D=pg.draw
RED=(253,65,59)
PINK=(255,108,186)
MINT=(124,255,160)
VIOLET=(155,105,249)
ACCENT=[ICE,ICE,(246,166,77),RED,GOLD,MINT]


@lru_cache(6)
def sky(n):
    s=pg.Surface((480,270))
    rng=random.Random(n)
    top,low=[None,((22,39,105),(172,237,255)),((12,7,35),(65,33,84)),
             ((51,12,48),(250,107,41)),((31,38,80),(237,172,105)),((5,13,41),(20,68,116))][n]
    for y in range(270):
        s.fill(view.mix(top,low,y/(270 if n in (2,5) else 143)),(0,y,480,1))
    for j in range(410):
        x,y=rng.randrange(480),rng.randrange(270)
        s.fill(view.mix(WHITE,low,rng.random()),(x,y,1+(j%21==0),1))
    if n in (2,5):
        x,y,r=(394,77,58) if n==2 else (90,177,99)
        for i in range(r,-1,-1):
            D.circle(s,view.mix((254,146,87) if n==2 else ICE,top,(1-i/r)**.4),(x,y),i)
        for j in range(27):
            v=rng.randrange(-r+3,r-3)
            w=int(math.sqrt(r*r-v*v))
            s.fill(view.mix(top,ACCENT[n],rng.random()*.42),(x-w,y+v,w+rng.randrange(w),rng.randrange(1,4)))
        D.arc(s,ACCENT[n],(x-r-36,y-21,2*r+72,45),3.1,6.28,2)
        return s
    D.circle(s,(255,223,144) if n!=1 else WHITE,(357,74),26)
    for j in range(3):
        for x in range(-60,540,52):
            y=rng.randrange(48+j*30,108+j*17)
            col=view.mix(low,top,.4+j*.21)
            D.polygon(s,col,[(x-74,157),(x,y),(x+65,157)])
            D.polygon(s,view.mix(col,INK,.28),[(x,y),(x+65,157),(x+9,157)])
            if n!=4:
                D.polygon(s,WHITE if n==1 else RED,[(x-18,y+25),(x,y),(x+17,y+22),(x+5,y+17),(x,y+26),(x-5,y+16)])
            else:
                for k in range(6):
                    s.fill(col,(x-k*5,y+k*6,12+k*10,8))
    return s


def landscape(s,cam,n,t):
    if n==13:
        import yard_art
        return yard_art.space(s,t*.035,135)
    if n==12:
        import mirage_art
        return mirage_art.desert(s,0,135,t)
    if n==11:
        import storm_art
        return storm_art.ocean(s,0,140,t,True)
    if n==10:
        import yard_art
        return yard_art.space(s,0,135)
    if n==9:
        import neon_art
        return neon_art.approach(s,cam,t)
    if n==8:
        import cloud_art
        return cloud_art.approach(s,cam,t)
    if n==7:
        return court_art.kingdom(s,cam,t)
    if n==6:
        return twilight.landscape(s,cam,t)
    s.blit(sky(n),(0,0))
    if n not in (2,5):
        ground={1:(166,218,244),3:(70,30,49),4:(162,103,68)}[n]
        s.fill(ground,(0,150,480,120))
        for i in range(22):
            d=10+(i*22-cam.z)%484
            y=135+cam.y*300/d
            if y>275:
                continue
            D.line(s,view.mix(ground,INK,.18),(0,y),(480,y))
            if n==3:
                for sign in (-1,1):
                    x=240+(sign*38-cam.x)*300/d
                    D.line(s,GOLD,(x,y),(x+sign*1900/d,y+2),max(1,int(500/d)))
        for sign in (-1,1):
            pts=[]
            for d in range(view.FAR,8,-10):
                x=240+(sign*48+math.sin((cam.z+d)*.024)*13-cam.x)*300/d
                pts.append((x,135+cam.y*300/d))
            D.lines(s,(255,133,24) if n==3 else view.mix(ground,INK,.27),False,pts,7)
    if n in (1,3,4):
        for j in range(44):
            d=18+(j*57-cam.z)%448
            k=300/d
            x=240+((j*157)%220-110-cam.x)*k
            y=135+cam.y*k
            if y>270 or not -40<x<520:
                continue
            c={1:(217,247,255),3:(255,152,49),4:(203,145,86)}[n]
            D.polygon(s,c,[(x-5*k,y),(x,y-k),(x+9*k,y),(x+2*k,y+1)])
            if n==3:
                D.line(s,RED,(x,y),(x+8*k,y-4*k),2)
                D.circle(s,GOLD,(x,y-18*k*((t+j*.31)%1)),max(1,int(k)))
    dream_mesh.scenery(s,cam,n,t)
    for j in range(100 if n in (1,2,5) else 52):
        z=cam.z+(j*117-cam.z)%455
        x=(j*133%300)-150
        y=j*61%120-30
        p=cam.project(x,y,z)
        if not p:
            continue
        u,v,k=p
        if n==1:
            u=(u+t*12)%480
            v=(v+t*52)%270
            D.line(s,WHITE,(u,v),(u-1,v+2))
        elif n in (2,5):
            D.line(s,STEEL,(u,v),(u+(u-240)*.024,v+(v-135)*.024))
        elif n==3:
            s.fill(GOLD,(u,v-int(t*17)%40,2,2))


@lru_cache(16)
def obstacle(n,kind,height):
    if kind=="tree":
        model=[]
        for j in range(4):
            model+=view.box(0,height*(j+.5)/4,0,11,height/4,11,view.mix(INK,ACCENT[n],.32+j*.09))
            model+=view.box(0,height*j/4,0,13,2,13,ACCENT[n])
        return model+view.gem(0,height,0,10,10,10,ACCENT[n])
    if kind=="arch":
        steel=(171,117,74) if n==4 else (66,80,132)
        m=view.box(0,35,0,52,8,7,steel)
        for side in (-21,21):
            m+=view.box(side,16,0,10,32,9,steel)
            for y in range(2,37,7):
                m+=view.box(side,y,-5,10,2,2,ACCENT[n])
        return m+view.box(0,32,-4,32,1,1,ACCENT[n])
    return view.gem(0,0,0,6,5,6,RED,8)+view.gem(0,0,-2,4,4,5,GOLD,7)


def menu(app):
    n=app.i
    s=app.screen
    if n:
        landscape(s,app.cam,n,app.t)
    else:
        app.scenery.draw(s,app.cam)
    app.panel((8,6,464,39),226)
    app.text("DREAM ROUTE",28,GOLD,(21,26),"midleft")
    app.text("SELECT A MISSION",18,ICE,(458,26),"midright")
    for j,(title,name,_) in enumerate(STAGES):
        y=59+j*23
        app.panel((12,y-12,210,26),237 if n==j else 170)
        if n==j:
            s.fill(GOLD,(13,y-9,4,19))
        app.text("%02d  %s"%(j+1,title),16,GOLD if j==n else WHITE,(25,y+1),"midleft")
    app.panel((232,154,239,73),227)
    app.text(STAGES[n][1],22,ICE if n>=6 else ACCENT[n],(244,169),"midleft")
    app.wrap(STAGES[n][2],16,WHITE,244,184,213)
    app.text("UP / DOWN    A  LAUNCH    B  BACK",18,WHITE,(240,248))
