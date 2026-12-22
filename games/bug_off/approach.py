"""The squad's approach to the next planet and the upgrade draft."""
import math
import random
import pygame as pg

import game as G
import troopers
import landscapes
from debrief import BIOMES, terrain, mix
from title import ICE, GOLD, WHITE, MUTED, INK
from weather import FORECAST

GREEN = (108, 247, 164)
CORAL = (255, 122, 82)
VIOLET = (197, 149, 255)
ACCENT = dict(fins=ICE, anchors=ICE, visor=ICE, plating=CORAL, speed=GREEN, health=GREEN,
              damage=CORAL, rate=CORAL, ammo=GOLD, nades=CORAL, cache=GOLD,
              regen=GREEN, armor=VIOLET, luck=VIOLET, reinf=GREEN, scanner=ICE)


def badge(key):
    """Each icon is built on a 20-pixel grid, then scaled with nearest sampling."""
    s = pg.Surface((20,20),pg.SRCALPHA)
    accent = ACCENT[key]
    low = mix(INK,accent,.47)
    d = pg.draw

    def box(x,y,w,h,color):
        s.fill(color,(x,y,w,h))

    def poly(color,*pts):
        d.polygon(s,color,pts)

    def plus(x,y,col):
        box(x-1,y-3,3,7,col)
        box(x-3,y-1,7,3,col)

    if key=="fins":
        for x in (2,11):
            poly(accent,(x,2),(x+6,2),(x+4,16),(x+1,16))
            box(x+2,4,1,6,WHITE)
            box(x+1,12,4,4,low)
            box(x+2,13,2,2,INK)
        box(1,17,17,1,WHITE)
    elif key in ("speed","anchors"):
        poly(accent,(7,3),(16,3),(13,12),(17,14),(17,16),(4,16))
        box(4,16,14,2,low)
        box(7,3,10,2,WHITE)
        for j in range(3):
            box(9-j,7+j*2,5,1,low)
        if key=="speed":
            for j in range(3):
                box(2-j,6+3*j,4,1,WHITE)
        else:
            for x in (4,10,15):
                box(x,17,3,2,WHITE)
    elif key=="visor":
        box(1,5,18,10,low)
        box(2,6,16,7,accent)
        box(3,7,14,5,INK)
        for x in (6,13):
            d.circle(s,accent,(x,9),3)
            d.circle(s,INK,(x,9),2)
            box(x-1,8,2,2,WHITE)
        box(8,14,4,2,INK)
    elif key in ("armor","plating"):
        poly(accent,(2,4),(10,1),(17,4),(16,13),(10,18),(3,13))
        poly(low,(10,2),(17,4),(16,13),(10,18))
        poly(INK,(5,6),(10,4),(14,6),(14,12),(10,15),(5,12))
        if key=="plating":
            poly(CORAL,(7,12),(7,8),(9,9),(11,5),(13,11),(10,14))
            box(9,10,2,3,GOLD)
        else:
            for x in (7,11):
                box(x,7,2,5,WHITE)
            box(9,6,2,8,accent)
    elif key=="health":
        poly(accent,(1,6),(4,3),(7,3),(10,6),(13,3),(16,3),(19,6),(19,10),(10,18),(1,10))
        poly(low,(3,11),(10,15),(17,11),(10,18))
        plus(10,9,WHITE)
    elif key in ("damage","ammo"):
        for x in ([3,8,13] if key=="ammo" else [8]):
            box(x,7,4,9,accent)
            box(x,7,1,8,WHITE)
            box(x,12,4,2,low)
            box(x,17,4,1,WHITE)
            poly(GOLD,(x,6),(x+1,2),(x+2,2),(x+3,6))
        if key=="damage":
            for x in (3,14):
                box(x,8,2,6,GOLD)
                box(x+1,5,1,3,CORAL)
    elif key=="rate":
        for x,col in [(1,low),(7,accent),(13,WHITE)]:
            poly(col,(x,3),(x+5,9),(x,16),(x,12),(x+2,9),(x,7))
    elif key=="nades":
        d.circle(s,low,(9,12),7)
        d.circle(s,accent,(8,11),5)
        for x in (6,10):
            box(x,6,1,11,INK)
        for y in (9,13):
            box(3,y,12,1,INK)
        box(7,3,5,3,GOLD)
        d.lines(s,WHITE,False,[(7,2),(14,2),(17,9)],2)
    elif key=="cache":
        box(1,5,18,12,low)
        box(2,6,16,8,accent)
        box(1,9,18,3,INK)
        box(4,4,2,13,WHITE)
        box(14,4,2,13,WHITE)
        box(8,9,4,4,low)
    elif key=="regen":
        for x in (1,13):
            box(x,3,6,2,WHITE)
            box(x+2,5,2,6,low)
        box(3,9,14,4,accent)
        box(5,6,10,10,low)
        plus(10,10,WHITE)
    elif key=="luck":
        poly(low,(1,7),(5,3),(15,3),(19,7),(10,18))
        poly(accent,(1,7),(5,3),(15,3),(19,7))
        poly(WHITE,(6,7),(10,3),(14,7),(10,15))
        box(2,7,16,1,INK)
    elif key=="reinf":
        box(5,2,10,16,low)
        box(3,5,14,10,accent)
        box(5,4,10,12,INK)
        plus(10,10,WHITE)
        box(6,17,8,1,accent)
    elif key=="scanner":
        d.circle(s,low,(10,10),9)
        d.circle(s,INK,(10,10),8)
        d.circle(s,accent,(10,10),5,1)
        poly(accent,(10,10),(10,2),(16,5))
        box(5,12,3,3,WHITE)
        box(14,9,2,2,WHITE)
    return s


