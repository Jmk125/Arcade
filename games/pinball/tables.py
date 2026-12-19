"""The six tables. All coordinates are table units: 620 wide, 1100 tall, y down."""
import math

from physics import World

TW, TH = 620, 1100
LANE_X = 592.0                 # centre of the plunger lane
LANE_FLOOR = 1035.0
SPAWN = (LANE_X, LANE_FLOOR - 16)
DRAIN_Y = 1090.0
MIRROR = 584.0                 # x -> 584 - x mirrors the left half of the playfield onto the right


def mx(x):
    return MIRROR - x


class Table:
    """Static description of one table: geometry, scoring objects, lights and colours."""
    key = "?"
    name = "?"
    tagline = ""
    rules_text = []
    pal = {}
    missions = []
    kickback = False

    def __init__(self):
        self.barrier = []
        self.wells = []          # (x, y, radius, pull) gravity wells
        self.pads = []           # dict(x, y, r, speed) boost pads
        self.world = World()
        self.bumpers = []        # Post(kind="bumper")
        self.drops = []          # drop-target segments (tag = bank index)
        self.targets = []        # stand-up target segments
        self.rollovers = []      # dict(x, y, tag, light)
        self.spinners = []       # dict(a, b, tag)
        self.saucers = []        # dict(x, y, tag, out=(vx, vy), light)
        self.lights = []         # dict(x, y, key, color, r)
        self.deco = []           # decorative (kind, args...) drawn into the static art
        self.flippers = []
        self.build_shell()
        self.build()
        self.world.build()

    # ---- the part every table shares -------------------------------------
    def build_shell(self, slings=True):
        w = self.world
        # outer wall: top arc, left wall, right wall (plunger lane outside)
        w.add_arc(312, 312, 300, 180, 360, 40, e=0.35)
        w.add_seg((12, 312), (12, 1085), e=0.4)
        w.add_seg((612, 312), (612, 1085), e=0.2)
        # plunger lane
        w.add_seg((572, 330), (572, 1062), e=0.3)
        w.add_seg((572, LANE_FLOOR), (612, LANE_FLOOR), e=0.05)
        w.add_seg((572, 170), (572, 330), kind="gate", allow=(-1.0, 0.0), visible=False)
        # inlane / outlane / slingshots, left side then mirrored
        for side in (1, -1):
            X = (lambda x: x) if side == 1 else mx
            w.add_seg((X(62), 770), (X(62), 862), e=0.3, kind="rubber")                # outlane divider
            w.add_seg((X(62), 862), (X(160), 925), e=0.25)                              # inlane slope
            if slings:
                w.add_seg((X(100), 640), (X(100), 800), e=0.3)                          # sling back
                w.add_seg((X(100), 800), (X(165), 845), e=0.3)                          # sling bottom
                w.add_seg((X(100), 640), (X(165), 845), kind="sling", tag="L" if side == 1 else "R")
        # sensors for the inlanes and outlanes
        for tag, x, y in (("outL", 37, 900), ("outR", 547, 900), ("inL", 81, 830), ("inR", 503, 830)):
            self.rollovers.append(dict(x=x, y=y, tag=tag, light=None))
        for key, x, y, col in (("special", 37, 850, "c"), ("special", 547, 850, "c"), ("inL", 81, 745, "a"), ("inR", 503, 745, "a")):
            self.lights.append(dict(x=x, y=y, key=key, color=col, r=8))
        self.flip_l = w.add_flipper(172, 950, +1)
        self.flip_r = w.add_flipper(412, 950, -1)
        self.flippers = [self.flip_l, self.flip_r]

    def build(self):
        pass

    # helpers used by the individual tables
    def add_lane_set(self, centers, y=130, tops=(95, 160), prefix="lane"):
        w = self.world
        # dividers between neighbouring lanes
        for a, b in zip(centers, centers[1:]):
            x = (a + b) / 2
            w.add_seg((x, tops[0]), (x, tops[1]), e=0.4)
            w.add_post(x, tops[1], 4, e=0.5)
        for i, x in enumerate(centers):
            self.rollovers.append(dict(x=x, y=y, tag=i, light=f"{prefix}{i}"))
            self.lights.append(dict(x=x, y=y - 38, key=f"{prefix}{i}", color="a", r=9))

    def add_bumper(self, x, y, r=30, kick=875):
        p = self.world.add_post(x, y, r, kind="bumper", kick=kick)
        p.tag = len(self.bumpers)
        self.bumpers.append(p)
        return p

    def add_drop_bank(self, pts, tag=0):
        """pts: list of (a, b) segments."""
        out = []
        for a, b in pts:
            s = self.world.add_seg(a, b, e=0.3, kind="drop", tag=tag)
            self.drops.append(s)
            out.append(s)
        return out

    def add_target(self, a, b, tag):
        s = self.world.add_seg(a, b, e=0.35, kind="target", tag=tag)
        self.targets.append(s)
        return s

    def add_saucer(self, x, y, out, tag=0):
        self.saucers.append(dict(x=x, y=y, tag=tag, out=out, light=f"saucer{tag}"))
        self.lights.append(dict(x=x, y=y - 34, key=f"saucer{tag}", color="b", r=10))

    def add_spinner(self, a, b, tag=0):
        self.spinners.append(dict(a=a, b=b, tag=tag))


