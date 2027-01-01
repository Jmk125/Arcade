"""Lucy's last transmission. All timing is in seconds after the final explosion."""
import math
import textwrap
from functools import lru_cache
import pygame as pg
import portraits
import view
import lucy_dog

D=pg.draw
INK=(24,13,41)
PINK=(255,95,146)
CREAM=(255,242,213)
GOLD=(255,197,83)
ICE=(105,239,254)
RED=(255,56,82)
END=58
WAKE=28                                             # the dream ends and the living room begins
ZOOM,EYES,REVEAL,BLACK=41.8,48,50.8,55.6            # shot changes in the living room
CAPTIVES,SHOCK,STARE,CHOICE=11.6,13.8,22.6,25.6     # beats inside the dream
CUES=((.3,"radio"),(11.7,"clink"),(16,"sonar"),(19,"sonar"),(22,"sonar"),
      (23,"clink"),(24,"clink"),(25,"clink"),(26,"clink"),(27,"clink"),
      (28.6,"snore"),(31.4,"squeak"),(43.8,"squeak"),(48,"sonar"),(50.8,"radio"),(52.2,"clink"))
LINES=(
    (.55,"SIR WHISKERS","Kill me? Oh, Lucy. You can't."),
    (4,"SIR WHISKERS","If you kill me, all this time you spent searching for me will be wasted."),
    (9,"SIR WHISKERS","I kidnapped them, yes."),
    (11.6,"SIR WHISKERS","But then I trapped them in separate locations."),
    (16,"SIR WHISKERS","Both tied up. Both rigged to blow."),
    (19.4,"SIR WHISKERS","Enough time to save ONE of them."),
    (22.6,"SIR WHISKERS","So who will it be?"),
    (26,"LUCY","I ... I choose ..."),
    (28,"MOM","Lucy! Hey, sweet girl. Wake up."),
    (31.4,"MOM","Your little legs were going a mile a minute!"),
    (35,"DAD","That must've been one wild dream."),
    (38.3,"DAD","We all know who you would've chosen ..."),
    (41.8,"DAD","We all know."),
    (43.8,"LUCY","[ Wait ... ]"),
    (45.2,"LUCY","[ How did Dad know what the dream was? ]"),
)

@lru_cache(None)
def parent(mom,talk,scared,cat=False):
    s=pg.Surface((104,119),pg.SRCALPHA)
    def oval(c,x,y,a,b):D.ellipse(s,c,(x-a,y-b,a*2,b*2))
    def poly(c,*pts):D.polygon(s,c,pts)
    hair=(67,32,40) if mom else (52,30,41)
    rim=(152,71,46) if mom else (109,59,47)
    skin=(255,191,138)
    shade=(204,114,83)
    shirt,trim=((145,39,91),(232,73,130)) if mom else ((30,59,101),(53,114,154))
    if mom:
        oval(hair,52,59,38,53)
        for x in (21,83):oval(hair,x,72,15,32)
    oval(INK,52,117,52,38)
    oval(shirt,52,116,50,35)
    poly(trim,(9,118),(15,95),(41,81),(52,96),(65,81),(90,94),(94,118))
    for d in (-1,1):
        D.line(s,shirt,(52+32*d,102),(52+33*d,118),3)
    oval(INK,52,83,18,13)
    oval(shade,52,80,14,12)
    oval(skin,52,78,11,10)
    # An asymmetric gold star makes the shirt identifiable across the cut.
    poly(GOLD,(73,99),(75,104),(80,105),(75,107),(73,112),(71,107),(66,105),(71,104))
    if cat:
        s.blit(portraits.tabby(False,bare=True),(4,4))
        return s
    for x in (23,81):
        oval(shade,x,50,6,10)
        oval(skin,x,48,5,8)
    oval(hair,52,39,32,33)
    oval(shade,52,49,28,33)
    oval(skin,51,47,26,31)
    oval((255,209,159),48,41,21,21)
    if mom:
        poly(hair,(21,57),(17,31),(31,12),(58,10),(45,31),(31,37))
        poly(hair,(48,16),(68,8),(83,28),(81,54),(71,34))
        for x in (15,85):
            D.line(s,rim,(x,40),(x-3,73),3)
            oval(GOLD,x+2,64,2,4)
    else:
        poly(hair,(23,44),(17,23),(26,25),(23,13),(41,14),(53,6),(76,12),(83,30),(78,43),(72,29),(41,32),(46,25),(29,31))
        poly(rim,(29,22),(50,12),(65,14),(51,16),(43,22))
        poly(rim,(26,55),(36,68),(50,73),(67,67),(78,56),(72,73),(61,81),(44,81),(32,74))
    for d in (-1,1):
        x=52+12*d
        D.line(s,hair,(x-6,37-d*3*scared),(x+6,37+d*3*scared),3)
        oval(CREAM,x,46,7,6 if scared else 4)
        oval(INK,x,46,3,5 if scared else 4)
        oval(CREAM,x-1,44,1,1)
        if mom:D.line(s,hair,(x+4*d,43),(x+8*d,41),2)
        oval((248,161,123),x+3*d,55,5,2)
    D.lines(s,shade,False,[(51,47),(48,55),(54,56)],2)
    if scared:oval(INK,52,66,4,5)
    elif talk:oval(INK,52,65,8,4)
    else:D.lines(s,hair,False,[(43,62),(49,65),(56,65),(62,61)],2)
    return s

