#!/usr/bin/env bash
# Stops the arcade starting at boot and stops sharing the folder. Your files and games are left alone.
rm -f "$HOME/.config/autostart/arcade.desktop"
[ -f "$HOME/.config/labwc/autostart" ] && sed -i '/# arcade-launcher/d' "$HOME/.config/labwc/autostart"
[ -f "$HOME/.config/wayfire.ini" ] && sed -i '/^arcade_launcher *=/d' "$HOME/.config/wayfire.ini"
if grep -q '# BEGIN arcade-share' /etc/samba/smb.conf 2>/dev/null; then
    sudo sed -i '/# BEGIN arcade-share/,/# END arcade-share/d' /etc/samba/smb.conf
    sudo systemctl restart smbd nmbd 2>/dev/null || true
fi
echo "The arcade will no longer start automatically, and the network share is off."
echo "(Delete the arcade folder yourself if you want it gone.)"
