"""Faceted glacier walls, moving powder fronts and wing icing."""
from functools import lru_cache
import math,random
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


@lru_cache(64)
def berg(r,h):
    m=dream_mesh.lathe(0,0,0,[(-3,r),(h*.5,r*.88),(h*.82,r*.72),(h,r*.25)],DEEP,7,True)
    m+=dream_mesh.lathe(0,0,0,[(h*.74,r*.79),(h*.9,r*.62),(h*1.02,r*.25)],SNOW,7,True)
    for j in range(-2,3):
        x=j*r*.33
        m+=gem(x,h*.42,-r*(.78-abs(j)*.11),r*.22,h*(.44+.07*math.sin(j+r)),r*.26,
               BLUE if j%2 else ICE)
    return m


def scene(s,c,w):
    if w.z<tundra.START+60 or w.z>tundra.END-400:
        dream_art.landscape(s,c,1,w.time)
    else:s.blit(dream_art.sky(1),(0,0))
    for i in range(int(c.z//STEP)-1,int((c.z+view.FAR)//STEP)+1):
        if tundra.START-360<=i*STEP<tundra.END+360:
            draw(s,c,valley(i),0,0,i*STEP)
    for z,x,r,h in tundra.BERGS:
        if 5<z-c.z<view.FAR:draw(s,c,berg(r,h),x,0,z)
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
                   (2.3,.7,-3),(1.4,1,-1.4),(.9,1.5,0),(1,.7,1.7),
                   (3,.3,-1),(5.7,-.45,-3.4))[i]
            mesh+=gem(side*x,y,z,1.24,1.5,1.42,ICE if i%3==1 else SNOW)
            mesh+=gem(side*x,y-.92,z-.5,.43,1.25+i%3*.37,.59,ICE)
            mesh+=gem(side*x,y+.3,z-1.07,.58,.73,.71,WHITE)
        if level>=5:
            mesh+=gem(side*2.4,.52,-4.15,1.44,1.23,.87,SNOW)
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
    s.fill((224,242,255))
    s.set_alpha(alpha)
    return s


@lru_cache(2)
def whiteout(width):
    layer=pg.Surface((width,270),pg.SRCALPHA)
    for j in range(90):
        f=1.62-j*.014
        rect=pg.Rect(0,0,round(width*f),round(270*f))
        rect.center=(width//2,135)
        pg.draw.ellipse(layer,(235,249,255,round(210*(1-j/89)**.94)),rect)
    return layer


@lru_cache(2)
def crystals(width):
    # Feathered frozen rim with deterministic branches, stable as it thickens.
    rng=random.Random(916)
    layer=pg.Surface((width,270),pg.SRCALPHA)
    for j in range(130):
        x,y=rng.uniform(0,width),rng.uniform(0,270)
        edge=j%4
        if edge<2:x=edge*width
        else:y=(edge-2)*270
        angle=(0,math.pi,math.pi/2,-math.pi/2)[edge]+rng.uniform(-.82,.82)
        length=rng.uniform(16,74)*(.7 if width==240 else 1)
        dx,dy=math.cos(angle)*length,math.sin(angle)*length
        pg.draw.polygon(layer,(192,233,255,116),[(x-dy*.22,y+dx*.22),(x+dx,y+dy),(x+dy*.22,y-dx*.22)])
        pg.draw.line(layer,(249,255,255,220),(x,y),(x+dx,y+dy))
        for k in range(1,7):
            u,v=x+dx*k/8,y+dy*k/8
            for sign in (-1,1):
                a=angle+.79*sign
                d=length*(8-k)*.039
                pg.draw.line(layer,(239,255,255,199),(u,v),(u+d*math.cos(a),v+d*math.sin(a)))
    return layer


def glass(s,p,split):
    strength=tundra.cold(p.z)
    if not strength:return
    width=240 if split else 480
    screen=s.subsurface(((480-width)//2,0,width,270))
    ice=p.ice
    storm=.93+.07*math.sin(p.z*.005)**2
    layer=whiteout(width)
    layer.set_alpha(round(255*strength*storm))
    screen.blit(layer,(0,0))
    if ice>.05:
        # Refract the view at low resolution, leaving gauges and sights crisp.
        blur=pg.transform.smoothscale(screen,(width//6,45))
        blur=pg.transform.smoothscale(blur,(width,270))
        blur.set_alpha(round(115*ice**2))
        screen.blit(blur,(0,0))
        rim=crystals(width)
        rim.set_alpha(round(255*ice))
        screen.blit(rim,(0,0))
        layer.set_alpha(round(240*ice**1.4))
        screen.blit(layer,(0,0))


@lru_cache(1)
def flakes():
    rng=random.Random(812)
    return [(rng.randrange(540),rng.randrange(298),rng.uniform(-6,6),1+j%7)
            for j in range(775)]


def snow(s,w):
    strength=tundra.cold(w.z)
    if not strength:return
    wind=tundra.wind(w.z)
    gust=math.sin(w.z*.006+w.time*.38)**2
    s.blit(haze(8*round(strength*(12+4*gust+abs(wind)*.12))),(0,0))
    # Fine powder in the distance and heavier streaks crossing the cockpit.
    drift=-math.cos(w.z*.008)
    for x,y,flutter,k in flakes()[:int(strength*(620+155*gust))]:
        u=(x+53*k*drift+w.time*flutter)%540-30
        v=(y+w.time*(44+20*k))%298-14
        pg.draw.line(s,WHITE if k>=5 else SNOW,(u,v),(u+wind*k*.14,v+1+k),2 if k==7 else 1)


def hud(app,split):
    w,s=app.world,app.screen
    if not tundra.START<=w.z<tundra.END:return
    wind=tundra.wind(w.z)
    app.panel((176,2,128,32),201)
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
