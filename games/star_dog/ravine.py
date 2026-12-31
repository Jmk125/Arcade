"""Perpetual Twilight's river approach. Coordinates are absolute, including shots."""
import math

LENGTH=9600
REACHES=("MOONPINE RIVER","VEIL FALLS","THE NARROWS")


def center(z):
    # At boost speed even the tightest bend can be followed with normal steering.
    return 29*math.sin(z*.006)+6*math.sin(z*.012)


def bank(y):
    return 31+y*.46


# Distance, obstacle, safe side (-1 left, +1 right), line through the opening.
# Logs across the river force altitude changes. The falls and rockslides
# cut across only one side so there's always a way around them.
COURSE=(
    (520,"over",0,43),(890,"under",0,16),(1240,"split",1,27),
    (1530,"split",-1,32),(1820,"split",1,24),
    (2280,"rocks",-1,25),(2630,"over",0,44),(2930,"under",0,16),
    (3370,"falls",1,28),(3690,"falls",-1,31),(4050,"spill",0,43),
    (4390,"rocks",1,30),(4700,"grotto",0,16),(5040,"falls",-1,23),
    (5350,"split",1,33),(5650,"split",-1,27),(5990,"falls",1,22),
    (6420,"rocks",-1,27),(6710,"over",0,44),(6970,"under",0,16),
    (7260,"split",1,27),(7530,"falls",-1,26),(7800,"rocks",1,32),
    (8090,"grotto",0,16),(8360,"spill",0,43),(8620,"falls",1,30),
    (8890,"split",-1,25),(9170,"over",0,43),
)


def line(gate):
    z,kind,side,y=gate
    return max(-53,min(53,center(z)+side*23)),y


def route():
    out=[]
    for i,g in enumerate(COURSE):
        x,y=line(g)
        prize={2:"poop",6:"smallbone",10:"bombs",14:"poop",18:"bone",23:"poop",27:"bone"}.get(i,"ring")
        out.append((g[0]-420,prize,dict(x=x,y=y)))
    for z in (780,2040,3130,4030,5530,6200,7250,8510):
        out.append((z-420,"drone",dict(x=center(z),y=37 if z%4 else 19)))
    return sorted(out,key=lambda row:row[0])


def next_gate(z):
    return next((g for g in COURSE if g[0]>z),None)


def clear(gate,p):
    z,kind,side,y=gate
    dx=p.x-center(z)
    if kind in ("over","spill"):return p.y>31
    if kind=="grotto":return p.y<26 and abs(dx)<20
    if kind=="under":return p.y<26
    if kind=="split":return 8<dx*side<39
    return dx*side>5


def fly(w,old,events):
    for p in w.players:
        if not p.lives:continue
        dx=p.x-center(w.z)
        limit=bank(p.y)-3
        if abs(dx)>limit:
            p.x=center(w.z)+math.copysign(limit,dx)
            p.vx=0
            p.hurt(9,events)
    for gate in COURSE:
        z,kind,side,y=gate
        if kind=="rocks" and old<z-285<=w.z:
            events.append(("thunder",None))
        if old<z<=w.z:
            for p in w.players:
                if not p.lives:continue
                if clear(gate,p):w.score+=75
                else:p.hurt(16,events)