# ======================================================================================
class StarlightCadet(Table):
    key = "starlight"
    name = "STARLIGHT CADET"
    tagline = "Rocket across the galaxy"
    rules_text = [
        "WORMHOLE starts missions",
        "Break 3 shields, shoot the core",
        "5 bumper hits light LOCK",
        "Shoot WORMHOLE to lock a ball",
        "2 locks start 3-ball play",
        "2 missions light multiball",
        "Clear drops for SUPER JACKPOT",
        "5 missions unlock MOTHERSHIP",
    ]
    missions = [
        dict(name="UFO ATTACK", short="3 UFO HITS", desc="KNOCK DOWN 3 UFO TARGETS", event="drop", goal=3, time=40),
        dict(name="BUMPER BLAST", short="12 BUMPS", desc="HIT THE BUMPERS 12 TIMES", event="bumper", goal=12, time=35),
        dict(name="HYPERSPIN", short="20 SPINS", desc="SPIN THE SPINNER 20 TIMES", event="spin", goal=20, time=35),
        dict(name="SIDE SHOT", short="4 TARGETS", desc="HIT THE SIDE TARGETS 4 TIMES", event="target", goal=4, time=40),
        dict(name="LANE PATROL", short="2 LANE SETS", desc="COMPLETE THE TOP LANES TWICE", event="lanes", goal=2, time=45),
    ]
    pal = dict(bg1=(6, 6, 30), bg2=(26, 10, 56), wall=(90, 220, 255), accent=(255, 80, 200),
               accent2=(255, 230, 90), glow=(60, 120, 255), text=(210, 230, 255))

    def build(self):
        w = self.world
        self.add_lane_set([215, 292, 369])
        self.add_bumper(205, 410)
        self.add_bumper(379, 410)
        self.add_bumper(292, 500)
        self.add_spinner((258, 300), (326, 300))
        self.add_saucer(86, 470, out=(900, 80), tag=0)
        w.add_seg((12, 395), (62, 430), e=0.3)                 # little shelf above the saucer, steers balls in
        # drop target bank on the right
        self.add_drop_bank([((536, 400), (536, 436)), ((536, 440), (536, 476)), ((536, 480), (536, 516))])
        # stand-up targets on the left wall
        self.add_target((26, 560), (26, 596), 0)
        self.add_target((26, 610), (26, 646), 1)
        # posts either side of the flippers
        ring = [(292 + 40*math.cos(i*math.pi/4), 615 + 40*math.sin(i*math.pi/4))
                for i in range(9)]
        self.barrier = [w.add_seg(a,b,kind="reactor",visible=False,e=.8)
                        for a,b in zip(ring,ring[1:])]
        self.wells.append((292, 610, 120, 1300.0))
        for x, y in ((130, 560), (454, 560)):
            w.add_post(x, y, 12, e=0.6)
        self.lights.append(dict(x=292, y=720, key="extra", color="c", r=8))
        self.lights.append(dict(x=292, y=380, key="spin", color="b", r=8))


