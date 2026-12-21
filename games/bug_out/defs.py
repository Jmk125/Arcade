"""BUG OUT! shared constants: tile ids, biomes (palettes + enemy pools), weapons, perks."""

TILE = 32
CW, CH = 960, 540
LEVEL_H = 22                      # rows; the bottom two rows are liquid under pits
LIQUID_ROW = LEVEL_H - 2
ARENA_W = 30                      # boss arena is exactly one screen wide
ARENA_ROW = 15                    # arena floor row

AIR, SOLID, ONEWAY, BRIDGE, CRUMBLE, SPIKE, LIQUID = range(7)
ONEWAYS = (ONEWAY, BRIDGE, CRUMBLE)       # stand-on-top tiles you can jump up through / drop through
STANDS = (SOLID, ONEWAY, BRIDGE, CRUMBLE)

# palette keys: sky (top,bottom), rock (base,light,dark), cap (top lip), plat (ledge colour), liq (a,b),
# glow (accent), far/near (parallax silhouettes), spike
BIOMES = {
    "rainforest": dict(name="BLACKRAIN FOREST", bg="rainforest", sky=((5,17,32),(39,107,108)),
        rock=((29,51,54),(47,78,73),(12,29,39)), cap=(97,223,126), plat=(106,143,95),
        liq=((40,142,149),(11,57,77)), glow=(130,255,186), far=(23,76,88), near=(9,39,49),
        spike=(240,226,142), bosses=["orchid","echo","spore","hollow","huntsman","stalker"],
        pool=dict(crawler=3,runner=2,flyer=5,hopper=4,spitter=4,nest=2,brute=1)),
    "isles": dict(name="STORMBREAK ISLES", bg="isles", sky=((47,37,100),(255,156,126)),
        rock=((73,54,100),(126,86,129),(39,34,72)), cap=(255,194,120), plat=(158,113,169),
        liq=((151,126,223),(77,69,168)), glow=(255,233,161), far=(167,97,147), near=(83,58,125),
        spike=(120,247,255), bosses=["moth","dread","assimilator","roc","skybreaker","architect"],
        pool=dict(flyer=5,runner=4,crawler=2,hopper=3,sniper=2,turret=2,brute=1)),
    "jungle": dict(name="STEAMING JUNGLE", bg="jungle", sky=((20, 60, 70), (70, 140, 100)), rock=((78, 62, 48), (112, 92, 66), (44, 34, 30)),
                   cap=(70, 190, 70), plat=(150, 110, 70), liq=((40, 120, 70), (20, 70, 50)), glow=(190, 255, 120), far=(30, 90, 80), near=(20, 70, 50),
                   spike=(200, 220, 160), bosses=["mandible", "spore", "orchid"],
                   pool=dict(crawler=5, runner=4, flyer=3, hopper=2, spitter=2, turret=1, sniper=1, brute=1, nest=1)),
    "cavern": dict(name="GLOW CAVERNS", bg="cave", sky=((14, 10, 34), (44, 24, 70)), rock=((70, 56, 90), (104, 84, 130), (36, 26, 52)),
                   cap=(150, 110, 220), plat=(120, 100, 160), liq=((60, 60, 160), (30, 30, 90)), glow=(120, 240, 255), far=(40, 28, 70), near=(28, 20, 50),
                   spike=(190, 170, 255), bosses=["worm", "tank", "echo"],
                   pool=dict(crawler=4, runner=2, flyer=4, hopper=4, spitter=3, turret=2, sniper=1, brute=1, nest=2)),
    "frozen": dict(name="FROSTBITE RIDGE", bg="ice", sky=((30, 60, 120), (160, 210, 240)), rock=((110, 150, 190), (190, 225, 250), (60, 90, 140)),
                   cap=(235, 250, 255), plat=(150, 200, 230), liq=((60, 120, 200), (30, 60, 140)), glow=(200, 245, 255), far=(120, 160, 210), near=(90, 130, 180),
                   spike=(220, 245, 255), bosses=["moth", "mandible", "cryo"],
                   pool=dict(crawler=3, runner=5, flyer=4, hopper=2, spitter=2, turret=2, sniper=3, brute=2, nest=1)),
    "magma": dict(name="MAGMA FORGE", bg="lava", sky=((40, 8, 10), (150, 50, 20)), rock=((80, 40, 36), (130, 70, 50), (40, 18, 18)),
                  cap=(255, 130, 40), plat=(110, 80, 70), liq=((255, 120, 30), (200, 40, 20)), glow=(255, 200, 80), far=(90, 30, 24), near=(60, 20, 18),
                  spike=(255, 190, 90), bosses=["colossus", "tank", "furnace", "dread"],
                  pool=dict(crawler=3, runner=3, flyer=4, hopper=5, spitter=4, turret=2, sniper=1, brute=3, nest=1)),
    "hive": dict(name="THE HIVE", bg="hive", sky=((50, 10, 40), (140, 40, 90)), rock=((130, 60, 80), (190, 100, 120), (70, 24, 48)),
                 cap=(255, 130, 170), plat=(180, 90, 120), liq=((150, 230, 60), (90, 160, 40)), glow=(255, 220, 120), far=(100, 30, 70), near=(80, 20, 54),
                 spike=(255, 230, 150), bosses=["spore", "tank", "empress", "mimic"],
                 pool=dict(crawler=6, runner=2, flyer=5, hopper=4, spitter=3, turret=1, sniper=1, brute=2, nest=4)),
    "wreck": dict(name="DERELICT STATION", bg="metal", sky=((6, 8, 24), (24, 30, 64)), rock=((70, 76, 96), (118, 126, 150), (34, 38, 54)),
                  cap=(255, 200, 60), plat=(90, 100, 130), liq=((40, 40, 70), (10, 10, 30)), glow=(90, 220, 255), far=(34, 40, 76), near=(26, 30, 56),
                  spike=(255, 120, 90), bosses=["wall", "tank", "assimilator", "mimic", "dread"],
                  pool=dict(crawler=2, runner=5, flyer=3, hopper=2, spitter=1, turret=5, sniper=4, brute=2, nest=1)),
    "ruins": dict(name="SUNKEN RUINS", bg="ruins", sky=((110, 60, 60), (250, 190, 110)), rock=((160, 130, 80), (210, 180, 120), (96, 70, 44)),
                  cap=(240, 210, 130), plat=(190, 150, 90), liq=((120, 80, 40), (70, 44, 24)), glow=(255, 240, 160), far=(170, 110, 90), near=(130, 84, 66),
                  spike=(240, 230, 200), bosses=["scorpion", "mandible", "scarab"],
                  pool=dict(crawler=4, runner=4, flyer=3, hopper=3, spitter=2, turret=2, sniper=2, brute=3, nest=1)),
    "abyss": dict(name="THE ABYSS", bg="deep", sky=((2, 14, 28), (6, 60, 80)), rock=((30, 76, 90), (60, 130, 140), (14, 40, 52)),
                  cap=(80, 240, 220), plat=(50, 110, 120), liq=((10, 90, 130), (4, 40, 80)), glow=(120, 255, 230), far=(10, 50, 70), near=(8, 36, 54),
                  spike=(150, 255, 240), bosses=["leviathan", "worm", "horror"],
                  pool=dict(crawler=3, runner=3, flyer=6, hopper=3, spitter=4, turret=2, sniper=2, brute=2, nest=2)),
    "core": dict(name="THE OVERMIND", bg="core", sky=((30, 0, 30), (110, 10, 60)), rock=((110, 40, 90), (180, 80, 140), (50, 14, 44)),
                 cap=(255, 90, 200), plat=(150, 60, 120), liq=((200, 30, 120), (110, 10, 70)), glow=(255, 180, 240), far=(70, 10, 56), near=(52, 8, 44),
                 spike=(255, 160, 220), bosses=["overmind"],
                 pool=dict(crawler=3, runner=3, flyer=5, hopper=3, spitter=3, turret=3, sniper=2, brute=3, nest=3)),
}
# Expedition worlds inherit the spawn weights of a related terrain type.
def _expedition_worlds():
    for key, source, name, sky, stone, edge, light, roster in (
        ("hollow","cavern","THE HOLLOW", (8,8,22),(46,45,56),(179,163,132),(255,212,103),["excavator","eater","sleeper"]),
        ("rogue","frozen","ROGUE PLANET",(4,6,26),(31,56,87),(127,217,247),(88,255,189),["cryo","moth","stalker"]),
        ("fracture","magma","SHATTERED WORLD",(42,10,43),(80,44,62),(254,125,65),(255,205,93),["colossus","architect","furnace"]),
        ("array","wreck","DYSON ARRAY",(97,28,31),(56,49,82),(247,192,95),(255,247,179),["wall","assimilator","dread"]),
        ("archive","core","THE STILL ARCHIVE",(7,5,22),(54,34,82),(116,242,207),(254,180,79),["curator"])):
        def tint(f):
            return tuple(int(v*f) for v in stone)
        BIOMES[key]=dict(BIOMES[source],name=name,bg=key,sky=(sky,stone),rock=(stone,tint(1.4),tint(.52)),
            cap=edge,plat=tint(1.65),glow=light,far=tint(.86),near=tint(.58),bosses=roster)

