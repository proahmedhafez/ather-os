#!/bin/sh
# Put Ather's file manager on the system. Honours DESTDIR so the same script
# installs into an image from the kickstart and into a test root in CI.
set -eu

PREFIX=${PREFIX:-/usr}
DESTDIR=${DESTDIR:-}
here=$(cd "$(dirname "$0")" && pwd)

libexec="$DESTDIR$PREFIX/libexec/ather-files"
install -d "$libexec" "$DESTDIR$PREFIX/bin" "$DESTDIR$PREFIX/share/applications"

install -m 0755 "$here/ather-files" "$libexec/ather-files"
install -m 0644 "$here/ather_files_backend.py" "$libexec/ather_files_backend.py"
rm -rf "$libexec/ui"
cp -a "$here/ui" "$libexec/ui"
chmod -R a+rX "$libexec/ui"

ln -sf "$PREFIX/libexec/ather-files/ather-files" "$DESTDIR$PREFIX/bin/ather-files"
install -m 0644 "$here/data/os.ather.Files.desktop" \
    "$DESTDIR$PREFIX/share/applications/os.ather.Files.desktop"

echo "ATHER-FILES: installed to $DESTDIR$PREFIX/libexec/ather-files"
