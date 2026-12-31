'''Race television director. Only numeric samples are retained for the replay.'''
from collections import deque
from functools import lru_cache
import math
from rules import clock
import pygame as pg
import pit_lane as pit
import story
import story_art
from race_art import INK, WHITE, GOLD, ICE, RED

D = pg.draw
NUM = {entry[1]: i for i, entry in enumerate(story.RIVALS, 1)}
CALLS = {
    'KAN': ('Watch the block!', 'That garage is still mine.', 'You got past my guard.'),
    'HOL': ('Wait for the weave.', 'Still chasing my tail?', 'Okay, that was quick!'),
    'PER': ('Catch him under braking.', 'Won it at the lights!', 'What a recovery!'),
    'BRA': ('Leave room for contact!', 'Too soft for this fight.', 'You never lifted.'),
    'ARN': ('Sell a dummy, then switch.', 'No way through.', 'You found a gap?'),
    'VOS': ('Easy on those wet brakes.', 'Love that rain.', 'On a wet track, too!'),
    'MOR': ('Break the tow!', 'Thanks for the tow!', 'Lost your slipstream.'),
    'SAT': ('Attack on the exit.', 'Right on schedule.', 'A perfect line.')
}


class Director:
    def __init__(self, app):
        r = self.r = app.race
        self.b = b = r.boss
        self.name = b.name.split()[-1]
        self.calls = CALLS[b.code]
        self.grudge = app.best.get('rivals', {}).get(b.code, 0)
        self.clock = self.slow = 0
        self.history = deque(maxlen=22)
        self.highlight = None
        self.score = -1
        self.behind = set()
        self.last = {p: -20 for p in r.players}
        self.notice = {}
        self.failure = None
        if not app.in_story:
            r.rain = r.rng.choice([None, None, 1, 2])
            for c in r.cars:
                if c.code in NUM:
                    c.styles = story.rival(NUM[c.code])[4]
            if r.rng.random() < .22:
                self.failure = r.rng.choice([c for c in r.cars if not c.player and c != b])

    def tick(self, app, dt):
        r, b = self.r, self.b
        if app.controls.any("brake"):
            self.notice.clear()
            self.slow = 0
        self.slow = max(0, self.slow-dt)
        self.clock += dt
        if r.lights > 0 or r.over:
            return
        if self.failure and r.time > 16 and self.failure.laps_done:
            self.failure.failure = True
            app.message = [[self.failure.code+' ENGINE!', 2] for _ in range(2)]
            self.failure = None
        if not self.history or r.time-self.history[-1][0] >= .09:
            self.history.append((r.time, {c: (c.dist,c.x) for c in r.cars}))
        for p in r.players:
            if p.finished is not None or p.broken:
                continue
            for c in r.cars:
                if c == p or c.finished is not None:
                    continue
                gap = c.dist-p.dist
                if gap > 4:
                    self.behind.add((p,c))
                elif gap < -1 and (p,c) in self.behind:
                    self.behind.remove((p,c))
                    if r.time < 3 or p.v < 30:
                        continue
                    score = (100 if c == b else 0) + 15-r.place(p) + p.laps_done*2
                    if score > self.score and len(self.history) >= 8:
                        self.score = score
                        self.highlight = p,c,list(self.history)
                    if c == b and self.clock-self.last[p] > 10:
                        self.last[p] = self.clock
                        self.notice[p] = self.clock
                        app.audio.play('pass')
                        if app.players == 1:
                            self.slow = .52
                if c == b and gap > 1:
                    self.notice.pop(p,None)

    def finish(self, app):
        r = self.r
        self.order = r.order()
        p = self.hero = min(r.players,key=r.place)
        self.win = p.finished is not None and r.place(p)==1
        self.beat = p.finished is not None and r.place(p)<r.place(self.b)
        if self.beat:
            app.best.setdefault('rivals',{})[self.b.code] = self.grudge+1
            app.save()
        self.champ = app.in_story and self.win and app.best['story']['chapter']==8 and app.best['story']['stage']=='duel'
        self.shots = []
        pairs = [(y.finished-x.finished,x,y) for x,y in zip(self.order,self.order[1:])
                 if y.finished is not None and (x.player or y.player)]
        if pairs and min(pairs,key=lambda row:row[0])[0] <= .16:
            self.photo = min(pairs,key=lambda row:row[0])
            self.shots.append(('photo',3.1))
        elif p.finished is not None:
            self.shots.append(('flag',2.2))
        if self.highlight and (self.score>=100 or r.rng.random()<.45):
            self.shots.append(('replay',2.2))
        self.shots += [('reaction',2.5),('pit',2.7)]
        if self.champ:
            self.shots += [('lap',2.4),('tour',4.8),('podium',4.6)]
        self.index = 0
        self.clock = 0
        app.go('finish')

    def advance(self,app,dt):
        shot,length = self.shots[self.index]
        if shot=='photo' and self.clock<1.2<=self.clock+dt:
            app.audio.play('shutter')
        self.clock += dt
        if app.controls.any('start'):
            app.go('over')
        elif self.clock>=length or app.controls.any('gas') or app.controls.any('brake'):
            self.index += 1
            self.clock = 0
            if self.index==len(self.shots):
                app.go('over')
            elif self.shots[self.index][0] in ('lap','podium'):
                app.audio.play('flag')


