#!/bin/sh
# Put Ather's settings app on the system. Honours DESTDIR so the same script
# installs into an image from the kickstart and into a test root in CI.
set -eu

PREFIX=${PREFIX:-/usr}
DESTDIR=${DESTDIR:-}
here=$(cd "$(dirname "$0")" && pwd)

libexec="$DESTDIR$PREFIX/libexec/ather-settings"
install -d "$libexec" "$DESTDIR$PREFIX/bin" "$DESTDIR$PREFIX/share/applications"

install -m 0755 "$here/ather-settings" "$libexec/ather-settings"
install -m 0644 "$here/ather_backend.py" "$libexec/ather_backend.py"
rm -rf "$libexec/ui"
cp -a "$here/ui" "$libexec/ui"
chmod -R a+rX "$libexec/ui"

ln -sf "$PREFIX/libexec/ather-settings/ather-settings" "$DESTDIR$PREFIX/bin/ather-settings"
install -m 0644 "$here/data/os.ather.Settings.desktop" \
    "$DESTDIR$PREFIX/share/applications/os.ather.Settings.desktop"

# Two more wallpapers of the same family, so الخلفية in the app offers three
# real choices on a fresh image. An image that already carries its own set is
# left alone.
wall="$DESTDIR$PREFIX/share/backgrounds/ather"
if [ -d "$wall" ]; then
    for n in 2 3; do
        src="$here/ui/assets/bg$n.png"
        if [ -f "$src" ] && [ ! -e "$wall/ather-$n.png" ]; then
            install -m 0644 "$src" "$wall/ather-$n.png"
        fi
    done
fi

echo "ATHER-SETTINGS: installed to $DESTDIR$PREFIX/libexec/ather-settings"