def place(s,image,x,y,scale):
    size=tuple(round(k*scale) for k in image.get_size())
    img=pg.transform.scale(image,size)
    s.blit(img,img.get_rect(center=(x,y)))

def startled(app,t):
    face=app.faces["lucy"][0].copy()
    gaze=-3 if int(t*2)%2 else 3
    for d in (-1,1):
        x=48+d*15
        D.ellipse(face,INK,(x-10,32,21,23))
        D.ellipse(face,CREAM,(x-9,33,19,20))
        D.circle(face,INK,(x+gaze,43),5)
        D.circle(face,CREAM,(x+gaze-2,41),2)
        D.line(face,(106,61,45),(x-d*8,26),(x+d*8,31),3)
    D.ellipse(face,(48,20,39),(43,72,11,10))
    return face

def captive(app,t,x,mom):
    s=app.screen
    col=RED if int(t*4)%2 else GOLD
    D.rect(s,INK,(x-64,35,128,157),border_radius=16)
    D.rect(s,col,(x-64,35,128,157),2,16)
    place(s,parent(mom,False,True),x,101,1)
    for j in range(3):
        for c,k in (((96,55,43),6),((241,177,84),3)):
            D.line(s,c,(x-51,130+j*7),(x+51,137+j*7),k)
    D.rect(s,INK,(x-25,127,50,23))
    D.rect(s,RED,(x-25,127,50,23),2)
    app.text("00:%02d"%max(1,WAKE-int(t)),18,RED,(x,139))
    app.text("MOM" if mom else "DAD",22,CREAM,(x,173))

def ease(k):
    k=min(1,max(0,k))
    return k*k*(3-2*k)

class Close(view.Camera):
    """The living-room camera with a longer lens, so close-ups stay sharp."""
    h=270
    def local(self,x,y,z):
        return x-self.x,y-self.y,z-self.z

def shadows(s,t):
    """Mom and Dad stay out of shot: only their shadows lean in over the couch."""
    layer=pg.Surface((480,270),pg.SRCALPHA)
    def person(x,top,mom,alpha):
        col=(14,4,24,alpha)
        if mom:
            D.ellipse(layer,col,(x-36,top,72,96))
            D.rect(layer,col,(x-36,top+40,72,62),border_radius=20)
        D.ellipse(layer,col,(x-28,top+6,56,66))
        D.rect(layer,col,(x-17,top+60,34,34))
        D.ellipse(layer,col,(x-62,top+84,124,110))
        D.rect(layer,col,(x-62,top+138,124,90))
    arrive=ease((t-WAKE)/2.5)
    looming=ease((t-38.3)/3)                        # Dad's shadow swells as he says it
    person(352-22*arrive+40*looming,44+int(70*(1-arrive))+int(30*looming),True,int(120*arrive*(1-.7*looming)))
    person(434-30*arrive-62*looming,24+int(90*(1-arrive))-int(22*looming),False,int(150*arrive+55*looming))
    s.blit(layer,(0,0))

