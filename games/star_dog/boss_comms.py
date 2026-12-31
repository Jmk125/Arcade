"""Short intercepted calls. The live combat state selects the exchange."""
import math
import pygame as pg

# First line is the adversary, optional second line is the flight leader.
CALLS={
    "NUTCRACKER":[
        ("I buried those balls fair and square!", "You buried them in MY yard."),
        ("The oak tree is sovereign territory!",),
        ("Fine! You can have the squeaky one!",)],
    "SPECIAL DELIVERY":[
        ("Package for Lucy. Signature required.", "I left teeth marks. Those count."),
        ("Nobody home? I'll try the back door.",),
        ("Last stop. Everybody off my bumper!",)],
    "VACUUM":[
        ("Pet hair detected. Starting deep clean.", "Penguin, hang on to your stuffing!"),
        ("MAXIMUM SUCTION.",),
        ("Foreign object in dust bag!",),
        ("Warranty void. Releasing everything!",)],
    "HOT HYDRANT":[
        ("I remember what you did at the park.", "That could have been ANY dog."),
        ("Hold still. This is a rinse cycle!",),
        ("Spin cycle!",),
        ("Time to flush you out!",),
        ("Every valve wide open!",)],
    "SHUFFLER":[
        ("Keep your eye on the ball.", "It's the only thing I ever do."),
        ("Was it here? Or over there?",),
        ("No sniffing! Eyes only!",)],
    "TREAT TRAP":[
        ("One biscuit per good dog.", "Better open the whole box."),
        ("Those sliders are paw-proof!",),
        ("Please stop eating the evidence.",)],
    "DREAM SHIFTER":[
        ("Bet those paws can't catch me.", "Watch my feet."),
        ("New legs. Same head start!",),
        ("Still chasing me in your sleep?",)],
    "NIGHT OWL":[
        ("I can hear you turn, little dog.",),
        ("All those windows. Which one is mine?",),
        ("Lights out. Let's see you track by ear.",)],
    "GRAVEKEEPER":[
        ("Pick a wreck. I'll carve your name.", "We came for the whole fleet."),
        ("Hear that? My flagship still has a pulse.",),
        ("Get away from my reactor!",)],
    "ADMIRAL QUACKERS":[
        ("I claim this tub for the Admiralty!", "You barely own the shallow end."),
        ("Dive! Leave them chasing bubbles!",),
        ("Behold the full might of the squeak!",)],
    "SANDWYRM":[
        ("I feel your engines in the sand.",),
        ("The dunes are my coils.",),
        ("Come closer. My master wants a word.",)],
    "ANUBARK":[
        ("Who woke my little puppy?", "Little? He ate a pyramid!"),
        ("The Golden Bone stays buried.",),
        ("Run, thief! I know your scent.",)],
    "SIR WHISKERS":[
        ("Stay here. The yard goes on forever.", "Then why did you put up a fence?"),
        ("Wake up and those wings are gone.",),
        ("You can hear them calling you, can't you?", "That's how I know the way home.")],
    "THE DEEP":[
        ("This little ship has gone quiet.", "Then you'll hear me coming."),
        ("Let go. Let him sink.",),
        ("You took my prize. Now I take you.",),
        ("Even the stones obey me.",)]
}


def cue(w):
    n,e=w.stage,w.encounter
    if w.state!="fly" or w.retreat or getattr(w.mission,"scene",0):return
    if n==2 and w.rift.phase=="fight":
        return "THE DEEP",2*int(w.rift.rock_shield)+int(w.rift.hp<=w.rift.total/2)
    if not w.boss or w.boss.dead:return
    i=w.boss_round-1
    if n==0:return "NUTCRACKER",i
    if not e or e.phase in ("intro","eject") or e.remaining<=0:return
    if n==1:return "SPECIAL DELIVERY",i
    if n==2:return "VACUUM",i+1 if i else int(e.pull)
    if n==3:
        return "HOT HYDRANT",i+2 if i else (2 if e.phase=="guns" else int(e.phase!="valves"))
    if n==4 and e.round<3:return "SHUFFLER",e.round
    if n==5:return "TREAT TRAP",i
    if n==6:return "DREAM SHIFTER",e.form
    if n==9:return "NIGHT OWL",i
    # The Red Collars and the final duel already have their own live channels.
    if n<10:return
    k=w.mission.section
    if n==10 and k in (1,2,4):return "GRAVEKEEPER",(1,2,4).index(k)
    if n==11 and k:return "ADMIRAL QUACKERS",k-1
    if n==12 and k>=3:return ("SANDWYRM" if k<6 else "ANUBARK"),k%3
    if n==13 and 7<=k<=9 and e.life!=9:return "SIR WHISKERS",k-7


class Channel:
    def __init__(self):
        self.seen=set()
        self.key=None
        self.elapsed=0
        self.cooldown=0

    def update(self,app,dt):
        self.cooldown=max(0,self.cooldown-dt)
        key=cue(app.world)
        if key!=self.key:
            self.key=None
        if not key or app.radio.now or app.radio.queue or app.reveal is not None or app.warning:
            return
        if self.key is None:
            if key in self.seen or self.cooldown:return
            self.key=key
            self.seen.add(key)
            self.elapsed=0
            self.cooldown=6
            app.audio.play("radio")
        self.elapsed+=dt
        if self.elapsed>=2.7*len(CALLS[key[0]][key[1]]):
            self.key=None

    def draw(self,app):
        if not self.key or app.radio.now or app.reveal is not None:return
        name,index=self.key
        reply=int(self.elapsed/2.7)
        text=CALLS[name][index][reply]
        t=self.elapsed%2.7
        if reply:
            pilot=next((p.who for p in app.world.players if p.lives),None)
            if pilot:app.radio_panel(pilot,text,t,53,229,True)
            return
        # Scrambled enemy carrier signal, distinct from friendly radio portraits.
        app.panel((53,229,374,38),232)
        red=(255,86,94)
        s=app.screen
        pg.draw.rect(s,red,(57,233,30,30),1)
        for j in range(12):
            h=round(2+10*abs(math.sin(14*t+j*2)*math.cos(5*t-j)))
            s.fill(red,(60+j*2,248-h,1,h*2))
        app.text(name,16,red,(94,240),"midleft")
        app.text("INTERCEPT",16,red,(419,240),"midright")
        app.text(text[:1+int(t*46)],16,(255,248,224),(94,255),"midleft")
