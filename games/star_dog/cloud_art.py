"""Cloudbreak sky, relay cities and Red Collar targeting display."""
import math, random
from functools import lru_cache
import pygame as pg
import red_collar
import terrain
import view
from catharsis import RADIUS,pos,aim
from cloudbreak import RIVALS,ISLANDS,STORM,NAMES

D=pg.draw
INK=(12,23,54)
ICE=(105,240,255)
GOLD=(255,214,94)
RED=(255,58,75)
WHITE=(255,255,244)
PAINT=((187,27,52),(54,39,78),(255,116,26),(195,77,186),(64,86,132),(54,39,78))

@lru_cache(None)
def fighter(k):
    if k<4:
        return red_collar.fighter(k)
    m=view.ship(PAINT[k],RED if k!=2 else GOLD)
    for sign in (-1,1):
        x=sign*(4+k%3)
        m+=view.box(x,0,0,1,1,5+k%3,INK)
        m+=view.gem(x,0,-4,1,1,2,GOLD)
        if k in (0,3):
            m+=view.flat([(x,0,-4),(x,4,-6),(x,0,3)],WHITE if k==3 else RED)
        if k in (1,5):
            m+=view.box(x,1,-1,4,.5,2,RED)
    return m

@lru_cache(None)
def sky():
    s=pg.Surface((960,460))
    rng=random.Random(18)
    for y in range(460):
        D.line(s,view.mix((17,61,147),(255,242,195),min(1,y/250)),(0,y),(959,y))
    for y,r,col in [(103,53,(255,229,163)),(103,46,(255,251,211))]:
        D.circle(s,col,(330,y),r)
    for y in range(285,460):
        D.line(s,view.mix((255,242,195),(138,196,235),(y-285)/174),(0,y),(959,y))
    # Fade individual lobes before compositing the cached panorama.
    puff=pg.Surface((116,116),pg.SRCALPHA)
    for layer in range(3):
        for j in range(17):
            x=rng.randrange(960)
            y=216+layer*54-rng.randrange(58)
            r=rng.randrange(25,57)
            for dx,dy,f in [(0,0,1),(-.7,.2,.64),(.8,.25,.55)]:
                size=round(r*f)
                puff.fill((0,0,0,0))
                for h,col in [(0,(255,249,222)),(.13,(204,234,252)),(.38,(133,192,232)),(.8,(97,149,207))]:
                    D.ellipse(puff,col,(0,size*h,2*size,size*(1.9-h)))
                for row in range(2*size):
                    v=min(1,max(0,(row/size-.76)/1.08))
                    alpha=round(255*(1-v*v*(3-2*v)))
                    puff.fill((255,255,255,alpha),(0,row,116,1),special_flags=pg.BLEND_RGBA_MULT)
                for off in (-960,0,960):
                    s.blit(puff,(round(x+dx*r)-size+off,round(y+dy*r)-size))
    return s

def backdrop(s,yaw,horizon):
    s.fill((17,61,147))
    if horizon+210<s.get_height():
        s.fill((138,196,235),(0,max(0,horizon+210),480,270))
    shift=int(yaw*960/math.tau)%960
    for off in (-shift,960-shift):
        s.blit(sky(),(off,horizon-250))

@lru_cache(None)
def island(n):
    m=view.gem(0,-5,0,24,19,23,(69,72,111),8)
    m+=view.gem(0,5,0,26,6,25,(71,184,142),9)
    m+=view.box(0,10,0,26,2,23,INK)
    for j in range(5):
        x,z=8*math.sin(j*1.3),8*math.cos(j*1.3)
        h=5+(j*7+n*3)%13
        m+=view.box(x,11+h/2,z,5,h,6,(226,216,185))
        m+=view.box(x,10+h,z,5.3,2,6.3,(34,95,141))
        m+=view.box(x,12+h,z,5,1,6,RED)
    for side in (-1,1):
        m+=view.box(side*17,-7,0,3,23,5,(81,202,255))
        m+=view.gem(side*17,-18,0,3,5,4,WHITE)
        m+=view.box(side*21,6,0,2,9,2,INK)
        m+=view.gem(side*21,11,0,3,2,3,GOLD)
    return m

