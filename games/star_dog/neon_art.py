"""Night skyline and Night Owl interceptor."""
import math, random
from functools import lru_cache
import pygame as pg
import terrain,cloud_art
import view
from neon import TOWERS,blocked,DISTRICTS,TRAIL_SECONDS
from catharsis import pos,aim

PINK=(255,57,159)
ICE=(62,245,252)
GOLD=(255,190,71)
INK=(18,16,51)
D=pg.draw


@lru_cache(None)
def city():
    s=pg.Surface((960,540))
    rng=random.Random(33)
    for y in range(540):
        D.line(s,view.mix((8,8,38),(207,58,137),min(1,max(0,(y-76)/223))**2),(0,y),(959,y))
    for _ in range(720):
        s.set_at((rng.randrange(960),rng.randrange(296)),rng.choice((ICE,(117,99,176),(255,223,187))))
    for r,col in [(64,(93,48,126)),(56,(226,105,177)),(51,(255,203,161))]:
        D.circle(s,col,(337,186),r)
    for j in range(3):
        x=0
        while x<960:
            w=rng.randint(10,27)
            y=rng.randint(198,271)+37*j
            col=((98,45,119),(52,32,93),INK)[j]
            s.fill(col,(x,y,w,540-y))
            s.fill(col,(x+3,y-6,w-6,7))
            c=rng.choice((ICE,PINK,GOLD))
            for i in range(x+3,x+w-2,5):
                for v in range(y+4,390,6):
                    if rng.random()<.36:
                        s.fill(view.mix(col,c,.55),(i,v,2,2))
            x+=w
    for _ in range(900):
        x,y=rng.randrange(960),rng.randrange(383,540)
        s.fill(rng.choice((ICE,PINK,(64,46,117))),(x,y,6,1))
    return s


def backdrop(s,yaw,horizon):
    s.fill((8,8,38))
    if horizon+240<s.get_height():
        s.fill(INK,(0,max(0,horizon+240),480,270))
    offset=int(yaw*960/math.tau)%960
    for x in (-offset,960-offset):
        s.blit(city(),(x,horizon-300))


@lru_cache(None)
def tower(h,r=17,style=0,far=False,faces=None):
    tone=(ICE,PINK,GOLD,(149,111,255))[style]
    wall=((26,29,71),(48,24,73),(30,31,62),(32,22,68))[style]
    # The foundation extends through the street plane at y=0.
    m=view.box(0,h/2-2,0,r*2,h+4,r*2,wall)
    m+=view.box(0,3,0,2*r+3,10,2*r+3,(23,18,53))
    m+=view.box(0,8,0,2*r+3,1.5,2*r+3,tone)
    for sign in (-1,1):
        for axis in (0,1):
            if faces and faces[axis]!=sign:continue
            def panel(a,b,y,top,col):
                d=sign*(r+.35)
                pts=[(a,y,d),(b,y,d),(b,top,d),(a,top,d)]
                return view.flat([(z,v,x) for x,v,z in pts] if axis else pts,col)
            m+=panel(-r+2,-r+5,9,h,tone)
            m+=panel(r-6,r-4,9,h,tone)
            for j,y in enumerate(range(14,h,48 if far else 13)):
                if y>200 and j%3:continue
                bright=j%6==style
                col=tone if bright else (65,75,144) if j%3 else (107,93,164)
                if far or y>170:
                    m+=panel(-r+9,r-9,y,y+4,col)
                else:
                    for k in range(3):
                        left=-r+9+k*(2*r-15)/3
                        m+=panel(left,left+(2*r-15)/3-3,y,y+(2 if bright else 5),
                                 col if (j*5+k*7+style)%4 else (45,43,90))
    return m


@lru_cache(None)
def owl():
    m=view.gem(0,0,0,11,9,17,(107,69,163),8)
    for sign in (-1,1):
        for j in range(3):
            tip=sign*(28-4*j)
            m+=view.flat([(5*sign,2,10-j*5),(tip,6-j*3,-5-j*6),(12*sign,-2,-11)],(ICE,PINK,(114,89,206))[j])
        m+=view.gem(sign*5,3,9,6,6,5,INK,8)
        m+=view.gem(sign*5,3,13,4,4,2,GOLD,8)
        m+=view.gem(sign*5,3,15,2,3,1,INK)
        m+=view.gem(sign*6,1,-10,3,3,6,ICE)
        m+=view.flat([(0,5,13),(sign*12,13,7),(sign*9,6,13)],PINK)
    return m+view.gem(0,0,14,2,4,4,GOLD)


class StreetCamera:
    h=270
    focal=view.FOCAL
    sp,cp=0,1
    def __init__(self,c):
        self.x,self.y,self.z=c.x,c.y,c.z
    def local(self,x,y,z):
        return x-self.x,y-self.y,z-self.z


