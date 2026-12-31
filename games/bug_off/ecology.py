"""Local terrain hazards. Distances use the same world coordinates as the renderer."""
import math
import random

TILE = 64
BITE_RADIUS = 54
ARC_RADIUS = 26


def ocean_cell(tx,ty,flood):
    # Islands are separated by wadeable channels. Keep the central causeways dry.
    u,v = tx%8,ty%8
    water = (0,1,2,7) if flood else (0,1)
    if u in water and v==5:
        return "horizontal"
    if v in water and u==5:
        return "vertical"
    if u in water or v in water:
        return "water"
    return "island"


def flood_active(g):
    return g.weather.kind=="flood" and g.weather.phase=="active"


def plants(g):
    if g.theme["name"]!="OVERGROWTH":
        return []
    rng = random.Random(g.seed ^ 72871)
    sites = []
    for x0 in range(0,g.W-200,270):
        for y0 in range(0,g.H-200,270):
            x,y = x0+rng.randint(70,200),y0+rng.randint(70,200)
            if g.in_rock(x,y,29) or math.dist(g.start,(x,y))<210 or math.dist(g.ex,(x,y))<210:
                continue
            if any(math.hypot(x-o.x,y-o.y)<98 for o in g.objs):
                continue
            # Neighboring plant cells already guarantee 140px separation.
            if not g.scenery_clear(x,y,29):
                continue
            sites.append([x,y,"idle",0])
    return sites


def update_plants(g,dt):
    if not g.plants:
        return
    live = [p for p in g.players if p.alive and not p.hack and not p.pod]
    for plant in g.plants:
        x,y,state,left = plant
        if state=="idle":
            if any(math.hypot(p.x-x,p.y-y)<BITE_RADIUS for p in live):
                plant[2:] = ["warning",.94]
                g.snd("alert",x,y,.55)
        elif left>dt:
            plant[3] -= dt
        elif state=="warning":
            for p in live:
                if math.hypot(p.x-x,p.y-y)<BITE_RADIUS:
                    g.hurt_player(p,17,hazard=True)
            g.snd("bite",x,y,.8)
            plant[2:] = ["closed",3.]
        else:
            plant[2:] = ["idle",0]


def ponds(g):
    rng = random.Random(g.seed ^ 98653)
    pools = []
    for j in range(235,g.H-150,480):
        for i in range(235,g.W-150,530):
            x,y = i+rng.randint(-60,60),j+rng.randint(-65,65)
            a,b = rng.choice(((148,94),(115,80),(177,109)))
            if any(math.dist((x,y),pt)<a+112 for pt in [g.start,g.ex]+[(u,v) for u,v,_ in g.exclude[2:]]):
                continue
            pools.append((x,y,a,b))
    return pools


def shoreline(angle,a):
    return .875+.08*math.sin(angle*3+a)+.045*math.cos(angle*5-a)


def in_pond(g,x,y,r=0):
    for u,v,a,b in g.ponds:
        if abs(x-u)>a+r or abs(y-v)>b+r:
            continue
        dx,dy = (x-u)/a,(y-v)/b
        # Keep hard cover clear of the entire shoreline envelope.
        if r or math.hypot(dx,dy)<=shoreline(math.atan2(dy,dx),a):
            return True
    return False


def wading(g,p):
    for kind,x,y,_ in getattr(g,"changes",()):
        if kind=="bridge" and abs(x-p.x)<128 and abs(y-p.y)<32:return False
        if kind in ("terra","pumps") and (p.x-x)**2+(p.y-y)**2<180**2:return False
    if g.theme["name"] in ("RAINMIRE","TEMPEST"):
        return in_pond(g,p.x,p.y)
    return (g.theme["name"] in ("OCEANIC","CORALLIA") and
            ocean_cell(int(p.x)//TILE,int(p.y)//TILE,flood_active(g))=="water")
