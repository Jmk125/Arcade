"""Radio portraits, drawn in code at native pixel resolution."""

import pygame
from flight_art import pilot

SIZE = 64


def blob(s, colour, x, y, w, h):
    pygame.draw.ellipse(s, colour, (x, y, w, h))


def background(colour):
    s = pygame.Surface((SIZE, SIZE))
    s.fill((22, 30, 62))
    for y in range(0, SIZE, 4):
        pygame.draw.line(s, (30, 42, 84), (0, y), (SIZE, y))
    return s


def headset(s):
    pygame.draw.arc(s, (60, 66, 92), (9, 5, 46, 40), 0.35, 2.8, 3)
    pygame.draw.rect(s, (86, 180, 255), (7, 24, 6, 12))
    pygame.draw.line(s, (60, 66, 92), (10, 35), (19, 47), 2)
    pygame.draw.circle(s, (240, 90, 80), (20, 48), 2)


def lucy(open_mouth):
    return pilot(False,open_mouth)


def baxter(open_mouth):
    return pilot(True,open_mouth)


def penguin(talk):
    s = pygame.Surface((96,96))
    s.fill((22,45,70))
    for y in range(0,96,4):
        s.fill((32,63,90),(0,y,96,2))
    def oval(col,x,y,w,h):
        pygame.draw.ellipse(s,col,(x-w,y-h,2*w,2*h))
    ink,white,cyan=(13,21,46),(255,243,211),(82,226,236)
    oval(ink,48,54,40,51)
    oval((35,52,81),48,49,36,43)
    for x in (34,62):
        oval(white,x,49,19,27)
        oval(ink,x,44,7,8)
        oval((94,90,107),x,46,5,4)
        oval(white,x-2,41,2,2)
        oval((246,158,133),x+(6 if x>48 else -6),56,6,3)
    for x in (9,87):
        oval(ink,x,47,9,16)
        oval(cyan,x,47,5,12)
        oval((32,91,131),x,47,3,8)
    for y in range(7,22,4):
        pygame.draw.line(s,(121,155,164),(46,y),(50,y+2))
    oval(ink,48,59,11,10 if talk else 5)
    pygame.draw.polygon(s,(243,124,32),[(36,58),(60,58),(48,70 if talk else 64)])
    if talk:
        oval(ink,48,60,9,4)
    pygame.draw.polygon(s,(255,191,54),[(36,57),(48,50),(60,57),(48,60)])
    oval((153,44,66),48,82,39,11)
    oval((228,60,69),48,79,38,9)
    for x in range(16,83,7):
        s.fill(white,(x,80,3,2))
    return s


def ollie(talk):
    return pilot(False,talk,custom=_ollie_face)


def _ollie_face(s,talk):
    # Smooth cinnamon coat, rose ears and a long charcoal muzzle.
    ink=(24,15,27)
    shadow=(67,36,34)
    umber=(103,55,39)
    brown=(150,83,47)
    tan=(187,112,60)
    honey=(219,151,85)
    def oval(color,x,y,w,h):
        pygame.draw.ellipse(s,color,(x-w,y-h,w*2+1,h*2+1))
    def poly(color,*points):
        pygame.draw.polygon(s,color,points)
    for side in (-1,1):
        def ear(color,*pts):
            poly(color,*[(48+side*x,y-side*4) for x,y in pts])
        ear(ink,(18,21),(30,17),(39,23),(45,34),(40,47),(31,53),(22,44))
        ear(umber,(19,23),(30,19),(38,25),(43,34),(37,45),(30,49))
        ear(shadow,(28,24),(41,33),(32,47),(25,37))
        ear(brown,(22,23),(30,19),(38,25),(41,33),(34,29),(29,35))
        ear(tan,(25,22),(31,20),(37,25),(31,23))
    oval(shadow,48,40,31,33)
    oval(umber,48,39,30,31)
    oval(brown,47,38,29,29)
    oval(tan,44,31,24,21)
    poly(honey,(23,28),(28,18),(39,12),(53,11),(40,15),(32,19))
    poly(brown,(45,23),(48,18),(49,30),(54,40),(57,58),(41,57),(44,40))
    for side in (-1,1):
        x,y=48+side*17,40-side*3
        oval(tan,x-1,y+10,10,9)
        oval(umber,x,y,10,10)
        oval(shadow,x,y+1,9,8)
        poly(brown,(x-10,y-3),(x-6,y-11),(x+3,y-13),(x+9,y-7),(x+2,y-9))
        poly(honey,(x-7,y-9),(x-1,y-13),(x+5,y-12),(x,y-11))
        oval(ink,x,y,7,7)
        oval((120,68,38),x,y+1,6,5)
        oval((12,11,22),x-side,y-1,5,5)
        oval((255,243,212),x-2,y-3,2,2)
        s.set_at((x+3,y+2),(238,168,91))
    oval(umber,51,61,20,20)
    oval(tan,50,57,18,18)
    oval(brown,50,53,12,15)
    poly(tan,(46,35),(49,43),(54,56),(43,56))
    oval(shadow,52,69,17,14 if talk else 12)
    oval(ink,52,71,14,12 if talk else 8)
    if talk:
        oval((175,48,75),52,80,8,8)
        oval((250,116,131),51,81,6,6)
        pygame.draw.line(s,(178,45,73),(52,77),(52,82))
    for side in (-1,1):
        x=52+side*8
        oval((83,54,47),x,65-side,10,10)
        oval((59,42,42),x,67-side,9,8)
        for u,v in ((4,-2),(6,1),(2,3)):
            oval(ink,x+side*u,66+v-side,1,1)
    oval(ink,52,63,11,9)
    oval((48,39,46),51,60,9,5)
    oval((99,81,79),49,58,5,2)
    pygame.draw.line(s,(185,155,132),(46,58),(50,57))
    for x in (46,58):
        oval((9,9,19),x,64,3,2)


