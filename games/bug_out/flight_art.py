"""Flight art. Cached half-resolution sprites, no changes to encounter RNG."""
from functools import lru_cache
from math import sin, cos, pi, hypot
import pygame as pg
from beasts import Rig, STEEL, INK, WHITE, RED, FIRE, GOLD, LIME, BONE
from cabinet import ICE
from menagerie import PINK, VIOLET, TEAL, jewel

d=pg.draw


@lru_cache(64)
def glow(color,r):
    img=pg.Surface((2*r,2*r))
    for j in range(r,0,-1):
        d.circle(img,tuple(int(v*.65*(1-j/r)**2) for v in color),(r,r),j)
    return img


def light(s,x,y,c,r):
    s.blit(glow(c,r),(x-r,y-r),special_flags=pg.BLEND_RGB_ADD)


@lru_cache(128)
def sprite(kind,frame):
    a=Rig(52,52,26,26)
    t=frame*pi/8
    if kind=="fighter":
        for side in (-1,1):
            def p(u,v):return 26+u,26+side*v
            a.plate((155,40,72),p(-11,0),p(6,16),p(17,13),p(9,4))
            a.plate(RED,p(-13,12),p(6,9),p(13,14),p(5,15))
            a.limb(STEEL,[p(12,6),p(0,6),p(-9,8)],3)
            d.line(a.s,GOLD,p(-5,11),p(3,11),1)
        a.plate((98,39,78),(10,26),(28,17),(37,21),(40,26),(37,31),(28,35))
        a.eye(GOLD,24,26,6)
    elif kind=="scrap":
        for side in (-1,1):
            def p(u,v):return 26+u,26+side*v
            a.plate(STEEL,p(-8,4),p(-15,19),p(-9,23),p(9,22),p(14,12),p(8,4))
            for j in range(3):
                u=-9+j*6
                d.line(a.s,INK,p(u,13),p(u,20),3)
                d.line(a.s,GOLD,p(u,13),p(u,15),2)
            a.limb(BONE,[p(13,2),p(18,6),p(19,11)],2)
        a.joint(STEEL,26,26,14)
        a.joint(INK,26,26,10)
        for i in range(8):
            d.circle(a.s,FIRE,(26+7*cos(i*pi/4),26+7*sin(i*pi/4)),2)
    elif kind=="larva":
        for i in range(5,-1,-1):
            x,y=24+i*4,26+i*sin(t+i*.6)
            for side in (-1,1):
                a.plate(PINK,(x,y),(x+7,y+side*(14-i)),(x+1,y+side*3))
            a.joint(VIOLET,x,y,10-i)
        for side in (-1,1):
            a.plate(BONE,(20,26+side*6),(10,26+side*10),(15,26),(20,26))
        a.eye(LIME,21,26,6)
    else:
        ice=kind=="ice"
        palette=((47,99,165),(78,159,216),ICE,WHITE) if ice else ((60,41,62),(109,69,77),(176,111,83),(240,172,117))
        pts=[]
        for i,r in enumerate((17,15,18,16,17,14,18,16,14,17,15,18)):
            q=t+i*pi/6
            pts.append((26+r*cos(q),26+r*sin(q)))
        d.polygon(a.s,palette[0],pts)
        for j,(u,v) in enumerate(pts):
            z=pts[(j+1)%len(pts)]
            d.polygon(a.s,palette[min(3,int((88-u-v)/19))],[(24,23),(u,v),z])
            if u+v<48:d.line(a.s,palette[3],(u,v),z,2)
        if not ice:
            for i,r in enumerate((5,3,2,2)):
                x=26+(6+i*2)*cos(t+i*2.4)
                y=26+(6+i*2)*sin(t+i*2.4)
                d.circle(a.s,palette[2],(x+1,y+1),r)
                d.circle(a.s,palette[0],(x,y),r)
                d.circle(a.s,palette[1],(x+1,y+1),r-1)
        else:
            d.lines(a.s,WHITE,False,[pts[2],(22,27),pts[5],pts[8]],2)
        d.lines(a.s,INK,True,pts,1)
    size={"ice":49,"fighter":77,"larva":64,"rock":96,"scrap":99}[kind]
    return pg.transform.scale(a.s,(size,size))


