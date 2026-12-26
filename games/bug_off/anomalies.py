"""Hidden deployment events. The profile tracks sightings separately from victories."""
import math
import random

# title, field guide behavior, counterplay, encounter instruction
DATA = {
"bridge": ("CHASM LEVIATHAN","Hooks its claws through the bridge and tears out sections of deck.","Shoot both claws. Leave red deck plates before they fall.","BREAK BOTH CLAWS / AVOID RED PLATES"),
"scientists": ("THE IMPOSTOR","Replaces a rescued scientist and mirrors a trooper's movement.","Look for the violet eyes and dodge copied fire.","QUARANTINE / STOP THE FALSE SCIENTIST"),
"bones": ("THE REAWAKENED","Rebuilds tissue around a fossil skeleton. Heals at each pulse.","Keep firing at the skull between regeneration cycles.","BREAK THE REGENERATING SKULL"),
"train": ("GHOST ENGINE","A parasitic locomotive carries a missing crew inside its carriages.","Open the crew locks before attacking the engine.","ACTION AT BOTH CREW LOCKS / DESTROY ENGINE"),
"blackout": ("NIGHT STALKER","Its skin deflects fire outside powered floodlights.","Lure it into a lit circle before firing.","LURE IT INTO LIGHT / SHOOT IN THE LIGHT"),
"eggs": ("ROYAL HATCHLING","Consumes its own brood to grow and repair its shell.","Shoot the approaching brood before it can feed.","DESTROY THE BROOD BEFORE IT FEEDS"),
"drill": ("DEEP LEGION","Underground soldiers advance behind linked energy shields.","Break the gold shield bearers first.","DEFEND THE DRILL / BREAK GOLD SHIELDS FIRST"),
"portal": ("RIFT WEAVER","Folds space between paired gates and fires through the breach.","Survive each shift. Aim for the hovering eye.","OTHER SIDE / WATCH THE SHIFTING GATES"),
"rover": ("SIEGE SWARM","A formation of armored raiders hunts ancient war machines.","Board the Colossus and use its heavy cannon.","ACTION AT THE COLOSSUS / REPEL THE SIEGE"),
"satellite": ("STAR CASTAWAY","A peaceful traveler whose distress call attracts local predators.","Cover the capsule until the mothership arrives.","FIRST CONTACT / PROTECT THE CASTAWAY"),
"specimen": ("THE MIMIC","Escapes containment with a copy of its captor's weapon and armor.","Change weapons to alter its firing pattern.","CONTAINMENT LOST / ELIMINATE THE MIMIC"),
"terra": ("GENESIS","Converts terraforming energy into expanding thorn colonies.","Shoot young growth before it spreads across the basin.","CUT THROUGH THE GROWTH / DESTROY THE BLOOM"),
"derelict": ("HULL LEECH","Infests abandoned spacecraft and guards the salvage lockers.","Navigate the bulkheads and open all three lockers.","ACTION AT THREE LOCKERS / CLEAR THE HOLD"),
"silent": ("THE HUSH","Consumes an entire local swarm before surfacing beneath investigators.","Watch the moving tremor rings and shoot when it surfaces.","SILENT PLANET / STRIKE WHEN IT SURFACES"),
"visitor": ("THE VISITOR","Observes expeditions from a distance before attempting contact.","Approach it on three different planets to hear its message.","SIGNAL RECEIVED"),
"doubles": ("ECHO SQUAD","Copies an entire extraction team down to its equipment.","Dodge mirrored volleys and focus on one echo at a time.","DOPPELGANGER SQUAD / DESTROY THE ECHOES"),
"eclipse": ("UMBRA MOTH","A nocturnal predator that emerges only in a total eclipse.","Track glowing wing spots and clear the flock.","ECLIPSE / SURVIVE THE NIGHT FLOCK")}
RARE = ("derelict","silent","visitor","doubles","eclipse")
FRIENDS = ("visitor","satellite")
MISSIONS = tuple(k for k in DATA if k not in RARE)


SAVE_KEYS = {prefix+name for name in DATA for prefix in ("seen.","kills.","runs.","wins.")}


def load(raw):
    if not isinstance(raw,dict):return {}
    return {k:v for k,v in raw.items() if type(v) is int and v>=0
            and k in SAVE_KEYS}


def scan(g,k):
    key = "seen."+k
    if not g.discoveries.get(key):
        g.discoveries[key] = 1
        g.save_world()


