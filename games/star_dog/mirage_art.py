"""Sunlit canyons and articulated guardians of Mirage."""
import math, random
from functools import lru_cache
import pygame as pg
import terrain
from view import FAR
from view import Camera, box, flat, solid, gem, mix, ring, draw_model as draw
from twilight import limb,oval
from catharsis import RADIUS,pos,aim,clamp
from mirage import NAMES,DURATIONS,RUINS,orbit
import flight_art,view

D=pg.draw
INK=(22,15,44)
OBSIDIAN=(46,37,69)
BLUE=(44,80,110)
TEAL=(32,241,220)
GOLD=(255,192,53)
LIGHT=(255,243,182)
SAND=(235,151,67)
ROCK=(166,64,43)
DARK=(89,38,52)
RED=(255,78,21)


@lru_cache(None)
def sky():
    s=pg.Surface((960,280))
    for y in range(280):
        col=mix((36,27,91),(223,70,89),min(1,y/196))
        if y>196:col=mix(col,(255,198,92),(y-196)/84)
        s.fill(col,(0,y,960,1))
    for x,y,r in [(335,196,47),(407,158,18)]:
        for j,color in [(6,(250,133,66)),(2,GOLD),(0,LIGHT)]:
            D.circle(s,color,(x,y),r+j)
    for i in range(3):
        points=[]
        for x in range(0,961,8):
            a=x*math.tau/960
            y=242+14*i+12*math.sin(a*(7+i)+i)+6*math.cos(a*19)
            points.append((x,y))
        D.polygon(s,[(149,59,71),(195,83,57),SAND][i],points+[(960,280),(0,280)])
    rng=random.Random(81)
    for _ in range(80):
        x=rng.randrange(960)
        y=rng.randrange(216,268)
        s.fill((237,136,76),(x,y,rng.randrange(3,40),1))
    return s


def desert(s,yaw,h,t):
    s.fill((36,27,91))
    dx=int(yaw*960/math.tau)%960
    for off in (-dx,960-dx):
        s.blit(sky(),(off,h-280))
    if h<s.get_height():
        s.fill(SAND,(0,max(0,h),480,270))
        for j in range(11):
            y=h+int(((j+t*.7)%11)**2*1.45)
            if y<0 or y>290:continue
            pts=[(x,y+math.sin(x*.022+t*.7+j)*min(11,(y-h)*.14)) for x in range(0,501,25)]
            D.polygon(s,(216,119,57),pts+[(500,y+13),(0,y+13)])
            D.lines(s,(255,190,92),False,pts,2)
    top,bottom=max(0,h-30),min(s.get_height(),h+3)
    if bottom>top:
        haze=s.subsurface((0,top,480,bottom-top)).copy()
        for y in range(top,bottom,2):
            shift=round(1.6*math.sin(y*.4+6*t))
            if shift:s.blit(haze,(shift,y),(0,y-top,480,2))
    for i in range(30):
        x=(t*93+i*177)%510-25
        y=h+(i*59)%151
        D.line(s,(255,208,119),(x,y),(x+11,y))


@lru_cache(None)
def mesa(i):
    m=[]
    for y,r,h,col in [(0,40,20,DARK),(19,36,31,ROCK),(48,35,7,SAND),(54,33,24,ROCK),(77,35,5,SAND)]:
        for j in range(7):
            a,b=j*math.tau/7,(j+1)*math.tau/7
            def v(k,d,l):
                return d*math.cos(k),l,d*math.sin(k)
            m+=flat([v(a,r,y),v(b,r,y),v(b,r-2,y+h),v(a,r-2,y+h)],col)
    m+=box(6,85,2,26,9+i*6,31,ROCK)
    return m


class Pyramid(list):
    # Include the tip even when the base is outside the chase camera.
    radius=68


