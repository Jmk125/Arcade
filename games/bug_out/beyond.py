"""Rare chart events and the Choir archive. Rolls occur once per chart."""
from math import sin,cos,pi
import pygame as pg
from beasts import FIRE
from defs import BIOMES, ROUTE_BIOMES
from cabinet import GOLD,WHITE,ICE,MUTED,INK
d=pg.draw

CHANCES=(("FUTURE ECHO",15),("MIGRATION",25),("THE OBSERVER",65),
         ("SUPERNOVA",120),("BLACK HOLE",240),("FOURTH PLANET",355))
LORE=(
    ("BEACON","We were the Choir. We charted every sun."),
    ("HUSH","A darkness followed our transmissions."),
    ("EXODUS","We sealed our voices inside a machine."),
    ("WARDEN","Its keeper built a prison from our songs."),
    ("RETURN","Follow five notes to the Still Archive."),
)
ENDING="You broke the lock. Our voices are free."
EXTRA=("FIFTH NOTE","OBSERVERS REPLY")
SITES=("GHOST SHIP","OBSERVATORY","LOST COLONY","ALIEN NURSERY","RESEARCH OUTPOST",
       "THE MONOLITH","STAR FORGE","TEMPORAL RIFT")
TASKS=("SALVAGE THREE FLIGHT RECORDERS","POWER UP THREE STAR RELAYS",
       "REACH FOUR STRANDED COLONISTS","BREAK ALL EGGS BEFORE THEY HATCH",
       "COLLECT FOUR RESEARCH SAMPLES","VISIT THE LIT GLYPHS IN ORDER",
       "SURVIVE THE DEFENSE GRID","DEFEAT TWELVE ECHOES")
PRIZES=("LEVEL 3 GUN","EXTRA DESTINATION","EXTRA LIFE","5000 POINTS",
        "DAMAGE BOOST","SHIELD RELIC","NOVA CANNON","EXTRA PLATING")
PAGES={"SIGHTINGS":[k for k,_ in CHANCES]+list(EXTRA),"DISCOVERIES":list(SITES),
       "THE CHOIR":[k for k,_ in LORE]+["RELEASE"]}


def note(a):
    import orbit
    n=len(a.store.log.get("THE CHOIR",[]))
    if n<len(LORE):
        orbit.record(a,"THE CHOIR",LORE[n][0])
        a.store.save()
        return LORE[n][1]
    return ""


def roll(rng):
    n=rng.randrange(10000)
    for key,weight in CHANCES:
        if n<weight:return key
        n-=weight
    return None


def chart_setup(a):
    import orbit
    a.anomaly=None
    a.extra=None
    a.bonus=False
    a.radiation=False
    a.message=""
    if len(a.route)<3:return
    log=a.store.log
    event=roll(a.explore)
    if "OBSERVERS REPLY" not in log.get("SIGHTINGS",[]) and log.get("watch",0)>0:
        log["watch"]-=1
        if not log["watch"]:event="OBSERVERS REPLY"
    if event=="THE OBSERVER" and not log.get("watch"):log["watch"]=a.explore.randint(2,4)
    if event=="OBSERVERS REPLY" and getattr(a,"charted",False):log["watch"]=1
    if (len(log.get("THE CHOIR",[]))>=5 and not getattr(a,"visited_archive",False)
            and not getattr(a,"charted",False) and event not in ("BLACK HOLE","FOURTH PLANET")):
        b="archive"
        a.extra="archive"
        a.route.append((b,"curator","run"))
        if event is None:event="FIFTH NOTE"
    elif getattr(a,"charted",False) or event in ("FOURTH PLANET","BLACK HOLE"):
        if getattr(a,"charted",False):
            a.charted=False
            event="FOURTH PLANET"
        choices=[b for b in ROUTE_BIOMES if b!=a.last_biome and b not in [z[0] for z in a.route]]
        b=a.explore.choice(choices)
        a.route.append((b,a.run.boss_for(b),"gauntlet"))
        a.extra="rift" if event=="BLACK HOLE" else "unknown"
    a.anomaly=event
    if event:
        orbit.record(a,"SIGHTINGS",event)
        if event=="OBSERVERS REPLY":note(a)
    a.store.save()


