"""The Undertow. A submerged sky beyond the seven gates."""
import math,random
from functools import lru_cache
import pygame as pg
import undertow as route
from view import FAR
from view import draw_model as draw,ring,gem,mix,flat
from twilight import limb
from dream_mesh import rock,lathe
from flight_art import jets,ICE,GOLD,WHITE,INK

PINK=(255,76,172)
AQUA=(68,255,222)
VIOLET=(151,77,248)
D=pg.draw


@lru_cache(1)
def ocean():
    s=pg.Surface((480,270))
    rng=random.Random(21)
    for y in range(270):
        s.fill(mix((10,5,41),(99,48,159),1-abs(y-141)/145),(0,y,480,1))
    for i in range(580):
        x,y=rng.randrange(480),rng.randrange(270)
        s.fill(rng.choice((AQUA,VIOLET,WHITE)),(x,y,1+(i%35==0),1))
    for x,y,r,color in ((360,76,61,PINK),(104,167,31,AQUA),(392,178,12,GOLD)):
        for i in range(r,0,-1):
            D.circle(s,mix(color,(30,12,80),1-(i/r)**6),(x,y),i)
        for j in range(3):
            D.ellipse(s,color,(x-r*1.6,y-6-j*4,r*3.2,12+8*j),1)
    return s


@lru_cache(1)
def portal():
    m=ring(VIOLET,17,3,32)+ring(AQUA,14,1,32)+ring(WHITE,15,.45,32)
    for i in range(8):
        a=i*math.tau/8
        m+=gem(16*math.cos(a),16*math.sin(a),0,2,2,3,GOLD if i%2 else ICE)
    return m


def vortex(s,t):
    s.fill((14,7,48))
    for i in range(165):
        f=(i*.41421356+t*.92)%1
        a=i*2.39996+.5*t
        x,y=math.cos(a)*298,math.sin(a)*220
        D.line(s,(ICE,VIOLET,PINK,WHITE)[i%4],(240+x*f*f,135+y*f*f),
               (240+x*f*f*1.41,135+y*f*f*1.41),1+int(f*2))
    for i in range(7):
        f=(t*.78+i/7)%1
        D.circle(s,AQUA if i%2 else VIOLET,(240,135),int(18+300*f**3),2)


@lru_cache(1)
def mantle():
    profile=((-24,13),(-16,29),(-4,38),(9,36),(23,25),(39,18),(57,2))
    shell=lathe(0,0,0,profile,(133,62,203),14,True)
    mesh=[([(x,y,z*.68+10) for x,y,z in pts],col,both) for pts,col,both in shell]
    for side in (-1,1):
        mesh+=flat([(side*21,9,6),(side*56,43,10),(side*13,32,0)],PINK)
        mesh+=flat([(side*20,19,0),(side*53,42,8),(side*18,30,0)],VIOLET)
        for j in range(4):
            mesh+=gem(side*(15-j*3),18+j*6,-8+j,2,3,2,AQUA)
    mesh+=gem(0,-12,-15,6,9,6,GOLD)
    return mesh


def squid(app):
    w,s,c=app.world,app.screen,app.cam
    r=w.rift
    x,y,z,t=r.x,r.y,w.z+183,r.clock
    skin=(130,59,203)
    draw(s,c,mantle(),x,y,z,roll=.08*math.sin(t))
    for i,eye in enumerate(r.eyes):
        eye_mesh=lathe(0,0,0,[(-9,10),(-5,14),(6,14),(13,9)],INK,14)
        if eye.radius:
            eye_mesh+=lathe(0,0,0,[(-14,6),(-11,10),(-8,11)],WHITE if eye.flash else GOLD,14)
            eye_mesh+=gem(0,0,-15,4,9,3,(54,10,68),8)+gem(-3,4,-17,2,2,1,WHITE)
        else:
            eye_mesh+=gem(0,0,-8,14,11,6,(79,37,151),10)+gem(0,0,-14,11,1,2,PINK)
        draw(s,c,eye_mesh,eye.x,eye.y,eye.z)
    # Two grasping arms cross the bow. The others curl around the mantle.
    h=r.hull
    for sign in (-1,1):
        for i in range(4):
            last=(sign*(13+4*i),-15,0)
            mesh=[]
            for j in range(1,10):
                f=j/9
                a=t*1.8+i*1.4+sign+f*4
                if not i and r.shields:
                    pt=(sign*(14+14*math.sin(f*math.pi))*(1-f)+f*(h.x-x+sign*10),
                        -15+(h.y-y+15)*f-20*math.sin(math.pi*f),-55*f)
                else:
                    pt=(sign*(15+4*i+f*(42+16*i)+13*f*math.sin(a)),
                        -15+f*(i*34-64)+16*f*math.cos(a),-8-19*math.sin(f*3+i))
                mesh+=limb(last,pt,8-j*.68,7.32-j*.68,skin if j%2 else (173,78,218))
                if j%2:mesh+=gem(pt[0],pt[1],pt[2]-7+j*.6,2,2,2,PINK)
                last=pt
            draw(s,c,mesh,x,y,z)
    side=(-1)**r.volley
    if r.fire<.95:
        draw(s,c,rock(5),x+side*47,y+11,w.z+148,yaw=t*5,scale=10)
    if r.rock_shield:
        draw(s,c,rock(19),h.x,h.y,h.z,roll=t*.38,yaw=.32*math.sin(t),scale=18,
             tint=WHITE if h.flash>.055 else None)
        return
    if not r.shields:return
    draw(s,c,app.ships["bogey"],h.x,h.y,h.z,roll=.35*math.sin(t*2),pitch=.36,
         yaw=math.pi+.4,scale=1.55,tint=PINK if r.grace>.96 else None)
    draw(s,c,ring(PINK if r.grace else AQUA,14,.85,18),h.x,h.y,h.z-8,roll=t)


