"""Core lift, shaft and local headlamp lighting."""
import math
import random
import pygame as pg
from core_survey import START, STEP, RIDE

D = pg.draw
INK = (4,7,17)
BLUE = (40,65,96)
RIM = (118,157,180)
ICE = (83,248,231)
GOLD = (255,182,46)
WHITE = (239,251,255)


def pad(r,s,o,cx,cy,t):
    x,y = round(o.x-cx),round(o.y-cy)
    if not s.get_rect().inflate(220,220).collidepoint(x,y):
        return
    active = o.stage in ("raising","ready")
    c = ICE if active else (86,222,131) if o.done else GOLD
    for radius,color in [(66,INK),(63,BLUE),(56,RIM),(52,INK),(45,BLUE)]:
        D.circle(s,color,(x,y),radius)
    for i in range(16):
        a = i*math.pi/8
        D.arc(s,c,(x-61,y-61,122,122),a,a+.20,4)
    if active:
        v = int(min(1,o.clock)*43)
        for sign in (-1,1):
            a=x+sign*39
            s.fill(INK,(a-6,y-v,12,v+20))
            s.fill(RIM,(a-4,y-v,6,v+20))
            s.fill(c,(a-2,y-v,3,v+16))
        s.fill(INK,(x-46,y-v-9,92,15))
        s.fill(c,(x-35,y-v-6,70,3))
        for h in (0,12):
            a=y+h-13+int(4*math.sin(t*6))
            D.lines(s,c,False,[(x-14,a),(x,a+8),(x+14,a)],4)
        r.fonts.text(s,"GATHER" if v==43 else "RISING",9,WHITE,(x,y-82),"tc")
    else:
        s.blit(r.terminal_sprite("core",o.done),(x-38,y-48))
        r.fonts.text(s,"SECURED" if o.done else "CORE LIFT",9,c,(x,y-74),"tc")