def marker(a,s):
    import orbit
    f=orbit.text(a,s)
    t=a.t
    e=getattr(a,"anomaly",None)
    if not e:return
    msg=e
    if e=="MIGRATION":
        for j in range(5):
            x=624-(t*38+j*146)%800
            y=172+j*47+18*sin(t+j)
            for i in range(15):
                h=19-i
                v=y+11*sin(t*2+i*.28)
                d.ellipse(s,(51,104+i*5,150),(x+7*i,v-h,h*2,h*2))
                if i%2:d.circle(s,ICE,(x+7*i+8,v+h*.5),2)
            d.polygon(s,ICE,[(x+89,v),(x+121,v-21),(x+112,v),(x+118,v+23)])
            d.polygon(s,ICE,[(x+20,y),(x+43,y+28*cos(t*2+j)),(x+36,y)])
            d.circle(s,GOLD,(x+8,y+11*sin(t*2)),3)
    if e in ("THE OBSERVER","OBSERVERS REPLY"):
        x=36+min(192,int(17*t))
        d.polygon(s,INK,[(x,132),(x+44,160),(x,188),(x+11,160)])
        d.circle(s,ICE,(x+21,160),7,2)
        if e=="OBSERVERS REPLY":msg="WE HEAR YOU. DO NOT TRUST THE KEEPER."
    if e=="FUTURE ECHO":
        msg='YOUR SHIP  /  +43 YEARS  /  DO NOT LAND.'
        orbit.ship(s,180+14*sin(t),171,MUTED,t,.8,
                   history=lambda age:(180+14*sin((t-age)),171))
    if e=="FOURTH PLANET" and t<1.4:
        for i in range(9):
            u=int(120+20*sin(t*44+i))
            s.fill(ICE,(u,115+i*11,99,2))
    if e=="SUPERNOVA":
        x,y=394,147
        if t<1.25:
            r=int(106*sin(t*pi/1.25))
            d.circle(s,GOLD,(x,y),r)
            d.circle(s,WHITE,(x,y),int(r*.77))
        for j in range(3):
            r=int((t*129+j*78)%235)
            d.circle(s,(255,97+j*45,66),(x,y),r,2)
        msg="SUPERNOVA  /  ROUTE 1 IRRADIATED  +7500"
    if e=="FIFTH NOTE":msg="THE FIFTH NOTE   /   ARCHIVE LOCATED"
    if e=="FOURTH PLANET":msg="UNREGISTERED PLANET   /   +5000"
    if e=="BLACK HOLE":msg="GRAVITY WELL   /   SELECT THE RIFT"
    s.fill(INK,(23,449,504,30))
    f(msg,35,458,11,GOLD)


def rift(s,x,y,t):
    for j in range(34):
        q=j*2.4+t*.26
        r=50+(j*7-t*12)%39
        d.arc(s,(105,92,141),(x-r,y-r,2*r,2*r),q,q+.13,1)
    for i in range(24):
        q=t*.79+i*2.4
        r=37+13*sin(i)
        d.arc(s,(139,106,236),(x-r,y-r*.59,r*2,r*1.18),q,q+.92,2)
    d.circle(s,INK,(x,y),23)
    d.circle(s,GOLD,(x,y),24,2)


def draw_rift(a,s):
    import orbit
    s.blit(orbit.stars(1),(0,0))
    f=orbit.text(a,s)
    for i in range(16):
        r=60+i*11
        d.arc(s,(85,58+i*5,173),(235-r,270-r*.68,2*r,1.36*r),a.t+i,a.t+i+3,4)
    rift(s,235,270,a.t)
    orbit.pane(s,462,102,459,337)
    f("GRAVITATIONAL ANOMALY",488,135,17,GOLD)
    for i,msg in enumerate(("AVOID AND RETURN TO CHART","PROBE FOR ALIEN TECHNOLOGY","ENTER  /  UNKNOWN EXIT")):
        f(("> " if a.choice==i else "  ")+msg,490,205+i*59,12,ICE if a.choice==i else MUTED)
    f("PROBES MAY ATTRACT HOSTILES",490,389,10,WHITE)


