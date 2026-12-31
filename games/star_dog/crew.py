"""The pack: names, colours and everything they say on the radio.

This is the file to edit for new wingmen and new jokes.  Keep a line under about 70 characters.
"""

LEADER = "lucy"
WINGMEN = ("baxter", "penguin", "ollie")

CREW = {
    "lucy": {"name": "LUCY", "colour": (232, 208, 156), "ship": (240, 240, 232), "trim": (214, 48, 60)},
    "baxter": {"name": "BAXTER", "colour": (186, 150, 112), "ship": (108, 114, 134), "trim": (220, 176, 120)},
    "penguin": {"name": "PENGUIN", "colour": (130, 214, 130), "ship": (50, 166, 197), "trim": (255, 164, 52)},
    "ollie": {"name": "OLLIE", "colour": (190, 150, 240), "ship": (150, 112, 204), "trim": (240, 220, 250)},
    "bogey": {"name":"BOGEY","colour":(108,231,255),"ship":(31,34,48),"trim":(157,173,190)},
    "whiskers": {"name":"WHISKERS","colour":(255,175,73),"ship":(59,28,92),"trim":(255,189,48)},
}

def pack(pilots):
    # A guest replaces a wingman, never Lucy.
    return list(dict.fromkeys([LEADER,*pilots,*WINGMEN]))[:4]

# said when a mission starts, in order
BRIEFING = [
    ("lucy", "Just five more minutes... Zzz..."),
    ("lucy", "The Squirrel Armada took every tennis ball in the galaxy."),
    ("baxter", "EVERY ball? Even the slobbery one under the couch?"),
    ("lucy", "Especially that one. Star Dogs, we fly!"),
    ("penguin", "Stuffing intact. Flippers on the controls."),
    ("ollie", "Ollie here. Last one home gets the bath!"),
]

LINES = {
    "start": [("lucy", "Stay close, pack. Sniff out anything with a bushy tail.")],
    "rings": [("baxter", "Pink collars patch up your ship. Fetch them!")],
    "trees": [("baxter", "Giant trees! No stopping to mark them, Lucy.")],
    "poop": [("baxter", "LUCY! Drop it! ...Wait, did that upgrade your lasers?"),
             ("lucy", "Nobody can yell at me in my own dream!")],
    "bone": [("lucy", "Mmm. Bone. Ship feels better already.")],
    "bomb": [("lucy", "WOOF!"), ("lucy", "BARK BOMB!")],
    "hit": [("baxter", "Lucy, you're taking hits! Barrel roll!")],
    "low": [("baxter", "Your ship is in bad shape. Find a bone!")],
    "praise": [("baxter", "Good girl!"), ("penguin", "You knocked the stuffing out of them!"), ("ollie", "Save a few for me!")],
    "boss": [("lucy", "That is the biggest squirrel I have ever seen."),
             ("baxter", "It's a robot! Shoot the glowing paws first!")],
    "boss_head": [("baxter", "Paws are down! Now get it right in the face!")],
    "win": [("lucy", "Who's a good pack? WE are.")],
    "down": [("lucy", "Ruff... shaking it off. Back in the air!")],
}

# a wingman with a squirrel on their tail: the call for help, thanks, and what they say if nobody comes
HELP = {
    "lucy": ("Help! One is right behind me!", "Good save!", "I need a nap."),
    "baxter": ("Pack! There's one on my tail and I can't reach it!", "Thanks! I owe you a chew toy.",
               "I'm hit! Heading home for a nap..."),
    "penguin": ("Help! They are pulling my seams!", "Still in one piece. Thanks!", "I need a needle and thread..."),
    "ollie": ("Get this squirrel off my tail!", "Thanks, pack!", "Heading home. Keep flying!"),
}
