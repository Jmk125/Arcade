"""Mission opening. Drive the entire shot from the pausable intro clock."""
import math
import pygame as pg
import game as G
from dropship import INK, STEEL, LIGHT, PLATE, GOLD, ICE, clamp


def ease(x):
    x = clamp(x)
    return x*x*(3-2*x)


def capsule(s, x, y, age, team):
    d = pg.draw
    if age < 0:
        # The exhaust trails the capsule, then braking jets flare below.
        for side in (-1, 1):
            u = x+side*14
            for width, length, color in [(7, 90, (255, 84, 30)), (4, 59, GOLD), (2, 38, LIGHT)]:
                tip = y-37-length*clamp(-age*4)*(1+.14*math.sin(80*age+side))
                d.polygon(s, color, [(u-width,y-36),(u+width,y-36),(u,tip)])
            if age > -.38:
                d.polygon(s, ICE, [(u-5,y),(u+5,y),(u+side*7,y+24)])
    d.polygon(s, INK, [(x-22,y-32),(x-13,y-48),(x+13,y-48),(x+22,y-32),
                       (x+22,y-2),(x+16,y+5),(x-16,y+5),(x-22,y-2)])
    d.rect(s, STEEL, (x-13,y-43,26,7))
    d.rect(s, team, (x-10,y-46,20,4))
    for side in (-1,1):
        u = x+side*17
        d.rect(s, PLATE, (u-3,y-33,7,30))
        d.rect(s, team, (u-3,y-28,7,11))
        d.rect(s, LIGHT, (u-3,y-33,7,3))
        d.rect(s, STEEL, (u-3,y-10,7,6))
        d.rect(s, ICE if age>G.HATCH_OPEN else GOLD, (u-2,y-15,5,3))
    gap = round(12*ease((age-G.HATCH_OPEN)/.29))
    for u in (x-12,x+gap):
        s.fill(STEEL,(u,y-34,12-gap,35))
        s.fill(team,(u,y-16,12-gap,5))
        s.fill(LIGHT,(u,y-34,12-gap,2))
        s.fill(INK,(u,y-29,12-gap,9))
        s.fill(ICE,(u,y-27,12-gap,4))
    if not gap:
        s.fill(INK,(x-1,y-34,2,35))


def draw_pods(renderer, surface, g, cx, cy):
    t = G.INTRO_DURATION-g.intro_t
    for p in g.players:
        age = t-G.TOUCHDOWN-p.i*G.POD_STAGGER
        draw_pod(renderer, surface, p, cx, cy, age, g.theme)


def draw_pod(renderer, surface, p, cx, cy, age, theme):
    t = age + G.TOUCHDOWN
    x, y = round(p.x-cx), round(p.y-cy)-50
    team = p.COLORS[p.i]
    if age < 0:
        r = 22+round(14*clamp(-age))
        for a in range(4):
            angle = a*math.pi/2 + t*2
            pg.draw.arc(surface,team,(x-r,y-r,2*r,2*r),angle,angle+.85,2)
        pg.draw.circle(surface,team,(x,y),4,1)
    elif age < .94:
        # Shock front and fragments use fixed angles so pausing freezes them.
        r = int(20+135*age)
        if age < .44:
            pg.draw.ellipse(surface, LIGHT if age<.11 else GOLD,
                            (x-r,y-r//2,2*r,r),2)
        for j in range(36):
            u = age/(.55+.08*(j%6))
            if u >= 1:
                continue
            radius = 14+u*(40+9*(j%8))
            pos = (x+math.cos(2.4*j)*radius,
                   y+math.sin(2.4*j)*radius*.67-24*u*(1-u)*4)
            color = (GOLD, theme["rock"], PLATE, STEEL)[j%4]
            pg.draw.circle(surface,color,pos,int(1+5*(1-u)))
    # The empty capsule sinks into the impact site once the ramp is clear.
    sink = ease((age-1.09)/.52)
    if sink < 1:
        radius = int((1-sink)*(26-13*clamp(-age)))
        if radius:
            pg.draw.ellipse(surface,INK,(x-radius,y-6,2*radius,13))
        old = surface.get_clip()
        surface.set_clip(old.clip((x-28,0,56,y+6)))
        altitude = 119*max(0,-age)+28*max(0,-age)**2
        capsule(surface,x,y-round(altitude)+round(56*sink),age,team)
        surface.set_clip(old)
    if age > G.HATCH_OPEN+.24:
        walk = clamp((age-G.HATCH_OPEN-.24)/.63)
        direction = round(4+4*ease((walk-.66)/.34))%8
        img = renderer.player_sprite(p.i,direction,t*12 if walk<1 else 0,False,p.suit)
        v = y-12+round(59*walk)
        old = surface.get_clip()
        surface.set_clip(old.clip((0,y-13,surface.get_width(),surface.get_height())))
        surface.blit(renderer.shadow,(x-20,v+1))
        surface.blit(img,img.get_rect(center=(x,v)))
        surface.set_clip(old)


def present(renderer, canvas, g):
    t = G.INTRO_DURATION-g.intro_t
    world = renderer.single_world
    w,h = canvas.get_size()
    # Follow the descending pods, hold on the hatches, then widen to gameplay.
    pull = ease((t-2.25)/.95)
    view = pg.Rect(0,0,round(352+288*pull),round(198+162*pull))
    shake = sum(4*clamp(1-age/.3) for p in g.players
                if (age:=t-G.TOUCHDOWN-p.i*G.POD_STAGGER)>=0)
    view.center = (world.get_width()/2+shake*math.sin(91*t),
                   world.get_height()/2-(68+12*(1-ease(t/1.25)))*(1-pull)+shake*math.cos(75*t))
    view.clamp_ip(world.get_rect())
    pg.transform.scale(world.subsurface(view), (w,h), canvas)
    bar = round(52*(1-ease((t-2.68)/.52)))
    if bar:
        canvas.fill(INK,(0,0,w,bar))
        canvas.fill(INK,(0,h-bar,w,bar))
    if bar > 30:
        text = renderer.fonts.text
        text(canvas,f'MISSION {g.level:02d}   /   {g.pname}',18,GOLD,(w//2,bar//2),'mc')
        status = 'ORBITAL DROP' if t<G.TOUCHDOWN else 'TOUCHDOWN' if t<1.94 else 'DEPLOYING'
        text(canvas,g.theme['name'].upper(),12,LIGHT,(28,h-bar//2),'ml')
        text(canvas,status,12,ICE,(w-28,h-bar//2-6),'tr')
