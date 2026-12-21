"""Arena artwork and cues, drawn in playfield coordinates."""
from math import sin, cos, pi
from pygame import draw as d
import bosses as B

INK=(11,10,30)
ALERT=(255,77,89)
GOLD=(255,210,65)
ICE=(91,240,255)
WHITE=(247,255,249)


def lane(s,x,y,r,left):
    # Side posts mark the actual width. The inner ticks converge on impact.
    for side in (-1,1):
        u=x+side*r
        d.line(s,INK,(u,y-24),(u,y),6)
        d.line(s,ALERT,(u,y-24),(u,y),3)
        u=x+side*r*max(0,min(1,left))
        d.polygon(s,GOLD,[(u-6,y-16),(u+6,y-16),(u,y-8)])
    d.line(s,ALERT,(x-r,y-4),(x+r,y-4),4)


def sight(s,x,y,a):
    for j in range(3,44):
        u,v=x+j*18*cos(a),y+j*18*sin(a)
        d.line(s,ALERT,(u,v),(u+9*cos(a),v+9*sin(a)),2)


def jewel(s,x,y,r,c):
    d.circle(s,INK,(x,y),r+3)
    d.circle(s,c,(x,y),r)
    d.circle(s,WHITE,(x-r*.3,y-r*.34),max(2,r//3))


def draw(s,b,cx,cy,t):
    if b.dead:
        return
    x=b.x-cx if hasattr(b,"x") else 0
    floor=b.floor-cy
    y=getattr(b,"y",b.floor)-cy
    pulse=round(2*sin(t*9))
    if isinstance(b,B.Mandible):
        y-=14 if b.state=="windup" else 0
        for j in range(-2,3):
            u=x+j*24
            v=y-105+j*j*2
            pts=[(u-12,v+9),(u-b.face*9,v-14),(u+12,v+9)]
            d.polygon(s,(173,239,121),pts)
            d.polygon(s,INK,pts,3)
        if b.state=="windup":
            for j in range(1,10):
                u=x+b.face*(115+j*60+int(t*90)%60)
                d.lines(s,GOLD,False,[(u,y-31),(u+b.face*14,y-20),(u,y-9)],5)
        elif b.state=="stun":
            for i in range(3):
                a=t*5+i*2*pi/3
                jewel(s,x+37*cos(a),y-134+8*sin(a),4,GOLD)
    elif isinstance(b,B.Spore):
        for j in range(8):
            a=j*pi/4+b.rot*.4
            u,v=x+62*cos(a),y+50*sin(a)
            jewel(s,u,v,5+pulse,ICE if b.exposed else (255,134,90))
            d.line(s,(255,205,231),(u,v),(u+18*cos(a),v+18*sin(a)),2)
        if b.cool<.55:
            for j in range(12):
                a=j*pi/6+t
                d.circle(s,GOLD,(x+91*cos(a),y+78*sin(a)),3)
    elif isinstance(b,B.Worm):
        for tx,age,phase in b.cols:
            if phase=="warn":
                lane(s,tx-cx,floor,40,1-age/.9)
            else:
                for j in range(1,int(min(300,age*1400)/26)):
                    v=floor-j*26
                    for side in (-1,1):
                        u=tx-cx+side*32
                        d.lines(s,(243,171,250),False,[(u,v-11),(u+side*13,v-6),(u,v)],4)
                    jewel(s,tx-cx,v-7,4,ICE if b.exposed else GOLD)
    elif isinstance(b,B.Moth):
        flap=sin(t*(14 if b.state=="dive" else 8))*30
        for side in (-1,1):
            for j in range(3):
                u=x+side*(49+23*j)
                v=y+13-j*6-flap*.42
                d.line(s,(54,95,163),(x+side*21,y+5),(u,v+20),3)
                jewel(s,u,v,5+j*2,(86,203,255))
        if b.state=="dive" and b.st<.7:
            lane(s,x,floor,60,1-b.st/.7)
            for j in range(5):
                d.circle(s,ALERT,(x,y+65+j*38),4)
    elif isinstance(b,B.Colossus):
        for i in range(3):
            u=x-45+i*44
            pts=[(u-15,floor-244),(u+8,floor-216),(u-6,floor-182),(u+18,floor-145),(u,floor-110)]
            d.lines(s,(80,28,42),False,pts,13)
            d.lines(s,(255,107,35),False,pts,6)
            d.lines(s,GOLD,False,pts,2)
        if b.followup>0 or (b.cool<.7 and b.next_attack=="slam"):
            lane(s,x-130,floor,22,b.followup or b.cool)
    elif isinstance(b,B.Tank):
        if b.state=="fire" and b.burst:
            sight(s,x,floor-100,b.aim)
        for j in range(-3,4):
            jewel(s,x+j*21,floor-31,4,ICE if b.exposed else GOLD)
        d.arc(s,ICE if b.exposed else GOLD,(x-41,floor-127,82,64),0,pi,3)
    elif isinstance(b,B.Wall):
        for gun in b.cn:
            if gun["hp"]<=0:
                continue
            v=gun["y"]-cy
            if gun["cool"]<.48:
                sight(s,x,v,gun["aim"])
            d.rect(s,INK,(x-39,v-42,78,9))
            d.rect(s,GOLD,(x-37,v-40,74*gun["hp"]/gun["mhp"],5))
    elif isinstance(b,B.Scorpion):
        if b.hidden:
            if b.st>=1.5:
                lane(s,x,floor,75,(2-b.st)*2)
        else:
            if b.state=="strike" and b.st<.6:
                lane(s,x+b.face*112,floor,18,1-b.st/.6)
            for i in (-1,0,1):
                jewel(s,x+24*i,floor-42,5,ICE if b.exposed else (255,120,32))
    elif isinstance(b,(B.Leviathan,B.Overmind)):
        for u,age,state in b.slam:
            if state=="warn":
                lane(s,u-cx,floor,34 if isinstance(b,B.Leviathan) else 30,1-age/.9)
        if isinstance(b,B.Leviathan):
            for i in range(4):
                u=x+4+i*17
                v=y+40-5*i
                d.polygon(s,(18,77,103),[(u-8,v),(u,v+23),(u+9,v)])
                d.line(s,ICE,(u-7,v),(u,v+12),3)
            if b.mouth:
                for j in range(4):
                    u=x-86+j*12
                    v=y+10+int(b.mouth*60)
                    d.polygon(s,WHITE,[(u,v),(u+9,v),(u+5,v-11)])
        else:
            for j in range(8):
                a=j*pi/4+b.rot*.5
                u,v=x+98*cos(a),y+83*sin(a)
                jewel(s,u,v,5+pulse,(ICE,GOLD,ALERT)[b.phase()-1])


def cue(b):
    if b.state=="intro":
        return "INBOUND"
    if b.dead:
        return "DOWN"
    if b.exposed>0:
        return "2X DAMAGE"
    if isinstance(b,B.Wall):
        return "FIRE AT CORE" if b.open() else "BREAK TURRETS"
    if isinstance(b,B.Mandible):
        return {"windup":"JUMP CHARGE","charge":"CHARGING","spit":"ACID FAN"}.get(b.state,"STALKING")
    if isinstance(b,B.Tank):
        return "AIM LOCKED" if b.state=="fire" else "HIT THE DOME"
    if isinstance(b,B.Spore):
        return ("SPORE RING","ACID FAN","SWARM")[b.next_spore]
    if isinstance(b,B.Colossus):
        return "JUMP AGAIN" if b.followup>0 else b.next_attack.upper()
    if isinstance(b,B.Worm):
        return "DODGE" if any(c[2]=="warn" for c in b.cols) else "FIRE" if b.cols else "BURROWED"
    if isinstance(b,B.Overmind):
        return "GREEN GAP" if b.beam else f"PHASE {b.phase()}/3"
    if isinstance(b,B.Leviathan):
        return "TENDRILS" if b.slam else "HIT THE HEAD"
    return b.state.upper()
