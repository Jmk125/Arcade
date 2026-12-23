"""Extraction shuttle art and the shared departure shot."""
import math
import pygame as pg
import game as G

INK = (12, 17, 36)
STEEL = (67, 85, 114)
PLATE = (155, 180, 198)
LIGHT = (228, 240, 234)
GOLD = (255, 164, 35)
ICE = (81, 235, 255)


def clamp(x):
    return max(0, min(1, x))


def camera(g, w, h):
    # Chase the climb briefly, then let the ship outrun the camera.
    t = max(0, g.ex_clock - G.IGNITION)
    shake = 3 * min(1, t*4) * clamp((1.65-t)*2)
    return (g.ex[0]-w/2 + shake*math.sin(85*t),
            g.ex[1]-h/2 + 8 - 115*clamp(t/1.5)**2 + shake*math.cos(69*t))


def hull():
    s = pg.Surface((192, 160), pg.SRCALPHA)
    d = pg.draw
    for side in (-1, 1):
        def panel(color, *points):
            d.polygon(s, color, [(96+side*x,y) for x,y in points])

        def box(color, x, y, w, h):
            s.fill(color, (96+side*x-(w if side<0 else 0), y, w, h))

        # Swept wings, warning bands and wingtip navigation lights.
        panel(INK,(12,37),(92,91),(94,125),(16,111))
        panel(STEEL,(14,42),(89,93),(91,120),(14,106))
        panel(PLATE,(21,48),(88,94),(88,100),(21,71))
        panel(GOLD,(72,85),(80,91),(80,114),(72,113))
        box(INK,82,104,12,11)
        box((255,67,79) if side<0 else (65,255,142),85,106,8,6)
        # Armored twin nacelles with recessed intakes and exhaust bells.
        box(INK,38,53,30,83)
        box(INK,42,46,22,95)
        box(PLATE,41,56,24,69)
        box(LIGHT,45,49,16,8)
        box(STEEL,59,56,6,68)
        box(INK,44,58,18,22)
        for y in range(60,80,5):
            box(STEEL,45,y,16,2)
        box(GOLD,41,84,24,9)
        box(LIGHT,44,96,4,20)
        box(STEEL,44,129,18,8)
        box(ICE,46,135,14,3)
        # Faceted fuselage and wraparound cockpit.
        panel(INK,(0,1),(11,4),(27,37),(34,108),(27,145),(0,145))
        panel(PLATE,(0,5),(9,8),(23,39),(30,104),(24,139),(0,139))
        panel(LIGHT,(0,5),(8,10),(16,38),(12,92),(0,108))
        panel(STEEL,(20,46),(25,66),(30,106),(21,111))
        panel(INK,(0,24),(13,30),(20,61),(0,53))
        panel((22,111,163),(2,29),(11,34),(16,55),(2,49))
        panel(ICE,(2,30),(11,34),(13,41),(2,37))
        panel(GOLD,(0,67),(17,75),(17,84),(0,76))
        for y in (87,93,99):
            box(STEEL,5,y,11,3)
        box(INK,0,108,26,38)
        box(GOLD,23,111,4,27)
        box(LIGHT,23,111,4,5)
    return s


def board(renderer, surf, g, x, y, t):
    live = sorted((g.players[i] for i in g.boarded), key=lambda p:p.x)
    for i,p in enumerate(live):
        lane = 0 if len(live)==1 else 11*(2*i-1)
        # Approach from the actual final position, then climb through the hatch.
        dx,dy = p.x-g.ex[0],p.y-g.ex[1]
        # Round the nearest wing before turning onto the foot of the ramp.
        side = -1 if dx<0 or (dx==0 and lane<0) else 1
        path = [(dx,dy)]
        if dy<38 and (abs(dx)>32 or dy<0):
            path.extend([(side*102,max(-16,dy)),(side*97,53)])
        path.append((lane,80))
        legs = list(zip(path,path[1:]))
        distance = sum(math.dist(a,b) for a,b in legs)
        start = min(.97, distance/185)
        elapsed = t - i*.12
        if elapsed < start:
            remaining = distance*clamp(elapsed/start) if start else 0
            for a,b in legs:
                length = math.dist(a,b)
                if remaining<=length:
                    break
                remaining -= length
            u = remaining/length if length else 0
            px,py = (a[j]+(b[j]-a[j])*u for j in (0,1))
            facing = round(math.atan2(b[0]-a[0],a[1]-b[1])*4/math.pi)%8
        else:
            u = clamp((elapsed-start)/.73)
            px,py = lane,80-82*u
            facing = 0
            if u>=1:
                continue
        img = renderer.player_sprite(p.i,facing,t*12,False,p.suit)
        pos = img.get_rect(center=(x+px,y+py-3+math.sin(t*36)))
        old = surf.get_clip()
        if elapsed >= start:
            surf.set_clip(old.clip((int(x)-24,int(y)+17,48,100)))
        surf.blit(img,pos)
        surf.set_clip(old)