def foe(s,e,t):
    x,y=e.x,e.y
    if e.kind=="gate":
        for w,c in ((28,INK),(20,VIOLET),(10,PINK),(4,WHITE)):
            s.fill(c,(x-w//2,y-27,w,54))
        light(s,x,y,PINK,45)
        for side in (-1,1):
            u=x+side*14
            d.lines(s,ICE,False,[(u,y-20),(u+side*6,y),(u,y+20)],2)
        return
    if e.kind=="fighter":
        for offset in (-7,7):
            d.polygon(s,FIRE,[(x+18,y+offset-3),(x+43+5*sin(t*51),y+offset),(x+18,y+offset+3)])
        light(s,x+20,y,RED,36)
    img=sprite(e.kind,int(e.age*(12 if e.kind=="larva" else 4))%16)
    s.blit(img,img.get_rect(center=(x,y)))
    if getattr(e,"flash",0)>t:light(s,x,y,WHITE,45)


def wake_path(points,length):
    """Clip the glow by distance along the trail, even in a tight turn."""
    path=[points[0]]
    for a,b in zip(points,points[1:]):
        dx,dy=b[0]-a[0],b[1]-a[1]
        step=hypot(dx,dy)
        if step>length:
            path.append((a[0]+dx*length/step,a[1]+dy*length/step))
            break
        path.append(b)
        length-=step
    return path


def engine_trails(s,points,tint,t,spacing,scale):
    layers=[]
    if len(points)>1:
        pulse=sin(t*62)
        for length,color,width in ((95,tuple(int(c*.35) for c in tint),4),
                                   (55,tint,2),(23+4*pulse,ICE,4),(14+2*pulse,WHITE,2)):
            layers.append((wake_path(points,length*scale),color,max(1,round(width*scale))))
    for side in (-1,1):
        offset=side*spacing
        for path,color,width in layers:
            d.lines(s,color,False,[(x,y+offset) for x,y in path],width)
        light(s,points[0][0],points[0][1]+offset,tint,round(35*scale))


def wake(s,p,t):
    from orbit import ENGINE_OFFSET,ENGINE_X,FLIGHT_SCALE
    x0=p.x+ENGINE_X*FLIGHT_SCALE
    points=[(x0,p.y),*reversed(p.trail)]
    engine_trails(s,points,p.color,t,ENGINE_OFFSET*FLIGHT_SCALE,1)
    if p.charge>.15:
        light(s,p.x+28,p.y,GOLD if p.charge==1 else ICE,28)
        for j in range(4):
            q=t*8+j*pi/2
            r=19-10*p.charge
            d.circle(s,WHITE,(p.x+30+r*cos(q),p.y+r*sin(q)),2)


def blast(s,z):
    u=1-z.t/.42
    x,y=z.x,z.y
    light(s,x,y,z.c,76)
    if u<.58:
        r=int(9+u*102)
        d.circle(s,GOLD if u>.2 else WHITE,(x,y),r,max(1,int(6-10*u)))
    for i in range(18):
        a=2.4*i
        r=(38+i*4)*u
        dx,dy=r*cos(a),r*sin(a)
        if i%3:
            d.line(s,GOLD if i%2 else z.c,(x+.76*dx,y+.76*dy),(x+dx,y+dy),max(1,int(5-4*u)))
        else:
            w=int((1-u)*(15+i*.45))
            for scale,col in ((1,(94,34,60)),(.81,RED),(.63,FIRE),(.39,GOLD)):
                d.circle(s,col,(x+.51*dx,y+.51*dy),int(w*scale))
    if u<.38:
        d.circle(s,WHITE,(x,y),int(25-60*u))


def rounds(s,f):
    for v in f.hostile:
        light(s,v.x,v.y,RED,22)
        if v.r>10:
            img=sprite("rock",int(f.t*8)%16)
            s.blit(img,img.get_rect(center=(v.x,v.y)))
        d.circle(s,RED,(v.x,v.y),v.r+3)
        d.circle(s,WHITE,(v.x,v.y),v.r-2)
    for v in f.shots:
        c=f.pilots[v.i].color
        x,y=v.x,v.y
        length=58 if v.r>10 else 22
        light(s,x,y,c,52 if v.r>10 else 18)
        d.polygon(s,c,[(x-length,y-length*v.vy/611),(x,y-v.r),(x+v.r,y),(x,y+v.r)])
        d.circle(s,c,(x,y),v.r)
        d.circle(s,WHITE,(x,y),int(v.r*.65))
        if v.r>10:
            for j in range(3):
                d.arc(s,ICE,(x-22,y-22,44,44),f.t*18+j*2.09,f.t*18+j*2.09+1.55,3)


def capsule(s,v,t):
    x,y=v.x,v.y
    c=(ICE,GOLD,LIME)[v.kind]
    light(s,x,y,c,43)
    for i in range(2):
        d.arc(s,c,(x-24,y-24,48,48),i*pi+t*3,i*pi+t*3+1.9,2)
    for r,col in ((20,INK),(17,STEEL),(14,c)):
        d.polygon(s,col,[(x+r*cos(i*pi/3),y+r*sin(i*pi/3)) for i in range(6)])


@lru_cache(24)
def debris(kind,size):
    img=pg.transform.scale(sprite(kind,3),(size,size))
    img.fill((79,88,134,200),special_flags=pg.BLEND_RGBA_MULT)
    return img


def vista(s,k,t):
    if k in (0,1,2,3):
        x=690+int(89*cos(t*.1))
        y=145 if k in (0,2) else 355
        c=(244,126,69) if k in (0,3) else (94,173,237)
        light(s,x,y,c,187)
        d.circle(s,c,(x,y),42)
        d.circle(s,(255,235,189),(x,y),38)
        for i in range(3):
            u=73+19*i
            d.line(s,c,(x-u,y+8*i),(x+u,y+8*i),1)
        d.circle(s,(47,44,86),(x-72,y+25),101)
        d.circle(s,(14,19,47),(x-79,y+31),106)
        for j in range(4):
            d.arc(s,c,(x-175,y-75,202,202),.11+j*.35,.37+j*.35,2)
    if k==4:
        for i in range(28):
            a=i*pi/14+t*.09
            u,v=cos(a),.72*sin(a)
            d.line(s,(32,28,77),(912+u*58,270+v*58),(912+u*1130,270+v*1130),2)
            r=75+((i*103+t*284)%882)
            d.line(s,(83,75,144),(912+u*r,270+v*r),(912+u*r*1.15,270+v*r*1.15),2)
        light(s,911,270,VIOLET,146)
        d.circle(s,(9,7,23),(911,270),54)
        d.circle(s,VIOLET,(911,270),54,3)
    if k==5:
        for j in range(7):
            w=722+24*j
            d.arc(s,(189,136,121) if j%2 else (246,193,136),(739-w//2,301-j*3,w,78+j*6),3.24,6.15,2)
    if k==6:
        for j in range(8):
            x=(j*143-t*43)%1100-75
            y=61 if j%2 else 478
            for i in range(18):
                u=x+sin(i*.32+t*2+j)*i*2
                v=y+(1 if j%2 else -1)*i*5
                d.circle(s,(86,30,79),(u,v),14-int(i*.65))
                d.circle(s,(152,55,105),(u-3,v),6-int(i*.33))
    if k==4:return
    for layer,count in enumerate((34,13,4)):
        size=(16,37,89)[layer]
        img=debris(("rock","ice","fighter","scrap","rock","ice","larva")[k],size)
        for i in range(count):
            x=(i*379+layer*282-t*(34,85,178)[layer])%1090-84
            y=(i*97+layer*223)%530
            if layer==2:y=(8 if i%2 else 467)+sin(t+i)*16
            if k in (0,5) and layer==0:y=232+x*.18+sin(i*3)*47
            s.blit(img,(x,y))


def armor(a,b,t):
    # Details follow the existing boss rigs and avoid the destructible nodes.
    for side in (-1,1):
        def p(u,v):return 98+u,80+side*v
        if b==0:
            for i in range(6):
                u=-14+i*12
                a.plate((37,129,145),p(u,39),p(u+1,59-i*3),p(u+12,36))
                a.joint(ICE,*p(u+3,35),2)
            for j in range(5):
                u=-63+j*4
                a.plate(BONE,p(u,14),p(u+5,16),p(u+2,4))
        elif b==1:
            for i in range(4):
                u=-26+17*i
                a.plate(STEEL,p(u,42),p(u+14,44),p(u+20,54),p(u+3,51))
                d.line(a.s,ICE,p(u+6,46),p(u+11,47),2)
            for i in range(5):
                u=17+i*8
                d.line(a.s,INK,p(u,4),p(u+5,30),4)
                d.line(a.s,RED,p(u,7),p(u+1,14),2)
        elif b==2:
            for i in range(6):
                u=4+i*8
                a.limb(TEAL,[p(u,19),p(u+13,34),p(u+26,52+9*sin(i+t*4))],2)
                a.joint(ICE,*p(u+26,52+9*sin(i+t*4)),2)
        elif b==3:
            for i in range(6):
                q=t*.55+i*pi/3
                d.arc(a.s,ICE,(25,7,146,146),q,q+.37,2)
                d.arc(a.s,GOLD,(48,30,100,100),-q,-q+.67,2)
                d.line(a.s,PINK,p(-93,3+i),p(91,3+i),1)
        else:
            for i in range(6):
                u=-50+i*18
                a.plate((172,57,86),p(u,28),p(u+7,48),p(u+13,54),p(u+19,29))
                a.joint(LIME,*p(u+8,37),4)
                a.plate(BONE,p(u,20),p(u+6,23),p(u+2,7))
            a.limb(PINK,[p(-54,25),p(-72,46),p(-89,39+8*sin(t*4))],5)
