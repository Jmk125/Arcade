"""Recessed machinery, painted lanes and instrument lights for Cinder Station."""
import math
import pygame as pg
import mission_style as ms
from station_map import TILE, NAMES

d = pg.draw
INK, STEEL, ICE = ms.INK, ms.STEEL, ms.ICE
IRON = (58, 64, 84)
AMBER = (255, 170, 47)
RED = (255, 68, 64)
CYAN = (61, 217, 249)
MINT = (76, 246, 176)
BLUE = (94, 154, 255)
WHITE = (218, 232, 237)
VIOLET = (191, 135, 255)
AUX = ("ventilation", "cargo", "coolant")
COLORS = dict(entry=AMBER, control=CYAN, core=RED, generator=BLUE, bridgeworks=AMBER,
              cardroom=RED, medbay=MINT, armory=AMBER, ventilation=ICE, cargo=VIOLET,
              coolant=CYAN, foundry=AMBER)


def bays(station):
    spare = iter(AUX)
    for room in station.rooms.values():
        if room.kind != "pad":
            yield room, next(spare, "ventilation") if room.kind == "plain" else room.kind


def panel(s, x, y, w, h, color=IRON):
    d.rect(s, INK, (x-w//2-3, y-h//2-3, w+6, h+7), 0, 6)
    ms.armor(s, x-w//2, y-h//2, w, h, color)


def conduit(s, start, end, color):
    for width, col in ((13, INK), (8, IRON), (3, color)):
        d.line(s, col, start, end, width)


def fan(s, x, y, radius, angle, color):
    for i in range(6):
        a = angle + i*math.tau/6
        pts = [(x+math.cos(a+b)*radius*r, y+math.sin(a+b)*radius*r)
               for b, r in ((0,.23), (.13,.91), (.7,.84), (.38,.32))]
        d.polygon(s, IRON, pts)
        d.line(s, color, pts[0], pts[1], 2)
    ms.collar(s, x, y, 10, color)


def cabinet(s, x, y, k, side):
    if k == "medbay":
        panel(s, x, y, 66, 108, ICE)
        panel(s, x, y-3, 48, 84, (45, 113, 134))
        d.rect(s, INK, (x-20, y-40, 40, 74), 0, 12)
        d.circle(s, STEEL, (x, y-24), 10)
        d.rect(s, STEEL, (x-13, y-12, 26, 38), 0, 9)
        for u in (-27, 25):
            d.rect(s, MINT, (x+u, y-23, 3, 42))
        for a,b in ((6,16),(16,6)):
            d.rect(s, RED, (x-a//2, y+44-b//2, a, b))
    elif k == "armory":
        panel(s, x, y, 84, 102)
        for j in (-24, 0, 24):
            u = x+j
            d.rect(s, INK, (u-10, y-40, 20, 80))
            d.rect(s, STEEL, (u-3, y-35, 6, 58))
            d.rect(s, AMBER, (u-6, y-32, 12, 5))
            d.rect(s, ICE, (u-5, y-14, 10, 27))
            d.rect(s, IRON, (u-8, y+18, 16, 17))
            d.line(s, AMBER, (u, y+4), (u+side*8, y+12), 4)
    elif k == "generator":
        panel(s, x, y, 94, 134)
        for j in (-48, 48):
            ms.grille(s, x-32, y+j-6, 64, 2)
        for j in range(-2, 3):
            panel(s, x, y+j*16, 66, 11, (179, 88, 42))
        for u in (-38, 38):
            d.rect(s, ICE, (x+u-2, y-37, 4, 74))
    elif k == "bridgeworks":
        panel(s, x, y, 96, 96)
        for j in (-1, 1):
            conduit(s, (x+j*24, y-44), (x+j*24, y-110), STEEL)
            panel(s, x+j*24, y-99, 24, 22, AMBER)
        for r,c in ((44, INK), (40, AMBER), (35, INK)):
            d.circle(s, c, (x,y), r)
    elif k == "cardroom":
        panel(s, x, y, 88, 106)
        for j in (-1, 1):
            u = x+j*19
            panel(s, u, y, 32, 86, STEEL)
            ms.grille(s, u-10, y-33, 20, 3)
            d.rect(s, INK, (u-9, y-6, 18, 24))
            ms.grille(s, u-9, y+24, 18, 2)
    elif k == "entry":
        panel(s, x, y, 60, 118)
        for j in (-42, 42):
            ms.grille(s, x-19, y+j-7, 38, 3)
        d.rect(s, INK, (x-19, y-28, 38, 56))
        for j in range(3):
            v = y-20+j*15
            d.lines(s, AMBER, False, [(x-11,v+9),(x,v),(x+11,v+9)], 4)


def glow(s, x, y, color, radius):
    """Soft stepped light baked only on clear floor sections."""
    light = pg.Surface((radius*2, radius*2))
    for i in range(12, 0, -1):
        tint = tuple(int(c*.25*(1-i/13)**2) for c in color)
        d.circle(light, tint, (radius, radius), radius*i//12)
    s.blit(light, (x-radius, y-radius), special_flags=pg.BLEND_RGB_ADD)


def services(s, x, y, w, h, k, color):
    # A separate plumbing / cable layout for each kind of equipment.
    for side in (-1, 1):
        u = x+side*(w-87)
        if k in ("medbay", "armory", "cardroom", "entry", "generator", "bridgeworks"):
            glow(s, u, y, color, 87)
            for a in (-1,1):
                pipe_x = u + 48*side
                d.lines(s, INK, False, [(u,y+a*35),(pipe_x,y+a*57),(pipe_x,y+a*(h-55))], 9)
                d.lines(s, STEEL, False, [(u,y+a*35),(pipe_x,y+a*57),(pipe_x,y+a*(h-55))], 3)
                for j in range(3):
                    d.rect(s, color, (pipe_x-4,y+a*(74+10*j),9,3))
        if k in ("medbay", "armory", "cardroom"):
            panel(s,u,y-102,76,32)
            d.rect(s, INK, (u-32,y-113,64,22))
            if k == "medbay":
                d.lines(s, MINT, False, [(u+a,y-102+b) for a,b in
                        ((-29,0),(-18,0),(-14,-4),(-10,4),(-5,-9),(0,8),(4,0),(12,0),(15,-3),(18,0),(29,0))], 2)
            elif k == "armory":
                for i in range(7):
                    a = u-26+8*i
                    d.rect(s, AMBER, (a,y-106,5,12))
                    d.polygon(s, WHITE, [(a,y-107),(a+4,y-107),(a+2,y-111)])
            else:
                d.circle(s, RED, (u,y-102),9,2)
                d.circle(s, RED, (u,y-102),4)
                for dx in (-1,1):
                    d.line(s, RED, (u+dx*13,y-102),(u+dx*28,y-102),2)
        if k in AUX:
            # Only the outer two tile rows are guaranteed free of pits.
            for sign in (-1,1):
                v = y+sign*(h-29)
                a = x+side*(w-73)
                for j in (-1,1):
                    d.line(s, INK, (a-66,v+23*j),(a+66,v+23*j),6)
                    d.line(s, color, (a-65,v+23*j),(a+65,v+23*j),2)
            for i in range(-3,4):
                a = x+side*(w-20)
                if k == "cargo":
                    d.lines(s, color, False, [(a-6,y+i*21-4),(a,y+i*21+3),(a+6,y+i*21-4)],3)
                elif k == "ventilation":
                    ms.grille(s,a-12,y+i*21-7,24,3)
                else:
                    d.rect(s, INK, (a-10,y+i*21-11,20,22))
                    d.rect(s, STEEL, (a-7,y+i*21-11,14,19))
                    d.rect(s, CYAN, (a-4,y+i*21-10,7,16))
        if k == "control":
            for sign in (-1,1):
                glow(s, x+side*186, y+sign*86, CYAN, 90)
                panel(s, x+side*180, y+sign*158, 120, 28)
                for i in range(9):
                    d.rect(s, CYAN if i%3 else MINT, (x+side*180-51+i*12, y+sign*158-5, 6, 10))
        if k == "core":
            for sign in (-1,1):
                a,v = x+side*262, y+sign*145
                glow(s, a, v, RED, 82)
                conduit(s, (a,v), (x+side*176, y+sign*100), (164,74,53))
                panel(s, a, v, 68, 88)
                for j in (-20,0,20):
                    panel(s,a+j,v,12,62,(170,73,45))
                    d.rect(s, AMBER,(a+j-2,v-21,4,42))
        if k == "foundry":
            for sign in (-1,1):
                a,v = x+side*174,y+sign*28
                panel(s,a,v,144,24)
                ms.grille(s,a-62,v-6,124,2)
                for j in (-1,1):
                    d.rect(s, AMBER, (a+j*55-3,v-5,6,10))


def fittings(s, room, k):
    x,y = int(room.x), int(room.y)
    w,h = room.w*TILE//2, room.h*TILE//2
    color = COLORS[k]
    services(s, x, y, w, h, k, color)
    # Leave the central four-tile doorway lanes and all pool tiles exposed.
    if k in AUX:
        for side in (-1,1):
            for sign in (-1,1):
                u, v = x+side*(w-73), y+sign*(h-29)
                panel(s, u, v, 112, 38)
                if k == "cargo":
                    for j in (-34, 0, 34):
                        panel(s, u+j, v, 28, 28, (105, 78, 130))
                        for a in (-1,1):
                            d.line(s, ICE, (u+j-9,v+a*9), (u+j+9,v-a*9), 2)
                elif k == "coolant":
                    for j in (-32,0,32):
                        panel(s, u+j, v, 23, 32, STEEL)
                        d.rect(s, INK, (u+j-7, v-12, 14, 24))
                        d.rect(s, CYAN, (u+j-5, v-6, 10, 16))
                else:
                    for j in (-34,0,34):
                        d.circle(s, INK, (u+j,v), 17)
        return
    if k == "foundry":
        panel(s,x,y-h+31,142,48)
        d.rect(s,INK,(x-58,y-h+14,116,34))
        for i in range(9):
            d.rect(s, (255,86,12), (x-55+i*13,y-h+17,8,28))
            d.rect(s, AMBER, (x-55+i*13,y-h+29,8,16))
        for side in (-1,1):
            u = x+side*62
            conduit(s, (u, y-h+12), (u, y+h-12), STEEL)
            for j in range(-6,7):
                panel(s, u, y+j*36, 16, 9, AMBER)
        return
    # Wear plates along both side walls. Gaps keep the exits distinct.
    for side in (-1, 1):
        for sign in (-1, 1):
            u = x+side*(w-18)
            v = y+sign*(h-18)
            d.lines(s, color, False, [(u-side*54,v),(u,v),(u,v-sign*54)], 3)
            ms.grille(s, u-side*32-15, v-sign*20-7, 30, 3)
    if k == "core":
        for rad in (118, 178, 236):
            box = (x-rad, y-20-round(rad*.82), rad*2, round(rad*1.64))
            d.ellipse(s, INK, box, 12)
            d.ellipse(s, IRON, box, 7)
        for i in range(16):
            a = i*math.tau/16
            u,v = x+round(232*math.cos(a)), y-20+round(190*math.sin(a))
            panel(s, u,v,34,24)
        return
    if k == "control":
        for j in range(-96,97,24):
            length = int(math.sqrt(104**2-j*j))
            d.line(s, (43,75,88), (x+j,y-length), (x+j,y+length))
            d.line(s, (43,75,88), (x-length,y+j), (x+length,y+j))
        for radius in (36, 72, 104):
            d.circle(s, (47,117,138), (x,y), radius, 2)
        for side in (-1,1):
            for j in (-1,0,1):
                u,v = x+side*186, y+j*86
                panel(s, u,v,106,72)
                d.rect(s, INK, (u-42,v-26,84,40))
                ms.grille(s, u-34,v+17,68,2)
        return
    if k == "entry":
        for j in range(-3,4):
            v = y+j*38
            d.lines(s, (149,112,61), False, [(x-34,v+9),(x,v-8),(x+34,v+9)], 6)
    if k == "cardroom":
        for radius in (43,52):
            d.circle(s, (159, 58, 56), (x,y), radius, 3)
    if k == "medbay":
        for a,b in ((14,44),(44,14)):
            d.rect(s, MINT, (x-a//2, y+86-b//2, a, b))
    for side in (-1,1):
        u = x+side*(w-87)
        if k in ("generator", "bridgeworks"):
            conduit(s, (u,y), (x,y-74), (63,86,112))
        cabinet(s, u, y, k, side)
        if k in ("armory","medbay"):
            panel(s, u,y+90,74,28)
            ms.grille(s,u-28,y+84,56,2)


def instruments(app, s, station, cx, cy, t):
    """Visible instrument faces only. The rest is cached on the station deck."""
    for room,k in bays(station):
        x,y = int(room.x)-cx, int(room.y)-cy
        w,h = room.w*TILE//2, room.h*TILE//2
        if not (-w < x < s.get_width()+w and -h < y < s.get_height()+h):
            continue
        color = COLORS[k]
        name = NAMES.get(k, k.upper())
        v = y+h-(74 if k in AUX else 23)
        width = len(name)*9+30
        d.rect(s, INK, (x-width//2, v-10, width, 20), 0, 4)
        for side in (-1,1):
            d.rect(s, color, (x+side*(width//2-6)-1,v-6,3,12))
        app.fonts.text(s, name, 8, color, (x,v), "mc")
        if k == "foundry":
            for i in range(9):
                level = int(11+8*math.sin(i*2.4+t*7))
                d.rect(s, (255, 226, 90), (x-55+i*13,y-h+45-level,8,level))
        if k == "core":
            for i in range(16):
                a = i*math.tau/16
                u,v = x+round(232*math.cos(a)), y-20+round(190*math.sin(a))
                on = (i-int(t*6))%8 < 2
                d.rect(s, AMBER if on else (116,42,36), (u-9,v-4,18,8))
        if k == "control":
            for i in range(6):
                a = t*1.7-i*.08
                d.line(s, CYAN if i==0 else (36,97,106), (x,y),
                       (x+math.cos(a)*102,y+math.sin(a)*102), 2)
            for j in range(7):
                d.circle(s, MINT, (x+int(79*math.sin(j*5)),y+int(45*math.cos(j*7))), 3)
        for side in (-1,1):
            u = x+side*(w-87)
            if k == "control":
                for j in (-1,0,1):
                    v = y+j*86
                    for b in range(10):
                        level = int(17+12*math.sin(t*3+b*1.6+j*4+side))
                        d.rect(s, CYAN if j else MINT, (x+side*186-38+b*8,v+10-level,5,level))
            elif k == "generator":
                speed = 12 if station.power else 2
                for j in range(-2,3):
                    hot = (int(t*speed)+j)%5
                    c = (WHITE if hot==0 else CYAN) if station.power else (BLUE if hot==0 else INK)
                    d.rect(s, c, (u-22, y+j*16-2, 44, 4))
            elif k == "bridgeworks":
                linked = any(c.done for c in station.consoles if c.kind=="bridge")
                fan(s, u,y,34, side*t*(1.6 if linked else .24), MINT if linked else AMBER)
            elif k == "cardroom":
                for j in (-1,1):
                    d.rect(s, MINT if station.card else RED, (u+j*19-5, y+1, 10, 5))
                v = y+int(34*math.sin(t*2))
                d.line(s, MINT if station.card else RED, (u-35,v), (u+35,v), 2)
            elif k == "medbay":
                v = y+int(32*math.sin(t*2))-3
                d.rect(s, MINT, (u-18,v,36,3))
                d.rect(s, WHITE, (u-11,v,22,1))
            elif k == "entry":
                v = y+int(t*90%200)-100
                d.rect(s, AMBER, (x+side*56-2,v,4,24))
            elif k == "ventilation":
                for sign in (-1,1):
                    for j in (-34,0,34):
                        fan(s, u+14*side+j,y+sign*(h-29),16,t*side*2,STEEL)
            elif k == "coolant":
                for sign in (-1,1):
                    for j in (-32,0,32):
                        v = y+sign*(h-29)+8-int((t*11+j*.4)%14)
                        d.circle(s, WHITE, (u+14*side+j,v), 2)