class HauntedHotel(Table):
    key = "haunted"
    name = "HAUNTED HOTEL"
    tagline = "Check in. Check out?"
    kickback = True
    rules_text = [
        "ELEVATOR starts missions",
        "Hit doors then enter for 20K",
        "2 ghost drops light LOCK",
        "Shoot ELEVATOR to lock a ball",
        "2 locks start 3-ball play",
        "2 missions light multiball",
        "Clear drops for SUPER JACKPOT",
        "5 missions unlock POLTERGEIST",
    ]
    missions = [
        dict(name="BUST GHOSTS", short="3 GHOSTS", desc="KNOCK DOWN THE 3 GHOSTS", event="drop", goal=3, time=40),
        dict(name="NIGHT BUMPS", short="15 BUMPS", desc="HIT THE BUMPERS 15 TIMES", event="bumper", goal=15, time=35),
        dict(name="SEANCE", short="15 SPINS", desc="SPIN THE SPINNER 15 TIMES", event="spin", goal=15, time=35),
        dict(name="SLAM DOORS", short="10 SLINGS", desc="HIT THE SLINGSHOTS 10 TIMES", event="sling", goal=10, time=40),
        dict(name="ROOM SERVICE", short="2 LANE SETS", desc="COMPLETE THE TOP LANES TWICE", event="lanes", goal=2, time=45),
    ]
    pal = dict(bg1=(18, 6, 26), bg2=(44, 14, 40), wall=(190, 120, 255), accent=(110, 255, 140),
               accent2=(255, 150, 40), glow=(160, 60, 220), text=(235, 220, 255))

    def build(self):
        w = self.world
        self.add_lane_set([215, 292, 369])
        self.add_bumper(292, 335, r=27)
        self.add_bumper(215, 425, r=27)
        self.add_bumper(369, 425, r=27)
        self.add_spinner((470, 245), (520, 275))
        self.add_saucer(292, 600, out=(0, -1700), tag=0)            # the elevator, below the bumpers
        self.barrier = [w.add_seg((241,644),(343,644),kind="door",visible=False,e=.65)]
        # guard posts around the elevator so it can't be shot too easily
        w.add_post(236, 590, 9, e=0.6)
        w.add_post(348, 590, 9, e=0.6)
        # "ghost" drop targets: three across the middle-upper area
        self.add_drop_bank([((200, 520), (240, 520)), ((272, 520), (312, 520)), ((344, 520), (384, 520))])
        # stand-ups at the sides
        self.add_target((26, 470), (26, 506), 0)
        self.add_target((558, 470), (558, 506), 1)
        for x, y in ((100, 560), (484, 560)):
            w.add_post(x, y, 12, e=0.6)
        self.lights.append(dict(x=292, y=730, key="extra", color="c", r=8))
        self.lights.append(dict(x=37, y=800, key="kick", color="b", r=8))


