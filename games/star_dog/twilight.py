'''Twilight's articulated polygon models, flight course and bedside epilogue.'''
from functools import lru_cache
import math
import random
import pygame as pg
import view
from view import box, flat, gem, solid, draw_model, mix, collar
from dream_mesh import lathe
from flight_art import WHITE, GOLD, ICE, INK, STEEL
from pursuit import FORMS

PINK=(255,118,203)
BLUE=(75,129,250)
LILAC=(173,141,255)
FUR=(220,151,77)
CREAM=(255,225,164)
MASK=(36,31,54)
GREY=(139,136,167)
D=pg.draw


def limb(a,b,r,q,col):
    # Two rings perpendicular to the axis of the bone.
    v=pg.Vector3(b)-a
    u=v.cross((1,0,0) if abs(v.x)<.9*v.length() else (0,0,1)).normalize()
    w=v.cross(u).normalize()
    pts=[tuple(pg.Vector3(p)+axis*scale) for p,scale in ((a,r),(b,q)) for axis in (u,w,-u,-w)]
    return solid(pts,[(0,1,2,3),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],col)


@lru_cache(144)
def animal(n,frame,look,decoy):
    phase=frame*math.tau/20
    coat=(FUR,(214,205,235),GREY)[n]
    length=(9,6,8)[n]
    chest=(1,0,0)[n]
    m=gem(0,0,0,6,6,length+3,coat,8)
    m+=gem(0,0,-length*.54,5.6,5.7,6,coat,7)
    # Hind feet tuck under on recovery. Forelegs reach forward on landing.
    for side in (-1,1):
        for front in (-1,1):
            a=phase+side*.54+(math.pi if front>0 else 0)
            stride=math.sin(a)
            z=front*length*.55
            lift=max(0,-math.cos(a))
            hip=(side*3,0,z)
            knee=(side*3.6,-5+lift*2,z-front*2+stride*3)
            ankle=(side*3.6,-11+lift*5,z+stride*7)
            m+=limb(hip,knee,2.8,1.55,coat)
            m+=limb(knee,ankle,1.5,1,coat)
            m+=gem(*ankle,1.35,1.5,2.4,MASK if n==0 else WHITE,5)
    # Turn the head over a shoulder as the animal gets ready to bolt.
    x=5 if look else 0
    y=10 if n==0 else 5
    z=length-3 if not look else 0
    m+=limb((0,chest,length*.45),(x,y,z),4.3,3.5,coat)
    m+=gem(x,y,z,5,5,5,coat,8)
    if look:
        m+=gem(x,y-1,z-4,3.7,2.8,3,CREAM,7)
        m+=gem(x,y,z-6.7,1.5,1,1,INK)
    for side in (-1,1):
        if look:
            if n==2:
                m+=gem(x+side*2.4,y+1,z-3.4,3.1,2.1,1.7,MASK)
            m+=gem(x+side*2.2,y+1,z-4.8,1.1,1.35,1,INK)
            m+=gem(x+side*2.2,y+1.5,z-5.7,.45,.45,.5,WHITE,4)
        ear=(x+side*3,y+3,z)
        tip=(x+side*(5 if n==1 else 8),y+(15 if n==1 else 7),z-2+math.sin(phase)*2)
        m+=limb(ear,tip,2.5,.7,coat if n!=2 else MASK)
        m+=limb((ear[0],ear[1],ear[2]-1.7),(tip[0],tip[1]-1,tip[2]-1),1.1,.4,PINK)
        if n==0:
            root=(x+side*2,13,z)
            fork=(x+side*8,17,z-2)
            m+=limb(root,fork,1.5,1.1,BLUE)
            m+=limb(fork,(x+side*13,23,z),1.2,.4,ICE)
            for j in (0,1):
                m+=limb((x+side*(4+4*j),15+2*j,z-1),(x+side*(4+3*j),21+3*j,z-3),1,.25,ICE)
    if n==2:
        last=(0,0,-5)
        for j in range(6):
            p=(math.sin(phase)*j*.62,1+j*1.45,-8-j*1.55)
            m+=limb(last,p,3.5,3.5 if j<5 else 1,ICE if j%2 else MASK)
            last=p
    else:
        m+=gem(0,.6,-length-2,3.6,3.6,3.5,WHITE if n==0 or decoy else ICE,7)
    return m


