"""River valley meshes share the flight renderer's depth buffer."""
import math
from functools import lru_cache
import ravine, twilight, dream_mesh, view
from flight_art import ICE,GOLD,WHITE
from view import box,flat,gem,mix,draw_model as draw_mesh
from twilight import limb

STONE=(80,60,116)
PINE=(24,92,98)
FOAM=(176,247,255)
STEP=32


@lru_cache(12)
def fir(i):
    bark=(78,49,77)
    m=box(0,15,0,3,30,3,bark)
    for j in range(3):
        r=13-j*2
        y=9+j*11
        c=mix((14,62,86),(48,167,124),.13*(i%4)+.23*j)
        m+=dream_mesh.lathe(0,y,0,[(0,r),(20-j*2,1)],c,6,True)
    return m


@lru_cache(24)
def canopy(i):
    """Bake the fixed tree rotations and lighting once per variation."""
    sn,cs=math.sin(i),math.cos(i)
    faces=[]
    for pts,col,_ in fir(i%6):
        vertices=[(x*cs+z*sn,y,z*cs-x*sn) for x,y,z in pts]
        n=view.normal(vertices)
        light=.55+.55*max(0,sum(a*b for a,b in zip(n,view.LIGHT)))
        faces.append((vertices,n,tuple(int(v*light) for v in col)))
    return faces


def forest(c,x,y,z,i,size):
    x,y,d=x-c.x,y-c.y,z-c.z
    if abs(x)>d*.8+20*size or y>d*.45+7*size or y+size*52 < -d*.45:return
    haze=max(0,(d-170)/(view.FAR-170))
    for pts,(nx,ny,nz),col in canopy(i%24):
        a,b,f=pts[0]
        if nx*(x+a*size)+ny*(y+b*size)+nz*(d+f*size)>=0:continue
        points=[(x+a*size,y+b*size,d+f*size) for a,b,f in pts]
        view.submit(c.faces,points,mix(col,view.HAZE,haze) if haze else col,300,135,True)


@lru_cache(400)
def valley(i):
    z=i*STEP
    m=[]
    def edge(j,side):
        u=j*STEP
        x=ravine.center(u)
        return [(x+side*r,y,u-z) for r,y in
                ((26,0),(32,3),(43,26),(58,57),(76,91),(120,134+24*math.sin(j*1.72+side)))]
    # Faceted rock shelves, grass ledges and canopy, seamless across chunks.
    for side in (-1,1):
        a,b=edge(i,side),edge(i+1,side)
        for k,col in enumerate(((46,143,138),STONE,(88,75,134),(39,133,118),(65,88,140))):
            c=mix(col,(157,98,177),.15+.13*math.sin(i*3+k+side))
            m+=flat([a[k],b[k],b[k+1]],c)
            m+=flat([a[k],a[k+1],b[k+1]],mix(c,PINE,.23))
    x,u=ravine.center(z),ravine.center(z+STEP)
    for a,b,col in ((-27,-20,(32,156,167)),(-20,20,(35,116,174)),(20,27,(32,156,167))):
        m+=flat([(x+a,0,0),(x+b,0,0),(u+b,0,STEP),(u+a,0,STEP)],col)
    return m


@lru_cache(2)
def tangle(high):
    y=35 if high else 21
    m=[]
    for j in range(2):
        h=y+j*(12 if high else -12)
        m+=limb((-56,h-3,-3),(56,h+3,4),7,6,(140,79,72) if not j else (88,49,67))
        for k in range(-4,5):
            x=k*11
            m+=limb((x,h+x*.054,0),(x+2,h+x*.054,0),7,7,(79,48,62))
            m+=limb((x,h,0),(x+5,h+(13 if high else -12),4),2,1,(91,56,75))
            if j:m+=gem(x,h+(11 if high else -9),0,13,11,8,PINE)
    return m


@lru_cache(2)
def falls(side):
    m=box(-side*34,69,0,73,11,23,STONE)
    for j in range(11):
        x=-side*(j*6)
        c=((66,180,235),(103,212,247),(51,144,215))[j%3]
        m+=box(x,32,-9,6.1,68,4,c)
        m+=gem(x,3,-12,9,6,7,FOAM)
        m+=gem(x,67,-9,6,4,5,ICE)
    return m