class TurboSpeedway(Table):
    key = "turbo"
    name = "TURBO SPEEDWAY"
    tagline = "Round and round we go"
    rules_text = [
        "PIT STOP starts missions",
        "Shoot center ramp for a lap",
        "3 boost pads light LOCK",
        "Shoot PIT STOP to lock a ball",
        "2 locks start 3-ball play",
        "2 missions light multiball",
        "Clear drops for SUPER JACKPOT",
        "5 missions unlock CHAMPIONSHIP",
    ]
    missions = [
        dict(name="WARM UP", short="2 LAPS", desc="DRIVE 2 LAPS AROUND THE INFIELD", event="lap", goal=2, time=45),
        dict(name="PIT CREW", short="3 TIRES", desc="KNOCK DOWN THE 3 TIRES", event="drop", goal=3, time=40),
        dict(name="CHICANE", short="12 BUMPS", desc="HIT THE BUMPERS 12 TIMES", event="bumper", goal=12, time=35),
        dict(name="BOOST RUN", short="4 BOOSTS", desc="HIT THE BOOST PADS 4 TIMES", event="pad", goal=4, time=35),
        dict(name="FULL THROTTLE", short="4 LAPS", desc="DRIVE 4 LAPS AROUND THE INFIELD", event="lap", goal=4, time=50),
    ]
    pal = dict(bg1=(12, 18, 12), bg2=(40, 20, 10), wall=(255, 220, 60), accent=(255, 70, 50),
               accent2=(90, 255, 120), glow=(255, 120, 30), text=(255, 240, 200))

    def build(self):
        w = self.world
        self.add_lane_set([215, 292, 369])
        # infield island (the "track" goes around it)
        island = [(292, 448), (356, 474), (392, 524), (392, 620), (352, 668), (232, 668), (192, 620), (192, 524), (228, 474)]
        w.add_poly(island, closed=True, e=0.45)
        self.island = island
        # lap sensors left and right of the island, plus the pit-stop saucer above it
        self.rollovers.append(dict(x=130, y=560, tag=10, light=None))
        self.rollovers.append(dict(x=454, y=560, tag=11, light=None))
        self.pads = [dict(x=130, y=560, r=26, speed=1640.0), dict(x=454, y=560, r=26, speed=1640.0)]
        self.add_bumper(180, 340, r=28)
        self.add_bumper(404, 340, r=28)
        self.add_bumper(292, 300, r=28)
        self.add_saucer(292, 400, out=(170, 800), tag=0)
        self.add_drop_bank([((60, 500), (60, 536)), ((60, 540), (60, 576)), ((60, 580), (60, 616))])
        self.add_target((524, 500), (524, 536), 0)
        self.add_target((524, 546), (524, 582), 1)
        self.add_spinner((120, 250), (170, 230))
        self.lights.append(dict(x=130, y=620, key="lapL", color="b", r=8))
        self.lights.append(dict(x=454, y=620, key="lapR", color="b", r=8))
        self.lights.append(dict(x=292, y=730, key="extra", color="c", r=8))
        # Turn both wall-hugging launches back toward the playfield.
        for edge, sign in ((12,1),(572,-1)):
            w.add_poly([(edge,332),(edge+10*sign,368),(edge+38*sign,399),
                        (edge+95*sign,423)], e=.22, kind="rubber")
        self.ramp = [(292,710),(292,560),(302,520),(330,488),(370,466),
                     (409,463),(440,483),(454,514),(454,552)]
        for x in (244,340):
            w.add_post(x,700,8,e=.55)


class GrandSlamStadium(Table):
    key = "stadium"
    name = "GRAND SLAM STADIUM"
    tagline = "Under the lights"
    pal = dict(bg1=(5,12,36), bg2=(5,46,40), wall=(122,218,255),
               accent=(255,93,86), accent2=(255,218,89), glow=(35,162,126),
               text=(221,249,255))
    rules_text = [
        "Time your flip to hit the pitch",
        "Left bank 1B   Right bank 2B",
        "Left ramp 3B   Center smash HR",
        "Load bases for Grand Slam Multi",
        "Each run scores 10K",
        "A scoring hit wins one inning",
        "Win 9 for World Championship",
        "Every championship hit jackpots",
    ]
    bases = [(452,610),(292,450),(132,610)]
    ramp = [(150,515),(150,398),(127,338),(99,283),(112,231),
            (162,206),(220,220),(261,273),(292,367),(292,575)]

    def build(self):
        self.add_lane_set([215,292,369])
        for side in (1,-1):
            def x(v):
                return v if side == 1 else mx(v)
            self.world.add_poly([(x(12),315),(x(34),363),(x(82),393)],kind="rubber")
            self.add_bumper(x(202),313,28)
            for y in (440,494,548):
                self.add_target((x(60),y),(x(72),y+43),1 if side==1 else 2)
        self.world.add_seg((248,265),(336,265),kind="gate",tag="homer",allow=(0,1),visible=False,e=.82)
        for x in (102,198):
            self.world.add_post(x,510,8)
        self.add_spinner((398,425),(477,395))


