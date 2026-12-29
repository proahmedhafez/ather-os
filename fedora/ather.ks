# Ather OS 0.5.0 — Fedora live kickstart (step one: a minimal GNOME that boots)
#
# Everything here is the base only. The branding, the Arabic setup, the store and
# the installer come in later steps; this file exists to answer one question:
# does our own Fedora build paint a desktop in the lab.

# The repository. livecd-tools 31 builds the install root's dnf configuration
# from the host's dnf.conf and its kickstart parser has no way to carry a key, so
# the build container sets gpgcheck=0 in that conf: packages still come over TLS
# from the official mirror and are digest-checked, but this first build does not
# verify signatures. Worth fixing before anything ships.
repo --name=fedora --baseurl=https://mirrors.kernel.org/fedora/releases/45/Everything/x86_64/os/

# The install root is a loop image, and livecd-creator takes its size from this
# line: the default was 3.9 GB, which held 1254 packages and then had 653 MB left,
# and the initramfs needs more than that. 8 GB gives it room.
part / --fstype=ext4 --size=10240

lang ar_EG.UTF-8
keyboard --vckeymap=ara --xlayouts='ara'
timezone Africa/Cairo --utc
selinux --enforcing
services --enabled=gdm,NetworkManager

rootpw --lock
user --name=ahmed --password=ather --plaintext --groups=wheel

%packages
@core
@base-x
@gnome-desktop
# the kernel and the pieces that make a squashfs image bootable: without them
# livecd-creator has nothing to copy into /isolinux, which is exactly what the
# first image shipped — a boot menu with no kernel behind it
kernel
kernel-modules
dracut-live
dracut-config-generic
linux-firmware
gdm
plymouth
plymouth-plugin-script
plymouth-plugin-two-step
NetworkManager
flatpak
glibc-langpack-ar
langpacks-ar
%end

