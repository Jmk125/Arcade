'''Redline GP story shots, built at the game's native resolution.'''
from functools import lru_cache
import math
import pygame as pg
import story
import story_art
import race_art
from race_art import INK, ICE, WHITE, GOLD, RED, mix, tile
from tracks import TRACKS

D=pg.draw
STEEL=(105,127,163)
SHADOW=(27,28,51)
DIM=(57,64,94)
MINT=(79,239,182)


def shot(pair):
    '''A single result can span two circuits. Resolve each beat independently.'''
    _,words=pair
    if pair in story.PROLOGUE:return "radio",0
    if pair in story.AFTER_CRASH:return "repair",0
    if pair in story.ENDING:return "victory",8
    for i,lines in enumerate(story.INTRO):
        if pair in lines:return "pit",i+1
        if words==story.EARNED[i]:return "duel",i+1
        if words==story.BEATEN[i]:return "finish",i+1
        if words==story.TAUNT[i]:return "loss",i+1
        if pair==story.recovered(i+1):return "repair",i+1
    return "pit",1


@lru_cache(6)
def font(size):
    return pg.font.Font(None,size)


def stamp(s,word,x,y,col=WHITE,size=16):
    s.blit(font(size).render(word,False,col),(x,y))


@lru_cache(24)
def formula(body,trim,number):
    s=tile(254,81)
    def block(c,x,y,w,h):D.rect(s,c,(x,y,w,h))
    def panel(c,*points):
        D.polygon(s,c,points)
        D.polygon(s,INK,points,1)
    bright=mix(body,WHITE,.37)
    dark=mix(body,INK,.53)
    D.ellipse(s,(6,6,24,160),(1,61,250,19))
    # Rear aerofoil, gearbox, and carbon undertray.
    panel(INK,(3,20),(36,25),(43,52),(17,57))
    panel(body,(0,13),(31,12),(34,32),(4,32))
    block(bright,2,14,28,3)
    block(INK,2,20,28,8)
    for x in (7,13,19):D.line(s,trim,(x,26),(x+5,21),3)
    panel(INK,(12,61),(179,56),(168,68),(44,68))
    panel(dark,(22,49),(69,29),(101,11),(111,11),(129,41),(188,46),(244,59),(246,65),(130,64),(57,63))
    panel(body,(36,46),(72,29),(101,13),(110,13),(121,36),(148,38),(167,33),(233,54),(243,60),(166,53),(150,61),(48,61))
    panel(bright,(39,44),(99,13),(108,13),(103,20),(58,42))
    panel(INK,(98,13),(104,7),(114,9),(116,22),(105,22))
    block(trim,104,8,8,2)
    block(ICE,110,12,3,8)
    block(INK,99,6,10,3)
    block(RED,100,4,7,2)
    # Cockpit and helmet.
    D.circle(s,INK,(139,29),12)
    D.circle(s,trim,(139,29),10)
    D.circle(s,WHITE,(138,25),6)
    block(INK,138,26,12,5)
    block(ICE,140,27,9,2)
    panel(INK,(117,23),(122,20),(129,34),(151,34),(159,29),(170,33),(151,43),(128,43))
    D.lines(s,bright,False,[(118,22),(131,35),(153,35)],2)
    D.line(s,INK,(167,38),(163,27),2)
    block(INK,158,25,13,5)
    block(trim,159,25,11,2)
    panel(dark,(54,42),(77,34),(145,37),(156,43),(147,61),(68,61))
    panel(body,(56,46),(77,35),(143,38),(137,55),(63,56))
    panel(INK,(135,38),(155,42),(147,54),(137,56))
    panel(trim,(65,58),(123,56),(132,48),(129,58),(119,61),(65,61))
    block(INK,76,39,50,14)
    stamp(s,"REDLINE" if number==0 else story.surname(number),79,41,WHITE)
    for x in range(76,91,4):D.line(s,INK,(x,30),(x+3,34))
    stamp(s,"%02d"%(number or 1),96,22,WHITE)
    D.line(s,trim,(165,37),(222,53),2)
    for x in (172,185):
        D.line(s,INK,(x,48),(201,57),3)
        D.line(s,STEEL,(x,47),(201,56))
    panel(INK,(214,62),(252,58),(251,71),(215,71))
    block(body,229,59,20,9)
    block(trim,230,60,18,2)
    for x,r in ((42,26),(203,22)):
        y=74-r
        for z,c in [(r,INK),(r-2,(41,39,57)),(r-5,INK),(r-7,trim),(r-8,INK),(r-10,DIM),(r-12,SHADOW)]:
            D.circle(s,c,(x,y),z)
        D.arc(s,(92,89,109),(x-r+2,y-r+2,2*r-4,2*r-4),.7,2.8,2)
        for n in range(8):
            a=n*math.pi/4
            D.line(s,STEEL,(x,y),(x+math.cos(a)*(r-11),y+math.sin(a)*(r-11)),2)
        D.circle(s,INK,(x,y),6)
        D.circle(s,GOLD,(x,y),3)
    return s


