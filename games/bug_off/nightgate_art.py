"""Art for the Ancient Gate and the Dark Between."""
from world_depth import place
import math
import random
import pygame as pg

import nightgate as N
import between_art as ruins
from between_art import floor, mask, stalker, hand

d = pg.draw
INK = (6, 5, 12)
STONE = (112, 104, 128)
PALE = (232, 232, 240)
VIOLET = (178, 120, 255)
RED = (255, 52, 52)
GOLD = (226, 200, 120)


def relic(s, x, y, t=0.0):
    pts = [(x, y - 15), (x + 10, y - 2), (x, y + 11), (x - 10, y - 2)]
    d.circle(s, (110, 80, 170), (x, y - 2), 15 + math.sin(t * 4) * 2, 2)
    d.polygon(s, INK, [(x, y - 19), (x + 14, y - 2), (x, y + 15), (x - 14, y - 2)])
    d.polygon(s, VIOLET, pts)
    d.line(s, PALE, (x, y - 11), (x - 5, y - 2), 3)


def arch(s, x, y, t, rings=0, opened=False, waking=0.0):
    """The gate standing on the planet. x, y is the spot in front of it."""
    cx, cy = x, y - 74
    d.ellipse(s, INK, (x - 82, y - 16, 164, 40))
    d.ellipse(s, (78, 72, 92), (x - 76, y - 14, 152, 32))
    if opened or waking > 0:
        k = 1.0 if opened else waking
        d.circle(s, INK, (cx, cy), 56 * k + 4)
        d.circle(s, (20, 8, 40), (cx, cy), 56 * k)
        for i in range(5):
            radius = (53-i*9)*k
            d.circle(s, (58-i*8, 21-i*4, 110-i*18), (cx, cy), radius)
            a = t*2 + i*2
            d.arc(s, VIOLET, (cx-radius, cy-radius, radius*2, radius*2), a, a+1.4, 2)
        for i in range(34):
            f = (i / 34 + t * 0.25) % 1
            a = i * 2.4 + t * 2.2
            r = 54 * k * (1 - f * 0.85)
            col = (int(90 + 140 * f), int(40 + 80 * f), 255)
            d.line(s, col, (cx + math.cos(a) * r, cy + math.sin(a) * r),
                   (cx + math.cos(a + 0.7) * r * 0.8, cy + math.sin(a + 0.7) * r * 0.8), 3)
        d.circle(s, INK, (cx, cy), 9 * k)
    for i in range(12):                                             # the stones of the ring
        a = math.pi * (0.78 + i * 1.44 / 11)
        u, v = cx + math.cos(a) * 70, cy + math.sin(a) * 70
        d.circle(s, INK, (u, v), 17)
        d.circle(s, STONE, (u, v), 14)
        d.circle(s, (138, 130, 154), (u - 4, v - 4), 5)
    for side in (-1, 1):
        d.rect(s, INK, (cx + side * 62 - 17, cy + 30, 34, 56), 0, 4)
        d.rect(s, STONE, (cx + side * 62 - 14, cy + 33, 28, 50), 0, 3)
        u = cx + side*62
        d.rect(s, (147, 136, 171), (u-12, cy+35, 3, 43))
        d.rect(s, INK, (u-14, cy+73, 28, 5))
        for j in range(3):
            v = cy + 41 + 10*j
            d.lines(s, VIOLET if opened else INK, False,
                    [(u-7, v), (u, v+5), (u+7, v)], 3)
    for i in range(3):                                              # one socket per relic
        u, v = cx + (i - 1) * 52, cy - (78 if i == 1 else 58)
        d.circle(s, INK, (u, v), 12)
        if i < rings:
            d.circle(s, VIOLET, (u, v), 9)
            d.circle(s, PALE, (u - 2, v - 2), 3)
        else:
            d.circle(s, (46, 42, 58), (u, v), 9)