_expedition_worlds()
ROUTE_BIOMES = [k for k in BIOMES if k not in ("core","archive")]

# stage the enemy first appears; weights come from the biome pool
ENEMY_MIN_STAGE = dict(crawler=1, runner=1, flyer=1, hopper=1, spitter=1, turret=2, sniper=2, brute=3, nest=4)

WEAPONS = {
    "R": dict(name="RIFLE", col=(255, 240, 150), cap=(210, 210, 230)),
    "S": dict(name="SPREAD", col=(255, 120, 90), cap=(255, 90, 70)),
    "M": dict(name="MACHINE GUN", col=(255, 210, 80), cap=(255, 170, 40)),
    "L": dict(name="LASER", col=(120, 230, 255), cap=(70, 190, 255)),
    "F": dict(name="FLAME", col=(255, 150, 40), cap=(255, 120, 20)),
    "H": dict(name="HOMING", col=(190, 255, 120), cap=(120, 230, 90)),
    "B": dict(name="BOUNCE", col=(240, 130, 255), cap=(210, 90, 250)),
}
DROP_WEAPONS = "SMLFHB"
# best stage reached that unlocks each starting weapon
UNLOCKS = {"R": 0, "S": 3, "M": 4, "B": 5, "L": 6, "F": 8, "H": 10}

