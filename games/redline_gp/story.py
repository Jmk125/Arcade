"""Redline GP's story: who says what, which race comes next, and what you win back.  Nothing here draws.

Progress is {"chapter": n, "stage": "heat" or "duel", "losses": n}.  Chapter 0 is the prologue, 1 to 8 are the
rivals in turn, and CHAMPION means Kane has been beaten.  Every chapter is a heat against a field (finish
near the front to earn your shot) and then a duel with that chapter's rival.
"""
from rules import STOCK, Race, Track

CHAMPION = 9
WORN = {"top": 80.0, "accel": 25.0, "brakes": 45.0, "turn": 13.5, "drift": 1.12}
FACTORY = {"top": 92.0, "accel": 33.0, "brakes": 60.0, "turn": 15.5, "drift": 0.94}

# what each duel wins back, and what it does for the car
PARTS = (
    ("TYRES", "better grip in bends", {"turn": 0.8, "drift": -0.03}),
    ("GEARBOX", "quicker off the line", {"accel": 3.0}),
    ("BRAKES", "stop later", {"brakes": 6.0}),
    ("FRONT WING", "turns in harder", {"turn": 0.5, "drift": -0.04}),
    ("FLOOR", "holds the road", {"drift": -0.05}),
    ("TURBO", "more top speed", {"top": 3.0}),
    ("ENGINE", "the real power", {"top": 4.0, "accel": 3.0, "brakes": 6.0}),
    ("YOUR CAR", "all of it, back home", {}),
)

# name, code, body, stripe, styles, how skilled, speed against yours in the duel, track, laps, rain
RIVALS = (
    ("D. HOLLIS", "HOL", (240, 110, 170), (250, 250, 250), ("weave",), 0.66, -2.5, "harbour", 2, None),
    ("L. PEREIRA", "PER", (20, 170, 190), (250, 120, 160), ("launch",), 0.72, -2.0, "dust", 2, None),
    ("T. BRANDT", "BRA", (250, 215, 40), (30, 30, 40), ("ram",), 0.76, -1.5, "pines", 2, None),
    ("C. ARNAUD", "ARN", (120, 60, 180), (250, 200, 60), ("block",), 0.80, -1.5, "harbour", 2, None),
    ("H. VOSS", "VOS", (150, 155, 170), (30, 200, 190), ("rain",), 0.86, -2.2, "pines", 2, 0),
    ("P. MORETTI", "MOR", (200, 30, 40), (250, 250, 250), ("hunt",), 0.86, -1.0, "dust", 2, None),
    ("R. SATO", "SAT", (235, 235, 240), (220, 40, 40), ("clean",), 0.97, -1.4, "neon", 3, None),
    ("V. KANE", "KAN", (28, 28, 34), (230, 40, 50), ("block", "ram", "hunt"), 0.95, -2.4, "neon", 4, 2),
)

# the rest of each heat's field
EXTRAS = (
    ("M. DUARTE", "DUA", (250, 140, 30), (40, 40, 50)), ("E. LINDQVIST", "LIN", (40, 110, 220), (250, 250, 250)),
    ("J. OKAFOR", "OKA", (40, 160, 80), (250, 220, 60)), ("I. KOWALSKI", "KOW", (240, 240, 120), (60, 60, 180)),
    ("F. ABARA", "ABA", (90, 60, 40), (250, 180, 90)), ("N. PETROVA", "PET", (60, 200, 140), (250, 250, 250)),
)

PROLOGUE = (
    ("GUS", "Title decider, last lap. You're out in front, kid. Just bring her home."),
    ("KANE", "Enjoy the view while you have it."),
    ("GUS", "Ignore Kane. Drive your race!"),
)
AFTER_CRASH = (
    ("GUS", "Somebody cut the oil line. I checked that car myself this morning..."),
    ("KANE", "Terrible luck. And I hear your little garage can't pay its bills."),
    ("KANE", "I bought the debt. The garage is mine now. So is your car."),
    ("YOU", "You did this."),
    ("KANE", "Prove it. Better yet, beat my drivers. All of them. Then maybe I'll race you for it."),
    ("GUS", "I've still got the old spare chassis in the barn. It's slow. But it rolls."),
)
INTRO = (
    (("HOLLIS", "Is that a car or a lawnmower? Show me top three, sweetie, then we'll talk."),
     ("GUS", "Hollis can't hold a straight line. Wait for the wobble, then go.")),
    (("PEREIRA", "You'll be looking at my gearbox from the lights to the flag."),
     ("GUS", "Lightning starts. Don't panic, you've got two laps to reel Pereira in.")),
    (("BRANDT", "I don't go round people. I go through them."),
     ("GUS", "Don't get alongside Brandt for long. Get past quick or stay back.")),
    (("ARNAUD", "Passing me is a privilege. You haven't earned it."),
     ("GUS", "Arnaud covers your line. Fake one way, then dive the other.")),
    (("VOSS", "Forecast says rain. I love rain."),
     ("GUS", "Wet road. Brake early and be gentle, or you'll be mowing the grass.")),
    (("MORETTI", "Lead if you like. I'll sit in your slipstream and pick my moment."),
     ("GUS", "Don't let Moretti tuck in behind you. Move around.")),
    (("SATO", "I have driven this lap four thousand times. I do not make mistakes."),
     ("GUS", "Sato is the real deal. You'll need your best lines and every braking point.")),
    (("KANE", "All that work to get back where you started. Come and lose again."),
     ("GUS", "Four laps, and there's weather coming. Kane blocks, rams and drafts. Finish it.")),
)
EARNED = (
    "Fine. You're not as slow as you look. One on one.",
    "Okay, you can drive. Let's see your start against mine.",
    "You want a turn? Just you and me. Bring a helmet.",
    "Very well. A private lesson.",
    "Still here? Then let's get wet.",
    "Head to head? My favourite kind.",
    "You have earned my attention. That is all you have earned.",
    "You scraped through my qualifier. Now it's just us.",
)
BEATEN = (
    "Ugh. Take your stupid tyres. Kane said you'd never get this far.",
    "Caught me fair. The gearbox is in my truck. Sorry it came to this.",
    "You didn't flinch. Respect. Brakes are yours.",
    "Hm. Perhaps you have earned it after all. Your front wing.",
    "In MY weather. Here's the floor. Watch out for Moretti.",
    "You shook me off! Turbo's yours. Sato has the engine.",
    "A clean defeat. Kane ordered the oil line cut. I should have spoken sooner.",
    "No. NO. That car is MINE!",
)
ENDING = (
    ("SATO", "The stewards heard what I had to say. Kane's title is gone."),
    ("KANE", "This isn't over."),
    ("GUS", "Looks over to me. Look at her, kid. Every last bolt, back home."),
    ("YOU", "Let's go win it properly next season."),
    ("GUS", "Champions. I'll put the kettle on."),
)
TAUNT = (
    "Too slow. Try again when you've grown a right foot.", "Was that it?", "Stay down.",
    "Lesson over. Come back prepared.", "Told you I love rain.", "Thanks for the tow.",
    "As I said. No mistakes.", "Some people never learn.",
)


