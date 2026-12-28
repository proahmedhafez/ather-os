#!/bin/sh
# Install the Ather OS Plymouth theme.
# Run as root:  sudo sh install.sh
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
DEST=/usr/share/plymouth/themes/ather

mkdir -p "$DEST"
cp "$HERE"/ather/* "$DEST"/
if [ "$1" = "--arabic" ]; then
  cp "$DEST/footer-ar.png" "$DEST/footer.png"
  echo "footer: Arabic"
else
  echo "footer: Latin (© Ahmed Abdelhafez)"
fi
chmod 644 "$DEST"/*

if command -v plymouth-set-default-theme >/dev/null 2>&1; then
  plymouth-set-default-theme -R ather
else
  echo "plymouth-set-default-theme not found; set 'Theme=ather' in /etc/plymouth/plymouthd.conf"
fi
echo "Ather OS theme installed."