PERKS = {
    "dmg":     ("HOT LOADS", "+20% BULLET DAMAGE", 5),
    "rate":    ("TRIGGER HAPPY", "+15% FIRE RATE", 4),
    "plate":   ("EXTRA PLATING", "+1 ARMOR AND HEAL", 3),
    "life":    ("SPARE LIFE", "+1 TEAM LIFE", 9),
    "djump":   ("JUMP JETS", "DOUBLE JUMP", 1),
    "pierce":  ("PIERCERS", "BULLETS PASS THROUGH +1 BUG", 3),
    "ricochet": ("RICOCHET", "BULLETS BOUNCE OFF WALLS", 1),
    "scav":    ("SCAVENGER", "BUGS DROP MORE GOODIES", 3),
    "ward":    ("WARD FIELD", "SHIELD AT STAGE START, LONGER BARRIERS", 3),
    "splash":  ("BLAST CAPS", "BULLETS EXPLODE ON IMPACT", 3),
    "boots":   ("SPRINT BOOTS", "+12% RUN SPEED", 3),
    "memory":  ("WEAPON MEMORY", "KEEP YOUR GUN WHEN YOU DIE", 1),
    "barrel":  ("EXTRA BARREL", "+1 BULLET PER SHOT", 2),
    "medic":   ("FIELD MEDIC", "HEAL 1 ARMOR EVERY 30 KILLS", 2),
}

DIFFS = ["EASY", "NORMAL", "CLASSIC"]            # armour hits: 3 / 2 / 1
DIFF_ARMOR = [3, 2, 1]
DIFF_ENEMY = [0.8, 1.0, 1.25]

def clamp(v, a, b):
    return a if v < a else b if v > b else v
