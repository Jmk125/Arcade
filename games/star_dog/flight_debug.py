"""Hidden practice selector. Launch using the same encounter factories as campaign play."""
import pygame as pg
import biscuit, dreams, somnia, boneyard, tempest, mirage, edge, temple, tundra, crumb, caldera, ravine
from rules import Thing
from pursuit import Pursuit, FORMS

CODE=("up","down","left","right","right","left","down","up")

def code(prefix,pressed):
    keys=[k for k,v in pressed.items() if v]
    if not keys:return prefix
    if len(keys)!=1:return ()
    sequence=prefix+tuple(keys)
    while sequence!=CODE[:len(sequence)]:sequence=sequence[1:]
    return sequence


def passes(stage):
    return [(dreams.STAGES[stage][1]+"  /  "+str(n),"boss",n) for n in (1,2,3)]


def routes():
    rows=[
        [("TREE SLALOM","rail",1780),("WINGMAN RESCUE","rail",3180),
         ("TURRET RUN","rail",4500),("ARCHES","rail",6400)]+passes(0),
        [("MOUNTAIN PATROL","rail",4000),("DEEP TUNDRA","rail",tundra.START-350),
         ("INNER BLIZZARD","rail",(tundra.START+tundra.END)//2)]+passes(1),
        [("ASTEROID GAUNTLET","rail",crumb.START-350),("WARP RINGS","rail",crumb.END-80),
         ("THE UNDERTOW","rift","drift"),("SQUID / RESCUE","rift","rescue"),
         ("SQUID / ASTEROID","rift","shield")]+passes(2),
        [("OVERHEAT","rail",caldera.START-350)]+[
            ("LAVA FORK "+str(j+1),"rail",f[0]-300) for j,f in enumerate(caldera.FORKS)]+
            [("COOLDOWN","rail",caldera.END-450)]+passes(3)+
            [("WATER BEAM","hydrant","charge"),("ROTATING GUNS","hydrant","guns")],
        [("INNER TEMPLE","rail",temple.ENTRY-420)]+[
            (name,"rail",temple.HALL+j*2200) for j,name in enumerate(temple.HALLS)]+
            [("LABYRINTH","section",2)]+[(name,"door",j) for j,name in enumerate(temple.ROOMS)]+
            [("CRYSTAL CHAMBER","crystal",0),("TEMPLE ESCAPE","escape",0),
             ("SHUFFLER / SHELL GAME","section",3),("IMPOSSIBLE SHUFFLE","shuffle",1),
             ("THE ILLUSIONIST","shuffle",2),("GIANT TENNIS BALL","shuffle",3)],
        [("DEFENSE GRID","factory",2820),("MAINTENANCE","section",1),
         ("VERTICAL SHAFT","factory",6090),("FACTORY","section",2),
         ("RESTRICTED LAB","factory",10900),("CARGO TRAIN","factory",12300),
         ("GRAVITY CORE","factory",15080),("GRAVITY FAILURE","section",3),
         ("VACUUM PACKAGING","section",4),("TURBINES","factory",24750)]+passes(5),
        [("RAVINE MIDPOINT","rail",ravine.LENGTH//2)]+[("CHASE / "+name,"chase",i) for i,name in enumerate(FORMS)],
        [("PALACE APPROACH","rail",2550),("RED COLLAR GUARD","boss",1)],
        [("THUNDERHEAD STORM","boss",1),("RED COLLAR / FIRST","aces",1),("RED COLLAR / REMATCH","aces",2)],
        [("CITY APPROACH","rail",2100),("MIDNIGHT EXPRESS","section",1),("DRONE HANGAR","section",2)]+[("OWL / "+d,"boss",i+1) for i,d in enumerate(("NORTHEAST","NORTHWEST","SOUTH"))],
    ]
    for module in (boneyard,tempest,mirage,edge):
        rows.append([(name,"section",i) for i,name in enumerate(module.NAMES) if i])
    rows[13].extend((name,"life",i) for i,name in enumerate((
        "THE SWAT","YARNAGEDDON","LASER POINTER","THE POUNCE","CARDBOARD",
        "MIDNIGHT","HAIRBALLS","THE ZOOMIES","FINAL DUEL")))
    rows[13].append(("LUCY'S ENDING","ending",0))
    for row in rows:row.insert(0,("LEVEL START","start",0))
    return rows


ROUTES=routes()


def seek(w,z):
    # Keep upcoming spawns, discard old waves rather than triggering them all at once.
    w.pending=[row for row in w.pending if row[0]>=z]
    if w.stage==4:
        m=w.mission
        m.section=int(z>=temple.ENTRY)
        m.spawns=[q for q in m.spawns if q[0]>=z+180]
    center=caldera.center(z) if w.stage==3 else ravine.center(z) if w.stage==6 else 0
    for p in w.players:
        p.z=z
        p.x+=center
        p.safe=2


def position(w,kind,n):
    events=[]
    m=w.mission
    if kind=="start":return events
    if kind=="rail":
        seek(w,n)
    elif kind=="factory":
        m.enter(sum(at<=n for at in biscuit.START)-1)
        seek(w,n)
        m.queue=[q for q in m.queue if q[0]>n]
        if n==10900:
            m.lab=True
            m.queue.append((biscuit.LAB+670,"ultimate",0,29,1,14))
    elif kind=="section":
        m.enter(n)
        if w.stage==13:m.scene=0
    elif kind=="rift":
        seek(w,crumb.END+1)
        w.pending.clear()
        w.rift.thing=Thing
        w.rift.count=7
        w.rift.rock_shield=n=="shield"
        w.rift.begin(w,"drift" if n=="drift" else "fight",events)
    elif kind in ("door","crystal","escape"):
        m.enter(2)
        m.talk.clear()
        if kind=="escape":
            m.broken.update(m.crystals)
            m.start_escape(events)
        else:
            room=n if kind=="door" else m.crystals[0]
            for p in w.players:m.begin_passage(p,room)
            m.populate(room)
            for p in w.players:
                p.z=m.gate+(temple.HOLD-180 if kind=="crystal" else 5)
                p.safe=1
            w.things[:]=[t for t in w.things if t.z>w.z]
    elif kind=="shuffle":
        m.enter(3)
        e=w.encounter
        w.things=[e.head]
        e.round=min(n,2)
        e.remaining=e.total-e.round*12*e.mult
        e.shuffle()
        if n==3:
            # Use the real break sequence so the runaway ball gets its normal health and flight.
            e.secret.radius=11
            for _ in range(2):w.strike(e.secret,e.secret.hp,events)
            w.blasts.clear()
    elif kind=="chase":
        seek(w,w.boss_at)
        w.pending.clear()
        w.encounter=e=Pursuit(w,Thing,events)
        if n:
            e.form=n
            e.hp=e.form_hp[n]
            e.remaining=sum(e.form_hp[n:])
            e.terrain=[(-10000,n)]
            events.clear()
            e.start(events)
    elif kind in ("life","ending"):
        if kind=="ending":n=8
        m.enter(7+n//3)
        m.scene=0
        e=w.encounter
        if n%3:
            e.remaining=9-n
            e.start(events)
        if kind=="ending":w.state="won"
    else:
        w.pending.clear()
        if w.stage<6:seek(w,w.boss_at)
        if w.stage==5:m.section=5
        if kind=="boss" and w.stage!=9:w.boss_round=n
        w.spawn_boss(events)
        if w.stage==9 and n>1:
            # Court initializes pilot flight state only on first entry.
            w.boss_round=n
            w.spawn_boss(events)
        e=w.encounter
        if kind=="aces":
            e.parts.clear()
            e.remaining=4
            e.tier=n
            e.scramble(w)
        elif kind=="hydrant":
            for part in list(e.parts):w.strike(part,part.hp,[])
            e.hydrant(1.2,[])
            if n=="guns":
                e.hydrant(2.3,[])
                e.hydrant(1.7,[])
            w.blasts.clear()
            for p in w.players:p.health=100
    return events


class Selector:
    def __init__(self):
        self.stage=self.phase=0
        self.crew=1
        self.lasers=1
        self.campaign=None

    def open(self,app):
        if self.campaign is not None:
            app.save_data,app.pilots,app.stage=self.campaign
            self.campaign=None
        app.audio.start_music()
        app.go("debug")
        app.i=1 if self.phase else 0

    def launch(self,app):
        if self.campaign is None:self.campaign=(app.save_data,app.pilots,app.stage)
        # No checkpoint, unlock, high score or gear is shared with a real run.
        app.save_data={**{k:app.save_data.get(k,False) for k in ("flip","flip2","aim_assist")},
                       "buttons":app.save_data.get("buttons",{})}
        app.save_data["best"]=0
        app.stage=self.stage
        app.pilots=["lucy","baxter"][:self.crew]
        app.launch()
        w=app.world
        _,kind,n=ROUTES[self.stage][self.phase]
        events=position(w,kind,n)
        for p in w.players:p.level=self.lasers
        app.revealed=kind in ("shuffle","hydrant","aces") or (kind=="chase" and n>0)
        app.react(events)
        app.follow(0)
        if kind=="ending":
            app.audio.stop_music()
            app.ending_time=0
            app.go("credits")
        else:app.audio.flight_music(w)

    def update(self,app,keys):
        if keys["bomb"]:
            app.go("title")
            return
        if keys["fire"] or keys["start"]:
            self.launch(app)
            return
        dy=keys["down"]-keys["up"]
        dx=keys["right"]-keys["left"]
        if dx or dy:app.audio.play("menu")
        app.i=(app.i+dy)%4
        if not dx:return
        if app.i==0:
            self.stage=(self.stage+dx)%len(ROUTES)
            self.phase=0
        elif app.i==1:self.phase=(self.phase+dx)%len(ROUTES[self.stage])
        elif app.i==2:self.crew=3-self.crew
        else:self.lasers=1+(self.lasers-1+dx)%4

    def draw(self,app):
        s=app.screen
        s.blit(somnia.space(False),(0,0))
        s.blit(somnia.globe(self.stage,53),(14,78))
        app.text("FLIGHT DEBUG",28,somnia.GOLD,(20,25),"midleft")
        app.text("PRACTICE   /   NO SAVE",16,somnia.ICE,(460,25),"midright")
        s.fill((53,96,145),(18,44,444,1))
        row=ROUTES[self.stage]
        app.text("SECTOR %02d"%(self.stage+1),18,somnia.WHITE,(67,203))
        fields=(("PLANET",dreams.STAGES[self.stage][0]),("PHASE  %02d / %02d"%(self.phase+1,len(row)),row[self.phase][0]),
                ("CREW",("SOLO","LOCAL CO-OP")[self.crew-1]),("LASERS",("SINGLE","TWIN","SUPER","NOVA")[self.lasers-1]))
        for j,(label,value) in enumerate(fields):
            y=54+j*42
            active=app.i==j
            pg.draw.rect(s,(31,65,107) if active else (12,21,48),(135,y,325,39),border_radius=4)
            if active:s.fill(somnia.GOLD,(135,y,3,39))
            app.text(label,16,somnia.ICE,(162,y+10),"midleft")
            app.text(value,22,somnia.GOLD if active else somnia.WHITE,(297,y+26))
            if active:
                for x,arrow in ((148,"<"),(446,">")):app.text(arrow,18,somnia.GOLD,(x,y+25))
        app.text("UP / DOWN   SELECT      LEFT / RIGHT   CHANGE",16,somnia.WHITE,(240,236))
        app.text("A  LAUNCH      B  BACK",18,somnia.GOLD,(240,255))