@lru_cache(4)
def horizon(key):
    sky=race_art.Panorama(key)
    s=pg.Surface((480,180))
    sky.draw(s,104,0)
    return s


def rack(s,x,y):
    for i in range(3):
        a=y-i*12
        D.rect(s,INK,(x,a,41,13),border_radius=3)
        D.rect(s,DIM,(x+3,a+2,32,3))
        D.rect(s,(39,37,58),(x+12,a+5,16,5))
        D.line(s,GOLD,(x+30,a+1),(x+30,a+9))
        D.rect(s,STEEL,(x+3,a+7,6,2))


def mechanic(s,x,y,t,col):
    # Kneeling crew member with a pneumatic wrench.
    h=round(2*math.sin(t*4))
    D.ellipse(s,INK,(x-16,y-4,42,7))
    D.lines(s,INK,False,[(x-12,y-2),(x+9,y-4),(x+15,y-14),(x-1,y-14)],9)
    D.lines(s,col,False,[(x-8,y-3),(x+7,y-6),(x+10,y-13),(x-2,y-15)],5)
    D.polygon(s,INK,[(x-9,y-10),(x-5,y-31+h),(x+6,y-34+h),(x+9,y-14)])
    D.polygon(s,col,[(x-7,y-13),(x-4,y-30+h),(x+5,y-29+h),(x+6,y-15)])
    D.line(s,WHITE,(x-6,y-20),(x+5,y-22),2)
    D.circle(s,INK,(x+6,y-35+h),9)
    D.circle(s,col,(x+6,y-36+h),7)
    D.rect(s,INK,(x+6,y-38+h,10,5))
    D.rect(s,ICE,(x+8,y-37+h,6,2))
    D.lines(s,INK,False,[(x+1,y-26+h),(x+10,y-17),(x+21,y-22+h)],6)
    D.lines(s,mix(col,WHITE,.34),False,[(x+1,y-26+h),(x+10,y-17),(x+21,y-22+h)],3)
    D.rect(s,STEEL,(x+17,y-24+h,12,5))
    D.lines(s,INK,False,[(x+18,y-20),(x+28,y+5),(x+17,y+9),(x-20,y+11)],2)


@lru_cache(32)
def set_piece(mode,chapter):
    key=story.rival(chapter)[7] if chapter else "harbour"
    s=horizon(key).copy()
    s.fill((76,78,101),(0,104,480,76))
    s.fill(DIM,(0,117,480,8))
    s.fill(WHITE,(0,119,480,2))
    if mode=="radio":return s
    s.fill((54,57,80),(0,125,480,55))
    for i in range(-2,10):
        x=i*64
        D.line(s,(35,39,65),(x,125),(x+(x-240)*.54,180))
        D.line(s,(81,83,115),(x+1,125),(x+1+(x-240)*.54,180))
    for y in (134,150,175):D.line(s,(37,38,57),(0,y),(480,y))
    for x in (84,390):
        D.line(s,GOLD,(x,125),(x+(x-240)*.54,180),3)
    # Pit wall with fencing and a row of garage equipment.
    for x in range(0,480,21):D.line(s,SHADOW,(x,90),(x,109),2)
    for y in (91,95,99):D.line(s,STEEL,(0,y),(480,y))
    for x in range(0,480,40):
        D.rect(s,RED if x%80 else WHITE,(x,102,40,9))
    if mode=="victory":return s
    for x in (0,449):
        s.fill(INK,(x,0,31,165))
        s.fill(DIM,(x+4,0,19,163))
        for j in range(7):D.line(s,GOLD,(x+4,130-j*10),(x+21,122-j*10),4)
    s.fill(INK,(0,0,480,34))
    s.fill(SHADOW,(0,16,480,14))
    for x in range(-24,480,48):
        D.lines(s,DIM,False,[(x,16),(x+24,30),(x+48,16)],3)
        D.line(s,STEEL,(x,17),(x+24,30))
    for x in (40,184,328):
        s.fill((55,120,164),(x,29,102,6))
        s.fill(ICE,(x+3,30,96,4))
        s.fill(WHITE,(x+6,31,90,2))
    for x in (34,403):
        D.lines(s,INK,False,[(x,32),(x+6,68),(x+19,72),(x+30,66),(x+35,32)],2)
        D.line(s,INK,(x+24,33),(x+24,80),3)
        s.fill(RED,(x+20,78,8,9))
        s.fill(INK,(x-6,91,51,51))
        s.fill((142,33,53),(x-4,94,47,45))
        for y in range(98,140,8):s.fill(SHADOW,(x-3,y,42,3))
        s.fill(WHITE,(x-7,91,51,2))
        s.fill(INK,(x-1,64,35,24))
        for j in range(4):
            s.fill(ICE if j%2 else MINT,(x+2,68+j*5,11+j*5,2))
    if mode=="repair":
        for i in range(13):
            s.fill(SHADOW,(79,35+i*6,321,6))
            s.fill(DIM,(79,35+i*6,321,2))
        for x in (110,202,293):
            s.fill(INK,(x,54,76,48))
            for i in range(8):
                D.line(s,STEEL,(x+8+i*8,60),(x+8+i*8,72+i%4*6),2)
                D.circle(s,STEEL,(x+8+i*8,61),3,1)
    return s