def planet(theme,seed):
    if theme["name"]=="THE SHARD":
        return landscapes.asteroid(theme,seed)
    relief,colors = terrain(theme,random.Random(seed))
    rim = BIOMES[theme["name"]][-1]
    s = pg.Surface((108,108),pg.SRCALPHA)
    for r,alpha in [(54,22),(50,46),(47,98),(45,205)]:
        pg.draw.circle(s,(*rim,alpha),(54,54),r)
    shades = [[mix(INK,c,k) for c in colors] for k in (.21,.38,.65,.86,1)]
    for x in range(-44,45):
        for y in range(-44,45):
            depth = 44**2-x*x-y*y
            if depth<0:
                continue
            z = math.sqrt(depth)
            u = int(160+84*math.atan2(x,z)+y*.42)
            v = int(160+89*math.asin(y/44)-x*.42)
            value = relief.get_at((u%320,v%320)).r
            light = max(0,min(4,int(1.1+(z*.64-x*.74-y*.48)/10)))
            if (theme["name"]=="CALDERA" and 119<=value<130 or
                theme["name"]=="NEON CITY" and value>178 or
                theme["name"]=="THE HIVE" and 117<=value<132):
                light = 4
            c = shades[light][value]
            if depth<145 and x+y<20:
                c = WHITE if depth<60 else rim
            s.set_at((x+54,y+54),c)
    return s


