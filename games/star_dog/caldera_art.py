"""Basalt cliffs, branching molten channels and pressure vents for Magma Mutt."""
import math
from functools import lru_cache
import caldera as route
import dream_art,dream_mesh
from view import FAR
from view import box,gem,flat,mix,draw_model as draw
from flight_art import GOLD,ICE


HOT=(255,215,66)
FIRE=(255,79,14)
CRUST=(156,31,39)
BASALT=(58,35,58)
STEP=20

# Bubbles, sparks and glows repeat, so build each shape once.  Only for drawing: never add to these.
pebble=lru_cache(2048)(gem)
block=lru_cache(64)(box)


@lru_cache(400)
def section(z):
    mesh=[]
    f=route.fork(z)
    for side in ((-1,1) if f else (0,)):
        a,b=route.bounds(z,side)
        u,v=route.bounds(z+STEP-.01,side)
        for left,right,col in ((0,.11,FIRE),(.11,.34,CRUST),(.34,.65,FIRE),(.65,.92,CRUST),(.92,1,HOT)):
            def pt(k,h):return (a+(b-a)*k,0,0) if not h else (u+(v-u)*k,0,STEP)
            mesh+=flat([pt(left,0),pt(right,0),pt(right,1),pt(left,1)],col)
        for sign,x,end in ((-1,a,u),(1,b,v)):
            inside=side and sign!=side
            levels=((0,0),(2,12),(0,35),(2,68),(5,88)) if inside else ((0,0),(2,7),(0,32),(7,56),(16,85),(42,126))
            def face(j):
                offset,h=levels[j]
                return (x+sign*offset,h,0),(end+sign*offset,h,STEP)
            for j in range(len(levels)-1):
                p,q=face(j)
                r,s=face(j+1)
                shade=mix((108,46,54),BASALT,.45+.42*math.cos(z+j*7))
                mesh+=flat([p,q,s],shade)+flat([p,s,r],mix(shade,(184,67,42),.22))
            if z%60==0:
                for j in range(3):
                    height=24+9*math.sin(z+j*8)
                    mesh+=box(x+sign*2,height/2,j*6,5,height,6,mix(BASALT,CRUST,.18*j))
                mesh+=box(x-sign,12,8,.5,24,1,FIRE)
            if inside and side==1 and z==f[0]:
                mesh+=box(route.center(z),41,2,14,82,5,BASALT)
    return mesh


def boulder(s,c,w,t):
    x,y,z=t.x,t.y,t.z
    size=25 if t.large else 8
    draw(s,c,dream_mesh.rock(t.seed%7),x,y,z,yaw=.36*math.sin(w.time*2),
         roll=w.time*(.7 if t.large else 3),scale=size,tint=HOT if t.flash>.06 else None)
    # Gold-hot fissures mark the brittle face of the rock.
    for j in range(3):
        a=j*math.tau/3+w.time*(.7 if t.large else 3)
        draw(s,c,pebble(0,0,0,size*.06,size*.22,1,HOT if t.hp==1 else FIRE),
             x+.25*size*math.sin(a),y+.25*size*math.cos(a),z-size*.85,roll=a)
    for j in range(7):
        h=85-(w.time*56+j*13+t.seed*7)%85
        u=x+size*.68*math.cos(t.seed+j*4)
        draw(s,c,dream_mesh.rock(j),u,h,z+3,roll=w.time*4,scale=2+j%2)
        draw(s,c,pebble(0,0,0,.7,2,.7,HOT),u,h+3,z+2)