@lru_cache(64)
def side(body, stripe, code, width):
    return pg.transform.scale(pit.formula(body,stripe,NUM.get(code,0)),(width,round(width*.319)))


def car(s,c,x,y,w):
    s.blit(side(c.body,c.stripe,c.code,w),(round(x),round(y)))


def face(s,name,x,y,w,flip=False,tense=False):
    im = story_art.portrait(name,False,False,tense)
    s.blit(pg.transform.scale(pg.transform.flip(im,flip,False),(w,w)),(x,y))


def showdown(app, f):
    s, b, me = app.screen, app.race.boss, app.race.player
    name = app.tv.name
    s.set_clip((0,0,480,78))
    s.fill((17,14,39))
    for j in range(47):
        x=(j*193-int(f*1200))%620-120
        y=(j*37)%72
        D.line(s,[(65,37,97),(29,66,107),(148,39,74)][j%3],(x,y),(x+40+j*2,y),2)
    car(s,b,200-63*f,4,128)
    car(s,me,112+129*f,32,128)
    for x,n,col,flip in [(0,'YOU',ICE,False),(382,name,RED,True)]:
        eyes=story_art.portrait(n,False,False,True).subsurface((22,20,49,24))
        s.blit(pg.transform.scale(pg.transform.flip(eyes,flip,False),(98,48)),(x,4))
        D.rect(s,INK,(x,52,98,22))
        app.text(n,20,col,(x+49,63))
    for x,col in [(98,ICE),(380,RED)]:
        D.line(s,col,(x,0),(x,74),3)
    D.line(s,GOLD,(0,75),(479,75),3)
    s.set_clip(None)


def fireworks(s,t):
    for j,x in enumerate((62,396,154,325)):
        f=(t*.77+j*.36)%1
        for k in range(18):
            a=k*math.pi/9
            u,v=math.cos(a)*47,math.sin(a)*42
            y=48+j%2*21+f*f*24
            D.line(s,(GOLD,RED,ICE,WHITE)[j],(x+u*f,y+v*f),(x+u*f*.84,y+v*f*.84))


