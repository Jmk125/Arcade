BUG OUT!  -  2-player co-op roguelike run-and-gun (pygame)

PLAY
  Run right, shoot everything, beat the boss at the end of each stage. Pick an upgrade and your next
  destination after every boss. 12 stages per run, then "GO DEEPER" loops with harder bugs.
  Shared team lives, per-player armor (EASY 3 / NORMAL 2 / CLASSIC 1 hit). Pits are always instant death.
  Player 2 can drop in at any time by pressing FIRE.

HANGAR
  Each player moves to a suit and presses Fire or Jump to confirm. Aim Lock unsets
  ready or returns to the title. Both players can choose the same suit. All six
  suits have equal stats. A mid-run P2 join uses the last P2 choice (default Wraith).

BOSS CUES
  The boss bar shows the current attack or target. Cyan 2X DAMAGE means a short
  counterattack window. Dodge marked strike lanes and move off dashed aim lines.
  During the Overmind sweep, cross the beam between its green markers.

BOSS FIELD GUIDE
  20 bosses have individual entrances and defeat animations. New encounters
  join the same environment rotation on Run and Gauntlet stages.
  Orchid Queen      Cut four flowers, then shoot the heart before the ledges go.
  Echo Reaper       Shoot a crystal over the bat to restore light and stun it.
  Cryotitan         Break the ice plates. Jump its breath and watch your footing.
  Furnace Serpent   Lure its bite to a blue tank. Shoot gold vents for extra damage.
  Brood Empress     Cut healing tubes and destroy eggs before they hatch.
  Assimilator       It copies your guns. Severed arms keep shooting briefly.
  Scarab Guardian   Hit both gold switches and fire into the open eye.
  Abyssal Horror    Destroy five suckers. Go prone to resist the pull.
  The Mimic         Lead your delayed mirror image into a green pool.
  Dreadnought       Keep moving right. Destroy five mounts, then climb the wreck
                    and shoot the reactor from the raised deck.
  Trapped in a bloom or ice block? Tap Fire five times. A teammate can shoot
  the ice to break you free.

CONTROLS (gamepad is the default; everything can be remapped under CONTROLS)
  Stick / D-pad  move + aim (8 directions)      A  jump (hold for a higher jump)
  X or B         fire (hold)                    LB/RB  AIM LOCK: hold to stand still and aim freely
  Down (on ground)  lie prone                   Down + Jump  drop through a ledge
  Start / Esc    pause
  Keyboard P1: WASD, J fire, K jump, L lock     P2: arrows, Num1 fire, Num2 jump, Num3 lock

GUNS (dropped by flying carrier bugs, weapon pods, and sometimes by dead bugs)
  R rifle   S spread   M machine gun   L laser (pierces)   F flame   H homing   B bounce
  Take the same gun again to level it (max 3). Dying drops you back to the rifle.
  W = barrier, + = armor, plus perks from bosses (double jump, ricochet, blast caps, ...).
  Start guns unlock as your best stage gets deeper.

  Switching weapons tosses your previous gun onto the map for 10 seconds.
  Walk back over it to recover its level. Teammates can pick it up too.

ROUTES AND WEATHER
  Each environment cycles through its bosses before repeating. The game
  remembers the fight when the boss enters, even across runs. Route previews
  do not count. The Overmind remains the final boss on every twelfth stage.
  Watch for a four-second warning before each event. Damaging events end at the arena.
  Blackrain Forest has constant rain, including during boss fights. Avoid marked lightning lanes.
  Stormbreak Isles has strong gusts. Crouch or use aim lock to brace.
  Jungle lightning and station surges strike marked vertical lanes.
  Dodge circles during cave-ins, meteor showers and Hive spore blooms.
  Crouch or hold Aim Lock to brace against blizzards, sandstorms and currents.
  Wind only pushes grounded players.

HOW THE LEVELS ARE BUILT  (levelgen.py)
  Every stage is made from the same kit of PLATFORM STYLES, re-skinned per biome in defs.BIOMES:
    FLOOR   solid ground            LEDGE   thin one-way platform (jump up through, down+jump to drop)
    BRIDGE  one-way span that collapses behind you     CRUMBLE  stepping stone that drops then regrows
    LIFT    moving platform         PILLAR  solid cover block     SPIKES  floor hazard     PIT  liquid-filled gap
  Patterns (flat, tiers, pillars, spikes, gaps, bridge, lifts, stones, plateau, descend, ascend) stamp those
  styles into a grid. Each pattern starts and ends on a floor row and keeps every jump inside what the player can do,
  so any random order is playable (test_bug_out.py runs a bot across generated levels to prove it).
  Then enemies/pods/carriers are scattered by the biome's enemy pool, and a one-screen boss arena closes the stage.

  All routes scroll horizontally. RUN uses the full terrain mix. GAUNTLET alternates
  two-lane bunkers with short terrain sections. Jump onto the firing deck or push through below.
  Both lead into the same boss arenas.

  Mandible is safe to touch while stunned. Break Spore Mother's charged
  bloom before it fires. Aim for a Bore Worm's mouth for 50% extra damage.
  Jump the Frost Moth's landing needles. Hit the Colossus's raised fist to
  interrupt a slam. The Tank's hull opens while cooling. Destroy a Wall
  turret to delay the others. Shoot the Scorpion's stinger mid-strike or
  cut a Leviathan arm to expose its owner.

ADDING THINGS
  New pattern:  add p_name() to levelgen.Gen and a row in Gen.PATTERNS (name, first stage, weight).
  New biome:    add an entry to defs.BIOMES (palette, background style, enemy pool, boss list).
  New enemy:    add STATS + a think function in enemies.py, a sprite in art.enemy(), and a weight in a biome pool.
  New boss:     subclass bosses.Boss (zones/tick/draw), register it in BOSS_CLASSES, list it in a biome.
  New weapon:   defs.WEAPONS + weapons.fire()/COOLDOWN, a sound in audio.py.
  New perk:     defs.PERKS and read p.perks["key"] where it should apply.

Tests: python -m unittest test_bug_out   (headless; takes ~15 seconds)