def gate(s,c,w,g):
    z,kind,side,_=g
    x=ravine.center(z)
    if kind in ("spill","grotto"):
        roof=kind=="grotto"
        y=35 if roof else 19
        draw_mesh(s,c,box(0,0,0,112,12,17,STONE),x,y,z)
        for j in range(-9,10):
            u=x+j*5
            col=(ICE,(67,167,234),(96,209,244))[j%3]
            if roof:
                draw_mesh(s,c,box(0,0,0,5.2,34,3,col),u,57,z-4)
                draw_mesh(s,c,gem(0,0,0,6,4,6,FOAM),u,41,z-7)
                if abs(j)<5:continue
            draw_mesh(s,c,box(0,0,0,5.1,y+6,4,col),u,(y+6)/2,z-10)
            h=(y+6)-(w.time*36+j*11)%(y+6)
            draw_mesh(s,c,box(0,0,0,1,5,1,WHITE),u,h,z-13)
            draw_mesh(s,c,gem(0,0,0,6,4,6,FOAM),u,3+math.sin(j+w.time*6),z-14)
    elif kind in ("over","under"):
        draw_mesh(s,c,tangle(kind=="under"),x,0,z)
    elif kind=="split":
        for dx in (0,side*46):
            draw_mesh(s,c,box(0,35,0,11,78,12,(100,57,82)),x+dx,0,z)
            if dx==0:
                draw_mesh(s,c,box(-side*29,37,0,52,5,8,(100,57,82)),x,0,z)
                for j in range(4):
                    draw_mesh(s,c,fir(j),x-side*(12+j*11),0,z,scale=1.3)
            draw_mesh(s,c,fir(2),x+dx,48,z,scale=1.5)
            for j in range(4):
                draw_mesh(s,c,gem(0,0,0,3,2,3,twilight.PINK),x+dx,11+j*12,z-6)
    elif kind=="falls":
        draw_mesh(s,c,falls(side),x,0,z)
        for j in range(24):
            u=x-side*((j*17)%57)
            y=66-(w.time*52+j*11)%66
            draw_mesh(s,c,box(0,0,0,1,4+j%9,1,FOAM),u,y,z-12)
        for j in range(9):
            draw_mesh(s,c,gem(0,0,0,5,4,5,WHITE),x-side*j*6,
                      4+3*math.sin(j+w.time*6),z-16)
    else:
        d=max(0,z-w.z)
        for j in range(8):
            # The rock curtain reaches the river as the pilot crosses.
            y=8+16*(j%4)+min(108,d*.55)
            u=x-side*(8+23*(j//4)+d*.085)
            draw_mesh(s,c,dream_mesh.rock(j),u,y,z+3*(j%2),roll=w.time+j,scale=14)
        if d<275:
            for j in range(14):
                u=x-side*((j*11)%42)
                y=80-(j*19+w.time*72)%80
                draw_mesh(s,c,dream_mesh.rock(j%5),u,y,z,roll=w.time*4,scale=2.5)


def draw(s,c,w):
    s.blit(twilight.sky(),(0,0))
    base=int(c.z//STEP)
    for i in range(base,base+18):
        z=i*STEP
        x=ravine.center(z)
        draw_mesh(s,c,valley(i),0,0,z)
        for side in (-1,1):
            j=i*side
            dx=side*(48+8*math.cos(j*4))
            if j%7 not in (1,2):
                forest(c,x+dx,14+6*math.cos(j*4),z,j,1+.31*math.sin(j*7))
            if j%5:
                forest(c,x+side*66,61,z,j+2,1.3+.46*math.cos(j*3))
            if j%3==0:
                draw_mesh(s,c,dream_mesh.rock(j%5),x+side*32,2,z,scale=7)
        for j in range(6):
            d=(j*7-w.time*13)%STEP
            u=ravine.center(z+d)+((i*17+j*7)%47-23)
            col=(ICE,(112,169,215),twilight.LILAC)[j%3]
            draw_mesh(s,c,flat([(-2,0,0),(2,0,0),(1,0,1),(-1,0,1)],col),u,.4,z+d)
        for side in (-1,1):
            u=side*(21+2*math.sin(i))
            v=side*(21+2*math.sin(i+1))
            a,b=x+u,ravine.center(z+STEP)+v
            draw_mesh(s,c,flat([(a,.2,0),(a+1,.2,0),(b+1,.2,STEP),(b,.2,STEP)],ICE),0,0,z)
    for g in ravine.COURSE:
        if -10<g[0]-w.z<418:gate(s,c,w,g)
    for j in range(34):
        z=c.z+(j*73-c.z)%405
        x=ravine.center(z)+31*math.sin(j*9)
        y=14+12*math.sin(j+w.time*1.6)
        draw_mesh(s,c,gem(0,0,0,.55,.65,.55,GOLD),x,y,z)


def hud(app):
    w=app.world
    g=ravine.next_gate(w.z)
    if g and g[0]-w.z<285:
        _,kind,side,_=g
        direction="LEFT" if side<0 else "RIGHT"
        cue={"over":"CLIMB OVER","under":"DIVE UNDER","split":"WEAVE "+direction,
             "spill":"CLIMB OVER FALLS","grotto":"DIVE THROUGH THE ARCH",
             "rocks":"ROCKFALL!  MOVE "+direction,"falls":"FALLS  /  "+direction}[kind]
        app.text(cue,18,GOLD if kind=="rocks" else ICE,(240,61))
    elif not g:app.text("TRACKS AHEAD",16,GOLD,(240,61))
    else:app.text(ravine.REACHES[min(2,int(w.z//3200))],16,ICE,(240,61))
