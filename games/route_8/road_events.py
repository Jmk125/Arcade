'''Highway side events and the run's shared bike-shop economy.'''
import math
import bonus
from rules import Rider, Thing

SHOP = ("BRAKE KIT","SPRING FORK","BIG BAG","SPARE BIKE","COLORS","RIDE ON")
PRICES = (6,8,10,12)
DESCRIPTIONS = ("SLOW DOWN FASTER","HIGHER AND LONGER HOPS","CARRY 16 PAPERS",
                "ADD ONE SHARED LIFE","SWITCH RIDER AND BIKE COLORS","CONTINUE TO THE NEXT TOWN")
PAINT = ("CLASSIC","MINT","SUNSET","VIOLET","GALAXY")
CARS = ("parked","car","truck","runner","police")
SPECIAL = ("ramp","skycoin","fragile","exit","gold")
BONUS_LENGTH = 1200


def buy(g,i):
    if i == 4:
        if not g.gold and g.parts<8:return "FIND A GOLD PAPER"
        colors=list(range(min(g.gold,3)+1)) + ([4] if g.parts>=8 else [])
        g.paint=colors[(colors.index(g.paint)+1)%len(colors)]
        for r in g.riders:r.paint=g.paint
        return PAINT[g.paint]
    if i<3 and i in g.mods:return "ALREADY FITTED"
    if i==3 and g.spares>=8:return "BIKE RACK FULL"
    if g.wallet<PRICES[i]:return "NEED MORE COINS"
    g.wallet-=PRICES[i]
    if i==3:g.spares+=1
    else:g.mods.add(i)
    return "BIKE ADDED" if i==3 else "EQUIPPED"


def initialize(g):
    rng=g.rng
    g.night=rng.random()<.28
    g.chase_at=rng.randrange(1050,3800) if rng.random()<.18 else None
    g.alert=0
    g.cargo=None
    g.rival=Rider(0,0) if rng.random()<.38 else None
    g.race_result=""
    if g.rival:
        g.rival.paint=3
        g.rival.safe=0
        g.rival.lead=95
        g.rival_v=95
        g.rival_speed=rng.uniform(150,166)
    g.detour=None
    g.stage=None
    g.detour_count=0
    g.tricks=0
    g.passes=0
    # Place extras between coin runs. A ramp carries its own arc of coins.
    if rng.random()<.48:
        g.things.append(Thing("fragile",rng.choice((-27,27)),405))
    if rng.random()<.34:
        g.things.append(Thing("exit",94,rng.choice((1600,2600,3500))))
    if rng.random()<.22:
        g.things.append(Thing("gold",rng.choice((-81,-27,27,81)),4300))
    for v in (920,2150,3240,4460):
        u=rng.choice((-81,-27,27,81))
        g.things.append(Thing("ramp",u,v))
        for offset in (55,82,109):
            g.things.append(Thing("skycoin",u,v+offset))


def award(g,r,value,msg):
    r.score+=value
    g.emit("catch",r.u,g.cam+r.lead,msg)


def golden(g,r):
    g.gold+=1
    if g.gold<=3:
        g.paint=g.gold
        for p in g.riders:p.paint=g.paint
        msg=PAINT[g.paint]+" UNLOCKED"
    else:msg="GOLD +500"
    award(g,r,500,msg)


def collect(g,th):
    for r in g.riders:
        if r.down or th.gone or abs(th.v-g.cam-r.lead)>15 or abs(th.u-r.u)>15:continue
        if th.kind=="ramp":
            if r.air or r.number in th.used:continue
            th.used.add(r.number)
            r.launch=True
            r.air=r.duration=1.15
            r.height=60
            r.trick=False
            g.emit("hop",r.u,th.v,"A FOR TRICK")
            continue
        if th.kind=="skycoin":
            if not r.launch or r.z<20:continue
            g.wallet+=1
            award(g,r,50,"AIR +50")
        elif th.kind=="fragile":
            g.cargo=r.number
            g.emit("bundle",th.u,th.v,"KEEP SAFE +750")
        elif th.kind=="gold":golden(g,r)
        elif th.kind=="exit":
            if r.u<84:continue
            enter_detour(g)
        th.gone=True


def enter_detour(g,index=None,practice=False):
    bonus.begin(g,index,practice)
    if g.stage.index:return
    g.gems=[]
    phase=g.rng.random()*math.tau
    for i in range(31):
        v=235+i*30
        u=round(61*math.sin(phase+i*.29))
        g.gems.append(Thing("gold" if i==26 and g.rng.random()<.5 else "gem",u,v))
    g.events.clear()
    g.emit("cheer")


def bonus_step(g,dt,steer):
    if g.stage.index:
        g.stage.update(g,dt,steer)
        if g.stage.time>=g.stage.duration:g.stage.finish(g)
        return
    g.detour+=139*dt
    for r,(x,y) in zip(g.riders,steer):
        g._ride(r,dt,x,y)
        for th in g.gems:
            if th.gone or r.down or abs(r.u-th.u)>18 or abs(g.detour+r.lead-th.v)>16:continue
            th.gone=True
            g.detour_count+=1
            if th.kind=="gold":golden(g,r)
            else:
                g.wallet+=1
                r.score+=50
                g.emit("catch")
    if g.detour>=BONUS_LENGTH:
        g.stage.finish(g)


def events(g,dt):
    g.alert=max(0,g.alert-dt)
    if g.chase_at is not None and g.cam>=g.chase_at:
        g.chase_at=None
        g.alert=3.4
        for i,k in enumerate(("runner","police")):
            c=Thing(k,-81,g.cam+470+i*115,0)
            c.vv=-105
            c.origin=g.cam
            g.things.append(c)
    if g.rival and not g.race_result:
        g.rival_v+=dt*g.rival_speed
        g.rival.lead=g.rival_v-g.cam
        g.rival.u=45*math.sin(g.rival_v/230)
        winner=max(g.riders,key=lambda r:r.lead if not r.down else -1)
        if not winner.down and g.cam+winner.lead>=g.length and g.cam+winner.lead>=g.rival_v:
            g.race_result="RACE WON +500"
            award(g,winner,500,g.race_result)
        elif g.rival_v>=g.length:g.race_result="RIVAL WON"


def passing(g,r,cars,dt):
    r.combo_time=max(0,r.combo_time-dt)
    if not r.combo_time:r.combo=0
    r.boost=max(0,r.boost-dt)
    if r.down or r.launch:return
    drafting=False
    for car in cars:
        gap=car.v-g.cam-r.lead
        dx=abs(car.u-r.u)
        w,l=Thing.SIZE[car.kind]
        if car.kind=="truck" and 52<gap<109 and dx<16:drafting=True
        if r.safe<=0 and -14<=gap<=0 and w<dx<=w+8 and r.number not in car.used:
            car.used.add(r.number)
            r.combo=min(5,r.combo+1)
            r.combo_time=3
            g.passes+=1
            award(g,r,50*r.combo,"CLOSE X%d"%r.combo)
    if not r.boost:
        r.draft=max(0,r.draft+(dt if drafting else -2*dt))
        if r.draft>=.42:
            r.boost=1.25
            r.draft=0
            g.emit("hop",r.u,g.cam+r.lead,"BOOST!")
