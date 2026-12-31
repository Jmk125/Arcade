"""Planet-native creatures. Normal missions and set-piece bosses keep their own actors."""
import math
import anomalies
import random
from math import hypot,sin,cos
from types import SimpleNamespace
import ecology

# Planet, species, carapace, health, speed, body plan, behavior, field advice
DATA=[
("VERDANT","THORNRUNNER","a9f358",22,93,"thorn","Fans out three barbed needles.","Strafe between volleys. Rush during the reload."),
("RUSTBALL","DUST DEVIL","ffd387",24,79,"coil","Launches a wandering vortex that shoves troopers.","Dodge across its path. The funnel travels in a straight line."),
("FROSTBITE","FROST MITE","53eaff",18,108,"mite","Leaves a slippery ice trail.","Approach across the trail instead of following it."),
("VIOLET","RIFT BUG","ff8de9",26,85,"rift","Blinks sideways when a shot wounds it.","Keep firing at the bright arrival flash."),
("SLUDGE","SLIME SPLITTER","c2fb4c",26,69,"slime","Splits into two fast, fragile offspring on death.","Use a scatter shot or keep a flame stream running."),
("CALDERA","MAGMA BEETLE","ff9641",29,70,"beetle","Leaves hot pools in its wake.","Circle wide. Avoid the molten shell after death."),
("SUNDRIFT","SAND SCORPION","ff804e",29,82,"scorpion","Hides under the sand and erupts at your last position.","Move off the ring. Shoot when the tail emerges."),
("THE SHARD","GRAVITY LEECH","b997ff",20,72,"leech","Drags nearby explorers toward its core.","Stay beyond the pull radius or shoot the core first."),
("OVERGROWTH","VINE CRAWLER","bbff5e",24,88,"vine","Roots troopers with a delayed lash.","Leave the marked patch before vines snap shut."),
("NEON CITY","EMP DRONE","69f4ff",22,100,"drone","Its pulse temporarily disables squad drones and warp packs.","Back out of the field when its antenna charges."),
("THE HIVE","NURSE","ffb4d4",27,69,"nurse","Heals nearby bugs and periodically releases larvae.","Prioritize the pink nurse before attacking the swarm."),
("OCEANIC","RIPTIDE","47edff",23,85,"fin","Swims swiftly through channels and lunges onto shore.","Sidestep its rush. Fight on dry islands."),
("RAINMIRE","BOG HOPPER","ffe661",25,71,"hopper","Leaps above cover to slam the marked ground.","Keep moving until it lands. Attack during recovery."),
("BONEYARD","BONE COLLECTOR","ffe3ac",26,71,"bone","Grows bone plates from nearby casualties.","Intercept it before other bugs die. Heavy hits strip plates."),
("PRISM","REFRACTOR","ff77fc",21,88,"mirror","Projects two moving copies of itself.","Track the shadow. Reflections have none."),
("ABYSS","STALKER","5afae6",23,94,"stalker","Fades into the dark before a close-range pounce.","Watch for paired eyes. Fire as its outline returns."),
("MYCELIA","PUFFBACK","ffad68",24,73,"cap","Bursts into a spreading cloud of toxic spores.","Finish it at range and wait for the spores to disperse."),
("TEMPEST","CONDUCTOR","5fffff",22,68,"coilbug","Arcs lightning to a nearby bug across the marked line.","Break the link by killing either end or leave the line."),
("GRAVEYARD","SCRAPPER","ffca5f",26,75,"scrap","Scavenges wreckage for armor.","Catch it away from wrecks. Each hit breaks a plate."),
("ECLIPSE","PHANTOM","f779ab",22,86,"ghost","Phases through solid cover in short bursts.","Watch its wake. Fire as it leaves cover."),
("FERRUM","WELDER","ffc760",23,78,"welder","Repairs wounded bugs and damaged hostile towers.","Follow the welding sparks back to the mechanic."),
("CORALLIA","SHELLBACK","ff9073",31,62,"shell","Its broad shield deflects frontal fire.","Flank while it braces or use a blast behind its shield."),
("THE HOLLOW","BURROWER","ffd490",25,79,"worm","Tunnels under rock, leaving a moving trail.","Move across the trail and attack after it surfaces."),
("ZEPHYR","GLIDER","f6f5a6",21,98,"wing","Circles overhead before a steep diving attack.","Leave the landing circle and fire during its recovery."),
("EDEN","MIMIC","ff93cc",26,86,"flower","Imitates a flowering shrub until disturbed.","Look for blinking eyes. Shoot from outside its reach.")]
HOME={row[0]:row[5] for row in DATA}
SPEC={key:SimpleNamespace(home=world,name=name,col=tuple(bytes.fromhex(rgb)),hp=hp,speed=speed,
                           habit=habit,tip=tip) for world,name,rgb,hp,speed,key,habit,tip in DATA}
