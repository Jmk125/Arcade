"""Short in-engine cinematics. Effects are driven by the encounter clock only."""
from copy import copy
from math import sin, cos, pi
import pygame as pg
from beasts import INK, CYAN, FIRE, GOLD, LIME, WHITE, STEEL, RED

d=pg.draw
PINK=(255,92,161)
PURPLE=(162,97,245)
_layer=None


def clamp(u):
    return min(1,max(0,u))


def spray(s,x,y,u,color,n=32,speed=230,gravity=240):
    for i in range(n):
        a=i*2.4
        r=speed*u*(.45+.55*(i*71%23)/22)
        px=x+r*cos(a)
        py=y+r*sin(a)+gravity*(u*u-.62*u)
        w=int((1-u)*(6+i%9))
        if w>0:
            d.polygon(s,WHITE if i%6==0 else color,[(px-w,py),(px,py-w*.6),(px+w,py),(px,py+w*.6)])


def ring(s,x,y,r,c):
    if r>1:d.circle(s,c,(int(x),int(y)),int(r),max(1,int(6-r/80)))


def draw(s,g,cx,cy,t):
    global _layer
    b=g.boss
    k=g.boss_kind
    death=b.dead
    u=clamp((g.st_t/2.65 if g.state=="clear" else 0) if death else b.st/1.6)
    if death and u>=1:return
    if _layer is None or _layer.get_size()!=s.get_size():
        _layer=pg.Surface(s.get_size(),pg.SRCALPHA)
    raw=_layer
    raw.fill((0,0,0,0))
    floor=b.floor-cy
    if k=="worm":
        b=copy(b)
        b.cols=[[b.ax0+x,.86 if death else .05+1.85*u,"up"] for x in (395,703)]
    if k=="scorpion":
        b=copy(b)
        b.hidden=False
    b.draw(raw,cx,cy,t)
    box=raw.get_bounding_rect()
    if not box.w:return
    x,y=box.center
    im=raw.subsurface(box)
    def pose(dx=0,dy=0,w=1,h=1,angle=0):
        img=im
        if w!=1 or h!=1:
            img=pg.transform.scale(im,(max(1,int(box.w*w)),max(1,int(box.h*h))))
        if angle:img=pg.transform.rotate(img,angle)
        s.blit(img,img.get_rect(center=(x+dx,y+dy)))
    def bands(step,offset):
        for j in range(0,box.h,step):
            dx,dy=offset(j//step)
            s.blit(im,(box.x+dx,box.y+j+dy),(0,j,box.w,step))
    def split(v,dy=0):
        for side in (-1,1):
            a=0 if side<0 else box.w//2
            s.blit(im,(box.x+a+side*v,box.y+dy),(a,0,box.w-a if a else box.w//2,box.h))
    def shards(v,force):
        for j in range(0,box.h,26):
            for i in range(0,box.w,26):
                a=(j*3+i)*.73
                s.blit(im,(box.x+i+force*v*cos(a),box.y+j+v*(force*sin(a)+950*v-135)),(i,j,26,26))
    if not death:
        v=(1-u)**2
        if k=="excavator":
            pose(480*v,7*sin(t*55)*v)
            spray(s,910,floor-90,u,GOLD,53,321)
        elif k=="eater":
            ring(s,x,y,491*v,CYAN)
            pose(w=u,h=u,angle=360*v)
        elif k=="sleeper":
            pose(dy=v*480)
            spray(s,x,floor,u,PURPLE,74,494)
        elif k=="curator":
            bands(9,lambda i:(v*520*cos(i),v*320*sin(i)))
            ring(s,x,y,490*v,GOLD)
        elif k=="hollow":
            pose(dy=box.h*v/2,h=1-v)
            for side in (-1,1):
                a=x+side*38
                d.ellipse(s,LIME,(a-15,y-88,31,max(1,round(25*sin(pi*u)))))
            spray(s,x,floor,u,LIME,42,284)
        elif k=="huntsman":
            drop=-(1-u)*365+abs(sin(3*pi*u))*65*(1-u)
            d.line(s,WHITE,(x,0),(x,y+drop),3)
            pose(dy=drop)
        elif k=="stalker":
            if u>.6 or int(u*16)%3==0:
                pose(-275*v,-197*sin(pi*u))
            for i in range(44):
                a=x-275*v+160*sin(i*7)
                h=y-197*sin(pi*u)+64*cos(i*7)
                d.line(s,CYAN,(a,h),(a+3,h-11),2)
        elif k=="roc":
            pose(570*v,158*sin(2*pi*u)*v,1-.94*v,1-.94*v,28*v)
            for j in range(3):ring(s,x,y,356*v+j*39,CYAN)
        elif k=="skybreaker":
            pose(dx=-1000*v,dy=-80*sin(pi*u))
            spray(s,box.right-1000*v,y,u,GOLD,34,193)
        elif k=="architect":
            pose(w=u,h=u,angle=360*v)
            for i in range(6):
                a=i*pi/3+t
                ring(s,x+520*v*cos(a),y+330*v*sin(a),36*(1-u),PURPLE)
        elif k=="mandible":
            pose(450*v,-85*abs(sin(u*pi*2))*v)
            spray(s,x+450*v+68,floor,u,GOLD,22,108)
        elif k=="spore":
            for i in range(24):
                a=i*2.4+t*2
                d.circle(s,LIME,(x+395*v*cos(a),y+248*v*sin(a)),int(10*v))
            pose(w=u,h=u)
        elif k=="worm":
            pose()
            for a in (395,703):spray(s,a,floor,u,LIME,25,173)
        elif k=="moth":
            pose(260*v*sin(7*u),-410*v,.2+.8*abs(cos(3*pi*u)),1)
            spray(s,x,y,u,CYAN,48,330,80)
        elif k=="colossus":
            drop=clamp(u*1.55)
            pose(dy=-570*(1-drop**3))
            if drop==1:
                spray(s,x,floor,(u-.645)/.355,FIRE,48,306)
        elif k=="tank":
            pose(612*v,4*sin(t*49)*v)
            for i in range(3):ring(s,x+612*v+100+i*41,floor-14,29*v,STEEL)
        elif k=="wall":
            bands(44,lambda i:(0,(-1)**i*620*v))
            if u<.92:d.line(s,RED,(box.left,box.top+box.h*u),(box.right,box.top+box.h*u),5)
        elif k=="scorpion":
            pose(dy=box.h*v)
            for i in range(42):
                d.circle(s,GOLD,(x+sin(i*8)*180*(1-v),floor-abs(sin(t*9+i))*62*v),int(16*(1-u)))
        elif k=="leviathan":
            bands(12,lambda i:(sin(11*u+i*.4)*72*v,530*v))
            spray(s,x,floor,u,CYAN,56,365)
        elif k=="overmind":
            for i in range(6):
                a=i*pi/3+t
                d.line(s,PURPLE,(x,y),(x+920*cos(a),y+920*sin(a)),max(1,int(9*v)))
            pose(w=u,h=u,angle=180*v)
        elif k=="orchid":
            pose(dy=box.h*v/2,h=1-v)
            for i in range(12):
                a=i*pi/6
                d.ellipse(s,PINK,(x+u*135*cos(a),y+u*135*sin(a),int(36*v),int(66*v)))
        elif k=="echo":
            for i in range(3):ring(s,x,y,((u*2+i/3)%1)*370,CYAN)
            pose(dy=-260*v,w=max(.08,1-abs(sin(pi*u))*1.25))
        elif k=="cryo":
            beat=abs(sin(3*pi*u))
            pose(beat**8*12)
            for side in (-1,1):
                d.lines(s,WHITE,False,[(x,y),(x+side*61*u,y-40*u),(x+side*42*u,y+31*u),(x+side*112*u,y+95*u)],4)
            spray(s,x,y,beat,CYAN,15,118)
        elif k=="furnace":
            pose(dy=385*v)
            for i in range(18):
                a=i*.35
                d.circle(s,FIRE,(x+180*cos(a),floor-318*sin(pi*u)*(1+.75*sin(a))/2),int(14*(1-u)))
        elif k=="empress":
            pose(dy=-490*v)
            for i in (-1,1):
                d.line(s,LIME,(x+i*45,y-490*v),(x+i*(65+265*u),floor),max(1,int(10*v)))
        elif k=="assimilator":
            bands(37,lambda i:((-1)**i*v*(384+39*i),0))
            ring(s,x,y,300*v,RED)
        elif k=="scarab":
            pose(dy=204*v)
            for i in range(46):
                a=x+sin(i*73)*box.w/2
                d.line(s,GOLD,(a,y+204*v),(a,y+204*v+v*230*abs(cos(i))),max(1,int(7*v)))
            spray(s,x,y,clamp((u-.55)*2.23),GOLD)
        elif k=="horror":
            if u>.48:pose(w=(u-.48)/.52,h=(u-.48)/.52)
            for side in (-1,1):
                h=max(1,int(52*sin(pi*u)))
                a=x+side*160
                d.ellipse(s,INK,(a-102,y-h,204,2*h))
                d.circle(s,CYAN,(a,y),int(.78*h))
                d.circle(s,INK,(a,y),int(.4*h))
        elif k=="mimic":
            bands(5,lambda i:(sin(t*47+i)*456*v,0))
            for p in g.alive_players():
                d.line(s,PINK,(p.x-cx,p.cy-cy),(x,y),max(1,int(6*v)))
        elif k=="dread":
            d.ellipse(s,INK,(x-330+920*v,floor-15,660,25))
            pose(-1200*v,-80*v)
        return

    # The second impact lands at 1.12 seconds, just before the final break.
    v=clamp((u-.42)/.58)
    if k=="excavator":
        shards(u,195)
        spray(s,x,y,u,FIRE,70,407)
    elif k=="eater":
        pose(w=(1-u)**3,h=(1-u)**3,angle=620*u)
        for i in range(12):
            d.line(s,CYAN,(x,y),(x+920*v*cos(i*pi/6),y+920*v*sin(i*pi/6)),max(1,int(8*(1-u))))
    elif k=="sleeper":
        bands(28,lambda i:(54*sin(i)*u,740*u*u))
        spray(s,x,y,u,PURPLE,82,430)
    elif k=="curator":
        split(614*v,-270*v)
        for j in range(5):ring(s,x,y,816*u-j*108,GOLD)
    elif k=="hollow":
        split(420*u*u,600*u*u)
        if u<.86:
            a=x+172*sin(u*7)
            h=y-265*sin(pi*u)
            for i in range(7):
                d.line(s,LIME,(a,h),(a+52*sin(i*5+t),h+61*cos(i*5+t)),5)
            d.circle(s,RED,(a,h),26)
        spray(s,x,y,u,LIME,47,341)
    elif k=="huntsman":
        if not v:d.line(s,WHITE,(x,0),(x,y),3)
        pose(dy=860*v*v,w=1-.6*min(1,u*3),angle=-135*v)
        spray(s,x,y,u,WHITE,31,162)
    elif k=="stalker":
        if v or int(t*15)%2:pose(dx=-320*u,dy=630*u*u,angle=264*u)
        for i in range(3):spray(s,x-91*i,y+i*92,clamp(2*u-.38*i),LIME,27,258)
    elif k=="roc":
        pose(dx=223*sin(10*u),dy=698*u*u,w=1-u*.75,h=1-u*.75,angle=-740*u)
        if u<.42:
            d.lines(s,CYAN,False,[(x+223*sin(10*u)+j,y+23*sin(t*83+j)) for j in range(-200,201,20)],5)
        spray(s,x,y,u,FIRE,55,407)
    elif k=="skybreaker":
        bands(24,lambda i:(v*67*sin(i),780*v*v+v*i*36))
        for j in range(7):
            spray(s,x+48*sin(j),box.bottom-36*j,clamp(2*u-j*.16),FIRE,22,172)
    elif k=="architect":
        pose(w=(1-u)**3,h=(1-u)**3,angle=520*u)
        for i in range(70):
            a=i+t*4
            r=(1-v)*(80+7*i)
            d.circle(s,PURPLE,(x+r*cos(a),y+r*sin(a)),6)
        if v:ring(s,x,y,970*v,WHITE)
    elif k=="mandible":
        pose(-235*u,780*u*u-442*u,angle=-490*u)
        spray(s,x,y,u,GOLD)
    elif k=="spore":
        if not v:pose(w=1+u,h=1+u)
        else:
            spray(s,x,y,v,LIME,82,463,25)
            for i in range(8):ring(s,x+cos(i)*314*v,y+sin(i)*204*v,49*(1-v),LIME)
    elif k=="worm":
        bands(23,lambda i:(78*u*sin(23*u+i),890*u*u-i*9*u))
        for a in (395,703):spray(s,a,floor,u,LIME,38,365)
    elif k=="moth":
        split(310*u,740*u*u-197*u)
        spray(s,x,y,u,CYAN,66,346,300)
    elif k=="colossus":
        pose(dy=u*box.h/2,h=1-u)
        for i in range(7):
            d.line(s,FIRE,(x-190+i*63,floor),(x-190+i*63,floor-abs(sin(pi*u))*260*abs(cos(i))),9)
    elif k=="tank":
        bands(32,lambda i:((i-2)*u*148,980*u*u-149*(5-i)*u))
        spray(s,x,y,u,FIRE,58,329)
    elif k=="wall":
        bands(42,lambda i:(0,1100*clamp(u-.02*i)**2))
        for i in range(9):
            spray(s,x,box.y+i*42,clamp(2*u-.11*i),CYAN,12,160)
    elif k=="scorpion":
        pose(65*sin(u*17),510*u*u,angle=85*u)
        for i in range(5):ring(s,x+65*sin(u*17),floor,240*u-i*41,GOLD)
    elif k=="leviathan":
        bands(9,lambda i:(u*96*cos(i*.32+u*19),u*u*612))
        for i in range(40):ring(s,x+248*cos(i*57),floor-u*(510+i*11),5+i%13,CYAN)
    elif k=="overmind":
        pose(w=(1-u)**3,h=1-u,angle=u*352)
        for i in range(3):ring(s,x,y,clamp(1-u*1.65+i*.12)*564,PURPLE)
        if v:ring(s,x,y,930*v,WHITE)
    elif k=="orchid":
        pose(dy=box.h*u*.5,h=1-u,w=1-u*u)
        spray(s,x,box.top+70,u,PINK,80,515,600)
    elif k=="echo":
        pose(dy=790*u*u,w=1-u,angle=920*u)
        for i in range(4):ring(s,x,y,760*u-125*i,CYAN)
    elif k=="cryo":
        shards(v,214)
        spray(s,x,y,u,CYAN,76,390)
    elif k=="furnace":
        bands(17,lambda i:(95*sin(u*17+i*.35)*u,515*u))
        for i in range(9):spray(s,x+30*i-120,floor,clamp(2*u-i*.12),WHITE,21,179,-480)
    elif k=="empress":
        pose(dy=740*u*u,angle=172*u)
        for i in range(6):spray(s,x+cos(i)*119,y+sin(i)*76,u,LIME,16,290)
    elif k=="assimilator":
        bands(8,lambda i:((1 if i%2 else -1)*1190*u*u,0))
        d.lines(s,CYAN,False,[(x+sin(i+t*46)*90*(1-u),i*32) for i in range(18)],3)
    elif k=="scarab":
        shards(u,80)
        for i in range(6):
            a=i*pi/3+u
            d.line(s,GOLD,(x,y),(x+900*u*cos(a),y+900*u*sin(a)),max(1,int(15*(1-u))))
    elif k=="horror":
        pose(w=1-u,h=(1-u)**3)
        for i in range(48):
            a=2.4*i+t
            r=(1-u)*(138+i*8)
            d.circle(s,INK,(x+r*cos(a),y+r*sin(a)),int(22*(1-u)))
    elif k=="mimic":
        bands(3,lambda i:(sin(i*85+t*24)*856*u,-890*u*u))
        spray(s,x,y,u,PINK,52,315,-520)
    elif k=="dread":
        split(390*v,398*v*v)
        for i in range(9):
            spray(s,x+(-1)**i*i*32,y,clamp(2*u-i*.115),FIRE,29,229)
        ring(s,x,y,808*v,CYAN)