def dim(s,amount):
    k=int(255*(1-amount))
    s.fill((k,k,min(255,k+int(40*amount))),special_flags=pg.BLEND_RGB_MULT)

def living_room(app,t,room):
    """Wide on the couch, then a push in to her face."""
    s=app.screen
    if t<ZOOM:
        room(s,t-WAKE)
        shadows(s,t)
        dim(s,.3*ease((t-38.3)/3))
        return
    p=ease((t-ZOOM)/1.7)
    k=1+1.9*p
    hx,hy,hz=lucy_dog.HEAD
    head=(hx-32,hy+7,hz)                            # where room() sits her
    depth=head[2]+100
    was=(240+head[0]*view.FOCAL/depth,135-head[1]*view.FOCAL/depth)
    now=(was[0]+(240-was[0])*p,was[1]+(112-was[1])*p)
    back=pg.Surface((480,270))
    room(back,t-WAKE,hide_lucy=True)
    shadows(back,t)
    big=pg.transform.scale(back,(round(480*k),round(270*k)))
    s.blit(big,(round(now[0]-was[0]*k),round(now[1]-was[1]*k)))
    dim(s,.3+.3*p)
    cam=Close()
    cam.focal=view.FOCAL*k
    cam.x=head[0]-(now[0]-240)*depth/cam.focal
    cam.y=head[1]+(now[1]-135)*depth/cam.focal
    cam.z=-100
    scared=t>=43.8
    tremble=math.sin(t*41)*.12 if scared else 0
    lucy_dog.draw(s,cam,-32+tremble,7,"scared" if scared else "awake")