STATS={key:dict(hp=v.hp,spd=v.speed,r=13,dmg=9,pts=90) for key,v in SPEC.items()}
COMMON=("crawler","spitter","brute","bomber")
WILD={
"grazer":("RIDGEBACK","Herds graze together and stampede away from gunfire.","Harmless. Watch their escape direction to spot distant fighting."),
"predator":("DUSK JAW","Stalks common bugs and pounces when they wander close.","It ignores explorers. Lead pursuing bugs into its hunting range."),
"lights":("LANTERN FLIES","Luminous swarms scatter as explorers brush past.","Harmless. Look for their gathering lights between encounters.")}
# Seven records per page. The five Hive organs share a combat type but have
# separate portraits and tallies. A Splitter is a single multi-stage encounter.
FIELD={
"crawler":("CRAWLER","Closes in quickly and bites at close range.","Backpedal and sweep fire across the pack."),
"spitter":("SPITTER","Keeps its distance and launches acid.","Move across its aim while closing the gap."),
"brute":("BRUTE","Pauses to line up a heavy charge.","Step aside as it commits to a direction."),
"bomber":("BOMBER","Detonates on contact or when killed.","Shoot early. Leave room to escape the blast."),
"nest":("BUG NEST","Breeds reinforcements while you are nearby.","Destroy the nest before clearing its offspring."),
"tower":("SPORE TOWER","Shielded by feeder pods. Lobs hatching seeds.","Pop the pods. Shoot seeds before they hatch."),
"egg":("BROOD EGG","Hatches into a pair of hungry crawlers.","Smash the clutch before its timer runs out."),
"root":("ARMORED ROOT","Anchors giant plants and powers gun shields.","Destroy all three roots to break the network."),
"tendril":("ABYSSAL TENDRIL","Surfaces around an activated ancient seal.","Clear every arm to expose the Abyssal."),
"LUNGS":("HIVE LUNGS","Living respiratory tissue feeding the Hive.","Destroy the lungs to silence their attacks."),
"BRAIN":("HIVE BRAIN","Alerts distant packs and speeds up the swarm.","Destroy it early to reduce the alert radius."),
"STOMACH":("HIVE STOMACH","Produces pools of digestive acid.","Move clear of the marked ground."),
"BROOD SAC":("HIVE BROOD SAC","Incubates waves of defending bugs.","Break it early to reduce reinforcements."),
"ADRENAL":("ADRENAL GLAND","Drives the living planet into a frenzy.","Destroy the gland before tackling the heart.")}
CHIEFS={
"queen":("BROOD MOTHER","Spits acid and calls in fresh crawlers.","Circle the queen and thin out the brood."),
"ironhorn":("IRONHORN","Armored plates blunt attacks during its charge.","Dodge the charge. Fire while it is stunned."),
"prism":("PRISM WEAVER","A protective field blocks distant shots.","Step inside the cyan ring and dodge the beams."),
"splitter":("SPLITTER","Splits twice into smaller fighting forms.","Clear every fragment for one victory."),
"abyss":("THE ABYSSAL","Rises after the last tentacle falls.","Avoid expanding rings and fire at the eye."),
"heart":("HIVE HEART","The planet exposes its heart after losing its organs.","Watch the gaps in the rings and keep firing."),
"beast":("GREAT HUNT BEAST","An oversized brute retreats twice when wounded.","Follow fresh claw prints after each retreat. Watch for reinforcements.")}
SECRET_CHIEFS={
    "warden":("GEODE WARDEN","Guards a buried crystal chamber. Its volleys widen below half health.",
              "Dodge between shots and leave marked circles before the floor ruptures.")}