class Director:
    def __init__(self,g):
        self.g = g
        self.rng = random.Random(g.seed ^ 0xAC1D57)
        self.key = None
        self.target = None
        self.waiting = False
        self.site = None
        self.stash = None
        self.age = 0
        self.retry = 0
        self.roll = self.rng.random()
        roll = self.rng.random()
        if roll<.05:
            k = RARE[int(roll*100)]
            if k=="silent" and g.hive:return
            self.key = k
            return
        # Continue the Visitor's message even if the original run ended.
        if 0<g.discoveries.get("runs.visitor",0)<3 and roll<.30:
            self.key = "visitor"
            return
        jobs = [o for o in g.objs if o.kind in MISSIONS]
        self.rng.shuffle(jobs)
        for o in jobs:
            k = o.kind
            runs = g.discoveries.get("runs."+k,0)
            if (k in ("bones","portal","train","terra") and runs>=3 or
                self.rng.random()<.08 or k in ("rover","drill","eggs") and self.roll<.26):
                self.target,self.key = o,k
                if k=="eggs":
                    o.parts[1].r=round(o.parts[1].r*1.7)
                break

    def force(self):
        """Debug menu: the first job that has a secret boss gets it."""
        for o in self.g.objs:
            if o.kind in MISSIONS:
                self.target,self.key,self.roll = o,o.kind,1.0
                if o.kind=="eggs":
                    o.parts[1].r=round(o.parts[1].r*1.7)
                return

    def finish(self,o):
        if o.kind not in MISSIONS:return False
        g = self.g
        k = "runs."+o.kind
        if not getattr(o,"counted_secret",False):
            o.counted_secret = True
            g.discoveries[k] = g.discoveries.get(k,0)+1
            g.save_world()
        if self.target is not o:return False
        if o.kind in ("rover","drill","eggs") and self.roll<.26:
            if (o.kind=="eggs" and o.phase=="hatched" or
                o.kind!="eggs" and o.hp<80):
                self.key = self.target = None
                return False
        self.waiting = True
        o.active = False
        self.site = g.ex if o.kind=="scientists" else (o.x,o.y)
        if o.kind in ("terra","blackout"):self.site = o.sites[-1]
        if o.kind=="bridge":g.banner("CROSS THE BRIDGE",2)
        return True

    def start(self):
        from secret_battle import Battle
        self.g.dive = Battle(self)

    def field(self,dt):
        g,k = self.g,self.key
        if not k:return
        humans = [p for p in g.alive_players() if not p.cpu]
        if not humans or g.ex_state not in ("locked","ready") or any(p.hack or p.respawn for p in g.players):return
        self.age += dt
        if self.retry>0:
            self.retry-=dt
            return
        p = humans[0]
        def close(pt,r):
            return any(math.dist((q.x,q.y),pt)<r for q in humans)
        if self.waiting:
            if close(self.site,48 if k=="bridge" else 310):self.start()
        elif k=="silent" and g.objs:
            if self.stash is None:self.stash,g.enemies = g.enemies,[]
            if self.age>45 or g.ex_state=="ready" or any(close(pt,300) for o in g.objs for pt in o.points()):
                g.enemies.extend(self.stash)
                self.stash = None
                self.start()
        elif k=="visitor" and self.age>6:
            if not self.site:
                self.site = g.free_point(p.x+(140 if p.x<g.W/2 else -140),p.y-76,22)
                scan(g,k)
            elif close(self.site,68):
                count = min(3,g.discoveries.get("runs.visitor",0)+1)
                g.discoveries["runs.visitor"] = count
                if count==3:
                    g.banner("WE REMEMBER YOU  /  TAKE THIS",4)
                    g.salvage.pods.append((*self.site,"warp"))
                else:g.banner("UNKNOWN SIGNAL  /  CONTACT LOST",2)
                g.save_world()
                self.key = None
        elif k=="derelict" and self.age>10:
            if not self.site:
                self.site = g.free_point(p.x,p.y-150,42)
                g.banner("IMPACT  /  BOARD THE WRECK",3)
                g.sfx("boom",1)
            elif self.age>11.5 and close(self.site,54):self.start()
        elif k=="doubles" and g.ex_state=="ready":self.start()
        elif k=="eclipse" and self.age>22:self.start()

    def resolve(self,won):
        g,k = self.g,self.key
        g.dive = None
        for p in g.alive_players():
            p.inv = max(p.inv,2)
            p.release_action = True
        if not won and self.target:
            self.retry=3.5
            g.banner("REGROUP AT THE OBJECTIVE",3)
            return
        o = self.target
        self.key = self.target = self.site = None
        self.waiting = False
        if won:
            key = "wins."+k
            g.discoveries[key] = g.discoveries.get(key,0)+1
            g.discoveries["runs."+k] = 0
            g.add_score(4500,mult=False)
            if k in ("derelict","satellite","train"):
                p = next(p for p in g.alive_players() if not p.cpu)
                g.salvage.pods.append((p.x,p.y,"life" if k=="derelict" else "warp"))
            g.save_world()
            if o:
                o.done = True
                g.objective_done(o)
            else:g.banner("ANOMALY CLEARED  /  +4500",2)
