"""Magma Mutt's branching second half. All pilots share world space."""
import math

START,END=4900,17300
BOSS=END+800
FORKS=((5780,1,"poop"),(8280,-1,"poop"),(10780,1,"bombs"),(13280,-1,"bombs"))
SPAN=1620

COMMS=(
    (START-380,"penguin","Engine heat is redlining! Lucy, pull up!"),
    (START+45,"baxter","I'm OFF the throttle! Why are we speeding up?!"),
    (START+420,"lucy","Boosters stuck open! Follow the collars!"),
    (10780-520,"ollie","It's getting HOTTER! How long is this thing?!"),
    (END-380,"baxter","Daylight! Come on, cool down..."),
    (END+100,"lucy","Throttle's back. Everybody still with me?"),
    (END+420,"penguin","I think my stuffing melted."),
)


def heat(z):
    # Ramp in, surge deeper in the gorge, then vent into the open air.
    def ramp(t):
        t=max(0,min(1,t))
        return t*t*(3-2*t)
    return ramp((z-START)/550)*(.82+.18*ramp((z-10260)/520))*ramp((END-z)/520)


def center(z):
    return 13*math.sin((z-START)*.0065)+4*math.sin(z*.013)


def fork(z):
    return next((f for f in FORKS if f[0]<=z<f[0]+SPAN),None)


def bounds(z,side=0):
    mid=center(z)
    f=fork(z)
    if f and side:
        # Each channel bends with the lava around a continuous rock island.
        offset=4*math.sin((z-f[0])*.009)
        width=13 if side==f[1] else 20
        x=mid+offset+side*(7+width)
        return x-width,x+width
    width=30+40*max(0,1-min(z-START,END-z)/240)
    # Fan the main canyon out to meet both outer walls exactly at each island.
    for start,risk,_ in FORKS:
        edge=start if z<start else start+SPAN
        if abs(z-edge)<180 and not f:
            t=1-abs(z-edge)/180
            shift=4*math.sin((edge-start)*.009)*t
            return (mid+shift-width-(3 if risk<0 else 17)*t,
                    mid+shift+width+(3 if risk>0 else 17)*t)
    return mid-width,mid+width


def lane(z,side):
    a,b=bounds(z,side)
    return (a+b)/2


def blocked(x,z):
    if not START<=z<END:return False
    return not any(a<=x<=b for a,b in (bounds(z,k) for k in (-1,1)))


# A low eruption requires a climb. High horizontal jets leave a dive lane.
def obstacles():
    yield 16600,0,"low"
    yield 16940,0,"high"
    yield 5390,0,"rubble"
    for i,(start,risk,_) in enumerate(FORKS):
        for side in (-1,1):
            if side==risk:
                kinds=(("low","high","rubble","high"),("high","low","high","rubble"),
                       ("rubble","high","low","high"),("high","rubble","high","low"))[i]
                for j,kind in enumerate(kinds):yield start+270+j*320,side,kind
            else:
                for j,kind in enumerate((("rubble","high"),("high","low"),("low","high"),("high","rubble"))[i]):
                    yield start+390+j*650,side,kind
        yield start+1980,0,("low","rubble","low","high")[i]


GATES=sorted(obstacles())


# Each chute drops a stream of rocks. The leading boulder is still airborne
# at the crossing even if a pilot brakes or boosts on approach.
def showers():
    for i,(start,risk,_) in enumerate(FORKS):
        for side in (-1,1):
            for j,d in enumerate((430,1070) if side==risk else (690,1320)):
                yield start+d,side,(-1)**(i+j)*5,30
        yield start+1800,0,(-1)**i*7,28
    for j in range(5):
        yield 15480+j*190,0,(-1)**j*9,24+12*(j%2)


    yield 16770,0,-6,31


ROCKS=tuple(showers())


def boulder(drop,z):
    at,side,offset,height=drop
    return lane(at,side)+offset,height+max(0,at-z-65)*.23


