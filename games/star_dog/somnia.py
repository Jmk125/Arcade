"""The Somnia chart and campaign checkpoint."""
import math,random
from functools import lru_cache
import pygame as pg
import dreams,view,flight_art,dream_mesh,sortie_art
from rules import MISSIONS

D=pg.draw
GOLD=(255,212,93)
ICE=(103,231,255)
WHITE=(244,247,255)
COLORS=((53,161,246),(111,202,245),(155,101,83),(181,38,47),(58,164,139),
        (80,96,143),(101,52,169),(150,61,139),(46,124,221),(75,51,151),(54,66,90),(31,106,174),(200,104,44),(95,40,148),(255,143,47))
LAND=((104,207,89),WHITE,(234,175,117),(255,162,37),(236,195,109),ICE,
      (255,134,167),(255,194,73),WHITE,(255,66,170),(203,167,122),(123,233,253),(255,210,110),(255,94,184),(255,247,140))

def unlocked(app):
    return set(range(13)).issubset(app.save_data.get("cleared",[]))

def complete(app):
    data=app.save_data
    done=data.setdefault("cleared",[])
    if app.stage not in done:
        done.append(app.stage)
    data["port"]=app.stage
    if app.stage==13:data["whiskers"]=True
    data.setdefault("records",{})[str(app.stage)]=[app.world.score,app.world.kills]
    for p in app.world.players:
        data.setdefault("lasers",{})[p.who]=p.level
    app.save()

def next_planet(app):
    done=app.save_data.get("cleared",[])
    count=14 if unlocked(app) else 13
    port=app.save_data.get("port",0)
    for offset in range(1 if port in done else 0,count+1):
        candidate=(port+offset)%count
        if candidate not in done:return candidate
    return (port+1)%count


def navigate(index,hit,count):
    if hit["left"]!=hit["right"]:
        return (index+1 if hit["right"] else index-1)%count
    if hit["up"]!=hit["down"]:
        return min((index+7)%14,count-1)
    return index


def update(app,dt):
    hit=app.controls.pressed
    if app.jump:
        app.jump+=dt
        if app.jump>=1.55 or hit["start"]:
            app.jump=0
            app.stage=app.i
            app.select_mission()
    elif hit["bomb"]:
        app.go("title")
    elif hit["fire"] or hit["start"]:
        app.jump=.001
        app.audio.play("ring")
    else:
        index=navigate(app.i,hit,14 if unlocked(app) else 13)
        if index!=app.i:
            app.i=index
            app.audio.play("menu")

@lru_cache(None)
def globe(i,r):
    s=pg.Surface((2*r+1,2*r+1),pg.SRCALPHA)
    for x in range(-r,r+1):
        for y in range(-r,r+1):
            if x*x+y*y>r*r:
                continue
            a,b=x/r,y/r
            z=math.sqrt(max(0,1-a*a-b*b))
            u=math.atan2(a,z)
            longitude=u+i*1.31
            f=math.sin(8*longitude+5*b)+math.sin(16*b-4*longitude)+.5*math.cos(34*b+7*longitude)
            if i in (8,11):
                f=math.sin(19*b+2*u+math.sin(4*u))+math.cos(38*b-u)
            elif i in (2,10):
                f=math.sin(12*longitude+6*b)*math.cos(17*b-u)+.38*math.sin(27*u+22*b)
            elif i==3:
                f=1-3*abs(f)
            elif i==13:
                f=math.sin(17*math.hypot(a,b)+3*math.atan2(b,a))
            col=LAND[i] if f>.45 or i==1 and abs(b)>.65 else COLORS[i]
            shade=.42+.51*z-.48*a-.4*b
            col=view.mix((17,12,48),col,shade if i!=-1 else .98)
            s.set_at((x+r,y+r),view.mix(col,WHITE,max(0,1-z*3)*.64))
    return s

@lru_cache(None)
def space(sun=True):
    s=pg.Surface((480,270))
    rng=random.Random(912)
    s.fill((7,10,34))
    for j in range(160):
        x=rng.randrange(480)
        y=int(185-x*.35+rng.gauss(0,26))
        D.circle(s,(17,20,53) if j<90 else (27,24,69),(x,y),rng.randint(6,27))
    for j in range(520):
        x,y=rng.randrange(480),rng.randrange(270)
        s.set_at((x,y),rng.choice((WHITE,(79,105,162),ICE)))
    if not sun:return s
    for r in range(37,17,-1):
        D.circle(s,view.mix((28,19,61),(206,78,44),((37-r)/20)**2),(158,136),r)
    s.blit(globe(-1,17),(141,119))
    return s

