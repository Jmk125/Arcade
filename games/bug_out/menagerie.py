"""Boss arena puppets in local two-pixel units."""
from math import sin,cos,pi
import pygame as pg
import art
from beasts import Rig,INK,BONE,WHITE,FIRE,GOLD,CYAN,RED,LIME,STEEL
from encounter import lane,jewel
from defs import WEAPONS
d=pg.draw
PINK=(235,65,137)
VIOLET=(130,73,184)
TEAL=(29,152,154)
GREEN=(49,143,82)


def flower(s,x,y,t,scale,open_):
    a=Rig(90,90,45,45)
    for j in range(8):
        ang=j*pi/4+.16*sin(t*3)
        def pt(r,z=0):return 45+r*cos(ang+z),45+r*sin(ang+z)
        a.plate(PINK,pt(12,-.52),pt(36,-.26),pt(43),pt(28,.51),pt(14,.4))
        a.plate((255,161,95),pt(12,-.26),pt(33),pt(18,.26))
    a.joint((114,22,74),45,45,25)
    if open_:
        a.eye(CYAN,45,45,15)
    for j in range(10):
        ang=j*pi/5
        a.plate(BONE,pt(23,-.17),pt(16 if open_ else 5),pt(23,.17))
    img=pg.transform.scale(a.s,(scale,scale))
    s.blit(img,img.get_rect(center=(x,y)))


def orchid(s,b,cx,cy,t):
    x,y=b.x-cx,b.y-cy
    for z in b.zones():
        u,v=z[0]+z[2]/2-cx,z[1]+z[3]/2-cy
        pts=[(x+(u-x)*j/12,b.floor-cy-19+10*sin(j+t*3)) for j in range(13)]
        d.lines(s,INK,False,pts,17)
        d.lines(s,GREEN,False,pts,11)
        if z[4]!="heart":flower(s,u,v,t,82,False)
    d.line(s,INK,(x,b.floor-cy),(x,y),35)
    d.line(s,GREEN,(x,b.floor-cy),(x,y),29)
    for j in range(6):
        v=y+(b.floor-cy-y)*(.4+.09*j)
        side=(-1)**j
        tip=(x+side*(65+7*sin(t*3+j)),v-30)
        pts=[(x,v),(x+side*34,v-34),tip,(x+side*45,v-5)]
        d.polygon(s,GREEN,pts)
        d.polygon(s,INK,pts,3)
        d.line(s,LIME,(x,v),tip,2)
    flower(s,x,y,t,174,not b.standing("bud"))
    if b.bite:
        u,left=b.bite
        if left>0:lane(s,u-cx,b.floor-cy,44,left/1.15)
        else:flower(s,u-cx,b.floor-cy-55,t,114,False)


def echo(s,b,cx,cy,t):
    if b.light<=0 and not b.dead and b.state!="intro":
        s.blit(veil((6,4,26),169),(0,0))
    a=Rig(152,112,76,56)
    for sign in (-1,1):
        def p(x,y):return 76+sign*x,56+y
        flap=round(17*sin(t*10))
        a.plate(VIOLET,p(9,-9),p(43,-39+flap),p(72,-16+flap),p(68,26+flap),p(48,9+flap),p(35,26),p(24,16),p(10,29))
        for i in (24,44,67):
            a.limb((52,39,105),[p(9,-7),p(43,-39+flap),p(i,17+flap)],3)
        a.plate((61,38,94),p(3,-10),p(18,-41),p(24,-14),p(15,8))
    a.joint((75,43,117),76,56,20)
    for j in (-1,1):
        a.eye(CYAN,76+8*j,52,6)
        a.plate(BONE,p(4*j,65-56),p(12*j,6),p(8*j,20))
    a.show(s,b.x-cx,b.y-cy,hit=b.flash())
    for u,v in [(x+25,y+33) for x,y,w,h,k in b.zones() if k.startswith("gem")]+[tuple(z) for z in b.falling]:
        x,y=u-cx,v-cy
        d.polygon(s,CYAN,[(x-20,y-32),(x+20,y-32),(x,y+30)])
        d.polygon(s,(67,90,197),[(x,y-32),(x+18,y-32),(x,y+25)])
    for i in range(3):
        r=int((t*90+i*39)%117)+20
        d.arc(s,CYAN,(b.x-cx-r,b.y-cy-r,r*2,r*2),3.6,5.8,2)