@lru_cache(64)
def bust(who,left,blink,talking,tense):
    face=story_art.portrait(who,blink,talking,tense)
    if not left:face=pg.transform.flip(face,True,False)
    return pg.transform.scale(face,(176,180))


def scene(app):
    s=app.screen
    who,words=pair=app.lines[app.line]
    mode,chapter=shot(pair)
    key=story.rival(chapter)[7] if chapter else "harbour"
    t=app.t
    left=who in ("YOU","GUS")
    rival=story.surname(chapter) if chapter else "KANE"
    number=chapter if mode in ("pit","duel","loss","finish") and not left else 0
    body,trim=story_art.CAST[rival if number else "YOU"][3:5]
    s.fill(INK)
    s.blit(set_piece(mode,chapter),(0,0))
    x=186 if left else 39
    y=86
    if mode=="radio":
        y+=round(math.sin(t*25))
        # White trackside fence posts sweep past at the car's speed.
        for i in range(9):
            a=int(i*64-t*278)%576-48
            D.line(s,SHADOW,(a,91),(a,110),3)
        for b in (92,98):D.line(s,STEEL,(0,b),(480,b))
        for i in range(14):
            a=int(i*113-t*(380+i*21))%570-90
            b=114+i*5
            D.line(s,WHITE if i%4==0 else STEEL,(a,b),(a+50,b),2)
        for i in range(10):
            s.fill(RED if i%2 else WHITE,((i*60-int(t*380))%600-60,104,60,8))
        s.blit(pg.transform.scale(formula((35,31,43),RED,8),(138,44)),(x-70+round(28*math.sin(t*2)),80))
    elif mode=="victory":
        for i in range(54):
            a=int(i*73+math.sin(t*4+i)*15)%480
            b=(i*19+int(t*44))%153
            D.rect(s,(ICE,GOLD,RED,WHITE)[i%4],(a,b,3,5))
    else:
        rack(s,419 if left else 16,153)
        if chapter in (5,8) and mode not in ("repair","finish"):
            for i in range(72):
                a=41+(i*67-int(t*60))%400
                b=36+(i*i*17+i*31+int(t*160))%84
                D.line(s,(171,200,230),(a,b),(a-2,b+7))
        if mode!="repair":
            mechanic(s,x+85,127,t*.8,(43,70,117))
    s.blit(formula(body,trim,number),(x,y))
    if mode=="radio":
        for dx,r in ((42,26),(203,22)):
            center=x+dx,y+74-r
            D.circle(s,SHADOW,center,r-10)
            for j in range(6):
                angle=t*19+j*math.pi/3
                D.line(s,STEEL,center,(center[0]+math.cos(angle)*(r-11),center[1]+math.sin(angle)*(r-11)),2)
            D.circle(s,INK,center,6)
            D.circle(s,GOLD,center,3)
    if mode=="repair" and chapter:
        s.fill(INK,(x+63,52,146,22))
        s.fill(MINT,(x+63,52,3,22))
        stamp(s,story.PARTS[chapter-1][0]+"  /  FITTED",x+71,58,MINT)
    if mode=="repair" and not chapter:
        for j in range(10):
            phase=(t*.62+j*.1)%1
            px=x+67+int(math.sin(j*7+t)*phase*22)
            py=y+32-int(phase*74)
            D.circle(s,mix((44,39,55),(112,119,134),phase),(px,py),int(5+phase*10))
        D.ellipse(s,INK,(x+53,y+73,76,8))
        D.ellipse(s,(62,48,89),(x+65,y+75,39,2))
    if mode not in ("radio","victory"):
        mechanic(s,x+13,y+76,t,body if sum(body)>170 else RED)
        if mode=="repair":
            for j in range(10):
                f=(t*4+j*.1)%1
                a=x+41-f*(9+j*3)
                b=y+55-f*28+f*f*49
                D.line(s,GOLD if j%2 else WHITE,(a,b),(a+3,b-1))
    # Letterbox and a live location strip.
    s.fill(INK,(0,0,480,16))
    tags={"pit":"PIT LANE","radio":"TEAM RADIO","duel":"HEAD TO HEAD","finish":"PARC FERME",
          "repair":"GARAGE","loss":"PIT WALL","victory":"CHAMPIONS"}
    stamp(s,tags[mode],9,3,ICE)
    app.text(TRACKS[key][0],16,WHITE,(240,8))
    app.text("LAST LAP" if mode=="radio" else "AFTERMATH" if not chapter else "CHAPTER %02d"%chapter,
             16,GOLD,(470,8),"midright")
    tense=mode in ("repair","loss","radio") or who=="KANE" and mode in ("victory","finish")
    talking=app.shown<len(words) and int(t*10)%2==0
    face=bust(who,left,t%3.6<.10,talking,tense)
    s.set_clip((0,16,480,164))
    s.blit(face,(2 if left else 302,17+round(math.sin(t*3))))
    s.set_clip(None)
    s.fill(INK,(0,179,480,91))
    s.fill((24,25,49),(0,182,480,70))
    accent=ICE if left else (255,80,88)
    s.fill(accent,(0,179,480,2))
    sx=8 if left else 330
    D.polygon(s,INK,[(sx,157),(sx+145,157),(sx+134,181),(sx,181)])
    s.fill(accent,(sx,157,4,24))
    app.text(who,26,WHITE,(sx+12,170),"midleft")
    for j in range(3):
        a=sx+111+j*8
        D.line(s,accent,(a,176),(a+6,162),4)
    seen=int(app.shown)
    for i,text in enumerate(app.wrap(words,26,440)):
        if seen>0:app.text(text[:seen],26,WHITE,(19,186+i*20),"topleft")
        seen-=len(text)+1
    app.text("%02d / %02d"%(app.line+1,len(app.lines)),16,accent,(14,261),"midleft")
    app.text("A  NEXT      START  SKIP",16,WHITE,(465,261),"midright")