@lru_cache(3)
def tree(n):
    if n==1:
        m=lathe(0,0,0,[(0,14),(32,10),(47,8),(57,5)],(147,85,129),6,True)
        for y in (14,34):
            m+=lathe(0,y,0,[(0,11),(3,11)],(222,143,149),6,True)
        return m
    if n==2:
        m=box(0,15,0,35,30,29,(86,73,135))
        m+=solid([(-20,29,-17),(20,29,-17),(0,44,-17),(-20,29,17),(20,29,17),(0,44,17)],
                 [(0,1,2),(3,4,5),(0,1,4,3),(0,2,5,3),(1,2,5,4)],(159,65,102))
        m+=box(9,38,4,5,11,5,STEEL)
        for x in (-11,11):
            m+=box(x,18,-15,7,9,1,GOLD)
            m+=box(x,18,-16,1,9,1,INK)
        return m+box(0,8,-15,8,16,1,(49,39,80))
    m=box(0,22,0,6,44,6,(71,45,77))
    for i in range(3):
        m+=gem(0,25+i*11,0,17-i*3,19,17-i*3,(27,78+i*16,112),6)
    for x in (-8,6):
        m+=box(x,2,-6,2,5,2,CREAM)+gem(x,5,-6,5,3,5,PINK,6)
    return m


@lru_cache(1)
def sky():
    s=pg.Surface((480,270))
    rng=random.Random(32)
    for y in range(270):
        c=mix((10,11,46),(108,69,174),y/111) if y<111 else mix((108,69,174),PINK,(y-111)/32)
        s.fill(c,(0,y,480,1))
    for j in range(230):
        s.set_at((rng.randrange(480),rng.randrange(127)),WHITE)
    for r,c in [(45,(112,99,193)),(41,(163,164,240)),(38,(209,240,255)),(35,(255,244,199))]:
        D.circle(s,c,(348,87),r)
    for x,y,r in [(329,76,8),(340,65,5),(361,101,9),(367,87,4)]:
        D.circle(s,(234,218,187),(x,y),r)
    for j in range(2):
        for x in range(-40,520,25):
            D.polygon(s,((87,65,142),(48,47,103))[j],[(x-48,148),(x,rng.randrange(88+j*19,130)),(x+62,148)])
    return s