def rift_action(a,action):
    if action in ("up","down","left","right"):
        a.choice=(a.choice+(1 if action in ("right","down") else -1))%3
    if action=="back" or (action=="ok" and not a.choice):
        a.route_i=0
        a.goto("route")
    elif action=="ok":
        a.reward=""
        if a.choice==1:
            a.route_i=0
            a.signal_i=a.explore.choice((1,3,4))
            a.transit(True)
        else:
            a.reward="WORMHOLE EXIT   /   UNKNOWN"
            a.signal_i=None
            a.bonus=True
            a.transit()


def draw_story(a,s):
    import orbit
    s.blit(orbit.stars(2),(0,0))
    f=orbit.text(a,s)
    for j in range(5):
        q=j*2*pi/5+a.t*.5
        x,y=480+89*cos(q),158+89*sin(q)
        d.polygon(s,GOLD if j<len(a.store.log.get("THE CHOIR",[])) else MUTED,
                  [(x,y-20),(x+12,y),(x,y+20),(x-12,y)])
    orbit.pane(s,80,281,800,175)
    f(a.story_title,480,304,18,GOLD,"tc")
    f(a.message,480,351,14,WHITE,"tc")
    f(a.reward,480,391,12,ICE,"tc")
    f("FIRE   CONTINUE",480,486,11,WHITE,"tc")

def body(s,b,x,y,r,t):
    if b=="hollow":
        surface=[.94,.72,.85,.79,1,.93,.74,.71,.87,.98,.82,.95,.74,.86,.69,.97,.78]
        def pt(a,k):return x+r*k*cos(a),y+r*.84*k*sin(a)
        pts=[pt(i*2*pi/len(surface)+t*.055,v) for i,v in enumerate(surface)]
        d.polygon(s,(37,31,44),pts)
        for i,p in enumerate(pts):
            col=(115,99,92) if p[0]+p[1]<x+y else (59,48,55)
            d.polygon(s,col,[pt(4,.2),p,pts[i-1]])
            d.line(s,(153,130,114),p,pts[i-1],max(1,r//75))
        for i in range(18):
            u,v=pt(i*2.4+t*.055,.56*sin(i*8))
            w=max(2,int(r*(.046+.049*(1+sin(i)))))
            d.circle(s,(149,126,116),(u+1,v+2),w)
            d.circle(s,(42,34,45),(u,v),w)
            d.arc(s,(86,71,74),(u-w,v-w,2*w,2*w),0,pi,max(1,w//3))
        for i in (0,1,2):d.circle(s,GOLD,(x-r*.38+i*r*.08,y+r*.13),max(1,r//53))
    elif b=="fracture":
        d.circle(s,FIRE,(x,y),int(r*.7))
        d.circle(s,GOLD,(x,y),int(r*.55))
        for j in range(13):
            q=j*2*pi/13+t*.07
            def pt(k,z):return x+r*k*cos(q+z),y+r*k*sin(q+z)
            d.polygon(s,(107,52,73) if j%2 else (69,38,61),[pt(.26,.01),pt(1,.05),pt(.94,.45),pt(.39,.4)])
            d.line(s,(233,117,70),pt(1,.05),pt(.94,.45),2)
    elif b=="array":
        d.circle(s,GOLD,(x,y),int(.69*r))
        for j in range(32):
            q=t*.16+j*pi/16
            def pt(k,z):return x+r*k*cos(q+z),y+r*k*sin(q+z)
            d.polygon(s,(92,89,151),[pt(.74,0),pt(1,0),pt(1,.16),pt(.74,.16)])
            d.circle(s,WHITE,pt(.88,.08),max(1,r//47))
        d.ellipse(s,INK,(x-r,y-r*.25,2*r,r*.5),max(2,r//9))
    elif b=="archive":
        for j in range(5):
            q=t*.3+j*pi/5
            pts=[(x+r*cos(q+i*pi/2),y+r*sin(q+i*pi/2)) for i in range(4)]
            d.polygon(s,INK,pts)
            d.lines(s,ICE,True,pts,2)
        d.circle(s,GOLD,(x,y),int(r*.22))
    else:return False
    return True