def flight_frame(who,s,talk,accent=None):
    """Pilot-specific headsets and live transmitter lamps at native resolution."""
    d=pygame.draw
    ink=(10,15,37)
    steel=(63,81,118)
    white=(255,252,224)
    accent=accent or {"lucy":(255,86,146),"baxter":(255,187,59),
            "penguin":(61,244,204),"ollie":(196,136,255),"bogey":(92,228,255),"whiskers":(255,176,64)}[who]
    for side in (-1,1):
        def plate(col,pts):
            d.polygon(s,col,[(48+side*x,y) for x,y in pts])
        plate(ink,[(48,0),(48,38),(40,34),(34,15),(21,0)])
        plate(steel,[(47,1),(47,33),(42,29),(36,14),(25,1)])
        plate(ink,[(45,3),(45,27),(38,10),(31,3)])
        plate(accent,[(47,1),(47,5),(35,5),(30,1)])
        for j in range(3):
            x=48+side*(39+j*2)
            d.line(s,white if j==0 else accent,(x,9+j*5),(x+side*3,9+j*5),2)
        x=48+side*39
        d.ellipse(s,ink,(x-8,34,16,32))
        d.ellipse(s,steel,(x-6,36,12,27))
        d.ellipse(s,accent,(x-5,38,10,22))
        d.ellipse(s,ink,(x-4,41,8,16))
        for j in range(3):
            s.fill(white if talk else steel,(x-2,44+j*4,4,2))
        plate(ink,[(48,76),(28,96),(48,96)])
        plate(accent,[(47,81),(34,95),(47,95)])
        plate(steel,[(45,88),(40,94),(45,94)])
    for col,width in ((ink,6),(steel,2)):
        d.lines(s,col,False,[(87,56),(80,73),(66,77)],width)
    d.ellipse(s,ink,(58,73,15,9))
    s.fill(white if talk else accent,(61,76,8,2))
    if who=="penguin":
        for x in (33,63):
            d.circle(s,white,(x-1,41),2)
    return s


def whiskers(talk):
    import court_art,view
    s=background(None)
    s=pygame.transform.scale(s,(96,96))
    c=view.Camera()
    c.y,c.z=6,-134
    # Portrait projection is centered on a full flight viewport.
    frame=pygame.Surface((480,270))
    frame.fill((37,20,68))
    view.draw_model(frame,c,court_art.cat("open" if talk else "normal"),0,0,0,yaw=.18)
    s.blit(frame,(0,0),(192,87,96,96))
    return s

