'''Small, native-resolution pixel stages and their collectible cartridges.'''
from functools import lru_cache
import math
import pygame as pg
import arcade_ui as ui
import art
import bonus
import ride_art
from arcade_ui import label,panel,WHITE,GOLD,SKY,MINT,NAVY,RED

d=pg.draw
PINK=(255,90,172)
VIOLET=(143,91,225)
ACCENTS=(PINK,SKY,GOLD,PINK,MINT,(255,143,77),VIOLET,(42,234,194),GOLD,PINK)
FLOORS=((41,48,110),(112,113,158),(74,73,99),(192,111,58),(58,86,107),
        (117,68,103),(92,62,105),(36,147,185),(33,27,86),(60,30,115))


def rect(s,c,x,y,w,h):
    d.rect(s,c,(x,y,w,h))


def ball(s,x,y,r,c):
    for radius,col in [(r+1,NAVY),(r,art.shade(c,.57)),(r-2,c)]:
        d.circle(s,col,(int(x),int(y)),radius)
    rect(s,WHITE,x-r//2,y-r//2,3,2)


def pin(s,x,y):
    for dx,dy,w,h,c in [(-5,-9,11,12,NAVY),(-3,-16,7,10,NAVY),(-4,-8,9,10,WHITE),
                        (-2,-15,5,8,WHITE),(-3,-11,7,3,RED),(2,-6,2,7,(177,176,211))]:
        rect(s,c,x+dx,y+dy,w,h)


def star(s,x,y,c):
    for r,col in [(11,NAVY),(9,c)]:
        pts=[]
        for j in range(10):
            a=j*math.pi/5
            z=r if j%2==0 else r*.52
            pts.append((x+math.sin(a)*z,y-math.cos(a)*z))
        d.polygon(s,col,pts)
    rect(s,WHITE,x-2,y-3,3,2)


@lru_cache(16)
def backdrop(k):
    s=pg.Surface((480,270))
    if k in (1,6,9):
        s.fill((16,13,52) if k!=6 else (47,29,77))
        for i in range(132):
            rect(s,(162,145,231),(i*73)%480,(i*i*19)%269,1+i%2,1)
        if k!=9:
            ball(s,42,84,30,BLUE if k==1 else WHITE)
            if k==1:
                for x,y,w in [(19,74,18),(27,80,22),(36,89,10),(51,72,13),(47,99,18)]:
                    d.ellipse(s,MINT,(x,y,w,8))
                for i in range(3):rect(s,WHITE,20+i*9,70+i*13,20,2)
            else:d.circle(s,(47,29,77),(52,77),24)
    elif k==5:
        for j in range(27):rect(s,(114+j*5,56+j*4,137-j*2),0,j*10,480,10)
        d.circle(s,GOLD,(416,97),39)
        for i in range(7):rect(s,(220,109,125),365,100+i*6,100,2)
        for i in range(28):
            x=i*18
            y=127+(i*37)%69
            rect(s,NAVY,x,y,19,170)
            for j in range(5):
                for a in (3,10):rect(s,(238,137,89),x+a,y+j*15+5,4,6)
    else:
        s.fill(((58,26,77) if k in (3,8) else (28,44,74)))
    return s


BLUE=(53,134,222)


def ground(s,k,scroll,t):
    s.blit(backdrop(k),(0,0))
    c=ACCENTS[k]
    if k==9:
        c=(PINK,SKY,GOLD,MINT)[int(t/3)%4]
    if k==7:s.fill(FLOORS[k])
    if k==2:s.fill((70,136,75))
    rect(s,FLOORS[k],90,0,300,270)
    for edge in (87,390):
        rect(s,NAVY,edge-4,0,12,270)
        rect(s,c,edge,0,4,270)
    if k==9:
        for row in range(18):
            yy=row*16
            center=240+int(28*math.sin(t*3+yy/45))
            for offset in (-103,-63,63,103):
                d.line(s,art.shade(c,.48),(center+offset,yy),(center+offset+7,yy+16),2)
    if k==3:
        for i in range(17):
            rect(s,((227,151,83),(237,164,91),(209,129,64))[i%3],104+i*16,0,15,270)
        for x in (97,379):rect(s,NAVY,x,0,5,270)
    if k==7:
        for x in (90,268):rect(s,(99,48,54),x,0,122,270)
    if k==2:
        for x in (117,359):rect(s,WHITE,x,0,3,270)
    if k==5:
        rect(s,(67,38,79),224,0,30,270)
        rect(s,(196,110,112),256,0,128,270)
    for i in range(-2,11):
        y=i*32+int(scroll)%32
        j=i-int(scroll//32)
        if k==1:
            for a in range(5):
                x=105+(j*71+a*43)%267
                d.ellipse(s,(75,74,116),(x,y+a*3,12,6))
                d.ellipse(s,(158,155,188),(x,y+a*3+4,11,3))
        elif k==2:
            for x in (187,290):rect(s,WHITE,x,y,3,16)
            for x in (92,368):
                rect(s,RED,x,y,20,16)
                rect(s,WHITE,x,y+16,20,16)
        elif k==3:
            for a in range(6):rect(s,(160,83,51),105+((a*47+j*17)%234),y+a*4,21,1)
            if j%4==1:
                for a in range(7):
                    x=136+a*34
                    b=y+abs(a-3)*7
                    d.polygon(s,(148,72,46),[(x,b),(x+5,b+9),(x-5,b+9)])
        elif k==4:
            for a in range(3):
                x=100+94*a
                y=i*32+int(scroll*(1 if a==1 else .53))%32
                rect(s,NAVY,x,y,92,31)
                rect(s,(68,91,117),x+2,y+2,88,26)
                for b in range(4):rect(s,(108,137,149),x+6,y+4+6*b,80,2)
                for b in range(4):d.line(s,GOLD,(x+4+b*23,y+28),(x+10+b*23,y+28),2)
        elif k==5:
            for x in (97,258):
                rect(s,NAVY,x,y,125,2)
                rect(s,(208,135,129),x,y+2,125,1)
                for a in range(4):rect(s,(80,39,80),x+2+a*30,y+6,3,3)
        elif k==6:
            for a in range(7):
                rect(s,(133,83,119),110+(j*23+a*37)%243,y+a*4,14,2)
        elif k==7:
            for x in (94,272):
                for b in (0,16):
                    rect(s,(189,109,56),x,y+b,113,14)
                    rect(s,(255,170,87),x,y+b,113,2)
                    for dx in (4,104):rect(s,NAVY,x+dx,y+b+5,3,3)
            for x in (14,225,434):rect(s,AQUA,x+j%5,y,27,2)
        elif k==8:
            for x in (107,361):
                ball(s,x,y,5,(PINK,GOLD,SKY)[j%3])
            for x in (147,327):d.line(s,VIOLET,(x,y),(x+15,y+16),2)
        else:
            rect(s,c,94,y,296,1)
            for a in range(6):
                x=100+((a*53+j*13)%246)
                rect(s,art.shade(c,.49),x,y+(a*11)%31,32,3)
    for side in (-1,1):
        x=240+side*199
        for i in range(-1,5):
            y=i*84+int(scroll)%84
            if k==2:s.blit(art.tree(i%2),(x-32,y-60))
            if k in (3,8):
                ball(s,x,y,25,PINK if k==3 else SKY)
                ball(s,x,y,17,NAVY)
                if k==3:pin(s,x,y+7)
                else:star(s,x,y,GOLD)
            if k==4:
                rect(s,(121,86,115),x-30,y-40,60,74)
                for a in range(4):
                    rect(s,NAVY,x-25,y-34+a*14,50,11)
                    rect(s,MINT,x-22,y-31+a*14,34,3)
            if k==6 and (x>200 or y>100):
                rect(s,(78,46,76),x-34,y-44,68,69)
                rect(s,NAVY,x-29,y-38,58,55)
                for a in (-22,5):rect(s,(107,70,107),x+a,y-33,17,23)
                rect(s,(172,101,88),x-41,y-47,82,7)
            if k==7:
                for a in (-20,0,17):rect(s,WHITE,x+a,y+a,20,2)
                if i==2:
                    s.blit(art.towns.plant(1,side>0),(x-32,y-73))
            if k==9:
                for a in range(4):
                    d.rect(s,c,(x-28+a*6,y-27+a*6,55-12*a,55-12*a),2)


AQUA=(92,220,222)


def truck(s,x):
    x=int(x)
    for a in (-32,23):
        rect(s,NAVY,x+a,43,10,43)
    rect(s,NAVY,x-29,29,58,58)
    rect(s,(61,127,107),x-26,31,52,52)
    rect(s,MINT,x-22,34,44,18)
    rect(s,NAVY,x-23,55,46,24)
    for a in (-17,-4,9):
        rect(s,GOLD,x+a,64,10,13)
        rect(s,WHITE,x+a,67,10,2)
    for a in (-24,16):rect(s,RED,x+a,80,9,4)
    label(s,"BANK",x,43,NAVY)


def sprite(s,a,b):
    x,y=int(a.x),int(a.y)
    k=a.kind
    if k=="hidden" and not b.reveal:return
    if a.h:
        d.ellipse(s,NAVY,(x-7,y,14,5))
        y-=int(a.h)
    if k=="pin":
        if a.fall:d.line(s,WHITE,(x-6,y),(x+6,y-7),5)
        else:pin(s,x,y)
    elif k in ("crater","gap"):
        w=274 if b.index==5 else 100 if k=="gap" else 41
        rect(s,NAVY,x-w//2,y-12,w,24)
        for a1 in range(0,w-5,13):rect(s,GOLD,x-w//2+a1,y+9,7,3)
        if k=="crater":label(s,"JUMP",x,y,MINT)
    elif k=="star":star(s,x,y,GOLD)
    elif k in ("ruby","part","map"):
        if k=="ruby":ride_art.gem(s,x,y)
        elif k=="part":
            ball(s,x,y,12,GOLD)
            ball(s,x,y,7,NAVY)
            d.line(s,MINT,(x-6,y-5),(x+6,y+5),3)
        else:
            rect(s,WHITE,x-12,y-8,24,16)
            label(s,"X",x,y,RED)
    elif k in ("cash","case"):
        if k=="case":
            rect(s,NAVY,x-14,y-9,28,18)
            rect(s,GOLD,x-12,y-7,24,14)
            rect(s,NAVY,x-2,y-3,4,5)
        else:
            ball(s,x,y,10,MINT)
            rect(s,WHITE,x-5,y-12,10,4)
            label(s,"S",x,y,NAVY)
    elif k in ("tire","crate"):
        if k=="tire":
            ball(s,x,y,12,(89,83,124))
            d.circle(s,NAVY,(x,y),6)
        else:
            rect(s,NAVY,x-12,y-11,24,22)
            rect(s,(168,81,38),x-10,y-9,20,18)
            for i in (-1,1):d.line(s,GOLD,(x-9,y+i*8),(x+9,y-i*8),3)
    elif k in ("switch","vault","target"):
        if k=="target":
            for r,c in [(16,NAVY),(14,RED),(10,WHITE),(6,RED),(3,WHITE)]:d.circle(s,c,(x,y),r)
        else:
            panel(s,(x-26,y-14,52,28),MINT if b.open or k=="switch" else RED)
            label(s,"OPEN" if k=="switch" else "BONUS" if b.open else "LOCK",x,y,GOLD)
    elif k=="press":
        down=math.sin(b.time*5)>=0
        rect(s,NAVY,x-44,y-12,88,24)
        for a1 in range(-40,40,12):rect(s,RED if down else MINT,x+a1,y+5,8,4)
        z=0 if down else 23
        rect(s,NAVY,x-25,y-z-32,50,24)
        rect(s,(145,175,200),x-21,y-z-30,42,17)
        rect(s,RED if down else SKY,x-40,y-z-13,80,10)
        label(s,"PRESS",x,y-z-22,NAVY)
    elif k=="ledge":
        rect(s,NAVY,x-42,y-6,84,12)
        for a1 in range(-40,40,10):d.line(s,RED,(x+a1,y+4),(x+a1+6,y-4),4)
    elif k in ("roller","sign","awning"):
        panel(s,(x-45,y-12,90,24),PINK)
        if k=="sign":label(s,"ROUTE 8",x,y,GOLD,2)
        else:
            for j in range(10):rect(s,(RED if k=="roller" else MINT) if j%2 else WHITE,x-40+j*8,y-7,8,14)
    elif k in ("ghost","hidden","specter"):
        c=GOLD if k=="specter" else MINT if k=="hidden" else WHITE
        y+=int(3*math.sin(b.time*6))
        d.circle(s,c,(x,y-5),13)
        rect(s,c,x-13,y-5,26,14)
        for j in (-9,0,9):d.circle(s,c,(x+j,y+9),4)
        for j in (-6,4):rect(s,NAVY,x+j,y-7,4,7)
        rect(s,NAVY,x-2,y+3,5,4)
    elif k=="tentacle":
        for j in range(12):
            u=x+int(11*math.sin(b.time*5+j*.3))
            d.circle(s,VIOLET,(u,y-j*3),11-j//2)
            if j%2:d.circle(s,PINK,(u+4,y-j*3),3)
    elif k=="chest":
        rect(s,NAVY,x-17,y-14,34,27)
        rect(s,(174,76,39),x-15,y-12,30,23)
        for i in (-12,9):rect(s,GOLD,x+i,y-12,4,23)
        rect(s,GOLD,x-15,y-3,30,4)
        rect(s,WHITE,x-3,y-5,6,9)
    elif k=="letter":
        ball(s,x,y,14,MINT if a.group in b.letters else GOLD)
        label(s,"DELIVERY"[a.group],x,y,NAVY,2)
    elif k=="bumper":ball(s,x,y,17,PINK)
    elif k=="gate":
        j=math.sin(b.time*6)*19
        d.line(s,WHITE,(x-j,y-8),(x+j,y+8),4)
        ball(s,x,y,5,RED)
    elif k=="silver":ball(s,x,y,8,(194,222,255))
    elif k=="glitch":
        for i in range(7):rect(s,RED if i%2 else WHITE,x-12+i%3*3,y-10+3*i,22,3)


def draw(s,g):
    b=g.stage
    k=b.index
    ground(s,k,g.detour,b.time)
    for a in b.items:
        if -25<a.y<305:sprite(s,a,b)
    if k==2:truck(s,b.truck)
    if k==1:
        for j in range(3):
            a=428+int(math.sin(b.time*.8+j)*25)
            d.ellipse(s,(119,112,177),(a-17,93+j*24,35,10),2)
            ball(s,a,98+j*24,7+j,VIOLET)
    for a in b.shots:
        d.line(s,WHITE,(a.x-5,a.y),(a.x+4,a.y-3),5)
        d.line(s,RED,(a.x,a.y),(a.x,a.y-4),2)
    v=art.View(s,0)
    for p,r in zip(b.pilots,g.riders):
        if p.stun and int(b.time*14)%2:continue
        v.rider_pos=lambda _,p=p:(int(p.x),int(p.y))
        old=r.z
        r.z=p.z
        if p.flip:
            tile=pg.Surface((46,58),pg.SRCALPHA)
            proxy=art.View(tile,0)
            proxy.rider_pos=lambda _:(23,45+round(p.z))
            art.rider(proxy,r,b.time)
            img=pg.transform.rotate(tile,180-p.vz)
            s.blit(img,img.get_rect(center=(p.x,p.y-p.z-14)))
        else:art.rider(v,r,b.time)
        r.z=old
    panel(s,(5,3,470,30),ACCENTS[k])
    label(s,bonus.NAMES[k],110,18,WHITE,2)
    label(s,"%05d PTS"%(sum(r.score for r in g.riders)-b.start_score),264,18,GOLD)
    label(s,"%02d SEC"%math.ceil(b.duration-b.time),440,18,SKY)
    label(s,"%d/%d"%(len(b.letters) if k==8 else g.detour_count,bonus.GOALS[k]),355,18,MINT)
    if k==8:
        panel(s,(162,33,155,24),PINK)
        for i,ch in enumerate("DELIVERY"):
            label(s,ch,180+i*17,45,MINT if i in b.letters else WHITE,2)
    if k==5:
        for x,word in [(168,"HIGH +150"),(315,"LOW +50")]:
            panel(s,(x-39,34,78,16),PINK)
            label(s,word,x,42,WHITE)
    if k==9:
        panel(s,(162,34,156,16),PINK)
        label(s,"GALAXY PARTS  %d/8"%g.parts,240,42,MINT)
    if k==6 and b.reveal:
        panel(s,(169,34,142,16),MINT)
        label(s,"SPIRIT VISION",240,42,MINT)
    panel(s,(60,245,360,23),ACCENTS[k])
    hint=bonus.HINTS[k]
    if k==7 and int(b.time/4)%2:hint="JUMP AND STEER TO CHANGE DOCKS"
    if k==5 and int(b.time/4)%2:hint="BOUNCE ON AWNINGS TO BREAK SIGNS"
    label(s,b.message if b.flash else hint,240,256,GOLD if b.flash else WHITE)
    return v

@lru_cache(10)
def thumbnail(index):
    from traffic import Traffic
    import road_events
    g=Traffic(1,seed=83)
    road_events.enter_detour(g,index,True)
    s=pg.Surface((480,270))
    if index==0:ride_art.bonus(s,g,0)
    else:
        for _ in range(105):g.stage.update(g,1/60,[(0,0)])
        draw(s,g)
    return pg.transform.scale(s.subsurface((0,34,480,208)),(80,39))


def collection(app):
    s=app.screen
    s.blit(backdrop(9),(0,0))
    label(s,"BONUS COLLECTION",240,17,GOLD,2)
    label(s,"%02d/10 FOUND"%len(app.records),59,17,SKY)
    label(s,"PARTS %d/8"%app.parts,427,17,MINT)
    for i,name in enumerate(bonus.NAMES):
        x,y=12+92*(i%5),33+65*(i//5)
        panel(s,(x,y,87,59),GOLD if i==app.i else ui.BLUE)
        if name in app.records:
            s.blit(thumbnail(i),(x+3,y+4))
            label(s,"%05d"%app.records[name],x+44,y+50,WHITE)
        else:
            label(s,"?",x+43,y+25,SKY,3)
            label(s,"LOCKED",x+44,y+47,SKY)
        if i==app.i:
            d.rect(s,GOLD,(x-1,y-1,89,61),2)
    panel(s,(13,165,454,74),ACCENTS[app.i])
    name=bonus.NAMES[app.i]
    if name in app.records:
        label(s,name,240,181,WHITE,2)
        label(s,bonus.HINTS[app.i],240,200,SKY)
        label(s,"A  PRACTICE    Y  %d RIDER%s"%(app.practice_players,"S" if app.practice_players==2 else ""),240,221,GOLD)
    else:
        label(s,"UNDISCOVERED",240,186,SKY,2)
        label(s,"TAKE A SECRET EXIT ON THE HIGHWAY",240,213,WHITE)
    label(s,"STEER TO BROWSE    B / START  BACK",240,254,WHITE)


def practice_result(app):
    s=app.screen
    s.blit(backdrop(9),(0,0))
    panel(s,(63,39,354,193),GOLD)
    label(s,"PRACTICE",240,59,SKY)
    label(s,bonus.NAMES[app.i],240,84,WHITE,2)
    s.blit(thumbnail(app.i),(200,99))
    label(s,"SCORE %05d"%app.route.stage.result,240,157,GOLD,2)
    label(s,"BEST %05d"%app.records[bonus.NAMES[app.i]],240,179,MINT)
    label(s,"A  RETRY    B / START  COLLECTION",240,209,WHITE)
