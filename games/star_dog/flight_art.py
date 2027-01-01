import math
import random
from functools import lru_cache
import pygame as pg

D = pg.draw
INK = (8, 13, 35)
ICE = (106, 244, 255)
GOLD = (255, 202, 79)
STEEL = (70, 101, 148)
WHITE = (255, 249, 225)


def pilot(dark, talk, custom=None):
    s = pg.Surface((96,96))
    rng = random.Random(82)
    def oval(c,x,y,w,h):
        D.ellipse(s,c,(x-w,y-h,w*2+1,h*2+1))
    def poly(c,*points):
        D.polygon(s,c,points)
    def line(c,*points,w=1):
        D.lines(s,c,False,points,w)
    if dark:
        shade,mid,base,light,shine = [(22,20,33),(36,33,44),(54,51,63),(83,80,91),(126,127,135)]
        beard,cream,tan = (180,120,80),(237,184,124),(124,77,63)
        suit,accent = (36,64,107),GOLD
    else:
        shade,mid,base,light,shine = [(184,148,104),(218,188,144),(238,230,212),(249,244,232),(255,254,247)]
        beard,cream,tan = (244,237,220),(255,253,244),(206,188,160)
        suit,accent = (173,37,61),ICE
    if custom:
        suit,accent=(94,53,149),(208,148,255)
    s.fill((22,36,69))
    for j in range(0,96,4):
        s.fill((28,53,85),(0,j,96,2))
    for j in range(4):
        D.circle(s,STEEL,(48,45),36+j*6,1)
    for x in (6,85):
        for y in range(5,23,5):
            s.fill(accent,(x,y,5,2))
    oval(INK,48,101,46,26)
    oval(suit,48,101,43,24)
    poly(INK,(15,73),(36,76),(48,87),(60,76),(81,73),(70,96),(26,96))
    poly(accent,(18,76),(30,80),(39,96),(30,96))
    poly(accent,(78,76),(66,80),(57,96),(66,96))
    for x in (8,16,24,68,76,84):
        line(WHITE,(x,93),(x+3,89),(x+6,93),w=2)
    oval(INK,48,40,37,39)
    oval(STEEL,48,40,35,37)
    oval(INK,48,41,34,36)
    if custom:
        custom(s,talk)
    else:
        for sign in (-1,1):
            x=48+sign*30
            oval(INK,x,48,14,27)
            oval(shade,x,48,12,25)
            poly(mid,(x-sign*12,21),(x+sign*6,26),(x+sign*10,49),(x+sign*5,65),(x-sign*6,56))
            line(base,(x-sign*6,23),(x+sign*4,32),(x+sign*6,46),w=3)
        oval(shade,48,46,30,37)
        oval(base,48,43,29,35)
        oval(light if not dark else mid,47,44,26,32)
        oval(shine if not dark else base,44,30,22,19)
        if dark:
            for j in range(106):
                x,y=rng.randrange(10,87),rng.randrange(13,68)
                if (x-48)**2+(y-44)**2>37**2 or (y>29 and abs(x-48)<23):
                    continue
                r=rng.randrange(3,8)
                oval(mid,x,y,r,r)
                D.arc(s,rng.choice([light,base,shine]),(x-r,y-r,r*2,r*2),.65,2.95,2)
        else:
            for x,y in [(25,28),(33,18),(46,15),(58,19),(61,24)]:
                poly(shine,(x-6,y+4),(x-2,y-7),(x+1,y-2),(x+7,y-5),(x+9,y+5))
        for sign in (-1,1):
            x=48+sign*15
            oval(mid,x,43,10,11)
            oval(beard if dark else base,x,35,8,5)
            line(cream if dark else shine,(x-6,36),(x,32),(x+6,34),w=2)
            oval(shade,x,44,8,8)
            oval((42,24,29),x,44,6,7)
            oval((151,81,42),x,46,5,4)
            oval((21,15,23),x,43,4,5)
            oval(WHITE,x-2,41,2,2)
        my=58 if dark else 63
        oval(tan,48,my+6,21,16)
        oval(beard,48,my+6,19,15)
        oval((47,23,34),48,my+7,14,13 if talk else 7)
        if talk:
            oval((203,62,88),48,my+14,8,8)
            oval((251,130,133),47,my+16,6,6)
            line((173,49,79),(48,my+12),(48,my+16))
        oval(cream,48,my-6,11,15)
        for sign in (-1,1):
            x=48+sign*8
            oval(cream,x,my+2,11,8)
            for j in range(4):
                u=x+sign*j*3
                line(beard,(u,my),(u+sign*3,my+5+j%2*3),w=2)
                s.set_at((x+sign*(j+1),my+1+j%2*2),tan)
        oval((38,23,29),48,my-3,10,7)
        oval((94,71,73),47,my-6,7,3)
        line((184,150,139),(43,my-7),(48,my-8))
        for x in (43,53):
            oval(INK,x,my-2,3,2)
    for x in (8,88):
        oval(INK,x,51,8,15)
        oval(STEEL,x,50,6,13)
        oval(INK,x,51,5,10)
        s.fill(accent,(x-2,44,4,12))
    for col,w in [(INK,5),(STEEL,2)]:
        line(col,(87,57),(80,73),(66,77),w=w)
    oval(INK,65,77,7,4)
    s.fill(accent,(61,76,7,2))
    return s