def fresh():
    return {"chapter": 0, "stage": "heat", "losses": 0}


def car_for(chapter):
    """Your car at the start of a chapter, with every part won back so far."""
    if chapter == 0:
        return dict(FACTORY)
    if chapter >= CHAMPION:
        return dict(FACTORY)
    car = dict(WORN)
    for _, _, changes in PARTS[:chapter - 1]:
        for key, value in changes.items():
            car[key] += value
    return car


def rival(chapter):
    return RIVALS[min(8, max(1, chapter)) - 1]


def surname(chapter):
    return rival(chapter)[0].split()[-1]


def race_for(progress, players, seed=None):
    chapter, stage = progress["chapter"], progress["stage"]
    if chapter == 0:
        field = [("V. KANE", "KAN", (28, 28, 34), (230, 40, 50), 86.0, 0.95)]
        field += [e + (84.0 - k, 0.8) for k, e in enumerate(EXTRAS[:4])]
        track = Track("harbour")
        race = Race(seed, track, players, field, laps=1, car=car_for(0), grid="front",
                    sabotage=track.length * 0.62)
        race.lap_offset = 2                      # it reads as the last lap of three
        return race
    name, code, body, stripe, styles, skill, edge, track, laps, rain = rival(chapter)
    car = car_for(chapter)
    ease = 0.8 * min(3, progress.get("losses", 0))              # lose a few times and they back off a little
    boss_top = car["top"] + edge - ease
    if stage == "duel":
        field = [(name, code, body, stripe, boss_top, skill, styles)]
        return Race(seed, Track(track), players, field, laps=laps, car=car, grid="front", rain=rain)
    field = [(name, code, body, stripe, boss_top - 0.5, skill, styles)]
    field += [e + (car["top"] - 3.0 - 1.1 * k - ease, 0.74 - 0.02 * k) for k, e in enumerate(EXTRAS[:6])]
    return Race(seed, Track(track), players, field, laps=2, car=car, grid="back", rain=rain)


def target(progress):
    """The finishing place you need."""
    return 1 if progress["stage"] == "duel" else 3


def passed(progress, race):
    if progress["chapter"] == 0:
        return True
    return any(c.finished is not None and race.place(c) <= target(progress) for c in race.players)


def recovered(chapter):
    part, what, _ = PARTS[chapter-1]
    return "GUS", "That's our %s back: %s." % (part.lower(), what)


def advance(progress, won):
    """Where the story goes after a race: (new progress, lines of dialogue to show)."""
    chapter, stage = progress["chapter"], progress["stage"]
    if chapter == 0:
        return {"chapter": 1, "stage": "heat", "losses": 0}, list(AFTER_CRASH) + list(INTRO[0])
    who = surname(chapter)
    if not won:
        return dict(progress, losses=progress.get("losses", 0) + 1), [(who, TAUNT[chapter - 1])]
    if stage == "heat":
        return dict(progress, stage="duel", losses=0), [(who, EARNED[chapter - 1])]
    lines = [(who, BEATEN[chapter - 1])]
    if chapter == 8:
        return {"chapter": CHAMPION, "stage": "heat", "losses": 0}, lines + list(ENDING)
    lines.append(recovered(chapter))
    return {"chapter": chapter + 1, "stage": "heat", "losses": 0}, lines + list(INTRO[chapter])


def opening(progress):
    """What is said before the race you are about to start, when picking the story up."""
    chapter = progress["chapter"]
    if chapter == 0:
        return list(PROLOGUE)
    if progress["stage"] == "duel":
        return [(surname(chapter), EARNED[chapter - 1])]
    return list(INTRO[chapter - 1])


def title_of(progress):
    chapter = progress["chapter"]
    if chapter == 0:
        return "PROLOGUE", "THE TITLE DECIDER"
    if progress["stage"] == "duel":
        return "CHAPTER %d  -  DUEL" % chapter, "BEAT %s" % rival(chapter)[0]
    return "CHAPTER %d  -  HEAT" % chapter, "FINISH IN THE TOP THREE"


def valid(progress):
    try:
        return 0 <= int(progress["chapter"]) <= CHAMPION and progress["stage"] in ("heat", "duel")
    except Exception:
        return False


assert set(WORN) == set(STOCK) == set(FACTORY)
