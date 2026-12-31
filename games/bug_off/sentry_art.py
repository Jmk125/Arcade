"""Salvage sentry. Mirrored armor halves with a swiveling weapon."""
from functools import lru_cache
import math
import pygame as pg

INK = (9, 13, 29)
WHITE = (241, 254, 255)
GOLD = (255, 191, 55)
CYAN = (74, 233, 255)
HALF = (
    "          ####",
    "  ####   #wwww",
    " #wwww# #wssss",
    " #sppp##swpppp",
    "#wpppp##sppppp",
    "#sppppw#spp###",
    "#spppps#ss####",
    "#s#ss#sww#####",
    "#s####sdd#####",
    "#dppppd##d####",
    " #dddd# #sd###",
    " #cccc#  #ssdd",
    "  ####    ####",
)


@lru_cache(maxsize=4)
def hull(color):
    colors = dict(w=WHITE, p=color, s=(145, 173, 196), d=(53, 72, 99), c=CYAN)
    colors["#"] = INK
    img = pg.Surface((28, 13), pg.SRCALPHA)
    for y, row in enumerate(HALF):
        for x, key in enumerate(row + row[::-1]):
            if key != " ":
                img.set_at((x, y), colors[key])
    return img


def draw(s, p, x, y, cx, cy, t, color):
    phase = t*2
    u, v = round(x+25*math.cos(phase)), round(y-36+7*math.sin(phase))
    cooldown = p.gear_cd["drone"]
    firing = p.drone_hit and cooldown > .29
    if p.drone_hit and cooldown > .2:
        tx, ty = p.drone_hit[0]-cx, p.drone_hit[1]-cy
        angle = math.atan2(ty-v, tx-u)
    else:
        angle = math.atan2(p.face[1], p.face[0]) + .32*math.sin(phase)
    dx, dy = math.cos(angle), math.sin(angle)
    tip = round(u+dx*10), round(v+dy*10)
    if firing:
        pg.draw.line(s, GOLD, (u,v), (tx,ty), 3)
        pg.draw.line(s, WHITE, (u,v), (tx,ty))
        pg.draw.circle(s, GOLD, (tx,ty), 4, 1)
    for side in (-1,1):
        a = u + side*10
        length = 4 + round(1.5*math.sin(t*27+side))
        pg.draw.polygon(s, (34,132,247), [(a-2,v+6),(a+2,v+6),(a,v+6+length)])
        s.fill(CYAN, (a-1,v+6,2,length-1))
        s.fill(WHITE, (a-1,v+5,2,2))
    s.blit(hull(tuple(color)), (u-14,v-7))
    pg.draw.line(s, INK, (u,v), tip, 5)
    pg.draw.line(s, (155,184,202), (u,v), tip, 2)
    pg.draw.circle(s, INK, (u,v), 5)
    pg.draw.circle(s, GOLD if not firing else WHITE, (u+round(dx),v+round(dy)), 3)
    s.fill(WHITE, (u-1,v-2,2,2))
    if firing:
        pg.draw.circle(s,GOLD,tip,4)
        pg.draw.circle(s,WHITE,tip,2)
