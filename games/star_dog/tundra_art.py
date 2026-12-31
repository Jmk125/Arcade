"""Faceted glacier walls, moving powder fronts and wing icing."""
from functools import lru_cache
import math
import pygame as pg
import dream_art, dream_mesh, tundra, view
from view import box, gem, flat, mix, draw_model as draw
from flight_art import GOLD, WHITE, ICE, INK

SNOW=(222,248,255)
BLUE=(49,126,196)
DEEP=(34,65,128)
STEP=48


@lru_cache(160)
def valley(i):
    z=i*STEP
    m=[]
    for sign in (-1,1):
        def edge(j):
            d=j*STEP
            fade=max(0,min(1,(d-tundra.START+360)/600,(tundra.END+360-d)/600))
            x=89+10*(1+math.sin(j*.91+sign))+110*(1-fade)
            peak=fade*(138+49*math.sin(j*1.53+sign)+24*math.sin(j*.62))
            return [(sign*u,y,d-z) for u,y in ((x,0),(x+11,peak*.2),(x+29,peak*.56),
                                                 (x+45,peak*.76),(x+71,peak))]
        a,b=edge(i),edge(i+1)
        for k,col in enumerate((SNOW,BLUE,DEEP,SNOW)):
            m+=flat([a[k],b[k],b[k+1]],col)
            m+=flat([a[k],a[k+1],b[k+1]],mix(col,ICE,.23))
        for j in range(3):
            x=sign*(14+j*30+9*math.sin(i*5+j))
            m+=flat([(x,.16,0),(x+5,.16,20),(x-2,.16,STEP)],(117,197,234))
    m+=flat([(-220,0,0),(220,0,0),(220,0,STEP),(-220,0,STEP)],(190,227,248))
    return m


@lru_cache(6)
def spire(i):
    h=89+i*7
    lathe=dream_mesh.lathe
    m=lathe(0,0,0,[(0,19),(8,14),(h-17,13),(h,4)],BLUE,7,True)
    m+=lathe(0,0,0,[(h-24,14),(h-18,15),(h+5,1)],SNOW,7,True)
    for j in range(4):
        x=-9+6*j
        y=18+(i*23+j*17)%43
        m+=gem(x,y,-12+abs(x)*.26,1.6,15,2,ICE if j%2 else SNOW)
    m+=lathe(0,0,0,[(0,20),(5,17),(10,14)],SNOW,7,True)
    return m


@lru_cache(2)
def bridge(high):
    y=48 if high else 25
    m=box(0,y,0,232,30 if high else 14,21,BLUE)
    m+=box(0,64 if high else 32,0,236,4,24,SNOW)
    for j in range(-11,12):
        x=j*10
        m+=gem(x,y,-11,7,14 if high else 7,4,ICE if j%3 else DEEP)
        m+=gem(x,32 if high else 18,-7,3,3+j%4,3,SNOW)
    return m


def scene(s,c,w):
    if w.z<tundra.START+60 or w.z>tundra.END-400:
        dream_art.landscape(s,c,1,w.time)
    else:s.blit(dream_art.sky(1),(0,0))
    for i in range(int(c.z//STEP)-1,int((c.z+view.FAR)//STEP)+1):
        if tundra.START-360<=i*STEP<tundra.END+360:
            draw(s,c,valley(i),0,0,i*STEP)
    for z,kind,x,y in tundra.COURSE:
        if not 7<z-c.z<view.FAR:continue
        if kind=="spires":
            for j,u in enumerate(tundra.pillars(x)):
                draw(s,c,spire((z+j)%6),u,0,z)
        elif kind=="slide":
            side=1 if x>0 else -1
            front=tundra.front(z-w.z)
            for j in range(14):
                d=front-j*11
                if d<-110:break
                height=28+8*math.sin(j*7+w.time*4)-d*.12
                draw(s,c,gem(0,0,0,18,height,19,SNOW if j%2 else (148,202,252),7),
                     side*d,height*.66,z+6*math.cos(j),roll=w.time*.65+j)
                for k in range(2):
                    f=(j*.37+k*.5+w.time*.83)%1
                    draw(s,c,dream_mesh.rock(j%5),side*(d+6*f),height+16*f,z-16,
                         tint=SNOW,roll=w.time*3+j,scale=5+5*f)
        else:draw(s,c,bridge(kind=="under"),0,0,z)


@lru_cache(11)
def frost(level):
    mesh=[]
    for side in (-1,1):
        for i in range(level):
            x,y,z=((7.3,2,-4.5),(6.6,.65,-4),(5,-.4,-3.5),(3.6,.5,-3),
                   (2.3,.7,-3),(1.4,1,-1.4),(.9,1.8,0),(1,.7,1.7),
                   (3,.3,-1),(5.7,-.45,-3.4))[i]
            mesh+=gem(side*x,y,z,.94,1.26,.94,ICE if i%3==1 else SNOW)
    return mesh


def ice(s,c,p):
    if p.ice>.05:
        draw(s,c,frost(round(10*p.ice)),p.x,p.y,p.z,roll=p.roll,
             yaw=p.vx/62*.18,pitch=p.vy/46*.22)
    if p.shatter:
        f=1-p.shatter/.44
        for j in range(18):
            a=j*2.4
            r=4+f*(11+j%6)
            draw(s,c,gem(0,0,0,.46,1,.45,ICE if j%2 else WHITE),
                 p.x+r*math.cos(a),p.y+r*math.sin(a)-7*f*f,p.z-12*f,
                 roll=a+f*6,scale=1-f)


@lru_cache(20)
def haze(alpha):
    s=pg.Surface((480,270))
    s.fill((188,224,255))
    s.set_alpha(alpha)
    return s


def snow(s,w):
    strength=tundra.cold(w.z)
    if not strength:return
    wind=tundra.wind(w.z)
    s.blit(haze(5*round(strength*(6+abs(wind)/4))),(0,0))
    for j in range(int(strength*172)):
        k=1+j%5
        u=(j*137+w.time*23*k+55*k*math.sin(w.z*.008-math.pi/2))%510-15
        v=(j*73+w.time*(58+19*k))%275
        pg.draw.line(s,SNOW,(u,v),(u+wind*k*.11,v+1+k))


def hud(app,split):
    w,s=app.world,app.screen
    if not tundra.START<=w.z<tundra.END:return
    wind=tundra.wind(w.z)
    app.text("DEEP TUNDRA",16,WHITE,(240,10))
    app.text("WIND "+((">" if wind>0 else "<")*min(3,1+int(abs(wind)/8)) if abs(wind)>3 else "-"),
             16,GOLD,(240,27))
    for i,p in enumerate(w.players):
        if not p.lives:continue
        x=6 if i==0 else 329
        y=73 if p.timer else 51
        app.panel((x,y,145,17),215)
        tone=(255,106,63) if p.ice>.72 else ICE
        app.text("ROLL!" if p.ice>.65 else "ICE",16,tone,(x+6,y+8),"midleft")
        s.fill(DEEP,(x+52,y+5,85,6))
        s.fill(tone,(x+52,y+5,round(85*p.ice),6))
    for z,kind,x,y in tundra.COURSE:
        if not 0<z-w.z<350:continue
        label={"slide":"AVALANCHE  "+("RIGHT >>" if x>0 else "<< LEFT"),
               "under":"BRIDGE  /  DIVE","over":"BRIDGE  /  CLIMB"}.get(kind)
        if label:
            app.panel((157,52,166,18),205)
            app.text(label,16,GOLD,(240,61))
        break
