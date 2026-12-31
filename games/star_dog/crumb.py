"""Crumb Belt's unbreakable asteroid run. Coordinates are in rail space."""
import math

START=5350

# Each beat describes the intended line through a different rock formation.
# Sweeps start when the approach is reached, then run on the clock.
PATTERN=(
    ("split",-23,34),("shelf",12,14),("split",32,30),("shelf",8,46),
    ("bore",-22,37),("split",-34,19),("shelf",6,15),("sweep",0,32),
    ("split",29,43),("bore",8,22),("shelf",-19,46),("split",-32,28),
    ("sweep",0,27),("shelf",25,15),("bore",28,39),("split",-9,22),
    ("shelf",-32,45),("sweep",0,34),("sweep",0,23),("bore",16,17),
    ("split",-22,33),("shelf",9,46),("split",34,27),("bore",2,37),
    ("sweep",0,28),("shelf",-24,14),("split",-32,39),("bore",3,25),
    ("sweep",0,32),("split",31,19),("shelf",0,46),("sweep",0,26),
    ("split",-30,15),("bore",-70,-6),("shelf",-26,30),
    ("sweep",0,31),("split",55,62),("bore",77,24),
    ("split",30,-7),("shelf",-18,14),("bore",-73,46),
    ("sweep",0,24),("bore",36,70),("split",70,32),
    ("shelf",26,-6),("sweep",0,36),("split",-49,43),
    ("bore",-25,21),("bore",13,43),("bore",0,29),
)
PATROLS=(5,13,21,29,38,44)
ROWS=tuple((START+250+155*i+330*sum(j<i for j in PATROLS),kind,
            round(x*1.55) if i<32 else x,round(30+(y-30)*1.55) if i<32 else y,i)
           for i,(kind,x,y) in enumerate(PATTERN))
END=ROWS[-1][0]+260
LENGTH=END-START


def expansion(z):
    return max(0,min(1,(z-START+100)/300,(END+100-z)/300))


def patrols():
    for index in PATROLS:
        z,_,x,y,_=ROWS[index]
        for j in range(3):
            yield z+250+56*j-420,"drone",dict(x=x*.5+36*(j-1),y=16+(j*23+index)%43,patrol=True)


RADIO=((START-410,"baxter","My shots just bounced off that thing!"),
       (START-100,"lucy","Forget the guns! Look for daylight!"),
       (ROWS[4][0]-350,"ollie","Through the rock?! Okay, through the rock!"),
       (ROWS[7][0]-350,"penguin","Crossing debris! Brake or boost to slip past!"),
       (ROWS[5][0]-90,"baxter","Fighters in the gaps! Guns back on!"),
       (END-60,"lucy","Clear! Check your wings, everybody."))


def crossing(row,elapsed):
    # One unbroken pass. A brake delays arrival while the asteroid keeps going.
    direction=1 if row[4]%2 else -1
    return direction*48*(elapsed-4)


def elapsed(w,row):
    return w.time-w.crossings.get(row[4],w.time)


def rocks(row,time):
    """Ellipsoids (x,y,z,rx,ry,rz) used for drawing and contact."""
    z,kind,x,y,i=row
    if kind=="sweep":
        yield crossing(row,time),y,z,34,32,26
    elif kind=="shelf":
        sign=1 if y<30 else -1
        for j in range(-5,6):
            yield x+32*j,y+sign*(48+3*math.cos(i+j)),z+7*math.sin(j+i),23,36,20
        yield x+(-1)**i*34,y,z-12,17,14,14
    elif kind=="split":
        for sign in (-1,1):
            yield x+sign*54,y,z+sign*6,36,63,29
            yield x+sign*119,31,z-8,46,66,24
            yield x+sign*15,y+sign*31,z+sign*14,17,17,14


def contact(row,time,x,y,z,pad=0):
    if row[1]=="bore":
        d=abs(z-row[0])
        return d<=21 and math.hypot(x-row[2],y-row[3])>17+max(0,d-13)*.55-pad
    return any(((x-a)/(rx+pad))**2+((y-b)/(ry+pad))**2+((z-c)/(rz+pad))**2<=1
               for a,b,c,rx,ry,rz in rocks(row,time))


def blocked(w,x,y,z):
    return START<z<END and any(abs(row[0]-z)<46 and contact(row,elapsed(w,row),x,y,z) for row in ROWS)


def fly(w,old,events):
    for at,who,line in RADIO:
        if old<at<=w.z:events.append(("route_radio",(who,line)))
    if not START-200<w.z<END:return
    for row in ROWS:
        z,kind,_,_,i=row
        if kind=="sweep" and w.z>=z-360:w.crossings.setdefault(i,w.time)
        if old<z-185<=w.z and kind=="sweep":events.append(("sonar",None))
        if abs(w.z-z)>46:continue
        for p in w.players:
            if not p.lives:continue
            if contact(row,elapsed(w,row),p.x,p.y,w.z,3):
                p.rock_hit=i
                p.hurt(17,events)
            if kind=="bore" and old<z+22<=w.z and getattr(p,"rock_hit",None)!=i:
                w.score+=350
                events.append(("ring",None))
