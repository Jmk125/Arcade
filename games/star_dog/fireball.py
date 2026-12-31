"""Camera-facing fire and smoke sprites, shared by both flight cameras."""
import math
from functools import lru_cache
import pygame as pg
import view


@lru_cache(24)
def burst(frame):
    s=pg.Surface((112,112),pg.SRCALPHA)
    f=frame/24
    fade=1-f
    spread=math.sqrt(f)
    ring=round(5+42*spread)
    if f<.58:
        pg.draw.circle(s,(255,200,87,round(220*(1-f/.58))),(56,56),ring,2)
    for j in range(11):
        a=j*2.4
        x=56+round(math.sin(a)*spread*(16+j%4*4))
        y=56+round(math.cos(a)*spread*17-22*f*f)
        pg.draw.circle(s,(52,40,62,round(215*fade)),(x,y),round((5+9*spread)*(1-.5*f)))
    for j in range(20):
        a=j*2.4
        r=(15+8*(j%5))*spread
        x,y=round(r*math.sin(a)),round(r*math.cos(a))
        pg.draw.line(s,(255,164,47,round(255*fade)),(56+x,56+y),
                     (56+int(x*.77),56+int(y*.77)),2)
        pg.draw.circle(s,(255,244,157,round(255*fade)),(56+x,56+y),1)
    for j in range(9):
        a=j*2.4
        x=56+round(math.sin(a)*spread*(10+6*(j%4)))
        y=56+round(math.cos(a)*spread*21-15*f*f)
        r=round((13+j%4)*max(0,1-f*1.35)*(1+.13*math.sin(j+frame*1.7)))
        if r:
            pg.draw.circle(s,(209,46,21),(x,y),r)
            pg.draw.circle(s,(255,123,21),(x,y+1),round(r*.79))
            pg.draw.circle(s,(255,222,67),(x,y+2),round(r*.52))
    if f<.42:
        pg.draw.circle(s,(255,255,211),(56,56),round(19*(1-f/.42)))
    return s


def draw(s,cam,blast):
    x,y,z,age,size=blast[:5]
    bomb=len(blast)>5 and blast[5]=="bomb"
    p=cam.project(x,y,z)
    if not p:return
    diameter=max(10,min(216,round(49*size*p[2])))
    sprite=pg.transform.scale(burst(min(23,int(age*24/.7))),(diameter,diameter))
    if bomb:
        span=max(36,min(460,round(185*p[2])))
        ring=pg.transform.scale(shock(min(23,int(age*24/.7))),(span,span))
    def paint():
        if bomb:
            s.blit(ring,ring.get_rect(center=(round(p[0]),round(p[1]))))
        s.blit(sprite,sprite.get_rect(center=(round(p[0]),round(p[1]))))
    depth=cam.local(x,y,z)[2] if hasattr(cam,"local") else z-cam.z
    view.effect(cam,depth-4*size,paint)


@lru_cache(24)
def shock(frame):
    size=256
    s=pg.Surface((size,size),pg.SRCALPHA)
    f=frame/24
    origin=(128,128)
    r=int(12+111*math.sqrt(f))
    fade=int(255*(1-f))
    for i in range(10):
        pg.draw.circle(s,(255,112,24,round(fade*(i+1)*.047)),origin,r-i*max(1,r//14))
    for dr,col,width in ((0,(82,213,255,fade),2),(-4,(255,251,202,fade),4),(-10,(255,133,38,fade),2)):
        pg.draw.circle(s,col,origin,r+dr,width)
    for j in range(31):
        a=j*2.4
        vx,vy=math.cos(a),math.sin(a)
        d=r*(.54+.45*abs(math.sin(17*j)))
        pg.draw.line(s,(255,164,50,fade),(128+vx*d*.7,128+vy*d*.7),(128+vx*d,128+vy*d),2)
        pg.draw.circle(s,(255,252,201,fade),(128+vx*d,128+vy*d),2)
    if frame<6:
        reach=120-frame*15
        pg.draw.polygon(s,(255,243,195,fade),[(128-reach,128),(128,117),(128+reach,128),(128,139)])
    return s