def horrified(s,t):
    """Extreme close-up: her eyes, and what she sees in them."""
    age=t-EYES
    s.fill((238,231,214))
    D.ellipse(s,(250,246,234),(150,-40,180,200))
    snap=ease(age/.25)
    jitter=(math.sin(t*47)*2,math.sin(t*59)*1.5)
    for side in (-1,1):
        x,y=240+side*112,138
        D.ellipse(s,(218,184,136),(x+side*92-62,-30,124,330))
        D.line(s,(182,156,120),(x-side*66,44-int(18*snap)),(x+side*60,62-int(8*snap)),13)
        w,h=150,int(92+40*snap)
        D.ellipse(s,INK,(x-w//2-7,y-h//2-7,w+14,h+14))
        D.ellipse(s,(255,253,240),(x-w//2,y-h//2,w,h))
        ix,iy=round(x+jitter[0]),round(y+jitter[1])
        r=round(48-14*ease(age/1.4))
        D.circle(s,(118,66,40),(ix,iy),r)
        D.circle(s,INK,(ix,iy),round(r*.68))
        if age>.9:
            # a small orange cat, reflected in each pupil
            c=max(3,round(12*ease((age-.9)/1.2)))
            for d in (-1,1):
                D.polygon(s,(236,132,50),[(ix+d*c,iy-c//3),(ix+d*c,iy-c*3//2),(ix+d*c//4,iy-c*3//4)])
            D.ellipse(s,(236,132,50),(ix-c,iy-c,c*2,c*7//4))
            for d in (-1,1):
                D.circle(s,(158,249,148),(ix+d*c*2//5,iy-c//5),max(1,c//5))
        D.circle(s,(255,253,240),(ix-r//2,iy-r//2),9)
        D.circle(s,(255,253,240),(ix+r//3,iy+r//3),4)
    D.ellipse(s,(255,253,244),(150,208,180,130))
    D.ellipse(s,(36,27,32),(204,212,72,44))
    s.fill((3,2,9),(0,0,480,22))
    s.fill((3,2,9),(0,248,480,22))

def reveal(s,t):
    """The first look at Dad since she woke up."""
    age=t-REVEAL
    s.fill((26,8,30))
    glow=ease((age-.9)/1.2)
    for i in range(7,0,-1):
        col=(26+int(13*(8-i)*glow),8+int(2*(8-i)*glow),30+int(2*(8-i)*glow))
        D.ellipse(s,col,(240-i*38,132-i*30,i*76,i*60))
    # his shadow on the wall has ears
    for d in (-1,1):
        D.polygon(s,(9,3,14),[(240+d*40,66),(240+d*150,-6),(240+d*128,116)])
    D.ellipse(s,(9,3,14),(126,28,228,190))
    scale=1.85+.3*ease(age/4.6)
    body=parent(False,False,False,True)
    image=pg.transform.scale(body,(round(104*scale),round(119*scale)))
    light=int(34+221*glow)
    image.fill((light,light,light,255),special_flags=pg.BLEND_RGBA_MULT)
    centre=(240,int(152+4*math.sin(t*2)))
    s.blit(image,image.get_rect(center=centre))
    if age>.35:                                     # eyes first, out of the dark
        for d in (-1,1):
            x=centre[0]+round(d*14*scale)
            y=centre[1]+round((51-59.5)*scale)
            if glow<.9:
                D.ellipse(s,(158,249,148),(x-13,y-9,26,18))
                D.ellipse(s,INK,(x-3,y-9,6,18))
            D.circle(s,(230,255,215),(x-5,y-4),3)
    s.fill((3,2,9),(0,0,480,22))
    s.fill((3,2,9),(0,248,480,22))

def draw(app,t,void,room):
    s=app.screen
    if t<WAKE:
        void(s,t*.04,True)
        if t<CAPTIVES or STARE<=t<CHOICE:
            # one push-in per line, tighter each time
            if t<4:size=1.7+t*.18
            elif t<9:size=1.5+(t-4)*.1
            elif t<CAPTIVES:size=2.4+(t-9)*.2
            else:size=2.5+(t-STARE)*.47
            place(s,app.faces["tabby"][int(t*8)%2],240,110,size)
            for y in range(0,202,4):s.fill((9,4,18),(0,y,480,1),special_flags=pg.BLEND_RGB_SUB)
        else:
            for x in (96,384):captive(app,t,x,x==96)
            if t>=SHOCK:
                place(s,startled(app,t),240,116+round(2*math.sin(t*11)),1.42)
            else:place(s,app.faces["tabby"][int(t*8)%2],240,111,1.18)
            if t>=CHOICE:
                app.text("CHOOSE",18,GOLD,(240,29))
                D.polygon(s,GOLD,[(231,46),(249,46),(240,57)])
    elif t<EYES:
        living_room(app,t,room)
    elif t<REVEAL:
        horrified(s,t)
        return
    elif t<BLACK:
        reveal(s,t)
        return
    else:
        s.fill((3,2,9))
        if t>=BLACK+.7:app.text("THE END",40,GOLD,(240,130))
        return
    s.fill(INK,(0,0,480,18))
    s.fill(INK,(0,202,480,68))
    for at,speaker,line in reversed(LINES):
        if t>=at:
            tone={"SIR WHISKERS":RED,"MOM":PINK,"DAD":ICE}.get(speaker,GOLD)
            s.fill(tone,(24,205,3,47))
            app.text(speaker,16,tone,(36,217),"midleft")
            # long lines wrap onto a second row while they type out
            left=int((t-at)*36)+1
            rows=textwrap.wrap(line,54)
            for i,row in enumerate(rows):
                if left>0:app.text(row[:left],18,CREAM,(36,(239,235)[len(rows)>1]+16*i),"midleft")
                left-=len(row)+1
            break
