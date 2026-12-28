#!/bin/bash
# Build the Ather OS live ISO. Must run as root (live-build needs it).
set -euo pipefail
ROOT=$(cd "$(dirname "$0")" && pwd)
VERSION="${VERSION:-0.1.0}"
WORK="$ROOT/build"
ISO_NAME="Ather-OS-${VERSION}-amd64.iso"

rm -rf "$WORK"
mkdir -p "$WORK"
cd "$WORK"

lb config noauto \
  --mode debian \
  --architectures amd64 \
  --distribution bookworm \
  --parent-distribution bookworm \
  --archive-areas "main contrib non-free non-free-firmware" \
  --binary-images iso-hybrid \
  --bootloaders "syslinux,grub-efi" \
  --debian-installer none \
  --linux-flavours amd64 \
  --linux-packages "linux-image" \
  --memtest none \
  --apt-recommends false \
  --apt-indices false \
  --apt-source-archives false \
  --firmware-chroot false \
  --firmware-binary false \
  --iso-application "Ather OS" \
  --iso-preparer "Ather OS build (github.com/proahmedhafez/ather-os)" \
  --iso-publisher "Ahmed Abdelhafez" \
  --iso-volume "ATHER_OS" \
  --bootappend-live "boot=live components quiet splash plymouth.ignore-serial-consoles console=tty0 console=ttyS0,115200n8 systemd.show_status=1 hostname=ather username=ahmed locales=ar_EG.UTF-8,en_US.UTF-8 keyboard-layouts=ara,us timezone=Africa/Cairo" \
  --compression xz \
  --mirror-bootstrap http://deb.debian.org/debian \
  --mirror-chroot http://deb.debian.org/debian \
  --mirror-chroot-security http://security.debian.org/debian-security \
  --mirror-binary http://deb.debian.org/debian \
  --mirror-binary-security http://security.debian.org/debian-security

# repo config over the live-build skeleton
cp -a "$ROOT/live/config/." config/
# binary hooks need real paths to the brand assets
sed -i "s|@BRAND@|$ROOT/branding|g" config/hooks/live/*.hook.binary 2>/dev/null || true
chmod +x config/hooks/live/*.hook.binary 2>/dev/null || true

# draw the boot menu and the splash footer here, from the fonts in branding/,
# so a silent fallback to another family fails the build instead of shipping
python3 "$ROOT/branding/make-branding.py"

# brand kit goes into the chroot
mkdir -p config/includes.chroot/usr/share/ather-kit
cp -a "$ROOT/branding/." config/includes.chroot/usr/share/ather-kit/
echo "$VERSION" > config/includes.chroot/usr/share/ather-kit/VERSION

chmod +x config/hooks/normal/*.hook.chroot

lb build

mv -v live-image-amd64.hybrid.iso "$WORK/$ISO_NAME"
echo "built: $WORK/$ISO_NAME ($(du -h "$WORK/$ISO_NAME" | cut -f1))"
