"""Expedition navigation and orbital art, generated at arcade resolution."""
from functools import lru_cache
from math import sin,cos,sqrt,pi
import random
import pygame as pg
from defs import BIOMES
from cabinet import ICE,WHITE,GOLD,INK,MUTED
import beyond
import bosses, enemies, hazards
d=pg.draw
SECTORS=("ASTEROID BELT","NEBULA CROSSING","ALIEN ARMADA","SHIP GRAVEYARD","WORMHOLE","PLANETARY RINGS","LIVING NEBULA")
GIANTS=("WORLD EATER","DREAD FLEET","VOID MANTA","SINGULARITY","LEVIATHAN ARK")
SIGNALS=("DERELICT SHIP","RESEARCH LAB","ESCAPE POD","DECOY BEACON","ANCIENT VAULT","UNKNOWN TITAN")
REWARDS=("SALVAGE A LEVEL 3 GUN","BOOST WEAPON DAMAGE","RESCUE FOR AN EXTRA LIFE","SURVIVE AN INTERCEPT","RECOVER A SHIELD RELIC","HUNT A SPACE BOSS")
PAGES={"PLANETS":list(BIOMES),"SPECIES":list(enemies.STATS),"BOSSES":list(bosses.NAMES)+list(GIANTS),
       "CROSSINGS":list(SECTORS),"SIGNALS":list(SIGNALS),"ARTIFACTS":["AEGIS","STAR LENS","NOVA CANNON"],"PHENOMENA":["ION HALO","DOUBLE SUN","PLASMA VEIL"]}
PAGES.update(beyond.PAGES)
COLORS=[(64,185,255),(179,123,246),(238,97,65),(250,187,41),(235,246,244),(111,218,107)]

def record(a,page,key):
    seen=a.store.log.setdefault(page,[])
    if key not in seen:seen.append(key)

def world(run,biome,stage):
    r=random.Random(f"{run.seed}/{stage}/{biome}")
    name=r.choice(("VE","KRY","CIN","THA","NY","OR","TAU","HAL","ZE","IO"))+r.choice(("SPER","OS","DER","LON","RION","RA","XIS","MEA"))
    designation=name+"-"+str(r.randint(2,97))
    return ("K-719" if biome=="hollow" else designation),r.randint(16,98),r.choice([None]*6+PAGES["PHENOMENA"])

@lru_cache(3)
def stars(seed):
    s=pg.Surface((480,270))
    r=random.Random(seed)
    # Use whole cycles across the tile so the dust band and its shading
    # meet with matching slopes when the flight camera wraps.
    for x in range(0,480,3):
        phase=2*pi*x/480
        ridge=132-72*cos(phase)+21*sin(2*phase)
        for y in range(270):
            a=max(0,1-abs(y-ridge)/104)**3
            a*=.62+.23*sin(4*phase+y*.09)+.15*sin(9*phase-y*.13)
            s.fill((6+int(a*58),9+int(a*40),26+int(a*102)),(x,y,3,1))
    for _ in range(625):
        x,y=r.randrange(480),r.randrange(270)
        c=r.choice((WHITE,(60,71,114),(93,115,161)))
        if r.random()<.04:
            d.circle(s,(65,71,130),(x,y),2)
            if x<2 or x>=478:
                d.circle(s,(65,71,130),(x+480 if x<2 else x-480,y),2)
        s.set_at((x,y),c)
    return pg.transform.scale(s,(960,540))

@lru_cache(4)
def texture(b):
    p=BIOMES[b]
    r=random.Random(b)
    s=pg.Surface((480,144))
    s.fill(p["near"])
    for y in range(144):
        for x in range(240):
            a=sin(x*pi/24+sin(y*.12)*2)+cos(y*.16+sin(x*pi/12))+sin(x*pi/8+y*.32)*.48+r.uniform(-.32,.32)
            if b=="isles":a=sin(y*.31+sin(x*pi/40))
            c=p["far"] if a<0 else p["rock"][0] if a<.55 else p["cap"]
            if b=="rainforest" and a>0:c=(22,113,74)
            if b=="frozen" and a>-.55:c=(189,222,247)
            if b=="rogue":
                c=(64,107,146) if a<.3 else (109,172,202)
                if abs(a)<.05:c=(57,242,189)
            if b in ("core","magma","hive") and abs(a)<.19:c=p["glow"]
            if b in ("rainforest","jungle","isles","abyss","frozen") and cos(y*.46+sin(x*pi/30)*2+sin(x*pi/10))>.88+r.random()*.19:c=(143,186,203)
            s.set_at((x,y),c)
            s.set_at((240+x,y),c)
    return s

