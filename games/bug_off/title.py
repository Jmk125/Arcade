"""Cabinet title artwork and menu. Cache the landscape and pixel lettering."""
import math
import random
import pygame as pg
import dropship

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
        'F': [63,48,48,62,48,48,48], '!': [48,48,48,48,48,0,48]}
    logo = pg.Surface((535,116),pg.SRCALPHA)
    for ox,oy,edge,col in [(0,10,5,INK),(0,8,0,(158,43,46)),(0,4,0,(241,83,41)),(0,0,0,None)]:
        x = 8
        for ch in 'BUG OFF!':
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


def craft(scale,t=0):
    ship = pg.Surface((192,260),pg.SRCALPHA)
    for x in (43,149):
        dropship.plume(ship,x,134,t)

    ship.blit(dropship.hull(),(0,0))
    ship.fill(dropship.STEEL,(74,111,44,31))
    for x in (76,97):
        ship.fill(dropship.PLATE,(x,113,19,26))
    return pg.transform.rotozoom(ship,-58,scale)


def draw(app, c, difficulty):
    if not hasattr(app, 'title_art'):
        app.title_art = skyline(),logo()
    sky,word = app.title_art
    frame=int(app.t*24)
    if getattr(app,"craft_frame",None)!=frame:
        app.craft_frame=frame
        app.craft_pair=craft(.75,app.t),craft(.25,app.t)
    ship,escort=app.craft_pair
    t = app.t
    f = app.r.fonts.text
    c.fill(INK)
    c.blit(sky,(0,0))
    for x,y,sp in app.stars:
        if y<135 and (x<583 or x>885):
            c.fill(WHITE,(x,y,sp//24+1,2))
    for img,x,y,phase in [(escort,606,48,1),(escort,867,117,2),(ship,719,94,0)]:
        c.blit(img,img.get_rect(center=(x+7*math.cos(t+phase),y+5*math.sin(2*t+phase))))
    c.blit(word,(32,17))
    f(c,'CO-OP ALIEN EXTERMINATION',14,WHITE,(294,147),'mc')
    if app.mode != 'title':
        return
    s = app.store.settings
    mode = '2P CO-OP' if s['players']==2 else '1P + CPU' if s['cpu'] else 'SOLO'
    values = {'PLAYERS':mode, 'DIFFICULTY':difficulty, 'FRIENDLY FIRE':'ON' if s['ff'] else 'OFF',
              'VOLUME':str(s['volume'])}
    c.fill((17,28,52),(32,185,524,272))
    for i,item in enumerate(app.TITLE_ITEMS):
        y = 202+34*i
        active = i==app.menu_i
        color = INK if active else WHITE
        if active:
            pg.draw.polygon(c,GOLD,[(32,y-16),(556,y-16),(544,y+16),(32,y+16)])
            x = 47+round(2*math.sin(6*t))
            pg.draw.polygon(c,INK,[(x,y-8),(x+10,y),(x,y+8)])
        elif i%2:
            c.fill((21,35,62),(32,y-16,524,32))
        f(c,item,16,color,(74,y),'ml',False)
        if item in values:
            value = values[item]
            if active:
                value = '< '+value+' >'
            f(c,value,16,INK if active else ICE,(528,y-8),'tr',False)
            if item=='VOLUME':
                for j in range(10):
                    c.fill((INK if active else ICE) if j<s['volume'] else (88,103,128),
                           (273+13*j,y-6,10,12))
    c.fill((15,24,47),(582,185,346,272))
    c.fill((32,46,75),(582,185,346,35))
    f(c,'HIGH SCORES',16,GOLD,(755,203),'mc')
    for label,x in [('RANK',617),('ID',677),('SCORE',778),('PLANET',877)]:
        f(c,label,10,MUTED,(x,236),'mc')
    for i,(name,score,level) in enumerate(app.store.scores[:8]):
        y = 259+26*i
        color = [GOLD,ICE,(255,151,100)][i] if i<3 else WHITE
        f(c,f'{i+1:02}',12,color,(617,y),'mc')
        f(c,name,14,color,(677,y),'mc')
        f(c,f'{score:,}',12,color,(833,y-6),'tr')
        f(c,str(level),12,color,(877,y),'mc')
    c.fill((33,53,78),(32,468,896,2))
    item = app.TITLE_ITEMS[app.menu_i]
    hints = {'PLAY':'CHOOSE YOUR TROOPER', 'ACADEMY':'PRACTICE WITHOUT BUGS',
             'CONTROLS':'REMAP OR TEST BUTTONS', 'EXIT':'RETURN TO ARCADE'}
    f(c,hints.get(item,'LEFT / RIGHT TO CHANGE'),12,ICE,(35,485),'ml')
    f(c,'UP / DOWN   MOVE     A / ENTER   SELECT',12,WHITE,(924,479),'tr')
    c.fill((27,39,64),(0,525,960,15))
    c.fill((66,122,143),(0,525,960,3))
    for i,kind in enumerate(['crawler','spitter','crawler','brute','bomber','crawler','spitter']):
        x = 220 + (t*53+i*117)%810
        img = app.r.enemy_sprite(kind,0,int(t*8)%2,False)
        c.blit(img,img.get_rect(center=(x,516)))
    for i in range(2):
        x = 60+56*i
        img = app.r.player_sprite(i,2,int(t*8),False,i)
        c.blit(img,img.get_rect(center=(x,516)))
        for k in range(3):
            c.fill(ICE if not i else GOLD,(x+17+(t*410+k*171+i*48)%511,510+i*6,10,3))