def shaft(r,s,o,t):
    down = o.stage=="down"
    progress = min(1,o.clock/RIDE)
    u = max(0,(progress-.18)/.82)
    u = u*u*(3-2*u)
    depth = u if down else 1-u
    offset = round(depth*1890)
    s.fill(INK)
    for side in (-1,1):
        for delta,width,col in [(156,72,BLUE),(149,8,RIM),(201,13,(18,29,51)),
                                (113,5,BLUE),(238,18,BLUE),(248,3,RIM)]:
            x = 480+delta*side
            s.fill(col,(x-width//2,0,width,540))
        for i in range(-1,7):
            y = i*108-offset%108
            x = 480+side*181
            s.fill(INK,(x-34,y,68,12))
            s.fill(RIM,(x-34,y,68,3))
            s.fill(GOLD,(x-9,y+22,18,45))
            s.fill(WHITE,(x-4,y+22,8,45))
            D.line(s,BLUE,(x+side*40,y),(x+side*105,y+95),9)
    for j in range(5):
        y=j*155-offset%155
        s.fill((17,27,46),(335,y,290,18))
        s.fill(BLUE,(335,y,290,3))
    y = 286+round(28*(depth-.5))
    for x in (368,585):
        s.fill(RIM,(x,0,7,y))
        s.fill(INK,(x-9,y-110,25,130))
        s.fill(ICE,(x-5,y-103,16,84))
    s.fill(BLUE,(364,y-113,232,12))
    s.fill(WHITE,(397,y-106,166,4))
    s.fill(INK,(345,y-3,270,48))
    s.fill(RIM,(348,y,264,9))
    s.fill(BLUE,(351,y+10,258,24))
    for x in range(360,600,24):
        D.line(s,GOLD,(x,y+29),(x+10,y+13),7)
    for i,p in enumerate(o.crew):
        dx,dy = o.origins[p.i]
        slide = max(0,1-progress/.18) if down else 0
        x = 480+int((i-(len(o.crew)-1)/2)*82+slide*dx*1.5)
        img = pg.transform.scale(r.player_sprite(p.i,4,0,False,p.suit),(63,68))
        s.blit(img,(x-31,y-66+int(slide*dy)))
    s.fill(ICE,(357,y-21,246,4))
    s.fill(INK,(0,0,960,62))
    s.fill(INK,(0,464,960,76))
    f = lambda *args:r.fonts.text(s,*args)
    f(o.g.theme["name"]+"  /  CORE LIFT",16,ICE,(480,32),"mc")
    f(("DESCENDING" if down else "ASCENDING")+f"   {round(840*depth):03} M",18,WHITE,(480,491),"mc")
    s.fill(BLUE,(330,516,300,5))
    s.fill(GOLD,(330,516,int(depth*300),5))


def center(cell):
    return 40+cell[0]*STEP,70+cell[1]*STEP


def terrain(o):
    rng = random.Random(o.g.seed)
    rock = o.g.theme["rock"]
    accent = o.g.theme["glow"]
    s = pg.Surface((960,540))
    s.fill(INK)
    for j in range(11):
        for i in range(23):
            x,y = center((i,j))
            if (i,j) in o.floor:
                s.fill((40,48,66),(x-20,y-20,40,40))
                for _ in range(12):
                    s.fill(rng.choice([(33,39,56),(53,62,80)]),
                           (x+rng.randint(-19,14),y+rng.randint(-19,16),5,3))
            else:
                ledge = tuple(min(210,45+v//2) for v in rock)
                outline = [(x-20,y-12),(x-10,y-20),(x+12,y-20),(x+19,y-10),
                           (x+19,y+10),(x+7,y+17),(x-14,y+13),(x-20,y+5)]
                D.polygon(s,(19,25,41),outline)
                D.lines(s,ledge,False,outline[:4],3)
                D.polygon(s,tuple(v//2 for v in ledge),[(x-12,y-10),(x+8,y-16),(x+15,y-4),(x-6,y+6)])
                if rng.random()<.28:
                    for dx in (-7,0,6):
                        h=rng.randint(5,17)
                        D.polygon(s,accent,[(x+dx-4,y+6),(x+dx,y-h),(x+dx+4,y+6)])
                        s.fill(WHITE,(x+dx,y-h+3,2,4))
    return s


def cave(r,s,o,t):
    key = (o.g.seed,o.g.theme["name"])
    if getattr(r,"cave_key",None)!=key:
        r.cave_key = key
        r.cavern = terrain(o)
        r.darkness = pg.Surface(s.get_size())
        r.lit_cave = pg.Surface(s.get_size())
        r.lamp = pg.Surface((308,308))
        for radius in range(154,0,-3):
            v = min(255,round(285*(1-(radius/154)**2)))
            D.circle(r.lamp,(v,v,v),(154,154),radius)
    screen,s = s,r.lit_cave
    s.blit(r.cavern,(0,0))
    x,y = center(START)
    D.circle(s,ICE,(x,y),19,3)
    D.lines(s,ICE,False,[(x-9,y+3),(x,y-6),(x+9,y+3)],4)
    if o.guardian and not o.loaded:
        x,y = center(o.sample)
        D.circle(s,INK,(x,y),19)
        for radius in (13,18):
            D.arc(s,GOLD,(x-radius,y-radius,radius*2,radius*2),0,math.pi,3)
    elif not o.loaded:
        x,y = center(o.sample)
        D.circle(s,GOLD,(x,y),16+int(3*math.sin(t*5)),2)
        D.polygon(s,GOLD,[(x,y-14),(x+9,y),(x,y+14),(x-9,y)])
        D.polygon(s,WHITE,[(x,y-12),(x+5,y),(x-5,y)])
    elif o.clock-o.collected_at<.8:
        u = (o.clock-o.collected_at)/.8
        x,y = center(o.sample)
        for i in range(16):
            angle = math.tau*i/16
            D.circle(s,WHITE if i%2 else GOLD,
                     (x+54*u*math.cos(angle),y+54*u*math.sin(angle)),round(4*(1-u)))
    mask = r.darkness
    mask.fill((0,0,0))
    sprites = []
    humans = []
    for p in o.crew:
        w = o.walkers[p.i]
        x,y = center(w.cell)
        a,b = center(w.target)
        x,y = round(x+(a-x)*w.fraction),round(y+(b-y)*w.fraction)
        mask.blit(r.lamp,(x-154,y-154),special_flags=pg.BLEND_RGB_MAX)
        if not p.cpu:humans.append((x,y))
        sprites.append((p,w,x,y))
    s.blit(mask,(0,0),special_flags=pg.BLEND_RGB_MULT)
    # Separate overlapping suits gradually. Never feed display offsets into the camera.
    separation = 0
    if len(sprites)==2:
        distance = math.dist(sprites[0][2:],sprites[1][2:])
        separation = round(10*max(0,1-distance/30))
    for p,w,x,y in sprites:
        x += separation if p.i else -separation
        img = r.player_sprite(p.i,w.face,w.steps,False,p.suit)
        s.blit(img,img.get_rect(center=(x,y)))
        r.fonts.text(s,p.name,8,p.COLORS[p.i],(x,y-27),"mc")
    if len(humans)==1:
        x,y = humans[0]
        view = pg.Rect(x-240,y-135,480,270).clamp(s.get_rect())
        pg.transform.scale(s.subsurface(view),screen.get_size(),screen)
    else:
        screen.blit(s,(0,0))
    s = screen
    s.fill(INK,(0,0,960,46))
    s.fill(INK,(0,490,960,50))
    f = lambda *args:r.fonts.text(s,*args)
    f(o.g.theme["name"]+"  /  840 M",13,ICE,(22,19))
    f("SAMPLE SECURED" if o.loaded else "LOCATE THE CORE",13,GOLD,(938,19),"tr")
    at_lift = [o.walkers[p.i].cell==START for p in o.crew if not p.cpu]
    hint = "RETURN TO THE LIFT" if o.loaded else "FIND THE GOLD CRYSTAL"
    if o.loaded and o.clock-o.collected_at<1.25:
        hint = "CORE SAMPLE RECOVERED"
    if any(at_lift):
        hint = "ACTION  /  RIDE UP" if all(at_lift) else "REGROUP AT THE LIFT TO ASCEND"
    f(hint,12,WHITE,(480,513),"mc")


def draw(r,s,o,t):
    if o.stage=="arena":
        from guardian_art import chamber
        chamber(r,s,o,t)
    elif o.stage=="cave":
        cave(r,s,o,t)
    else:
        shaft(r,s,o,t)