@lru_cache(24)
def panel(w,h,alpha):
    s=pg.Surface((w,h),pg.SRCALPHA)
    edge=[(0,6),(6,0),(w-1,0),(w-1,h-8),(w-8,h-1),(0,h-1)]
    D.polygon(s,(*INK,alpha),edge)
    D.lines(s,STEEL,True,edge)
    s.fill(ICE,(7,0,min(38,w-8),2))
    for x in range(w-26,w-7,5):
        D.line(s,STEEL,(x,h-4),(x+2,h-6))
    return s


@lru_cache(1)
def logo():
    from arcade_type import Face
    text=Face(76).render('STAR DOG',False,(255,255,255)).convert_alpha()
    w,h=text.get_size()
    s=pg.Surface((w+36,h+15),pg.SRCALPHA)
    for offset,col in [(8,(110,32,68)),(5,(225,57,49)),(2,(255,146,46)),(0,WHITE)]:
        for y in range(h):
            strip=text.subsurface((0,y,w,1)).copy()
            tone=col if offset or y<22 else (255,221,100) if y<31 else (255,175,48)
            strip.fill(tone,special_flags=pg.BLEND_RGB_MIN)
            s.blit(strip,(7+(h-y)//4,y+offset))
    return s

def paint_sky(s,mix):
    rng=random.Random(15)
    for y in range(270):
        col=mix((10,12,49),(72,57,153),y/98) if y<98 else mix((72,57,153),(255,139,109),(y-98)/38)
        s.fill(col,(0,y,480,1))
    for j in range(320):
        x,y=rng.randrange(480),rng.randrange(119)
        s.set_at((x,y),mix(WHITE,(67,80,162),rng.random()))
        if j%29==0:
            D.line(s,ICE,(x-2,y),(x+2,y))
            D.line(s,WHITE,(x,y-3),(x,y+3))
    for j in range(35):
        y=rng.randint(91,134)
        x=rng.randint(-40,480)
        D.polygon(s,mix((137,83,168),(255,177,131),(y-90)/42),[(x,y),(x+34,y-3),(x+76,y)])
    for r,c in [(31,(99,91,173)),(28,(190,216,143)),(26,(121,158,95)),(23,(179,208,73)),(20,(214,237,97))]:
        shift=(31-r)//2
        D.circle(s,c,(397-shift,72-shift),r)
    for sign in (-1,1):
        D.lines(s,WHITE,False,[(397+sign*(37-26*math.cos(i/10)),72+24*math.sin(i/10)) for i in range(-9,10)],2)
    D.arc(s,ICE,(346,55,103,39),3.2,6.25,2)
    s.fill((51,61,99),(0,143,480,127))
    for j in range(3):
        for x in range(-50,520,31):
            y=rng.randint(98+j*12,124+j*7)
            col=[(122,86,161),(77,64,133),(44,51,100)][j]
            D.polygon(s,col,[(x-38,149),(x,y),(x+56,149)])
            D.polygon(s,mix(col,(255,163,146),.25),[(x-38,149),(x,y),(x-9,139)])
    for x in range(0,480,3):
        y=rng.randint(130,141)
        D.polygon(s,(29,58,87),[(x-5,146),(x,y),(x+5,146)])


def terrain(s,cam,mix,haze):
    first=math.floor((cam.z+8)/26)
    def bank(i):
        return 42*math.sin(i*.16)+19*math.sin(i*.31)
    for i in range(first+18,first-1,-1):
        a,b=max(i*26-cam.z,8),(i+1)*26-cam.z
        if b<=a:
            continue
        u,v=300/a,300/b
        y,z=int(135+cam.y*u),int(135+cam.y*v)
        if z>270:
            continue
        fog=(a-70)/420
        def band(left,right,col):
            x=240+(bank(i)-cam.x)*u
            q=240+(bank(i+1)-cam.x)*v
            D.polygon(s,mix(col,haze,fog),[(x+left*u,y),(x+right*u,y),(q+right*v,z),(q+left*v,z)])
        s.fill(mix((36,112+i%3*6,101),haze,fog),(0,z,480,y-z+1))
        band(-28,28,(68,157,114))
        band(-19,19,(224,176,117))
        band(-16,16,(36,116+i%3*9,168))
        band(-14,14,(39,162,190))
        for n in range(4):
            left=(i*17+n*7)%26-13
            band(left,left+.8,(92,203,212))
        for sign in (-1,1):
            for j in range(3):
                x=sign*(34+((i*31+j*62)%172))
                band(x,x+12,(30,96+j*9,97))


def jets(s,cam,x,y,z,roll,yaw,pitch,t,boost=False):
    depth=cam.local(x,y,z)[2] if hasattr(cam,'local') else z-cam.z
    if not 10<=depth<=300:
        return
    if getattr(cam,"faces",None) is not None:
        cam.faces.append((depth-5,None,lambda:jets(s,cam,x,y,z,roll,yaw,pitch,t,boost)))
        return
    for sign in (-1,1):
        a=sign*2.4*math.cos(roll)-.1*math.sin(roll)
        b=-.1*math.cos(roll)-sign*2.4*math.sin(roll)
        def point(d):
            h=b*math.cos(pitch)+d*math.sin(pitch)
            f=d*math.cos(pitch)-b*math.sin(pitch)
            return cam.project(x+a*math.cos(yaw)+f*math.sin(yaw),y+h,z+f*math.cos(yaw)-a*math.sin(yaw))
        p=point(-4.5)
        if not p:
            continue
        for k,c in enumerate([(42,83,244),(41,210,255),(241,255,239)]):
            r=max(1,round(p[2]*(.75-.18*k)))
            q=point(-4.5-(1+.08*math.sin(t*41))*(10 if boost else 5)*(1-k*.31))
            if q:
                D.polygon(s,c,[(p[0]-r,p[1]),(p[0]+r,p[1]),q[:2]])
            D.circle(s,c,p[:2],r)

def sleeping(s,t):
    # Lucy curls up on her cushion under the flight display.
    def oval(c,x,y,w,h):
        D.ellipse(s,c,(x-w,y-h,2*w,2*h))
    oval(INK,74,246,59,12)
    oval((107,42,92),74,241,57,13)
    oval((235,82,110),74,239,55,10)
    y=228+round(math.sin(t*2))
    oval((139,83,60),84,y,35,16)
    oval((250,207,137),84,y-2,34,14)
    oval((255,237,187),90,y-5,24,9)
    oval((202,140,83),54,230,22,15)
    oval((255,223,158),55,229,21,15)
    oval((255,242,209),50,237,20,7)
    oval((200,128,69),71,232,9,13)
    oval((235,167,88),70,230,7,11)
    oval(INK,43,236,5,3)
    for x in (39,56):
        D.lines(s,INK,False,[(x-3,227),(x,229),(x+4,227)],2)
    for j in range(3):
        f=(t*.38+j/3)%1
        x=120+int(16*f)
        y=229-int(41*f)
        r=3+int(f*4)
        D.lines(s,WHITE,False,[(x,y),(x+r,y),(x,y+r),(x+r,y+r)],2)


def maneuver(s,p,x,y,k):
    """Local wingtip vortices and tumbling segmented deflector bands."""
    damage(s,p,x,y,k)
    if getattr(p,"surge",0):
        f=1-p.surge/.78
        for i in range(18):
            a=i*math.tau/18+f*1.7
            r=k*(8+f*(15+i%4))
            u,v=math.cos(a),math.sin(a)
            length=k*(1-f)*(4+i%5)
            D.line(s,WHITE if i%3==0 else ICE if i%2 else (255,91,193),
                   (x+u*r,y+v*r),(x+u*(r+length),y+v*(r+length)),2 if f<.6 else 1)
    if p.boosting:
        for side in (-1,1):
            for j in range(10):
                f=(p.world.time*(1.8+j%3*.28)+j*.618)%1
                r=(6+j%5+19*f*f)*k
                a=p.lean*.48+side*((j%4-1.5)*.24+.09*math.sin(6*f+j))
                dx,dy=side*math.cos(a),-side*math.sin(a)
                length=(1.5+f*5)*k
                start=(x+dx*r,y+dy*r-4*k+f*9*k)
                end=(start[0]+dx*length,start[1]+(dy+.55)*length)
                D.line(s,ICE if j%3 else WHITE,start,end,1)
                if j%4==0:D.line(s,WHITE,end,(end[0]+dx*k,end[1]+k),2)
    if not p.rolling():return
    phase=1-p.roll_time/.55
    radius=k*(8.3+1.5*math.sin(phase*math.pi))
    for band in range(2):
        for j in range(8):
            angle=j*math.tau/8+phase*p.roll_dir*(9 if band else -6)
            for i in range(5):
                a=angle+i*.108*p.roll_dir
                b=a+.106*p.roll_dir
                r=radius*(1+.14*band-.045*math.sin(i*.8))
                color=((49,105,218),ICE,WHITE) if not band else ((153,51,165),(255,99,207),WHITE)
                D.line(s,color[i//2],(x+r*math.cos(a),y+r*math.sin(a)),
                       (x+r*math.cos(b),y+r*math.sin(b)),1+i//2)


def damage(s,p,x,y,k):
    """Broken shield segments on impact and a sputtering engine at low health."""
    t=p.world.time
    f=(t-p.hit_time)/.36
    if 0<=f<1:
        r=k*(8+6*f)
        for i in range(12):
            a=i*math.tau/12+f*.25
            points=[(x+r*math.cos(a+j*.09),y+r*.55*math.sin(a+j*.09))
                    for j in range(5-int(3*f))]
            D.lines(s,WHITE if f<.2 else ICE,False,points,2 if f<.5 else 1)
            dx,dy=math.cos(a)*r,math.sin(a)*r*.6
            D.line(s,GOLD,(x+dx,y+dy),(x+dx*(1.35-.35*f),y+dy*(1.35-.35*f)))
    if not 0<p.health<=30 or p.safe>1:return
    for j in range(8):
        u=(t*1.8+j/8)%1
        d=(4+3*u)*k
        sx=x+d*math.cos(p.roll)+k*u*math.sin(j*7+t*5)
        sy=y-d*math.sin(p.roll)+k*(.6+5*u)
        radius=max(1,int(k*(.25+.8*math.sin(u*math.pi))))
        D.circle(s,(48,42,63),(sx,sy),radius)
        D.circle(s,(106,94,115),(sx,sy-radius*.4),max(1,radius//2))
        if j%3==0:D.line(s,GOLD,(sx,sy),(sx+2,sy+4),2)


@lru_cache(maxsize=2)
def impact_frame(size):
    layer=pg.Surface(size,pg.SRCALPHA)
    for i in range(22):
        D.rect(layer,(255,54,35,int(172*(1-i/22)**2)),layer.get_rect().inflate(-2*i,-2*i),1)
    return layer


def airflow(s,pilots):
    if not pilots:return
    w=pilots[0].world
    if w.state!='fly':return
    width,height=s.get_size()
    boost=any(p.boosting for p in pilots)
    clock=w.time+sum(p.flow_offset for p in pilots)/len(pilots)
    # A sparse peripheral layer leaves the central sight line clear.
    palette={0:(188,244,155),1:(222,248,255),3:(255,155,53),4:GOLD,
             6:(255,183,232),9:ICE,10:STEEL,12:(255,221,146),13:(206,160,255)}
    color=palette.get(w.stage,(170,203,246))
    for j in range(36 if boost else 12):
        u=(clock*(.64+.14*(j%5))+j*.618034)%1
        a=j*2.4
        dx,dy=math.cos(a),math.sin(a)
        scale=(.56+.62*u*u)/max(abs(dx),abs(dy))
        x,y=dx*width*.5,dy*height*.5
        end=(width*.5+x*scale,height*.5+y*scale)
        length=(.015+.14*u*u) if boost else .006+.015*u*u
        start=(end[0]-x*length,end[1]-y*length)
        D.line(s,WHITE if boost and j%4==0 else color,start,end,1)
    age=w.time-max(p.hit_time for p in pilots)
    if 0<=age<.32:
        frame=impact_frame(s.get_size())
        frame.set_alpha(int(255*(1-age/.32)**2))
        s.blit(frame,(0,0))