def planet(r, s, o, cx, cy, t):
    x, y = o.x - cx, o.y - cy
    if not o.done:  # The sealed arch is drawn by field_art.history.
        place(r, y, arch, s, x, y, t, o.placed, o.phase == "enter", 1 - o.timer / N.OPENING if o.phase == "opening" else 0.0)
    for i, (a, b) in enumerate(o.sites):
        u, v = a - cx, b - cy
        d.ellipse(s, INK, (u - 22, v - 6, 44, 20))
        d.ellipse(s, (86, 80, 100), (u - 18, v - 5, 36, 14))
    for a, b in o.relics.values():
        relic(s, a - cx, b - cy - 12 + math.sin(t * 3 + a) * 3, t)
    if o.phase == "gather":
        r.fonts.text(s, "RELICS %d/3" % o.placed, 8, VIOLET, (x, y + 30), "mc")
    elif o.phase == "opening":
        r.fonts.text(s, "OPENING %d" % math.ceil(o.timer), 8, PALE, (x, y + 30), "mc")
    elif not o.done and not o.g.dive:
        r.fonts.text(s, "STEP THROUGH", 8, PALE, (x, y + 30), "mc")


# ---- the realm ----------------------------------------------------------------------------------------------
_light = None
_beams = None


def mask_eyes(s, x, y, t, size=1.0, color=VIOLET):
    for side in (-1, 1):
        ruins.glow(s,x+side*22*size,y+2*size,19,(142,24,37) if color==RED else (85,34,153))
        d.circle(s, color, (x + side * 22 * size, y + 2 * size), max(3, 5 * size + math.sin(t * 7)))
        d.circle(s, PALE, (x + side * 22 * size, y + 2 * size), max(1, 2 * size))


def lightmap(o, cx, cy):
    """What can be seen: brighter shapes painted over near-blackness, at half size."""
    global _light, _beams
    if _light is None:
        _light = pg.Surface((480, 270))
        _beams = pg.Surface((480, 270))
    s = _light
    s.fill((30, 27, 52))

    def at(x, y):
        return ((x - cx) / 2, (y - cy) / 2)
    for q in o.shots:                                               # each shot lights what it passes
        d.circle(s, (96, 72, 46), at(q[0], q[1]), 24)
    for i, (bx, by) in enumerate(N.BEACONS):
        if o.lit[i] and not o.spent[i]:
            big = 1.45 if o.king and o.king.state == "stunned" and getattr(o, "flare", -1) == i else 1.0
            flick = 1 + math.sin(o.time * 6 + i) * 0.03
            for step in range(16, 0, -1):
                k = step/16
                strength = (1-k*k)**1.5
                col = (30+int(190*strength), 27+int(160*strength), 52+int(203*strength))
                d.circle(s, col, at(bx, by), N.BEACON_GLOW * k * big * flick / 2)
    if o.phase == "run":
        for k, col in ((1.0, (80, 50, 130)), (0.6, (170, 130, 255))):
            d.circle(s, col, at(*N.ENTRY), 90 * k)
    ambient = s
    s = _beams
    s.fill((0,0,0))
    for step in range(9):
        f = step/8
        long, wide = 1-.26*f, 1.12-.46*f
        col = (49+int(206*f), 44+int(198*f), 52+int(162*f))
        for m in o.souls:
            if m.down or not m.lamp or o.lights_out:
                continue
            reach = N.LAMP * long * 1.05
            pts = [at(m.x, m.y)]
            for j in range(9):
                a = m.aim + N.HALF * wide * (j / 4 - 1)
                pts.append(at(m.x + math.cos(a) * reach, m.y + math.sin(a) * reach))
            d.polygon(s, col, pts)
        for x, y, m in o.dropped + [[t.x, t.y, t.holds] for t in o.things if t.kind == "hand" and t.holds]:
            d.circle(s, col, at(x, y), 44 * long * wide)
    for m in o.souls:
        if not m.down:
            d.circle(s, (140, 128, 126), at(m.x, m.y), N.FOOT / 2)
            d.circle(s, (255, 244, 228), at(m.x, m.y), N.FOOT / 2.9)
        else:
            d.circle(s, (120, 60, 60), at(m.x, m.y), 20)
    s.blit(ambient,(0,0),special_flags=pg.BLEND_RGB_MAX)
    for x, y, size, age, col in o.bursts:
        d.circle(s, (200, 180, 220), at(x, y), size * (0.5 + age) / 2)
    return pg.transform.smoothscale(s, (960, 540))