def cryo(s,b,cx,cy,t):
    a=Rig(122,145,61,144)
    for sign in (-1,1):
        x=61+sign*19
        a.limb(STEEL,[(x,86),(x+sign*9,109),(x+sign*14,136),(x+sign*26,139)],12)
        for j in range(3):
            u=x+10*sign*j
            a.plate(CYAN,(x,75),(u,15+j*7),(u+12,54),(x,90))
    for j in range(3):
        a.joint((67,106,162),61,93-21*j,24+j*4)
    for sign in (-1,1):
        x=61+sign*14
        a.eye(RED,x,45,8)
        a.plate(WHITE,(x-8,65),(x+7,63),(x+sign*14,96))
        a.limb((83,158,192),[(x,70),(x+24*sign,82),(x+28*sign,111)],15)
    a.show(s,b.x-cx,b.floor-cy,b.face,b.flash())
    for x,y,w,h,k in b.zones():
        if k=="body":continue
        x,y=x-cx,y-cy
        pts=[(x+7,y),(x+w-9,y),(x+w,y+51),(x+w-23,y+75),(x,y+72)]
        d.polygon(s,(94,180,233),pts)
        d.polygon(s,WHITE,pts,4)
        d.polygon(s,CYAN,[pts[0],(x+87,y+34),pts[-1]])
        d.lines(s,(40,87,161),False,[(x+76,y),(x+65,y+36),(x+108,y+42),(x+83,y+71)],4)
    if b.ice or b.state=="breath":
        d.line(s,CYAN,(0,b.floor-cy),(960,b.floor-cy),8)
    if b.state=="breath" and not b.dead:
        for i in range(54):
            d.circle(s,WHITE,((i*57-t*384)%960,b.floor-cy-32+24*cos(i+t*7)),4)


def furnace(s,b,cx,cy,t):
    a=Rig(74,64,37,32)
    col=STEEL if b.exposed else (192,49,28)
    for i,(x,y) in reversed(list(enumerate(b.spine))):
        if y>b.floor:continue
        u,v=x-cx,y-cy
        d.polygon(s,INK,[(u-22,v),(u-32,v-46),(u+14,v-11)])
        d.polygon(s,FIRE,[(u-17,v),(u-28,v-39),(u+7,v-11)])
        jewel(s,u,v,26,col)
        d.arc(s,INK,(u-21,v-20,42,36),3.45,6.05,6)
        if i%3==1:jewel(s,x-cx,y-cy,14,CYAN if b.exposed else GOLD)
    for sign in (-1,1):
        x=37+sign*16
        a.plate(BONE,(x-10,24),(x+sign*18,0),(x+8,30))
    a.joint(col,37,32,27)
    for j in range(3):
        a.plate((98,27,50),(20+j*3,10+j*4),(37,2+j*4),(54-j*3,10+j*4),(37,21+j*3))
    a.plate(INK,(15,37),(37,41),(59,37),(46,54),(28,54))
    for j in range(5):
        u=27+5*j
        a.plate(BONE,(u,39),(u+4,39),(u+2,46))
    for x in (24,50):
        a.eye(GOLD,x,26,8)
        sign=1 if x>37 else -1
        a.plate(col,(37,25),(x+17*sign,11),(x+12*sign,21))
        a.plate(WHITE,(x-5,39),(x+5,38),(x,60))
    a.show(s,b.x-cx,b.y-cy,hit=b.flash())
    if not b.dead and b.state!="intro":
        for u in b.tanks:
            x=u-cx
            d.rect(s,INK,(x-20,b.floor-cy-69,40,69))
            d.rect(s,CYAN,(x-16,b.floor-cy-61,32,52))
            d.rect(s,WHITE,(x-10,b.floor-cy-55,6,36))
        v=b.floor-cy-b.lava
        d.rect(s,(167,36,33),(0,v,960,b.lava))
        d.lines(s,FIRE,False,[(u,v+4*sin(t*6+u*.04)) for u in range(0,976,12)],9)
        if b.state=="bite":lane(s,b.bite-cx,b.floor-cy,52,1-b.st/1.6)


def empress(s,b,cx,cy,t):
    x,y=b.x-cx,b.y-cy
    for i,(u,v) in enumerate(b.tubes()):
        if b.parts[f"tube{i}"]<=0:continue
        u,v=u-cx,v-cy
        pts=[(x+(u-x)*j/20,y+(v-y)*(j/20)**2) for j in range(21)]
        d.lines(s,INK,False,pts,20)
        d.lines(s,(125,36,89),False,pts,13)
        jewel(s,*pts[19-int(t*13)%19],6,LIME)
        for j in range(5):jewel(s,u,v+40-j*20,17,LIME)
    for v in b.eggs.values():
        jewel(s,v[0]-cx,v[1]-cy,17,(RED,LIME,GOLD)[v[3]])
    a=Rig(136,110,68,55)
    for sign in (-1,1):
        for i in range(3):
            x0=68+sign*(36+i*10)
            a.limb(PINK,[(68,50),(x0,27+i*9),(x0+sign*6,76+6*sin(i+t*5))],5)
    for j in range(5):
        a.joint((178,43,101),68,92-j*12,14+j*4)
        d.line(a.s,GOLD,(57,93-j*12),(79,93-j*12),3)
    for i in (-1,0,1):
        u=68+i*19
        a.plate(GOLD,(u-11,34),(u,2+abs(i)*9),(u+10,34))
    a.joint((71,20,62),68,41,20)
    for i in (-1,1):
        def pt(u,v):return 68+i*u,v
        for j in range(4):
            v=61+j*10
            a.plate((139,34,74),pt(1,v),pt(29-j*4,v-8),pt(24-j*4,v+6),pt(1,v+12))
            a.joint(GOLD,*pt(16-2*j,v+2),3)
        a.plate(PINK,pt(0,39),pt(25,19),pt(19,32))
        a.eye(LIME,*pt(8,39),6)
        a.plate(BONE,pt(12,45),pt(21,59),pt(6,66),pt(11,58),pt(5,51))
        a.limb(GOLD,[pt(9,26),pt(25,8),pt(43,5)],2)
        a.joint(LIME,*pt(43,5),3)
    a.show(s,x,y,hit=b.flash())