def hazard(s,c,w,gate):
    z,side,kind=gate
    a,b=route.bounds(z,side)
    d=z-w.z
    if kind=="rubble":return
    if (z//10)%3:a,b=b,a
    y=42 if kind=="high" else 17
    draw(s,c,dream_mesh.rock(2),a,y,z,scale=12)
    draw(s,c,pebble(0,0,0,8,8,8,FIRE),a,y,z-1)
    # Incoming sparks and the pressure flare precede the full jet.
    ratio=max(0,min(1,(340-d)/150))
    for j in range(12):
        f=ratio*j/12

        def point(u):return (a+(b-a)*u,y+5*math.sin(u*math.pi)-5*u,z+math.sin(u*10+w.time*7))
        if ratio:
            start=point(f)
            r=round(14+math.sin(j+w.time*12)*3)/2
            draw(s,c,pebble(0,0,0,6,r,r,HOT if j%3==0 else FIRE),*start)
        x,h,_=point((w.time*1.5+j*.21)%1)
        draw(s,c,pebble(0,0,0,1,2,1,HOT),x,h+9*math.sin(w.time*8+j),z-7)


@lru_cache(1)
def mouth():
    # Faceted basalt shoulders and a deep roof around the playable opening.
    mesh=[]
    for sign in (-1,1):
        for i in range(9):
            x=sign*(86+i*31)
            h=132+34*math.cos(i*4+sign)
            mesh+=box(x,h/2,12,34,h,58,BASALT)
            mesh+=gem(x,h*.55,-18,20,h*.55,12,(100,50,62))
            mesh+=gem(x,h,-2,23,32,25,(84,37,56))
            if i%3==0:mesh+=box(x,36,-31,2,72,2,FIRE)
    mesh+=box(0,104,47,150,72,120,BASALT)
    for i in range(-4,5):
        x=i*16
        mesh+=gem(x,105,-14,23,40+4*math.cos(i),18,(113,52,59))
        mesh+=gem(x,139,-3,25,31+10*math.sin(i),24,BASALT)
        mesh+=gem(x,68,5,7,4,9,FIRE)
    return mesh


def scene(s,c,w):
    # Keep the same open terrain visible up to and beyond the lava channel.
    if c.z<route.START+80 or c.z>route.END-FAR:
        dream_art.landscape(s,c,3,w.time)
    else:
        s.blit(dream_art.sky(3),(0,0))
    if c.z<route.START+115:
        # Project the distant mountain onto the far plane until the real
        # geometry is in range. Grow its silhouette out of the horizon.
        distance=route.START-c.z
        k=(FAR-10)/max(FAR-10,distance)
        size=min(1,max(0,(1640-distance)/800))
        x=c.x+(route.center(route.START)-c.x)*k
        draw(s,c,mouth(),x,c.y*(1-k),c.z+distance*k,scale=k*size)
    base=int(c.z//STEP)*STEP
    for z in range(base,base+FAR,STEP):
        if not route.START<=z<route.END:continue
        draw(s,c,section(z),0,0,z)
        f=route.fork(z)
        for side in ((-1,1) if f else (0,)):
            a,b=route.bounds(z,side)
            for j in range(4):
                x=a+(b-a)*(.5+.41*math.sin(j*4+z))
                u=(j*9-w.time*12)%STEP
                draw(s,c,pebble(0,0,0,2,.6,4+2*math.cos(j+z),HOT),x,.8,z+u)
            if z%40==0:
                x=a+(b-a)*(.5+.36*math.cos(z))
                draw(s,c,pebble(0,0,0,3,1,4,BASALT),x,1,z)
                draw(s,c,pebble(0,0,0,.65,1.4,.7,HOT),x+4,(w.time*12+z)%47,z)
            if f and z==f[0]:
                col=GOLD if side==f[1] else ICE
                for j in (-1,1):
                    draw(s,c,block(0,0,0,1,53,2,col),route.lane(z,side)+j*((b-a)/2-2),30,z-3)
                for j in (0,1):
                    draw(s,c,pebble(0,0,0,3,4,2,col),route.lane(z,side),57+j*7,z-4)
    for gate in route.GATES:
        if -10<gate[0]-w.z<FAR:hazard(s,c,w,gate)


def hud(app,split=False):
    w=app.world
    heat=route.heat(w.z)
    if heat:
        label="COOLING" if w.z>route.END-520 else "OVERHEAT"
        app.text(f"{label}  {w.speed/90:.1f}x",16,HOT if heat<.9 else (255,105,63),(240,44 if len(w.players)==1 else 93))
    for start,risk,reward in route.FORKS:
        if 0<start-w.z<370:
            app.text("GOLD "+("RIGHT" if risk>0 else "LEFT")+"  /  "+("LASER" if reward=="poop" else "BOMB"),16,GOLD,(240,61))
            return
    f=route.fork(w.z)
    for i,p in enumerate(w.players):
        if not p.lives:continue
        side=getattr(p,"channel",0) if f else 0
        for z,k,kind in route.GATES:
            if k==side and 0<z-w.z<310:
                if kind=="rubble" and w.rockfalls[z,k].dead:continue
                msg={"low":"LAVA  /  CLIMB","high":"LAVA  /  DIVE","rubble":"ROCKFALL  /  FIRE"}[kind]
                if len(w.players)==2 and not split:msg="P%d  "%(i+1)+msg
                point=(120+240*i,76 if p.timer>0 else 60) if split else (240,59+i*16)
                app.text(msg,16,GOLD if not i else ICE,point)
                break
