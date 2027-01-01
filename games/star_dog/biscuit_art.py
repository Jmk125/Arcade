"""Foundry walls, machinery and hazards projected into the shared flight depth buffer."""
from functools import lru_cache
from math import sin,cos,pi,hypot
import math
import pygame as pg
import view,temple_art
from biscuit import START,LAB,TRAIN,FORK,MERGE,DIVE,GATES,TARGETS,pose
from types import SimpleNamespace

INK=(9,13,34)
STEEL=(60,79,110)
EDGE=(106,145,171)
MILK=(255,246,198)
GOLD=(255,187,56)
DOUGH=(201,100,36)
HOT=(255,64,47)
AQUA=(62,238,240)
MINT=(165,237,82)
LILAC=(195,120,255)

def hud(app):
    w=app.world
    m=w.mission
    if m.timer>0:
        app.panel((31,176,418,22),232)
        app.screen.fill(GOLD,(32,176,3,22))
        app.text("PA  /  "+m.message,16,MILK,(240,187))
    for j,p in enumerate(w.players):
        if not p.lives:continue
        label="OVERLOAD  %ds"%int(p.sugar+1) if p.sugar else "TREATS  %d/3"%p.snacks
        app.text(label,16,GOLD,(408 if j else 75,73 if p.timer else 57))
    if any(getattr(q,"shield",False) and 60<q.z-w.z<325 for q in w.things) and not m.holding:
        app.text("OVERLOAD  /  SHOOT RED SHIELD" if any(p.sugar for p in w.players) else "3 TREATS  /  BREAK RED SHIELDS",16,GOLD,(240,77))
    if m.holding:
        left=sum(1 for t in w.things if getattr(t,"device",None)==m.holding and not t.dead)
        app.text(TARGETS[m.holding]+"  "+str(left),18,GOLD,(240,65))
    elif w.encounter and not w.retreat:
        app.text(("SLIDE THE DOMES","PURPLE LOCKS / RED TRAPS","BREAK THE DISPENSER")[w.boss_round-1],16,AQUA,(240,58))
    elif 4100<w.z<FORK:app.text("LEFT / FANS    RIGHT / POWER",16,AQUA,(240,61))
    elif 10050<w.z<10860 and not m.lab:app.text("LAB ACCESS  /  SHOOT VIOLET KEY",16,LILAC,(240,62))

