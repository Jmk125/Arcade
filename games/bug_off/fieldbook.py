"""Cabinet menu panels and field reference."""
import math
import pygame as pg
import game as G
import salvage
import title
from title import INK, GOLD, ICE, WHITE, MUTED

PANEL = (18, 30, 54)
SLATE = (31, 48, 76)
GREEN = (126, 245, 163)
SECTIONS = ("CRASH SALVAGE", "WEAPONS & SUPPLIES", "UPGRADES")

# Name, operation, field tip, pixel badge.
PODS = {
    "shield": ("BUBBLE SHIELD", "Blocks incoming damage for both troopers, including meteor hits.",
               "Push through a swarm. Your shield absorbs the hit before Warp Pack triggers.",
               "0011100/1111111/1000001/1010101/1001001/0100010/0011100"),
    "life": ("REINFORCEMENT", "Adds one shared life. A human or CPU return spends one life.",
             "At nine lives the pod stays put. Hold Action near a fallen teammate to call a drop.",
             "0011100/0011100/1111111/1111111/1111111/0011100/0011100"),
    "ammo": ("INFINITE AMMO", "Every gun has unlimited shots until you leave this planet.",
             "Swap guns freely. Your ammo reserves stay intact. Grenades still run out.",
             "0000000/0000000/0110110/1001001/0110110/0000000/0000000"),
    "warp": ("WARP PACK", "Dodges a hit by moving you to a clear spot. Each pack recharges in 15 seconds.",
             "Needs a safe destination. Pauses while hacking, calling a pod or boarding.",
             "0001100/0011000/0110000/1111111/0000110/0001100/0011000"),
    "drone": ("SENTRY DRONE", "A flying sentry follows each trooper and shoots nearby active targets on its own.",
              "Keep moving or use a terminal. Your drone keeps watch while your hands are busy.",
              "0001000/1111111/1011101/0010100/0011100/0100010/0100010"),
    "blade": ("LASER SWORD", "Firing your gun also sweeps a blade through enemies in front of you.",
              "Face a group of crawlers and hold fire. The blade can hit several bugs per swing.",
              "0000011/0000111/0001110/1011100/0111000/0110000/1001000"),
    "arc": ("ARC CANNON", "Fire to send lightning through up to three nearby enemies.",
            "Start near a tight group. Each jump needs another bug within reach.",
            "0000110/0001100/0011000/0111110/0001100/0011000/0110000"),
    "repair": ("REPAIR NANITES", "Restores three health per second to each living trooper.",
               "Take cover and let the nanites work. Fallen teammates still need a drop pod.",
               "0000000/0110110/1111111/1111111/0111110/0011100/0001000"),
    "decoy": ("DECOY BEACON", "Each trooper projects a hologram every six seconds. Nearby bugs target it.",
              "Move away from the projection to escape the swarm. Bosses ignore the lure.",
              "0011100/0010100/0011100/0111110/1011101/0010100/0110110"),
    "orbital": ("ORBITAL STRIKE", "Marks a nearby enemy for a heavy blast every six seconds when targets are present.",
                "The gold ring marks the impact zone. The strike itself cannot hurt your squad.",
                "0001000/0011100/0100010/1101011/0100010/0011100/0001000"),
    "cryo": ("CRYO CANNON", "Fire to spray a cone of ice. Ordinary bugs freeze for 1.6 seconds.",
             "Sweep the crowd with your gun. Shoot frozen targets to shatter them. Bosses resist freezing.",
             "1001001/0101010/0011100/1111111/0011100/0101010/1001001"),
    "gravity": ("GRAVITY BOMB", "Automatically pulls bugs into a vortex for 1.25 seconds, then explodes.",
                "Fire into the purple spiral. A new bomb can trigger every five seconds.",
                "0111110/1100011/1000001/1011101/1010001/0011110/0000000"),
}

