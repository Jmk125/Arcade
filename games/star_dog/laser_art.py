"""Shared weapon effects for scrolling and all-range flight."""
from functools import lru_cache
import math
from mounts import muzzle_offset
import pygame as pg
import view

COLORS=(None,(90,255,150),(64,214,255),(255,69,149),(255,177,42))
WHITE=(255,255,242)


@lru_cache(96)
def halo(level,r):
    img=pg.Surface((2*r+1,2*r+1))
    for j in range(r,0,-1):
        gain=(1-j/(r+1))**2
        pg.draw.circle(img,tuple(round(c*gain) for c in COLORS[level]),(r,r),j)
    return img


def light(s,point,level,r):
    r=max(2,min(24,round(r)))
    s.blit(halo(level,r),(round(point[0])-r,round(point[1])-r),special_flags=pg.BLEND_RGB_ADD)


def muzzle(s,cam,p,x,y,z,yaw,pitch):
    when,level=p.last_volley
    age=p.world.time-when
    if level==1 or not 0<=age<.078:return
    fade=(1-age/.078)**.7
    for side in (-1,1):
        dx,dy,dz=muzzle_offset(side*2.6,p.roll,yaw,pitch)
        a=cam.project(x+dx,y+dy,z+dz)
        if not a:continue
        def spark(a=a):
            cx,cy=round(a[0]),round(a[1])
            r=max(1,round(min(9,a[2]*(level-.6)*.39)*fade))
            light(s,a,level,r*3)
            pg.draw.polygon(s,COLORS[level],[(cx-r*2,cy),(cx-1,cy-1),(cx,cy-r),
                            (cx+1,cy-1),(cx+r*2,cy),(cx+1,cy+1),(cx,cy+r),(cx-1,cy+1)])
            pg.draw.circle(s,WHITE,(cx,cy),max(1,round(r*.52)))
        view.effect(cam,getattr(cam,"focal",view.FOCAL)/a[2]-6,spark)


def bolt(s,a,b,level):
    if not a or not b:return
    width=max(2,min(9,round(a[2]*(.6+.23*(level-2)))))
    light(s,a,level,width*(level-.85))
    if level>=3:
        light(s,b,level,width*1.7)
    pg.draw.line(s,COLORS[level],a[:2],b[:2],width)
    pg.draw.line(s,WHITE,a[:2],b[:2],max(1,width//2))


def gauge(s,x,y,level):
    for j in range(4):
        color=COLORS[level] if j<level else (64,64,92)
        dx=x+j*5
        pg.draw.polygon(s,color,[(dx,y+8),(dx+2,y),(dx+5,y),(dx+3,y+8)])
        if j<level:s.fill(WHITE,(dx+2,y,3,1))


def hostile(s,a,b,level=3):
    if not a or not b:return
    bolt(s,a,b,level)
    # Keep head-on bolts readable when their projected length approaches zero.
    r=max(2,min(8,round(a[2]*1.35)))
    light(s,a,level,r*3)
    pg.draw.circle(s,COLORS[level],a[:2],r)
    pg.draw.circle(s,WHITE,a[:2],max(1,r//2))


def bomb(s,cam,b):
    a=cam.project(*b.xyz)
    if not a:return
    depth=cam.local(*b.xyz)[2] if hasattr(cam,"local") else b.xyz[2]-cam.z
    trail=cam.project(*b.tail)
    def paint():
        r=max(4,min(19,round(a[2]*3)))
        center=round(a[0]),round(a[1])
        if trail:
            pg.draw.line(s,COLORS[4],trail[:2],center,max(2,r))
        light(s,a,4,r*3)
        pg.draw.circle(s,(42,24,56),center,r+2)
        pg.draw.circle(s,COLORS[4],center,r)
        pg.draw.circle(s,WHITE,center,max(2,r//2))
        for j in range(3):
            angle=b.age*9+j*math.tau/3
            tip=(center[0]+round(math.cos(angle)*(r+3)),center[1]+round(math.sin(angle)*(r+3)))
            pg.draw.circle(s,COLORS[2],tip,max(2,r//4))
    view.effect(cam,depth-3,paint)
