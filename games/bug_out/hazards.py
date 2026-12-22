"""Stage weather. Simulation uses world coordinates and a separate random stream."""
import math
import random
from functools import lru_cache
import pygame as pg
from defs import CW, CH, TILE, ONEWAY

EVENTS = {
    "hollow":("IMPACT TREMORS","AVOID FALLING ROCKS"),
    "rogue":("GEOTHERMAL VENTS","LEAVE THE MARKED VENTS"),
    "fracture":("GRAVITY SURGE","WATCH THE DEBRIS"),
    "array":("SOLAR FLARE","GET BELOW CYAN PLATFORMS"),
    "archive":("MEMORY STORM","EVADE ECHOES"),
    "rainforest": ("CANOPY STRIKES","DODGE THE LIGHTNING"),
    "isles": ("JET STREAM","CROUCH TO BRACE"),
    "jungle": ("THUNDERSTORM","DODGE THE LIGHTNING"),
    "cavern": ("CAVE-IN","WATCH FOR FALLING ROCKS"),
    "frozen": ("BLIZZARD","CROUCH TO BRACE"),
    "magma": ("METEOR SHOWER","AVOID THE IMPACT ZONES"),
    "hive": ("SPORE BLOOM","LEAVE THE GREEN RINGS"),
    "wreck": ("POWER SURGE","AVOID THE LIVE COLUMNS"),
    "ruins": ("SANDSTORM","CROUCH TO BRACE"),
    "abyss": ("TIDAL CURRENT","CROUCH TO BRACE"),
}
WIND = ("isles","frozen","ruins","abyss")
COLUMN = ("rainforest","jungle","wreck")
TINT = {"rainforest":(126,253,216),"isles":(253,198,255),"jungle":(119,218,255),"wreck":(233,151,255),"hive":(168,255,85),
        "magma":(255,130,49),"cavern":(245,193,117),"abyss":(86,239,237),
        "frozen":(198,229,255),"ruins":(255,206,123)}
for key in ("hollow","rogue","fracture","array","archive"):
    TINT[key]={"hollow":(236,196,146),"rogue":(88,255,189),"fracture":(255,146,65),
               "array":(255,226,151),"archive":(188,134,255)}[key]
WARNING = 4.
LEAD = 1.6


class Weather:
    def __init__(self,biome,seed,stage):
        self.kind = biome
        self.rng = random.Random(seed ^ (stage*7019))
        self.phase = "clear"
        self.left = self.rng.uniform(28,42)
        self.direction = 1
        self.strikes = []
        self.cool = 0
        self.age = 0

    def push(self,p,lock):
        if self.phase!="active" or self.kind not in WIND or not p.ground or p.prone or lock:
            return 0
        # No midair drift. Preserve the jump distances used by the level generator.
        return self.direction*(32+24*math.sin(self.age*3))

    def update(self,g,dt):
        if self.kind not in EVENTS or g.state!="play":
            self.phase = "clear"
            self.strikes.clear()
            return
        if self.phase=="clear" and getattr(g,"irradiated",False):
            self.left = min(22,self.left)
        self.left -= dt
        if self.left<=0:
            if self.phase=="clear":
                self.phase,self.left = "warning",WARNING
                self.direction = self.rng.choice((-1,1))
                g.sfx("warning",.65)
            elif self.phase=="warning":
                self.phase,self.left = "active",self.rng.uniform(7,10)
                self.age = self.cool = 0
                return
            else:
                self.phase,self.left = "clear",self.rng.uniform(55,85)
                self.strikes.clear()
        if self.phase!="active":
            return
        self.age += dt
        if self.kind in WIND:
            return
        self.cool -= dt
        live = g.alive_players()
        if self.cool<=0 and live and self.left>LEAD+.4:
            p = self.rng.choice(live)
            x = p.x+max(-95,min(95,p.vx*.5))
            self.strikes.append([x,p.cy,LEAD])
            self.cool = self.rng.uniform(1.95,2.65)
            g.sfx("warning",.32)
        for strike in self.strikes[:]:
            x,y,left = strike
            strike[2] -= dt
            if left>0>=strike[2]:
                for p in live:
                    hit = abs(p.x-x)<=32 if self.kind in COLUMN else math.hypot(p.x-x,p.cy-y)<=50
                    if self.kind=="array":
                        from deep import sheltered
                        hit=not sheltered(g,p)
                    if hit:
                        g.hurt_player(p)
                if self.kind=="hollow":g.shake=.42
                if self.kind!="array":g.spark(x,y,TINT[self.kind],14)
                g.sfx("boom_s",.6)
            if strike[2]<-.32:
                self.strikes.remove(strike)


@lru_cache(None)
def veil(kind):
    s = pg.Surface((CW,CH))
    s.fill(TINT[kind])
    s.set_alpha(65 if kind!="abyss" else 32)
    return s