def mirror(app,p,gap,y):
    s,b=app.screen,app.tv.b
    app.panel((142,y,196,36),245)
    s.set_clip((146,y+3,188,29))
    D.polygon(s,pit.DIM,[(216,y+7),(264,y+7),(344,y+34),(136,y+34)])
    for sign in (-1,1):
        D.line(s,WHITE,(240+sign*24,y+7),(240+sign*98,y+34))
    x=240+int((p.x-b.x)*7)
    w=int(29+26/(1-gap*.2))
    # Front wing, exposed wheels and nose in the reflected view.
    for sign in (-1,1):
        s.fill(INK,(x+sign*w*.39-5,y+16,10,15))
        s.fill(pit.STEEL,(x+sign*w*.39-4,y+17,7,2))
    D.circle(s,b.stripe,(x,y+15),6)
    s.fill(INK,(x-5,y+13,10,3))
    D.polygon(s,b.body,[(x-14,y+18),(x+14,y+18),(x+5,y+30),(x-5,y+30)])
    s.fill(b.stripe,(x-w//2,y+27,w,3))
    s.set_clip(None)
    app.text(app.tv.name,16,GOLD,(148,y+11),'midleft')
    app.text('%d M'%round(-gap),16,WHITE,(330,y+11),'midright')


def live(app):
    tv,s=app.tv,app.screen
    r,b,t=tv.r,tv.b,tv.clock
    solo=app.players==1
    if r.lights>0:
        return
    for i,p in enumerate(r.players):
        top=i*136
        if p.finished is not None or p.broken:
            continue
        h=270 if solo else 134
        gap=b.dist-p.dist
        final=p.laps_done==r.laps-1
        if final:
            s.fill(GOLD if int(t*4)%2 else RED,(0,top,480,2))
            if solo and r.track.length*r.laps-p.dist<500:
                fireworks(s,t)
        if p.draft:
            for j in range(12):
                f=(t*2+j*.21)%1
                x=(1 if j%2 else -1)*(90+j*9)
                D.line(s,ICE,(240+x*f,top+h*(.5+.43*f)),(240+x*(f+.09),top+h*(.54+.43*f)))
        if b.finished is not None or app.message[i][1]>0:
            continue
        point=app.painter.markers.get(p)
        age=t-tv.notice.get(p,-100)
        if solo and age<1.15:
            showdown(app,age/1.15)
            continue
        if point and 0<gap<180:
            x,y=point
            y+=top-3
            if y>top+(86 if solo else 38):
                x=max(36,min(444,x))
                app.panel((x-34,y-27,68,17),236)
                app.text(tv.name,16,WHITE,(x,y-18))
                D.polygon(s,GOLD if gap>15 or int(t*6)%2 else RED,[(x-6,y-10),(x+6,y-10),(x,y)])
        y=top+5
        if age<2.7:
            app.panel((119,y,242,31))
            app.text('%s PASSED   /   P%d'%(tv.name,r.place(p)),20,ICE,(240,y+12))
            app.text('GUS  /  %d M CLEAR'%round(-gap),16,WHITE,(240,y+25))
        elif -38<gap<0 and b.v>p.v-1:
            mirror(app,p,gap,y)
        elif solo and 0<=gap<100:
            app.panel((125,6,218,45))
            face(s,tv.name,127,7,43,True)
            app.text('RIVAL  /  '+tv.name,20,WHITE,(176,19),'midleft')
            app.text('CLOSING' if p.v>b.v else 'AHEAD',16,ICE,(176,38),'midleft')
            app.text('%d M'%round(gap),26,GOLD,(337,35),'midright')
        if solo and r.wet and int(r.time)%18<3:
            app.text('GUS  /  Wet track. Brake early!',20,ICE,(240,236))
        elif solo and 0<gap<42 and int(r.time)%14<4:
            app.text('GUS  /  '+tv.calls[0],20,GOLD,(240,236))


def backdrop(s,key,t,wet=False):
    s.blit(pit.horizon(key),(0,0))
    s.fill((49,49,73),(0,104,480,166))
    for y in (116,139,181,241):
        s.fill(pit.DIM,(0,y,480,2))
    for x in range(0,480,24):
        s.fill(RED if x%48 else WHITE,(x,102,24,10))
        for j in range(4):
            a=x+j*6
            y=94+int(2*math.sin(t*7+a))
            s.fill((GOLD,RED,ICE,WHITE)[(x//24+j)%4],(a,y,4,102-y))
            s.fill(INK,(a,y-4,4,4))
            if (int(t*14)+a//6)%47==0:
                D.line(s,WHITE,(a-5,y-5),(a+5,y-5))
                D.line(s,WHITE,(a,y-10),(a,y))
    if wet:
        for j in range(94):
            x=(j*137-int(t*85))%480
            y=(j*73+int(t*261))%270
            D.line(s,(152,179,205),(x,y),(x-2,y+6))
            s.fill(pit.STEEL,(x,120+j*47%149,8,1))


def grid(app):
    tv,s=app.tv,app.screen
    t=tv.clock
    backdrop(s,tv.r.track.key,t,tv.r.wet)
    for j,c in enumerate(tv.r.cars):
        x=round(118+(tv.r.cars.index(tv.b)-j)*171+(min(t,1.5)-1.5)*300)
        if -180<x<480:
            car(s,c,x,115+34*(j%2),163)
    face(s,tv.name,338,39,130,True,True)
    app.panel((0,0,480,38),245)
    app.text(tv.r.track.name,34,WHITE,(14,20),'midleft')
    app.text('STARTING GRID',20,GOLD,(463,20),'midright')
    app.panel((0,205,480,65),245)
    app.text('RIVAL   /   '+tv.name,26,RED,(14,222),'midleft')
    line='You beat me %d time%s. Never again.'%(tv.grudge,'' if tv.grudge==1 else 's') if tv.grudge else tv.calls[1]
    app.text(line,20,WHITE,(14,249),'midleft')
    app.text('START  SKIP',16,ICE,(465,249),'midright')
    if t>2.2:
        previous=s.copy()
        app.painter.road(s,tv.r,tv.r.player)
        w=int(480*min(1,(t-2.2)/.5))
        s.blit(previous,(w,0),(w,0,480-w,270))
        s.fill(RED,(w,0,5,270))


def flag(s,t):
    D.line(s,INK,(363,109),(353,38),4)
    for i in range(8):
        for j in range(5):
            y=38+j*8+int(4*math.sin(t*8+i*.8))
            s.fill(WHITE if (i+j)%2 else INK,(354+i*8+j,y,9,10))


def smoke(s,x,y,t):
    for j in range(22):
        f=(t*1.4+j*.177)%1
        D.circle(s,(136+j*4,144+j*4,161+j*4),(x-f*(48+j*2),y-f*(24+j)),3+int(11*f))


def crew(s,x,y,t,col):
    D.rect(s,col,(x-8,y-28,16,28))
    D.circle(s,INK,(x,y-34),10)
    D.circle(s,col,(x,y-35),8)
    s.fill(ICE,(x-7,y-37,14,4))
    for sign in (-1,1):
        a=x+sign*17
        b=y-41+int(5*math.sin(t*10+x))
        D.line(s,col,(x+sign*6,y-22),(a,b),6)
        D.circle(s,WHITE,(a,b),4)


def podium(app,t):
    s,tv=app.screen,app.tv
    fireworks(s,t)
    for i,(x,y) in enumerate([(240,154),(139,177),(341,194)]):
        if i>=len(tv.order):
            break
        c=tv.order[i]
        s.fill(INK,(x-50,y,100,230-y))
        s.fill(c.body,(x-48,y,96,6))
        app.text(str(i+1),34,GOLD,(x,y+20))
        crew(s,x,y,t,c.body)
        if i:
            for j in range(32):
                f=(j*.137+t*1.8)%1
                D.circle(s,WHITE,(x+(1 if i==1 else -1)*f*130,y-46-200*f*(1-f)+j%9),1)
    y=85-int(min(1,t)*16)
    for a in (224,256):
        D.circle(s,GOLD,(a,y+9),10,3)
    D.polygon(s,GOLD,[(223,y),(257,y),(250,y+21),(242,y+25),(242,y+33),(251,y+37),(229,y+37),(238,y+33),(238,y+25),(230,y+21)])
    s.fill(WHITE,(229,y+3,4,11))
    app.text('WORLD CHAMPION',48,GOLD,(240,34))
    app.text('GUS  /  From the barn to the top step!',20,WHITE,(240,244))

def finish(app):
    tv,s=app.tv,app.screen
    p,b,t=tv.hero,tv.b,tv.clock
    shot,length=tv.shots[tv.index]
    backdrop(s,tv.r.track.key,t,tv.r.wet)
    if shot=='photo':
        delta,a,c=tv.photo
        u=min(0,t-1.2)
        for car_obj,y,delay in [(a,98,0),(c,158,delta)]:
            car(s,car_obj,151+u*226-min(144,delay*getattr(car_obj,'flag_speed',car_obj.v)*38),y,191)
            app.text(car_obj.code,20,WHITE,(32,y+28))
        s.fill(GOLD,(340,36,2,194))
        app.text('PHOTO FINISH',34,GOLD,(240,22))
        if t>=1.2:
            app.text('%s   /   +%.3f SEC   /   %s'%(a.name,delta,c.name),26,WHITE,(240,232))
        if 1.2<=t<1.27:
            s.fill(WHITE)
    elif shot=='replay':
        a,c,frames=tv.highlight
        # Interpolate both lateral position and distance from the same recorded instant.
        u=t/length*(len(frames)-1)
        k=int(u)
        def sample(obj):
            return tuple(v+(w-v)*(u-k) for v,w in zip(frames[k][1][obj],frames[min(k+1,len(frames)-1)][1][obj]))
        d,x=sample(a)
        e,y=sample(c)
        for obj,dist,lane in sorted([(a,d,x),(c,e,y)],key=lambda row:row[2]):
            car(s,obj,155+(dist-(d+e)/2)*14,136+lane*6,170)
        app.text('REPLAY   /   %s  VS  %s'%(a.code,c.name),26,GOLD,(240,26))
        for j in range(6):
            s.fill(WHITE,((j*100-int(t*540))%600-90,222,62,3))
    elif shot in ('flag','lap'):
        flag(s,t)
        if shot=='lap':
            fireworks(s,t)
        for j in range(14):
            s.fill(WHITE if j%2 else INK,(332,112+j*10,10,10))
            s.fill(INK if j%2 else WHITE,(342,112+j*10,10,10))
        x=round(-250+t*325) if shot=='flag' else round(20+t*66)
        car(s,p,x,126,254)
        if tv.win:
            D.line(s,p.body,(x+136,156),(x+130,125),8)
            D.circle(s,WHITE,(x+130,123),6)
        app.text('VICTORY LAP' if shot=='lap' else 'CHEQUERED FLAG',34,GOLD,(240,26))
    elif shot=='reaction':
        car(s,p if tv.beat else b,round(130+t*90),122,160)
        face(s,'YOU',-14,47,173,False,not tv.beat)
        face(s,tv.name,321,47,173,True,tv.beat)
        s.fill(INK,(0,207,480,63))
        app.text(tv.name+'   /   '+tv.calls[2 if tv.beat else 1],20,GOLD,(240,224))
        if not tv.beat:
            D.arc(s,INK,(32,174,96,64),0,math.pi,9)
            for x in (40,120):
                D.circle(s,WHITE,(x,191),10)
        app.text('RIVAL DEFEATED' if tv.beat else 'RIVAL AHEAD',34,WHITE,(240,25))
    elif shot=='pit':
        if tv.win:
            for x in (82,126,170,310,354,398):
                crew(s,x,163,t,p.body)
            smoke(s,137,194,t)
        else:
            pit.mechanic(s,71,195,t,p.body)
        car(s,p,114 if tv.win else int(114-220*max(0,1-t)),133,254)
        title='VICTORY' if tv.win else ('P%d FINISH'%tv.r.place(p) if p.finished is not None else 'TIME OUT')
        app.text(title,72,GOLD if tv.win else WHITE,(240,56-int(95*max(0,1-t*4))))
        if tv.win:
            app.text('GUS  /  You brought it home!',20,WHITE,(240,229))
    elif shot=='tour':
        n=min(8,1+int(t*8/length))
        entry=story.rival(n)
        backdrop(s,entry[7],t,n==5)
        face(s,story.surname(n),302,28,174,True,True)
        s.blit(pit.formula(entry[2],entry[3],n),(int(t*200)%120-20,122))
        app.text('ROUND %02d  /  '%n+story.surname(n),26,WHITE,(18,30),'midleft')
        app.text(story.PARTS[n-1][0]+' RECOVERED',26,GOLD,(240,229))
    elif shot=='podium':
        podium(app,t)
    app.text('A  NEXT     START  SKIP',16,ICE,(470,260),'midright')


def results(app):
    tv,s,t=app.tv,app.screen,app.wait
    p=tv.hero
    backdrop(s,tv.r.track.key,t,tv.r.wet)
    pit.mechanic(s,36,201,t,p.body)
    car(s,p,50,147,205)
    for i in range(6):
        x=76+i*6+int(3*math.sin(t*7+i))
        D.line(s,pit.STEEL,(x,166-i*3),(x+2,162-i*3))
    pit.mechanic(s,233,213,t+1,p.body)
    app.panel((0,0,480,51),232)
    app.text(tv.r.track.name,20,ICE,(12,15),'midleft')
    if app.in_story:
        title=('DUEL WON' if app.best['story']['stage']=='duel' else 'QUALIFIED') if app.won else 'TRY AGAIN'
    else:
        title=('VICTORY' if tv.win else 'RACE RESULTS')
    app.text(title,34,GOLD,(12,35),'midleft')
    app.panel((267,5,208,260),220)
    app.text('CLASSIFICATION',20,GOLD,(371,19))
    for i,c in enumerate(tv.r.order()):
        if t<i*.065:
            break
        y=39+i*18
        if c.player:
            s.fill(RED if c==tv.r.player else (46,115,59),(271,y-8,199,17))
        app.text('%02d'%(i+1),16,WHITE,(277,y),'midleft')
        s.fill(c.body,(298,y-5,6,10))
        s.fill(c.stripe,(304,y-5,3,10))
        app.text(c.name,16,WHITE,(312,y),'midleft')
        app.text(clock(c.finished) if c.finished is not None else '---',16,WHITE,(465,y),'midright')
    for j,c in enumerate(tv.r.players):
        if t>.2+j*.25:
            app.text('%s   P%d   BEST   %s'%(c.code,tv.r.place(c),clock(c.best_lap)),20,WHITE,(128,65+j*18))
    if app.record:
        app.text('NEW LAP RECORD',20,GOLD,(128,104))
    elif app.in_story and not app.won:
        app.text('TARGET   /   TOP %d'%story.target(app.best['story']),20,GOLD,(128,104))
    if t>1.2:
        for i,item in enumerate(app.over_items()):
            y=231+i*22
            if app.i==i:
                D.polygon(s,RED,[(46,y+10),(56,y-10),(218,y-10),(208,y+10)])
            app.text(item,26,WHITE,(132,y))