@lru_cache(1)
def shade():
    s=pg.Surface((144,144),pg.SRCALPHA)
    for y in range(144):
        for x in range(144):
            z=sqrt(max(0,72**2-(x-72)**2-(y-72)**2))
            a=min(1,max(0,(x+y*.68-63-z*.69)/34))
            s.set_at((x,y),(4,6,27,int(216*a)))
    return s

@lru_cache(16)
def globe(b,step):
    s=pg.Surface((144,144),pg.SRCALPHA)
    tex=texture(b)
    shadow=shade()
    for y in range(144):
        w=int(sqrt(72**2-(72-y)**2))
        s.blit(tex,(72-w,y),(120+step-w,y,w*2,1))
        s.blit(shadow,(72-w,y),(72-w,y,2*w,1))
    d.arc(s,BIOMES[b]["glow"],(0,0,144,144),1.35,3.7,2)
    return s

def planet(s,b,x,y,r,t):
    x,y,r=int(x),int(y),int(r)
    p=BIOMES[b]
    if beyond.body(s,b,x,y,r,t):return
    if b=="wreck":
        for i in range(8):
            q=t*.23+i*pi/4
            u,v=x+int(r*cos(q)),y+int(.64*r*sin(q))
            d.line(s,p["plat"],(x,y),(u,v),max(2,r//9))
            d.rect(s,p["cap"],(u-r//6,v-r//10,r//3,r//5))
            d.line(s,ICE,(u-r//7,v),(u+r//7,v),2)
        d.ellipse(s,p["far"],(x-r,y-int(.64*r),2*r,int(1.28*r)),max(3,r//8))
        d.circle(s,INK,(x,y),r//3)
        d.circle(s,ICE,(x,y),r//4,4)
        return
    d.circle(s,p["far"],(x,y),r+4)
    s.blit(pg.transform.scale(globe(b,int(t*7)%240),(2*r,2*r)),(x-r,y-r))
    if b in ("frozen","rogue"):
        for i in range(4):
            d.arc(s,(93,245,214),(x-r*.7,y-r*.91+i*4,1.4*r,.59*r),.38,2.7,2)
    if b=="rainforest" and t%2.6<.18:
        d.lines(s,WHITE,False,[(x-r//2,y-r//2),(x-r//4,y-r//3),(x-r//3,y-r//4),(x,y)],3)
    if b=="isles":
        d.arc(s,GOLD,(x-int(r*1.3),y-r//4,int(2.6*r),r//2),3,6.26,max(2,r//18))

# Same shuttle as Bug Off, projected into the side-scroller's existing footprint.
# The pilot color runs along the engine fairings and outer wings.
ENGINE_OFFSET=10.5
ENGINE_X=-20
FLIGHT_SCALE=1.16

@lru_cache(128)
def shuttle(color,width,height):
    hull=pg.Surface((208,160),pg.SRCALPHA)
    steel=(67,85,114)
    plate=(155,180,198)
    light=(228,240,234)
    ink=(12,17,36)
    amber=(255,164,35)
    glass=(81,235,255)
    for side in (-1,1):
        def panel(c,*points):
            d.polygon(hull,c,[(96+u,80+side*v) for u,v in points])
        def box(c,u,v,w,h):
            hull.fill(c,(96+u,80+side*v-(h if side<0 else 0),w,h))
        # Swept armored wings, tip lamps and identification stripes.
        panel(ink,(-87,76),(-75,12),(59,12),(-41,77))
        panel(steel,(-82,71),(-71,16),(48,16),(-43,73))
        panel(plate,(-48,71),(-10,20),(42,20),(-43,72))
        panel(color,(-76,67),(-53,24),(-40,24),(-60,68))
        box(amber,-69,59,35,6)
        box(ink,-79,67,17,10)
        box((255,67,79) if side<0 else (65,255,142),-76,69,11,5)
        # Exhaust bells, intake vanes and twin armored nacelles.
        box(ink,-88,30,121,25)
        box(ink,-91,33,132,19)
        box(steel,-86,35,9,15)
        box(glass,-87,36,5,12)
        box(plate,-70,33,102,19)
        box(light,28,36,9,12)
        box(steel,-69,47,98,5)
        box(ink,-4,35,30,15)
        for u in range(0,26,7):box(steel,u,36,3,12)
        box(amber,-24,33,13,19)
        box(color,-68,36,40,10)
        box(light,-68,34,33,4)
        # Sealed rear doors, wraparound blue cockpit and center chevron.
        panel(ink,(-90,0),(-90,22),(-37,28),(52,23),(104,9),(110,0))
        panel(plate,(-82,0),(-82,19),(-32,24),(50,19),(99,7),(104,0))
        panel(light,(-40,0),(-15,11),(53,14),(97,6),(104,0))
        panel(steel,(-44,18),(-36,24),(44,17),(27,17))
        panel(ink,(27,0),(15,17),(66,12),(79,0))
        panel((22,111,163),(32,1),(24,13),(64,9),(71,1))
        panel(glass,(52,1),(46,11),(64,9),(71,1))
        panel(amber,(-21,14),(-10,14),(4,0),(-9,0))
        for u in (-46,-38,-30):box(steel,u,3,4,10)
        box(ink,-88,0,39,21)
        box(plate,-82,2,28,15)
        box(amber,-76,18,19,4)
    return pg.transform.scale(hull,(width,height))


def ship(s,x,y,color,t,size=1,*,exhaust=True,history=None):
    if exhaust:
        from flight_art import engine_trails
        # Sample earlier positions so a skipped frame or scene cut never leaves a streak.
        scale=size/FLIGHT_SCALE
        points=[]
        for i in range(21):
            age=i*.016
            px,py=history(age) if history else (x,y)
            drift=3*scale*(sin(t*5-i*.26)-sin(t*5))*i/20
            points.append((px+ENGINE_X*size-age*360*scale,py+drift))
        engine_trails(s,points,color,t,ENGINE_OFFSET*size,scale)

    img=shuttle(tuple(color),round(52*size),round(40*size))
    s.blit(img,(round(x-24*size),round(y-20*size)))

def lift_position(u):
    u=min(1,max(0,u))
    x=480-620*max(0,1-u*3)**2+696*max(0,(u-.64)/.36)**2
    y=151-235*max(0,(u-.64)/.36)**2
    return x,y


def lift_off(s,g,cx,cy):
    u=(g.st_t-2.52)/1.65
    x,y=lift_position(u)
    if .28<u<.63:
        for p in g.alive_players():
            d.line(s,ICE,(x,y),(p.x-cx,p.cy-cy),3)
            d.circle(s,WHITE,(p.x-cx,p.cy-cy),int(41*(u-.28)/.35),3)
    ship(s,x,y,ICE,g.t,2.6,history=lambda age:lift_position(u-age/1.65))


def pane(s,x,y,w,h):
    glass=pg.Surface((w,h),pg.SRCALPHA)
    glass.fill((5,11,31,201))
    s.blit(glass,(x,y))
    d.rect(s,(53,89,119),(x,y,w,h),2)
    for i in (x,x+w-27):s.fill(ICE,(i,y,27,3))

def text(a,s):
    return lambda msg,x,y,n=12,c=WHITE,align="tl":a.r.fonts.text(s,str(msg),n,c,(x,y),align)

def orbit(a,s,b):
    s.blit(stars(4),(0,0))
    name,dist,event=world(a.run,b,a.run.stage)
    if event=="DOUBLE SUN":
        for u in (716,796):d.circle(s,GOLD,(u,110),30)
    if event=="PLASMA VEIL":
        for i in range(54):d.line(s,(75,45,111),(430+i*11,0),(641+i*8,360),3)
    planet(s,b,753,442,302,a.t)
    if event=="ION HALO":d.circle(s,ICE,(753,442),320,3)
    return name,event

def report(a,s):
    g=a.g
    name,event=orbit(a,s,g.biome)
    u=min(1,a.t/2.3)
    def position(age):
        time=max(0,a.t-age)
        progress=min(1,time/2.3)
        return 573+202*progress,441-268*progress+7*sin(time*3)
    ship(s,*position(0),ICE,a.t,1+u,history=position)
    if a.t<.55:return
    f=text(a,s)
    pane(s,32,31,528,470)
    f("EXPEDITION   /   %02d"%a.run.stage,57,56,12,ICE)
    f("MISSION COMPLETE",57,87,24,GOLD)
    f(name+"  /  "+BIOMES[g.biome]["name"],57,130,13)
    f(bosses.NAMES[g.boss_kind]+" DOWN",57,159,11,MUTED)
    f("%02d:%02d"%(int(g.t)//60,int(g.t)%60),523,159,11,WHITE,"tr")
    labels=["ELIMINATIONS","DAMAGE DEALT","ARMOR LOST","ACCURACY","BOSS DAMAGE","PICKUPS","DEATHS","SCORE"]
    for j,label in enumerate(labels):f(label,57,222+29*j,12,MUTED)
    for i in range(a.run.n):
        p=g.players[i]
        z=g.stats[i]
        x=389+133*i
        f("P"+str(i+1),x,193,14,COLORS[p.suit],"tr")
        vals=[z["kills"],round(z["damage"]),z["taken"],str(round(100*z["hits"]/max(1,z["shots"])))+"%",round(z["boss"]),z["pickups"],z["deaths"],p.score-z["start"]]
        for j,v in enumerate(vals):f(v,x,222+29*j,13,GOLD if j==7 else WHITE,"tr")
    f("FIRE   /   DECODE" if getattr(a,"message","") else "FIRE   /   CONTINUE",57,467,12,ICE)
    f("%.1f LY TRAVELED"%(a.distance/10),921,472,13,WHITE,"tr")
    if event:f(event,921,443,12,GOLD,"tr")

def chart(a,s):
    s.blit(stars(4),(0,0))
    f=text(a,s)
    f("NAVIGATION",36,32,25,GOLD)
    f("SELECT DESTINATION   /   %02d"%(a.run.stage+1),38,76,12,ICE)
    paths=[(394,147),(473,280),(355,379),(177,156)]
    beyond.marker(a,s)
    planet(s,a.last_biome,91,280,52,a.t)
    for i,(b,k,m) in enumerate(a.route):
        name,dist,event=world(a.run,b,a.run.stage+1)
        x,y=paths[i] if len(a.route)>1 else (401,280)
        col=GOLD if i==a.route_i else MUTED
        for j in range(1,27):
            u=j/28
            d.circle(s,col,(91+(x-91)*u,280+(y-280)*u),2)
        if i==3 and a.extra=="rift":beyond.rift(s,x,y,a.t)
        elif i==3 and a.extra=="unknown":d.circle(s,INK,(x,y),36)
        else:planet(s,b,x,y,35,a.t)
        if i==3 and a.extra!="archive":name="RIFT" if a.extra=="rift" else "???"
        if i==a.route_i:d.circle(s,col,(x,y),45,2)
        f(name,x,y+48,12,col,"tc")
        if i==3 and a.extra=="archive":f("ARCHIVE",x,y-64,10,ICE,"tc")
    b,k,m=a.route[a.route_i]
    name,dist,event=world(a.run,b,a.run.stage+1)
    pane(s,557,26,373,468)
    if a.route_i==3 and a.extra!="archive":
        beyond.rift(s,744,147,a.t)
        f("GRAVITY WELL" if a.extra=="rift" else "UNREGISTERED",744,255,18,GOLD,"tc")
        f("NO SIGNAL   /   NO SURVEY",744,307,12,WHITE,"tc")
        f("INVESTIGATE" if a.extra=="rift" else "RISK BONUS   +5000",744,380,13,ICE,"tc")
        f("LEFT / RIGHT   SELECT     FIRE   LAUNCH",38,494,11,WHITE)
        return
    planet(s,b,744,147,90,a.t)
    f(name,744,258,20,GOLD,"tc")
    f(BIOMES[b]["name"],744,293,14,WHITE,"tc")
    f(m.upper()+"  /  %.1f LY"%(dist/10),744,325,12,ICE,"tc")
    f("THREAT  "+"+"*min(5,1+(a.run.stage+1)//3+(m=="gauntlet")),744,356,12,WHITE,"tc")
    f("SIGNATURE UNKNOWN" if event and b!="core" else bosses.NAMES[k],744,391,13,GOLD,"tc")
    f(hazards.EVENTS.get(b,("FINAL APPROACH",))[0],744,424,12,MUTED,"tc")
    f(event or "ORBIT STABLE",744,456,11,ICE,"tc")
    f("LEFT / RIGHT   SELECT     FIRE   LAUNCH",38,494,11,WHITE)

def logbook(a,s):
    s.blit(stars(4),(0,0))
    f=text(a,s)
    page=list(PAGES)[a.log_i]
    keys=PAGES[page]
    seen=a.store.log.get(page,[])
    f("EXPEDITION LOG",41,34,24,GOLD)
    f("%.1f LY    %d SORTIES SURVIVED"%(a.store.log.get("distance",0)/10,a.store.log.get("survived",0)),913,42,12,WHITE,"tr")
    for i,k in enumerate(PAGES):
        pane(s,34,101+37*i,239,34)
        f(k,51,112+i*37,11,GOLD if a.log_i==i else MUTED)
    pane(s,296,101,628,375)
    f(page+"   %d / %d"%(len(set(keys)&set(seen)),len(keys)),321,122,14,ICE)
    for i,k in enumerate(keys):
        x,y=317+i//12*199,157+i%12*25
        name=BIOMES[k]["name"] if page=="PLANETS" else bosses.NAMES.get(k,k.upper())
        if page=="THE CHOIR":
            line=dict(beyond.LORE).get(k,beyond.ENDING)
            f(line if k in seen else "???",x,172+41*i,11,WHITE if k in seen else MUTED)
        else:f(name if k in seen else "???",x,y,10,WHITE if k in seen else MUTED)
    f("UP / DOWN   CATEGORIES      BACK   RETURN",36,499,11,WHITE)

def signal(a,s):
    s.blit(stars(3),(0,0))
    f=text(a,s)
    for j in range(5):
        d.circle(s,(41,87,114),(222,260),int((j*50+a.t*61)%250),2)
    ship(s,222,260,ICE,a.t,2)
    pane(s,392,82,523,364)
    f("DISTRESS SIGNAL",421,117,22,GOLD)
    f(("HULL INTACT   /   CREW MISSING","BIO-SCANS DETECT ONE LAB","OXYGEN RESERVE   04 MIN","MULTIPLE HOSTILES DETECTED","SIGNAL AGE   847 YEARS","MASSIVE LIFE SIGN")[a.signal_i],421,254,10,MUTED)
    f(SIGNALS[a.signal_i],421,180,17,ICE)
    f(REWARDS[a.signal_i],421,224,12)
    for i,k in enumerate(("INVESTIGATE","CONTINUE")):
        f(("> " if i==a.choice else "  ")+k,421,295+i*46,16,GOLD if i==a.choice else MUTED)
    f("UP / DOWN    FIRE TO CONFIRM",421,407,10)

def travel(a,s):
    b,k,m=a.route[a.route_i]
    s.blit(stars(4),(0,0))
    u=min(1,a.t/2.75)
    planet(s,b,760,260,round(41+251*u*u),a.t)
    def position(age):
        progress=min(1,max(0,(a.t-age)/2.75))
        return 80+616*progress,271+42*sin(progress*pi)
    ship(s,*position(0),ICE,a.t,2.4-2*u,history=position)
    f=text(a,s)
    f("INBOUND   /   "+world(a.run,b,a.run.stage+1)[0],41,43,17,GOLD)
    f(BIOMES[b]["name"],41,81,13,WHITE)
    f(a.reward,41,469,13,ICE)
    f("FIRE   SKIP",918,497,10,MUTED,"tr")
