# Arcade launcher

Retro EmulationStation-style menu for pygame games. Boots straight into it on a Raspberry Pi.

## Install on the Pi (about 5 minutes, needs internet once)

1. Copy the zip to the Pi (USB stick works) and unzip it (right-click > Extract Here).
2. Open a Terminal on the Pi and run:

```
cd arcade
bash setup.sh
```

3. It asks for a password for the network share (press Enter to use `arcade`), then does everything else.
4. Test it without rebooting: `bash ~/arcade/run.sh`  (Esc > EXIT TO DESKTOP gets you back). Then `sudo reboot`.
   From now on the Pi boots straight into the arcade.

What `setup.sh` does (safe to run again any time):
- installs pygame, numpy and Samba, and makes a private Python environment for the arcade (`.venv`)
- copies everything into `~/arcade` (that is `/home/pi/arcade`)
- starts the launcher at login, turns on desktop auto-login and turns off screen blanking
- shares `~/arcade` on your network as `arcade` (login: the Pi user + the password you chose; home networks only)

`bash uninstall.sh` stops the arcade starting at boot and turns the share off (nothing is deleted).

## Updating games from GitHub (the main way)

The arcade keeps its games in a **private GitHub repo**. On the Pi: **Esc (or B) > UPDATE GAMES** checks for a new
release, shows what's new, installs it and adds new games to the list. It also checks quietly after boot and
shows "NEW GAMES AVAILABLE" in the footer. **UNDO LAST UPDATE** goes back one version. Saves, high scores and
settings are never touched.

**One-time setup (on the PC):** make an empty *private* repo on github.com, then double-click `Publish Update.bat`
(it lives next to this folder) and paste the repo address.

**To ship changes:** double-click `Publish Update.bat`, type what's new, answer Y to release. It refuses to
publish if any game has a syntax error. "Backed up" (branch `main`) and "released" (branch `release`) are separate:
the Pi only ever sees releases, so you can back up half-finished work safely.

**One-time setup (on the Pi):** `setup.sh` does it. It prints a read-only *deploy key* - paste it at
GitHub > repo > Settings > Deploy keys > Add (leave "write access" off). If you skipped it:
`bash ~/arcade/setup_updates.sh`.

To retire a game on the Pi, add its folder name to `retired.txt` and release (it gets renamed `_name`, which the
launcher ignores). New Python packages go in `requirements.txt` and install on the Pi during the update.

## Updating games by copying files (quick dev loop)
- **From Windows:** double-click `Update Pi.bat` (it lives next to the arcade folder on the PC). It copies the games over
  the network and leaves the Pi's saves and high scores alone. Or just drag folders into `\\raspberrypi\arcade` yourself.
  If `raspberrypi` isn't found, use the Pi's IP address: `\\192.168.x.x\arcade`.
- The menu notices new, removed and changed games within a few seconds, so there is no need to restart.
  Only a changed `launcher.py` needs a reboot.

### Pi setup tips
- Set the screen to **1920x1080** (Screen Configuration or `raspi-config`), and use the official 27W power supply with a cooler.
- Sound comes out of the HDMI TV by default. Change it from the speaker icon on the desktop panel if needed.
- If it does not start after a reboot, run `bash run.sh` from a terminal and read the message, or look in `logs/`.

## Add games
One folder per game inside `games/`:

```
games/
  space_blaster/
    main.py          # the start file; if there's no main.py the launcher finds it itself
    game.json        # optional
    cover.png        # optional box art (about 2:1, e.g. 208x96)
```

`game.json` (all fields optional):
```json
{"title": "Space Blaster", "description": "Shoot the aliens.", "cover": "cover.png", "entry": "main.py"}
```
Keep descriptions short (about 35 characters) so they fit next to the box art.

The start file is detected in this order: `entry` in `game.json`, `main.py`, `<foldername>.py`, the only `.py` file in the folder,
then the biggest `.py` that contains `__main__` and `pygame`. If a game still doesn't show up, set `"entry"` in `game.json`.

Games run with their own folder as the working directory, so relative asset paths just work.
**Every game must quit on Esc** (`pygame.quit()` + exit) so you land back in the menu.
If a game crashes, the launcher shows a message and the error is saved in `logs/<game>.log`.
If the launcher itself hits an error it is saved in `logs/launcher.log` and the menu keeps running.
On Linux file names are case-sensitive: `Sounds/Shoot.wav` and `sounds/shoot.wav` are different files.

If a game is stuck: hold **Select + Start** on a gamepad for 2 seconds to force it closed.

## Controls
| | Keyboard | Gamepad |
|---|---|---|
| Move | arrows / WASD | D-pad / stick |
| Jump 6 games | left / right | left / right |
| Play | Enter / Space | A, X or Start |
| System menu (exit, restart, shut down) | Esc | B, Y or Select |

Button numbers are at the top of `launcher.py` (`BTN_SELECT`, `BTN_MENU`).

## Themes
Esc (or B) > **THEME...** > pick with up/down. The whole screen previews live; Enter saves, Esc cancels.
The choice is remembered in `settings.json`.

Synthwave, Windows 98 (bevelled windows, taskbar with a real clock), Green Terminal, Game Boy, Commodore 64.
On the monochrome themes, game cover art is automatically recolored to match.

To add your own, copy an entry in `THEMES` at the top of `launcher.py`, change the colors, and add its key to `THEME_ORDER`.

## Customize
- Title: create `config.json` with `{"title": "Dad's Arcade"}`
- Authentic pixel font: put a TTF (e.g. the free *Press Start 2P*) at `assets/font.ttf`
- Test on a PC: `ARCADE_WINDOWED=1 python launcher.py`
