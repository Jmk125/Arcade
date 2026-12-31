"""Low-poly reinforcements and non-player weapons fire."""
import math
from functools import lru_cache
import pygame
import view
from view import box,gem,flat

RED=(255,54,69)
GOLD=(255,175,43)
INK=(45,37,70)
ARMOUR=(118,103,149)
CYAN=(61,246,255)


@lru_cache(None)
def model(style):
    if style=="battery":
        m=gem(0,0,0,14,12,9,ARMOUR,8)+box(0,0,-7,14,12,5,INK)
        for side in (-1,1):
            m+=box(side*5,0,-12,4,5,12,GOLD)+box(side*5,0,-19,3,3,3,RED)
        return m
    if style=="lock":
        return view.ring(GOLD,10,2)+gem(0,0,0,7,9,7,RED)
    if style=="carrier":
        m=gem(0,3,0,23,8,16,ARMOUR,8)+box(0,7,0,13,6,15,INK)
        m+=box(0,8,8,10,2,2,RED)+box(0,0,12,17,5,4,INK)
        for k in (-1,1):
            m+=box(k*16,-1,3,13,12,25,INK)+box(k*16,-1,16,11,9,2,GOLD)
            m+=box(k*16,-1,17,9,7,2,(39,16,54))
            m+=box(k*22,1,0,4,10,19,RED)
            m+=flat([(k*21,1,9),(k*34,8,-13),(k*20,0,-11)],ARMOUR)
            for j in range(3):m+=box(k*(2+j*2),0,15,1,3,1,RED)
        return m
    if style=="raider":
        m=box(0,0,0,15,12,13,(27,82,99))+box(0,0,7,13,10,2,(30,173,149))
        m+=box(0,0,9,7,2,1,(255,249,205))
        for k in (-1,1):
            for j in (-1,1):m+=gem(k*3,j,9,1.5,1.5,1,(255,249,205))
            m+=box(k*9,1,0,4,9,16,GOLD)+box(k*9,2,8,3,3,2,RED)
            m+=flat([(k*10,3,5),(k*17,5,-7),(k*10,-2,-6)],INK)
        return m
    if style=="link":
        m=gem(0,0,0,7,7,9,INK,8)+gem(0,0,6,4,4,5,RED,8)
        for k in (-1,1):
            m+=box(0,k*7,-1,4,6,6,ARMOUR)
            m+=box(0,k*10,3,6,3,13,GOLD)
            m+=box(0,k*10,10,4,2,2,RED)
        return m
    if style=="ally":
        return view.ship((165,213,255),(23,180,255))
    if style=="flak":
        m=box(0,-4,0,18,8,15,INK)+box(0,1,0,11,6,9,ARMOUR)
        m+=box(0,2,-5,6,2,1,RED)
        for k in (-1,1):
            m+=box(k*6,2,-5,3,4,15,INK)+box(k*6,2,-12,3.5,4.5,3,GOLD)
            m+=box(k*6,2,-14,2,2,1,RED)
            m+=box(k*8,-2,0,3,2,16,RED)
        return m
    if style=="bomber":
        m=gem(0,0,0,11,6,9,ARMOUR,8)+box(0,0,7,7,3,4,INK)
        m+=box(0,.5,9,6,1.4,1,GOLD)
        for k in (-1,1):
            m+=box(k*10,0,0,5,6,13,INK)+box(k*10,0,5,5.4,6.4,3,RED)
            m+=box(k*10,0,7,3,3,1,GOLD)+gem(k*5,-4,0,3,4,5,RED)
            m+=flat([(k*10,1,3),(k*17,3,-6),(k*10,1,-6)],GOLD)
        return m
    span,rise,trim={"hunter":(11,4,RED),"sweep":(13,-3,(240,72,179)),"dive":(8,7,GOLD),
                    "helix":(11,5,(190,92,255)),"dart":(8,-4,GOLD)}[style]
    m=gem(0,0,0,4,3.8,9,INK)+gem(0,1,4,3,2,4,RED)
    m+=box(0,1,7,4,1,1,GOLD)
    for k in (-1,1):
        m+=flat([(k*2,1,4),(k*span,rise,-5),(k*3,-1,-6)],trim)
        m+=flat([(k*2,1,4),(k*span,rise,-5),(k*5,-2,0)],ARMOUR)
        m+=box(k*span,rise,-3,1.7,2,8,INK)+box(k*span,rise,1,1.8,2,2,trim)
        m+=box(k*2,0,-5,2,2,3,trim)
    return m