def assimilator(s,b,cx,cy,t):
    x,y=b.x-cx,b.y-cy
    a=Rig(200,136,100,78)
    for sign in (-1,1):
        for i in range(3):
            u=100+sign*(44+i*18)
            a.limb(STEEL,[(100,71),(u,60+6*i),(u+sign*5,127-8*sin(t*6+i))],7)
    a.joint(STEEL,100,78,41)
    for j in range(6):
        a.joint((175,49,94),89+int(17*cos(j)),78+int(23*sin(j)),13)
    for i in range(12):
        ang=i*pi/6+t*.35
        def pt(r,q):return 100+r*cos(ang+q),78+r*sin(ang+q)
        a.plate(STEEL,pt(26,0),pt(39,-.22),pt(45,0),pt(39,.22))
        a.joint(CYAN,*pt(37,0),3)
    a.eye(RED,101,75,19)
    a.show(s,x,y,hit=b.flash())
    for i,(u,v) in enumerate(b.mounts()):
        tag=f"arm{i}"
        if b.parts[tag]>0:
            side=1 if i else -1
            pts=[(x+side*73,y),(u-cx+side*24,y-83),(u-cx,v-cy)]
            d.lines(s,INK,False,pts,18)
            d.lines(s,STEEL,False,pts,10)
            jewel(s,*pts[1],12,RED)
        elif tag in b.arms:u,v,_=b.arms[tag]
        else:continue
        weapon=b.players[i if b.players[i].alive else 0].weapon
        jewel(s,u-cx,v-cy,30,WEAPONS[weapon]["cap"])
        s.blit(art.capsule(weapon,t),(u-cx-17,v-cy-13))

def scarab(s,b,cx,cy,t):
    a=Rig(140,126,70,63)
    for sign in (-1,1):
        for j in range(3):
            a.limb(GOLD,[(70,61),(70+sign*48,38+j*20),(70+sign*61,21+j*39)],4)
        x=70+sign*26
        a.plate((190,114,32),(70,11),(x,18),(x+sign*24,68),(70,113))
    a.joint(TEAL,70,63,38)
    a.eye(CYAN,70,63,23)
    if not b.exposed:
        for j in range(6):
            theta=j*pi/3+b.angle
            def pt(r,q):return 70+r*cos(theta+q),63+r*sin(theta+q)
            a.plate(GOLD,pt(4,0),pt(39,-.48),pt(49,0),pt(39,.48))
            a.plate((171,82,35),pt(7,0),pt(38,-.46),pt(42,-.26))
            a.plate(BONE,pt(15,.09),pt(39,.43),pt(43,.26))
            a.joint(TEAL,*pt(34,0),6)
            a.joint(CYAN,*pt(34,0),3)
    a.show(s,b.x-cx,b.y-cy,hit=b.flash())
    if not b.dead and b.state!="intro":
        for i,u in enumerate(b.switches):
            x=u-cx
            d.rect(s,INK,(x-28,b.floor-cy-70,56,70))
            jewel(s,x,b.floor-cy-36,21,CYAN if b.turn&(1<<i) else GOLD)
        if b.pillars:
            for col in (8,18):
                x=b.ax0+32*col-cx
                for j in range(4):
                    d.rect(s,(164,104,48),(x+9,b.floor-cy-93+j*23,110,21))
                    d.rect(s,GOLD,(x+9,b.floor-cy-93+j*23,110,4))


def horror(s,b,cx,cy,t):
    x,y=b.x-cx,b.y-cy
    if b.standing("arm"):
        for side in (-1,1):
            u=x+side*166
            d.ellipse(s,INK,(u-95,y-40,190,80))
            jewel(s,u+22*sin(t),y,30,(60,186,190))
        for i,ox,oy,u,v in b.limbs():
            for j in range(14):
                f=j/13
                px=ox+(u-ox)*f+sin(f*pi)*26*sin(t*3+j*.27)
                py=oy+(v-oy)*f
                d.circle(s,INK,(px-cx,py-cy),34-j)
                d.circle(s,(54,82,146),(px-cx,py-cy),30-j)
                if j%2==0:d.circle(s,TEAL,(px-cx,py-cy),12)
            jewel(s,u-cx,v-cy,32,LIME)
    else:
        a=Rig(150,130,75,65)
        a.joint(VIOLET,75,65,56)
        a.joint(INK,75,72,40)
        for j in range(14):
            q=j*pi/7+t*.5
            def pt(r,z):return 75+r*cos(q+z),72+r*sin(q+z)
            a.plate(BONE,pt(40,-.16),pt(28 if b.pull else 16,0),pt(40,.16))
        for u in (51,99):a.eye(LIME,u,32,13)
        a.show(s,x,y,hit=b.flash())
        if b.pull:
            for i in range(38):
                r=360-(i*57+t*255)%312
                d.circle(s,CYAN,(x+r*cos(i),y+r*.35*sin(i)),3)
    if b.ink and not b.dead:
        for j in range(8):
            d.circle(s,(8,10,36),(int(480+350*sin(t+j)),int(220+j*21)),int(43*min(1,b.ink*3)))
        for i,ox,oy,u,v in b.limbs():
            d.circle(s,LIME,(u-cx,v-cy),33,3)


