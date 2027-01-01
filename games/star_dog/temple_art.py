"""Torchlit masonry built in rail coordinates, swept along circular bends."""
import math
from functools import lru_cache
import pygame as pg
import view
from temple import ENTRY,HALL,MAZE,FORKS,ROOMS,HOLD,door,pose,clamp
from math import sin,cos,pi

GOLD=(245,163,69)
FIRE=(255,234,140)
BLUE=(104,255,240)
INK=(19,13,31)
BRASS=(158,80,45)
STONE=(117,77,76)
NIGHT=(24,17,39)

@lru_cache(80)
def halo(r):
    image=pg.Surface((2*r,2*r))
    for j in range(9,0,-1):
        n=(10-j)**2
        pg.draw.circle(image,(n,n//3,n//12),(r,r),r*j//9)
    return image


def bend(p,z):
    # Integrate the tangent along each quarter circle. Return centre and yaw
    # in the ship's current reference frame, including the incoming straight.
    x=b=a=0
    cursor=p.z
    for start,side in (p.turns if z>=p.z else reversed(p.turns)):
        if start>=max(p.z,z) or start+300<=min(p.z,z):continue
        u=max(start,min(start+300,p.z))
        v=max(start,min(start+300,z))
        x+=(u-cursor)*sin(a)
        b+=(u-cursor)*cos(a)
        r=side*600/pi
        end=a+(v-u)/r
        x+=r*(cos(a)-cos(end))
        b+=r*(sin(end)-sin(a))
        a,cursor=end,v
    return x+(z-cursor)*sin(a),b+(z-cursor)*cos(a),a


def descent(z):
    return sum(56*clamp((z-f-1110)/535) for f in FORKS)


def width(z):
    return 86+74*max(clamp((min(z-HALL,MAZE-z)+220)/260),clamp((ENTRY-z)/200))

def scene(app,p):
    s,c,w=app.screen,app.cam,app.world
    m=w.mission
    z=w.z
    if m.quake:c.x+=sin(w.time*64)*m.quake*1.4
    outside=z<ENTRY-15 or z>m.end-420
    if not outside:s.fill(NIGHT)
    elif z>m.end-420 and z<m.end:s.fill(view.mix((255,242,173),(179,136,99),(z-m.end+420)/420))

    if z>m.end+100:return
    @lru_cache(None)
    def axis(at):
        x,b,a=bend(p,at)
        return x-c.x,b+w.z-c.z,cos(a),sin(a)
    base=descent(z)
    @lru_cache(None)
    def drop(at):return base-descent(at)
    def pt(x,y,at):
        u,d,ca,sa=axis(at)
        return u+x*ca,y-c.y+drop(at),d-x*sa
    def poly(col,*points):
        verts=[pt(*q) for q in points]
        far=verts[0][2]
        if far>250:col=view.mix(col,NIGHT,(far-250)/380)
        view.submit(c.faces,verts,col,300,135,True)
    def face(x,y,t,a,b,col):
        poly(col,(x-a,y-b,t),(x+a,y-b,t),(x+a,y+b,t),(x-a,y+b,t))
    def block(x,y,t,a,b,d,col):
        face(x,y,t-d,a,b,col)
        h=a if x<c.x else -a
        poly(view.mix(col,INK,.48),(x+h,y-b,t-d),(x+h,y+b,t-d),(x+h,y+b,t+d),(x+h,y-b,t+d))
        h=b if y<c.y else -b
        poly(view.mix(col,GOLD,.17),(x-a,y+h,t-d),(x+a,y+h,t-d),(x+a,y+h,t+d),(x-a,y+h,t+d))
    def line(x,y,u,v,t,r,col):
        q=r/(math.hypot(u-x,v-y) or 1)
        a,b=(v-y)*q,(x-u)*q
        poly(col,(x+a,y+b,t),(x-a,y-b,t),(u-a,v-b,t),(u+a,v+b,t))
    def disk(x,y,t,r,col,n=10):
        poly(col,*[(x+r*cos(i*2*pi/n),y+r*sin(i*2*pi/n),t) for i in range(n)])
    def seal(x,y,t,i,r):
        disk(x,y,t,r*1.25,BRASS)
        disk(x,y,t-.12,r*1.13,INK)
        t-=.3
        if i==0:
            disk(x,y,t,r*.51,BLUE)
            for j in range(8):
                a=j*pi/4
                line(x+r*.65*cos(a),y+r*.65*sin(a),x+r*cos(a),y+r*sin(a),t,r*.09,BLUE)
        if i==1:
            disk(x,y,t,r*.82,BLUE)
            disk(x+r*.33,y+r*.22,t-.1,r*.72,INK)
        if i==2:
            for j in range(5):
                a=j*2*pi/5
                poly(BLUE,(x+r*sin(a),y+r*cos(a),t),(x+r*.46*cos(a),y-r*.46*sin(a),t),(x-r*.46*cos(a),y+r*.46*sin(a),t))
        if i==3:
            face(x,y,t,r*.64,r*.21,BLUE)
            for d in (-1,1):
                for e in (-1,1):disk(x+d*r*.64,y+e*r*.2,t,r*.25,BLUE)
        if i==4:
            poly(BLUE,(x-r,y,t),(x,y+r*.65,t),(x+r,y,t),(x,y-r*.65,t))
            disk(x,y,t-.1,r*.34,INK)
        if i==5:
            disk(x,y-r*.28,t,r*.43,BLUE)
            for j in (-1.5,-.5,.5,1.5):disk(x+j*r*.43,y+r*(.64-.23*abs(j)),t,r*.19,BLUE)
    def torch(x,y,t,k=1,blue=False):
        u,v,d=pt(x,y+3*k,t)
        if d>22:
            a,b=int(240+300*u/d),int(135-300*v/d)
            r=min(76,int(k*3700/d))
            if -r<a<480+r and -r<b<270+r:
                def glow():
                    s.blit(halo(r),(a-r,b-r),special_flags=pg.BLEND_RGB_ADD)
                view.effect(c,d+.2,glow)
        f=sin(w.time*14+t)*.19+1
        face(x,y-4*k,t,k,4*k,BRASS)
        for j,col in enumerate(((29,64,255),BLUE,(240,255,255)) if blue else ((198,57,32),(255,133,31),FIRE)):
            a=(3.6-j)*k
            poly(col,(x-a,y,t-j*.15),(x,y-2*k,t-j*.15),(x+a,y,t-j*.15),(x+(f-1)*12*k,y+a*3*f,t-j*.15))
        for j in range(2):
            h=(w.time*13+t+j*6)%13
            face(x+sin(h+t)*k,y+h*k,t-.5,.35*k,.65*k,GOLD)
    def column(x,t,h=100,r=8,lean=0):
        for j in range(8):
            a=j*pi/4
            b=a+pi/4
            col=((153,105,86),(105,64,65),(66,44,58),(49,34,52))[j%4]
            poly(col,(x+r*cos(a),0,t+r*sin(a)),(x+r*cos(b),0,t+r*sin(b)),
                 (x+lean+r*.82*cos(b),h,t+r*.82*sin(b)),(x+lean+r*.82*cos(a),h,t+r*.82*sin(a)))
        for y,k,col in ((3,1.36,STONE),(8,1.12,BRASS),(h-7,1,GOLD),(h-3,1.34,STONE)):
            block(x+lean*y/h,y,t,k*r,2.1,k*r,col)
    def dog(x,y,t,r):
        block(x,y,t,1.18*r,r,.75*r,STONE)
        for d in (-1,1):
            poly(BRASS,(x+d*1.1*r,y+.75*r,t-r),(x+d*r,y+2*r,t-r),(x+d*.24*r,y+.78*r,t-r))
            line(x+d*.33*r,y+.15*r,x+d*.83*r,y+.35*r,t-r,.085*r,FIRE)
        block(x,y-.47*r,t-r,.59*r,.38*r,.36*r,(182,123,85))
        face(x,y-.29*r,t-1.4*r,.27*r,.16*r,INK)
    for t in range(int((z-80)//48)*48,int(z+520),48):
        if t<ENTRY:
            if t%192==0:
                for d in (-1,1):
                    column(d*86,t,65+t%80,12)
                    if t%576==0:dog(d*86,70+t%80,t,15)
                    if t%384==0:block(d*155,68,t,84,9,12,STONE)
            continue
        if t>m.end:break
        b=min(t+48,m.end)
        a,u=width(t),width(b)
        if p.passage is not None:
            a,u=[v+66*clamp((340-abs(at-m.gate-HOLD-120))/125) for at,v in ((t,a),(b,u))]
        pool=HALL+4400<t<HALL+6600 or p.passage==4
        light=HALL+8800<t<MAZE
        glow=(.55+.45*cos(pi*t/72))*(.93+.07*sin(w.time*9+t))
        if light:glow*=.18+1.65*max(0,cos(w.time*2))**6
        floor=view.mix((14,39,58) if pool else (36,25,46),(48,144,156) if pool else (106,58,54),glow)
        poly(floor,(-a,0,t),(a,0,t),(u,0,b),(-u,0,b))
        poly((33,23,39),(-a,116,t),(a,116,t),(u,116,b),(-u,116,b))
        for d in (-1,1):
            wall=view.mix((38,28,49),(163,69,42),glow)
            poly(wall,(d*a,0,t),(d*u,0,b),(d*u,116,b),(d*a,116,t))
            for h,k in ((6,3),(64,1),(70,4),(100,3)):
                poly(BRASS,(d*(a-.2),h,t),(d*(u-.2),h,b),(d*(u-.2),h+k,b),(d*(a-.2),h+k,t))
            for x in (24,54):
                poly((82,193,185) if pool else BRASS,(d*x,.15,t),(d*(x+1),.15,t),(d*(x+1),.15,b),(d*x,.15,b))
            if pool:
                for j in range(5):face(d*(18+10*j+5*sin(t+w.time+j)),.3,t+j*9,7,.32,BLUE)
            if t%144==0:
                column(d*(a-10),t,116,9)
                if a>120:column(d*83,t,115,10)
                if len(m.broken)<2 or sin(w.time*7+t+d)>-.25:torch(d*(min(a,100)-11),31,t-12,1.7)
                if m.broken:
                    for j in range(6):
                        line(d*(a-12+j%2*6),15+j*9,d*(a-12+(j+1)%2*6),24+j*9,t-16,1,INK)
                block(d*(min(a,100)-11),12,t-12,3,13,3,STONE)
            elif t%144==48:
                seal(d*(a-4),42,t,(t//48)%6,6)
        if any(1110<t-f<1645 for f in FORKS):
            block(0,1,t,a,1.7,5,BRASS)
        if t%144==0:block(0,112,t,a,5,9,STONE)
        if light and t%192==0:
            for j,i in enumerate(m.crystals):seal(34*(j-1),60,t,i,12)
            block(0,83,t+4,3,14,2,BRASS)
    if -65<ENTRY-z<570:
        opening=clamp(1-(ENTRY-z)/435)
        for d in (-1,1):
            block(d*(50+72*opening),47,ENTRY,50,47,5,STONE)
            block(d*(4+72*opening),45,ENTRY-6,3,45,1,GOLD)
            column(d*81,ENTRY-22,131,13)
            dog(d*81,48,ENTRY-46,19)
            torch(d*63,20,ENTRY-66,2)
        block(0,108,ENTRY,220,27,13,STONE)
        poly(BRASS,(-179,135,ENTRY),(179,135,ENTRY),(0,194,ENTRY))
        seal(0,107,ENTRY-15,5,19)
    for f in FORKS:
        if -56<f-z<520:
            block(0,44,f,5,44,7,STONE)
            block(0,94,f,90,23,9,STONE)
            for d in (-1,1):
                torch(d*7,40,f-9)
                for sign in (-1,1):line(d*25,32+sign*6,d*34,32,f-7,1.4,BLUE)
    t=m.gate
    if not m.escape and -55<t-z<540:
        for x in (-68,-22,22,68):block(x,40,t,3.5,40,4,STONE)
        for y,h in ((0,2),(30.5,3),(89,30)):block(0,y,t,75,h,4,STONE)
        for i in range(6):
            x,y=door(i)
            seal(x,y+13,t-6,i,5.6)
            if i in m.tried:torch(x-12,y+13,t-7,1.25,i in m.broken)
            if len(m.broken)>=2 and sin(w.time*8)>0:disk(x+12,y+13,t-6,2,(255,35,36))
    if p.passage is not None and abs(z-m.gate-HOLD)<540:
        at=m.gate+HOLD+158
        for j in range(13):
            a=(j-6)*pi/9
            x=119*sin(a)
            t=at+125*cos(a)
            column(x,t,112,9)
            torch(x*.88,21,t-9,1.6)
        for j in range(3):
            block(0,2+j*3,at+25,35-6*j,2,25-j*3,BRASS if j==1 else STONE)
    for g in m.nearby(p):
        t,kind,_,_=g
        x,y=pose(g,w)
        if kind=="rotor":
            a=w.time*1.6
            for d in (-1,1):
                line(0,30,d*80*cos(a),30+d*80*sin(a),t,4,BRASS)
                line(0,30,d*80*cos(a),30+d*80*sin(a),t-1,1,GOLD)
            disk(0,30,t-2,6,FIRE)
        elif kind=="laser":
            face(0,y,t,85,3,(235,19,74))
            face(0,y,t-1,85,1,FIRE)
        elif kind=="rise":column(x,t,max(1,y),10)
        elif kind=="water":
            for j in range(-5,6):
                face(x+j*4,50,t,2,50,(39,122+6*j,194))
                face(x+j*4,100-(w.time*85+j*39)%100,t-1,1,9,BLUE)
        elif kind=="jet":
            for j in range(15):
                disk((1 if x>0 else -1)*(77-6*j),y+sin(w.time*12+j)*2,t-j*.2,9,(245,71,20),7)
                disk((1 if x>0 else -1)*(77-6*j),y,t-4,5,GOLD,6)
        elif kind=="pillar":column(x,t,112,9)
        elif kind=="collapse":column(x,t,86,9,-x*clamp(1.3-(t-z)/240))
        elif kind=="beam":
            block(x,y,t,51,7,7,STONE)
            for j in range(-48,49,16):block(x+j,y,t,1,7.6,7.6,BRASS)
        elif kind=="pendulum":
            line(g[2],98,x,y,t,2,BRASS)
            disk(x,y,t-1,15,STONE)
            disk(x,y,t-2,12,INK)
            disk(x,y,t-3,9,GOLD,4)
        elif kind=="gate":
            if m.escape:y*=clamp(1+(t-z)/30)
            block(0,y+43,t,82,43,6,STONE)
            block(0,y,t,82,2,7,GOLD)
        elif kind=="spikes":
            for j in range(-4,5):
                u=x+j*9
                poly(GOLD,(u-4,0,t),(u+4,0,t),(u,y,t))
                poly(BRASS,(u-4,0,t),(u,0,t),(u,y,t))
        elif kind=="fall":
            disk(x,y,t,14,STONE,7)
            poly(BRASS,(x-11,y+6,t-1),(x+4,y+12,t-1),(x+8,y-5,t-1))
            face(x,2,t,12,1,(255,89,41))
    if not outside and not m.escape and HALL+4400<z<HALL+6600:
        for t in range(int(z//288)*288+144,int(z+480),288):
            for side in (-1,1):
                for j in range(8):
                    a,b=j*pi/16,(j+1)*pi/16
                    poly(STONE if j%2 else BRASS,(side*70*cos(a),22+64*sin(a),t),
                         (side*70*cos(b),22+64*sin(b),t),(side*81*cos(b),22+76*sin(b),t),
                         (side*81*cos(a),22+76*sin(a),t))
                block(side*76,11,t,6,11,7,STONE)
    def motes():
        for i in range(54 if m.escape else 21+14*len(m.broken)):
            x=(i*137+10*sin(i+w.time)-p.x*2)%480
            y=(i*61+w.time*(46 if m.escape else 9))%270
            s.fill((215,146,87),(x,y,2,2))
    if not outside:view.effect(c,34,motes)
    if m.escape and -120<m.end-z<350:
        for i in range(24):
            t=m.end-45+(i*67+w.time*49)%115
            x=(-1)**i*(40+(i*13)%50)
            y=100-(w.time*51+i*33)%112
            disk(x,y,t,4+i%9,STONE,6)
    for f in FORKS:
        if f in m.vaults and -70<f+1530-z<480:
            for side in (-1,1):
                for j in range(4):
                    block(side*(30+j*8),5+j*3,f+1530,4,5+j*3,14,GOLD)
                torch(side*27,22,f+1510,1.6)
            seal(0,55,f+1530,3,9)
    if m.silence and hasattr(m,"last_core"):
        x,y,t=m.last_core
        disk(x,y,t,6+10*m.silence,BLUE,6)
        disk(x,y,t-1,5+8*m.silence,FIRE,6)
    for q in w.things:
        if q.dead or not hasattr(q,"relic") or getattr(q,"passage",p.passage)!=p.passage:continue
        x,y,t=q.x,q.y,q.z
        if not -32<t-z<535:continue
        lit=FIRE if q.flash else GOLD
        if q.relic=="core":
            # A rotating double pyramid with a luminous waist and fracture seams.
            phase=w.time*1.6
            y+=1.6*sin(phase)
            for j in range(8):
                a=phase+j*pi/4
                b=a+pi/4
                l=(x+13*cos(a),y,t+13*sin(a))
                r=(x+13*cos(b),y,t+13*sin(b))
                tone=view.mix((46,59,185),BLUE,.5+.46*sin(3*a))
                poly(FIRE if q.flash else tone,l,r,(x,y+19,t))
                poly(view.mix(tone,INK,.32),l,r,(x,y-18,t))
            if m.shield(q.passage):
                for j in range(20):
                    a=j*pi/10+phase
                    b=a+.23
                    line(21*cos(a),y+21*sin(a),21*cos(b),y+21*sin(b),t-15,.55,GOLD)
            for j in range((10-q.hp)//2):
                line(-4+j*2,y+9-j*4,4-j,y+3-j*4,t-14,.8,FIRE)
        elif q.relic=="relay":
            line(x,y,0,25,t+3,.65+sin(w.time*9)*.24,GOLD)
            line(x,0 if y<30 else 100,x,y,t+5,3,BRASS)
            disk(x,y,t,11,BRASS,8)
            disk(x,y,t-1,9,lit,8)
            disk(x,y,t-2,7,INK,8)
            disk(x,y,t-3,5,FIRE if q.flash else GOLD,4)
        elif q.relic=="cache":
            block(x,y,t,14,9,8,BRASS)
            block(x,y,t-8,14,2,1,GOLD)
            seal(x,y,t-11,3,6)
        elif q.relic=="rubble":
            disk(x,y,t,10,STONE,7)
            line(x-4,y-6,x+5,y+6,t-1,.8,lit)
        elif q.relic=="fighter":
            for d in (-1,1):
                poly(BRASS,(x,y+3,t),(x+16*d,y+6,t),(x+7*d,y-4,t))
            disk(x,y,t-1,6,lit,6)
            disk(x,y,t-2,3,(255,48,65))
        elif q.relic=="sentry":
            line(x,y,80 if x>0 else -80,y,t,3,STONE)
            block(x,y,t,8,7,6,BRASS)
            disk(x,y,t-7,5,FIRE if q.flash else (253,58,37))
        elif q.relic=="guardian":
            block(x,y/2,t,10,y/2,9,STONE)
            dog(x,y,t,10)
            if q.flash:disk(x,y,t-15,5,FIRE)
        elif q.relic=="crack":
            block(x,y,t,17,30,6,STONE)
            for j in range(5):line((-1)**j*4,5+j*10,(-1)**(j+1)*4,15+j*10,t-7,1.2,FIRE if not q.flash else BLUE)


def status(app,p):
    w=app.world
    m=w.mission
    if m.section!=2 or m.escape or m.silence:return
    label="CRYSTALS  %d / 3"%len(m.broken)
    i=p.passage
    if i is not None:
        if m.holding:
            if i in m.broken:label="CLEARED / REGROUPING"
            elif i not in m.crystals:label="TREASURE / REGROUPING"
            elif m.shield(i):label="BREAK RELAYS  %d"%m.shield(i)
            else:label="DESTROY CRYSTAL"
        else:label=ROOMS[i]+"  %d/3"%len(m.broken)
    app.panel((160,60,160,14),175)
    app.text(label,16,BLUE,(240,67))
    if m.holding:
        for q in w.things:
            if getattr(q,"relic",None)=="core" and not q.dead and q.passage==i:
                app.screen.fill(INK,(199,76,82,5))
                app.screen.fill(GOLD if m.shield(i) else BLUE,(200,77,8*q.hp,3))