SECRET_CHIEFS.update({k:v[:3] for k,v in anomalies.DATA.items()})
RECORDS={**FIELD,**CHIEFS,**SECRET_CHIEFS}
BOOK=tuple(SPEC)+tuple(WILD)+tuple(FIELD)+tuple(CHIEFS)


def guide(store):
    """The Warden belongs to the profile, not a particular planet."""
    found=dict.fromkeys(BOOK,0)
    kills=dict.fromkeys(BOOK,0)
    for world in store.worlds.values():
        for key,rank in world.get("seen",{}).items():
            if key in found:found[key]=max(found[key],rank)
        for key,n in world.get("kills",{}).items():
            if key in kills:kills[key]+=n
    progress=store.core_progress
    if progress.get("encountered") or progress["wins"]:
        found["warden"]=1
        kills["warden"]=progress["wins"]
    history=getattr(store,"discoveries",{})
    for key in anomalies.DATA:
        if history.get("seen."+key):
            found[key]=1
            kills[key]=history.get(("wins." if key in ("bridge","satellite") else "kills.")+key,0)
    return found,kills


def identify(e):
    return getattr(e,"guide_key",getattr(e,"organ",e.kind) if e.kind=="organ" else e.kind)


def tally(g,key):
    kills=g.world.setdefault("kills",{})
    kills[key]=kills.get(key,0)+1
    g.log_dirty=True
    discover(g,key)
    if key in CHIEFS:flush(g)


def flush(g):
    if g.log_dirty:
        g.save_world()
        g.log_dirty=False
        g.log_due=g.t+4



def setup(g):
    g.log_dirty=False
    g.log_due=4
    g.native=HOME[g.theme["name"]]
    g.bio_rng=random.Random(g.seed^0xFA09)
    g.zones=[]
    g.wild=[]
    g.carcasses=[]
    g.fallen=[]
    g.next_native=True
    for p in g.players:
        p.snared=p.emp=p.slide=0.


def wildlife(g):
    rng=g.bio_rng
    for i in range(4+min(g.level,6)):
        x,y=g.free_point(rng.uniform(170,g.W-170),rng.uniform(170,g.H-170),70)
        key=("lights","grazer","predator","lights")[i%4]
        for j in range(3 if key=="grazer" else 1):
            a,b=g.free_point(x+j*53,y+25*(j%2),24)
            g.wild.append(SimpleNamespace(kind=key,x=a,y=b,angle=rng.random()*6,panic=0.,timer=0.,seed=rng.random()*6))


def prepare(g,e):
    e.elite=g.bio_rng.random()<min(.09,.025+.003*g.level)
    if e.elite:
        e.mhp*=1.7
        e.hp=e.mhp
        e.spd*=1.09
        e.r=17
    e.windup=0
    e.cooldown=g.bio_rng.uniform(.6,2.1)
    e.trail=0
    e.plates=0
    e.blink=0
    e.cast=None
    e.dive=0
    e.ally=None
    e.casts=0
    e.hidden=e.kind in ("flower","stalker")
    e.buried=False
    e.brace=0
    e.anchor=(e.x,e.y)
    return e