def mimic(s,b,cx,cy,t):
    if not b.dead and b.state!="intro":
        for u in b.pools:
            d.ellipse(s,LIME,(u-cx-35,b.floor-cy-12,70,16))
            for j in range(6):
                d.circle(s,LIME,(u-cx+cos(j)*28,b.floor-cy-((j*19+t*50)%34)),3)
    if b.exposed or not b.clones:
        x,y=b.x-cx,b.y-cy
        for i in range(11):
            jewel(s,x+47*cos(i*2+t),y+38*sin(i*2+t),21,VIOLET)
        jewel(s,x,y,31,CYAN)
    else:
        for i,(x,y,suit,firing) in b.clones.items():
            face=1 if b.players[i].x>x else -1
            image=art.up(art.hero(i,int(t*9)%4,(face,0),face,"run",suit=suit))
            image.fill((255,97,214,255),special_flags=pg.BLEND_RGBA_MULT)
            s.blit(image,image.get_rect(midbottom=(x-cx,y-cy)))
            for j in range(4):
                d.line(s,PINK,(x-cx-17+j*10,y-cy-60),(x-cx-26+j*14,y-cy-82+7*sin(j+t*5)),4)
            jewel(s,x-cx+face*6,y-cy-57,7,RED)


def hull(s,x,y,t,hit=False):
    a=Rig(320,100,160,50)
    for side in (-1,1):
        def pt(u,v):return 160+side*u,v
        a.plate((56,68,105),pt(0,16),pt(69,27),pt(142,21),pt(159,54),pt(112,73),pt(0,71))
        for i in range(5):
            u=28+i*22
            a.plate(STEEL,pt(u,33),pt(u+18,30),pt(u+26,55),pt(u,64))
            d.line(a.s,GOLD,pt(u+4,38),pt(u+16,36),3)
            for j in range(3):d.line(a.s,INK,pt(u+4,46+j*4),pt(u+16,44+j*4),2)
    a.plate(STEEL,(118,39),(141,6),(178,6),(201,39),(187,65),(129,65))
    a.plate(TEAL,(132,33),(145,16),(175,16),(187,33))
    for i in range(5):
        u=145+i*7
        d.line(a.s,CYAN,(u,19),(u-4,30),3)
    for side in (-1,1):
        for i in range(3):
            x=160+side*(21+i*4)
            a.plate(INK,(x,39),(x+side*3,39),(x,52),(x-side*3,52))
        for i in range(12):
            x=160+side*(43+i*8)
            d.rect(a.s,RED if (i+int(t*8))%4==0 else GOLD,(x,65,5,2))
    a.eye(RED,160,48,14)
    a.show(s,x,y,hit=hit)


def dreadnought(s,b,cx,cy,t):
    x,y=b.x-cx,b.y-cy
    hull(s,x,y,t,b.flash())
    for k,u,v in b.mounts():
        u,v=u-cx,v-cy
        if k.startswith("engine"):
            d.polygon(s,CYAN,[(u-16,v),(u+16,v),(u,v+56+7*sin(t*22))])
        jewel(s,u,v,29,CYAN if k.startswith("engine") else GOLD if k=="missile" else RED)
        if k.startswith("gun"):d.line(s,STEEL,(u,v),(u,v+43),11)
    for u,left in b.bombs:lane(s,u-cx,b.floor-cy,24,left)
    if b.state=="idle":
        for platform in b.deck:
            if platform.collapse!=None:
                d.line(s,RED,(platform.x-cx,platform.y-cy),(platform.x+platform.w-cx,platform.y-cy),5)
        d.line(s,FIRE,(12,b.floor-cy-54),(12,b.floor-cy),12)
    if b.state=="wreck":
        jewel(s,x,y-68,39,CYAN if int(t*7)%2 else GOLD)
    if b.state=="crash":
        for j in range(12):
            d.circle(s,FIRE,(x+225*sin(j*6.7),y-((t*212+j*54)%120)),13)


from functools import lru_cache


@lru_cache(None)
def veil(color,alpha):
    s=pg.Surface((960,540))
    s.fill(color)
    s.set_alpha(alpha)
    return s


