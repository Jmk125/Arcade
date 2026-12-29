"""Faces for the story, drawn in code."""
import pygame
from functools import lru_cache
from race_art import mix

# skin, hair, hair style, suit, suit trim, extras
CAST = {
    "YOU": ((236, 188, 150), (120, 72, 40), "short", (225, 40, 45), (255, 215, 60), ("smile",)),
    "GUS": ((222, 172, 140), (190, 190, 196), "cap", (60, 90, 140), (230, 230, 230), ("beard", "glasses")),
    "KANE": ((228, 184, 158), (22, 20, 26), "slick", (28, 28, 34), (230, 40, 50), ("scar", "smirk", "brows")),
    "HOLLIS": ((244, 200, 170), (250, 200, 70), "spikes", (240, 110, 170), (250, 250, 250), ("smirk",)),
    "PEREIRA": ((184, 126, 90), (40, 26, 20), "long", (20, 170, 190), (250, 120, 160), ()),
    "BRANDT": ((232, 178, 150), (150, 90, 40), "buzz", (250, 215, 40), (30, 30, 40), ("brows", "beard", "frown")),
    "ARNAUD": ((246, 214, 190), (110, 30, 60), "bob", (120, 60, 180), (250, 200, 60), ("smirk",)),
    "VOSS": ((230, 196, 176), (236, 236, 226), "slick", (150, 155, 170), (30, 200, 190), ("glasses",)),
    "MORETTI": ((212, 160, 120), (26, 18, 16), "curls", (200, 30, 40), (250, 250, 250), ("shades", "smirk")),
    "SATO": ((226, 184, 146), (20, 20, 30), "bob", (235, 235, 240), (220, 40, 40), ()),
}
INK = (16, 14, 26)



WHITE = (255,245,212)
ICE = (96,230,255)


