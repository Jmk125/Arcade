"""Pixel-art mission debrief. Everything is drawn in Pygame at cabinet resolution."""
import math
import random
import pygame as pg

import dropship
import frontier
import landscapes
import game as G
import troopers
from title import GOLD, ICE, WHITE, MUTED, INK

# Ocean, coast, highlands, cloud, atmosphere. Ground colors come from the map.
BIOMES = {
    "RAINMIRE": ((9,44,82),(25,138,145),(73,137,91),(170,204,215),(88,230,216)),
    "BONEYARD": ((85,40,52),(204,117,72),(238,199,140),(254,219,165),(255,163,97)),
    "PRISM": ((16,15,63),(83,209,255),(163,101,226),(177,184,255),(105,221,255)),
    "OVERGROWTH": ((7,57,65),(12,104,82),(107,199,63),(183,240,185),(95,235,142)),
    "NEON CITY": ((25,18,62),(240,65,178),(70,82,152),(106,100,207),(144,95,255)),
    "THE HIVE": ((59,12,39),(248,69,88),(209,46,78),(185,51,85),(255,69,100)),
    "OCEANIC": ((12,61,143),(62,223,212),(60,156,91),(249,252,255),(61,201,255)),
    "SUNDRIFT": ((172,102,57),(220,151,80),(255,230,176),(255,243,199),(255,192,103)),
    "THE SHARD": ((35,39,55),(64,70,88),(122,132,154),(160,170,180),(93,125,155)),
    "VERDANT": ((19,69,134),(55,166,189),(112,183,88),(196,241,220),(61,207,255)),
    "RUSTBALL": ((137,54,46),(240,131,57),(234,171,90),(255,205,124),(255,113,63)),
    "FROSTBITE": ((18,68,129),(83,189,214),(230,253,255),(255,255,255),(103,224,255)),
    "VIOLET": ((51,32,112),(213,98,201),(176,122,225),(255,178,238),(202,108,255)),
    "SLUDGE": ((50,78,52),(194,222,57),(143,165,65),(217,229,126),(166,245,74)),
    "CALDERA": ((43,31,53),(255,86,31),(111,64,64),(184,85,58),(255,93,40)),
}


BIOMES.update(frontier.BIOMES)

def mix(a,b,k):
    return tuple(round(x+(y-x)*k) for x,y in zip(a,b))


def terrain(theme,rng):
    """Build a chunky relief map with ridges, lowlands and wind streaks."""
    name = theme["name"]
    water,coast,high,_,_ = BIOMES[name]
    # A small random height field, enlarged and quantized to the biome palette.
    relief = pg.Surface((320,320))
    relief.fill((0,0,0))
    for size,weight in [(10,113),(23,78),(54,42),(106,22)]:
        layer = pg.Surface((size,size))
        for j in range(size):
            for i in range(size):
                layer.set_at((i,j),(rng.randrange(weight+1),0,0))
        relief.blit(pg.transform.smoothscale(layer,relief.get_size()),(0,0),
                    special_flags=pg.BLEND_RGB_ADD)
    palette = [water,mix(water,coast,.32),coast,theme["ground"],theme["g2"],high,theme["rock"]]
    levels = [98,115,122,137,148,167]
    if name in ("OCEANIC","CORALLIA"):
        palette = [water,(15,109,190),(31,165,206),coast,theme["ground"],high,theme["rock"]]
        levels = [100,144,157,164,169,191]
    elif name=="THE HIVE":
        palette = [water,theme["ground"],high,theme["glow"],high,theme["g2"],theme["rock"]]
        levels = [98,117,122,128,132,154]
    elif name=="NEON CITY":
        for j in range(16,320,23):
            pg.draw.line(relief,(253,0,0),(j,0),(j,319),2)
            pg.draw.line(relief,(253,0,0),(0,j),(319,j),2)
        palette = [water,theme["ground"],theme["g2"],high,theme["rock"],coast,(52,243,255)]
        levels = [87,124,147,162,179,245]
    elif name=="CALDERA":
        palette = [water,theme["edge"],coast,(255,183,43),coast,theme["ground"],high]
        levels = [102,119,124,126,130,150]
    elif name=="FROSTBITE":
        levels = [85,95,101,114,125,180]
    elif name=="RUSTBALL":
        palette = [water,theme["ground"],theme["g2"],coast,high,theme["rock"],water]
    elif name=="SUNDRIFT":
        palette = [water,theme["rock"],coast,theme["ground"],high,theme["g2"],coast]
    colors = [palette[sum(v>=k for k in levels)] for v in range(256)]
    return relief,colors