SUPPLIES = {
    "blaster": "Your starting gun never runs dry. It returns when your last special weapon is empty.",
    "spread": "Five pellets spread out in a fan. Get close to land multiple hits on one target.",
    "laser": "A fast beam pierces enemies. Line up several bugs to hit them in one shot.",
    "flame": "A short burst of fire burns through packed enemies. Aim across the front of a swarm.",
    "rocket": "Slow, powerful explosive rounds. Aim at clusters and mind friendly fire.",
    "health": "Walk over the white kit to restore up to 40 health to the trooper who collects it.",
    "grenade": "Adds up to two grenades. Hold Action to aim. Release to throw. A longer hold increases range.",
}
GROUPS = (tuple(PODS),tuple(SUPPLIES),tuple(G.UPGRADES))


def details(section, key):
    if section == 0:
        name, effect, tip, _ = PODS[key]
        duration = (f"{salvage.TIMED[key]} SECONDS" if key in salvage.TIMED else
                    {"life":"ONE LIFE","ammo":"THIS PLANET","warp":"FULL RUN"}[key])
        return name, duration, effect, tip, "WALK INTO A SMOKING CRASH POD"
    if section == 1:
        if key in G.WEAPONS:
            gun = G.WEAPONS[key]
            ammo = f"{gun['ammo']} BASE AMMO" if gun["ammo"] else "UNLIMITED"
            return (gun["name"], ammo, SUPPLIES[key],
                    "Switch Weapon cycles your queue. Use Action to swap a gun when your slots are full.",
                    "STARTING GUN" if key=="blaster" else "WEAPON CRATES AND BUG DROPS")
        return ("MEDKIT" if key=="health" else "GRENADES","PICKUP",SUPPLIES[key],
                "These supplies go to the collector. Leave them for a teammate who needs them more.",
                "SUPPLY CRATES AND BUG DROPS")
    name, effect, icon = G.UPGRADES[key]
    tip = {"fins":"Wade at full speed on Oceanic, even at high tide. One pair lasts the run.",
           "scanner":"Gold diamonds reveal unclaimed crash pods for both players on every planet.",
           "reinf":"Lives carry over. Finishing a planet gives no free life. The team cap is nine.",
           "visor":"Watch for enemy outlines in fog, blizzards and sandstorms. One visor is enough per trooper.",
           "plating":"The permanent Heat Shield reduces meteor damage. The temporary Bubble Shield blocks all damage.",
           "anchors":"Use these in high winds, blizzards and sandstorms to keep your footing.",
           "cache":"Collect another gun and press Switch Weapon to cycle through your queue."}
    return (name, "TEAM" if key in ("scanner","reinf") else "FULL RUN", effect,
            tip.get(key,"This improves the trooper who picks it. Choose it again to increase the effect."),
            "CHOOSE BETWEEN PLANETS")