def briefing(app):
    progress=app.best["story"]
    chapter=progress["chapter"]
    who=story.surname(chapter)
    boss=story.rival(chapter)
    head,goal=story.title_of(progress)
    s=app.screen
    s.fill(INK)
    s.blit(set_piece("pit",chapter),(0,0))
    s.set_clip((0,0,480,140))
    if app.race.rain==0:
        veil=tile(480,105)
        veil.fill((20,34,78,89))
        s.blit(veil,(0,34))
        for j in range(60):
            a=45+(j*67-int(app.t*57))%390
            b=36+(j*j*17+j*31+int(app.t*150))%74
            D.line(s,(172,207,234),(a,b),(a-2,b+7))
    s.blit(bust(who,False,app.t%3.6<.1,False,False),(307,13))
    s.blit(formula(boss[2],boss[3],chapter),(44,54))
    s.set_clip(None)
    s.fill(INK,(0,0,480,20))
    app.text(head,20,GOLD,(11,10),"midleft")
    app.text(app.race.track.name,20,ICE,(467,10),"midright")
    D.polygon(s,INK,[(0,30),(216,30),(201,58),(0,58)])
    s.fill(RED,(0,30,5,28))
    app.text(boss[0],34,WHITE,(12,45),"midleft")
    s.fill(INK,(0,139,480,131))
    s.fill(RED,(0,139,480,2))
    s.fill(SHADOW,(0,141,480,27))
    app.text(goal,26,WHITE,(12,155),"midleft")
    weather="DRY" if app.race.rain is None else "WET" if not app.race.rain else "RAIN ON THE WAY"
    app.text("%d LAPS  /  %s"%(app.race.laps,weather),16,ICE,(468,155),"midright")
    app.text("PRIZE FOR BEATING "+who,16,STEEL,(12,183),"midleft")
    app.text(story.PARTS[chapter-1][0],26,GOLD,(12,202),"midleft")
    car=story.car_for(chapter)
    app.text("YOUR CAR",16,ICE,(244,181),"midleft")
    bars=(("SPEED",car["top"],76,92),("PULL",car["accel"],21,33),
          ("BRAKES",car["brakes"],38,60),("GRIP",2-car["drift"],.8,1.06))
    for k,(label,value,low,high) in enumerate(bars):
        y=180+k*13
        app.text(label,16,WHITE,(327,y),"midleft")
        full=max(1,min(10,round((value-low)/(high-low)*10)))
        for j in range(10):s.fill(MINT if j<full else DIM,(386+8*j,y-4,7,7))
    if progress.get("losses",0):
        app.text(boss[0]+" is taking it a little easier on you now.",16,WHITE,(12,222),"midleft")
    s.fill(SHADOW,(0,236,480,34))
    app.text("B   MAIN MENU",16,WHITE,(14,252),"midleft")
    app.text("A   START RACE",26,GOLD,(465,252),"midright")
