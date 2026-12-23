"""Physical terminal cabinets and low-resolution video link."""
import math
import textwrap
import pygame as pg
import remote_ops as ops
from remote_ops import ICE, HOT, WHITE, SUN, OK, VIOLET, SKY, ROCK, BLUE, sprite

D=pg.draw

def cabinet(kind,on):
    s=pg.Surface((76,80),pg.SRCALPHA)
    rare=kind==ops.RARE
    remote=kind in ops.ROMS
    ink=(10,12,26)
    rim=(63,79,111)
    shell=(157,179,195)
    c=OK if on else SUN if rare else ICE if remote else VIOLET if kind=="ancient" else (255,147,69)
    def box(x,y,w,h,col):
        s.fill(ink,(x-2,y-2,w+4,h+4))
        s.fill(col,(x,y,w,h))
        s.fill(WHITE,(x,y,w,1))
        s.fill(rim,(x,y+h-3,w,3))
    D.ellipse(s,(3,5,17,141),(3,59,69,19))
    box(13,56,50,14,rim)
    for x in (10,55):
        box(x,60,11,12,shell)
        s.fill(ink,(x+2,64,7,3))
    if rare:
        box(17,14,42,51,(145,64,107))
        box(15,8,46,12,SUN)
        s.fill(ink,(19,10,38,7))
        for x in (25,38,51):sprite(s,x,13,ops.GEM,c)
        box(22,49,32,21,(107,53,100))
        s.fill(ink,(33,59,10,9))
        s.fill(c,(36,60,4,2))
    else:
        for x in (12,58):
            box(x,36,7,23,rim)
            for y in range(39,55,4):s.fill(ink,(x+1,y,5,2))
        box(20,50,36,18,shell)
        for x in range(24,53,5):s.fill(ink,(x,61,3,4))
        D.line(s,ink,(22,24),(22,6),4)
        D.line(s,shell,(22,23),(22,6),2)
        D.circle(s,ink,(22,6),4)
        D.circle(s,c,(22,6),2)
        if remote or kind=="upload":
            D.line(s,ink,(51,22),(51,12),7)
            D.polygon(s,ink,[(35,8),(62,3),(60,13),(53,18),(45,18)])
            D.polygon(s,shell,[(38,9),(60,5),(57,13),(49,16)])
            D.line(s,rim,(50,12),(47,4),2)
            D.circle(s,c,(47,4),3)
    box(17,22,42,27,SUN if rare else shell)
    s.fill(ink,(20,25,36,20))
    s.fill((19,31,51),(22,26,32,18))
    if on:
        D.lines(s,c,False,[(31,35),(36,40),(45,30)],3)
    elif remote:
        sprite(s,37,35,ops.JET,c)
        for x in range(24,53,4):s.fill(c,(x,42,2,1))
        for x in (23,50):s.fill(c,(x,28,3,3))
    elif rare:
        sprite(s,38,35,ops.BUG,SUN)
        for x in (26,48):s.fill(HOT,(x,33,2,4))
    else:
        for i,w in enumerate((17,24,12,21)):s.fill(c,(25,29+i*4,w,2))
        s.fill(WHITE,(48,40,3,3))
    box(15,49,46,9,rim)
    if rare:
        D.circle(s,HOT,(25,49),4)
        for x in (44,52):D.circle(s,SUN,(x,53),2)
    else:
        for x in range(19,44,4):
            for y in (51,54):s.fill(shell,(x,y,3,2))
        s.fill(c,(48,51,8,4))
    return s


def station(r,s,o,x,y,t):
    if not (-55<x<s.get_width()+55 and -55<y<s.get_height()+90):return
    rare=o.kind==ops.RARE
    c=OK if o.done else SUN if rare else ICE if o.kind in ops.ROMS else (255,147,69)
    D.ellipse(s,(22,26,44),(x-38,y-6,76,24))
    D.ellipse(s,c,(x-36,y-5,72,20),2)
    s.blit(r.terminal_sprite(o.kind,o.done),(x-38,y-63))
    if not o.done:
        if int(t*3)%2:D.circle(s,WHITE,(x-16,y-57),2)
        if rare:
            for i in range(8):
                s.fill(SUN,(x+32*math.sin(31*i),y+10-(t*23+17*i)%74,2,3))
        label="RELIC" if rare else "LINKED" if getattr(o,"hacker",None) else "REMOTE" if o.kind in ops.ROMS else "UPLINK"
        D.rect(s,SKY,(x-30,y-78,60,14))
        r.fonts.text(s,label,8,c,(x,y-71),"mc")


def panel(r,s,b,t):
    rare=b.kind==ops.RARE
    c=SUN if rare else ICE
    title,tag,_,goal,controls=ops.VAULT if rare else ops.CATALOG[b.kind]
    def text(msg,y,col=WHITE,size=8):
        r.fonts.text(s,msg,size,col,(210,y),"mc",shadow=False)
    n=0 if rare else 1+list(ops.ROMS).index(b.kind)
    text(f"RCO-{n:02d}   /   "+("UNKNOWN SIGNAL" if rare else "REMOTE OPERATIONS")+"   /   "+tag,97,c)
    D.rect(s,BLUE,(15,112,390,294))
    frame=pg.transform.scale(b.screen,(384,288))
    for y in range(0,288,4):frame.fill((198,209,218),(0,y,384,1),pg.BLEND_RGB_MULT)
    if rare and int(t*9)%6==0:
        v=int(t*177)%276
        frame.blit(frame.copy(),(6,v),(0,v,378,10))
    s.blit(frame,(18,115))
    if not b.ready or b.wait or b.end:
        D.rect(s,SKY,(29,186,362,132))
        D.rect(s,c,(29,186,362,132),2)
        if b.end:
            text("SIGNAL LOST" if b.kind=="botrun" else "MISSION COMPLETE",231,OK,14)
            text("RETURNING TO FIELD CONTROL",273)
        elif b.wait:
            text("LINK FAILED",233,HOT,14)
            text("RESETTING HARDWARE",275)
        else:
            text("UNLICENSED ROM" if rare else "VEHICLE ONLINE",211,c,12)
            for i,line in enumerate(textwrap.wrap(goal.upper(),40)):text(line,241+i*14)
            text("PRESS FIRE TO CONNECT",294,WHITE if int(t*3)%2 else SUN,10)
    text(b.status,424,SUN,10)
    for i,line in enumerate(textwrap.wrap(controls.upper(),45)):text(line,450+15*i,WHITE)