def approach(s,c,t):
    backdrop(s,t*.025,158)
    terrain.draw(s,StreetCamera(c),9)
    for j in range(int(c.z//180),int(c.z//180)+4):
        z=j*180+90
        for side in (-1,1):
            style=(j+side)%4
            view.draw_model(s,c,tower(480,64,style,z-c.z>310,(-1,-side)),side*148,0,z)


@lru_cache(2)
def battery(armed):
    light=(255,82,32) if armed else GOLD
    m=view.box(0,0,-7,19,17,7,INK)+view.box(0,0,-4,16,14,5,(94,77,137))
    m+=view.gem(0,0,0,9,8,7,(54,41,86),8)
    for side in (-1,1):
        m+=view.box(side*5,0,6,4,5,13,(137,121,161))
        m+=view.box(side*5,0,13,4,4,2,light)
    return m+view.gem(0,0,6,3,3,3,light)


def arena(s,c,p,e,add,line):
    backdrop(s,p.heading,round(c.h/2+c.focal*math.tan(p.pitch)))
    from express_art import wreck
    terrain.draw(s,c,e.stage)
    wreck(add,line,s,c,e)
    for x,h,z,r in TOWERS:
        dx,dz=x-c.x,z-c.z
        dist=math.hypot(dx,dz)
        if dist>view.ARENA_FAR-90:continue
        # Cut away a near facade if the chase camera backs into it.
        if abs(dx)<r+3 and abs(dz)<r+3:continue
        ahead=dx*c.sn+dz*c.cs
        if ahead < -r*1.5:continue
        if abs(p.pitch)<.35 and abs(dx*c.cs-dz*c.sn)>max(0,ahead)*2.2+4*r:continue
        # Only the two street-facing sides can expose their window panels.
        faces=tuple(0 if abs(v)<r else -1 if v>0 else 1 for v in (dz,dx))
        dark=e.district==2 or (abs(x)<200 and abs(z)<200)
        model=tower(h,r,(x//216+2*(z//216))%4,dist>310,faces)
        add(model,x,0,z,tint=(29,22,58) if dark else None)
    for t in e.parts:
        if t is e.owl or t.dead:continue
        gun=t.role=="battery"
        model=battery(bool(t.lock)) if gun else cloud_art.fighter(1)
        add(model,*pos(t),yaw=t.yaw,tint=GOLD if t.flash else None,scale=1 if gun else 1.35)
        if t.lock:
            line(s,c,pos(t),t.lock,(255,83,28),1)
    if e.remaining:
        add(owl(),*pos(e.owl),yaw=e.yaw,roll=.47*math.sin(e.angle*2),tint=GOLD if e.owl.flash else None)
        last=pos(e.owl)
        for stamp,point in e.trail:
            age=(e.clock-stamp)*5.5/TRAIL_SECONDS
            colour=view.mix((238,245,255),INK,(age-2.6)/3.3)
            line(s,c,last,point,ICE if age<.2 else colour,3 if age<1 else 2 if age<4 else 1)
            last=point
        if e.warning:
            line(s,c,pos(e.owl),e.warning,PINK,2)


def hud(s,c,p,e,label,blip):
    if e.w.retreat:return
    if not e.remaining:
        label("NEON HEIGHTS SECURE",240,40,GOLD,22)
        return
    for x,h,z,r in TOWERS:
        if math.hypot(p.x-x,p.z-z)<900:blip((x,p.y,z),(98,105,168),2)
    if not e.found:
        for t in e.parts:
            if t is e.owl or t.dead or math.dist(pos(t),pos(p))>300:continue
            if blocked(pos(p),pos(t)):continue
            blip(pos(t),GOLD,2)
            if t.lock and t.victim is p:
                label("TURRET LOCK" if t.role=="battery" else "INCOMING",240,49,GOLD)
        heading=("N","NE","E","SE","S","SW","W","NW")[round(p.heading*4/math.pi)%8]
        label("SEARCH "+DISTRICTS[e.district]+"  /  HDG "+heading,240,31,ICE)
        signal=""
        if e.clock>15:
            distance=math.dist(pos(p),pos(e.owl))
            signal="  /  SIGNAL "+("STRONG" if distance<260 else "FAINT" if distance<550 else "WEAK")
        label("E%+d  N%+d"%(round(p.x/216),round(p.z/216))+signal,240,c.h-31,GOLD)
        return
    target=pos(e.owl)
    blip(target,PINK,4)
    d,a,b=aim(p,target)
    u=c.project(*target)
    if not u or not ((130 if c.split else 10)<u[0]<(350 if c.split else 470) and 20<u[1]<c.h-5):
        x=460 if a>0 else 20
        y=max(32,min(c.h-15,c.h/2-b*80))
        label(">>" if a>0 else "<<",x,y,PINK,22)
    if e.warning:
        label("DODGE THE VOLLEY",240,32,PINK)
    elif blocked(pos(p),target):
        label("TOWER IN THE WAY",240,32,GOLD)