def approach(s,c,t):
    backdrop(s,t*.02,160)
    for i in reversed(range(6)):
        z=c.z+40+(i*135-c.z)%810
        x=(-1)**i*(89+i%3*14)
        y=5+(i*39)%77
        view.draw_model(s,c,island(i),x,y,z,scale=1.55)

def arena(s,c,p,e,add,line):
    backdrop(s,p.heading,round(c.h/2+c.focal*math.tan(p.pitch)))
    terrain.draw(s,c,e.stage)
    for j in range(24):
        a=j*math.pi/12
        x,z=math.sin(a),math.cos(a)
        if j%3==0:
            add(island(j),x*(RADIUS+155),30+j%5*14,z*(RADIUS+155),scale=2.4)
        line(s,c,(x*RADIUS,0,z*RADIUS),(RADIUS*math.sin(a+math.pi/12),0,RADIUS*math.cos(a+math.pi/12)),ICE,2)
        add(view.gem(0,0,0,2,7,2,GOLD),x*RADIUS,6,z*RADIUS)
    for i,(x,y,z) in enumerate(ISLANDS):
        add(island(i),x,y,z)
        for side in (-1,1):
            add(view.box(0,0,0,16,.7,2,WHITE),x+side*21,y+12,z,yaw=e.clock*10)
    for j in range(6):
        add(view.gem(0,0,0,37,28,39,(81,91,141)),STORM[0]+26*math.cos(j),48+j*6,STORM[1]+27*math.sin(j))
    fighters(s,c,e,add,line)

def fighters(s,c,e,add,line):
    for t in e.parts:
        if t.dead:
            continue
        add(fighter(t.k),*pos(t),yaw=t.heading,roll=t.roll,scale=1.52,tint=WHITE if t.flash else None)
        for j in range(1,len(t.trail),3):
            line(s,c,t.trail[j-1],t.trail[min(j+2,len(t.trail)-1)],GOLD if j<5 else RED,3 if j<6 else 1)

@lru_cache(None)
def badge(k,talk):
    s=pg.Surface((62,66))
    s.fill(INK)
    fur=((191,106,53),(132,140,168),(231,142,65),(245,190,210))[k]
    light=((255,187,95),(208,223,239),(255,208,124),(255,240,232))[k]
    dark=((81,42,48),(47,47,77),(146,64,41),(153,76,127))[k]
    def oval(col,x,y,w,h):
        D.ellipse(s,col,(x-w,y-h,w*2,h*2))
    def poly(col,*pts):
        D.polygon(s,col,pts)
    for y in range(2,64,3):
        D.line(s,(62,33,64),(2,y),(59,y))
    oval(RED,31,61,28,14)
    oval(INK,31,57,21,13)
    for d in (-1,1):
        def side(col,*pts):
            poly(col,*[(31+d*x,y) for x,y in pts])
        if k==3:
            for i in range(4):
                x,y=31+d*(19+i%2*2),22+i*7
                oval(dark,x,y,9,9)
                oval(fur,x,y-2,7,7)
                oval(light,x-2,y-4,4,3)
        elif k==1:
            oval(dark,31+d*17,16,9,10)
            oval(fur,31+d*17,16,7,8)
            oval(INK,31+d*17,17,5,5)
        else:
            r=28 if k==2 else 21
            side(dark,(6,19),(r,3),(r-1,25),(14,33))
            side(light,(8,19),(r-1,5),(r-3,22),(15,30))
            side((190,85,83),(12,21),(r-4,11),(r-6,24),(16,28))
    oval(dark,31,32,21,22)
    oval(fur,31,30,19,20)
    poly(light,(30,15),(36,32),(31,40),(27,31))
    if k==0:
        poly(dark,(13,23),(21,12),(31,10),(41,12),(49,23),(38,19),(31,29),(24,19))
    if k==3:
        for i in range(5):
            x,y=15+i*8,11+abs(i-2)*2
            oval(dark,x,y,8,8)
            oval(light,x,y-2,7,7)
    for d in (-1,1):
        x=31+d*10
        side(light,(4,34),(20,30),(23,39),(10,49),(4,46))
        if k in (0,1):
            side(INK,(2,29),(17,21),(21,31),(15,39),(6,36))
        oval(INK,x,31,7,7 if k==2 else 5)
        oval(WHITE,x,31,6,6 if k==2 else 4)
        oval((28,45,77),x-1,31,4,5)
        oval(ICE if k in (1,3) else GOLD,x-1,33,3,2)
        oval(INK,x-1,30,2,3)
        oval(WHITE,x-2,29,1,1)
        side(INK,(3,29),(17,22 if k!=2 else 20),(19,25),(5,31))
        if k==3:side(INK,(12,28),(20,24),(16,30))
    oval(INK,31,45,8,6 if talk else 3)
    if talk:oval((255,106,134),31,48,5,2)
    for x in (26,36):oval((255,232,198),x,40,7,5)
    oval(INK,31,38,6,4)
    oval((102,104,142),30,36,3,1)
    for x in (8,54):
        oval(INK,x,33,6,11)
        oval(RED,x,32,4,8)
        D.line(s,WHITE,(x-1,27),(x-1,32))
    D.lines(s,INK,False,[(8,36),(11,46),(22,48)],3)
    oval(INK,22,48,4,3)
    D.line(s,ICE,(20,48),(23,48))
    D.rect(s,RED,(0,0,62,66),2)
    D.rect(s,INK,(2,54,58,10))
    return s


