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


        if b.state=="windup":
            for j in range(1,10):
                u=x+b.face*(115+j*60+int(t*90)%60)
                d.lines(s,GOLD,False,[(u,y-31),(u+b.face*14,y-20),(u,y-9)],5)
        elif b.state=="stun":
            for i in range(3):
                a=t*5+i*2*pi/3
                jewel(s,x+37*cos(a),y-134+8*sin(a),4,GOLD)
    elif isinstance(b,B.Spore):


        if b.cool<.75:
            for j in range(12):
                a=j*pi/6+t
                d.circle(s,GOLD,(x+91*cos(a),y+78*sin(a)),3)
    elif isinstance(b,B.Worm):
        for tx,age,phase in b.cols:
            if phase=="warn":
                lane(s,tx-cx,floor,40,1-age/.9)
    elif isinstance(b,B.Moth):

        if b.state=="dive" and b.st<.7:
            lane(s,x,floor,60,1-b.st/.7)
            for j in range(5):
                d.circle(s,ALERT,(x,y+65+j*38),4)
    elif isinstance(b,B.Colossus):


        if b.followup>0 or (b.cool<.7 and b.next_attack=="slam"):
            lane(s,x-130,floor,22,b.followup or b.cool)
    elif isinstance(b,B.Tank):
        if b.state=="fire" and b.burst:
            sight(s,x,floor-100,b.aim)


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


    elif isinstance(b,(B.Leviathan,B.Overmind)):
        for u,age,state in b.slam:
            if state=="warn":
                lane(s,u-cx,floor,34 if isinstance(b,B.Leviathan) else 30,1-age/.9)
        if isinstance(b,B.Overmind):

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
        return "2X HULL OPEN" if isinstance(b,B.Tank) else "2X DAMAGE"
    if isinstance(b,B.Scorpion) and b.state=="strike":
        return "SHOOT STINGER"
    if isinstance(b,B.Colossus) and b.next_attack=="slam" and b.cool<1:
        return "SHOOT FIST"
    if isinstance(b,B.Spore) and b.cool<.75:
        return "BREAK BLOOM"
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
        return "DODGE" if any(c[2]=="warn" for c in b.cols) else "AIM AT MAW" if b.cols else "BURROWED"
    if isinstance(b,B.Overmind):
        return "GREEN GAP" if b.beam else f"PHASE {b.phase()}/3"
    if isinstance(b,B.Leviathan):
        return "CUT TENDRILS" if b.slam else "HIT THE HEAD"
    return getattr(b,"hint",b.state.upper())