def hollow(s,b,cx,cy,t):
    x,y=b.x-cx,b.y-cy
    bark=(110,65,52)
    a=Rig(245,240,122,137)
    for side in (-1,1):
        def pt(u,v):return 122+side*u,v
        for i in range(4):
            a.limb(bark,[pt(9,87),pt(31+i*10,54),pt(51+i*16,23+i*7)],10)
            for j in range(6):
                a.joint((22,85+9*j,68),*pt(36+i*17+12*sin(j),23+i*6+9*cos(j)),14)
        step=side*11*sin(t*6) if b.walk else 0
        a.limb(bark,[pt(15,155),pt(39+step,187),pt(42+step,219),pt(67+step,223)],22)
        a.limb(bark,[pt(21,116),pt(81,109+8*sin(t)),pt(91,157+12*cos(t*3))],23)
        for j in range(3):
            a.plate(BONE,pt(81+j*9,152+12*cos(t*3)),pt(89+j*9,157+12*cos(t*3)),pt(80+j*8,182+12*cos(t*3)))
    for j in range(7):
        u=74+j*14
        a.plate(bark,(u,65),(u+15,54+j%2*17),(u+19,165),(u-4,197-j%3*8))
        d.line(a.s,INK,(u+8,122),(u+5,174),2)
    for side in (-1,1):
        a.eye(LIME,122+side*19,93,11)
        a.plate(GREEN,(122,90),(122+side*48,68),(122+side*26,89))
    a.joint((61,24,44),122,137,28)
    if b.standing("growth"):
        for i in range(5):
            a.plate(bark,(98+i*10,114),(109+i*10,113),(104+i*10,165))
    else:a.eye(RED,122,137,20+int(3*sin(t*9)))
    a.show(s,x,y,hit=b.flash())
    for k,u,v in b.growths():
        for j in range(7):jewel(s,u-cx+22*cos(j),v-cy+22*sin(j),10,VIOLET)
        jewel(s,u-cx,v-cy,23,LIME)
    for u,_,left in b.targets:
        if left>0:lane(s,u-cx,b.floor-cy,50,left)
        elif b.cycle%2:
            for j in range(5):
                v=u-cx-45+j*19
                d.polygon(s,GREEN,[(v,b.floor-cy),(v+16,b.floor-cy),(v+9,b.floor-cy-103+j*6)])
        else:
            d.line(s,INK,(x,y),(u-cx,b.floor-cy-23),53)
            d.line(s,bark,(x,y),(u-cx,b.floor-cy-23),43)
            jewel(s,u-cx,b.floor-cy-34,44,bark)


def huntsman(s,b,cx,cy,t):
    x,y=b.x-cx,b.y-cy
    if not b.dead:d.line(s,BONE,(x,0),(x,y),3)
    for k,u,v in b.legs():
        u,v=u-cx,v-cy
        pts=[(x,y),((x+u)/2,y-68+(v-y)*.67),(u,v),(u+(u-x)*.23,v+62)]
        for w,c in ((21,INK),(14,(82,52,86)),(5,PINK)):d.lines(s,c,False,pts,w)
        jewel(s,u,v,16,GOLD)
        for j in range(7):
            a=j/7
            px=x+(pts[1][0]-x)*a
            py=y+(pts[1][1]-y)*a
            d.line(s,INK,(px,py),(px+7,py-19),3)
    a=Rig(110,110,55,55)
    a.joint((98,50,99),55,41,34)
    for i in range(3):
        a.plate(RED,(30,21+i*8),(55,31+i*8),(80,21+i*8),(55,41+i*8))
    a.joint((50,28,64),55,67,25)
    for side in (-1,1):
        for j in range(3):a.eye(GOLD,55+side*(7+6*j),66-j*5,7-j)
        a.plate(BONE,(55+side*18,77),(55+side*10,99),(55+side*6,81))
    if b.frac()<.4:
        for j in range(8):
            a.limb(LIME,[(55,44),(55+22*cos(j),44+22*sin(j)),(55+33*cos(j+t),44+33*sin(j+t))],4)
        a.eye(LIME,55,44,16)
    a.show(s,x,y,hit=b.flash())
    for u,v,_ in b.sacs.values():
        d.line(s,WHITE,(u-cx,0),(u-cx,v-cy),2)
        jewel(s,u-cx,v-cy,23,BONE)
        for j in range(3):jewel(s,u-cx-9+j*9,v-cy,6,RED)
    for u,v,left in b.targets:
        lane(s,u-cx,b.floor-cy,53,max(0,left))
        d.line(s,WHITE,(x,y),(u-cx,v-cy-max(0,left)*110),3)
    for p in b.players:
        if b.web.get(p.i,0)>b.t:
            for j in range(9):
                d.line(s,WHITE,(p.x-cx,p.cy-cy),(p.x-cx+43*cos(j*2.1),p.cy-cy+37*sin(j*2.1)),2)