def draw_sun(s,g):
    from deep import sun_stop,sheltered
    w = g.weather
    left = w.strikes[0][2] if w.strikes else LEAD
    pulse = left <= 0
    gold = (255,231,146)
    cyan = (90,255,239)
    for col in range(int(g.cam_x//TILE),min(g.lv.w,int(g.cam_x//TILE)+CW//TILE+2)):
        world_y = sun_stop(g.lv,col)
        x,y = col*TILE-round(g.cam_x),world_y-round(g.cam_y)
        if g.lv.tile(col,world_y//TILE)==ONEWAY:
            s.fill(cyan,(x,y+7,TILE,3))
            pg.draw.lines(s,cyan,False,[(x+10,y+14),(x+16,y+19),(x+22,y+14)],2)
        if y<=0:
            continue
        if pulse:
            s.blit(veil("array"),(x,0),(0,0,TILE,min(CH,y)))
        if w.strikes:
            end = min(y,round(CH*(1-max(0,left)/LEAD)))
            for dx in (6,22):
                s.fill(gold,(x+dx,0,3 if pulse else 1,end))
            s.fill(gold,(x,end-3,TILE,3))
    for p in g.alive_players():
        x,y = round(p.x-g.cam_x),round(p.y-g.cam_y)-53
        pg.draw.circle(s,(11,15,35),(x,y),11)
        if sheltered(g,p):
            pg.draw.lines(s,cyan,True,[(x-8,y-6),(x+8,y-6),(x+6,y+3),(x,y+8),(x-6,y+3)],2)
        else:
            s.fill(gold,(x-2,y-8,4,10))
            s.fill(gold,(x-2,y+5,4,4))


def draw(s,g):
    w = g.weather
    if w.kind=="array" and w.phase!="clear":
        draw_sun(s,g)
        return
    if w.phase!="active":
        return
    kind = w.kind
    color = TINT[kind]
    d = pg.draw
    t = w.age
    if kind in WIND:
        s.blit(veil(kind),(0,0))
        for i in range(105):
            x = (i*317+int(t*w.direction*(260+31*(i%7))))%CW
            y = (i*73+int(t*(121 if kind=="frozen" else 17)))%CH
            if kind=="abyss":
                d.circle(s,color,(x,y),2+i%5,1)
            else:
                d.line(s,color,(x,y),(x+w.direction*(7 if kind=="frozen" else 23),y+(3 if kind=="frozen" else 1)),2)
    elif kind=="jungle":
        for i in range(75):
            x,y = (i*313-int(t*120))%CW,(i*53+int(t*490))%CH
            d.line(s,color,(x,y),(x-3,y+12))
    for x,y,left in w.strikes:
        x,y = round(x-g.cam_x),round(y-g.cam_y)
        u = max(0,left/LEAD)
        if kind=="rogue" and left<=0:
            for j in range(13):
                d.circle(s,color,(x+33*math.sin(j*3),y+33-j*11),9)
        if kind in COLUMN:
            for side in (-1,1):
                a = x+side*32
                for v in range(0,CH,24):
                    d.line(s,color,(a,v),(a,v+13),3)
                d.line(s,color,(x+side*32*u,0),(x+side*32*u,CH),1)
            if left<=0:
                for j in (-18,0,18):
                    pts = [(x+j+int(11*math.sin(v*17+t*42)),v) for v in range(0,CH+20,18)]
                    d.lines(s,color,False,pts,9)
                    d.lines(s,(255,255,248),False,pts,3)
        else:
            d.circle(s,(23,13,34),(x,y),52,5)
            d.circle(s,color,(x,y),50,3)
            d.circle(s,color,(x,y),int(50*u if left>0 else 50+left*130),3)
            if kind=="hive":
                for i in range(12):
                    a = i*math.pi/6+t
                    d.circle(s,color,(x+38*math.cos(a),y+38*math.sin(a)),4)
            elif left>0:
                v = int(y-(y+42)*u)
                d.line(s,color,(x,v),(x,v-44),12)
                d.circle(s,(23,13,34),(x,v),16)
                d.circle(s,color,(x,v),13)
                d.circle(s,(115,65,47),(x+3,v-3),9)
        if left>0:
            d.polygon(s,(255,210,66),[(x-9,y-71),(x+9,y-71),(x,y-58)])


def banner(s,g,fonts):
    w = g.weather
    if w.phase=="clear":
        return
    name,tip = EVENTS[w.kind]
    if w.kind in WIND:
        name += "  >>>" if w.direction>0 else "  <<<"
    if w.phase=="warning":
        text = f"{name} IN {math.ceil(w.left)}s   /   {tip}"
        size = 12
    else:
        text = f"{name}   {math.ceil(w.left)}s"
        if w.kind=="array":
            text += "   /   " + tip
        size = 10
    width = len(text)*size+50
    box = pg.Rect((CW-width)//2,66,width,26)
    s.fill((11,15,35),box)
    pg.draw.rect(s,TINT[w.kind],box,2)
    fonts.text(s,text,size,(255,226,105),box.center,"mc")