def discover(g,key,elite=False):
    book=g.world.setdefault("seen",{})
    rank=2 if elite else 1
    if book.get(key,0)>=rank:return
    book[key]=rank
    g.log_dirty=True
    flush(g)
    if key not in SPEC:return
    name=SPEC[key].name
    g.banner(("ELITE SCAN  " if elite else "NEW SPECIES  ")+name,1.65)


def hit(g,e,dmg,pi):
    k=e.kind
    if pi in range(len(g.players)):discover(g,k,e.elite)
    if e.buried:return 0
    if k=="shell" and pi in range(len(g.players)):
        p=g.players[pi]
        dx,dy=p.x-e.x,p.y-e.y
        if dx*cos(e.face)+dy*sin(e.face)>.38*hypot(dx,dy):dmg*=.28
    if e.plates:
        e.plates-=1
        dmg*=.38
    if k=="rift" and e.blink<=0 and dmg<e.hp:
        e.blink=2.3
        a=e.face+g.bio_rng.choice((-1.57,1.57))
        g.zones.append(["flash",e.x,e.y,.32,.32,0,0])
        e.x,e.y=g.free_point(e.x+sin(a+1.57)*78,e.y+sin(a)*78,16)
        g.zones.append(["flash",e.x,e.y,.32,.32,0,0])
    if k=="flower":e.hidden=False
    return dmg


def death(g,e):
    k=e.kind
    if k in COMMON or k in SPEC:
        g.carcasses.append((e.x,e.y,g.t))
    if k not in SPEC:return
    g.fallen.append((k,e.x,e.y,g.t,e.face,e.elite))
    if k=="slime" and len(g.enemies)<150:
        for h in (-1,1):
            child=g.add_enemy("crawler",e.x+h*10,e.y,None,.4)
            child.spd*=1.15
            child.r=6
            child.juvenile=True
    if k=="cap":g.zones.append(["gas",e.x,e.y,3.,3.,0,0])
    if k=="beetle":g.zones.append(["hot",e.x,e.y,2.6,2.6,0,0])
    if k=="coilbug":g.zones.append(["flash",e.x,e.y,.42,.42,0,0])
    if e.elite:g.drop(e.x,e.y,force=True)


def radius(z):
    return {"gas":min(74,13+42*(z[4]-z[3])),"ice":22,"hot":21,"wind":39,"flash":25}[z[0]]


def tick(g,dt):
    if g.log_dirty and g.t>=g.log_due:flush(g)
    live=g.alive_players()
    g.fallen=[a for a in g.fallen if g.t-a[3]<.58]
    g.carcasses=[a for a in g.carcasses[-30:] if g.t-a[2]<8]
    for p in g.players:
        p.slide=max(0,p.slide-dt)
        p.emp=max(0,p.emp-dt)
        p.snared=max(0,p.snared-dt)
    for z in g.zones:
        z[3]-=dt
        z[1]+=dt*z[5]
        z[2]+=dt*z[6]
        k,x,y=z[:3]
        for p in live:
            if p.pod or p.hack or hypot(x-p.x,y-p.y)>radius(z):continue
            if k=="ice":p.slide=.32
            if k=="wind":
                p.vx+=z[5]*dt*18
                p.vy+=z[6]*dt*18
            if k in ("gas","hot") and z[4]-z[3]>.36:g.hurt_player(p,6,hazard=True)
    g.zones=[z for z in g.zones if z[3]>0]
    for a in g.wild:
        p,d=g.nearest(a.x,a.y)
        if not p or d>640:continue
        if d<170 and a.kind not in g.world.get("seen",{}):
            discover(g,a.kind)
            g.popup("SCAN  "+WILD[a.kind][0],a.x,a.y-43,(122,244,202))
        a.timer-=dt
        a.panic=max(0,a.panic-dt)
        speed=8
        if a.kind=="predator":
            if a.timer<=0:
                a.timer=.32
                a.prey=min((b for b in g.enemies if b.kind in COMMON and not b.dead and not getattr(b,"specimen",False)
                            and not getattr(b,"hatchling",False) and not b.boss_attack
                            and (not b.pack or b.pack.trig) and hypot(a.x-b.x,a.y-b.y)<230),
                           key=lambda b:hypot(a.x-b.x,a.y-b.y),default=None)
            b=getattr(a,"prey",None)
            if b and not b.dead and hypot(a.x-b.x,a.y-b.y)<270:
                a.angle=math.atan2(b.y-a.y,b.x-a.x)
                speed=139
                if hypot(a.x-b.x,a.y-b.y)<23 and not a.panic:
                    a.panic=1.15
                    g.dmg_enemy(b,18)
        else:
            scare=next(((x,y) for x,y,*_ in g.booms if hypot(a.x-x,a.y-y)<175),None)
            if scare is None:
                scare=next(((q.x,q.y) for q in live if hypot(q.x-a.x,q.y-a.y)<(290 if q.firing else 75)),None)
            if scare and a.panic<.95:
                a.panic=1.35
                a.angle=math.atan2(a.y-scare[1],a.x-scare[0])
        if a.kind!="predator" and a.panic:speed=118
        if speed==8:a.angle+=dt*.54*sin(a.seed+g.t*.8)
        x,y=a.x+speed*dt*cos(a.angle),a.y+speed*dt*sin(a.angle)
        if not (32<x<g.W-32 and 32<y<g.H-32) or g.in_rock(x,y,9):
            a.angle+=1.9
        else:a.x,a.y=x,y


