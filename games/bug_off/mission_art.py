"""World-space artwork for planetary missions, water and charged throws."""
import math
from math import sin, cos, pi
import pygame as pg
from pygame import draw as d
from hive import TINT
from operations import MISSIONS

INK = (15,15,31)
RED = (255,66,98)
GOLD = (255,208,85)
ICE = (174,248,255)
OK = (111,255,142)
STEEL = (79,102,129)


def bar(s,x,y,w,u,c):
    d.rect(s,INK,(x-w//2-2,y-2,w+4,8))
    d.rect(s,c,(x-w//2,y,max(0,int(w*min(1,u))),4))


def ripples(s,p,cx,cy,t):
    for j in (0,.5):
        r = 7+int(14*((t*(1.6 if p.moving else .7)+j)%1))
        d.ellipse(s,ICE,(p.x-cx-r,p.y-cy+10-r//2,2*r,r),1)


def aim(s,g,p,cx,cy,maximum):
    x,y = p.x-cx,p.y-cy
    a,b = g.grenade_target(p)
    dx,dy = a-p.x,b-p.y
    c = GOLD if p.charge<maximum else OK
    for i in range(1,15):
        u = i/15
        point = (x+dx*u,y+dy*u-40*sin(pi*u))
        d.circle(s,INK,point,3)
        d.circle(s,c,point,2)
    # Keep a directional marker visible for throws beyond the camera.
    w,h = s.get_size()
    u,v = max(14,min(w-14,a-cx)),max(14,min(h-14,b-cy))
    d.circle(s,c,(u,v),10,2)
    for i in (-1,1):
        d.line(s,c,(u+5*i,v),(u+13*i,v),2)
        d.line(s,c,(u,v+5*i),(u,v+13*i),2)
    if (u,v)!=(a-cx,b-cy):
        d.line(s,c,(u,v),(a-cx,b-cy),4)
    bar(s,x,y+21,38,p.charge/maximum,c)


def terrain(s,h,cx,cy):
    x,y = h.x-cx,h.y-cy
    if h.done:
        u = min(1,h.dead_time/9)
        s.fill((255-int(167*u),)*3,special_flags=pg.BLEND_RGB_MULT)
        s.fill((int(34*u),)*3,special_flags=pg.BLEND_RGB_ADD)
        for a,b in h.scars:
            d.polygon(s,INK,[(a-cx+45*cos(j*1.26),b-cy+32*sin(j*1.26)) for j in range(5)])
        return
    if h.phase not in ("heart","rising"):
        return
    for e in h.organs.values():
        n = max(2,int(math.hypot(e.x-h.x,e.y-h.y)/32))
        pts = [(x+(e.x-h.x)*i/n+9*sin(i*3),y+(e.y-h.y)*i/n+8*cos(i*4)) for i in range(n+1)]
        d.lines(s,(67,14,48),False,pts,10)
        d.lines(s,(181,38,84),False,pts,5)
        for j in range(1,n):
            if (j+int(h.g.t*10))%7==0:
                d.line(s,(255,142,161),pts[j],pts[j-1],4)
    if h.phase=="rising":
        d.circle(s,INK,(x,y),int(62-25*h.timer))
        d.circle(s,RED,(x,y),int(62-25*h.timer),5)


def hazards(s,h,cx,cy):
    for r,a,_ in h.rings:
        for side in (a,a+pi):
            angles = [side+.33+(pi-.66)*i/48 for i in range(49)]
            pts = [(h.x-cx+r*cos(v),h.y-cy+r*sin(v)) for v in angles]
            d.lines(s,(132,15,65),False,pts,9)
            d.lines(s,(255,135,168),False,pts,3)
            for p in (pts[0],pts[-1]):
                d.circle(s,OK,p,5)
    for k,a,b,left in h.pools+[("lash",*v) for v in h.tendrils]:
        x,y = a-cx,b-cy
        c = {"acid":GOLD,"gas":OK}.get(k,RED)
        r = {"gas":65,"lash":43}.get(k,48)
        d.circle(s,c,(x,y),r,2)
        if left>0:
            d.circle(s,c,(x,y),max(2,int(r*left/{"gas":1.65,"lash":1.05,"acid":1.2,"collapse":1.6}[k])),2)
        elif k=="lash":
            pts = [(x+12*sin(i*.8),y+8-7*i) for i in range(12)]
            d.lines(s,(98,12,53),False,pts,18)
            d.lines(s,RED,False,pts,8)
            for p in pts[::2]:
                d.circle(s,GOLD,p,3)
        else:
            for i in range(24):
                d.circle(s,c,(x+r*.78*sin(i*7),y+r*.78*cos(i*4)*sin(i)),int(10+4*sin(i+left*6)),2)


def mark(r,s,e,cx,cy):
    x,y = e.x-cx,e.y-cy
    d.circle(s,GOLD,(x,y),e.r+5,2)
    text = "BROOD" if getattr(e,"hatchling",False) else ("TRAP" if e.hp<=.3*e.mhp else "WEAKEN")
    r.fonts.text(s,text,8,GOLD,(x,y-e.r-21),"mc")
    bar(s,x,y-e.r-13,44,e.hp/e.mhp,GOLD)


def tissue(renderer,s,e,x,y,t):
    name = getattr(e,"organ",e.kind.upper())
    color = TINT.get(name,(216,250,111))
    c = (255,240,231) if e.hurt>0 else color
    radius = int(e.r*(1+.085*sin(t*(10 if name=="HEART" else 6))))
    base = (107,26,66)
    d.ellipse(s,INK,(x-radius-7,y-9,radius*2+14,radius))
    for j in range(7):
        a = j*2*pi/7
        pts = [(x,y),(x+radius*cos(a),y+radius*.7*sin(a)),
               (x+radius*1.47*cos(a+.28),y+radius*sin(a+.28))]
        d.lines(s,base,False,pts,9)
        d.lines(s,color,False,pts,2)
    if name=="HEART":
        for j in (-1,0,1):
            pts = [(x,y),(x+j*18,y-46),(x+j*35-5,y-58)]
            d.lines(s,base,False,pts,15)
            d.lines(s,RED,False,pts,7)
        d.polygon(s,base,[(x-42,y),(x+42,y),(x+6,y+43)])
        d.polygon(s,c,[(x-38,y),(x+38,y),(x+5,y+35)])
    count = {"HEART":2,"LUNGS":2,"BRAIN":8,"BROOD SAC":6,"ROOT":3}.get(name,1)
    for i in range(count):
        u,v,size = x,y-6,radius
        if count==2:
            u,v,size = x+(i-.5)*radius*.91,y-radius*.27,int(radius*.57)
        elif count>2:
            u,v,size = x+radius*.55*cos(i*2.4),y-6+radius*.52*sin(i*2.4),radius//2
        d.circle(s,base,(u,v),size+3)
        d.circle(s,c,(u,v-2),size)
        d.circle(s,(255,222,207),(u-size*.32,v-size*.45),max(2,size//4))
    if name=="HEART":
        d.lines(s,INK,False,[(x-28,y),(x-10,y),(x-3,y-16),(x+4,y+12),(x+10,y),(x+26,y)],4)
    elif name in ("ADRENAL","STOMACH","ROOT"):
        d.ellipse(s,INK,(x-radius*.55,y-11,radius*1.1,14))
        for i in (-1,0,1):
            d.polygon(s,ICE,[(x+7*i-3,y-11),(x+7*i+3,y-11),(x+7*i,y-2)])
    if getattr(e,"portrait",False):return
    top = y-e.r-(29 if name=="HEART" else 19)
    bar(s,x,top,e.r*2+22,e.hp/e.mhp,color)
    renderer.fonts.text(s,name,8,color,(x,top-10),"mc")


def box(s,x,y,c):
    d.rect(s,INK,(x-14,y-10,28,21))
    d.rect(s,c,(x-11,y-7,22,15))
    d.rect(s,INK,(x-3,y-7,6,15))
    d.line(s,ICE,(x-10,y-6),(x+9,y-6),2)

import field_art

def operation(r,s,o,cx,cy,t):
    if o.kind=="dishes":
        import satlock_art
        satlock_art.draw(r,s,o,cx,cy,t)
        return
    if o.kind=="temple" and not o.remaining():
        import tomb_art
        tomb_art.entrance(r,s,o,cx,cy,t)
        return
    if o.kind=="reactor":
        import meltdown_art
        meltdown_art.draw(r,s,o,cx,cy,t)
        return
    if o.kind=="scientists":
        import research_art
        research_art.draw(r,s,o,cx,cy,t)
        return
    if o.kind=="train":
        import train_art
        train_art.console(r,s,o,cx,cy,t)
        return
    if o.kind=="titan":
        import titan_art
        titan_art.draw(r,s,o,cx,cy,t)
        return
    if o.kind=="portal":
        import nightgate_art
        nightgate_art.planet(r,s,o,cx,cy,t)
        return
    if o.kind=="drill":
        import rig_art
        rig_art.draw(r,s,o,cx,cy,t)
        return
    if o.kind=="artillery":
        import cannon_art
        cannon_art.draw(r,s,o,cx,cy,t)
        return
    if o.kind=="rover":
        import rover_art
        rover_art.draw(r,s,o,cx,cy,t)
        return
    if o.kind=="pipeline":
        import flow_art
        flow_art.draw(r,s,o,cx,cy,t)
        return
    k = o.kind
    if o.done:
        return
    x,y = o.x-cx,o.y-cy
    c = MISSIONS[k][2]
    def label(text,u=x,v=y,color=c):
        r.fonts.text(s,text,8,color,(u,v-32),"mc")
    if k in ("specimen","eggs"):
        if k=="eggs" and o.phase!="hatched":
            label("HATCH IN %ds"%math.ceil(o.timer))
        return
    if k in ("drill","rover"):
        if k=="rover":
            if o.path:
                a,b=o.path[-1]
                field_art.plate(s,a-cx,b-cy,84,61,STEEL)
                label("GARAGE",a-cx,b-cy)
                if o.index<len(o.path):
                    a,b=o.path[min(len(o.path)-1,o.index+2)]
                    d.line(s,c,(x,y),(a-cx,b-cy),2)

            for j in (-16,0,16):
                d.circle(s,INK,(x+j,y+9),9)
                d.circle(s,STEEL,(x+j,y+9),5)
            d.rect(s,INK,(x-16,y-18,30,18))
            d.rect(s,ICE,(x-12,y-15,23,9))
            d.rect(s,c,(x-23,y-5,46,12))
        else:
            d.polygon(s,INK,[(x-26,y+15),(x,y-30),(x+26,y+15)],6)
            for i in range(5):
                v = y-16+i*7
                d.line(s,c,(x-8,v),(x+8,v+int(4*sin(16*t)) if o.active else v),5)
        label(("STAY NEAR" if k=="rover" and not any(math.dist((p.x,p.y),(o.x,o.y))<150 for p in o.g.alive_players())
               else "%d%%"%(100*o.index/len(o.path)) if k=="rover" else "%ds"%math.ceil(28-o.elapsed)) if o.active else k.upper(),x,y-10)
        bar(s,x,y-32,54,o.hp/100,OK)
        return
    if k=="recorder":
        if not o.carrier:
            d.polygon(s,INK,[(x-62,y-17),(x-35,y-31),(x+44,y+18),(x-57,y+13)])
            d.polygon(s,STEEL,[(x-55,y-15),(x-35,y-25),(x+27,y+11),(x-50,y+9)])
            for i in range(3):
                d.circle(s,c,(x-42+i*7,y-15-abs(10*sin(t*4+i))),6)
            box(s,x,y,c)
            label("BLACK BOX")
        return
    if k=="artillery":
        a = sin(2.4*o.elapsed)*.48
        ready = not o.remaining()
        tint = OK if ready and o.aimed() else RED
        d.circle(s,tint,(x,y-180),28,3)
        d.circle(s,tint,(x,y-180),10)
        tip = x+42*sin(a),y-42*cos(a)
        if ready:
            d.line(s,tint,(x,y),(x+180*math.tan(a),y-180),2)
        d.circle(s,INK,(x,y),22)
        d.line(s,STEEL,(x,y),tip,15)
        d.circle(s,tint,tip,6)
        label("FIRE" if ready else "LOAD",x,y+61,tint if ready else c)
        if ready:
            d.line(s,INK,(x-43,y-51),(x+43,y-51),8)
            d.line(s,OK,(x-13,y-51),(x+13,y-51),5)
            d.circle(s,ICE,(x+40*sin(o.elapsed*2.4),y-51),4)
    elif k=="bridge":
        field_art.gorge(s,x,y,1-o.timer/o.duration if o.phase=="finale" else 0)
        label("CROSSING",x-145,y)
        bar(s,x-145,y+21,52,o.progress[3],c)

    elif k=="temple":
        for i in range(4):
            d.rect(s,(142,92,59),(x-42+8*i,y+13-9*i,84-16*i,8))
        if not o.remaining():
            d.polygon(s,c,[(x,y-45),(x+12,y-29),(x,y-14),(x-12,y-29)])
    elif k=="roots":
        for i in o.remaining():
            a,b = o.sites[i]
            if not o.parts[i].dead:
                d.line(s,(90,166,48),(x,y),(a-cx,b-cy),8)
        d.circle(s,c,(x,y),38)
        d.ellipse(s,INK,(x-33,y-17,66,34))
        for i in range(-2,3):
            d.polygon(s,ICE,[(x+10*i-4,y-13),(x+10*i+4,y-13),(x+10*i,y+sin(t*5)*5)])
        return
    elif k=="dishes":
        d.line(s,STEEL,(x,y),(x,y-28),6)
        d.circle(s,ICE,(x,y-28),7)
        label("RECEIVER",x,y-11)
    for i,(a,b) in enumerate(o.sites):
        u,v = a-cx,b-cy
        fixed = i in o.fixed
        col = OK if fixed else c
        if k in ("bridge","artillery","scientists","temple") and fixed:
            continue
        if k=="scientists":
            s.blit(r.captive_sprite(),(u-11,v-13))
            if i==1 and o.guides[i] and o is o.g.secrets.target and t%4.5<.32:
                s.fill((220,105,255),(u-7,v-9,13,3))
            label("CREW" if not o.guides[i] else "+",u,v)
            continue
        if k=="bridge":
            for j in (-6,0,6):
                d.rect(s,c,(u-20,v+j,40,4))
        elif k in ("breach","vents"):
            d.ellipse(s,INK,(u-24,v-14,48,28))
            d.ellipse(s,col,(u-24,v-14,48,28),4)
            if fixed:
                d.line(s,STEEL,(u-16,v),(u+16,v),10)
            elif k=="vents":
                d.circle(s,RED,(u,v),53,2 if o.wave<1 else 1)
                d.circle(s,GOLD,(u,v-8*sin(t*7)),7)
        elif k=="dishes":
            angle = o.angles[i]*pi/2
            d.circle(s,INK,(u,v),20)
            d.circle(s,col,(u,v),17,3)
            d.line(s,col,(u,v),(u+28*cos(angle),v+28*sin(angle)),6)
            d.circle(s,ICE,(u+28*cos(angle),v+28*sin(angle)),5)
        elif k=="pumps":
            d.circle(s,INK,(u,v),18)
            d.circle(s,col,(u,v),14,4)
            for j in range(4):
                angle = j*pi/2+(t*4 if fixed else 0)
                d.line(s,col,(u,v),(u+14*cos(angle),v+14*sin(angle)),3)
        elif k=="district":
            for j in range(3):
                d.rect(s,INK,(u-22+j*15,v-18+j*5,14,34-j*5))
                for m in range(3):
                    d.rect(s,c if fixed else STEEL,(u-18+j*15,v-14+j*5+m*7,6,4))
        elif k=="heaters":
            s.blit(r.captive_sprite(),(u+9,v-13))
            if not fixed:
                d.rect(s,ICE,(u+7,v-16,26,32),3)
            box(s,u,v,GOLD if fixed else c)
        else:
            box(s,u,v,col)
        if not fixed:
            title = str(i+1) if k=="reactor" else {"artillery":"SHELL","bridge":"BEAM","temple":"DIG"}.get(k,MISSIONS[k][0])
            label(title,u,v)
            if o.progress[i]:
                bar(s,u,v+20,38,o.progress[i],c)
        elif k=="charges":
            label("%ds"%math.ceil(o.timer) if o.phase=="fuse" else "ARMED",u,v,RED)