def draw(r, c, o, t):
    cx, cy = o.cam
    cx, cy = int(cx), int(cy)
    s = pg.Surface((960, 540))
    s.blit(floor(), (0, 0), (cx, cy, 960, 540))

    def on(x, y, edge=140):
        return -edge < x - cx < 960 + edge and -edge < y - cy < 540 + edge
    for i, (bx, by) in enumerate(N.BEACONS):                        # the beacons themselves
        if on(bx, by):
            u, v = bx - cx, by - cy
            ruins.altar(s,u,v,i,o.lit[i],o.spent[i])
    for t_ in o.things:
        if not on(t_.x, t_.y):
            continue
        x, y = t_.x - cx, t_.y - cy
        if t_.kind == "stalker":
            stalker(s, x, y, o.time, t_.flash > 0)
        elif t_.kind == "hand":
            hand(s, x, y, o.time, t_.flash > 0)
        elif t_.awake:                                              # the mimic shows its true shape
            ruins.mimic(s,x,y,o.time,t_.flash>0)
        else:
            ruins.altar(s,x,y+8,0,False,False)
    k = o.king
    if k and o.phase in ("mask", "night", "shatter"):
        mask(s, k.x - cx, k.y - cy - 20, o.time, 1.0, k.flash > 0)
    elif k and o.phase == "court":
        for i, (mx, my) in enumerate(o.masks):
            if i == o.real:                                         # only the true one has a shadow
                d.ellipse(s, (4, 2, 8), (mx - cx - 44, my - cy + 50, 88, 30))
            mask(s, mx - cx, my - cy, o.time + i, 0.62, i == o.real and k.flash > 0, tendrils=False)
    for m in o.souls:
        x, y = m.x - cx, m.y - cy
        d.ellipse(s, INK, (x - 13, y + 7, 26, 10))
        a = m.aim
        direction = int(round((a + math.pi / 2) / (math.pi / 4))) % 8
        img = r.player_sprite(m.p.i, direction, int(m.step) % 2 if not m.down else 0, False, m.p.suit)
        if m.down:
            img = pg.transform.rotate(img, 90)
        if m.inv <= 0 or int(t * 14) % 2:
            s.blit(img, img.get_rect(center=(x, y - 3)))
    s.blit(lightmap(o, cx, cy), (0, 0), special_flags=pg.BLEND_RGB_MULT)

    # ---- things that give off their own light, drawn after the darkness
    ruins.dust(s,cx,cy,o.time)
    for x, y, owner in o.dropped:
        ruins.lantern(s,x-cx,y-cy,o.time)
    goal = o.goal()
    for i, (bx, by) in enumerate(N.BEACONS):
        if not on(bx, by):
            continue
        u, v = bx - cx, by - cy - 56
        if o.lit[i] and not o.spent[i]:
            # Keep the fire behind the floating masks during the court trial.
            if o.phase != "court" or all(math.dist((u,v),(mx-cx,my-cy))>68 for mx,my in o.masks):
                ruins.fire(s,u,v,o.time)
            if o.phase=="night" and k and k.state!="stunned":
                d.circle(s,(113,76,168),(u,v+56),175,2)
        elif goal == (bx, by) and o.phase == "seek":
            ruins.spark(s,u,v,o.time)
    for t_ in o.things:
        if not on(t_.x, t_.y, 0):
            continue
        x, y = t_.x - cx, t_.y - cy
        if t_.kind == "mimic" and not t_.awake:                     # looks just like a beacon's spark
            ruins.spark(s,x,y-48,o.time+.25)
        elif t_.kind == "stalker":
            for side in (-4, 4):
                d.circle(s, RED, (x + side, y - 33), 2)
        elif t_.kind == "hand" and t_.holds:
            ruins.lantern(s,x,y-20,o.time)
    if o.phase == "run":
        arch(s, N.ENTRY[0] - cx, N.ENTRY[1] - cy + 40, o.time, 3, True)
    if k and o.phase in ("mask", "night", "shatter"):
        u, v = k.x - cx, k.y - cy - 20
        if k.state == "stare":
            mask_eyes(s, u, v, o.time, 1.25, RED)
        elif k.state != "stunned":
            mask_eyes(s, u, v, o.time, 1.0)
    for q in o.orbs:
        ruins.glow(s,q[0]-cx,q[1]-cy,22,(96,44,144))
        d.circle(s, (130, 60, 220), (q[0] - cx, q[1] - cy), 9)
        d.circle(s, PALE, (q[0] - cx, q[1] - cy), 3)
    for q in o.shots:
        d.line(s, (255, 214, 120), (q[0] - cx, q[1] - cy), (q[0] - cx - q[2] * 0.022, q[1] - cy - q[3] * 0.022), 4)
    for x, y, size, age, col in o.bursts:
        d.circle(s, col, (x - cx, y - cy), size * (0.35 + age * 1.3), max(1, int(8 * (1 - age / 0.55))))
    for m in o.souls:
        if m.down:
            x, y = m.x - cx, m.y - cy
            d.circle(s, RED, (x, y), 26 + math.sin(o.time * 5) * 3, 2)
            if m.revive:
                d.arc(s, (115, 254, 155), (x - 32, y - 32, 64, 64), 0, math.tau * m.revive / 2.5, 5)
    if goal and not (0 < goal[0] - cx < 960 and 0 < goal[1] - cy < 540):
        a = math.atan2(goal[1] - cy - 270, goal[0] - cx - 480)
        u, v = 480 + math.cos(a) * 430, 270 + math.sin(a) * 232
        d.polygon(s, VIOLET, [(u + math.cos(a) * 17, v + math.sin(a) * 17),
                              (u + math.cos(a + 2.5) * 13, v + math.sin(a + 2.5) * 13),
                              (u + math.cos(a - 2.5) * 13, v + math.sin(a - 2.5) * 13)])
    if o.shake > 0:
        c.fill(INK)
        c.blit(s, (random.randint(-4, 4), random.randint(-4, 4)))
    else:
        c.blit(s, (0, 0))
    hud(r, c, o)