def scene(app,p):
    s,c,w=app.screen,app.cam,app.world
    z,t,m=w.z,w.time,w.mission
    if w.encounter:return
    if START[1]+20<z<START[5]-300:s.fill(INK)
    shaft=SimpleNamespace(z=z,turns=[(DIVE,-1),(DIVE+800,1)])
    @lru_cache(None)
    def axis(at):
        if 5800<z<8030:
            y,d,a=temple_art.bend(shaft,at)
            return 0,y,d+z-c.z,1,0,cos(a),sin(a)
        x,d,a=temple_art.bend(p,at)
        return x,0,d+z-c.z,cos(a),sin(a),1,0
    def point(x,y,at):
        u,v,d,ca,sa,cb,sb=axis(at)
        return u+ca*x-c.x,v+cb*(y-30)+30-c.y,d-sa*x-sb*(y-30)
    def poly(col,*verts):
        pts=[point(*v) for v in verts]
        if 280<pts[0][2] and z>3900:col=view.mix(col,INK,(pts[0][2]-280)/440)
        view.submit(c.faces,pts,col,300,135,True)
    def rect(x,y,q,a,b,col):
        poly(col,(x-a,y-b,q),(x+a,y-b,q),(x+a,y+b,q),(x-a,y+b,q))
    def box(x,y,q,a,b,h,col):
        rect(x,y,q-h,a,b,col)
        u=x+(a if x<c.x else -a)
        v=y+(b if y<c.y else -b)
        poly(view.mix(col,INK,.55),(u,y-b,q-h),(u,y+b,q-h),(u,y+b,q+h),(u,y-b,q+h))
        poly(view.mix(col,MILK,.18),(x-a,v,q-h),(x+a,v,q-h),(x+a,v,q+h),(x-a,v,q+h))
    def line(x,y,u,v,q,r,col):
        f=r/max(.001,hypot(u-x,v-y))
        a,b=(v-y)*f,(x-u)*f
        poly(col,(x-a,y-b,q),(x+a,y+b,q),(u+a,v+b,q),(u-a,v-b,q))
    def circle(x,y,q,r,col,n=10,a=0):
        poly(col,*[(x+r*cos(a+i*2*pi/n),y+r*sin(a+i*2*pi/n),q) for i in range(n)])
    def ring(x,y,q,r,b,col,n=12,a=0):
        for j in range(n):
            u,v=a+j*2*pi/n,a+(j+1)*2*pi/n
            poly(col if j%3 else view.mix(col,MILK,.27),
                 (x+r*cos(u),y+r*sin(u),q),(x+r*cos(v),y+r*sin(v),q),
                 (x+(r-b)*cos(v),y+(r-b)*sin(v),q),(x+(r-b)*cos(u),y+(r-b)*sin(u),q))
    def cookie(x,y,q,r,a):
        circle(x,y-1,q,r,DOUGH,10,a)
        circle(x,y,q-.3,r*.9,GOLD,10,a)
        circle(x,y,q-.5,r*.69,(246,158,62),10,a)
        for j in range(5):
            u=a+j*1.2566
            circle(x+r*.49*cos(u),y+r*.49*sin(u),q-.7,r*.12,(111,48,29),4)
    def fan(x,y,q,r,a):
        ring(x,y,q,r,3,STEEL,16,a)
        for j in range(6):
            u=a+j*pi/3
            line(x,y,x+r*.84*cos(u),y+r*.84*sin(u),q-1,r*.12,EDGE)
        circle(x,y,q-2,r*.35,INK)
        circle(x,y,q-3,r*.22,HOT)
    if z<4010:
        # Docking wheel, counter-rotating spokes and photovoltaic wings.
        q=3990
        if z<3390:
            ring(0,30,q,264,55,STEEL,32,t*.14)
            ring(0,30,q-5,253,5,AQUA,32,t*.14)
            for j in range(8):
                a=t*.14+j*pi/4
                line(0,30,245*cos(a),30+245*sin(a),q,13,EDGE)
                circle(234*cos(a),30+234*sin(a),q-3,17,GOLD,6)
        for d in (-1,1):
            box(d*146,30,q,66,123,12,STEEL)
            box(0,30+d*107,q,84,36,12,STEEL)
            rect(d*82,30,q-14,2,70,AQUA)
            for j in range(6):
                rect(d*136,-56+j*33,q-14,36,11,INK)
                rect(d*136,-56+j*33,q-15,29,2,GOLD)
        if z<3400:
            for j in range(6):
                q=500+j*550
                if not -50<q-z<730:continue
                d=(-1)**j
                for side in (-1,1):
                    box(side*129,30,q,9,13,20,EDGE)
                    for k in range(-3,4):
                        box(side*128,30+19*k,q,41,8,2,(50,75,158))
                        rect(side*124,30+19*k,q-3,37,.65,AQUA)
                x=d*(117+44*sin(t*.65+j))
                box(x,63,q-95,26,11,31,EDGE)
                box(x,63,q-129,14,7,4,STEEL)
                rect(x,63,q-134,11,2,AQUA)
                fan(-d*76,0,q-86,13,t)
                # Commercial holo-billboard.
                # Mount on the camera-facing side, clear of the solar-panel bank.
                u=point(-d*88,68,q-52)
                if u[2]>48:
                    def ad(u=u,j=j):
                        k=300/u[2]
                        x,y=240+u[0]*k,135-u[1]*k
                        image=advert(j%2)
                        size=int(97*k),int(28*k)
                        s.blit(pg.transform.smoothscale(image,size),(x-size[0]//2,y-size[1]//2))
                    view.effect(c,u[2],ad)
    def deck(x,y,at):
        # Warehouse rotates around the rail. Loose objects stay in inertial space.
        a=t*.32 if 16100<=at<21100 else .0018*(at-21100)+t*.65 if 21100<=at<25800 else 0
        return x*cos(a)-y*sin(a),30+y*cos(a)+x*sin(a),at
    for q in range(int((z-96)//48)*48,int(z+535),48):
        if not 3984<=q<26160:continue
        lab=m.lab and LAB<=q<LAB+1100
        factory=9000<=q<16100
        drift=16100<=q<21100
        suction=21100<=q<25800
        rim=LILAC if lab else (HOT if sin(t*6)>0 else GOLD) if drift else GOLD if factory else HOT if suction else AQUA
        radius=135 if drift or factory else 95
        for j in range(8):
            a,b=(j-.5)*pi/4,(j+.5)*pi/4
            def v(u,r,at):return deck(r*cos(u),r*sin(u),at)
            shade=((25,38,62),(40,58,81),(29,49,78))[j%3]
            if drift:shade=view.mix(shade,(112,23,42),.28+.25*sin(5*t))
            poly(shade,v(a,radius,q),v(b,radius,q),v(b,radius,q+48),v(a,radius,q+48))
            poly(STEEL,v(a,radius-2,q),v(a+.06,radius-2,q),v(a+.06,radius-2,q+48),v(a,radius-2,q+48))
            if q%96==0:
                poly(EDGE,v(a,radius,q),v(b,radius,q),v(b,radius-6,q),v(a,radius-6,q))
                poly(rim,v(a+.18,radius-6,q-1),v(b-.18,radius-6,q-1),v(b-.18,radius-9,q-1),v(a+.18,radius-9,q-1))
        if factory:
            for d in (-1,1):
                box(d*83,0,q,15,6,24,STEEL)
                box(d*83,7,q,14,1,22,INK)
                # Continuous belt with product moving towards the packing line.
                cookie(d*82,15,q+(t*28)%48-24,8,t)
                if lab:
                    box(d*74,34,q,11,26,11,(65,49,112))
                    rect(d*74,34,q-12,9,21,(102,207,174))
                    cookie(d*74,32+3*sin(t+q),q-14,7,t)
                    for u in (-1,1):circle(d*74+u*3,34,q-16,1.6,INK,5)
                    rect(d*74,42,q-16,6,1,MILK)
                elif q%96==0:
                    box(d*87,81,q,7,23,7,EDGE)
                    box(d*87,54+12*sin(t*3+q),q,15,6,9,GOLD)
            if TRAIN<q<TRAIN+1480:
                for d in (-1,1):
                    box(34*d,-6,q,4,4,24,STEEL)
                    box(34*d,-1,q,2,1,24,AQUA)
        if drift:
            for j in range(12):
                a=q*1.73+j*2.4+t*.13
                r=50+(j*13+q)%57
                x,y=r*cos(a),30+r*sin(a)
                if j<2:box(x,y,q,7,6,8,DOUGH)
                elif j<5:cookie(x,y,q-j*2,4,t)
                else:circle(x,y,q,2,GOLD,6)
        if suction:
            for j in range(4):
                u=t+q+j*pi*.5
                line(64*cos(u),30+64*sin(u),78*cos(u),30+78*sin(u),q,1.4,MILK)
    if abs(z-FORK)<480:
        box(0,30,FORK,6,69,9,STEEL)
        for d in (-1,1):
            for j in (-1,1):line(d*22,30+j*6,d*32,30,FORK-8,2,AQUA)
    for at,k in GATES:
        if not -55<at-z<495 or m.lab and LAB<at<LAB+1100:continue
        k,x,y=pose(w,p,at,k)
        if k=="ring":
            ring(x,y,at,117,93,STEEL,20,t)
            ring(x,y,at-1,26,2,AQUA,20,t)
        elif k in ("fan","mixer"):
            line(-89*cos(x),30-89*sin(x),89*cos(x),30+89*sin(x),at,6,EDGE)
            line(-89*cos(x),30-89*sin(x),89*cos(x),30+89*sin(x),at-1,2,HOT)
            circle(0,30,at-3,10,GOLD)
            if k=="mixer":ring(0,30,at,74,8,DOUGH,12,x)
        elif k in ("arc","scanner"):
            for j in range(16):
                line(-80+j*10,y,-70+j*10,y+(3*sin(j+t*26) if k=="arc" else 0),at,3,LILAC if k=="arc" else HOT)
            rect(0,y,at-1,81,.6,MILK)
        elif k=="weld":
            box(x,72,at,10,10,8,STEEL)
            rect(x,29,at-2,3,35,AQUA)
            rect(x,30,at-3,1,36,MILK)
        elif k in ("press","arm"):
            bottom=y if k=="press" else y-9
            box(x,85,at,8,81-bottom,8,EDGE)
            box(x,bottom+10,at,81 if k=="press" else 12,10,10,DOUGH)
            rect(x,bottom+2,at-11,81 if k=="press" else 12,1.5,GOLD)
        elif k=="roller":
            for d in (-1,1):
                box(0,y+d*34,at,85,18,13,STEEL)
                for j in range(6):rect(0,y+d*(16+(j*6+t*21)%36),at-14,85,1,EDGE)
                rect(0,y+d*16,at-15,85,1.2,GOLD)
        elif k=="seal":
            for d in (-1,1):
                box(x+72*d,30,at,48,66,8,STEEL)
                rect(x+24*d,30,at-9,2,66,HOT)
        elif k=="oven":
            rect(0,y-26,at,89,26,HOT)
            for j in range(21):rect(j*8-80,y-15+4*sin(t*17+j),at-1,3,12,GOLD)
    for stop in (3650,8250):
        if -65<stop-z<490 and any(not q.dead and getattr(q,"device",None) in ("generator","lock") and q.z==stop for q in w.things):
            for d in (-1,1):
                box(40*d,30,stop+31,40,72,6,STEEL)
                rect(3*d,30,stop+23,2,66,HOT)
                for j in range(8):rect(40*d,j*14-20,stop+23,29,1,INK)
    for q in w.things:
        if q.dead or q.z<z-5:continue
        x,y,at=q.x,q.y,q.z
        k=getattr(q,"device",q.kind)
        if k in ("ultimate","biscuit"):
            r=14 if k=="ultimate" else 6
            cookie(x,y,at,r,t*2)
            ring(x,y,at-1,r+2,1,LILAC if r==14 else AQUA,10,t)
        elif k in ("generator","gravity","lock","turbine","key"):
            r=q.radius
            ring(x,y,at,r+3,5,EDGE,10,t*.6)
            if k=="turbine":fan(x,y,at-1,r,t*3)
            else:
                circle(x,y,at-1,r-2,MILK if q.flash else LILAC if k=="key" else HOT,8,t)
                ring(x,y,at-2,r*.6,1.5,GOLD,5,-t)
                circle(x,y,at-3,r*.28,MILK)
            rect(x,y-r-6,at,r,1.6,INK)
            rect(x-r+r*q.hp/q.cap,y-r-6,at-1,r*q.hp/q.cap,1,GOLD)
        elif k in ("train","crate","barrier"):
            a,b=(18,12) if k=="train" else (18,32) if k=="barrier" else (12,12)
            box(x,y,at,a,b,22 if k=="train" else 12,DOUGH if not q.flash else MILK)
            u=at-24 if k=="train" else at-14
            for d in (-1,1):line(x-a,y+d*b,x+a,y-d*b,u,2,GOLD)
            if k=="train":
                box(x,y,at-25,16,8,2,STEEL)
                rect(x,y+2,at-28,12,3,AQUA)
                rect(x,y-6,at-28,14,1,HOT)
        elif k in ("warden","sentry"):
            heavy=k=="warden"
            col=AQUA if q.stun else HOT
            for side in (-1,1):
                box(x+side*9,y,at,2.5,5,4,EDGE)
                rect(x+side*9,y-1,at-5,1,3,col)
                line(x+side*5,y+4,x+side*11,y+8,at-3,1,GOLD)
            circle(x,y,at-5,9 if heavy else 7,STEEL,8,t*.5)
            circle(x,y,at-6,6,INK,8)
            rect(x,y,at-7,5,1.8,col)
            circle(x,y,at-8,2.7,MILK if q.flash else GOLD)
            if heavy:
                ring(x,y,at-9,14,1.6,MILK if q.flash else col,8,t)
                for j in range(4):
                    a=t+j*pi/2
                    circle(x+14*cos(a),y+14*sin(a),at-10,1.8,GOLD,4)
                rect(x,y-17,at-7,9,1.3,INK)
                rect(x-9+9*q.hp/q.cap,y-17,at-8,9*q.hp/q.cap,.85,col)
            if q.stun:
                for j in (-1,1):line(x+j*6,y+10,x+j*3,y+15,at-9,1,MINT)
        elif k in ("fighter","guard","repair"):
            col=MINT if k=="repair" else HOT
            for d in (-1,1):
                poly(EDGE,(x,y,at),(x+d*18,y+7,at+6),(x+d*10,y-4,at))
                circle(x+d*10,y,at,3,col)
            circle(x,y,at-1,7,STEEL,6)
            circle(x,y,at-2,4,MILK if q.flash else col,5,t)
            if k=="repair":
                rect(x,y,at-3,1,4,INK)
                rect(x,y,at-3,4,1,INK)
                if q.link:line(x,y,q.link.x,q.link.y,at-4,.85,MINT)

@lru_cache(2)
def advert(index):
    from arcade_type import Face
    s=pg.Surface((110,32))
    s.fill(INK)
    col=(GOLD,AQUA)[index]
    pg.draw.rect(s,col,s.get_rect(),2)
    word=Face(22).render(("BARK BITES","FETCH FUEL")[index],False,col)
    s.blit(word,word.get_rect(center=(55,16)))
    return s

@lru_cache(None)
def mechanism_mesh(part):
    from dream_mesh import plate,lathe,rim
    if part=="cylinder":
        return (lathe(0,0,0,[(-6,6),(-4,8),(2,8)],LILAC,10)
                +rim(0,0,-7,4,INK)+view.box(0,0,-9,2,8,1,MILK))
    if part=="hatch":
        return plate(0,0,-2,22,14,3,(255,105,26))+rim(0,0,-3,4,HOT)
    if part=="mechanic":
        return view.box(0,0,0,14,11,6,STEEL)+rim(0,0,-4,5,MINT)+view.box(0,0,-7,2,7,1,INK)+view.box(0,0,-7,7,2,1,INK)
    if part=="wing":
        return plate(0,0,0,34,50,10,STEEL)+plate(0,0,-2,30,47,3,(137,164,99))+rim(0,0,-4,13,INK)+rim(0,0,-5,10,DOUGH)
    if part=="chute":
        return plate(0,0,0,45,38,9,STEEL)+plate(0,0,-1,39,32,2,INK)+view.box(0,12,-4,38,3,3,GOLD)
    return rim(0,0,0,8,INK)+rim(0,0,-2,5,HOT)

def trap(s,c,e):
    from dream_mesh import hull,part
    h=e.head
    draw=view.draw_model
    if e.unfold:
        for d in (-1,1):
            draw(s,c,mechanism_mesh("wing"),d*(36+25*e.unfold),31,h.z+6,yaw=d*1.3*(1-e.unfold))
        draw(s,c,mechanism_mesh("chute"),0,31+39*e.unfold,h.z+11)
    draw(s,c,hull(5),h.x,h.y,h.z)
    if e.w.boss_round>=2:
        for u in e.parts:
            if u.dead:continue
            x,y=u.x,u.y-31
            length=hypot(x,y)
            arm=view.box(0,0,0,length,4,3,EDGE)+view.box(0,0,-2,length,1,1,GOLD)
            draw(s,c,arm,x/2,31+y/2,h.z-10,roll=-math.atan2(y,x))
    for u in e.parts:
        if u.dead:continue
        if e.w.boss_round>1:
            draw(s,c,mechanism_mesh("cylinder"),u.x,u.y+13*u.slide,u.z,roll=h.t*3,tint=MILK if u.flash else None)
        else:
            draw(s,c,part("slider",5),u.x,u.y-11*u.slide,u.z,tint=MILK if u.flash else None)
        if u.slide>.25:draw(s,c,part("treat",5),u.x,u.y,u.z-3,tint=MILK if u.flash else None)
    for q in e.tools:
        if q.dead:continue
        draw(s,c,mechanism_mesh(q.role),q.x,q.y,q.z,tint=MILK if q.flash else None)
        if q.role=="cannon":
            draw(s,c,mechanism_mesh("hatch"),q.x,q.y+10*q.slide,q.z,pitch=-1.45*q.slide)
        if q.link:
            for j in range(9):
                f=(j+h.t*3)%9/9
                draw(s,c,view.gem(0,0,0,1,1,1,MINT),q.x+(q.link.x-q.x)*f,q.y+(q.link.y-q.y)*f,q.z)