def hud(s,c,p,e,label,blip):
    jam=e.stage==8 and math.hypot(p.x-STORM[0],p.z-STORM[1])<59
    label("RED COLLAR" if e.wave==2 else "SKY PATROL",232,10,GOLD)
    label((str(e.remaining)+" ACES" if e.remaining!=1 else "1 ACE") if e.wave==2 else str(e.remaining-4)+" PATROL",352,10)
    if jam:
        s.fill((45,46,95),special_flags=pg.BLEND_RGB_SUB)
        label("JAMMED",39,c.h-41,GOLD)
    elif e.stage==8:
        for point in ISLANDS:
            blip(point,(99,155,176),3)
        blip((STORM[0],54,STORM[1]),(150,91,193),6)
    green=(93,255,144)
    for a in e.allies+e.w.players:
        if a is p or not a.lives:continue
        if not jam:blip(pos(a),green,3)
        u=c.project(*pos(a))
        if u and 30<u[0]<450 and 34<u[1]<c.h-10:
            x,y=int(u[0]),min(c.h-34,int(u[1]+5*u[2]+8))
            label(a.who.upper(),x,y,green)
            if a in e.allies:
                s.fill(INK,(x-13,y+6,26,3))
                s.fill(green if a.hp>33 else GOLD,(x-12,y+7,int(24*a.hp/77),1))
    for t in e.parts:
        if t.dead:continue
        if t.role=="satellite":
            blip(pos(t),GOLD,3)
            u=c.project(*pos(t))
            if u:label("SAT",u[0],u[1]-14*u[2],GOLD)
            continue
        if not jam:
            blip(pos(t),RED,3)
        d,a,b=aim(p,pos(t))
        u=c.project(*pos(t))
        if u and (136 if c.split else 16)<u[0]<(344 if c.split else 464) and 24<u[1]<c.h-10:
            label(("> " if t.k<4 and RIVALS[t.k]==p.who else "")+NAMES[t.k],u[0],max(27,u[1]-12*u[2]-5),GOLD if t.k<4 else WHITE)
            if t.k<4:
                x,y=int(u[0])-13,int(max(34,u[1]-12*u[2]+2))
                s.fill(INK,(x,y,26,3))
                s.fill(RED,(x+1,y+1,int(24*t.hp/t.max_hp),1))
        elif not jam:
            x=(347 if a>0 else 133) if c.split else (467 if a>0 else 13)
            y=max(30,min(c.h-16,c.h/2-b*80))
            D.polygon(s,RED,[(x,y-5),(x,y+5),(x+(9 if a>0 else -9),y)])
    if not e.remaining:
        label("PALACE SECURE" if e.stage==7 else "CLOUDBREAK SECURE",240,40,GOLD,22)
    elif e.clock<5 and not (e.transmission and e.clock<e.transmission[2]):
        label("X + BRAKE  U-TURN    /    RED  HOSTILES",240,c.h-14,INK)