def draw(renderer, surf, g, x, y, t):
    if "shuttle" not in renderer.cache:
        renderer.cache["shuttle"] = hull()
    d = pg.draw
    x,y = round(x),round(y)
    leaving = g.ex_state=="liftoff"
    landing = g.ex_state=="landing"
    clock = g.ex_clock
    burn = max(0,clock-G.IGNITION) if leaving else 0
    height = 700*(1-clamp(clock/3))**2 if landing else 38*burn+145*burn**3
    power = clamp(burn*3) if leaving else clamp(height/35) if landing else 0
    close = clamp((clock-G.HATCH_CLOSE)/.45) if leaving else clamp((2.98-clock)/.4) if landing else 0
    if height<200:
        radius = int(87-height*.35)
        d.ellipse(surf,(31,29,43),(x-radius,y-33,2*radius,101))
    if burn:
        # Radial grit and an expanding pressure ring under the engines.
        if burn<.85:
            r = int(25+205*burn)
            d.ellipse(surf,(235,182,99),(x-r,y+41-r//2,2*r,r),2)
        for j in range(64):
            u = (burn-j%7*.07)/1.35
            if 0<u<1:
                r = 32+(115+j%13*11)*u
                a = j*2.4
                pos = (x+r*math.cos(a),y+42+r*.52*math.sin(a)-15*math.sin(u*math.pi))
                d.circle(surf,((143,105,81),(209,154,92),(255,218,143))[j%3],pos,int(1+6*(1-u)))
    y -= round(height)
    if y < -190:
        return
    for sign in (-1,1):
        xx = x+53*sign
        if power:plume(surf,xx,y+42,t,power)

    surf.blit(renderer.cache["shuttle"],(x-96,y-94))
    if close<1:
        bottom = y+48+int(45*(1-close))
        d.polygon(surf,INK,[(x-22,y+39),(x+22,y+39),(x+29,bottom),(x-29,bottom)])
        for v in range(y+46,bottom-2,6):
            surf.fill(STEEL,(x-21,v,42,4))
        for sign in (-1,1):
            d.line(surf,GOLD,(x+sign*22,y+45),(x+sign*26,bottom),3)
        for n in range(3):
            v = bottom-8-13*n
            if v>y+46:
                d.lines(surf,ICE if int(t*6)%3==n else PLATE,False,[(x-7,v),(x,v-4),(x+7,v)],2)
    if leaving and clock<G.HATCH_CLOSE:
        board(renderer,surf,g,x,y,clock)
    for side in (-1,1):
        width = int(22*close)
        u = x-22 if side<0 else x+22-width
        surf.fill(STEEL,(u,y+17,width,32))
        if width>4:
            surf.fill(PLATE,(u+2,y+19,width-4,25))
        surf.fill(GOLD if close else (87,255,142),(x+side*17-4,y+12,8,3))


def plume(s,x,y,t,power=1,scale=1):
    # Draw from the engine bell outward. All layers share one moving centerline.
    pulse=math.sin(t*34)
    points=[]
    for i in range(25):
        u=i/24
        bend=u*(10*math.sin(4*t-u*4)+5*math.sin(2*t-u*3))
        points.append((round(x+power*scale*bend),round(y+power*scale*u*114)))
    for n,width,col in [(24,6,(28,74,124)),(18,7,(36,155,235)),(12,8,ICE),
                        (9+round(pulse),5,(184,253,255)),(6,3,(255,255,255))]:
        pg.draw.lines(s,col,False,points[:n+1],max(1,round(width*scale*power)))
    for radius,colour in [(15,(5,24,55)),(10,(9,65,98)),(6,(92,145,162))]:
        r=max(1,round(radius*scale*power))
        glow=pg.Surface((2*r,2*r),pg.SRCALPHA)
        pg.draw.circle(glow,(*colour,115),(r,r),r)
        s.blit(glow,(x-r,y-r),special_flags=pg.BLEND_RGBA_ADD)
