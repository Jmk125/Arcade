'''Town encounters. No rendering or highway dependencies.'''
import math

SETS = (
    ("mower", "sprinkler", "skateboard"),
    ("beachball", "crab", "sand"),
    ("van", "steam", "barricade"),
    ("pumpkin", "hay", "apples"),
    ("ice", "snowball", "snowman"),
)
SIZE = {
    "mower": (12,10), "sprinkler": (13,10), "skateboard": (12,7),
    "beachball": (10,10), "crab": (10,8), "sand": (18,14),
    "van": (18,30), "parcel": (9,9), "steam": (11,11), "barricade": (15,8),
    "pumpkin": (11,10), "hay": (14,11), "apples": (15,11),
    "ice": (19,16), "snowball": (10,10), "snowman": (10,10),
}
CROSS = {"mower":42, "skateboard":74, "beachball":65, "pumpkin":57, "snowball":71}
SURFACE = ("sand", "ice", "apples")
BREAKABLE = ("beachball", "pumpkin", "snowball", "snowman", "parcel", "skateboard")
LOW = tuple(k for k in SIZE if k not in ("van","snowman"))
DELAY = .55


def populate(route, thing):
    # Replace one obstacle per pair or trio, preserving route density and spacing.
    rng = route.rng
    kinds = SETS[(route.town-1)%len(SETS)]
    deck = []
    previous = None
    i = 1
    while i < len(route.things):
        if not deck:
            deck = list(kinds)
            rng.shuffle(deck)
            if deck[-1] == previous:
                deck.reverse()
        k = deck.pop()
        side = rng.choice((-1,1))
        u = side*rng.randint(8,53)
        if k in CROSS:
            u = side*84
        elif k == "van":
            u = side*54
        elif k == "sprinkler":
            u = side*65
        th = thing(k,u,route.things[i].v,rng.randrange(4))
        route.things[i] = th
        previous = k
        i += rng.choice((2,2,3))


def advance(route, th, dt, thing):
    k = th.kind
    th.age += dt
    if k in CROSS or k == "van":
        # Start once for the leading rider, with a visible warning before motion.
        if th.trigger is None:
            gap = th.v-route.cam-max((r.lead for r in route.riders if r.down<=0),default=0)
            if gap <= 138:
                th.trigger = th.age
        elif th.age-th.trigger >= DELAY:
            if k == "van":
                if not th.unloaded:
                    box = thing("parcel", th.u-th.side*17, th.v-22)
                    box.vu = -th.side*49
                    route.things.append(box)
                    th.unloaded = True
            else:
                th.vu = -th.side*CROSS[k]
                th.u += th.vu*dt
                th.gone = abs(th.u)>91
    elif k == "parcel":
        th.u += th.vu*dt
        th.vu *= max(0,1-dt*.88)
    elif k == "crab":
        if th.scared:
            th.u += th.side*115*dt
            th.gone = abs(th.u)>90
        else:
            th.u = th.origin + 22*math.sin(th.age*3)
    elif k == "sprinkler":
        th.u = th.side*(55+21*math.cos(th.age*3))
    elif k == "steam":
        th.phase = (th.age+th.colour*.5)%2.6


def contact(route, r, th):
    k = th.kind
    if k in SURFACE or k == "sprinkler":
        if r.effect_time<=0:
            route.emit("thud",r.u,th.v,{"ice":"SLIDE!", "sand":"SAND!", "apples":"SKID!", "sprinkler":"SPLASH!"}[k])
            r.drift = -th.side if k=="sprinkler" else (r.lean or -th.side)*.55
        r.effect = k
        r.effect_time = {"ice":.46,"sand":.28,"apples":.25,"sprinkler":.19}[k]
    elif k=="steam" and th.phase<1.65:
        return
    elif not th.scared:
        route.crash(r)
        if k in BREAKABLE:
            th.gone = True


def steer(r,x,dt):
    if r.effect_time<=0:
        return x
    r.effect_time = max(0,r.effect_time-dt)
    if r.effect=="sand":
        return x*.48
    if r.effect=="sprinkler":
        return x*.7+r.drift*.62
    r.drift += (x-r.drift)*min(1,dt*3)
    return r.drift
