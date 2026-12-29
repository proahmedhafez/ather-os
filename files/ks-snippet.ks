# ---- Ather files ----------------------------------------------------------
# Our own file manager. Same stack as the settings app: HTML in WebKitGTK over
# the real filesystem, and the four approved frames are pixel-matched.
if [ -d /work/files ]; then
  DESTDIR="$S" PREFIX=/usr sh /work/files/install.sh
  # the folder icon in the dock and in the app grid opens ours
  if [ -f "$S/usr/share/applications/os.ather.Files.desktop" ]; then
    cp -a "$S/usr/share/applications/os.ather.Files.desktop" \
          "$S/usr/share/applications/org.gnome.Nautilus.desktop"
  fi
  echo "ATHER: files app installed"
else
  echo "ATHER: no files app in the tree" >&2
fi