def backdrop(theme,seed):
    rng = random.Random(seed)
    sky = pg.Surface((320,180))
    sky.fill((8,9,28))
    d = pg.draw
    rim = BIOMES[theme["name"]][-1]
    center,radius = (297,294),239
    for pad,strength in ((78,.055),(42,.09),(24,.15),(12,.24),(6,.44),(3,.78)):
        d.circle(sky,mix(INK,rim,strength),center,radius+pad)
    for _ in range(274):
        x,y = rng.randrange(320),rng.randrange(180)
        if 8<x<180 and 7<y<42:
            continue
        sky.set_at((x,y),rng.choice([MUTED,(65,81,122),(95,130,169),WHITE]))
    for x,y in [(23,4),(177,37),(189,60),(302,15),(165,87),(228,16)]:
        d.line(sky,ICE,(x-1,y),(x+1,y))
        d.line(sky,ICE,(x,y-2),(x,y+2))
        sky.set_at((x,y),WHITE)
    # Small crescent moon and stepped sunrise.
    d.circle(sky,mix(rim,WHITE,.3),(196,21),10)
    d.circle(sky,(44,45,86),(193,23),10)
    sx = 192
    sy = center[1]-round(math.sqrt(radius**2-(sx-center[0])**2))
    for r,col in [(24,(132,60,96)),(19,(238,83,59)),(15,(255,167,61)),(11,(255,244,159))]:
        d.circle(sky,col,(sx,sy+4),r)
    for off,w,col in [(-6,27,GOLD),(-3,43,WHITE),(1,34,GOLD)]:
        d.line(sky,col,(sx-w,sy+off),(sx+w,sy+off))
    if theme["name"]=="ECLIPSE":d.circle(sky,(22,10,31),(sx,sy+4),18)
    if theme["name"]=="THE SHARD":
        sky.blit(pg.transform.scale(landscapes.asteroid(theme,seed),(224,224)),(129,36))
        return pg.transform.scale(sky,(960,540))
    relief,colors = terrain(theme,random.Random(seed))
    cloud = BIOMES[theme["name"]][3]
    # Project the surface onto a tilted sphere. Cache this once per mission.
    shades = [[sky.map_rgb(mix(INK,c,k)) for c in colors] for k in (.28,.46,.68,.9,1)]
    pixels = pg.PixelArray(sky)
    for x in range(60,320):
        dx = x-center[0]
        top = center[1]-math.sqrt(radius**2-dx*dx)
        y0 = math.ceil(top)
        if y0>=180:
            continue
        for y in range(y0,180):
            dy = y-center[1]
            depth = math.sqrt(max(0,radius**2-dx*dx-dy*dy))
            u = int(x+.18*depth)
            v = int(depth*1.35+.35*dx)
            value = relief.get_at((u%320,v%320)).r
            light = min(4,max(0,int(6.1-depth*.027-dx*.007)))
            color = shades[light][value]
            if (theme["name"]=="CALDERA" and 119<=value<130 or
                theme["name"]=="NEON CITY" and value>178 or
                theme["name"]=="THE HIVE" and 117<=value<132):
                color = shades[4][value]
            pixels[x,y] = color
        pixels[x,y0:min(180,y0+3)] = rim
        pixels[x,y0] = mix(WHITE,rim,.24)
    del pixels
    for _ in range(54):
        x,y = rng.randrange(73,320),rng.randrange(60,187)
        if math.dist((x,y),center)>radius-13:
            continue
        length = rng.randrange(5,26)
        shade = mix(INK,cloud,max(.24,1-(y-60)*.005))
        for i in range(length):
            v = y+round((x-center[0])*(i-length/2)/280)
            h = int(3*math.sin(i*math.pi/length))+rng.randrange(2)
            sky.fill(shade,(x+i-length//2,v,h+1,h))
    return pg.transform.scale(sky,(960,540))


class Debrief:
    def __init__(self):
        self.key = None
        self.ship = dropship.hull().copy()
        self.ship.fill(dropship.STEEL,(74,111,44,31))
        for x in (76,97):
            self.ship.fill(dropship.PLATE,(x,113,19,26))
        self.jet = pg.Surface((192,258),pg.SRCALPHA)
        self.panels = {}
        self.row = pg.Surface((441,29),pg.SRCALPHA)
        self.row.fill((87,156,213,32))

    def fly(self,c,t):
        progress = 1-math.exp(-t*.58)
        x = 565+213*progress+10*math.sin(t*.8)
        y = 246-147*progress+6*math.cos(t*1.6)
        self.draw_ship(c,t,x,y,-53,1.12-.49*progress)

    def draw_ship(self,c,t,x,y,angle,scale):
        self.jet.fill((0,0,0,0))
        for u in (43,149):
            for w,h,col in [(14,110,(49,104,249)),(9,83,ICE),(5,55,WHITE)]:
                tip = 136+int(h*(.92+.08*math.sin(t*26+u)))
                pg.draw.polygon(self.jet,col,[(u-w,134),(u+w,134),(u,tip)])
        self.jet.blit(self.ship,(0,0))
        rotated = pg.transform.rotate(self.jet,angle)
        img = pg.transform.scale(rotated,(round(rotated.get_width()*scale),round(rotated.get_height()*scale)))
        c.blit(img,img.get_rect(center=(x,y)))

    def panel(self,c,x,y,w,h,accent):
        key = (w,h,accent)
        if key not in self.panels:
            s = pg.Surface((w,h),pg.SRCALPHA)
            s.fill((5,12,31,170))
            pg.draw.rect(s,(*accent,112),s.get_rect(),1)
            s.fill(accent,(0,0,4,h))
            self.panels[key] = s
        c.blit(self.panels[key],(x,y))

    def orbit(self,c,g):
        key = (g.theme["name"],g.seed)
        if self.key != key:
            self.sky = backdrop(g.theme,g.seed)
            self.key = key
        c.blit(self.sky,(0,0))

    def squad(self,renderer,c,crew,heading):
        f = renderer.fonts.text
        self.panel(c,34,143,463,305,ICE)
        columns = [274,420] if len(crew)>1 else [367]
        f(c,heading,16,ICE,(58,177))
        for x,p in zip(columns,crew):
            idx = p["index"]
            color = G.Player.COLORS[idx]
            img = renderer.player_sprite(idx,0,0,False,p["suit"])
            c.blit(img,img.get_rect(center=(x-27,170)))
            f(c,p["name"],13,color,(x+12,171),"mc")
            f(c,troopers.NAMES[p["suit"]],12,color,(x,200),"mc")
        rows = [("KILLS","kills"),("DAMAGE DEALT","dealt"),("DAMAGE TAKEN","taken"),
                ("GRENADES","grenades"),("REVIVES","revives"),("DEATHS","deaths")]
        for i,(label,key) in enumerate(rows):
            y = 238+i*35
            if i%2==0:
                c.blit(self.row,(45,y-14))
            f(c,label,12,WHITE,(58,y),"ml")
            for x,p in zip(columns,crew):
                value = f'{p[key]:,.0f}'
                f(c,value,min(15,128//len(value)),G.Player.COLORS[p["index"]],(x,y),"mc")
    def draw(self,renderer,c,g):
        sm = g.summary
        t = max(0,g.ex_clock-G.DEPARTURE_END)
        self.orbit(c,g)
        self.fly(c,t)
        f = renderer.fonts.text
        f(c,f'MISSION {sm["level"]:02}   /   {sm["planet"]}   /   {sm["theme"]}',12,ICE,(37,29))
        f(c,"PLANET CLEAR",35,(142,65,31),(37,58))
        f(c,"PLANET CLEAR",35,GOLD,(37,54))
        seconds = int(sm["time"])
        f(c,f'{seconds//60:02}:{seconds%60:02}   /   {sm["kills"]} KILLS   /   {g.reinf} LIVES',13,WHITE,(37,107))
        self.squad(renderer,c,sm["crew"],"SQUAD")
        self.panel(c,544,291,382,157,GOLD)
        for i,(label,value) in enumerate(sm["lines"]):
            y = 308+22*i
            color = (255,119,98) if value < 0 else WHITE
            f(c,label,11,color,(565,y))
            f(c,f'{value:+,}',12,color,(903,y),"tr")
        f(c,"MISSION BONUS",14,GOLD,(565,409))
        f(c,f'+{sm["total"]:,}',16,GOLD,(903,407),"tr")
        self.panel(c,34,466,892,51,ICE)
        f(c,"TOTAL SCORE",12,ICE,(57,492),"ml")
        f(c,f'{sm["score"]:,}',19,WHITE,(214,492),"ml")
        f(c,"ACTION / ENTER   UPGRADES",14,GOLD,(901,485),"tr")

    def drift(self,c,t):
        # Break off the starboard wing and let both pieces tumble independently.
        if not hasattr(self,"hulk"):
            self.hulk = self.ship.copy()
            self.wing = self.ship.subsurface((132,42,60,103)).copy()
            self.hulk.fill((0,0,0,0),(132,42,60,103))
            pg.draw.lines(self.hulk,(255,104,40),False,[(128,77),(117,91),(127,98),(118,112)],4)
        x = 731+15*math.sin(t*.48)
        y = 110+9*math.sin(t*.74)
        angle = -35-12*t
        craft = pg.transform.rotozoom(self.hulk,angle,.77)
        c.blit(craft,craft.get_rect(center=(x,y)))
        wing = pg.transform.rotozoom(self.wing,26+31*t,.68)
        c.blit(wing,wing.get_rect(center=(x+127+10*math.cos(t*.5),y-33+13*math.sin(t))))
        # Sparks leave the damaged engine along its local axis.
        a = math.radians(-angle)
        for i in range(24):
            u = (t*.67+i*.37)%1
            direction = a-u*.31
            dx,dy = 26+u*(49+i%7*7),10+u*(i%9-4)*9
            px = x+dx*math.cos(direction)-dy*math.sin(direction)
            py = y+dy*math.cos(direction)+dx*math.sin(direction)
            color = GOLD if u<.26 else (255,98,40) if u<.58 else (122,57,68)
            size = 4 if u<.5 else 2
            c.fill(color,(px,py,size,size))

    def game_over(self,renderer,c,g,t,options,selected,initials,cursor):
        self.orbit(c,g)
        self.drift(c,t)
        f = renderer.fonts.text
        red = (255,103,83)
        f(c,f'LAST PLANET   /   {g.pname}   /   {g.theme["name"]}',12,ICE,(37,29))
        f(c,"GAME OVER",36,(112,29,52),(37,58))
        f(c,"GAME OVER",36,red,(37,54))
        seconds = int(g.run_time)
        f(c,f'RUN TIME   {seconds//60:02}:{seconds%60:02}   /   {g.kills:,} KILLS',13,WHITE,(37,107))
        self.squad(renderer,c,g.crew_stats(g.run_stats),"FULL RUN")
        self.panel(c,544,279,382,169,red)
        for i,(label,value) in enumerate([("PLANETS CLEARED",g.planets),
                                          ("BOSSES DEFEATED",sum(g.boss_wins.values())+g.hive_wins),
                                          ("MISSION REACHED",g.level)]):
            y = 298+28*i
            f(c,label,12,WHITE,(565,y))
            f(c,str(value),14,WHITE,(903,y-1),"tr")
        pg.draw.line(c,(102,91,108),(565,381),(902,381))
        f(c,"FINAL SCORE",14,GOLD,(565,404))
        f(c,f"{g.score:,}",19,GOLD,(903,401),"tr")
        self.panel(c,34,466,892,51,ICE)
        if initials is not None:
            f(c,"NEW HIGH SCORE",16,GOLD,(55,492),"ml")
            for i,ch in enumerate(initials):
                x = 330+48*i
                if i==cursor:
                    c.fill(GOLD,(x-19,473,38,37))
                f(c,ch,22,INK if i==cursor else WHITE,(x,492),"mc",False)
            f(c,"UP/DOWN   LETTER     A / ENTER   NEXT",11,WHITE,(900,486),"tr")
        else:
            for i,label in enumerate(options):
                x = 51+i*238
                if selected==i:
                    pg.draw.polygon(c,GOLD,[(x,474),(x+224,474),(x+212,509),(x,509)])
                f(c,label,15,INK if selected==i else WHITE,(x+108,492),"mc",False)
            f(c,"LEFT / RIGHT    A / ENTER",12,WHITE,(900,485),"tr")
