#!/usr/bin/env bash
# ============================================================================
#  Arcade setup for the Raspberry Pi.  One command, safe to run again any time:
#
#       bash setup.sh
#
#  Run it as your normal user (NOT with sudo) from the folder you unzipped.
#  It will:
#    1. install everything the games need (pygame, numpy, Samba)   [needs internet]
#    2. copy the arcade into  ~/arcade   (that is /home/pi/arcade on a default Pi)
#    3. start the arcade automatically when the Pi turns on
#    4. share the arcade folder on your network, so you can copy game updates
#       straight into it from your Windows PC:      \\<pi-address>\arcade
#    5. connect to your private GitHub repo so the menu's UPDATE GAMES button can pull new games
# ============================================================================
set -e

SRC="$(cd "$(dirname "$0")" && pwd)"
TARGET="${ARCADE_DIR:-$HOME/arcade}"
SMB_CONF="${SMB_CONF:-/etc/samba/smb.conf}"
ME="$(id -un)"

say()  { printf '\n\033[1;36m== %s\033[0m\n' "$*"; }
warn() { printf '\033[1;33m!! %s\033[0m\n' "$*"; }

if [ "$(id -u)" = "0" ]; then
    echo "Please run this as your normal user, without sudo:   bash setup.sh"
    exit 1
fi

# ---------------------------------------------------------------- 1. packages
say "1/7  Installing Python, pygame, numpy, git and Samba (needs internet)"
export DEBIAN_FRONTEND=noninteractive
sudo apt-get update
sudo apt-get install -y python3-pygame python3-numpy python3-venv python3-pip git openssh-client samba samba-common-bin

# ---------------------------------------------------------------- 2. copy files
say "2/7  Putting the arcade in $TARGET"
mkdir -p "$TARGET"
if [ "$(cd "$TARGET" && pwd)" != "$SRC" ]; then
    # Copy everything over the top. Nothing is deleted, and saves/scores/logs on the Pi are left alone.
    ( cd "$SRC" && tar --exclude='./.venv' --exclude='./logs' --exclude='__pycache__' --exclude='.git' \
          --exclude='*.zip' -cf - . ) | ( cd "$TARGET" && tar -xf - )
else
    echo "(already running from $TARGET - nothing to copy)"
