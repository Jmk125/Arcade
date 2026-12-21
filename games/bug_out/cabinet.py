"""Cabinet title artwork and menu. Cache the landscape and pixel lettering."""
import math
import random
import pygame as pg
import art
from defs import BIOMES, WEAPONS, DIFFS, UNLOCKS

INK = (8, 12, 30)
GOLD = (255, 210, 65)
ICE = (93, 229, 255)
WHITE = (234, 245, 255)
MUTED = (142, 166, 201)


def skyline():
    rng = random.Random(73)
    s = pg.Surface((480, 91))
    d = pg.draw
    for y in range(91):
        a = (y/90)**2
        s.fill((13+int(203*a),15+int(50*a),50+int(92*a)), (0,y,480,1))
    for _ in range(200):
        x,y = rng.randrange(480),rng.randrange(75)
        s.set_at((x,y),rng.choice([MUTED,WHITE,(102,71,171)]))
    # Banded gas giant and its illuminated crescent.
    for y in range(75):
        v = y-62
        w = int(math.sqrt(67**2-v*v))
        u = int(3*math.sin(y*.22))
        color = (255, 207-int(y*1.85), 110)
        s.fill(color,(367-w,y,2*w,1))
        if y>2:
            s.fill((255,138-int(y*1.32),94),(369-w,y,2*w-4,1))
            s.fill((190,55,106),(370-w+int(1.1*y),y,max(0,2*w-int(1.1*y)-5),1))
        if y in (19,20,24,41,42,43,48,58,59):
            s.fill((255,173,109),(369-w,y,w+u,1))
    for off,col in [(0,(255,151,110)),(3,(255,225,157)),(6,(255,127,96))]:
        points = []
        for i in range(-43, 151):
            a = i*math.pi/150
            dx = (101-off)*math.cos(a)
            points.append((367+dx, 47-.32*dx+(18-off)*math.sin(a)))
        d.lines(s,col,False,points,2)
    d.circle(s,(164,148,248),(270,22),9)
    d.circle(s,(65,51,130),(273,24),8)
    for y,col in [(68,(86,39,112)),(76,(42,29,78)),(84,INK)]:
        points = [(x,y+rng.randrange(-10,6)) for x in range(0,490,8)]
        d.polygon(s,col,[(0,91),*points,(480,91)])
    return pg.transform.scale(s,(960,182))


