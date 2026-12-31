"""Planet records and shared field simulation. Coordinates are stored as map fractions."""
import math
import biosphere
import heapq

TITLES={
"orbital":"ORBITAL STRIKE","titan":"BURIED TITAN","evac":"EVACUATION","hunt":"GREAT HUNT",
"train":"TRAIN HEIST","terra":"TERRAFORM","portal":"ANCIENT GATE","demo":"DEMOLITION",
"orbitalgun":"ORBITAL GUN","blackout":"BLACKOUT","bones":"FOSSIL DIG","satellite":"SKYFALL"}
HINTS=[
"MARK THREE TARGETS AND AUTHORIZE THE STRIKE","REPAIR LEGS, WEAPONS AND CORE",
"ESCORT THE COLONIES TO THEIR SHUTTLES","FOLLOW THE PRINTS AND HUNT THE BEAST",
"DISABLE THE TRAIN AND RAID THE CARGO","START THE THREE CLIMATE STATIONS",
"RETURN THREE RELICS AND SEAL THE GATE","DELIVER THE CHARGE THEN ESCAPE THE BLAST",
"BREAK THE SHIELDS AND SABOTAGE THE GUN","RESTART GENERATORS TO RESTORE THE LIGHTS",
"EXCAVATE AND SCAN THE GIANT SKELETON","CLEAR THE IMPACT ZONE AND RECOVER THE CORE"]
COLORS=[(255,125,64),(98,238,255),(95,251,184),(255,184,66),(230,187,107),(107,253,131),
        (218,130,255),(255,97,83),(255,151,95),(164,201,255),(254,222,164),(131,221,255)]
MISSIONS={k:(TITLES[k],h,c) for k,h,c in zip(TITLES,HINTS,COLORS)}
LANDMARKS={"botrun","bombing","lander","bridge","power","grid","fuel","rover","reactor","district","heaters","pumps",
 "artillery","drill","breach","dishes","eggs","specimen","scientists","pipeline","recorder",
 "rescue","nests","towers","samples","upload","charges","temple","roots","vents",*MISSIONS}


def setup(g):
    g.changes=[]
    g.tracers=[]
    g.defense_timer=0
    g.world=g.history.setdefault(g.theme["name"],{"name":g.pname,"sites":[]})
    g.pname=g.world["name"]
    for kind,u,v in g.world["sites"]:
        if kind in LANDMARKS:
            g.changes.append((kind,u*g.W,v*g.H,-100.))


def complete(g,o):
    k=o.kind
    if k not in LANDMARKS:return
    x,y=getattr(o,"monument",(o.x,o.y))
    if k=="fuel":x,y=o.depot
    if k in ("scientists","recorder"):x,y=g.ex
    if k=="artillery":y-=180
    if k=="power":x,y=o.center
    sites=[(x,y)]
    if k in ("nests","towers"):sites=[(e.x,e.y) for e in o.nests]
    if k in ("terra","breach","district","blackout","vents","heaters"):sites=o.sites
    for x,y in sites:
        g.changes.append((k,x,y,g.t))
        g.world["sites"].append([k,x/g.W,y/g.H])
    g.save_world()



def block(g,p,old):
    # Old landmarks keep their local gorge. The active fault spans the planet.
    crossings=[(o.start,o.done or (g.secrets.waiting and g.secrets.target is o)) for o in g.objs if o.kind=="bridge"]
    crossings.extend((pt,True) for pt in g.restored_gaps)
    for (x,y),built in crossings:
        dx,dy=p.x-x,p.y-y
        if abs(dx)<115 and ((x,y) not in g.restored_gaps or abs(dy)<272) and not (built and abs(dy)<31):
            if abs(old[0]-x)>=115:
                p.x=old[0]
                p.vx=0
            elif ((x,y) in g.restored_gaps and abs(old[1]-y)>=272) or built and abs(old[1]-y)<31:
                p.y=old[1]
                p.vy=0
            else:
                p.x=x+(116 if dx>=0 else -116)


def route(g,start,dest=None):
    # Eight-way A* shared by the rover and the Great Hunt.
    step=48
    def cell(pt):return tuple(round(v/step) for v in pt)
    def pos(c):return c[0]*step,c[1]*step
    first=cell(start)
    if dest is None:
        dest=max([(180,230),(g.W-180,230),(180,g.H-230),(g.W-180,g.H-230)],key=lambda p:math.dist(start,p))
    goal=cell(dest)
    opened=[(0,first)]
    prev={first:None}
    costs={first:0}
    best=first
    gaps=g.gorges
    while opened:
        _,cur=heapq.heappop(opened)
        if math.dist(cur,goal)<math.dist(best,goal):best=cur
        if math.dist(cur,goal)<2:break
        for dx,dy in ((0,1),(1,0),(-1,0),(0,-1),(1,1),(-1,1),(1,-1),(-1,-1)):
            nxt=cur[0]+dx,cur[1]+dy
            x,y=pos(nxt)
            cost=costs[cur]+math.hypot(dx,dy)
            if cost>=costs.get(nxt,1e9) or not (58<x<g.W-58 and 58<y<g.H-58):continue
            if g.in_rock(x,y,38) or any(abs(x-u)<148 and (g.cut==(u,v) or abs(y-v)<320) for u,v in gaps):continue
            costs[nxt],prev[nxt]=cost,cur
            heapq.heappush(opened,(cost+math.dist(nxt,goal),nxt))
    path=[]
    while best!=first:
        path.append(pos(best))
        best=prev[best]
    return list(reversed(path))


def shoot(g,x,y,radius,damage):
    candidates=[e for e in g.enemies if not e.dead and e.kind in ("crawler","spitter","brute","bomber","flyer",*biosphere.SPEC)
                and math.hypot(e.x-x,e.y-y)<radius]
    if candidates:
        e=min(candidates,key=lambda a:math.hypot(a.x-x,a.y-y))
        g.tracers.append((x,y,e.x,e.y,g.t))
        g.dmg_enemy(e,damage)
        g.snd("beep",x,y,.25)


def update(g,dt):
    g.tracers=[a for a in g.tracers if g.t-a[-1]<.15]
    g.defense_timer-=dt
    if g.defense_timer>0:return
    g.defense_timer=.7
    for k,x,y,t in g.changes:
        if k in ("power","grid","titan","reactor") and any(math.hypot(p.x-x,p.y-y)<580 for p in g.alive_players()):
            if k=="titan":
                age=max(0,g.t-t)
                x+=130*math.sin(age*.36)
                y+=95*math.sin(age*.72)
            shoot(g,x,y,390,45 if k=="titan" else 18)
    for o in g.objs:
        if o.kind=="rover" and o.active and not o.done:shoot(g,o.x,o.y,246,14)