def rockfalls(thing):
    # Keep destroyed rocks out of both cameras and both pilots' collision checks.
    drops={}
    for i,drop in enumerate(ROCKS):
        at,side,_,_=drop
        x,y=boulder(drop,at)
        drops[at,side]=thing("boulder",x,y,at,radius=9,large=False,seed=i,drop=drop)
    for at,side,kind in GATES:
        if kind=="rubble":
            drops[at,side]=thing("boulder",lane(at,side),30,at,radius=24,
                                  large=True,seed=at%7,hp=2)
    return drops


def update_rocks(w,old,events):
    for (at,side),t in w.rockfalls.items():
        if t.dead or not old<at<=w.z+450:continue
        if t not in w.things:w.things.append(t)
        if t.large:
            # Settle across the collar before arrival, even under boost or brakes.
            t.y=30+max(0,at-w.z-135)*.26
        else:
            t.x,t.y=boulder(t.drop,w.z)
        if at>w.z:continue
        for p in w.players:
            if not p.lives or (side and getattr(p,"channel",0)!=side):continue
            if math.hypot(t.x-p.x,t.y-p.y)<t.radius+(4 if t.large else 1):
                p.hurt(15 if t.large else 13,events)
        t.dead=True


def shatter(w,t,power,events):
    t.hp-=power
    t.flash=.12
    if t.hp>0:
        events.append(("chip",None))
        return
    t.dead=True
    w.score+=150 if t.large else 50
    events.append(("boom",None))
    w.blasts.append([t.x,t.y,t.z,0,1.6 if t.large else .75])
    if t.large:
        for j in range(5):
            w.blasts.append([t.x+13*math.sin(j*2.5),t.y+14*math.cos(j*2.5),t.z-6,0,.65])



def route():
    out=[]
    def add(z,kind,side,y,dx=0):
        out.append((z-420,kind,dict(x=lane(z,side)+dx,y=y,channel=side)))
    for z,side,kind in GATES:
        add(z,"ring",side,30 if kind=="rubble" else 16 if kind=="high" else 45)
    for start,risk,reward in FORKS:
        add(start+1460,reward,risk,30)
        add(start+810,"smallbone",-risk,30)
        add(start+550,"turret",risk,5,risk*7)
        add(start+735,"turret",-risk,5,-risk*13)
        add(start+165,"drone",-risk,36)
        add(start+1710,"drone",0,30)
    add(END+240,"bone",0,30)
    return out


def fly(w,old,events):
    for at,who,line in COMMS:
        if old<at<=w.z:
            events.append(("route_radio",(who,line)))
    if old<START<=w.z:events.append(("sonar",None))
    if not START<=w.z<END:return
    f=fork(w.z)
    update_rocks(w,old,events)
    for p in w.players:
        if not p.lives:continue
        if f and old<f[0]:
            p.channel=1 if p.x>=center(f[0]) else -1
        side=getattr(p,"channel",1) if f else 0
        a,b=bounds(w.z,side)
        if not a+2<=p.x<=b-2:
            p.x=min(b-2,max(a+2,p.x))
            p.vx=0
            p.hurt(9,events)
        if p.y<7:p.hurt(9,events)
        for z,k,kind in GATES:
            if kind=="rubble" or k!=side or not old<z<=w.z:continue
            if (p.y<27 if kind=="high" else p.y>33):
                w.score+=100
            else:p.hurt(15,events)
        if f and side==f[1] and old<f[0]+1540<=w.z:
            w.score+=500
            p.toast,p.timer="HOT ROUTE +500",1.4
            events.append(("ring",None))
    for z,side,kind in GATES:
        if kind=='rubble' and w.rockfalls[z,side].dead:continue
        if old<z-275<=w.z and any(p.lives and (not side or getattr(p,"channel",0)==side) for p in w.players):
            events.append(("thunder" if kind=="rubble" else "flyby",None))