def hud(r, c, o):
    f = r.fonts
    for n, m in enumerate(o.humans()):
        x = 14 + n * 236
        d.rect(c, INK, (x, 10, 224, 34), 0, 7)
        f.text(c, m.p.name, 12, m.p.COLORS[m.p.i], (x + 10, 27), "ml")
        d.rect(c, (70, 30, 44), (x + 58, 19, 154, 16))
        if not m.down:
            d.rect(c, (115, 254, 155), (x + 58, 19, int(154 * max(0, min(1, m.p.hp / m.p.mhp))), 16))
        for j in range(1,10):
            d.rect(c, INK, (x+58+int(j*15.4),19,2,16))
    d.rect(c, INK, (820, 10, 126, 34), 0, 7)
    for i in range(3):
        u = 846 + i*37
        color = VIOLET if o.lit[i] and not o.spent[i] else (74,64,98)
        ruins.diamond(c,u,27,16,15,color)
        ruins.sigil(c,u,27,i,PALE if o.lit[i] and not o.spent[i] else INK)
    k = o.king
    if k and o.phase in ("mask", "court", "night"):
        d.rect(c, INK, (250, 492, 460, 40), 0, 8)
        for side in (-1,1):
            ruins.diamond(c,480+side*217,503,6,8,GOLD)
        f.text(c, "THE FACELESS KING", 8, PALE, (480, 503), "mc")
        d.rect(c, (60, 30, 70), (262, 514, 436, 10))
        part = {"mask": 0, "court": 1, "night": 2}[o.phase]
        total = (2 - part + max(0, k.hp) / k.full) / 3
        d.rect(c, VIOLET, (262, 514, int(436 * total), 10))
        for j in (1, 2):
            d.rect(c, INK, (262 + 436 * j // 3, 514, 3, 10))
    if o.phase in ("seek", "night", "run"):
        label = {"seek": "LIGHT THE BEACONS", "night": "LURE THE KING", "run": "RETURN TO THE GATE"}[o.phase]
        d.rect(c, INK, (618,10,202,34),0,5)
        f.text(c,label,8,PALE,(719,27),"mc")
    if o.phase == "seek":
        goal = o.goal()
        i = N.BEACONS.index(goal)
        close = any(math.dist((m.x,m.y),goal) < 60 and not m.down for m in o.humans())
        if close or o.progress[i]:
            d.rect(c, INK, (354,488,252,44),0,5)
            label = "HOLD ACTION TO IGNITE" if close else "RETURN TO SHRINE"
            f.text(c,label,8,PALE,(480,502),"mc")
            for j in range(20):
                color = VIOLET if j < int(o.progress[i]*20) else (55,44,78)
                d.rect(c,color,(371+11*j,515,9,8))
    if o.until > 0:
        f.text(c, o.message, 12, PALE, (480, 78), "mc")
    veil = None
    if o.clock < 1.2 and o.phase == "seek" and o.time < 1.3:
        veil = 255 * (1 - o.clock / 1.2)
    elif o.phase == "out":
        veil = 255 * min(1.0, o.clock / 1.5)
    if veil:
        v = pg.Surface(c.get_size())
        v.set_alpha(int(veil))
        c.blit(v, (0, 0))
