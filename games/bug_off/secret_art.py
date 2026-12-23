"""Encounter art, drawn at arcade resolution from the same sprites used for scans."""
import math
from math import sin,cos
from functools import lru_cache
import pygame as pg
import anomalies
from secret_battle import LIGHTS,WALLS,POD
from core_art import INK,ICE,GOLD,WHITE,BLUE,RIM

D=pg.draw
RED=(255,77,92)
PURPLE=(197,105,255)
GREEN=(154,247,92)
COL=dict(zip(anomalies.DATA,(ICE,PURPLE,(255,216,152),RED,PURPLE,GREEN,GOLD,ICE,RED,ICE,GREEN,(255,113,136),RED,ICE,PURPLE,RED,PURPLE)))


def plate(s,x,y,w,h,c):
    a,b=int(x-w/2),int(y-h/2)
    s.fill(INK,(a-2,b-2,w+4,h+4))
    s.fill(c,(a,b,w,h))
    s.fill(WHITE,(a,b,w,2))
    s.fill(BLUE,(a,b+h-4,w,4))


def sprite(r,k,t,suit=0,team=0):
    s=pg.Surface((80,80),pg.SRCALPHA)
    c=COL[k]
    v=round(sin(t*4)*3)
    def eye(x,y,size):
        for rad,col in [(size+2,INK),(size,c),(size*.7,WHITE),(size*.42,INK)]:
            D.circle(s,col,(x,y),max(1,int(rad)))
        s.fill(WHITE,(x+1,y-3,2,2))
    def side(points,col):
        for j in (-1,1):
            D.polygon(s,col,[(40+j*x,y) for x,y in points])
    def orb(x,y,radius,color):
        D.circle(s,INK,(x,y),radius+2)
        D.circle(s,color,(x,y),radius)
    if k in ("scientists","specimen","doubles"):
        if k=="specimen":
            for j in range(8):
                a=j*math.pi/4
                orb(40+24*cos(a),40+24*sin(a),7,c)
        img=pg.transform.scale(r.player_sprite(team,4,t*5,False,suit),(48,54))
        s.blit(img,(16,13))
        s.fill(c,(27,26,26,5))
        if k=="scientists":
            side([(7,43),(27,57),(33,29+v),(36,58),(16,72)],PURPLE)
            side([(10,46),(23,57),(29,46),(22,68)],WHITE)
        if k=="doubles":
            for y in range(12,68,6):s.fill((148,46,86),(15+(y%5),y,48,1))
    elif k=="bridge":
        side([(0,75),(27,65),(35,30),(25,3),(9,25+v),(21,19),(10,43),(0,48)],INK)
        side([(2,70),(23,60),(32,27),(26,8),(24,22),(14,43),(0,51)],c)
        side([(5,65),(20,58),(23,38),(12,50)],BLUE)
        for j in range(3):plate(s,40,57+j*7,40-j*6,5,RIM)
        eye(40,49,8)
    elif k=="bones":
        for i in range(4):
            y=23+12*i
            side([(2,y),(32-i*4,y-9),(23-i*3,y+8),(17-i*3,y+2),(0,y+8)],c)
            plate(s,40,y,10,10,RED)
        side([(0,16),(25,3),(18,25),(8,44),(0,51)],WHITE)
        for x in (30,50):eye(x,24,6)
        side([(0,29),(6,41),(0,44)],INK)
    elif k=="train":
        for x in (19,61):
            for y in range(19,66,15):orb(x,y,10,BLUE)
        plate(s,40,34,44,56,RIM)
        plate(s,40,34,37,45,BLUE)
        plate(s,40,20,27,12,RED)
        for i in range(5):D.polygon(s,WHITE,[(20+i*9,54),(29+i*9,54),(25+i*9,68+v)])
        eye(40,41,12)
    elif k in ("blackout","silent","derelict"):
        for i in range(3):
            y=19+i*14
            side([(9,y),(29,y-9),(38,y+13+v),(27,y),(13,y+9)],PURPLE if k=="blackout" else RIM)
        if k=="silent":
            for j in range(4):D.circle(s,c,(40,40),20+j*5+v,1)
        if k=="derelict":
            for j in range(6):orb(40+int(6*sin(t*4+j)),65-8*j,7+j,RED)
        D.ellipse(s,INK,(19,10,42,52))
        D.ellipse(s,(55,39,82),(22,11,36,38))
        if k=="blackout":
            side([(2,30),(19,23),(12,34),(4,35)],c)
            side([(6,43),(17,37),(14,68)],WHITE)
        else:
            eye(40,35,14)
            for i in range(4):D.polygon(s,WHITE,[(26+i*7,51),(32+i*7,51),(29+i*7,62+v)])
    elif k in ("drill","rover"):
        for x in (15,65):
            plate(s,x,43,16,44,BLUE)
            plate(s,x,54,10,30,c)
        plate(s,40,43,30,46,RIM)
        plate(s,40,29,43,23,BLUE)
        plate(s,40,29,32,10,c)
        if k=="drill":
            side([(0,40),(32,32),(28,59),(0,74)],GOLD)
            side([(0,46),(26,40),(22,55),(0,68)],BLUE)
        else:
            side([(9,12),(30,1),(23,21)],c)
            eye(40,45,9)
    elif k in ("satellite","visitor"):
        if k=="visitor":
            side([(0,27),(19,30),(31,73),(9,58),(0,74)],(101,61,154))
            D.ellipse(s,c,(10,6,60,15),2)
        else:
            plate(s,40,51,37,34,ICE)
            side([(13,19),(35,8+v),(28,27)],GOLD)
        orb(40,30+v,18,c)
        D.ellipse(s,INK,(24,23+v,32,18))
        for x in (33,47):s.fill(WHITE,(x,28+v,4,7))
    elif k=="eclipse":
        side([(2,36),(38,6+v),(33,38),(12,41),(32,49),(22,72),(0,49)],PURPLE)
        side([(5,35),(33,14+v),(27,34)],(66,45,149))
        for x in (17,63):eye(x,28+v,5)
        D.ellipse(s,INK,(34,15,12,49))
        eye(40,31,5)
    elif k=="eggs":
        for i in range(3):
            y=29+i*11
            side([(10,y),(33,y-11),(36,y+6+v),(30,y),(12,y+8)],GREEN)
        orb(40,42,24,(62,127,64))
        side([(0,24),(17,4),(22,28)],GREEN)
        eye(40,39,13)
        side([(4,53),(20,48),(12,70)],WHITE)
    else:
        for i in range(8):
            a=i*math.pi/4+t*.4
            if k=="terra":
                D.polygon(s,c,[(40,40),(40+24*cos(a-.35),40+24*sin(a-.35)),
                              (40+38*cos(a),40+38*sin(a)),(40+24*cos(a+.35),40+24*sin(a+.35))])
            else:
                D.circle(s,c,(40,40),34,2)
                orb(40+30*cos(a),40+30*sin(a),5,PURPLE)
        eye(40,40,18)
    return s


