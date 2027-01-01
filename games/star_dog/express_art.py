"""Neon Heights railway, containment breach and transit display."""
from functools import lru_cache
from math import sin,cos,pi
import pygame as pg
import view, neon_art
from view import box,gem,flat
from express import rail,CARS,ORDERS,PA,START,COMMUTER_SPEED,CAR_SPACING,SIDELINE

INK=(13,10,36)
BLUE=(55,61,111)
EDGE=(106,128,185)
MINT=(51,250,236)
RED=(255,47,93)
GOLD=(255,187,43)
WHITE=(248,254,255)
HULL=(106,76,146)
COLORS=(RED,GOLD,MINT,(186,93,255),(78,167,252),RED,WHITE)

@lru_cache(None)
def car(i):
    tone=COLORS[i]
    base=INK if i==6 else BLUE
    mesh=box(0,0,0,31,20,53,base)+box(0,-10,0,33,4,48,INK)
    mesh+=box(0,10,0,26,3,48,EDGE if i!=6 else BLUE)
    mesh+=box(0,0,-27,28,17,2,INK)+box(0,-6,-28,26,1,1,tone)
    for k in (-1,1):
        mesh+=box(16*k,0,0,2,14,51,base)+box(17*k,-4,0,1,1,51,tone)
        mesh+=box(14*k,0,-27,2,17,3,EDGE)
        mesh+=box(11*k,-8,-28,4,2,2,RED)
        for z in range(-20,21,10):
            mesh+=box(17*k,4,z,1,5,8,MINT if i==5 else INK)
        mesh+=box(9*k,12,0,2,1,41,tone)
    if i==0:
        mesh+=box(0,2,-28,11,9,3,HULL)
        for j in range(3):mesh+=box(0,4-j*2,-30,8,1,1,RED)
    elif i==1:
        for k in (-1,1):
            mesh+=box(6*k,2,-29,11,12,4,GOLD)
            for x in (-3,0,3):mesh+=box(6*k+x,2,-31,1,10,1,(135,61,38))
    elif i==2:
        mesh+=box(0,1,-24,51,4,5,EDGE)+gem(0,2,-28,9,8,6,MINT)
    elif i==4:
        for j in range(6):mesh+=box(0,6-j*2,-28,12,1,2,MINT)
    elif i==5:
        mesh+=box(0,10,-9,21,9,19,BLUE)+box(0,11,-19,18,5,2,MINT)
    elif i==6:
        for k in (-1,1):
            mesh+=box(10*k,0,-28,1,15,2,RED)
            for j in range(3):
                x=k*(6+j*1.4)
                mesh+=flat([(x,6,-29),(x+.6,5,-29),(x-3*k,-4,-29)],EDGE)
    return mesh

@lru_cache(None)
def node(i,open_):
    color=GOLD if open_ else BLUE
    m=gem(0,0,0,6,6,4,EDGE,8)+gem(0,0,-3,5,5,3,INK,8)
    m+=gem(0,0,-5,4,4,2,color,8)+gem(0,0,-7,2,2,1,WHITE if open_ else BLUE)
    if i==0:
        for k in (-1,1):m+=box(k*4,0,-4,2,2,10,HULL)
    if i==1:m+=box(0,4,1,4,9,4,color)
    if i==5:m+=gem(0,0,-6,3,3,13,color,8)
    return m

@lru_cache(None)
def freight():
    m=box(0,0,0,19,17,19,(179,74,28))
    for k in (-1,1):
        for j in (-1,1):
            m+=box(k*8,j*8,0,2,2,21,GOLD)
            m+=box(k*8,0,j*10,2,18,1,GOLD)
            m+=box(0,k*8,j*10,18,2,1,GOLD)
        m+=box(0,0,k*10,8,6,1,WHITE)
        m+=box(0,0,k*11,4,2,1,INK)
    return m

@lru_cache(None)
def parallel():
    m=box(0,0,0,23,3,80,BLUE)+box(0,-11,0,5,20,6,INK)
    for side in (-1,1):m+=box(side*8,2,0,2,1,80,GOLD)
    return m

@lru_cache(None)
def portal():
    m=box(0,109,0,190,64,9,BLUE)+box(0,78,-5,160,3,2,MINT)
    for k in (-1,1):
        m+=box(k*84,38,0,15,82,10,EDGE)+box(k*76,38,-6,2,78,2,MINT)
        for j in range(7):m+=box(k*(11+9*j),87,-6,5,4,1,GOLD)
    return m