class DinosaurIsland(Table):
    key = "island"
    name = "DINOSAUR ISLAND"
    tagline = "Feed the beast"
    pal = dict(bg1=(6,18,30), bg2=(9,43,35), wall=(115,231,195),
               accent=(255,109,55), accent2=(255,224,92), glow=(38,156,95),
               text=(226,248,217))
    rules_text = [
        "Hit 2 runners before each feed",
        "Shoot up into the open jaws",
        "3 feeds start 3-ball Frenzy",
        "Drop all 3 electric fence panels",
        "Left cave saves   Right ramp 25K",
        "Ride the ramp around the volcano",
        "Finish all for EXTINCTION",
        "Feed again for rising jackpots",
    ]
    ramp = [(446,554),(458,470),(497,395),(512,317),(499,249),
            (463,209),(417,202),(381,223),(369,269),(382,305),
            (421,325),(450,359),(451,416)]
    def build(self):
        self.add_lane_set([212,282,352])
        self.add_bumper(128,295,29)
        self.add_bumper(218,238,26)
        self.add_bumper(305,282,26)
        for side in (1,-1):
            def x(a):
                return a if side==1 else mx(a)
            self.world.add_poly([(x(12),322),(x(36),373),(x(84),399)],kind="rubber")
            # Feed fast perimeter shots into the inlanes.
            self.world.add_poly([(x(12),635),(x(22),666),(x(54),698)],kind="rubber",e=.16)
            for a in (68,201):
                self.world.add_post(x(a),582,9)
        self.add_drop_bank([((380+i*45,582),(423+i*45,582)) for i in range(3)])
        self.cave_gate = self.world.add_seg((68,582),(201,553),e=.65,visible=False)
        self.add_spinner((82,440),(174,407))


class KrakenCove(Table):
    key = "kraken"
    name = "KRAKEN COVE"
    tagline = "Black sails at dusk"
    pal = dict(bg1=(13,12,44), bg2=(5,43,61), wall=(88,232,219),
               accent=(255,93,134), accent2=(255,206,91), glow=(54,122,202),
               text=(218,241,255))
    rules_text = [
        "8 arms  2 HP each, +1 per win",
        "Light ABC to fire the cannon",
        "Flip to rotate the lane lights",
        "Sink the Kraken in 30 seconds",
        "Head  6 HP, +2 per victory",
        "On a dive, 4 arms return",
        "Win 100K and Treasure Multiball",
        "Hit the chest for rising jackpots",
    ]
    # Anchors along the two sides of the cove.
    tips = [(x,y) for anchor,y in [(105,408),(214,474),(92,570),(198,646)]
            for x in (anchor,mx(anchor))]

    def build(self):
        self.add_lane_set([215,292,369])
        for x,y in [(161,272),(423,272),(292,315)]:
            self.add_bumper(x,y,28)
        for side in (1,-1):
            def x(v):
                return v if side==1 else mx(v)
            self.world.add_poly([(x(12),312),(x(30),352),(x(78),373)],kind="rubber")
            self.world.add_poly([(x(12),634),(x(22),666),(x(54),698)],kind="rubber",e=.16)
        self.add_spinner((251,209),(333,209))


TABLES = [StarlightCadet, HauntedHotel, TurboSpeedway, GrandSlamStadium, DinosaurIsland, KrakenCove]
