"""Frostbite Pass: the glacial basin between the patrol and Special Delivery."""
import math

START,END=9600,16350
BOSS=END+850
# The recommended line doubles as a route for the collars. Pillars allow alternate gaps.
COURSE=tuple((START+d,kind,x,y) for d,kind,x,y in (
    (410,"spires",-31,32),(715,"spires",23,30),(995,"under",14,17),
    (1320,"spires",-38,30),(1640,"over",-12,46),(1960,"slide",39,35),
    (2280,"spires",-19,27),(2540,"under",-32,16),(2810,"spires",31,32),
    (3110,"slide",-42,29),(3400,"over",-19,46),(3690,"spires",35,30),
    (3950,"spires",-23,28),(4230,"slide",41,33),(4500,"under",20,16),
    (4760,"over",-20,46),(5050,"spires",26,30),(5340,"slide",-39,34),
    (5610,"under",-14,16),(5860,"spires",34,26),(6120,"over",6,46),
    (6440,"spires",-33,26)))
COMMS=((START-220,"baxter","Deep tundra ahead. Watch the crosswind!"),
       (START+220,"lucy","Ice on the wings! Barrel roll to shake it off!"),
       (START+1470,"ollie","That whole mountainside is sliding!"),
       (START+5020,"baxter","One more ridge! Punch through the whiteout!"),
       (END+35,"penguin","We're clear! Wait... is that a doorbell?"))


# Grounded bergs flank the transition between successive collar lines.
# Radius is also the scale of the visible crystal hull.
BERGS=[]
for i,(a,b) in enumerate(zip(COURSE,COURSE[1:])):
    z=(a[0]+b[0])//2
    for side in (-1,1):
        x=(a[2]+b[2])*.5+side*(48+8*math.sin(i*7+side))
        if abs(x)<80:
            BERGS.append((z+side*19,x,15+(i*7+side)%9,28+((i+side)*13)%25))


def route():
    for i,(z,kind,x,y) in enumerate(COURSE):
        yield z-420, {4:"smallbone",10:"bombs",16:"bone",21:"smallbone"}.get(i,"ring"),dict(x=x,y=y)

        if i in (0,3,5,8,10,13,16,18,20):
            for j in (-1,1):
                yield z-290+j*21,"drone",dict(x=x*.6+j*16,y=28+j*10,patrol=True)
        if i in (2,7,12,17):
            yield z-255,"turret",dict(x=-x*.7,y=5)


def cold(z):
    return max(0,min(1,(z-START)/330,(END-z)/330))


def wind(z):
    d=z-START
    return cold(z)*(16+9*min(1,max(0,d/3300)))*math.sin(d*.008)*(.82+.18*math.sin(d*.019))


def pillars(x):
    return [x+offset for offset in (-98,-33,33,98) if abs(x+offset)<87]


def front(distance):
    # The leading edge sweeps across half the basin before the pilot crosses.
    return -88+104*max(0,min(1,(355-distance)/310))


def blocked(g,x,y,margin=0):
    z,kind,line,_=g
    if kind=="spires":return any(abs(x-u)<14+margin for u in pillars(line))
    if kind=="slide":return x*(1 if line>0 else -1)<front(0)+margin
    if kind=="under":return y>30-margin
    return 18-margin<y<32+margin


def berg_hit(berg,x,y,margin=0):
    _,u,r,h=berg
    return y<h+margin and abs(x-u)<r*(1-.32*max(0,y)/h)+margin


def obstruction(old,z,x,y):
    if z<START or old>END:return False
    if any(old<b[0]<=z and berg_hit(b,x,y) for b in BERGS):return True
    return any(old<g[0]<=z and g[1]!="slide" and blocked(g,x,y) for g in COURSE)


def weather(p,dt,roll,events):
    z=p.z
    p.shatter=max(0,p.shatter-dt)
    if not START<z<END:
        p.ice=p.freeze_timer=0.
        return
    if roll and p.roll_time<=dt:
        if p.ice>.06:
            p.shatter=.44
            events.append(("chip",None))
        p.ice=p.freeze_timer=0.
    elif not p.rolling():
        p.ice=max(0,min(1,p.ice+dt*(-.43 if z>END-330 else cold(z)/12)))
        if p.ice==1:
            p.freeze_timer-=dt
            if p.freeze_timer<=0:
                p.freeze_timer=1.6
                p.hurt(10,events)


def fly(w,old,events):
    for z,who,line in COMMS:
        if old<z<=w.z:events.append(("route_radio",(who,line)))
    if not START<=w.z<=END:return
    for b in BERGS:
        if old<b[0]<=w.z:
            for p in w.players:
                if p.lives and berg_hit(b,p.x,p.y,3):p.hurt(14,events)
    for g in COURSE:
        z,kind,x,y=g
        if kind=="slide" and old<z-335<=w.z:events.append(("thunder",None))
        if old<z<=w.z:
            for p in w.players:
                if not p.lives:continue
                if blocked(g,p.x,p.y,3):p.hurt(21 if kind=="slide" else 15,events)
                else:w.score+=100