def paint(app,t,tint):
    s,c=app.screen,app.cam
    if t.style=="beam":
        if t.target.dead:return
        f=min(1,t.t/.26)
        def point(u):
            return c.project(*(a+(b-a)*u for a,b in zip((t.x,t.y,t.z),(t.target.x,t.target.y,t.target.z))))
        p,q=point(max(0,f-.35)),point(f)
        if p and q:
            def bolt():
                pygame.draw.line(s,CYAN if t.blue else RED,p[:2],q[:2],3)
                pygame.draw.line(s,(255,255,213),p[:2],q[:2])
            view.effect(c,300/q[2],bolt)
        return
    yaw=0 if t.style=="flak" else t.yaw
    view.draw_model(s,c,model(t.style),t.x,t.y,t.z,yaw=yaw,roll=t.roll,tint=tint,
                    scale=1.3 if t.style=="ally" else 1)
    if t.style in ("battery","lock"):
        if not t.fire and (t.style=="lock" or app.world.mission.cannons<6):
            draw_size=2+math.sin(t.t*15)
            view.draw_model(s,c,gem(0,0,0,draw_size,draw_size,3,GOLD),t.x,t.y,t.z-11)
        return
    if t.style=="link":
        if not t.partner.dead and not t.fire:
            size=1+min(1,t.t/2.35)*4
            view.draw_model(s,c,gem(0,0,0,size,size,size,GOLD),t.x,t.y,t.z-11)
            if t.slot<0:
                # Dashed charge indicator between the two emitters.
                for i in range(11):
                    x=t.x*(1-2*(i+.5)/11)
                    view.draw_model(s,c,box(0,0,0,2,1,1,GOLD if i<int(t.t*11/2.35) else RED),x,t.y,t.z)
        return
    if t.style=="carrier":
        if not t.fire:
            for k in (-1,1):
                view.draw_model(s,c,model("dart"),t.x+k*16,t.y-1,t.z-17,yaw=yaw,scale=.58)
        return
    if t.style=="raider":return
    if t.style=="flak":
        if not t.fire and t.z-app.world.z<315:
            view.draw_model(s,c,gem(0,0,0,3,3,3,GOLD),t.x,t.y+6,t.z,scale=.8+.3*math.sin(t.t*25))
        return
    if t.style=="bomber":return
    for k in (-1,1):
        def exhaust(d):
            return c.project(t.x+k*2*math.cos(yaw)-d*math.sin(yaw),t.y-k*2*math.sin(t.roll),
                             t.z-k*2*math.sin(yaw)-d*math.cos(yaw))
        p,q=exhaust(5),exhaust(16+math.sin(t.t*36))
        if p and q:
            def streak(p=p,q=q):
                pygame.draw.line(s,CYAN if t.style=="ally" else RED,p[:2],q[:2],max(1,round(1.5*p[2])))
            view.effect(c,t.z-c.z+1,streak)


@lru_cache(None)
def cruiser():
    m=gem(0,0,3,14,9,57,(139,176,213),8)
    m+=box(0,1,-10,19,11,57,(64,91,153))
    m+=box(0,8,-16,11,13,16,(99,130,167))
    m+=box(0,15,-16,17,5,22,(205,222,237))
    m+=box(0,15,-4,15,2,2,CYAN)
    for k in (-1,1):
        m+=box(k*13,0,-8,7,9,55,(192,206,242))
        m+=box(k*17,0,-9,1,3,39,(44,84,180))
        for i in range(4):
            m+=box(k*18,0,i*8-22,1,1.8,4,CYAN)
        m+=box(k*12,-1,-36,9,10,8,INK)
        m+=gem(k*12,-1,-42,4,4,9,CYAN)
        m+=box(k*7,7,8,5,4,8,INK)
    return m


def broadside(app):
    """Distant fleet combat, kept above the playable corridor."""
    w,c,s=app.world,app.cam,app.screen
    if w.stage==1:
        import tundra
        if tundra.START-700<w.z<tundra.END:return
    if w.stage==2:
        import crumb
        if crumb.START-800<w.z<crumb.END or w.rift.phase=='chain' or w.rift.in_undertow:return
    if w.stage==3:
        import caldera
        if caldera.START-650<w.z<caldera.END:return
    if w.stage in (6,13) or w.boss or w.encounter or (w.stage==10 and w.mission.section):
        return
    cycle=(w.z+270*w.stage)//1640
    f=(w.z+270*w.stage)%1640/1070
    if f>=1:return
    sign=(-1)**(int(cycle)+w.stage)
    if int(cycle)%3==2:return
    x=sign*(810*f-405)
    y=105+12*math.sin(f*5)
    z=w.z+345
    view.draw_model(s,c,cruiser(),x,y,z,yaw=sign*1.29,roll=.17*sign)
    for j in range(2+(w.stage+int(cycle))%3):
        u=f-j*.057
        rx=sign*(353-u*815)
        ry=96+25*math.sin(8*u+j+w.stage)+j*12
        rz=z-62+24*j
        if .59<u<.655:
            age=(u-.59)/.065
            for k in range(6):
                size=(1-age)*7
                view.draw_model(s,c,gem(0,0,0,size,size,size,GOLD if k%2 else RED),
                                rx+math.sin(k*5)*age*33,ry+math.cos(k*5)*age*33,rz)
        if u>=.59:continue
        view.draw_model(s,c,model("sweep"),rx,ry,rz,yaw=-sign*1.76,roll=math.sin(u*13)*.78)
        if not .22<u<.59:continue
        for blue in (False,True):
            phase=(u*13+j*.3+.47*blue)%1
            if phase>.8:continue
            def point(v):
                k=v if blue else 1-v
                return c.project(x+(rx-x)*k,y+(ry-y)*k,z+(rz-z)*k)
            p,q=point(phase),point(phase+.19)
            if p and q:
                view.effect(c,z-c.z-32,lambda p=p,q=q,blue=blue:
                            pygame.draw.line(s,CYAN if blue else RED,p[:2],q[:2],2))