def landscape(s,cam,t,e=None):
    s.blit(sky(),(0,0))
    s.fill((63,53,113),(0,145,480,125))
    base=int(cam.z//26)
    for i in range(base+21,base-1,-1):
        z=i*26
        n=e.biome(z) if e else 0
        k=300/max(5,z-cam.z)
        q=300/max(5,z+26-cam.z)
        y=135+cam.y*k
        v=135+cam.y*q
        if v>270:
            continue
        ground=((26,84,91),(69,128,118),(43,44,80))[n]
        c=mix(ground,(119,95,167),max(0,(z-cam.z)/560)+.065*(i%2))
        s.fill(c,(0,int(v),480,int(y-v)+2))
        for side in (-1,1):
            a=side*39-cam.x
            D.polygon(s,(123,125,185) if n==2 else mix(c,ICE,.18),
                      [(240+a*q,v),(240+a*k,y),(240+(a+3)*k,y),(240+(a+3)*q,v)])
        if n==2 and i%2:
            D.line(s,GOLD,(240-cam.x*q,v),(240-cam.x*k,y),2)
    for i in range(base+20,base,-1):
        z=i*26
        n=e.biome(z) if e else 0
        if i%2 and n!=0:
            continue
        x=(-1 if i%2 else 1)*(72+11*math.sin(i))
        if n and i%4:
            x=-x
        draw_model(s,cam,tree(n),x,0,z)
    if e and e.phase=="attack" and e.form in (0,2):
        # Fixed world spacing keeps the ground moving under the runner.
        for index in range(int(cam.z//60)+6,int(cam.z//60),-1):
            z=index*60
            x=22*math.sin(index*.33)
            if e.form==2:
                draw_model(s,cam,rooftop(),x,0,z)
            elif index%3==0:
                draw_model(s,cam,log(),x,2,z)
    for i in range(42):
        p=cam.project(i*41%142-71,5+i*23%44+math.sin(t*2+i),cam.z+(i*61-cam.z)%360)
        if p:
            D.circle(s,GOLD if i%2 else ICE,p[:2],1+int(math.sin(t*4+i)>.8))


@lru_cache(16)
def gate(n,y):
    m=[]
    for sign in (-1,1):
        if n==0:
            m+=box(sign*23,31,0,12,62,11,(83,46,77))
            m+=gem(sign*23,51,0,12,17,13,(24,116,133))
        elif n==1:
            m+=box(sign*30,30,0,26,60,19,(128,77,128))
        else:
            m+=box(sign*31,25,0,28,50,12,(73,62,119))
            for j in range(4):
                m+=box(sign*31,8+j*11,-7,12,5,1,GOLD)
        m+=box(sign*17,y,-7,1,28,1,ICE)
    c=((112,68,92),(110,76,142),(174,80,106))[n]
    for sign in (-1,1):
        m+=box(0,y+sign*17,0,43,6,13,c)
        m+=box(0,y+sign*14,-7,34,1,1,ICE)
    if n==0:
        m+=limb((-20,y-17,0),(20,y-17,0),3.3,3.5,(171,103,73))
        for side in (-1,1):
            m+=limb((side*21,y+8,0),(side*11,y+18,0),3,1,(120,72,78))
            m+=gem(side*12,y+20,0,9,5,8,(43,131,127),6)
    if n==2:
        for j in range(-15,16,5):
            m+=box(j,(y-15)/2,0,4,y-15,2,(170,105,113))
        for sign in (-1,1):
            m+=solid([(sign*17,49,-7),(sign*45,49,-7),(sign*31,60,-7),(sign*31,50,9)],
                     [(0,1,2),(0,2,3),(3,1,2),(0,1,3)],(195,76,123))
    if n==1 and y<25:
        for sign in (-1,1):
            m+=box(sign*26,y,24,16,29,52,(80,47,98))
        m+=box(0,y+17,24,45,6,52,(88,57,113))
    return m


@lru_cache(1)
def ball():
    m=oval(0,0,0,5,5,5,(198,255,61))
    for side in (-1,1):
        prev=None
        for j in range(-4,5):
            x=side*(1.7+.094*j*j)
            point=(x,j*.82,-math.sqrt(max(.1,25-x*x-(j*.82)**2)))
            if prev:
                m+=limb(prev,point,.24,.24,WHITE)
            prev=point
    return m


@lru_cache(3)
def rubbish(j):
    if j==0:
        return lathe(0,0,0,[(-4,3),(3,4),(4,4.5)],STEEL,8,True)+box(0,4,0,9,1,9,ICE)
    if j==1:
        return sum((limb((0,3,0),(i*5,-2,0),1.8,.7,GOLD) for i in (-1,0,1)),[])
    return ball()


@lru_cache(1)
def rooftop():
    m=box(0,4,0,35,8,29,(64,49,95))+box(0,9,0,38,2,30,(184,78,110))
    for x in (-11,0,11):
        m+=box(x,4,-15,5,4,1,GOLD)
    return m


@lru_cache(1)
def log():
    return limb((-17,0,0),(17,0,0),3,3,(142,84,65))


def quarry(s,cam,e):
    h=e.head
    if e.gap>420:
        return
    f=h.t*9
    n=e.form
    scale=1
    if e.phase=="morph":
        k=e.clock/1.6
        scale=abs(1-2*k)
        n+=int(k>.5)
        for j in range(24):
            a=j*2.4+h.t*3
            r=math.sin(k*math.pi)*27
            D.circle(s,ICE if j%2 else PINK,cam.project(h.x+r*math.cos(a),h.y+r*math.sin(a),h.z)[:2],2)
    if scale<.05:
        return
    look=(e.phase=="run" and e.clock<1.4) or (n==2 and e.shot_time<.52)
    frame=int(f*20/math.tau)%20
    yaw=.37*math.cos(h.t*(.68,1.05,.86)[n])
    if n==1 and e.phase=="attack" and e.clock%6<3:
        f=e.clock%6
        for side in (-1,1):
            x=h.x+side*(18+18*f)
            draw_model(s,cam,animal(n,frame,False,True),x,h.y+4+side*5*math.sin(4*f),h.z+15+10*f,
                       yaw=side*.45,scale=.86)
    if n==2 and e.phase=="attack":
        draw_model(s,cam,rubbish(0),h.x-11,14,h.z,roll=min(1,max(0,1.25-e.shot_time)*3)*1.4)
    p=cam.project(h.x,10 if n==2 else 1,h.z)
    D.ellipse(s,(29,30,62),(p[0]-8*p[2],p[1]-2*p[2],16*p[2],4*p[2]))
    draw_model(s,cam,animal(n,frame,look,False),h.x,h.y,h.z,yaw=yaw,
               tint=WHITE if e.target.flash>.03 else None,scale=scale)
    if e.target.radius:
        a=e.target
        x,y,k=cam.project(a.x,a.y,a.z)
        for j in range(4):
            ang=j*math.pi/2+h.t
            D.circle(s,ICE,(x+10*k*math.cos(ang),y+10*k*math.sin(ang)),2)


@lru_cache(1)
def hoop():
    return collar()


def course(s,cam,e,item):
    z,x,y,i=item
    draw_model(s,cam,gate(e.form,y),x,0,z)
    draw_model(s,cam,hoop(),x,y,z-2)
    for j in range(4):
        f=(j+1)/5
        u=x*f+(3 if j%2 else -3)
        p=cam.project(u,2,z-130+130*f)
        if p and 0<p[1]<270:
            r=max(1,round(p[2]*1.3))
            D.circle(s,ICE,p[:2],r)
            for b in (-1,0,1):
                D.circle(s,ICE,(p[0]+b*r,p[1]-r*1.55),max(1,r//2))


def hud(app,e):
    label=e.message if e.timer else ("FIRE!" if e.phase=="attack" else
        "SHIFTING" if e.phase=="morph" else "PURSUIT" if e.gap>408 else
        "CLOSING" if e.phase=="chase" else "RUNNING")
    app.panel((132,50,216,34),218)
    app.text(FORMS[e.form],16,ICE,(141,61),"midleft")
    app.text(label,16,GOLD,(240,61))
    app.text("%d M"%e.gap,16,WHITE,(338,61),"midright")
    app.screen.fill(STEEL,(144,72,192,3))
    app.screen.fill(ICE,(144,72,int(192*(1-e.gap/500)),3))
    D.circle(app.screen,PINK,(336,73),4)


def oval(x,y,z,w,h,d,c):
    model=lathe(0,0,0,[(-.98,.19),(-.69,.73),(0,1),(.69,.73),(.98,.19)],c,10)
    return [([(x+a*w,y+b*h,z+u*d) for a,b,u in pts],col,double) for pts,col,double in model]


@lru_cache(1)
def dog():
    m=oval(-7,1,0,18,9,9,CREAM)
    m+=oval(9,1,-5,11,9,10,CREAM)
    m+=oval(15,-2,-12,7,4,6,WHITE)
    m+=oval(18,-1,-17,2.9,2,2,MASK)
    m+=oval(3,1,-12,4,8,4,FUR)
    for x in (10,18):
        m+=limb((x-1.6,2,-14),(x,1,-15),.48,.45,MASK)
        m+=limb((x,1,-15),(x+1.6,2,-14),.45,.4,MASK)
    m+=limb((-22,0,1),(-30,-4,-6),3,2,FUR)
    m+=limb((-30,-4,-6),(-25,-6,-14),2,1.6,CREAM)
    return m


def epilogue(app):
    s,w=app.screen,app.world
    t=w.end_wait
    cam=view.Camera()
    if t<3.6:
        cam.z=-54
        cam.y=16
        landscape(s,cam,w.time,w.encounter)
        z=max(0,82-31*t)
        y=12+abs(math.sin(t*4))*max(0,6-2*t)
        draw_model(s,cam,ball(),0,y,z,yaw=t*4)
        for i in range(45):
            a=i*2.4+t
            r=120*max(0,1-t*.45)*(1+i%4*.4)
            D.circle(s,(ICE,PINK,GOLD)[i%3],(240+r*math.cos(a),147+r*math.sin(a)),2)
        if t>2:
            app.text("FETCH!",40,GOLD,(240,56))
    else:
        t-=3.6
        s.fill((19,18,53))
        for j in range(9):
            s.fill((33,30,71),(j*61,0,3,170))
        s.blit(sky(),(306,-21),(260,0,154,128))
        for x in (300,380,460):
            s.fill(INK,(x,0,7,116))
        s.fill(STEEL,(293,107,179,10))
        s.fill(INK,(0,165,480,105))
        cam.z=-77+min(5,t)
        cam.y=5
        draw_model(s,cam,oval(0,-11,0,48,7,30,(161,49,85)),0,0,0)
        draw_model(s,cam,oval(0,-8,0,45,5,28,(240,104,121)),0,0,0)
        draw_model(s,cam,dog(),0,math.sin(t*3)*.35,0,pitch=.04)
        for j,x in enumerate((-15,-8,0,5)):
            f=math.sin(t*15+j*2)*max(0,1-t/6)*(1 if t%2<1.3 else .15)
            paw=(x+2+f*2,-5+f*.8,-18-j%2*2-f*2)
            m=limb((x,0,-4),(x-1,-3,-12),2.6,2,CREAM)
            m+=limb((x-1,-3,-12),paw,2,1.7,CREAM)
            m+=oval(*paw,2.6,1.8,2.6,WHITE)
            draw_model(s,cam,m,0,0,0)
        draw_model(s,cam,ball(),28,-3,-5,yaw=.7,scale=.85)
        app.panel((45,215,390,42),230)
        app.text("BAXTER   /   Lucy? Are you even listening to me?" if t<3 else
                 "LUCY   /   I almost had him...",18,WHITE,(240,236))
    alpha=max(0,1-abs(t if w.end_wait>=3.6 else t-3.6)/.52)
    if alpha:
        veil=pg.Surface((480,270))
        veil.fill((24,17,57))
        veil.set_alpha(int(alpha*255))
        s.blit(veil,(0,0))