def stalker(s,b,cx,cy,t):
    x,y=b.x-cx,b.y-cy
    rage=b.frac()<.35
    flash=b.t%4.3<.22 and not b.dead and b.state!="intro"
    if flash:s.blit(veil((185,231,255),68),(0,0))
    hidden=not (rage or flash or b.t<b.flash_until or b.dead or b.state=="intro")
    a=Rig(184,104,92,52)
    c=RED if rage else GREEN
    a.limb(c,[(79,55),(43,65),(16,47),(21,21),(36,19),(39,34)],9)
    for i in (62,108):
        a.limb(c,[(i,51),(i-15,79),(i+12,89)],12)
        for j in range(3):a.plate(BONE,(i+6,85),(i+12,92),(i+22,81+j*5))
    a.joint(c,85,52,30)
    for j in range(7):
        u=54+j*9
        a.plate(GOLD if rage else TEAL,(u,32),(u-6,11+j%2*6),(u+13,28),(u+8,58))
    a.plate(c,(97,52),(119,21),(157,35),(166,53),(145,68),(111,66))
    a.eye(GOLD,128,39,11)
    for i in range(6):
        u=118+i*7
        a.plate(BONE,(u,54),(u+7,53),(u+4,62))
    if x>480:a.s=pg.transform.flip(a.s,True,False)
    if hidden:a.s.set_alpha(64)
    img=pg.transform.scale(a.s,(int(368*b.depth),int(208*b.depth)))
    rect=img.get_rect(center=(x,y))
    s.blit(img,rect)
    if hidden:
        for i in range(39):
            u=int((i*71+t*53)%img.get_width())
            for v in range(0,img.get_height(),4):
                if img.get_at((u,v)).a:
                    h=int((t*64+i*19)%10)
                    d.line(s,CYAN,(rect.x+u,rect.y+v),(rect.x+u+2,rect.y+v-13),2)
                    d.lines(s,WHITE,False,[(rect.x+u-h,rect.y+v-h),(rect.x+u,rect.y+v),(rect.x+u+h,rect.y+v-h)],2)
                    break
    for u,v,left in b.targets:
        if left>0:d.circle(s,PINK,(u-cx,v-cy),46,3)
        else:d.line(s,PINK,(x+(100 if x<480 else -100),y+12),(u-cx,v-cy),11)
    if not b.dead:
        for p in b.players:
            if b.force(p):
                d.line(s,PINK,(x+(100 if x<480 else -100),y+12),(p.x-cx,p.cy-cy),11)


def roc(s,b,cx,cy,t):
    a=Rig(280,155,140,80)
    c=FIRE if b.frac()<.38 else CYAN
    for side in (-1,1):
        def pt(u,v):return 140+side*u,v
        flap=31*sin(t*6)
        for i in range(11):
            u=132-9*i
            v=44+flap+i*5
            a.plate(c,pt(15,74),pt(u,v-15),pt(u+5,v+12),pt(39,98))
            if b.frac()<.38:
                a.plate(GOLD,pt(u-8,v),pt(u+4,v-22-6*cos(t*17+i)),pt(u+3,v+8))
            a.plate((62,68,146),pt(13,70),pt(u-9,v-8),pt(u-13,v+4),pt(27,96))
        for i in range(6):
            u=24+i*12
            v=59+flap*i/6
            a.plate(VIOLET,pt(u,v-11),pt(u+22,v-16),pt(u+18,v+9),pt(u+6,v+17))
            a.joint(GOLD, *pt(u+9,v-3),3)
        a.limb(GOLD,[pt(8,88),pt(22,112),pt(32,119),pt(28,131)],6)
    a.joint(VIOLET,140,77,32)
    for side in (-1,1):
        a.plate(c,(140,70),(140+side*44,33),(140+side*28,67))
        a.eye(GOLD,140+side*12,69,9)
    a.plate(GOLD,(126,76),(151,76),(140,105))
    a.joint(c,140,104,7)
    a.show(s,b.x-cx,b.y-cy,hit=b.flash())
    if b.dead:return
    if b.hot:
        col,when=b.hot
        if b.t<when+1:
            x=b.ax0+col*32-cx
            d.line(s,GOLD if b.t<when else CYAN,(x,b.floor-cy-97),(x+160,b.floor-cy-97),7)
    for x,y,left in b.targets:
        lane(s,x-cx,b.floor-cy,32,max(0,left))
        if left>0:
            u=x-cx
            v=b.floor-cy-left*460
            d.polygon(s,GOLD,[(u-18,v-52),(u+12,v-38),(u,v)])
    for x,left in b.rods:
        x-=cx
        d.polygon(s,CYAN,[(x,b.floor-cy),(x-20,b.floor-cy-86),(x+14,b.floor-cy-63)])
        lane(s,x,b.floor-cy,32,max(0,left)/1.75)
        if left<0:
            d.lines(s,WHITE,False,[(x+13*sin(j+t*97),j) for j in range(0,485,22)],9)


