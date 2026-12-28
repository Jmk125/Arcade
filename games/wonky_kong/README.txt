WONKY KONG
==========
An original arcade-climber roguelike made with pygame.

Run:      python wonky_kong.py        (or double-click play.bat)
Install:  pip install pygame numpy    (numpy = sound; game runs silent without it)

HOW A RUN WORKS
  * Reach the glowing Power Core at the top of each level.
  * The Big Wonk follows you from level to level -- you can't beat him in
    normal rounds.  Every 3rd round is a BOSS ROUND: grab the core there to
    defeat him, then pick 1 of 3 upgrades for the rest of the run.
  * 40 levels play in a shuffled order, and every level is played once
    before any level repeats.  Everything gets harder each round.

THE LEVELS
  Girders, Factory, Tower, Rooftops, Ruins (crumbling floors), Foundry (fast
  conveyors + falling bombs), Ice Cave (slippery), Sky Bridge (sliding
  platforms), Jungle, Haunted, Spiral, Gauntlet (a bit of everything), Fast Lane (speedy gears + fast
  belts), Candy Land (funnel bowls), Deep Sea, Castle, Temple,
  Volcano (RISING LAVA - keep climbing!), Skylift (ride the moving elevators),
  Toy Room, Flood (rising water), Mine Shaft, Kitchen, Library, Pirate Ship.

FIVE MORE ORIGINAL-SIZE STAGES
  All five have a yellow Power Core and require no key.
  * Clockwork - belts reverse every four seconds. Watch for red arrows.
  * Big Top - press Jump on a turquoise spring to vault up one floor.
  * Mirror Lab - press Up in a portal to reach the matching color.
    Release Up before using another portal. Wait for the hammer to expire.
  * Honeycomb - honey slows walking and rolling gears. Jump over the syrup.
  * Radio Tower - touch a lit beacon to clear rolling and bouncing gears.
    Each beacon fires once per attempt. Bombs and sparks stay in play.

TWO PLAYERS
  Both players have to reach the Power Core to clear a level. The first one up
  waits there. A player who goes down loses a life and jumps back in from the
  bottom a moment later. If both are down at once, the level restarts.
  If one player runs out of lives, the other carries on alone, and after the
  next boss can pick REVIVE instead of an upgrade to bring them back (2 lives).

LARGE STAGES
  Ten larger maps are mixed into the same shuffle. Each fits on one screen
  with ten floors, smaller sprites, and 50% more time on the bonus clock.
  Find the gold key to turn the red Power Core yellow before you finish.
  The key moves on each retry. Either player can unlock it for the team.
  Your movement, jump and climb controls are the same.
  * Switchback - take the inner ladders or follow the long slopes.
  * Twin Spires - climb separate towers linked by a skybridge.
  * Roller Mill - race the opposing conveyor belts.
  * Glassworks - cross brittle floors before they fall apart.
  * Frostline - brake early on icy slopes.
  * Orbit Yard - time your crossing on sliding platforms.
  * Magma Run - stay ahead of the rising lava.
  * Dry Dock - ride four lifts or take the ladders.
  * Canopy - link the scattered treetop platforms.
  * Tidal Lock - outrun the flood on belts and fragile walkways.

CONTROLS
  Move / climb   Arrows or WASD   |  D-pad / left stick
  Jump           Space, Z, X, K   |  A / B / X / Y
  Pause menu     Esc, P, Tab or Enter   |  Start (or Back)
  Fullscreen     F11 or Alt+Enter
  Mute           M          CRT scanlines   F10
  (the game also pauses by itself if the window loses focus)

TIPS
  Grab hammers to smash gears (300) and sparks (500); hop over gears for 100.
  You can jump while holding a hammer (you still can't climb ladders).
  You start with 3 lives and earn an extra life every 9,000 points.
  The Wonk is harmless if you touch him from below his floor.
  Falling more than one platform is fatal.  Watch for the red warning line
  before a bomb drops.  Standing on a crumbling floor too long drops you!
  After every boss round you pick 1 of 3 upgrade cards.  There are 22 kinds, and
  the strong ones turn up less often.  Most are small steps with a high cap, so
  power builds gradually instead of snowballing.
    Everyday boosts (stack many times): Leap Boots (+8% air distance, same
      height), Turbo Shoes, Grip Gloves, Slow Clock, Score Boost, Rusty Gears
      (enemies slower), Belt Grip (conveyors push you less), Grippy Shoes (ice
      traction), Lucky Charm (a hit may miss you), Big Hammer, Hammer Stash,
      No Hammers.
    Rare: Bubble Shield (absorbs a hit at the start of every level, max 2) and
      Double Jump (each pick adds a hop).
    Stored charges you use up: Fall Guard (survive one fatal fall; hold 3),
      Side Warp (run off one screen edge and come out the other, once).
    Next-round items: Grace Period (3 s invincible at the start, stacks to 5 s),
      Bomb Break (no bombs), Hammer Start (begin holding a hammer).
    Instant: Extra Life, Point Stash (+1500 points), Banish Level (pick a level
      that never appears again this run; up to 5 times).
  Fall Guard and Side Warp counts show under the score while you hold them.

Scores and settings are saved to %APPDATA%\WonkyKong\wonky_kong_save.json


2 PLAYER CO-OP
--------------
  * Pick "2 PLAYER CO-OP" on the title screen.
  * Player 1: W A S D to move/climb, SPACE (or Z / X / F) to jump - or the first gamepad.
  * Player 2: ARROW KEYS to move/climb, RIGHT CTRL (or K / L / Right Shift) to jump - or the second gamepad.
  * BOTH players must reach the Power Core; the first one there waits for the other.
  * A player who dies loses a life and comes back at the bottom of the level a moment later.
    If both are down at once the level restarts. A player with no lives left is out; the other keeps going
    and can revive them when picking an upgrade after a boss.
  * Each player has their own lives, score and upgrades. After every boss you each pick your own
    upgrade (player 1 first, then player 2) from your own random choices.
  * Co-op has its own high score table (team score = both players added up, with both players' initials).
    On the High Scores screen press LEFT / RIGHT to flip between the 1 player and co-op tables.


PLAY STATS (hidden)
-------------------
Every run is logged automatically: total time from pressing start to game over
(menus, upgrade screens and pauses included), rounds, score, and every level
attempt with what killed you. Press F9 on the title screen to see it
(left/right changes page, any button exits).
The raw log is saved next to your high scores:
  %APPDATA%\WonkyKong\play_log.json   and   play_stats.txt (readable summary)