class Approach:
    def __init__(self):
        self.key = None
        self.icons = {}
        self.frames = {}
        rng = random.Random(27)
        self.stars = [(rng.randrange(960),rng.randrange(540),rng.randrange(1,4)) for _ in range(216)]

    def space(self,c,g,renderer):
        t = g.upgrade_time
        key = (g.forecast["name"],g.next_seed)
        if key!=self.key:
            self.globe = planet(g.forecast,g.next_seed)
            self.key = key
        c.fill(INK)
        for x,y,speed in self.stars:
            u = (x-14*speed*t)%960
            if y<484 and (u>423 or y>132):
                c.fill((MUTED,ICE,WHITE)[speed-1],(u,y,speed+1,1+speed//3))
        approach = 1-math.exp(-.44*t)
        side = int(224+100*approach)
        globe = pg.transform.scale(self.globe,(side,side))
        c.blit(globe,globe.get_rect(center=(841-39*approach,125)))
        renderer.debrief.draw_ship(c,t,500+113*approach+6*math.sin(t),
                                   76+5*math.cos(2*t),-84,.72-.28*approach)

    def icon(self,key,side):
        if (key,side) not in self.icons:
            self.icons[key,side] = pg.transform.scale(badge(key),(side,side))
        return self.icons[key,side]

    def frame(self,w,accent,edge):
        cache_key = (w,accent,edge)
        if cache_key not in self.frames:
            s = pg.Surface((w,224),pg.SRCALPHA)
            hull = [(0,11),(11,0),(w-1,0),(w-1,211),(w-13,223),(0,223)]
            pg.draw.polygon(s,(10,19,40,229),hull)
            tint = mix(INK,accent,.15)
            pg.draw.polygon(s,(*tint,213),[(2,12),(12,2),(w-3,2),(w-3,85),(2,85)])
            for j in range(8):
                x = w-12-j*6
                pg.draw.line(s,(*accent,110),(x,8),(x-3,13),2)
            mid = (w//2,49)
            pg.draw.circle(s,mix(INK,accent,.31),mid,34)
            pg.draw.circle(s,INK,mid,31)
            pg.draw.circle(s,accent,mid,32,1)
            s.fill((*accent,112),(10,85,w-20,1))
            pg.draw.polygon(s,edge,hull,3 if edge in (GOLD,GREEN) else 1)
            self.frames[cache_key] = s
        return self.frames[cache_key]

    def draw(self,renderer,c,g,cursors):
        self.space(c,g,renderer)
        f = renderer.fonts.text
        event = g.forecast.get("weather")
        forecast = FORECAST[event][0] if event else ("STEADY RAIN" if g.forecast["name"]=="RAINMIRE" else "CLEAR SKIES")
        f(c,f'INBOUND   /   MISSION {g.level+1:02}',13,ICE,(30,24))
        f(c,"CHOOSE UPGRADE",27,(132,56,29),(30,58))
        f(c,"CHOOSE UPGRADE",27,GOLD,(30,54))
        f(c,g.forecast["name"]+"   /   "+forecast,13,WHITE,(30,103))
        wide = g.n==1 or g.players[1].cpu
        width,gap = (234,22) if wide else (142,10)
        span = width*3+gap*2
        for p in g.players:
            if p.cpu:
                continue
            i = p.i
            color = G.Player.COLORS[i]
            left = (960-span)//2 if wide else (480-span)//2+i*480
            done = g.up_done[i]
            cursor = g.up_selected[i] if done else cursors[i]
            renderer.debrief.panel(c,left,147,span,40,color)
            c.blit(renderer.player_sprite(i,0,0,False,p.suit),(left+11,151))
            f(c,p.name+"  "+troopers.NAMES[p.suit],13,color,(left+47,167),"ml")
            if wide and g.n==2:
                chosen = g.up_choices[1][g.up_selected[1]]
                f(c,"CPU  /  "+G.UPGRADES[chosen][0],12,G.Player.COLORS[1],(left+span-16,161),"tr")
            else:
                f(c,"READY" if done else "PICK ONE",11,GREEN if done else WHITE,(left+span-16,162),"tr")
            for j,key in enumerate(g.up_choices[i]):
                x = left+j*(width+gap)
                active = j==cursor
                y = 214-(11 if active else 0)
                center = x+width//2
                name,desc,_ = G.UPGRADES[key]
                edge = (GREEN if done else GOLD) if active else (72,96,135)
                c.blit(self.frame(width,ACCENT[key],edge),(x,y))
                c.blit(self.icon(key,60),(center-30,y+19))
                if active:
                    pg.draw.polygon(c,edge,[(center-9,y),(center+9,y),(center,y+9)])
                size = 15 if wide else min(12,126//len(name))
                f(c,name,size,edge if active else WHITE,(center,y+104),"mc")
                for k,line in enumerate(renderer.wrap(desc,17 if wide else 14)):
                    f(c,line,12 if wide else 9,WHITE if active else (194,212,236),
                      (center,y+132+k*16),"mc")
                weather = key in ("anchors","visor","plating","fins")
                owned = p.n(key)
                tag = "WEATHER" if weather else "TEAM" if key in ("scanner","reinf") else "PERSONAL"
                if owned and key!="reinf":
                    tag = f"OWNED x{owned}"
                if active:
                    c.fill(edge,(x+9,y+187,width-18,26))
                    f(c,"LOCKED IN" if done else tag,11,INK,(center,y+200),"mc",False)
                else:
                    f(c,tag,10,ACCENT[key],(center,y+200),"mc")
            renderer.debrief.panel(c,left,449,span,33,color)
            f(c,"GEAR",10,color,(left+13,466),"ml")
            gear = [(k,v) for k,v in p.up.items() if k!="reinf"]
            if not gear:
                f(c,"NO UPGRADES YET",10,MUTED,(left+72,466),"ml")
            for j,(key,count) in enumerate(gear):
                u = left+65+j*min(41,(span-67)//len(gear))
                c.blit(self.icon(key,23),(u,454))
                if count>1:
                    f(c,str(count),8,WHITE,(u+19,468))
        f(c,"LEFT / RIGHT   BROWSE       ACTION   CONFIRM",12,WHITE,(480,510),"mc")