@lru_cache(96)
def portrait(who, blink=False, talk=False, tense=False):
    '''Transparent three-quarter bust, looking toward the right of the frame.'''
    skin,hair,style,suit,trim,extras=CAST[who]
    s=pygame.Surface((88,90),pygame.SRCALPHA)
    d=pygame.draw
    def poly(col,*pts):
        d.polygon(s,col,pts)
    def line(col,*pts,w=1):
        d.lines(s,col,False,pts,w)
    def box(col,x,y,w,h):
        d.rect(s,col,(x,y,w,h))
    def disk(col,x,y,r):
        d.circle(s,col,(x,y),r)
    shadow=mix(skin,(86,19,50),.45)
    deep=mix(skin,(53,15,45),.68)
    sun=mix(skin,(255,244,193),.46)
    hd=mix(hair,INK,.6)
    hl=mix(hair,(171,157,211) if sum(hair)<220 else WHITE,.28)
    seam=mix(suit,INK,.63)
    high=mix(suit,WHITE,.32)
    hard=who in ("BRANDT","KANE","GUS")
    long=style in ("long","bob")
    if long:
        bottom=78 if style=="long" else 58
        poly(INK,(14,bottom),(19,22),(30,9),(55,6),(68,18),(72,bottom-4),(46,bottom))
        poly(hd,(17,bottom-4),(23,18),(60,20),(69,bottom-7),(36,bottom-2))
        line(hl,(21,bottom-7),(26,24),(42,14),w=2)
    # Suit, shoulder panels, piping and fireproof collar.
    poly(INK,(0,89),(4,76),(13,69),(29,62),(31,55),(57,55),(62,64),(79,71),(87,89))
    poly(seam,(2,89),(7,74),(30,63),(60,64),(77,72),(85,89))
    poly(suit,(4,89),(9,75),(29,65),(45,77),(56,87),(61,67),(75,73),(81,89))
    poly(high,(9,75),(29,65),(34,70),(14,74),(7,82))
    poly(trim,(4,87),(11,76),(20,74),(11,80),(7,89))
    poly(trim,(63,69),(75,74),(82,88),(76,84),(71,76))
    poly(INK,(28,60),(35,55),(59,56),(63,63),(60,75),(52,82),(33,73))
    poly(deep,(34,47),(56,50),(56,67),(51,73),(34,64))
    poly(shadow,(37,52),(52,62),(53,69),(41,63))
    line(trim,(30,62),(33,70),(49,78),(51,89),w=2)
    line(high,(61,63),(58,75),(54,80),(55,89))
    line(INK,(20,89),(17,81),(15,81),w=2)
    box(INK,23,77,18,8)
    box(trim,24,78,16,5)
    for j in range(3):line(seam,(26+j*4,82),(29+j*4,79),w=2)
    box(INK,63,79,9,9)
    box(WHITE,64,80,7,2)
    box(trim,64,83,7,3)
    # Jaw, ear and planes of the face.
    jaw=37 if hard else 42
    chin=60 if hard else 57
    poly(INK,(23,34),(24,19),(36,9),(55,9),(65,19),(66,31),(64,37),(68,43),
         (65,45),(64,53),(chin,63),(49,65),(jaw,60),(29,52),(24,44))
    poly(shadow,(25,34),(27,20),(45,12),(61,19),(64,25),(63,38),(66,43),(62,45),
         (62,53),(chin-1,61),(49,63),(jaw,58),(30,51))
    poly(skin,(35,25),(46,15),(61,19),(64,28),(62,36),(64,42),(59,45),
         (62,52),(chin-2,59),(50,60),(40,54),(36,45),(39,37))
    poly(sun,(41,26),(51,17),(61,20),(62,27),(57,29),(54,27),(46,29))
    poly(sun,(40,40),(50,38),(53,42),(45,47))
    poly(deep,(29,33),(39,49),(38,54),(30,49))
    poly(INK,(31,37),(25,31),(20,34),(22,44),(27,49),(33,46))
    poly(skin,(31,38),(25,33),(22,35),(24,43),(28,47),(31,44))
    line(deep,(24,39),(25,36),(29,39),(27,42),(29,44))
    if who in ("ARNAUD","PEREIRA"):disk(trim,27,47,2)
    # Hair is drawn in clumps, with separate silhouettes and reflected light.
    if style=="cap":
        poly(INK,(18,35),(15,19),(22,9),(41,4),(59,8),(68,20),(80,23),(77,27),(32,27),(29,39))
        poly(suit,(18,23),(18,18),(25,10),(42,6),(57,10),(64,20),(39,18))
        poly(high,(20,17),(25,11),(43,7),(34,13),(30,19),(20,22))
        poly(hair,(20,25),(32,25),(29,37),(25,32),(20,32))
        poly(trim,(30,22),(60,20),(79,24),(68,25),(43,24))
        for j in range(3):line(WHITE,(42+j*4,17),(45+j*4,12),w=2)
    elif style=="curls":
        for x,y,r in [(22,27,8),(20,19,7),(26,14,8),(36,10,8),(48,10,10),(58,13,9),(64,20,7),(38,17,8),(51,18,7)]:
            disk(INK,x,y,r)
            disk(hl,x,y-2,r-2)
            disk(hair,x+1,y+1,r-2)
    else:
        outlines={
            "short":[(21,33),(14,22),(21,24),(16,13),(27,15),(23,5),(38,9),(46,2),(48,8),(65,4),(61,11),(73,13),(64,22),(52,23),(57,17),(41,26),(43,19),(33,26),(30,38),(26,32)],
            "spikes":[(21,34),(9,21),(20,23),(12,9),(29,15),(27,2),(40,10),(49,0),(52,10),(71,3),(65,14),(77,16),(58,27),(60,19),(45,25),(49,16),(37,22),(30,38)],
            "buzz":[(20,33),(19,18),(25,10),(56,8),(65,14),(65,23),(57,18),(38,19),(34,23),(30,37)],
            "slick":[(22,33),(14,17),(21,20),(16,9),(31,11),(39,4),(62,7),(69,14),(64,23),(56,17),(47,23),(43,19),(34,19),(31,37)],
            "bob":[(18,46),(16,21),(26,9),(43,3),(61,9),(69,22),(67,32),(58,17),(60,27),(52,20),(42,28),(45,19),(34,29),(30,45),(25,31)],
            "long":[(16,47),(17,20),(25,11),(39,4),(54,5),(66,13),(70,31),(58,15),(47,23),(37,26),(29,40),(25,32)]}
        pts=outlines[style]
        poly(hair,*pts)
        d.lines(s,INK,True,pts,2)
        if style in ("spikes","short"):
            poly(hl,(21,19),(30,20),(28,10),(40,14),(46,7),(44,15),(61,10),(49,18),(36,16),(31,24))
            line(hd,(20,24),(29,27),(28,33),w=2)
        elif style=="slick":
            for i in (0,5):
                line(hl,(21+i,14),(35+i,15),(45+i,9),(58+i,11),w=2)
            poly(hd,(22,24),(33,18),(29,34))
        elif style=="buzz":
            for x in range(24,60,3):line(hl,(x,14),(x+1,11))
        else:
            line(hl,(20,28),(25,17),(40,9),(51,9),w=3)
            line(hd,(26,29),(34,18),(46,13),w=2)
            line(hl,(56,10),(64,16),(66,22),w=2)
            if style=="long":
                poly(hair,(15,72),(22,27),(26,34),(23,62),(32,79),(17,68))
                line(hl,(19,60),(22,42),(21,63),(26,73))
    # Eyes, brows, nose bridge and mouth.
    angry=tense or "brows" in extras
    for x,w in [(36,12),(56,8)]:
        pupil=x+w-4
        line(deep,(x-1,35),(x+w,36),w=2)
        if not blink:
            poly(WHITE,(x,33),(x+w,32),(x+w-2,36),(x+3,36))
            box(INK,pupil-1,32,4,5)
            box((39,111,129),pupil,34,2,2)
            box(WHITE,pupil,33,1,1)
        line(INK,(x-1,31 if not blink else 34),(x+3,32 if not blink else 35),(x+w,32 if not blink else 34),w=2)
        line(hd,(x-1,26 if angry else 29),(x+3,27 if angry else 26),(x+w,31 if angry and x==36 else 28),w=2)
    poly(shadow,(54,32),(55,42),(60,44),(53,46),(51,43))
    line(deep,(55,36),(59,43),(55,44))
    line(sun,(54,36),(55,41),w=2)
    if "scar" in extras:line((148,52,59),(43,37),(39,43),(42,42),(39,48))
    if "beard" in extras:
        poly(hd,(30,39),(39,49),(50,46),(61,46),(63,53),(58,64),(48,67),(35,60),(31,51))
        poly(hair,(32,44),(39,51),(48,47),(60,48),(62,52),(56,62),(47,63),(36,56))
        poly(hl,(36,52),(45,57),(55,60),(49,63),(40,58))
        line(hd,(43,51),(51,48),(59,50),w=2)
    if talk:
        poly(INK,(44,50),(59,50),(56,56),(50,56))
        line(WHITE,(47,51),(57,51))
        line((196,81,92),(50,55),(55,55))
    elif tense or "frown" in extras:
        line(INK,(45,53),(50,51),(58,52))
    else:
        line(INK,(44,49 if "smirk" in extras else 51),(49,52),(57,51),(59,50))
        if "smirk" in extras or "smile" in extras:line(WHITE,(47,51),(54,51))
    if "beard" not in extras:line(shadow,(50,55),(55,55))
    if who=="VOSS":
        line(shadow,(36,22),(41,20),(48,21))
        line(deep,(34,38),(38,40),(41,40))
        line(deep,(45,46),(42,50),(42,54))
    if who=="SATO":
        poly(hair,(30,15),(55,11),(63,22),(43,21),(44,24),(33,24),(32,38))
        line(hl,(32,17),(43,13),(54,14),w=2)
        line(trim,(21,27),(25,30),w=2)
    if who=="PEREIRA":
        line(trim,(22,16),(32,10),(42,8),(52,9),w=2)
    if who in ("GUS","VOSS"):
        for x,w in [(34,16),(54,12)]:
            d.rect(s,INK,(x,29,w,10),1,border_radius=3)
            line(ICE,(x+2,33),(x+5,30))
        line(INK,(49,31),(54,31),w=2)
        line(INK,(25,31),(34,33))
    if "shades" in extras:
        for x,w in [(33,17),(54,13)]:
            d.rect(s,INK,(x,28,w,12),border_radius=4)
            line(ICE,(x+2,34),(x+6,30),w=2)
            line((81,83,127),(x+7,36),(x+12,30),w=2)
        line(INK,(24,30),(65,30),w=2)
    if who=="GUS":
        line(INK,(18,26),(15,36),(19,46),(26,49),(37,53),w=3)
        disk(INK,21,39,9)
        disk(suit,21,39,7)
        disk(hl,21,39,4)
        box(INK,36,51,7,5)
        box(ICE,37,52,4,1)
    return s