def draw(app):
    s=app.screen
    s.blit(space(False),(0,0))
    t,i=app.t,app.i
    done=app.save_data.get("cleared",[])
    points=[(45+65*(j%7),141+63*(j//7)) for j in range(14)]
    s.fill((6,11,31),(0,0,480,27))
    app.text("SOMNIA SYSTEM",22,GOLD,(13,14),"midleft")
    app.text("%02d / 14  CLEAR"%len(done),16,ICE,(466,14),"midright")
    app.panel((8,31,464,80),194)
    # The header is a close-up. Planet positions below never drift.
    center=(56,71)
    D.circle(s,view.mix(COLORS[i],ICE,.48),center,34)
    s.blit(globe(i,33),(23,38))
    if i in (2,5,7):D.arc(s,GOLD,(12,60,89,22),math.pi,math.tau,3)
    name,boss,goal=dreams.STAGES[i]
    status="CLEARED" if i in done else "DISTRESS SIGNAL"
    if i in MISSIONS:
        level=MISSIONS[i]
        data=app.save_data.get(level.key(app.pilots))
        if data:
            status="CHECKPOINT"
            goal="Resume at "+level.NAMES[data["section"]]
    app.text("%02d  %s"%(i+1,name),22,WHITE,(106,47),"midleft")
    app.text(boss,16,GOLD,(106,66),"midleft")
    app.wrap(goal,16,(178,211,248),106,76,251)
    cam=view.Camera()
    cam.x,cam.y,cam.z=-166,-59,-300
    model=dream_mesh.satellite() if i%2 else sortie_art.cruiser()
    view.draw_model(s,cam,model,0,3*math.sin(t),0,yaw=(.83 if i%2 else -.82)+.15*math.sin(t*.5),
                    roll=-.32,pitch=.14,scale=1 if i%2 else .83)
    app.text(status,16,ICE if i in done or status=="CHECKPOINT" else (255,148,137),(410,99))
    for j,(x,y) in enumerate(points):
        if j==13 and not unlocked(app):
            D.circle(s,(23,23,53),(x,y),16)
            D.circle(s,(84,82,135),(x,y),16,1)
            D.circle(s,(154,155,199),(x,y-4),5,2)
            s.fill((154,155,199),(x-7,y-3,15,10))
            s.fill((23,23,53),(x,y,2,4))
            app.text("LOCK",16,(154,155,199),(x,y+24))
            continue
        r=18 if j==i else 15
        if j==i:
            D.circle(s,(26,56,91),(x,y),23)
            D.circle(s,ICE,(x,y),21,2)
            for side in (-1,1):
                u=x+side*(25+round(math.sin(t*5)))
                D.polygon(s,WHITE,[(u,y),(u+side*5,y-4),(u+side*5,y+4)])
        s.blit(globe(j,r),(x-r,y-r))
        if j in (2,5,7):D.arc(s,LAND[j],(x-r-6,y-5,2*r+12,11),math.pi,math.tau,2)
        if j in done:
            D.circle(s,(8,15,36),(x+12,y-10),7)
            D.lines(s,GOLD,False,[(x+8,y-10),(x+11,y-7),(x+16,y-13)],2)
        app.text("%02d"%(j+1),16,ICE if i==j else GOLD if j in done else WHITE,(x,y+26))
    s.fill((6,11,31),(0,244,480,26))
    app.text("D-PAD  SELECT       A  LAUNCH       B  BACK",18,WHITE,(240,257))
    if not app.jump:return
    f=min(1,app.jump/1.45)
    x,y=points[app.save_data.get("port",0)]
    u,v=points[i]
    a=x*(1-f)+u*f
    b=y*(1-f)+v*f-40*math.sin(math.pi*f)
    cam=view.Camera()
    cam.x,cam.y,cam.z=240-a,b-135,-300
    view.draw_model(s,cam,app.ships[app.pilots[0]],0,0,0,roll=.45,yaw=t*2,scale=1.8+4*f**6)
    if f>.85:
        veil=pg.Surface(s.get_size())
        veil.fill(WHITE)
        veil.set_alpha(int(255*(f-.85)/.15))
        s.blit(veil,(0,0))

def victory(app):
    """Departure over the cleared world, before returning to the chart."""
    s,w,t=app.screen,app.world,app.t
    s.blit(space(),(0,0))
    for j in range(60):
        x=(j*113-t*(8+j%5*9))%480
        y=(j*97+t*(2+j%5))%270
        D.line(s,(137,164,221),(x,y),(x+j%4,y))
    center=(426,232+round(3*math.sin(t*.34)))
    for r in range(146,125,-1):
        D.circle(s,view.mix((12,16,43),COLORS[app.stage],((146-r)/20)**2),center,r)
    D.circle(s,ICE,center,127)
    s.blit(pg.transform.scale(globe(app.stage,63),(252,252)),(center[0]-126,center[1]-126))
    cam=view.Camera()
    for j,p in reversed(list(enumerate(w.players))):
        if not p.lives:continue
        z=5+18*j+2*math.sin(t*.7)
        x=(14 if not j else 16)+1.6*math.sin(t*.89+j)
        y=27+j*7+.75*math.sin(t*1.7+j)
        yaw=.92+.13*math.sin(t*.62)
        roll=-.29+.2*math.sin(t*1.3+j)
        view.draw_model(s,cam,app.ships[p.who],x,y,z,yaw=yaw,pitch=.24,roll=roll)
        flight_art.jets(s,cam,x,y,z,roll,yaw,.24,t,True)
    app.panel((12,12,249,165),208)
    app.text("MISSION CLEAR",40,GOLD,(136,37))
    app.text(dreams.STAGES[app.stage][0],18,ICE,(136,62))
    D.line(s,(67,113,159),(27,76),(246,76))
    for j,(label,value) in enumerate((
        ("NEW BEST" if app.record else "SCORE",f"{w.score:06d}"),
        ("TAKEDOWNS",str(w.kills)),
        ("WINGMEN",f"{sum(w.wingmen.values())} / {len(w.wingmen)}"),
        ("SYSTEM",f"{len(app.save_data.get('cleared',[]))} / {len(dreams.STAGES)}"))):
        app.text(label,18,WHITE,(29,91+j*18),"midleft")
        app.text(value,22,GOLD if j==0 else ICE,(243,91+j*18),"midright")
    app.text("   /   ".join(p.who.upper()+"  x"+str(p.lives) for p in w.players),16,WHITE,(136,163))
    app.panel((140,184,200,66),207)
    app.options(app.end_options(),198)