# The branding lives in the repository and the chroot cannot see it, so it is
# copied in from the host side of the build first. Nothing here fails: the chroot
# script below reports what actually arrived.
%post --nochroot
set -x
S="$INSTALL_ROOT"
[ -d /work/branding/plymouth/ather ] && cp -a /work/branding/plymouth/ather "$S/usr/share/plymouth/themes/ather"
mkdir -p "$S/usr/share/ather/branding" "$S/usr/share/backgrounds/ather" "$S/usr/share/fonts/ather"
[ -d /work/branding/fonts ] && cp -a /work/branding/fonts/*.ttf "$S/usr/share/fonts/ather/"
[ -f /work/branding/wallpapers/milkyway-16x10.jpg ] && cp -a /work/branding/wallpapers/milkyway-16x10.jpg "$S/usr/share/backgrounds/ather/wallpaper.jpg"
mkdir -p "$S/usr/share/doc/ather"
[ -f /work/branding/WALLPAPER-CREDITS.md ] && cp -a /work/branding/WALLPAPER-CREDITS.md "$S/usr/share/doc/ather/WALLPAPER-CREDITS.md"
[ -f /work/branding/ather-logo.svg ] && cp -a /work/branding/ather-logo.svg "$S/usr/share/ather/branding/logo.svg"
[ -f /work/branding/ather-icon.svg ] && cp -a /work/branding/ather-icon.svg "$S/usr/share/ather/branding/icon.svg"
[ -f /work/branding/bootmenu.png ] && cp -a /work/branding/bootmenu.png "$S/usr/share/ather/branding/bootmenu.png"
ls -l "$S/usr/share/plymouth/themes/ather/ather.script" "$S/usr/share/backgrounds/ather/wallpaper.jpg" || true
%end

%post
# Build the initramfs here. Nothing else does: the kernel's own scriptlets skip
# dracut in a containerised chroot, so /boot came out with a kernel and no
# initramfs, and livecd-creator copied a menu that pointed at an initrd0.img it
# never had.
# %post runs with an empty environment here, and dracut-install dies with
# "PATH is not set" without one
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
KV=$(ls /lib/modules | sort -V | tail -1)
df -h / /boot || true
# The install root is a loop image of a fixed size, and a generic initramfs with
# the whole firmware set does not fit in what is left after 1254 packages. This
# one carries what a local CD boot needs and nothing it does not: no network
# modules, no resume.
# 99-liveos.conf, written by livecd-creator, adds livenet, and livenet needs the
# network module, so network cannot be omitted. What goes is resume, and the
# package documentation, which frees the room the initramfs needs.
#
# /usr/share/locale does NOT go. It was in this line, and it is why the desktop
# came up English in an Arabic RTL layout: the locale gives the direction and
# glibc gives the month name, but every gettext catalogue lives under
# /usr/share/locale, so deleting it left GNOME with English strings and nothing
# to fall back to. The install root is 10 GB now, which pays for them.
rm -rf /usr/share/{doc,man,info}/* 2>/dev/null || true

# The theme, the font and the wallpaper, carried over from the Debian line as
# they were. This has to happen before dracut runs: dracut copies the configured
# plymouth theme into the initramfs, and a theme set afterwards never reaches it.
if [ -f /usr/share/plymouth/themes/ather/ather.plymouth ]; then
  cp -f /usr/share/plymouth/themes/ather/footer-ar.png /usr/share/plymouth/themes/ather/footer.png 2>/dev/null || true
  plymouth-set-default-theme ather || true
  echo "ATHER: plymouth theme ather installed"
else
  echo "ATHER: the plymouth theme did not arrive" >&2
fi
[ -d /usr/share/fonts/ather ] && fc-cache -f >/dev/null 2>&1 || true
ls -l /usr/share/fonts/ather/*.ttf 2>/dev/null | head -3
ls -l /usr/share/backgrounds/ather/wallpaper.jpg 2>/dev/null

# GNOME's own defaults: our wallpaper, our font, no tour, no idle blanking, and
# the update notice off, because a live image has nothing to update and the
# notice covers the frame.
mkdir -p /etc/dconf/db/local.d /etc/dconf/profile
cat > /etc/dconf/profile/user <<'DPROF'
user-db:user
system-db:local
DPROF
cat > /etc/dconf/db/local.d/00-ather <<'DKEY'
[org/gnome/desktop/interface]
font-name='IBM Plex Sans Arabic 11'
document-font-name='IBM Plex Sans Arabic 11'
[org/gnome/desktop/background]
picture-uri='file:///usr/share/backgrounds/ather/wallpaper.jpg'
picture-uri-dark='file:///usr/share/backgrounds/ather/wallpaper.jpg'
picture-options='zoom'
[org/gnome/desktop/session]
idle-delay=uint32 0
[org/gnome/desktop/screensaver]
lock-enabled=false
[org/gnome/shell]
welcome-dialog-last-shown-version='99'
[org/gnome/software]
download-updates=false
download-updates-notify=false
[org/gnome/login-screen]
logo='file:///usr/share/ather/branding/logo.svg'
DKEY
dconf update || true
# plymouth has to be in the initramfs by name, with its script plugin and the
# theme's own directory: the last image installed the theme and still booted
# Fedora's stock spinner, which means the theme never got inside.
PLUG=$(ls /usr/lib64/plymouth/script.so /usr/lib/plymouth/script.so 2>/dev/null | head -1)
dracut --force --no-hostonly --omit "resume" \
       --add "dmsquash-live livenet pollcdrom plymouth" \
       --install "/usr/share/plymouth/themes/ather${PLUG:+ $PLUG}" \
       "/boot/initramfs-${KV}.img" "$KV"
ls -l "/boot/initramfs-${KV}.img" /boot/vmlinuz-* || true
echo "ATHER: plymouth config:"; cat /etc/plymouth/plymouthd.conf 2>&1
echo "ATHER: theme inside the initramfs:"
lsinitrd "/boot/initramfs-${KV}.img" 2>/dev/null | grep -E "plymouth/themes/ather|plymouth/script.so|plymouthd.conf" | head -20
echo "ATHER: theme files inside: $(lsinitrd "/boot/initramfs-${KV}.img" 2>/dev/null | grep -c "plymouth/themes/ather")"

# the lab has no keyboard and no clicker: log the live user straight in, the way
# the Debian build does, so a frame can be taken of a real session
mkdir -p /etc/gdm
cat > /etc/gdm/custom.conf <<'CONF'
[daemon]
AutomaticLoginEnable=True
AutomaticLogin=ahmed
TimedLoginEnable=False
CONF
systemctl enable gdm

# The frame we spent three runs photographing was not a desktop. loginctl shows
# the only session is gnome-initial-setup, class greeter, and gdm says
# "ActUserManager: user (null) has no username" and "Session never registered":
# accountsservice knew no users at all, so gdm launched the setup wizard instead
# of logging ahmed in. Make the account exist for certain, and mark the wizard
# done so it does not come back.
if ! id ahmed >/dev/null 2>&1; then
  useradd -m -G wheel -s /bin/bash ahmed || true
fi
echo 'ahmed:ather' | chpasswd || true
mkdir -p /home/ahmed
if [ -z "$(ls -A /home/ahmed 2>/dev/null)" ]; then
  cp -a /etc/skel/. /home/ahmed/ 2>/dev/null || true
fi
chown -R ahmed:ahmed /home/ahmed
touch /var/lib/gnome-initial-setup-done

# The session draws a bar and a blue dither and nothing else. A frame cannot say
# why, so the image says it itself: this runs after the session is up and writes
# to the serial console the lab already records.
cat > /usr/local/bin/ather-diag <<'DIAG'
#!/bin/bash
exec >/dev/ttyS0 2>&1
echo "=== ather diag start ==="
echo "--- kernel"; uname -r
echo "--- graphics modules"
lsmod | grep -iE 'drm|virtio|qxl|bochs|vesa|simpledrm' || echo "none loaded"
echo "--- drm connectors"
for f in /sys/class/drm/*/status; do echo "$f: $(cat "$f" 2>/dev/null)"; done
echo "--- framebuffer geometry"
for f in /sys/class/graphics/fb0/virtual_size /sys/class/graphics/fb0/stride \
         /sys/class/graphics/fb0/bits_per_pixel; do
  echo "$f = $(cat "$f" 2>/dev/null)"