def tabby(talk,bare=False):
    """Whiskers after the armour splits. Native 96px radio frame."""
    s=pygame.Surface((96,96))
    d=pygame.draw
    ink=(26,15,38)
    fur=(230,126,47)
    light=(255,181,77)
    rust=(150,60,37)
    cream=(255,228,177)
    s.fill((41,25,72))
    for y in range(0,96,5):s.fill((57,37,92),(0,y,96,2))
    blob(s,ink,13,74,70,44)
    blob(s,(94,60,146),19,76,58,40)
    if bare:s=pygame.Surface((96,96),pygame.SRCALPHA)
    for k in (-1,1):
        def poly(col,points):
            d.polygon(s,col,[(48+k*x,y) for x,y in points])
        poly(ink,[(6,26),(32,3),(34,43)])
        poly(fur,[(9,26),(30,8),(31,40)])
        poly((191,77,75),[(16,26),(28,13),(28,34)])
    blob(s,ink,12,19,72,65)
    blob(s,fur,15,21,66,60)
    blob(s,light,20,24,56,49)
    for j in (-1,0,1):
        x=48+j*10
        d.polygon(s,rust,[(x-4,23),(x+4,23),(48+j*6,37-abs(j)*4)])
    blob(s,cream,36,60,24,21)
    if talk:
        blob(s,ink,40,62,16,15)
        blob(s,(255,129,134),43,70,10,5)
    for k in (-1,1):
        x=48+14*k
        blob(s,ink,x-10,37,20,19)
        blob(s,(68,177,116),x-8,39,16,15)
        blob(s,(158,249,148),x-7,44,14,9)
        blob(s,ink,x-3,38,6,15)
        blob(s,(255,254,231),x-5,40,5,5)
        d.line(s,ink,(48+4*k,42),(48+25*k,34),3)
        for j in range(2):
            d.polygon(s,rust,[(48+k*32,49+j*7),(48+k*22,54+j*6),(48+k*32,54+j*7)])
        blob(s,cream,48+k*8-10,54,20,16)
        d.lines(s,ink,False,[(48,61),(48+k*4,66),(48+k*10,65)],2)
        for j in (-1,0,1):
            d.line(s,cream,(48+k*14,62+j*3),(48+k*37,62+j*8),2)
    d.polygon(s,ink,[(41,56),(55,56),(48,64)])
    d.line(s,(249,127,117),(44,58),(51,58),3)
    return s if bare else flight_frame("whiskers",s,talk)


def bogey(talk):
    d=pygame.draw
    s=pygame.Surface((96,96))
    ink=(6,10,22)
    coal=(22,27,42)
    slate=(49,61,80)
    rim=(95,165,195)
    for y in range(96):
        s.fill((24,55+y//4,94+y//3),(0,y,96,1))
    def oval(c,*rect):d.ellipse(s,c,rect)
    def poly(c,*pts):d.polygon(s,c,pts)
    poly(ink,(5,96),(19,77),(72,74),(96,96))
    poly(rim,(17,96),(28,76),(64,76),(78,96))
    oval(ink,19,10,59,68)
    oval(coal,22,12,54,64)
    for flip in (False,True):
        def ear(c,*pts):poly(c,*[(96-x if flip else x,y) for x,y in pts])
        ear(ink,(31,17),(16,20),(8,33),(12,63),(19,75),(26,71),(30,43))
        ear(coal,(25,21),(15,26),(13,41),(17,64),(21,69),(24,55))
        ear(slate,(27,20),(17,24),(13,38),(19,30))
        ear(rim,(32,18),(39,13),(48,12),(39,16))
        ear(slate,(26,32),(32,27),(40,29),(43,33),(35,31))
        oval(ink,53 if flip else 26,33,16,13)
        x=60 if flip else 35
        d.circle(s,(197,109,44),(x,39),5)
        d.circle(s,(255,193,77),(x,40),4)
        d.circle(s,ink,(x,38),4)
        d.circle(s,(255,251,220),(x-2,36),2)
    oval(ink,28,53,35,34 if talk else 29)
    if talk:
        oval((170,55,96),36,68,17,18)
        oval((255,131,151),37,74,15,12)
        d.line(s,(187,56,87),(44,73),(44,79),2)
    poly(slate,(42,37),(51,39),(62,61),(49,69),(27,62))
    oval((36,42,57),24,52,24,22)
    oval((42,49,67),42,53,23,21)
    oval(ink,29,50,28,17)
    oval((72,87,105),32,51,22,7)
    oval((155,186,203),35,52,9,2)
    for x in (34,47):oval((1,3,10),x,57,6,4)
    for x in (29,54):
        for j in range(3):d.circle(s,ink,(x+j*3,66+j%2*2),1)
    return s


def make():
    """{who: (mouth closed, mouth open)}"""
    makers = {"lucy":lucy,"baxter":baxter,"penguin":penguin,"ollie":ollie,"bogey":bogey}
    return {"tabby":(tabby(False),tabby(True)),"whiskers":(whiskers(False),whiskers(True)),**{who:tuple(flight_frame(who,draw(talk),talk) for talk in (False,True))
            for who,draw in makers.items()}}
