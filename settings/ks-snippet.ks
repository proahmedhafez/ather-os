# ---- Ather settings -------------------------------------------------------
# Our own settings app. The window is HTML in WebKitGTK, the values come from
# the real machine, and the two approved pages are pixel-matched to the mockup.
if [ -d /work/settings ]; then
  install -d "$S/usr/share/backgrounds/ather"
  DESTDIR="$S" PREFIX=/usr sh /work/settings/install.sh
  # the gear in the dock and in the app grid opens ours, not gnome-control-center
  if [ -f "$S/usr/share/applications/os.ather.Settings.desktop" ]; then
    cp -a "$S/usr/share/applications/os.ather.Settings.desktop" \
          "$S/usr/share/applications/org.gnome.Settings.desktop"
  fi
  echo "ATHER: settings app installed"
else
  echo "ATHER: no settings app in the tree" >&2
fi