done
echo "--- kernel says"
dmesg | grep -iE 'drm|fb0|simpledrm|vesa|Console: switching' | tail -25
echo "--- sessions"
loginctl list-sessions --no-pager
for s in $(loginctl list-sessions --no-pager --no-legend | awk '{print $1}'); do
  echo "session $s: $(loginctl show-session "$s" -p Type -p Class -p Name -p State -p Active | tr '\n' ' ')"
done
echo "--- accounts"
getent passwd ahmed || echo "ahmed is not in the passwd database"
getent passwd | awk -F: '$3>=1000 && $3<65534 {print $1, $3, $6, $7}'
ls -la /home 2>&1
ls -la /var/lib/AccountsService/users/ 2>&1
ls -l /var/lib/gnome-initial-setup-done 2>&1
echo "--- gdm"
systemctl is-active gdm
journalctl -b -u gdm --no-pager | tail -25
echo "--- shell"
pgrep -a gnome-shell || echo "no gnome-shell process"
echo "--- renderer and surfaces"
journalctl -b -o cat 2>/dev/null | grep -iE 'llvmpipe|gl renderer|renderer|egl|gbm|drm device|modifier|tiled|linear' | head -30
echo "--- session environment"
for p in $(pgrep gnome-shell); do
  echo "gnome-shell $p:"
  tr '\0' '\n' < "/proc/$p/environ" 2>/dev/null | grep -E '^(LANG|LC_|XDG_SESSION_TYPE|WAYLAND_DISPLAY|DISPLAY|GDK_BACKEND|MUTTER_)' | sort
done
echo "--- locale and direction"
localectl status
echo "--- catalogues"
ls /usr/share/locale/ar/LC_MESSAGES/ 2>&1 | head -8
ls /usr/share/locale/ar/LC_MESSAGES/ 2>/dev/null | wc -l
ls -l /usr/share/locale/ar/LC_MESSAGES/gnome-shell.mo /usr/share/locale/ar/LC_MESSAGES/gtk40.mo 2>&1
echo "--- display outputs"
DISPLAY=:0 xrandr --current 2>&1 | head -10
echo "--- failed units"
systemctl --failed --no-pager
echo "--- warnings this boot"
journalctl -b -p warning --no-pager | tail -60
echo "=== ather diag end ==="
DIAG
chmod 755 /usr/local/bin/ather-diag
cat > /etc/systemd/system/ather-diag.service <<'UNIT'
[Unit]
Description=Ather diagnostics on the serial console
After=multi-user.target
[Service]
Type=oneshot
ExecStartPre=/bin/sleep 240
ExecStart=/usr/local/bin/ather-diag
[Install]
WantedBy=multi-user.target
UNIT
systemctl enable ather-diag.service
%end