fi
cd "$TARGET"
mkdir -p games logs
# files that came from Windows may have CRLF line endings, which breaks shell scripts
for f in *.sh; do [ -f "$f" ] && sed -i 's/\r$//' "$f"; done
chmod +x ./*.sh

# ---------------------------------------------------------------- 3. python env
say "3/7  Setting up the arcade's Python environment"
# A private Python that can also see the apt packages above (so it always works), plus the newest pygame.
PY="python3"
if python3 -m venv --system-site-packages "$TARGET/.venv"; then
    PY="$TARGET/.venv/bin/python"
    "$TARGET/.venv/bin/pip" install --upgrade pygame numpy \
        || warn "pip could not download the newest pygame - using the apt version instead"
fi
if ! "$PY" -c "import pygame, numpy" 2>/dev/null; then
    echo "ERROR: pygame/numpy did not install correctly. Check the internet connection and run this again."
    exit 1
fi
echo "Using: $("$PY" -c 'import pygame, sys; print(sys.executable, "- pygame", pygame.version.ver)' 2>/dev/null | tail -1)"

# ---------------------------------------------------------------- 4. autostart
say "4/7  Making the arcade start when the Pi turns on"
# Desktop autostart (Raspberry Pi OS Bookworm: labwc or wayfire, or X11)
mkdir -p "$HOME/.config/autostart"
cat > "$HOME/.config/autostart/arcade.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Arcade
Exec="$PY" "$TARGET/launcher.py"
Path=$TARGET
Terminal=false
EOF
# Belt and braces for the compositors' own autostart files. A second copy never starts
# (the launcher only allows one), so doubling up is harmless.
if [ -d "$HOME/.config/labwc" ] || [ -d /etc/xdg/labwc ]; then
    mkdir -p "$HOME/.config/labwc"
    touch "$HOME/.config/labwc/autostart"
    sed -i '/# arcade-launcher/d' "$HOME/.config/labwc/autostart"
    echo "cd \"$TARGET\" && \"$PY\" \"$TARGET/launcher.py\" & # arcade-launcher" >> "$HOME/.config/labwc/autostart"
fi
if [ -f "$HOME/.config/wayfire.ini" ] && grep -q '^\[autostart\]' "$HOME/.config/wayfire.ini"; then
    sed -i '/# arcade-launcher/d;/^arcade_launcher *=/d' "$HOME/.config/wayfire.ini"
    sed -i "/^\[autostart\]/a arcade_launcher = cd \"$TARGET\" \&\& \"$PY\" \"$TARGET/launcher.py\"" "$HOME/.config/wayfire.ini"
fi
# Boot straight to the desktop (auto-login) and never blank the screen
sudo raspi-config nonint do_boot_behaviour B4 || warn "could not set auto-login - set it in raspi-config > System Options > Boot / Auto Login"
sudo raspi-config nonint do_blanking 1 || true
# Run the screen at 1920x1080 @ 60Hz. A 4K desktop makes the games (Wonky Kong especially) crawl, and 1080p is
# plenty for them. This is a kernel video option, so it works on every desktop type. Skip it with ARCADE_NO_1080=1.
CMDLINE=""
for c in /boot/firmware/cmdline.txt /boot/cmdline.txt; do [ -f "$c" ] && CMDLINE="$c" && break; done
if [ -n "$ARCADE_NO_1080" ]; then
    echo "(leaving the screen resolution alone)"
elif [ -z "$CMDLINE" ]; then
    warn "could not find cmdline.txt - set 1920x1080 in Screen Configuration instead"
elif grep -q 'video=HDMI-A-1' "$CMDLINE"; then
    echo "(screen already forced to a fixed resolution in $CMDLINE)"
else
    sudo cp -n "$CMDLINE" "$CMDLINE.arcade-backup" 2>/dev/null || true
    sudo sed -i '1 s/[[:space:]]*$/ video=HDMI-A-1:1920x1080@60 video=HDMI-A-2:1920x1080@60/' "$CMDLINE"
    echo "Screen set to 1920x1080 @ 60Hz (takes effect after the next reboot)"
fi

# ---------------------------------------------------------------- 5. file sharing
say "5/7  Sharing the arcade folder on your network (Samba)"
# Windows needs a password for network shares these days, so the share uses the Pi user + a password.
PW="${ARCADE_SMB_PASSWORD:-}"
if [ -z "$PW" ] && [ -t 0 ]; then
    echo "Choose a password for the network share (used from your PC when you copy files over)."
    printf "Password [press Enter for: arcade]: "
    read -r -s PW || true
    echo
fi
[ -n "$PW" ] || PW="arcade"
printf '%s\n%s\n' "$PW" "$PW" | sudo smbpasswd -a -s "$ME" >/dev/null

# (re)write our block in smb.conf, between markers, so running setup again never duplicates it
sudo cp -n "$SMB_CONF" "$SMB_CONF.arcade-backup" 2>/dev/null || true
sudo sed -i '/# BEGIN arcade-share/,/# END arcade-share/d' "$SMB_CONF"
sudo tee -a "$SMB_CONF" >/dev/null <<EOF
# BEGIN arcade-share
[arcade]
   comment = Arcade games
   path = $TARGET
   browseable = yes
   read only = no
   guest ok = no
   valid users = $ME
   force user = $ME
   create mask = 0664
   directory mask = 0775
   # only machines on your home network can see it
   hosts allow = 127.0.0.1 10.0.0.0/8 172.16.0.0/12 192.168.0.0/16
   hosts deny = ALL
# END arcade-share
EOF
if command -v testparm >/dev/null 2>&1; then
    testparm -s "$SMB_CONF" >/dev/null 2>&1 || warn "Samba says its config has a problem - run: testparm"
fi
sudo systemctl enable smbd nmbd >/dev/null 2>&1 || true
sudo systemctl restart smbd nmbd || warn "could not restart Samba - try: sudo systemctl restart smbd"
if command -v ufw >/dev/null 2>&1 && sudo ufw status 2>/dev/null | grep -q "Status: active"; then
    sudo ufw allow samba >/dev/null || true
fi

# ---------------------------------------------------------------- 6. updates from GitHub
say "6/7  Connecting to GitHub for automatic game updates"
bash "$TARGET/setup_updates.sh" || warn "Updates were not set up (see above). Run  bash $TARGET/setup_updates.sh  to try again."

# ---------------------------------------------------------------- 7. done
say "7/7  Done"
IP="$(hostname -I 2>/dev/null | awk '{print $1}')"
HOST="$(hostname)"
cat <<EOF

  Arcade folder : $TARGET
  Network share : \\\\$HOST\\arcade      (or \\\\${IP:-<pi-ip-address>}\\arcade)
  Share login   : user "$ME"  /  the password you just chose
  Starts on boot: yes (auto-login to the desktop is on)
  Screen        : 1920x1080 @ 60Hz after the next reboot

  Try it now without rebooting:   bash $TARGET/run.sh     (Esc > Exit to desktop to come back)
  Or reboot for the real thing:   sudo reboot

  UPDATING GAMES LATER: open the arcade menu (Esc / B) and choose UPDATE GAMES. It downloads the
  newest games from GitHub, shows what is new, and can undo the last update. (Needs internet.)
  Quick copies from your PC over the share still work too (Update Pi.bat).

EOF
