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


def wading(g,p):
    return (g.theme["name"]=="OCEANIC" and
            ocean_cell(int(p.x)//TILE,int(p.y)//TILE,flood_active(g))=="water")