@lru_cache(None)
def tunnel_segment():
    m=box(0,81,0,178,9,70,INK)
    for k in (-1,1):
        m+=box(k*82,38,0,8,92,70,INK)+box(k*77,40,0,1,80,4,RED)
        m+=box(k*41,76,0,2,1,70,EDGE)
    return m

def track(s,c,z):
    for j in range(int(c.z//80)-1,int((c.z+view.FAR)//80)+1):
        for side in (-1,1):
            view.draw_model(s,c,parallel(),SIDELINE*side,18,j*80+40)
    for j in range(int(z//40),int((z+view.FAR)//40)+1):
        a,b=j*40,(j+1)*40
        x,y=rail(a)
        u,v=rail(b)
        for side in (-1,1):
            for l,r,h,color in ((-2,2,0,BLUE),(-.7,.7,1,MINT)):
                f=side*10
                view.draw_model(s,c,flat([(f+l,h,0),(f+r,h,0),(u-x+f+r,v-y+h,40),(u-x+f+l,v-y+h,40)],color),x,y-14,a)
        view.draw_model(s,c,box(0,0,0,26,1,4,EDGE),x,y-15,a)
        if j%3==0:view.draw_model(s,c,box(0,-16,0,6,32,7,BLUE),x,y-16,a)

def hazard(s,c,k,x,y,z,t):
    if k=="crate":
        view.draw_model(s,c,freight(),x,y,z,roll=t*2,pitch=t)
    elif k=="commuter":
        z-=t*COMMUTER_SPEED
        for j in range(3):
            view.draw_model(s,c,car(5),x,y,z+j*CAR_SPACING,scale=.78)
        for side in (-1,1):view.draw_model(s,c,gem(0,0,0,3,2,2,WHITE),x+side*7,y,z-22)
    elif k=="support":
        view.draw_model(s,c,box(0,0,0,16,108,6,BLUE)+box(0,0,-4,3,105,1,GOLD),x,36,z)
    elif k=="arc":
        for j in range(-9,10):
            view.draw_model(s,c,box(0,0,0,11,4,2,MINT),10*j,21+2*sin(j+t*28),z,roll=.34*(-1)**j)
    else:
        board=box(0,0,0,179,30,6,INK)+box(0,-14,-3,178,2,1,RED)
        for j in range(-3,4):
            for side in (-1,1):
                board+=flat([(j*21, -8,-4),(j*21+side*8,3,-4),(j*21+side*8,8,-4),(j*21,-3,-4)],GOLD)
        view.draw_model(s,c,board,0,51,z)

@lru_cache(6)
def advert(j):
    from arcade_type import Face
    s=pg.Surface((106,26))
    s.fill(INK)
    accent=(MINT,RED,GOLD)[j%3]
    pg.draw.rect(s,accent,s.get_rect(),1)
    name=("BARK CITY","9 LIVES","MOON MART")[j%3]
    text=Face(16).render(name,False,WHITE)
    s.blit(text,text.get_rect(center=(53,12)))
    for x in range(5+6*(j//3),102,12):
        pg.draw.line(s,accent,(x,21),(x+4,21),2)
    return s

def signs(s,c,t,tunnels):
    for j in range(int(c.z//540)+1,int(c.z//540)+3):
        z=j*540
        d=z-c.z
        if not 55<d<490 or any(lo-25<z<hi+25 for lo,hi in tunnels):continue
        x,y,k=c.project((-1)**j*67,49,z)
        def paint(j=j,x=x,y=y,k=k):
            surface=advert(j%3+3*(int(t*4)%2))
            if k>2:surface=surface.copy();surface.set_alpha(max(0,round(255-100*(k-2))))
            size=round(36*k),round(9*k)
            s.blit(pg.transform.scale(surface,size),(round(x-size[0]/2),round(y-size[1]/2)))
        view.effect(c,d,paint)

def scene(app):
    w,s,c=app.world,app.screen,app.cam
    m,z=w.mission,w.z
    if w.encounter:return
    signs(s,c,w.time,m.tunnels)
    if z<START-500:
        a=(z//1200+1)*1200
        if a-z<560:
            view.draw_model(s,c,box(0,0,0,199,5,19,BLUE)+box(0,0,-10,198,1,1,MINT),0,64,a)
            for j in range(4):
                view.draw_model(s,c,car(5),(z-a+260)*.65-55*j,80,a,yaw=pi/2)
            for j in range(14):
                view.draw_model(s,c,gem(0,0,0,1,.7,3,WHITE),.7*(a-z-152)-j*5,50+j,a+45+j*4)
        return
    track(s,c,z)
    if not m.section:return
    a=m.clock
    rear=z+m.distance()
    if m.gate and m.gate-z<520:
        # Branch line diverges under the construction site, then joins the main line.
        for j in range(-5,8):
            at=m.gate+j*40
            def branch(d):
                x,y=rail(d)
                blend=min(1,max(0,(d-m.gate+200)/200),max(0,(m.gate+320-d)/200))
                return x+(41-x)*blend,y-14+(26-y)*blend
            x,y=branch(at)
            u,v=branch(at+40)
            for side in (-8,8):
                strip=flat([(0,0,0),(2,0,0),(2+u-x,v-y,40),(u-x,v-y,40)],GOLD)
                view.draw_model(s,c,strip,x+side,y,at)
        for at in (m.gate,m.gate+51,m.gate+102):
            frame=box(0,0,0,38,3,4,EDGE)+box(0,-33,0,38,3,4,EDGE)
            for k in (-1,1):
                frame+=box(18*k,-16,0,4,81,5,BLUE)+box(16*k,-16,-3,1,33,1,MINT)
            view.draw_model(s,c,frame,41,48,at)
    if w.time%17<.23:
        flash=max(0,1-w.time%17/.23)
        s.fill(tuple(int(flash*k) for k in (85,86,110)),special_flags=pg.BLEND_RGB_ADD)
    for i in range(m.car,7):
        at=rear+29+58*(i-m.car)
        x,y=rail(at)
        view.draw_model(s,c,car(i),x,y,at,yaw=.115*cos(.005*at),pitch=-.056*cos(.007*at))
        if i==6 and a%6<2:
            for k in (-1,1):view.draw_model(s,c,gem(0,0,0,2,1,1,GOLD),x+k*4,y+2,at-31)
    for q in m.parts:
        if q.dead:continue
        view.draw_model(s,c,node(m.car,bool(q.radius)),q.x,q.y,q.z-4,tint=WHITE if q.flash else None)
        if m.car in (3,4) and not q.radius:
            view.draw_model(s,c,box(0,0,0,14,14,2,EDGE)+box(0,0,-1,12,2,1,RED),q.x,q.y,q.z-13)
    for stamp,x,y,at,*kind in m.falls:
        t=w.time-stamp
        if kind:hazard(s,c,kind[0],x,y,at,t)
        else:view.draw_model(s,c,car(max(0,m.car-1)),x+24*t,y-34*t*t,at+25,roll=t*1.7)
    if m.car==2 and not any(q.radius for q in m.parts):
        x,y=rail(rear)
        for j in range(12):
            view.draw_model(s,c,box(0,0,0,1,7,2,MINT),x+20*cos(j*pi/6),y+15*sin(j*pi/6),rear-12,roll=j*pi/6)
    for entry,exit_z in m.tunnels:
        view.draw_model(s,c,portal(),0,0,entry)
        view.draw_model(s,c,portal(),0,0,exit_z,yaw=pi)
        for j in range(15):
            at=entry+35+70*j
            if -50<at-c.z<view.FAR:
                view.draw_model(s,c,tunnel_segment(),0,0,at)

def progress(w):
    m=w.mission
    return w.z/START*.25 if not m.section else .25+.75*(m.car+bool(m.crash))/6

def hud(app):
    m,s=app.world.mission,app.screen
    if not m.section or app.world.encounter:return
    if m.crash:
        s.fill(INK,(0,0,480,34))
        app.text("CENTRAL TERMINAL   /   SIGNAL LOST",16,RED,(240,17))
        return
    for i in range(6):
        x=182+20*i
        color=GOLD if i==m.car else BLUE if i<m.car else MINT
        pg.draw.rect(s,INK,(x-1,35,20,10))
        pg.draw.rect(s,color,(x,36,17,6),1 if i<m.car else 0)
        for j in (3,13):pg.draw.circle(s,color,(x+j,43),1)
    app.text(CARS[m.car] if m.clock<4 else ORDERS[m.car],16,GOLD,(240,55))
    if 7<m.clock and m.distance()>=165:
        app.text("CLOSING   /   %03d M" % int(m.distance()),16,MINT,(240,91))
    if m.gate and 0<m.gate-app.world.z<520:
        app.text("SHORTCUT   /   RIGHT",16,MINT,(240,74))
    if 2<m.clock<7:
        s.fill(INK,(25,179,430,19))
        app.text("PA  /  "+PA[m.car],16,MINT if m.car<4 else RED,(240,188))
    for stamp,x,y,z,*kind in m.falls:
        if kind==["commuter"]:z-=COMMUTER_SPEED*(app.world.time-stamp)
        if kind and 0<z-app.world.z<310:
            app.text({"sign":"DIVE","arc":"CLIMB","support":"SUPPORT","crate":"LOOSE CARGO","commuter":"ONCOMING TRAIN"}[kind[0]],16,RED,(240,74))
            break

def breach(app):
    s=app.screen
    t=app.world.mission.crash
    c=view.Camera()
    c.z=-max(90,205-t*12)
    c.y=9
    c.x=22*cos(.39*t)
    s.fill((6,4,21))
    view.begin_scene(c)
    def place(model,x,y,z,**kw):
        view.draw_model(s,c,model,x,y,z,**kw)
    for j in range(6):
        z=j*54
        place(box(0,0,0,200,4,54,INK),0,-8,z)
        for k in (-1,1):
            place(box(0,0,0,7,110,8,BLUE),k*83,34,z)
            place(box(0,0,0,8,2,8,RED if int(t*3)%2 else BLUE),k*83,22,z)
            place(box(0,0,0,65,4,6,EDGE),k*63,75,z,roll=k*.24)
            place(box(0,0,0,2,1,55,MINT),k*22,-5,z)
    f=max(0,1-t/2)
    place(car(5),-44-f*23,9+86*f*f,72+120*f,roll=.75-f,yaw=1.2)
    place(car(6),0,8+109*f*f,44+118*f,roll=.06*sin(t*8) if 10<t<15 else 0)
    if t>2:
        for k in (-1,1):
            opening=max(0,t-14)
            place(box(0,0,0,14,18,2,BLUE)+box(5*k,0,-2,1,15,1,RED),
                  k*(7+opening*66),8,12-opening*50,roll=k*opening*3)
            if 7<t<15:
                place(gem(0,0,0,3,1.7,1,GOLD)+gem(0,0,-1,1,1.6,1,INK),k*5,10,9)
            if 11<t<15:
                for j in range(3):
                    place(gem(0,0,0,1,3,5,WHITE),k*(7+2*j),6+sin(t*10),10-min(6,(t-11)*3),pitch=.6)
    for at in (1.9,14):
        u=t-at
        if 0<u<2:
            for j in range(40):
                place(gem(0,0,0,1,2,1,GOLD if j%2 else RED),sin(j*7)*u*54,9+u*(j*2)-40*u*u,10-40*u,roll=j+u*6)
    if t>14:
        u=t-14
        place(neon_art.owl(),0,9+u*5,6-max(0,u-1)**2*125,yaw=pi,roll=.18*sin(u*6),scale=min(1.6,.4+u))
    view.end_scene(s,c)
    if 2.1<t<3.1:s.fill((2,1,7))
    if t>16.1:
        neon_art.backdrop(s,.23*t,182)
        for k in (-1,1):
            view.draw_model(s,c,neon_art.tower(320,46,1),k*105,-44,74)
        for j in range(26):
            u=t-16.1-j*.042
            if u>0:place(neon_art.owl() if not j else gem(0,0,0,1,.8,4,WHITE),
                         55*sin(u*1.5),10+u*28,u*72,roll=.65*cos(u*1.5))
    s.fill(INK,(0,235,480,35))
    hud(app)
    app.radio_box()

def wreck(add,line,s,c,e):
    add(car(5),-13,5,14,yaw=1.1,roll=.65,scale=.55)
    add(car(6),15,5,-16,yaw=.5,roll=-.3,scale=.55)
    for j in range(6):
        f=(e.clock*.41+j/6)%1
        add(gem(0,0,0,4,5,4,(53,42,71)), -13+8*sin(f*6),11+42*f,14,scale=1+f)
    for k in (-1,1):
        x=k*216
        line(s,c,(x,7,0),(x+90*sin(e.clock),175,90*cos(e.clock)),EDGE,2)
        add(gem(0,0,0,3,4,3,RED if int(e.clock*3)%2 else GOLD),x,7,0)