def distance_to_line(p,a,b):
    x,y=b.x-a.x,b.y-a.y
    t=max(0,min(1,((p.x-a.x)*x+(p.y-a.y)*y)/max(1,x*x+y*y)))
    return hypot(p.x-a.x-t*x,p.y-a.y-t*y)


LEAP=("hopper","wing","worm","scorpion","fin","stalker","flower")
SUPPORT=("nurse","welder","coilbug")
def attack_radius(e):
    return {"drone":116,"leech":177,"vine":48,"hopper":56,"worm":42,"scorpion":46}.get(e.kind,37)


def strike(g,e,Bullet):
    k=e.kind
    u,v=e.cast
    a=math.atan2(v-e.y,u-e.x)
    if k in LEAP:
        e.x,e.y=g.free_point(u,v,14)
        e.buried=False
        e.dive=.34
        g.snd("bite",e.x,e.y,.65)
        for p in g.alive_players():
            if hypot(p.x-u,p.y-v)<attack_radius(e):g.hurt_player(p,13)
    elif k=="thorn":
        for offset in (-.26,0,.26):
            g.bullets.append(Bullet(e.x,e.y,204*cos(a+offset),204*sin(a+offset),8,2,True,col=SPEC[k].col,pi=-1,w="acid",r=4))
        g.snd("spit",e.x,e.y,.65)
    elif k=="coil":
        g.zones.append(["wind",e.x,e.y,2.6,2.6,128*cos(a),128*sin(a)])
    elif k in ("leech","vine","drone"):
        for p in g.alive_players():
            if p.hack or p.pod or hypot(p.x-u,p.y-v)>attack_radius(e):continue
            if k=="vine":p.snared=1.1
            elif k=="drone":
                p.emp=3
                g.popup("EMP",p.x,p.y-24)
            else:
                p.vx+=(e.x-p.x)*5
                p.vy+=(e.y-p.y)*5
    elif k in SUPPORT:
        b=e.ally
        if b and not b.dead and hypot(b.x-e.x,b.y-e.y)<260:
            if k=="coilbug":
                for p in g.alive_players():
                    if distance_to_line(p,e,b)<14:g.hurt_player(p,12)
                g.snd("sh_laser",e.x,e.y,.55)
            else:
                b.hp=min(b.mhp,b.hp+b.mhp*.24)
                g.popup("REPAIR" if k=="welder" else "HEAL",b.x,b.y-17,SPEC[k].col)
        if k=="nurse" and e.casts%2==0 and len(g.enemies)<110:
            larva=g.add_enemy("crawler",e.x,e.y,None,.52)
            larva.juvenile=True
            larva.r=7
    elif k in ("scrap","bone"):e.plates=min(3,e.plates+2)
    elif k=="mirror":e.blink=2.5
    elif k=="shell":e.brace=1.4
    elif k=="ghost":e.blink=1.3
    e.casts+=1
    e.cooldown=(3.8 if k in LEAP or k in SUPPORT else 3.)*(.79 if e.elite else 1.)
    e.cast=None