def highlight(c,x,y,w,h=26):
    pg.draw.polygon(c,GOLD,[(x,y),(x+w,y),(x+w-10,y+h),(x,y+h)])
    pg.draw.polygon(c,INK,[(x+10,y+6),(x+18,y+h//2),(x+10,y+h-6)])


def draw_guide(app,c):
    f = app.r.fonts.text
    section,index = app.book_section,app.book_index
    keys = GROUPS[section]
    key = keys[index]
    c.fill(INK)
    f(c,"ITEM GUIDE",22,WHITE,(30,24))
    for j,tab in enumerate(SECTIONS):
        x = 387+219*j
        if j==section:
            c.fill(GOLD,(x-105,18,210,34))
        f(c,tab,11,INK if j==section else MUTED,(x,35),"mc",False)
    c.fill(PANEL,(28,72,357,412))
    c.fill(PANEL,(399,72,533,412))
    gap = min(32,393//len(keys))
    for i,k in enumerate(keys):
        y = 85+i*gap
        if i==index:
            highlight(c,36,y,344,gap-2)
        f(c,f"{i+1:02}",10,INK if i==index else ICE,(72,y+gap//2),"mc",False)
        f(c,details(section,k)[0],12,INK if i==index else WHITE,(101,y+gap//2),"ml",False)
    name,duration,effect,tip,source = details(section,key)
    c.fill(SLATE,(399,72,533,116))
    c.fill(ICE,(399,72,4,116))
    if section==0:
        for row,line in enumerate(PODS[key][3].split('/')):
            for col,bit in enumerate(line):
                if bit=="1":
                    c.fill(ICE,(437+col*9,99+row*9,9,9))
    elif section==1:
        img = app.r.crate_sprite(key if key in ("health","grenade") else "weapon",key)
        c.blit(pg.transform.scale(img,(72,56)),(432,102))
    else:
        f(c,G.UPGRADES[key][2],20,ICE,(467,130),"mc")
    f(c,name,18,WHITE,(530,100))
    f(c,duration,14,GOLD,(530,143))
    for y,label,body in [(212,"EFFECT",effect),(324,"FIELD TIP",tip)]:
        f(c,label,11,ICE,(427,y))
        for j,line in enumerate(app.r.wrap(body.upper(),39)):
            f(c,line,12,WHITE,(427,y+23+j*18))
    f(c,source,12,GREEN,(665,458),"mc")
    f(c,"LEFT / RIGHT   CATEGORY     UP / DOWN   ITEM     B / ESC   BACK",12,MUTED,(480,512),"mc")


def draw_pause(app,c):
    g = app.g
    f = app.r.fonts.text
    if not hasattr(app,"pause_art"):
        shade = pg.Surface(c.get_size())
        shade.fill((3,5,17))
        shade.set_alpha(194)
        sky = title.skyline()
        sky.blit(title.craft(.51),(618,1))
        app.pause_art = shade, sky
    shade,sky = app.pause_art
    c.blit(shade,(0,0))
    c.fill(INK,(84,48,792,444))
    c.blit(sky,(84,48),(64,8,792,120))
    f(c,"PAUSED",40,GOLD,(118,73))
    f(c,f"MISSION {g.level:02}   /   {g.pname}",14,WHITE,(121,128))
    c.fill(ICE,(84,168,792,3))
    for i,item in enumerate(app.PAUSE_ITEMS):
        y = 189+53*i
        active = i==app.pause_i
        if active:
            highlight(c,108,y,308,46)
        else:
            c.fill(PANEL,(108,y,300,46))
        f(c,item,16,INK if active else WHITE,(143,y+23),"ml",False)
    c.fill(PANEL,(433,189,419,205))
    f(c,"OBJECTIVES",11,ICE,(454,208))
    f(c,f"{sum(o.done for o in g.objs)}/{len(g.objs)}",14,WHITE,(826,207),"tr")
    f(c,"SHARED LIVES",11,ICE,(454,237))
    for i in range(9):
        c.fill(GOLD if i<g.reinf else SLATE,(698+i*15,235,11,13))
    c.fill(SLATE,(453,264,378,2))
    f(c,"ACTIVE SALVAGE",11,ICE,(454,279))
    gear = g.salvage
    tags = [f"{salvage.SHORT[k]} {math.ceil(v)}S" for k,v in gear.timers.items() if v]
    if gear.ammo:
        tags.append("INF AMMO")
    if gear.warp:
        tags.append("WARP")
    if any(p.n("scanner") for p in g.players):
        tags.append("SCAN")
    for j,tag in enumerate(tags):
        f(c,tag,10,WHITE,(454+(j%3)*126,302+(j//3)*20))
    if not tags:
        f(c,"SEARCH FOR SMOKING CRASH PODS",11,MUTED,(454,319))
    f(c,g.hint() or "DEPLOYING",12,GREEN,(480,422),"mc")
    c.fill(SLATE,(109,445,743,2))
    f(c,"UP / DOWN   MOVE      A / ENTER   SELECT      B / ESC   RESUME",11,MUTED,(480,467),"mc")