def skybreaker(s,b,cx,cy,t):
    x,y=b.x-cx,b.y-cy
    for deck in b.decks:
        u,v=deck.x+52-cx,deck.y-cy
        c=STEEL
        if deck.i in b.charge:c=RED if b.charge[deck.i]-b.t<.52 else GOLD
        a=Rig(60,64,30,0)
        for i in (9,47):a.limb(STEEL,[(i,26),(i-6,44),(i+6,58)],5)
        a.plate(c,(2,1),(57,1),(54,33),(31,45),(6,35))
        for i in range(3):d.line(a.s,INK,(7,8+i*5),(53,8+i*5),2)
        a.joint(c,30,23,15)
        a.joint(INK,30,23,11)
        a.joint(CYAN if c==STEEL else FIRE,30,23,7)
        for i in (9,49):
            a.joint(GOLD,i,27,4)
        d.line(a.s,CYAN if c==STEEL else c,(3,1),(55,1),3)
        a.show(s,u,v)
    if b.decks:
        for deck in b.decks:
            if deck.i in b.charge:
                d.lines(s,WHITE,False,[(deck.x-cx+5*j,deck.y-cy-8+sin(j+t*79)*8) for j in range(21)],3)
    if not b.decks:
        for j in range(10,0,-1):
            jewel(s,x+sin(t*5+j*.42)*j*11,y+j*15,25-j,STEEL)
    a=Rig(94,96,47,47)
    for side in (-1,1):
        a.limb(GOLD,[(47,40),(47+side*32,21),(47+side*37,3)],4)
        a.plate(STEEL,(47,13),(47+side*38,31),(47+side*26,73),(47,78))
        a.eye(RED,47+side*15,39,11)
        a.plate(BONE,(47+side*28,56),(47+side*11,85),(47+side*8,61))
    a.joint(CYAN,47,52,8)
    a.show(s,x,y,hit=b.flash())


def architect(s,b,cx,cy,t):
    x,y=b.x-cx,b.y-cy
    if not b.dead and b.state!="intro":
        u=b.field-cx
        for i in range(38):
            v=(i*71-t*152)%478
            d.line(s,CYAN,(u+83*sin(i*13),v),(u+83*sin(i*13),v+8),2)
        if b.frac()<.4:
            for i in range(72):
                r=160-i*2
                d.circle(s,PINK,(x+r*cos(i+t*5),b.floor-cy+r*.44*sin(i+t*5)),5)
    a=Rig(116,120,58,60)
    for i in range(8):
        theta=i*pi/4+t
        def pt(r,q):return 58+r*cos(theta+q),60+r*sin(theta+q)
        a.plate(VIOLET,pt(16,-.4),pt(49,-.31),pt(56,0),pt(18,.32))
        a.joint(GOLD,*pt(42,0),4)
    a.eye(CYAN,58,60,23)
    a.show(s,x,y,hit=b.flash())
    for _,u,v in b.rocks():
        u,v=u-cx,v-cy
        d.polygon(s,INK,[(u-39,v),(u-24,v-35),(u+23,v-35),(u+39,v+9),(u,v+38)])
        jewel(s,u,v,30,STEEL)
        d.polygon(s,GOLD,[(u,v-19),(u+10,v),(u,v+18),(u-10,v)])
    for u,v,left in b.targets:
        d.circle(s,GOLD,(u-cx,v-cy),51,3)
        if left>0:
            r=left/1.18
            jewel(s,x*r+(u-cx)*(1-r),y*r+(v-cy)*(1-r),31,VIOLET)


def excavator(s,b,cx,cy,t):
    x,y=b.x-cx,b.y-cy
    a=Rig(235,119,117,65)
    for side in (-1,1):
        if b.parts[str(side*b.face)]>0:
            u=117+31*side
            for j in range(6):
                v=u-23+j*9
                a.joint(STEEL,v,90,13)
                a.joint(GOLD,v,90,5)
            for j in range(7):
                v=int(u-30+j*9+t*52%9)
                a.s.fill(INK,(v,101,7,5))
    a.plate((194,88,37),(57,63),(76,24),(138,24),(169,52),(178,79),(59,79))
    for j in range(5):
        u=71+j*19
        a.plate(GOLD,(u,53),(u+17,53),(u+9,75),(u-8,75))
    a.plate(STEEL,(85,39),(92,9),(137,9),(152,40))
    for j in range(4):a.s.fill(INK,(97+10*j,15,7,15))
    a.eye(RED,117,54,19)
    for j in range(7):
        u=163+j*10
        h=29-j*4
        a.plate(STEEL,(u,57-h),(u+14,64-h),(u+14,65+h),(u,68+h))
        d.line(a.s,WHITE,(u,64+h*sin(j+t*29)),(u+9,64+h*sin(j+1+t*29)),2)
    a.show(s,x,y,b.face,b.flash())
    if b.state in ("tunnel","return","bore"):
        for j in range(18):
            d.circle(s,FIRE,(x+145*b.face+42*sin(j*9+t*22),y+29+44*cos(t*7+j)),3)