def portrait(r,k,t):
    return pg.transform.scale(sprite(r,k,t),(158,158))


def beacon(r,s,g,cx,cy):
    x,y=g.secrets.site
    if g.secrets.key=="bridge":
        import field_art
        field_art.gorge(s,x-cx,y-cy,1)
    D.circle(s,GOLD,(x-cx,y-cy),31,3)
    r.fonts.text(s,"CROSS" if g.secrets.key=="bridge" else "REGROUP",10,WHITE,(x-cx,y-cy-48),"mc")


def field(r,s,g,cx,cy):
    a=g.secrets
    if a.key=="eclipse" and a.age>17:
        strength=min(1,(a.age-17)/5)
        v=int(255-195*strength)
        s.fill((v,v,min(255,v+42)),special_flags=pg.BLEND_RGB_MULT)
        r.fonts.text(s,"SOLAR OCCLUSION",11,PURPLE,(s.get_width()//2,74),"mc")
    if not a.site:return
    x,y=a.site[0]-cx,a.site[1]-cy
    if a.key=="visitor":
        img=sprite(r,"visitor",g.t)
        s.blit(img,img.get_rect(center=(x,y+sin(g.t*4)*5)))
    if a.key=="derelict":
        import dropship
        f=max(0,1-(a.age-10)/1.5)
        D.ellipse(s,INK,(x-86,y-39,172,92))
        if "wreck_hull" not in r.cache:r.cache["wreck_hull"]=pg.transform.rotate(dropship.hull(),-52)
        img=r.cache["wreck_hull"]
        s.blit(img,img.get_rect(center=(x-240*f,y-360*f)))
        if not f:
            D.circle(s,GOLD,(x,y),54,3)
            r.fonts.text(s,"BOARD",10,WHITE,(x,y),"mc")


@lru_cache(6)
def floor(k):
    s=pg.Surface((960,540))
    s.fill(INK)
    for j in range(60,503,48):
        for i in range(0,960,48):
            color=(25,33,54) if k not in ("terra","eggs") else (27,56,48)
            D.rect(s,color,(i,j,47,47))
            s.fill((47,61,78),(i+3,j+3,3,3))
    if k=="bridge":
        s.fill((14,9,32),(0,0,960,540))
        for i in range(100):D.circle(s,(61,39,87),(i*137%960,i*71%510),i%4)
        for x in range(16,960,64):
            plate(s,x,348,60,270,BLUE)
            for y in (225,471):plate(s,x,y,51,11,GOLD)
    elif k=="derelict":
        for x,y,w,h in WALLS:
            plate(s,x+w/2,y+h/2,w,h,RIM)
            for i in range(y+16,y+h-4,34):plate(s,x+w/2,i,18,19,BLUE)
    elif k=="train":
        for y in (125,195):
            s.fill(RIM,(0,y,960,8))
        for x in range(0,961,44):s.fill(BLUE,(x,120,9,88))
    elif k=="blackout":
        s.fill((6,6,18))
        for x,y in LIGHTS:
            for a in range(105,0,-5):D.circle(s,(141-a,137-a,91-a//2),(x,y),a)
            D.circle(s,GOLD,(x,y),105,2)
    elif k in ("portal","eclipse","silent"):
        s.fill((13,9,35))
        for i in range(280):D.circle(s,(92,79,143),(i*137%960,i*73%540),i%2+1)
        if k=="portal":
            for x in (230,730):
                for i in range(9):D.ellipse(s,(30+i*15,40,110+i*16),(x-100+i*4,63+i*4,200-i*8,197-i*8),3)
        if k=="eclipse":
            for i in range(22):D.circle(s,(92+i*7,49+i*4,115),(480,176),118-i)
            D.circle(s,INK,(488,171),96)
    else:
        for x in range(0,960,57):
            for y in (66,493):plate(s,x,y,53,16,COL[k])
    # Environmental landmarks stay out of the playable lanes.
    if k in ("scientists","doubles","specimen"):
        for center in ((480,238),) if k!="specimen" else ((240,238),(720,238)):
            for radius in (108,128,137):
                D.circle(s,(68,84,108),center,radius,4)
            for j in range(12):
                D.arc(s,(152,113,64),pg.Rect(center[0]-119,center[1]-119,238,238),j*math.pi/6,j*math.pi/6+.31,8)
            if k=="specimen":
                D.circle(s,(49,98,88),center,86)
                D.circle(s,GREEN,center,86,2)
            else:
                for dx in (-38,38):s.fill(BLUE,(center[0]+dx-9,178,18,120))
                s.fill(BLUE,(center[0]-44,229,88,18))
    if k in ("satellite","drill","rover","bones"):
        for i in range(158):
            x,y=38+i*251%878,81+i*137%390
            D.ellipse(s,(15,24,43),(x,y,8+i%19,5+i%11))
            D.arc(s,(54,71,93),(x,y,8+i%19,5+i%11),0,math.pi,2)
        if k=="bones":
            for i in range(12):
                x,y=110+i*60,230+int(53*sin(i*.4))
                D.arc(s,(120,102,93),(x,y,39,116),1.6,4.6,8)
                D.circle(s,(133,124,111),(x+23,y+11),10)
        else:
            for j in (-1,1):
                for i in range(6):
                    plate(s,480+j*(128+i*50),435,44,17,BLUE)
                    plate(s,480+j*(128+i*50),456,44,9,RIM)
    if k in ("terra","eggs"):
        for i in range(80):
            x,y=14+i*119%937,81+i*139%398
            for j in range(4):
                a=j*1.57+i
                D.ellipse(s,(29,85,67),(x+15*cos(a),y+10*sin(a),23,11))
            D.circle(s,(96,125,72),(x+10,y+6),4)
        if k=="eggs":
            for i in range(12):
                a=i*math.pi/6
                x,y=480+145*cos(a),202+104*sin(a)
                D.ellipse(s,(88,142,87),(x-15,y-21,30,42),5)
                D.line(s,INK,(x-13,y-20),(x+8,y+4),6)
    return s


def draw(r,s,b):
    k,t=b.key,b.t
    s.blit(floor(k),(0,0))
    f=r.fonts.text
    if k=="terra":
        for j in range(16):
            a=j*math.tau/16
            path=[(480+d*cos(a+.14*sin(d/33+t)),164+d*sin(a+.14*sin(d/33+t)))
                  for d in range(0,min(500,int(t*94)),8)]
            if len(path)>1:
                D.lines(s,(38,109,79),False,path,12)
                D.lines(s,(92,142,67),False,path,3)
    if k=="train":
        for i,(x,y) in enumerate(b.locks):
            if i in b.fixed:s.blit(r.captive_sprite(),(x-10,y+45))
    if k=="satellite":
        y0=320 if not b.end else 320-round(185*max(0,2-(b.end-t)))
        if y0>80:s.blit(sprite(r,k,t),(440,y0-40))
        if b.end:
            import dropship
            y=170-int(440*max(0,abs(b.end-t-1.5)-.4)**2)
            if y0>160 and y>20:D.polygon(s,ICE,[(480,y),(442,y0+28),(518,y0+28)])
            s.blit(dropship.hull(),(384,y-90))
    if k=="drill":
        plate(s,*POD,70,65,RIM)
        for i in range(4):plate(s,480,300+i*13,56-i*8,10,GOLD)
    if k=="rover" and not b.boarded:
        plate(s,480,330,116,75,BLUE)
        for x in (427,533):plate(s,x,330,30,101,RIM)
        f(s,"BOARD",11,GOLD,(480,330),"mc")
    if k in ("drill","satellite"):
        plate(s,480,373,102,10,INK)
        s.fill(GREEN,(430,369,int(b.integrity),6))
    for i,(x,y) in enumerate(b.locks):
        plate(s,x,y,52,56,BLUE)
        c=GREEN if i in b.fixed else GOLD
        D.circle(s,c,(x,y),57,2)
        f(s,"OPEN" if i in b.fixed else "ACT",10,c,(x,y),"mc")
    for x,y,born in b.zones:
        if b.active-born<1.1:
            D.circle(s,RED,(x,y),52,3)
            D.circle(s,GOLD,(x,y),int(46*(b.active-born)),2)
        else:
            D.circle(s,INK,(x,y),52)
            D.circle(s,RED,(x,y),53,2)
    for m in b.mobs:
        x,y=round(m.x),round(m.y)
        if k=="silent" and not b.exposed(m):
            D.circle(s,ICE,(x,y),55+int(8*sin(t*8)),2)
            continue
        if m.role=="thorn":
            D.circle(s,GREEN,(x,y),int(m.r),2)
            for i in range(8):
                a=i*math.pi/4
                D.line(s,RED,(x,y),(x+m.r*cos(a),y+m.r*sin(a)),4)
            continue
        if m.role=="food":
            D.circle(s,GREEN,(x,y),10)
            D.circle(s,INK,(x,y),5)
            continue
        u=b.crew[(m.index-1)%len(b.crew)]
        if k=="satellite":img=r.enemy_sprite("crawler",0,0,False)
        else:img=sprite(r,k,t,u.suit,u.i)
        size=int(m.r*2.7)
        if t<b.intro:
            frac=t/b.intro
            if k=="train":x-=int(700*(1-frac))
            if k in ("doubles","rover","drill"):y-=round(320*(1-frac)**2)
            if k=="specimen" and frac<.56:
                img=r.enemy_sprite("brute",0,0,False)
                D.circle(s,GREEN,(x,y),60,4)
            if k=="portal":
                for j in range(5):D.circle(s,PURPLE,(480,160),int((j*55+t*180)%300),2)
            if k=="satellite":y-=int(130*(1-frac))
            if k in ("bridge","bones","eggs","terra"):size=max(1,int(size*frac))
            if k=="scientists" and frac<.65:img=r.captive_sprite()
            if k=="bones":
                for j in range(8):D.circle(s,RED,(x+58*cos(j+t),y+50*sin(j+t)),int(10*frac))
        img=pg.transform.scale(img,(size,size))
        if m.flash:img.fill((114,66,66),special_flags=pg.BLEND_RGB_ADD)
        s.blit(img,img.get_rect(center=(x,y)))
        if not b.exposed(m):D.circle(s,ICE,(x,y),int(m.r)+6,3)
        if m.role=="guard":D.arc(s,GOLD,(x-32,y-32,64,64),math.pi,math.tau,6)
        w=max(40,int(m.r*2))
        s.fill(INK,(x-w//2,y-m.r-14,w,7))
        s.fill(RED,(x-w//2,y-m.r-13,int(w*m.hp/m.limit),5))
    for x,y,born,radius in b.bursts:
        u=(t-born)/.8
        for i in range(18):
            a=i*2.4
            d=u*(1.2*radius+7*(i%7))
            D.circle(s,(COL[k],WHITE,GOLD)[i%3],(x+d*cos(a),y+d*sin(a)),max(1,int(8*(1-u))))
    for shot in b.shots:D.circle(s,shot.col,(shot.x,shot.y),shot.r+1)
    for x,y,_,_ in b.orbs:
        D.circle(s,RED,(x,y),8)
        D.circle(s,WHITE,(x,y),4)
    for p in b.crew:
        if not p.alive:continue
        x,y=b.pos[p.i]
        angle=round(math.atan2(p.face[0],-p.face[1])*4/math.pi)%8
        if p.i in b.boarded:
            for a in (-27,27):plate(s,x+a,y,16,70,RIM)
            plate(s,x,y,48,55,BLUE)
            D.line(s,ICE,(x,y),(x+p.face[0]*54,y+p.face[1]*54),11)
        img=r.player_sprite(p.i,angle,int(t*6),p.flash>0,p.suit)
        s.blit(img,img.get_rect(center=(x,y)))
        s.fill(INK,(x-26,y-29,52,9))
        s.fill(p.COLORS[p.i],(x-24,y-27,int(48*p.hp/p.mhp),5))
        f(s,p.name,9,WHITE,(x,y+24),"mc")
    s.fill(INK,(0,0,960,56))
    s.fill(INK,(0,503,960,37))
    title,_,_,tip=anomalies.DATA[k]
    f(s,title,20,COL[k],(480,27),"mc")
    if b.wave and k!="derelict":f(s,f"WAVE {b.wave}/3",11,GOLD,(810,27),"mc")
    f(s,"CONTACT SECURED" if b.end else tip,12,WHITE,(480,522),"mc")
    if t<b.intro:
        label={
            "train":"BOARDING CAR 07","scientists":"FOURTH LIFE SIGN","bones":"TISSUE REGENERATING",
            "blackout":"MOTION IN THE DARK","doubles":"DUPLICATE SQUAD ID","eggs":"ROYAL EGG HATCHING",
            "bridge":"DECK FAILURE","portal":"SIGNAL INVERTED","drill":"BREACH AT 910 M",
            "rover":"COLOSSUS ONLINE","satellite":"SURVIVOR DETECTED","specimen":"CONTAINMENT BREACH",
            "terra":"EVOLUTION SURGE","silent":"NO OTHER LIFE SIGNS","eclipse":"TOTALITY",
            "derelict":"HULL PRESSURE LOST"}[k]
        plate(s,480,276,456,51,BLUE)
        f(s,label,16,GOLD,(480,276),"mc")