def scene(app):
    w,s,c=app.world,app.screen,app.cam
    r=w.rift
    if r.phase in ("miss","done"):return
    if r.phase in ("approach","chain"):
        for z,x,y in route.PORTALS[r.count:]:
            if 0<z-w.z<FAR:
                draw(s,c,portal(),x,y,z,roll=w.time*1.9)
                draw(s,c,ring(PINK,19+math.sin(w.time*7),.7,24),x,y,z+3)
        return
    if r.phase=="jump":
        vortex(s,r.clock)
        team=list(w.wingmen)
        for i,who in enumerate(team):
            x=(-1)**i*(31+8*math.cos(r.clock+i))
            z=w.z+49+i*28+35*r.clock
            y=32+18*math.sin(r.clock*2+i)
            draw(s,c,app.ships[who],x,y,z,roll=r.clock*3+i)
            jets(s,c,x,y,z,r.clock*3+i,0,0,w.time,True)
    else:
        s.blit(ocean(),(0,0))
        for i in range(12 if r.phase=="fight" else 24):
            d=60+(i*89-w.z)%(FAR-60)
            x=(-1)**i*(98+21*math.sin(i*7))
            draw(s,c,rock(i%11),x,38+72*math.sin(i+w.time*.36),c.z+d,
                 roll=i+w.time*.4,scale=6+i%17,tint=VIOLET if i%3 else AQUA)
    if r.phase=="drift":
        for i,(z,x,y) in enumerate(route.DRIFT):
            if not -25<z-r.drift<FAR:continue
            draw(s,c,ring(GOLD,12,1,14),x,y,r.origin+z,roll=w.time)
            for u,v,size in route.debris(i):
                draw(s,c,rock(i),u,v,r.origin+z,roll=w.time*.3+i,scale=size,tint=VIOLET)
                draw(s,c,gem(0,0,0,5,size*.77,6,AQUA),u,v,r.origin+z-size*.55,roll=i)
    elif r.phase=="fight":squid(app)
    elif r.phase=="escape" and r.saved:
        t=r.clock
        z=w.z+105-42*min(1,t)+max(0,t-2)**3*28
        draw(s,c,app.ships["bogey"],-27,37,z,roll=min(t,1)*math.tau,scale=1.3)
        jets(s,c,-27,37,z,0,0,0,w.time,True)


def hud(app):
    w,s=app.world,app.screen
    r=w.rift
    if r.flash:
        if r.phase in ("jump","escape","drift","done"):
            veil=pg.Surface((480,270))
            veil.fill((183,248,255))
            veil.set_alpha(round(195*(r.flash/.62)**2))
            s.blit(veil,(0,0))
        if r.phase=="chain":
            f=1-r.flash/.27
            D.circle(s,AQUA,(240,135),int(24+f*285),3)
        D.rect(s,AQUA,(0,0,480,270),1+int(9*r.flash))
    if r.phase=="chain":
        for i in range(7):D.circle(s,AQUA if i<r.count else VIOLET,(192+i*16,60),5,0 if i<r.count else 2)
    elif r.phase=="miss" and r.clock<1.4:app.text("LINK BROKEN",16,PINK,(240,62))
    elif r.phase=="jump":app.text("HYPERSPACE",22,WHITE,(240,65))
    elif r.phase=="drift":app.text("THE UNDERTOW",16,AQUA,(240,62))
    elif r.phase=="fight":
        if len(w.players)==1:s.fill(INK,(158,3,164,35))
        app.text("ABYSSAL SQUID",18,WHITE,(240,60 if len(w.players)>1 else 12))
        bar=69 if len(w.players)>1 else 19
        s.fill(INK,(164,bar,152,6))
        s.fill(PINK,(165,bar+1,math.ceil(150*w.boss_health()),4))
        if r.rock_shield:
            app.text("ASTEROID SHIELD",16,GOLD if r.hull.flash else AQUA,(240,bar+14))
            return
        status=f"BOGEY SHIELDS  {r.shields}/3" if r.shields else "BOGEY EJECTED"
        app.text(status,16,PINK if r.grace or r.shields<2 else AQUA,(240,bar+14))
    elif r.phase=="escape":
        if r.clock<.8:
            app.text("ABYSSAL SQUID  0%",18,WHITE,(240,62))
            D.rect(s,INK,(164,70,152,6))
            D.rect(s,PINK,(164,70,152,6),1)
        else:
            app.text("CRUMB BELT  /  MISSION COMPLETE",18,GOLD,(240,62))
            if not r.rock_shield:
                app.text("BOGEY  /  PILOT UNLOCKED" if r.saved else "RESCUE FAILED",16,WHITE,(240,79))