def logo():
    # Seven rows per glyph, slanted in two-pixel steps.
    glyphs = {
        'B': [62,51,51,62,51,51,62], 'U': [51,51,51,51,51,51,30],
        'G': [31,48,48,55,51,51,31], 'O': [30,51,51,51,51,51,30],
        'T': [63,63,12,12,12,12,12], '!': [48,48,48,48,48,0,48]}
    logo = pg.Surface((535,116),pg.SRCALPHA)
    for ox,oy,edge,col in [(0,10,5,INK),(0,8,0,(158,43,46)),(0,4,0,(241,83,41)),(0,0,0,None)]:
        x = 8
        for ch in 'BUG OUT!':
            if ch==' ':
                x += 19
                continue
            for y in range(84):
                color = col or ((255,253,209) if y%12<3 and y<36 else
                                (255,239-2*(y//2),65+max(0,69-y)))
                for k in range(6):
                    if glyphs[ch][y//12] & (32>>k):
                        logo.fill(color,(x+2*((84-y)//8)+11*k+ox-edge,8+y+oy-edge,11+2*edge,1+2*edge))
            x += 76
    return logo



from functools import lru_cache


@lru_cache(None)
def glass(w,h):
    s=pg.Surface((w,h),pg.SRCALPHA)
    s.fill((7,14,34,224))
    return s


def panel(c,rect,col=ICE):
    x,y,w,h=rect
    c.blit(glass(w,h),(x,y))
    pg.draw.rect(c,(53,71,100),rect,2)
    for u,v,dx,dy in [(x,y,1,1),(x+w-2,y+h-2,-1,-1)]:
        pg.draw.lines(c,col,False,[(u+dx*24,v),(u,v),(u,v+dy*9)],3)


def stripe(c,x,y,w,col):
    pg.draw.polygon(c,col,[(x,y),(x+w,y),(x+w-12,y+30),(x,y+30)])
    pg.draw.polygon(c,INK,[(x+12,y+8),(x+21,y+15),(x+12,y+22)])


@lru_cache(None)
def large(kind,frame,scale,suit=0):
    if isinstance(kind,int):
        s=art.hero(kind,frame,(1,0),1,'run',suit=suit)
    else:
        s=art.enemy(kind,frame,-1,False)
    return art.up(s,scale)


def title(a,c):
    if not hasattr(a,'title_art'):
        a.title_art=skyline(),logo()
    sky,word=a.title_art
    t=a.t
    f=a.r.fonts.text
    c.fill(INK)
    c.blit(sky,(0,0))
    c.blit(word,(32,15))
    f(c,'CO-OP  /  RUN AND GUN',14,WHITE,(289,149),'mc')
    for i in range(3):
        c.blit(large('flyer',int(t*12+i)%2,2 if i==1 else 1),
               (590+123*i+int(15*math.sin(t+i)),48+28*(i%2)+int(7*math.cos(t*2+i))))
    cfg=a.store.settings
    gun=cfg['weapon']
    values={'PLAYERS':('SOLO','2P CO-OP')[cfg['players']-1],
            'START GUN':WEAPONS[gun]['name'],'DIFFICULTY':DIFFS[cfg['diff']],'VOLUME':str(cfg['volume'])}
    for i,item in enumerate(a.TITLE_ITEMS):
        y=185+i*31
        selected=i==a.i
        if selected:
            stripe(c,32,y,518,GOLD)
        else:
            c.fill((17,28,52) if i%2 else (22,36,64),(32,y,518,29))
        f(c,item,16,INK if selected else WHITE,(68,y+15),'ml',False)
        if item in values:
            val=values[item]
            f(c,'< '+val+' >' if selected else val,16,INK if selected else ICE,(527,y+7),'tr',False)
            if item=='VOLUME':
                for j in range(10):
                    c.fill((INK if selected else ICE) if j<cfg['volume'] else MUTED,(262+14*j,y+9,10,12))
    panel(c,(574,185,354,277))
    f(c,'STAGE RECORD',10,MUTED,(597,206))
    f(c,'%02d'%a.store.best_stage,16,GOLD,(905,201),'tr')
    scene=c.subsurface((578,232,346,150))
    scene.blit(art.sky('jungle'),(-440,-75))
    for j in range(2):
        scene.blit(art.layer('jungle',j),(-int(t*(12+j*32))%960-960,-176+j*64))
        scene.blit(art.layer('jungle',j),(-int(t*(12+j*32))%960,-176+j*64))
    scene.fill((18,31,47),(0,129,346,21))
    scene.fill((104,216,117),(0,129,346,4))
    for i in reversed(range(cfg['players'])):
        scene.blit(large(i,int(t*9+i*2)%4,2,a.suits[i]),(63-i*61,50))
    scene.blit(large('brute',int(t*6)%2,2),(236,36))
    for i in range(2):
        x=135+int((t*270+i*58)%116)
        scene.fill(WEAPONS[gun]['col'],(x,87,14,4))
    f(c,WEAPONS[gun]['name'],14,ICE,(598,400))
    next_stage=min((v for k,v in UNLOCKS.items() if not a.store.unlocked(k)),default=None)
    f(c,'NEXT UNLOCK   STAGE %02d'%next_stage if next_stage else 'ALL WEAPONS UNLOCKED',10,WHITE,(598,431))
    c.fill((39,58,86),(32,478,896,2))
    f(c,'LEFT / RIGHT   CHANGE',12,ICE,(32,494))
    f(c,'UP / DOWN   MOVE     FIRE / ENTER   SELECT',12,WHITE,(928,494),'tr')
    f(c,'JUMP   A      FIRE   X / B      AIM LOCK   BUMPER      DROP   DOWN + JUMP',8,MUTED,(480,524),'mc')


def backdrop(a,c):
    biome=a.last_biome if a.mode in ('route','perk','over','name') else 'core'
    c.blit(art.sky(biome),(0,0))
    for j in range(2):
        x=-int(a.t*(12+25*j))%960
        for u in (x-960,x):
            c.blit(art.layer(biome,j),(u,210+j*70))
    for i in range(45):
        c.fill(MUTED,((i*109+int(a.t*8))%960,(i*73)%360,2,2))
    if a.mode in ('over','win','name'):
        panel(c,(130,25,700,407),GOLD)
    if a.mode in ('perk','route'):
        c.blit(glass(960,102),(0,0))
        c.blit(glass(960,92),(0,448))


def badge(c,key,x,y,col):
    d=pg.draw
    d.polygon(c,(28,47,76),[(x-22,y),(x-10,y-19),(x+10,y-19),(x+22,y),(x+10,y+19),(x-10,y+19)])
    if key in ('life','medic'):
        c.fill(col,(x-11,y-3,22,6))
        c.fill(col,(x-3,y-11,6,22))
    elif key in ('ward','plate'):
        d.polygon(c,col,[(x-10,y-9),(x+10,y-9),(x+8,y+4),(x,y+12),(x-8,y+4)],3)
    elif key in ('boots','djump','rate'):
        for j in (-4,4):
            d.lines(c,col,False,[(x-9,y+j+4),(x,y+j-3),(x+9,y+j+4)],4)
    elif key in ('barrel','pierce','dmg'):
        for i in range(2 if key=='barrel' else 1):
            u=x-4+i*10
            d.polygon(c,col,[(u-3,y+9),(u-3,y-4),(u,y-10),(u+4,y-4),(u+4,y+9)])
    else:
        c.blit(art.capsule(dict(splash='B',ricochet='R',memory='M').get(key,'U'),0),(x-17,y-13))