def eater(s,b,cx,cy,t):
    a=Rig(164,137,82,68)
    for i in range(11):
        q=2*pi*i/11+t*.55
        pts=[(82+(28+8*j)*cos(q+.44*sin(t*5+j)),68+(21+7*j)*sin(q+.44*sin(t*5+j))) for j in range(6)]
        a.limb(VIOLET,pts,5)
        a.joint(CYAN,*pts[-1],3)
    a.joint((67,40,120),82,68,38)
    a.joint(INK,82,68,31)
    for i in range(18):
        q=pi*i/9-t
        def pt(r,z):return 82+r*cos(q+z),68+r*sin(q+z)
        a.plate(BONE,pt(29,-.16),pt(16+3*sin(t*5),0),pt(29,.16))
    a.eye(GOLD if b.lit else CYAN,82,68,12)
    if not b.lit and not b.dead:a.s.set_alpha(147)
    a.show(s,b.x-cx,b.y-cy,hit=b.flash())


def sleeper(s,b,cx,cy,t):
    a=Rig(296,171,148,78)
    for side in (-1,1):
        for i in range(6):
            u=148+side*(49+12*i)
            a.limb((79,61,96),[(148,89),(u,42+i*11),(u+side*25,108+i*4+14*sin(i+t))],13)
            a.plate(BONE,(u-12,65),(u+side*17,10+14*i),(u+11,62))
    a.joint((85,63,106),148,78,61)
    a.eye(PINK,148,78,39)
    for sign in (-1,1):
        v=77 if b.standing("") else 45+5*sin(t*4)
        a.plate(STEEL,(89,78),(115,78-sign*49),(165,78-sign*62),(208,78),(148,78+sign*(v-78)))
    a.show(s,b.x-cx,b.y-cy,hit=b.flash())
    for _,u,v in b.seals():
        x,y=u-cx,v-cy
        d.polygon(s,INK,[(x-43,y+49),(x-32,y-38),(x,y-66),(x+33,y-37),(x+43,y+49)])
        jewel(s,x,y,29,GOLD)
        d.line(s,INK,(x,y-17),(x,y+17),8)
    for x,y,left in b.targets:lane(s,x-cx,b.floor-cy,44,max(0,left))
    for x,v in b.waves:
        for j in range(5):
            u=x-cx-j*v*.04
            d.polygon(s,FIRE,[(u-9,b.floor-cy),(u,b.floor-cy-45+7*j),(u+9,b.floor-cy)])


def curator(s,b,cx,cy,t):
    a=Rig(162,184,81,92)
    for i in range(12):
        q=pi*i/6+t*.46
        def pt(r,z=0):return 81+r*cos(q+z),92+r*sin(q+z)
        a.plate(TEAL,pt(56,-.2),pt(79),pt(56,.2))
        a.joint(GOLD,*pt(65),3)
    for sign in (-1,1):
        a.plate(STEEL,(81,12),(81+sign*37,54),(81+sign*24,127),(81,171))
        for i in range(3):
            a.limb(GOLD,[(81,114),(81+sign*(33+i*6),121),(81+sign*(50+i*7),162-i*8)],3)
    a.eye(CYAN,81,87,26)
    a.show(s,b.x-cx,b.y-cy,hit=b.flash())
    for _,x,y in b.keys():
        jewel(s,x-cx,y-cy,34,GOLD)
        d.polygon(s,INK,[(x-cx,y-cy-23),(x-cx-14,y-cy+12),(x-cx+14,y-cy+12)])
    for x,y,left in b.ghosts:
        d.circle(s,RED,(x-cx,y-cy),int(38*left),3)
        for i in range(8):d.line(s,PINK,(x-cx,y-cy),(x-cx+65*cos(i*pi/4),y-cy+65*sin(i*pi/4)),2)


ART={fn.__name__:fn for fn in (excavator,eater,sleeper,curator,hollow,huntsman,stalker,roc,skybreaker,architect,orchid,echo,cryo,furnace,empress,assimilator,scarab,horror,mimic,dreadnought)}


def draw(s,b,cx,cy,t):
    ART[type(b).__name__.lower()](s,b,cx,cy,t)
    for i,(_,count) in b.trapped.items():
        p=b.players[i]
        x,y=p.x-cx,p.cy-cy
        if b.title=="HOLLOW KING":
            s.blit(art.up(art.hero(i,0,(1,0),1,"stand",suit=p.suit)),(x-26,y-37))
            for side in (-1,1):
                d.lines(s,GREEN,False,[(x+side*27,y+34),(x-side*19,y+5),(x+side*15,y-19)],9)
        elif b.title=="CRYOTITAN":
            d.polygon(s,CYAN,[(x-22,y+23),(x-21,y-28),(x+4,y-35),(x+22,y-19),(x+23,y+22)],5)
            s.blit(art.hero(i,0,(1,0),1,"stand",suit=p.suit),(x-26,y-20))
        else:
            vine=[(b.x-cx,b.y-cy),((b.x-cx+x)/2,b.floor-cy-15),(x,y)]
            d.lines(s,INK,False,vine,17)
            d.lines(s,GREEN,False,vine,11)
            flower(s,x,y,t,84,False)
        for k in range(5):
            s.fill(GOLD if k<count else INK,(x-24+10*k,y-47,8,6))