@lru_cache(None)
def pyramid():
    # Each row shares its upper edge with the next. No internal floors or
    # overlapping trim for the painter to sort through the sloped walls.
    mesh=Pyramid()
    rows=[(-1,40),(2,39),(10,34),(12,32.75),(17,29.625),
          (19,28.375),(21,27.125),(23,25.875),(32,20.25),
          (34,19),(43,13.375),(45,12.125),(54,6.5),(58,5.75),(68,0)]
    for side in range(4):
        def vertex(x,y,r):
            return ((x,y,-r),(r,y,x),(-x,y,r),(-r,y,-x))[side]
        for (y,r),(top,rt) in zip(rows,rows[1:]):
            color=GOLD if y>=54 else ROCK if y in (-1,10,21,32,43) else SAND
            # Cut the entrance directly into the front slope.
            cuts=(-7,-5,5,7) if side==0 and y<19 else ()
            lower=(-r,*cuts,r)
            upper=(-rt,*cuts,rt)
            for j in range(len(lower)-1):
                tone=color
                if cuts and 1<=j<=3:
                    tone=DARK if j==2 and y<17 else GOLD
                face=[vertex(lower[j],y,r),vertex(upper[j],top,rt)]
                if rt:face.append(vertex(upper[j+1],top,rt))
                face.append(vertex(lower[j+1],y,r))
                if side==0 and y==19:
                    face.extend(vertex(x,y,r) for x in (7,5,-5,-7))
                mesh.append((face,tone,False))
    return mesh


@lru_cache(None)
def jackal(awake):
    m=gem(0,0,0,21,20,18,OBSIDIAN,8)+gem(0,-6,-14,12,9,16,INK,6)
    m+=box(0,-10,-18,15,2,19,GOLD)+gem(0,-5,-28,6,4,4,INK)
    m+=box(0,9,0,37,4,24,GOLD)+gem(0,10,-14,5,8,4,TEAL if awake else GOLD)
    for side in (-1,1):
        x=side*12
        m+=flat([(x-7,9,0),(x+7,9,0),(side*21,36,6)],GOLD)
        m+=flat([(x-5,10,-1),(x+5,10,-1),(side*20,31,4)],INK)
        m+=flat([(side*3,1,-17),(side*15,6,-13),(side*12,-1,-15),(side*5,-3,-17)],TEAL if awake else DARK)
        m+=box(side*17,-6,4,6,27,12,BLUE)
        for j in range(4):m+=box(side*17,5-j*7,4,7,3,13,GOLD)
    return m


@lru_cache(None)
def scorpion():
    m=gem(0,0,0,8,6,10,ROCK)
    for side in (-1,1):
        for j in range(3):
            m+=limb((0,0,j*4-4),(side*12,-4,j*6-7),2,1,INK)
        m+=gem(side*9,1,-8,5,3,6,RED)
        m+=gem(side*3,3,-6,2,2,2,TEAL)
    for j in range(6):m+=gem(0,4+j*2,8+4*math.sin(j*.8),3,3,3,GOLD if j%2 else DARK)
    return m+gem(0,13,0,2,3,5,RED)


def background(s,c,w):
    m=w.mission
    c.bend=m.bend if m.section==1 else None
    desert(s,math.sin(w.z/242)*.38 if c.bend else .06*w.time,138,w.time)


def obstacle(app,u,tint):
    w,s,c=app.world,app.screen,app.cam
    if u.kind=="turret":
        draw(s,c,scorpion(),u.x,4-min(17,max(0,u.z-w.z-310)*.22),u.z,tint=tint)
    elif u.kind=="mine":
        draw(s,c,box(0,0,0,11,57,11,ROCK),u.x,u.y,u.z,tint=tint)
        draw(s,c,gem(0,0,0,7,8,7,RED),u.x,u.y,u.z)
        draw(s,c,ring(LIGHT,8,1),u.x,u.y,u.z-6)
    elif u.kind=="drone":
        draw(s,c,raider(),*pos(u),yaw=math.pi,roll=math.sin(u.t*2)*.7,tint=tint)
    else:return False
    return True


@lru_cache(None)
def raider():
    return view.ship(ROCK,GOLD)


def gate(s,c,g,t):
    z,kind,arg=g
    if kind=="arch":
        for side in (-1,1):
            draw(s,c,box(0,0,0,23,65,24,ROCK),arg+side*35,26,z)
            draw(s,c,box(0,0,0,25,6,26,SAND),arg+side*35,36,z)
        draw(s,c,box(0,0,0,91,23,29,ROCK),arg,53,z)
        draw(s,c,box(0,0,0,51,2,26,TEAL),arg,41,z)
    elif kind=="split":
        draw(s,c,box(0,0,0,155,13,22,DARK),0,30,z)
        for y in (14,47):draw(s,c,ring(TEAL if y<30 else GOLD),0,y,z-7)
    elif kind=="fork":
        draw(s,c,box(0,0,0,17,114,36,ROCK),0,38,z)
        for side in (-1,1):
            draw(s,c,ring(TEAL,15,2),side*30,27,z)
    else:
        draw(s,c,ring(TEAL,13,2),arg,26,z)
        draw(s,c,box(0,0,0,3,12,3,TEAL),arg,5,z)