def update(g,e,p,d,dx,dy,dt,grid,Bullet,lured):
    k=e.kind
    for key in ("cooldown","trail","blink","brace","dive"):
        setattr(e,key,max(0,getattr(e,key)-dt))
    if e.windup:
        e.windup=max(0,e.windup-dt)
        if k in LEAP and not e.buried:
            # Move the actual hitbox along the same arc as the animated leap.
            q=1-e.windup/e.duration
            x,y=e.anchor
            e.x=x+(e.cast[0]-x)*q
            e.y=max(10,y+(e.cast[1]-y)*q-46*sin(q*math.pi))
        if not e.windup:strike(g,e,Bullet)
        return
    if e.dive or e.brace:return
    if k=="flower" and e.hidden:
        if d>112:return
        e.hidden=False
        e.cooldown=0
    if k=="stalker":e.hidden=d>68 and e.cooldown<2.6
    if k in ("beetle","mite") and e.trail<=0 and d<345:
        e.trail=.55
        g.zones.append(["hot" if k=="beetle" else "ice",e.x,e.y,2.1,2.1,0,0])
    if d<340 and not e.cooldown and not lured:
        ok=k not in ("mite","beetle","slime","cap","rift")
        if k in LEAP:ok=d<{"wing":250,"flower":122,"stalker":113,"fin":145}.get(k,207)
        if k in ("leech","drone","shell"):ok=d<(98 if k=="shell" else attack_radius(e)+13)
        if k in SUPPORT:
            e.ally=min((b for b in g.enemies if not b.dead and b!=e and
                        (b.kind in COMMON or k=="welder" and b.kind=="tower" or k=="coilbug" and b.kind==k)
                        and (k=="coilbug" or b.hp<b.mhp) and hypot(e.x-b.x,e.y-b.y)<214),
                       default=None,key=lambda b:hypot(b.x-e.x,b.y-e.y))
            ok=e.ally is not None or k=="nurse"
        if k=="bone":
            meal=next((a for a in g.carcasses if hypot(e.x-a[0],e.y-a[1])<142),None)
            ok=bool(meal) and e.plates<3
            if ok:g.carcasses.remove(meal)
        if k=="scrap":ok=e.plates<3 and any(hypot(e.x-x,e.y-y)<r+97 for x,y,r,_ in g.rock_list)
        if ok:
            e.hidden=False
            e.buried=k in ("worm","scorpion")
            e.cast=(e.x,e.y) if k in ("leech","drone") else (p.x,p.y)
            e.windup=e.duration=.92 if k in LEAP or k in ("vine","coilbug") else .65
            e.anchor=(e.x,e.y)
            e.attack_face=e.face
            return
        e.cooldown=.28
    speed=e.spd
    if k=="fin" and ecology.wading(g,e):speed*=1.75
    if k=="ghost" and e.blink:
        e.x+=dx*speed*1.6*dt
        e.y+=dy*speed*1.6*dt
        return
    if k=="wing" and d<210 and e.cooldown>.35:
        dx,dy=-dy,dx
    elif k in ("thorn","coil","nurse","welder","vine") and 60<d<170:
        dx,dy=dy*.45,-dx*.45
    elif d<e.r+13:
        speed=0
        if not lured:g.melee(e,p,dt,.85,94)
    g.move_enemy(e,dx,dy,speed,dt,grid)