def route(app,queue):
    w,s,c=app.world,app.screen,app.cam
    m=w.mission
    for g in m.gates:
        if 10<g[0]-c.z<FAR:queue.append((g[0],lambda g=g:gate(s,c,g,w.time)))
    for j in range(8):
        i=int(c.z//62)+j+1
        z=i*62
        def edge(i=i,z=z):
            if m.section==1:
                for side in (-1,1):
                    x=side*(m.width(z)+38)
                    draw(s,c,mesa(i%3),x,-9,z,scale=1.22)
                    if i%4==0:
                        for k in range(4):
                            draw(s,c,box(0,0,0,2,80,2,GOLD),x-side*42,38,z+k*3)
                        draw(s,c,gem(0,0,0,6,7,6,ROCK),side*34,85-(w.time*47)%95,z,roll=w.time)
            elif i%2==0:
                x=100*(-1)**(i//2)
                draw(s,c,mesa(i%3),x,0,z)
            else:
                x=91*(-1)**(i//2)
                if i%9==1:
                    draw(s,c,raider(),x,2,z,roll=.56,scale=4)
                elif i%7==1:
                    for k in range(5):
                        draw(s,c,ring(LIGHT,23-k*2,2),x,0,z+k*9,roll=.3)
                else:
                    draw(s,c,box(0,0,0,32,46,32,ROCK),x,14,z)
                    draw(s,c,jackal(False),x,50,z,yaw=.51*(-1 if x>0 else 1))
            if not m.section:
                for k in range(3):
                    draw(s,c,gem(0,0,0,9,7,11,SAND),42*math.sin(w.time+z*.015+k*.21),1,z+k*13)
        queue.append((z,edge))


def dust(app):
    w,s,c=app.world,app.screen,app.cam
    if w.mission.section==2:
        fog=pg.Surface(s.get_size())
        fog.fill((255,228,171) if w.time%4.6<.12 else (201,110,40))
        fog.set_alpha(121+int(39*math.sin(w.time*3)))
        s.blit(fog,(0,0))
        if w.time%4.6<.13:
            D.lines(s,LIGHT,False,[(338,0),(311,52),(326,47),(276,123)],3)
        for j in range(118):
            x=(j*73+w.time*(390+j))%530-45
            y=(j*61+w.time*47)%270
            D.line(s,SAND if j%2 else GOLD,(x,y),(x+25,y+3))
        for z,kind,x in w.mission.gates:
            if 35<z-w.z<390:
                draw(s,c,ring(TEAL,13,2),x,26,z)
                ally=list(w.wingmen)[int(z//287)%len(w.wingmen)]
                draw(s,c,app.ships[ally],x+9,40,z+18,scale=.66)
        for u in w.things:
            if u.kind=="drone":
                draw(s,c,ring(RED if u.z-w.z<160 else TEAL,10,2),*pos(u))
    for p in w.players:
        if p.y<14:
            for j in range(18):
                pt=c.project(p.x+(-1)**j*(4+j*.4),3+math.sin(w.time*12+j)*3,p.z-j)
                if pt:D.circle(s,LIGHT,pt[:2],3)


def route_hud(app):
    w=app.world
    m=w.mission
    if m.section==2 and w.time%4.6<.13:return
    if m.elapsed<2 and m.section:app.text("CHECKPOINT",16,GOLD,(240,76))
    for z,k,a in m.gates:
        if 0<z-w.z<410:
            if k=="fork":
                lead="P1  " if app.split_route() else ""
                app.text(lead+"< "+a[0]+"      "+a[1]+" >",18,TEAL,(240,58))
            elif k=="split":app.text("HIGH +250  /  LOW SAFE",16,LIGHT,(240,58))
            elif k=="beacon":app.text("FOLLOW CYAN",16,TEAL,(240,58))
            else:app.text("UNDER THE ARCH",16,GOLD,(240,58))
            break
    if m.picks and w.z-m.picks[-1][0]<180:
        app.text(m.branch,22,LIGHT,(240,83))


@lru_cache(None)
def mouth():
    m=gem(0,0,-9,21,21,9,INK,12)+ring(ROCK,22,4,16)+ring(GOLD,19,2,16)
    for j in range(14):
        a=j*math.tau/14
        def v(b,r,z):return (math.cos(b)*r,math.sin(b)*r,z)
        m+=flat([v(a,18,2),v(a+.37,18,2),v(a+.2,10,9)],LIGHT)
        m+=flat([v(a,12,1),v(a+.34,12,1),v(a+.2,6,6)],ORANGE)
    return m+gem(0,0,1,6,6,2,RED)


ORANGE=(252,133,28)


@lru_cache(None)
def segment(broken):
    if broken:return gem(0,0,0,10,9,10,INK,7)
    return gem(0,0,0,16,15,15,DARK,8)+ring(RED,15,3,8)+gem(0,0,0,14,14,10,ROCK,8)


def giant(add,h,t,seated=False,awake=True,broken=(),head=True):
    x,y,z=h
    if seated:
        add(box(0,0,0,103,105,18,DARK),x,49,z+28)
        add(box(0,0,0,106,25,78,ROCK),x,12,z)
        for side in (-1,1):
            add(box(0,0,0,8,118,12,GOLD),x+side*49,54,z+18)
    if head:add(jackal(awake),x,y+43,z)
    add(gem(0,0,0,36,41,23,OBSIDIAN,8),x,y+8,z)
    for k in range(3):
        add(box(0,0,0,48-k*5,4,29,GOLD if k!=1 else BLUE),x,y+24-k*6,z)
    add(box(0,0,0,47,9,29,GOLD),x,y-13,z)
    for side in (-1,1):
        j=int(side>0)
        step=0 if seated else math.sin(4*t+j*math.pi)
        add(box(0,0,0,15,38,17,OBSIDIAN),x+side*19,y-32+step*6,z, pitch=1.24 if seated else 0)
        add(box(0,0,0,18,9,30,GOLD),x+side*19,y-48+step*6,z-6)
        add(gem(0,0,0,15,15,17,GOLD if j+2 not in broken else DARK),x+side*34,y+22,z)
        add(box(0,0,0,13,39,14,OBSIDIAN),x+side*37,y+1,z,pitch=.34 if seated else step*.4)
    add(box(0,0,0,4,104,4,GOLD),x+47,y+4,z-11)
    add(ring(GOLD,11,4),x+47,y+55,z-11)
    add(gem(0,0,0,5,9,5,TEAL),x+47,y+55,z-11)


def arena(s,c,p,e,add,line):
    n,t,h=e.section,e.clock,e.head
    desert(s,p.heading,round(c.h/2+c.focal*math.tan(p.pitch)),t)
    terrain.draw(s,c,e.stage)
    for j in range(12):
        a=j*math.pi/6
        x,z=(RADIUS+75)*math.sin(a),(RADIUS+75)*math.cos(a)
        add(pyramid() if j%2 else mesa(j%3),x,-4,z,scale=1.65)
    for j,(x,z) in enumerate(RUINS):
        if j in e.ruined:
            add(gem(0,0,0,37,16,32,ROCK),x,0,z)
        else:add(pyramid(),x,0,z,scale=.65)
    if n in (3,4):
        if n==3:
            for x,y,z in e.craters[-4:]:
                add(gem(0,0,0,28,2,28,DARK),x,0,z)
            if t%6.6<2.1:
                x,z=e.strike_at
                for j in range(12):
                    a=j*2.4+t*3
                    add(gem(0,0,0,6,5+(j%4)*5,5,LIGHT),x+15*math.sin(a),3,z+15*math.cos(a))
        for j,(x,y,z) in enumerate(e.chain):
            if y<-4:
                add(gem(0,0,0,13,7,12,GOLD),x,0,z)
            elif j==0:
                add(mouth(),x,y,z,yaw=e.yaw,pitch=e.pitch,roll=t*3)
            else:
                a,b,d=e.chain[j-1]
                add(segment(j in e.broken),x,y,z,yaw=math.atan2(a-x,d-z),
                    pitch=math.atan2(b-y,math.hypot(a-x,d-z)),scale=max(.48,1.15-j*.035))
    elif n==5:
        add(mouth(),0,4,0,pitch=math.pi/2,scale=2.2,roll=t*1.4)
        for j in range(6):
            r=45+(j*23-t*24)%138
            add(ring(DARK if j%2 else ROCK,r,6,20),0,5+j,0,pitch=math.pi/2,roll=t*.82)
    elif n in (6,7):
        giant(add,pos(h),t,n==6,True,e.broken)
        if n==6:
            for u in e.parts:
                if u.role=="obelisk" and not u.dead:
                    add(box(0,0,0,14,45,14,OBSIDIAN),u.x,20,u.z)
                    line(s,c,pos(u),(h.x,h.y+12,h.z),TEAL,2)
        if e.beam:
            for x in (-10,10,47):
                a=(h.x+x,h.y+45,h.z-15)
                line(s,c,a,e.beam,TEAL if x==47 else RED,6 if t%5>4.45 else 1)
    else:
        add(jackal(True),*pos(h),yaw=e.pursuit+math.pi,roll=math.sin(t*3)*.27,scale=1.25)
    if n in (5,6):
        for v in orbit(n,t):
            if n==6:
                add(gem(0,0,0,7,5,9,GOLD),*v,yaw=t*4)
                add(box(0,0,0,21,2,5,BLUE),*v,yaw=t*4)
            else:add(gem(0,0,0,8,8,7,ROCK,5),*v,roll=t*3)
    for u in e.parts:
        if u.dead or not u.radius:continue
        if u.role=="guardian":
            add(jackal(True),*pos(u),yaw=-t,scale=.56)
        elif u.role!="mask":
            add(gem(0,0,0,9,9,9,LIGHT if u.flash else TEAL if n>=6 else RED),*pos(u),yaw=t*2)
            if n<6:add(ring(GOLD,10,3),*pos(u),yaw=p.heading,roll=t)


def hud(s,c,p,e,label,blip):
    label(NAMES[e.section],225,10,GOLD)
    s.fill(DARK,(300,6,104,7))
    s.fill(TEAL if e.section>=6 else RED,(301,7,int(102*e.remaining/e.total),5))
    label(e.mode,240,31,LIGHT)
    if e.clock<1.8:label("CHECKPOINT",240,c.h-11,GOLD)
    targets=[u for u in e.parts if not u.dead and u.radius]
    for u in targets:blip(pos(u),RED if u.role=="guardian" else TEAL,3)
    point=pos(min(targets,key=lambda u:abs(aim(p,pos(u))[1]))) if targets else pos(e.head)
    if not targets:blip(point,GOLD,3)
    d,a,b=aim(p,point)
    u=c.project(*point)
    if not u or not ((130 if c.split else 10)<u[0]<(350 if c.split else 470) and 20<u[1]<c.h):
        label(">>" if a>0 else "<<",460 if a>0 else 20,clamp(c.h/2-b*83,34,c.h-15),GOLD,22)


def bone(s,c,x,y,z,t):
    draw(s,c,box(0,0,0,30,6,6,GOLD),x,y,z,yaw=t)
    for side in (-1,1):
        for sign in (-1,1):
            draw(s,c,gem(0,0,0,6,6,6,LIGHT if sign>0 else GOLD),x+side*15*math.cos(t),y+sign*3,z-side*15*math.sin(t))


def living_room(s,t):
    s.fill((39,24,57))
    for j in range(10):s.fill((107,58,60),(0,100+j*18,480,16))
    D.ellipse(s,(161,51,69),(34,145,406,95))
    D.ellipse(s,(244,143,77),(47,153,380,79),4)
    D.rect(s,(25,29,77),(302,24,112,80))
    D.circle(s,LIGHT,(374,53),17)
    D.line(s,ROCK,(358,24),(358,104),6)
    D.line(s,ROCK,(302,64),(414,64),5)
    run=max(0,t-7.8)
    x=round(258-run*226)
    y=148+int(6*math.sin(run*22))
    look=round(4*math.sin(t*8)) if t<7.7 else -3
    def oval(col,u,v,a,b):
        D.ellipse(s,col,(x+u-a,y+v-b,2*a,2*b))
    D.lines(s,LIGHT,False,[(x+51,y),(x+83,y-19),(x+96,y-39+9*math.sin(t*11))],11)
    for i in range(4):
        a=(i//2)*83-33+i%2*12
        D.line(s,LIGHT,(x+a,y+10),(x+a+math.sin(run*21+i*3)*19,y+48),12)
    oval((247,201,133),10,0,67,32)
    oval(LIGHT,-47,-20,41,39)
    oval((197,126,69),-18,-15,17,33)
    if t<6:
        D.line(s,INK,(x-70,y-24),(x-54,y-24),3)
    else:
        oval(INK,-61,-24,8,8)
        oval(LIGHT,-61+look,-26,3,3)
    oval((255,231,188),-73,-4,32,17)
    oval(INK,-99,-9,9,7)
    D.line(s,RED,(x-40,y+12),(x-25,y+3),7)
    bx,by=(145,205) if t<7.7 else (x-88,y+8)
    D.line(s,LIGHT,(bx-20,by),(bx+20,by),9)
    for i in (-1,1):
        for j in (-1,1):D.circle(s,LIGHT,(bx+i*21,by+j*4),7)


def cinema(app):
    w=app.world
    m=w.mission
    s=app.screen
    n,t=m.section+1,m.scene
    f=min(1,t/DURATIONS[n])
    c=Camera()
    c.x,c.y,c.z=0,46,-180
    desert(s,.14*f,150,t)
    def add(model,x,y,z,**kw):
        draw(s,c,model,x,y,z,**kw)
    title=NAMES[n] if n<9 else "THE GOLDEN BONE"
    if n in (1,2,3):
        for side in (-1,1):
            add(pyramid() if n==3 else mesa(2),side*(75+f*77),0,140-170*f,scale=1.7)
        if n==3:
            giant(add,(0,36,127),t,True,False)
            title="THE BURIED CITY"
        add(app.ships[w.who],30*math.sin(t),25,-115+f*132,roll=math.sin(t)*.42)
        if n==2:s.fill((round(100*f),round(50*f),0),special_flags=pg.BLEND_RGB_ADD)
    elif n in (4,5):
        for j in reversed(range(11)):
            add(segment(False) if j else mouth(),45*math.sin(f*4-j*.21),55+18*math.sin(j*.4+t),j*16,yaw=math.pi,roll=t*2)
    elif n==6:
        c.z=-214+f*103
        c.y=38+f*31
        giant(add,(0,36+17*max(0,f-.72)/.28,50),t,t<8,t>=4)
        if t>=4:
            for side in (-1,1):
                pt=c.project(side*10,81+17*max(0,f-.72)/.28,32)
                D.line(s,TEAL,(pt[0]-12,pt[1]),(pt[0]+12,pt[1]),2)
        for j in range(10):
            add(segment(True) if j else mouth(),j*17-77,11+max(0,76-39*t-j*4),-12+j*4,yaw=math.pi,roll=.56)
        if t>=2:
            j=0 if t<5 else 1 if t<6.3 else 2 if t<9 else 3
            who,line=(("ollie","Lucy... I think that was his dog."),("lucy","Oh."),
                      ("penguin","You should probably apologize."),("lucy","...Woof?"))[j]
            app.panel((36,182,408,60),225)
            s.blit(pg.transform.scale(app.faces[who][int(t*7)%2],(52,52)),(40,186))
            app.text(who.upper(),18,GOLD,(103,198),"midleft")
            app.text(line,18,LIGHT,(103,220),"midleft")
        title="THE GUARDIAN AWAKENS"
    elif n in (7,8):
        giant(add,(0,41+f*14,56),t,False,head=n==7)
        if n==8:add(jackal(True),0,84-f*40,56-f*140,roll=.44*math.sin(t*3))
    elif t<5.3:
        bone(s,c,0,38+math.sin(t*2)*6,-85,t*1.4)
        app.text("BAXTER   /   AN ARTIFACT OF UNIMAGINABLE POWER..." if t<3.2 else "LUCY   /   CAN I EAT IT?",16,LIGHT,(240,220))
    else:
        living_room(s,t)
        title=""
    s.fill(INK,(0,0,480,21))
    s.fill(INK,(0,248,480,22))
    app.text(title,22,GOLD,(240,11))
    if n<9:app.text("MIRAGE   /   THE SHIFTING SANDS",16,TEAL,(240,259))
    if n==9 and t>9:s.fill((int(255*min(1,t-9)),)*3,special_flags=pg.BLEND_RGB_SUB)
