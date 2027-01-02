# Ather OS 0.5.1 — Fedora live kickstart (step one: a minimal GNOME that boots)
#
# Everything here is the base only. The branding, the Arabic setup, the store and
# the installer come in later steps; this file exists to answer one question:
# does our own Fedora build paint a desktop in the lab.

# The repository. livecd-tools 31 builds the install root's dnf configuration
# from the host's dnf.conf and its kickstart parser has no way to carry a key, so
# the build container sets gpgcheck=0 in that conf: packages still come over TLS
# from the official mirror and are digest-checked, but this first build does not
# verify signatures. Worth fixing before anything ships.
repo --name=ather-local --baseurl=file:///work/localrepo
repo --name=fedora --baseurl=https://mirrors.kernel.org/fedora/releases/45/Everything/x86_64/os/

# The install root is a loop image, and livecd-creator takes its size from this
# line: the default was 3.9 GB, which held 1254 packages and then had 653 MB left,
# and the initramfs needs more than that. 8 GB gives it room.
part / --fstype=ext4 --size=10240

lang ar_EG.UTF-8
keyboard --vckeymap=us --xlayouts='ara,us'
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
ather-plymouth
anaconda-live
anaconda-install-img-deps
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
# run 103's installer sat on "Initializing..." for seven minutes and the serial log
# says why: pyanaconda/modules/common/__init__.py line 61 calls
# locale.setlocale(LC_ALL, DEFAULT_LANG) and DEFAULT_LANG is en_US.UTF-8, which is
# not in the image once glibc-all-langpacks is gone. "locale.Error: unsupported
# locale setting", the Boss exits, and the page waits for it forever. English is a
# build dependency of the installer, not a nicety.
glibc-langpack-en
langpacks-ar
# the shell can only draw a theme of its own through User Themes, and a dock that
# stays on screen is not stock GNOME. Both have to come from the package list: dnf
# inside the chroot %post reaches no repository, which is why the last build
# installed neither of them and came up as stock GNOME with our wallpaper.
gnome-shell-extension-user-theme
gnome-shell-extension-dash-to-dock
# run 98 failed here: "No match for argument: gnome-shell-extension-desktop-icons-ng".
# Fedora 45 does not ship it, and a name this build cannot install is a build that
# does not build. The launcher is pinned in the dock instead, which needs nothing
# from the package set.
unzip
# the keyboard question, asked where it is unambiguous: what the guest's own input
# stack receives, rather than what a screenshot shows afterwards
libinput-utils
gettext
# the settings app is GTK4 + WebKit 6 + Python, and its spec asks for the Noto
# Arabic family beside our own Plex
webkitgtk6.0
python3-gobject
gtk4
google-noto-sans-arabic-fonts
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
[ -f /work/branding/wallpapers/milkyway-16x10.png ] && cp -a /work/branding/wallpapers/milkyway-16x10.png "$S/usr/share/backgrounds/ather/wallpaper.png"
mkdir -p "$S/usr/share/doc/ather"
[ -f /work/branding/WALLPAPER-CREDITS.md ] && cp -a /work/branding/WALLPAPER-CREDITS.md "$S/usr/share/doc/ather/WALLPAPER-CREDITS.md"
# a second copy inside our own tree: the doc purge below runs in the chroot, where
# /work is not visible, and the attribution is a licence term for a CC BY image
[ -f /work/branding/WALLPAPER-CREDITS.md ] && cp -a /work/branding/WALLPAPER-CREDITS.md "$S/usr/share/ather/branding/WALLPAPER-CREDITS.md"
# the wordmark is retired (branding/legacy explains why): every image slot that asks
# for a logo gets the mark, and the name beside it is text, not a path
[ -f /work/branding/ather-icon.svg ] && cp -a /work/branding/ather-icon.svg "$S/usr/share/ather/branding/logo.svg"
[ -f /work/branding/ather-icon.svg ] && cp -a /work/branding/ather-icon.svg "$S/usr/share/ather/branding/icon.svg"
[ -f /work/branding/bootmenu.png ] && cp -a /work/branding/bootmenu.png "$S/usr/share/ather/branding/bootmenu.png"
# The theme also arrives as a real package now (ather-theme, built from this same
# tree by the agent that owns it). The tree copy stays as the fallback for a build
# where the rpm is missing; the package is what installs by default.
[ -d /work/branding/theme/Ather ] && cp -a /work/branding/theme/Ather "$S/usr/share/themes/Ather"
# The theme is installed from the package below, and that package is a file in the tree
# that nothing rebuilds - so its sheet can be older than this tree. The tree's sheet is
# staged here, where /work is mounted, and put over the installed one later.
[ -f /work/branding/theme/Ather/gnome-shell/gnome-shell.css ] && cp -a /work/branding/theme/Ather/gnome-shell/gnome-shell.css "$S/tmp/ather-theme-sheet.css"
[ -f /work/branding/theme-rpm/ather-theme-0.6.0-3.fc45.noarch.rpm ] && cp -a /work/branding/theme-rpm/ather-theme-0.6.0-3.fc45.noarch.rpm "$S/tmp/ather-theme.rpm"
[ -d /work/branding/icons ] && cp -a /work/branding/icons "$S/usr/share/ather/branding/icons"
# the full icon theme, as the archive the icon agent ships. A tarball rather than a
# tree because it is one artefact with one version, and the build should install the
# thing that was checked, not whatever a directory happened to hold.
[ -f /work/branding/icons-rpm/ather-icon-theme-04.tar.gz ] && cp -a /work/branding/icons-rpm/ather-icon-theme-04.tar.gz "$S/tmp/ather-icon-theme.tar.gz"
# the installer's pixmaps, drawn at the size anaconda draws them (see the anaconda
# section below). Without this line the copy below finds nothing and anaconda keeps
# its own artwork, which is exactly what run 81 shipped while reporting success.
[ -d /work/branding/installer ] && cp -a /work/branding/installer "$S/usr/share/ather/branding/installer"
# the .po files the build merges: run 86 looked for them, found nothing, and said
# so only in a log nobody reads. They travel with the image now.
[ -d /work/branding/locale ] && cp -a /work/branding/locale "$S/usr/share/ather/branding/locale"
[ -f /work/branding/packages/ather-files-0.1.0-1.fc45.noarch.rpm ] && cp -a /work/branding/packages/ather-files-0.1.0-1.fc45.noarch.rpm "$S/tmp/ather-files.rpm"
[ -f /work/branding/packages/ather-settings-0.5.0-1.fc45.noarch.rpm ] && cp -a /work/branding/packages/ather-settings-0.5.0-1.fc45.noarch.rpm "$S/tmp/ather-settings.rpm"
[ -f /work/branding/extensions/blur-my-shell-v81.zip ] && cp -a /work/branding/extensions/blur-my-shell-v81.zip "$S/usr/share/ather/branding/blur-my-shell-v81.zip"
[ -f /work/branding/extensions/dash-to-dock-v111.zip ] && cp -a /work/branding/extensions/dash-to-dock-v111.zip "$S/usr/share/ather/branding/dash-to-dock-v111.zip"
[ -f /work/branding/icons-theme/ather-icon-theme-04.tar.gz ] && cp -a /work/branding/icons-theme/ather-icon-theme-04.tar.gz "$S/usr/share/ather/branding/ather-icon-theme-04.tar.gz"
mkdir -p "$S/usr/share/ather/branding/extensions"
[ -d /work/branding/extensions/ather-widgets ] && cp -a /work/branding/extensions/ather-widgets "$S/usr/share/ather/branding/extensions/ather-widgets"
[ -d /work/branding/extensions/ather-lock-clock ] && cp -a /work/branding/extensions/ather-lock-clock "$S/usr/share/ather/branding/extensions/ather-lock-clock"
mkdir -p "$S/usr/share/applications"
# branding/applications/ather.desktop is no longer installed: the dock carries one
# Ather icon (ather-slot.desktop) and a second entry with the same name would be
# exactly the duplication this build is trying to remove

# ---- Ather settings ------------------------------------------------------
# Our own settings window replaces gnome-control-center's: the same gear in the
# dock and the app grid, and it opens ours. install.sh honours DESTDIR, so it
# writes into the image being built rather than into the build container.
# the package is installed in the chroot %post below, where /usr is the image
ls -l "$S/usr/share/themes/Ather/gnome-shell/gnome-shell.css" "$S/usr/share/themes/Ather/gtk-4.0/gtk.css" || true
ls -l "$S/usr/share/plymouth/themes/ather/ather.script" "$S/usr/share/backgrounds/ather/wallpaper.png" || true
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
find /usr/share/doc /usr/share/man /usr/share/info -mindepth 1 -maxdepth 1 ! -name ather -exec rm -rf {} + 2>/dev/null || true
# and then put the attribution back regardless, so the file cannot be lost to the
# purge by ordering again
mkdir -p /usr/share/doc/ather
[ -f /usr/share/ather/branding/WALLPAPER-CREDITS.md ] && cp -f /usr/share/ather/branding/WALLPAPER-CREDITS.md /usr/share/doc/ather/WALLPAPER-CREDITS.md
echo "ATHER: credits in the image:"; ls -l /usr/share/doc/ather/ 2>&1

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
ls -l /usr/share/backgrounds/ather/wallpaper.png 2>/dev/null

# The panel's clock drew Latin digits inside an Arabic date because the session's
# numeric locale was not Arabic: glibc picks the digit set from LC_NUMERIC, and the
# Arabic names came from LC_TIME while the numbers stayed C. All three are set here
# so every number the shell draws is Arabic-Indic, the bar's clock included.
cat > /etc/locale.conf <<'ALOC'
LANG=ar_EG.UTF-8
LC_NUMERIC=ar_EG.UTF-8
LC_TIME=ar_EG.UTF-8
LC_MONETARY=ar_EG.UTF-8
LC_MEASUREMENT=ar_EG.UTF-8
ALOC
echo "ATHER: locale.conf: $(tr '\n' ' ' < /etc/locale.conf)"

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
[org/gnome/desktop/wm/preferences]
# window titles were still Cantarell Bold, a third family beside the one the
# rest of the system draws in; the fixed-width font is left at Monospace
titlebar-font='IBM Plex Sans Arabic Bold 11'
[org/gnome/desktop/background]
picture-uri='file:///usr/share/backgrounds/ather/wallpaper.png'
picture-uri-dark='file:///usr/share/backgrounds/ather/wallpaper.png'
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

# The settings window showed "Wired connection 1" inside an Arabic page: that name
# is a profile NetworkManager invents at first boot, so the image ships its own with
# an Arabic id and NetworkManager uses that instead. The first UUID spelled
# "ather0001wired" at the end, which is not hexadecimal: NetworkManager rejects the
# whole profile and invents its own, which is why capture run 52870090634 still read
# "Wired" on the network toggle. This one is hexadecimal in every group.
mkdir -p /etc/NetworkManager/system-connections
cat > /etc/NetworkManager/system-connections/ather-wired.nmconnection <<'NMCON'
[connection]
id=سلكي
uuid=6f1c7d2e-3a44-4c8b-9d61-0000000a7e01
type=ethernet
autoconnect=true
autoconnect-priority=100

[ethernet]

[ipv4]
method=auto

[ipv6]
method=auto
NMCON
chmod 600 /etc/NetworkManager/system-connections/ather-wired.nmconnection
echo "ATHER: network profile: $(grep '^id=' /etc/NetworkManager/system-connections/ather-wired.nmconnection)"

# The shipped profile was not the connection in use: capture run 52883461758 still read
# "Wired" on the network toggle after the profile's UUID was fixed, because
# NetworkManager had already invented its own connection for the device and the shell
# draws the name of the ACTIVE one. So the active connection is renamed instead of
# relying on a second profile being picked, which works whatever the interface is
# called. One shot at boot, after NetworkManager is up.
# The shipped profile was never the active connection, and a systemd oneshot never
# ran (its start marker did not appear in the serial console of run 52923761520). A
# NetworkManager dispatcher script needs neither: it runs as root when a connection
# comes up, which is exactly the moment the name has to be right.
cat > /etc/NetworkManager/dispatcher.d/50-ather-name <<'ANAMESH'
#!/bin/sh
# $1 interface, $2 action - rename the wired connection that just came up
# NetworkManager captures a dispatcher's output into the journal at debug level, and
# the journal forwards to the console from info up, so an ordinary echo can never reach
# the serial log the lab reads. Root can write the console device directly, and this
# line is what proves the script ran at all.
# Three witnesses, because any one of them can be silent for a reason that has nothing
# to do with whether this script ran: the serial port, the journal, and a file on disk.
# /dev/console is the *active* console, which may be tty0 (the virtual screen) and not
# ttyS0 (the port the lab reads), so the port is asked for by name first.
date >/var/log/ather-dispatcher.ran 2>/dev/null || true
if [ -w /dev/ttyS0 ]; then
  exec >/dev/ttyS0 2>&1
else
  exec >/dev/console 2>&1
fi
echo "ATHER: network-name start $2 $1"
logger -t ather "network-name start $2 $1" 2>/dev/null || true
[ "$2" = "up" ] || exit 0
name=$(nmcli -t -f NAME,TYPE connection show --active 2>/dev/null |
       grep ':802-3-ethernet$' | cut -d: -f1 | head -1)
[ -n "$name" ] || { echo "ATHER: no active wired connection"; exit 0; }
if [ "$name" != "سلكي" ]; then
  nmcli connection modify "$name" connection.id "سلكي" && echo "ATHER: wired connection named: $name -> سلكي"
fi
exit 0
ANAMESH
chmod 755 /etc/NetworkManager/dispatcher.d/50-ather-name
# the dispatcher itself: without this binary NetworkManager never runs a script in that
# directory, whatever the script's mode or label, and the serial console stays silent
for d in /usr/libexec/nm-dispatcher /usr/lib/NetworkManager/nm-dispatcher; do
  if [ -x "$d" ]; then echo "ATHER: dispatcher binary $d"; fi
done
[ -x /usr/libexec/nm-dispatcher ] || [ -x /usr/lib/NetworkManager/nm-dispatcher ] ||
  echo "ATHER: NO dispatcher binary in this image, no script in dispatcher.d can run" >&2

# ---- the installer -------------------------------------------------------
# Ahmed asked for the install screen, and there is none in a live build until
# anaconda is in it. anaconda-live carries liveinst; anaconda-install-img-deps
# carries the install-time dependencies. What is customisable is defined by
# anaconda itself: the pixmaps (sidebar-bg, sidebar-logo, topbar-bg), the
# anaconda-gtk.css that points at them, and [Product] in product.d. Nothing here
# changes a screen's layout, because that is not a product's to change.
if [ -d /usr/share/anaconda ]; then
  # F45 has no metapackage called "anaconda"; anaconda-core is the package that
  # carries the version, and asking for the other one printed "not installed"
  # on a run that had the installer in it.
  echo "ATHER: anaconda present, version $(rpm -q --qf '%{NAME}-%{VERSION}' anaconda-core 2>/dev/null)"
  mkdir -p /etc/anaconda/product.d
  cat > /etc/anaconda/product.d/ather.conf <<'APROD'
[Product]
product_name = أثر
short_product_name = Ather
product_version = 0.5.1
base_product = fedora
distributor = Ather OS
APROD
  mkdir -p /usr/share/anaconda/pixmaps
  B=/usr/share/ather/branding
  # anaconda draws these at their true pixel size - its own documentation says PNG
  # backgrounds do not scale - so they are generated at the screen's size, 1280 wide,
  # rather than resized from a 1440 mockup that would be cut off or leave a band.
  for f in sidebar-bg.png sidebar-logo.png topbar-bg.png; do
    if [ -f "$B/installer/$f" ]; then
      cp -f "$B/installer/$f" "/usr/share/anaconda/pixmaps/$f"
    else
      echo "ATHER: $B/installer/$f is missing, anaconda keeps its own" >&2
    fi
  done
  for f in sidebar-logo.png sidebar-bg.png topbar-bg.png; do
    if [ -f "/usr/share/anaconda/pixmaps/$f" ]; then
      echo "ATHER: anaconda pixmap $f $(stat -c %s "/usr/share/anaconda/pixmaps/$f") bytes"
    else
      echo "ATHER: anaconda pixmap $f MISSING" >&2
    fi
  done
  echo "ATHER: anaconda product: $(grep product_name /etc/anaconda/product.d/ather.conf)"
  # anaconda reads the product name from .buildstamp, and its web interface draws
  # that name in its own top bar. Without this the installer says Fedora whatever
  # product.d says.
  cat > /.buildstamp <<'BSTAMP'
[Main]
Product=أثر
Version=0.5.1
BugURL=https://github.com/proahmedhafez/ather-os/issues
IsFinal=True
BSTAMP
  echo "ATHER: buildstamp product: $(grep '^Product=' /.buildstamp)"
  # and the installer's own first screen: it starts in the language anaconda is
  # told to start in, not in the session's. Run 85's install screen was the first
  # one ever photographed and it was English, with العربية (مصر) three lines down
  # the list. This is the key that decides it.
  mkdir -p /etc/anaconda
  # run 88 printed the file and the answer was there to read: the [Localization]
  # section exists and has no default_language line at all, so a sed that replaces
  # the line does nothing and the installer starts in English. The key is inserted
  # under the section when it is absent, and only replaced when it is present.
  if grep -q '^default_language' /etc/anaconda/anaconda.conf 2>/dev/null; then
    sed -i 's/^default_language.*/default_language = ar_EG.UTF-8/' /etc/anaconda/anaconda.conf
  elif grep -q '^\[Localization\]' /etc/anaconda/anaconda.conf 2>/dev/null; then
    sed -i '/^\[Localization\]/a default_language = ar_EG.UTF-8' /etc/anaconda/anaconda.conf
  else
    printf '\n[Localization]\ndefault_language = ar_EG.UTF-8\n' >> /etc/anaconda/anaconda.conf
  fi
  # run 93 wrote default_language and the installer still opened in English. The one
  # setting above it that can beat it is geolocation, which asks an IP service what
  # language this machine should be in and answers en_US for a lab address.
  sed -i 's/^use_geolocation.*/use_geolocation = False/' /etc/anaconda/anaconda.conf
  echo "ATHER: anaconda geolocation: $(grep '^use_geolocation' /etc/anaconda/anaconda.conf)"
  # printed whole, because run 86's one-line check printed an empty value and the
  # reason was not in the log
  echo "ATHER: anaconda.conf, last lines:"
  tail -6 /etc/anaconda/anaconda.conf
  # and the strings that are baked into the web interface itself. The HTML and the
  # JSON are safe to rewrite; the minified bundles are not, so they are counted and
  # printed here instead - a name this build cannot change is worth seeing in the
  # log rather than finding in a frame.
  for f in $(grep -rIl -E 'Anaconda|Fedora' /usr/share/cockpit/anaconda-webui \
             --include='*.html' --include='*.json' 2>/dev/null); do
    # One name on the screen, and it is the Arabic one: the frame run 86 showed had
    # "أثر" in one place and "Ather OS" in another.
    sed -i 's/Anaconda Installer/أثر/g; s/Anaconda/أثر/g; s/Fedora Linux/أثر/g; s/Ather OS/أثر/g' "$f"
    echo "ATHER: brand string rewritten in $f"
  done
  echo "ATHER: brand strings left in the web interface:"
  grep -rIoh -E 'Anaconda Installer|Anaconda|Fedora Linux|Test Day' \
    /usr/share/cockpit/anaconda-webui 2>/dev/null | sort | uniq -c | sort -rn | head -10
  # the page's own images: a square slot asked for a 1107x210 wordmark gives the
  # white block run 86's frame shows. The square mark goes into square slots, and
  # the log says what each file was so the next run does not guess.
  echo "ATHER: page images:"
  for f in $(find /usr/share/cockpit/anaconda-webui -maxdepth 2 \( -iname '*.svg' -o -iname '*.png' \) 2>/dev/null | head -10); do
    echo "  $f $(stat -c %s "$f") $(grep -o 'viewBox="[^"]*"' "$f" 2>/dev/null | head -1)"
  done
  if [ -f /usr/share/ather/branding/icons/on-black/ather-icon-64.png ]; then
    for f in $(find /usr/share/cockpit/anaconda-webui -maxdepth 2 \( -iname '*logo*' -o -iname '*brand*' -o -iname '*fedora*' \) 2>/dev/null); do
      case "$f" in
        *.svg) cp -f /usr/share/ather/branding/icon.svg "$f" 2>/dev/null || true ;;
        *.png) cp -f /usr/share/ather/branding/icons/on-black/ather-icon-64.png "$f" 2>/dev/null || true ;;
      esac
      echo "ATHER: page image replaced: $f"
    done
  fi
  [ -x /usr/bin/liveinst ] && echo "ATHER: liveinst present" || echo "ATHER: liveinst MISSING" >&2
  # The installer asked for a password in run 84, and the dialog it put up is in
  # English - the text comes from the action's own policy file, not from a
  # translation anyone can install. Asking the person sitting in the live session
  # for the password of that same session is a dialog with no decision in it, so it
  # is answered for them: the live user, the installer, nothing else.
  mkdir -p /etc/polkit-1/rules.d
  cat > /etc/polkit-1/rules.d/49-ather-liveinst.rules <<'PKRULE'
// the live user may start the installer without re-entering their own password
polkit.addRule(function(action, subject) {
    if (subject.user != "ahmed")
        return;
    if (action.id == "org.fedoraproject.pkexec.liveinst")
        return polkit.Result.YES;
    if (action.id == "org.freedesktop.policykit.exec" &&
        action.lookup("program") == "/usr/bin/liveinst")
        return polkit.Result.YES;
});
PKRULE
  echo "ATHER: polkit rule for liveinst: $(grep -c . /etc/polkit-1/rules.d/49-ather-liveinst.rules) lines"
else
  echo "ATHER: anaconda did not arrive" >&2
fi

# ---- the theme ---------------------------------------------------------
# The shell can only draw a theme of its own through the User Themes extension,
# and a dock that stays on screen is not stock GNOME at all. Both are installed
# here, each on its own line so a name this release does not carry costs nothing
# but its line, and both are switched on through dconf below rather than left for
# the user to find.
for p in gnome-shell-extension-user-theme gnome-shell-extension-dash-to-dock; do
  dnf -y install "$p" >/dev/null 2>&1 && echo "ATHER: extension $p" || echo "ATHER: no package $p"
done

# The theme is a package now: ather-theme carries /usr/share/themes/Ather whole,
# /etc/gtk-4.0/gtk.css, /etc/gtk-3.0/settings.ini, the session and gdm dconf keys,
# and its own %post runs dconf update. Installing it replaces the hand-written
# copies one by one; the hand path is kept only for a build without the rpm.
THEME_RPM_OK=0
if [ -f /tmp/ather-theme.rpm ]; then
  # Fedora 45 verifies signatures by default and a package built in this repo has
  # none, so --nosignature is the one thing this install needs. 0.6.0-1 also shipped
  # /etc/dconf/profile/user, which dconf owns and which stopped the install outright;
  # 0.6.0-3 dropped it, so --replacefiles is gone rather than kept as a crutch.
  if rpm -Uvh --replacepkgs --nosignature --nodeps /tmp/ather-theme.rpm >/tmp/ather-theme.log 2>&1; then
    THEME_RPM_OK=1
    echo "ATHER: ather-theme package installed: $(rpm -q --qf '%{NAME}-%{VERSION}-%{RELEASE}' ather-theme 2>/dev/null)"
  else
    echo "ATHER: the ather-theme package failed to install:" >&2
    tail -5 /tmp/ather-theme.log >&2
  fi
  rm -f /tmp/ather-theme.rpm
else
  echo "ATHER: no ather-theme rpm in the tree" >&2
fi
dconf update || true

if [ -d /usr/share/themes/Ather ]; then
  echo "ATHER: theme installed"
  if [ "$THEME_RPM_OK" != "1" ]; then
    mkdir -p /etc/gtk-4.0 /etc/gtk-3.0
    cp -f /usr/share/themes/Ather/gtk-4.0/gtk.css /etc/gtk-4.0/gtk.css
    printf '[Settings]\ngtk-theme-name=Ather\ngtk-icon-theme-name=Ather\ngtk-font-name=IBM Plex Sans Arabic 11\n' > /etc/gtk-3.0/settings.ini
    echo "ATHER: the theme was written by hand, the package was not used" >&2
  fi
  # libadwaita loads its own stylesheet at a higher priority than a user sheet, so a
  # plain rule in ours loses: measured on run 86's terminal frame the title bar is
  # (46,46,50) while this file asks for #141417. User-level !important is the one
  # weight that wins against an application sheet, so the window chrome is repeated
  # at that weight.
  if [ -f /etc/gtk-4.0/gtk.css ]; then
    cat >> /etc/gtk-4.0/gtk.css <<'GTK4IMP'

/* the window chrome, at the weight libadwaita cannot outrank */
window, window.background, .background, window.dialog {
  background-color: #0d0d0f !important;
  color: #e9e9ee !important;
}
headerbar, .titlebar, windowcontrols {
  background-color: #141417 !important;
  background-image: none !important;
  color: #e9e9ee !important;
  box-shadow: none !important;
  border-bottom: 1px solid rgba(255,255,255,0.08) !important;
  min-height: 38px;
}
headerbar:backdrop, .titlebar:backdrop {
  background-color: #101012 !important;
}
headerbar button, .titlebar button {
  background-color: transparent !important;
  background-image: none !important;
  box-shadow: none !important;
  color: #e9e9ee !important;
}
GTK4IMP
    echo "ATHER: the GTK4 chrome is repeated at !important weight"
  fi
  # A GTK3 sheet that only defines colours and rules has no base underneath it, so
  # every widget it does not name falls back to the built-in light Adwaita: run 84's
  # terminal frame has a light title bar on a dark desktop. The sheet is given the
  # dark base it was always meant to sit on, once, if it does not carry one.
  GTK3=/usr/share/themes/Ather/gtk-3.0/gtk.css
  if [ -f "$GTK3" ] && ! grep -q 'gtk-contained-dark' "$GTK3"; then
    printf '@import url("resource:///org/gtk/libgtk/theme/Adwaita/gtk-contained-dark.css");\n' | cat - "$GTK3" > /tmp/gtk3.css
    mv /tmp/gtk3.css "$GTK3"
    echo "ATHER: the GTK3 sheet got the dark Adwaita base it was missing"
  fi
  # the login screen's background is drawn by the shell theme, not by
  # org.gnome.desktop.background: run 84's greeter frame is still flat grey with the
  # gdm dconf in place. One rule on the login screen's own group puts our wallpaper
  # under it.
  SHELLCSS=/usr/share/themes/Ather/gnome-shell/gnome-shell.css
  if [ -f "$SHELLCSS" ] && ! grep -q 'login-screen' "$SHELLCSS"; then
    cat >> "$SHELLCSS" <<'LOGINCSS'

/* the login screen: the desktop's wallpaper, so the first thing a person sees of
   this system is the same surface as the last */
.login-screen {
  background-image: url("file:///usr/share/backgrounds/ather/wallpaper.png");
  background-size: cover;
  background-color: #050505;
}
LOGINCSS
    echo "ATHER: the login screen got the wallpaper"
  fi
  # The sheet changes colour and radius but leaves the shell's own geometry alone,
  # and several of shell 51's classes are not named in it at all, so the quick
  # settings panel and the lock screen still read as the stock ones. These rules
  # only fill the gaps: the same palette, the same radius family, the shell's own
  # sizes where it computes them.
  # the guard looks for our own marker, not for a selector: the packaged sheet
  # already carries .quick-settings-grid, so the first version of this guard was
  # always false and not one of these rules was ever appended
  if [ -f "$SHELLCSS" ] && ! grep -q 'ATHER-SHEET-0.5.1' "$SHELLCSS"; then
    cat >> "$SHELLCSS" <<'QS_CSS'

/* ATHER-SHEET-0.5.1 */

/* ---- the quick settings panel, shell 51's own classes ------------------ */
.quick-settings-grid { spacing: 10px; }
.quick-toggle {
  min-height: 46px;
  padding: 0 14px;
  border-radius: 14px;
}
.quick-toggle-title { font-weight: 600; font-size: 14px; }
.quick-toggle-subtitle { font-size: 12px; color: rgba(233, 233, 238, 0.62); }
.quick-toggle-icon { icon-size: 16px; }
.quick-toggle-menu {
  background-color: rgba(20, 20, 24, 0.96);
  border: 1px solid rgba(255, 255, 255, 0.09);
  border-radius: 18px;
}
.quick-settings-system-item .icon-button { border-radius: 12px; }
.quick-slider .slider-bin { padding: 2px 10px; }
.slider {
  -barlevel-height: 6px;
  -barlevel-background-color: rgba(255, 255, 255, 0.14);
  -barlevel-active-background-color: #e8e8ee;
  -slider-handle-radius: 9px;
}

/* ---- the greeter ------------------------------------------------------
   The greeter draws its own background on #lockDialogGroup, a flat #222226, and
   the user tile takes the accent for its focus ring. Both are the first thing a
   person sees of this system. */
#lockDialogGroup {
  background-image: url("file:///usr/share/backgrounds/ather/wallpaper.png");
  background-size: cover;
  background-color: #07070c;
}
.login-dialog-user-list-item,
.login-dialog-user-list-item:focus,
.login-dialog-user-list-item:hover,
.user-widget,
.user-widget:focus {
  box-shadow: none;
  border: 1px solid rgba(255, 255, 255, 0.10);
  border-radius: 18px;
  background-color: rgba(20, 20, 24, 0.55);
}
.login-dialog-user-list-item:focus .user-icon,
.user-widget:focus .user-icon {
  border: 1px solid rgba(255, 255, 255, 0.35);
  box-shadow: none;
}

/* ---- the lock screen: our surface, not a flat plate -------------------- */
.screen-shield-background {
  background-image: linear-gradient(rgba(7, 7, 12, 0.55), rgba(7, 7, 12, 0.78)),
                    url("file:///usr/share/backgrounds/ather/wallpaper.png");
  background-size: cover;
  background-color: #07070c;
}

/* ---- the lock screen: our surface, not a flat plate -------------------- */
.screen-shield-background {
  background-image: linear-gradient(rgba(7, 7, 12, 0.55), rgba(7, 7, 12, 0.78)),
                    url("file:///usr/share/backgrounds/ather/wallpaper.png");
  background-size: cover;
  background-color: #07070c;
}

/* ---- the workspace switcher above the app grid -------------------------
   Two live window previews sit between the search field and the first row of
   icons, and they push the grid down. They are not part of the grid and nothing in
   the shell's settings removes them, so they are collapsed here. If the frame still
   shows them, this rule is the first thing to drop. */
.app-grid .workspace-thumbnails,
.app-grid .workspace-thumbnails-container,
.workspace-thumbnails {
  height: 0;
  min-height: 0;
  padding: 0;
  margin: 0;
  opacity: 0;
}
QS_CSS
    echo "ATHER: sheet block appended: $(grep -c 'ATHER-SHEET-0.5.1' "$SHELLCSS") marker, sheet now $(stat -c %s "$SHELLCSS") bytes"
  fi
  # The accent IS a named colour after all, and the first attempt failed for a
  # different reason: user-theme never loads this sheet in the session, so the defines
  # were never read. Capture run 52923761520 proves it - the moment the greeter loaded
  # this sheet, its focus ring turned from (117,157,204) to (224,224,230), which is the
  # #e8e8ee the first attempt had put here. Charcoal now, as the owner asked. St draws those fills from its own accent
  # properties, -st-accent-color and -st-accent-fg-color, which come from the
  # desktop's accent setting unless a sheet declares them. So they are declared
  # here, on every node, at the top of each sheet: charcoal for the fill, white for
  # the text on it. The greeter's focus ring is the same property, so it goes grey
  # with it.
  ACCENT_DEFS='@define-color accent_bg_color #45474a;
@define-color accent_color #45474a;
@define-color accent_fg_color #ffffff;'
  # No sheet is skipped. The guard that used to sit here skipped any sheet that already
  # mentioned -st-accent-color, which is not the same question as "does it carry our
  # definitions", and a skipped sheet takes every rule below it with it. Any copy of our
  # defines is dropped first, so the file is the same on every build.
  for sheet in /usr/share/themes/Ather/gnome-shell/gnome-shell.css \
               /usr/share/themes/Ather/gtk-4.0/gtk.css \
               /usr/share/themes/Ather/gtk-3.0/gtk.css; do
    [ -f "$sheet" ] || continue
    echo "ATHER: before the accent, $sheet holds: $(grep -c 'e8e8ee' "$sheet") e8e8ee, $(grep -c 'st-accent-color' "$sheet") st-accent-color, $(grep -c 'accent_bg_color' "$sheet") accent_bg_color"
    grep -v '^@define-color accent_' "$sheet" > /tmp/sheet.tmp || true
    { printf '%s\n' "$ACCENT_DEFS"; cat /tmp/sheet.tmp; } > "$sheet" && rm -f /tmp/sheet.tmp
    echo "ATHER: accent declared at the top of $sheet"
  done
  chmod -R a+rX /usr/share/themes/Ather
  # The theme also arrives as a package, and that package is a file in the tree that is
  # only rebuilt by hand - so the installed sheet can be older than the tree it was
  # built from, and every edit to branding/theme since the last package build was going
  # nowhere. The tree's copy is put over it, always, and the log says what landed: the
  # size and hash of the installed sheet are the only way to see which one is in there.
  # /work is not mounted in this section - the previous pass proved it by reporting "no
  # theme in the tree" while the same path was read a few lines into the build - so the
  # sheet was staged in /tmp by the section that does have the tree.
  TSHEET=/tmp/ather-theme-sheet.css
  ISHEET=/usr/share/themes/Ather/gnome-shell/gnome-shell.css
  if [ -f "$TSHEET" ]; then
    echo "ATHER: theme sheet staged from the tree: $(stat -c %s "$TSHEET") bytes sha $(sha256sum "$TSHEET" | cut -c1-16) quick-toggle:checked=$(grep -c 'quick-toggle:checked' "$TSHEET")"
    echo "ATHER: theme sheet installed before:     $(stat -c %s "$ISHEET" 2>/dev/null) bytes sha $(sha256sum "$ISHEET" 2>/dev/null | cut -c1-16) quick-toggle:checked=$(grep -c 'quick-toggle:checked' "$ISHEET" 2>/dev/null)"
    cp -f "$TSHEET" "$ISHEET"
    echo "ATHER: theme sheet installed after:      $(stat -c %s "$ISHEET") bytes sha $(sha256sum "$ISHEET" | cut -c1-16) quick-toggle:checked=$(grep -c 'quick-toggle:checked' "$ISHEET")"
  else
    echo "ATHER: no theme sheet was staged, the installed one stays" >&2
  fi

  # ---- the shell's own stylesheet -----------------------------------------
  # The shell reads /usr/share/gnome-shell/gnome-shell-theme.gresource in every mode:
  # the desktop, the lock screen and the greeter. user-theme was meant to put our sheet
  # on top of it and never did - capture run 52929096005 still measured the stock
  # (111,131,150) accent on the session's checked tiles - so the gresource is rebuilt
  # here instead: the stock sheet, with our colour definitions first and our rules last.
  # Stock rules stay in place, so nothing the shell draws loses its styling.
  GRES=/usr/share/gnome-shell/gnome-shell-theme.gresource
  if [ -f "$GRES" ]; then
    command -v glib-compile-resources >/dev/null 2>&1 || dnf -y install glib2-devel >/dev/null 2>&1 || true
    if command -v glib-compile-resources >/dev/null 2>&1 && command -v gresource >/dev/null 2>&1; then
      cp -f "$GRES" "$GRES.stock"
      TW=/tmp/ather-theme
      rm -rf "$TW"
      mkdir -p "$TW/org/gnome/shell/theme"
      for p in $(gresource list "$GRES"); do
        mkdir -p "$TW$(dirname "$p")"
        gresource extract "$GRES" "$p" > "$TW$p" 2>/dev/null || true
      done
      # dark only: the image ships dark, and pasting our dark rules into the light and
      # high-contrast sheets would draw white text on a white surface if either were
      # ever selected.
      for css in gnome-shell-dark.css; do
        f="$TW/org/gnome/shell/theme/$css"
        [ -f "$f" ] || continue
        { printf '%s\n' "$ACCENT_DEFS"
          cat "$f"
          printf '\n/* ---- Ather OS ---- */\n'
          cat /usr/share/themes/Ather/gnome-shell/gnome-shell.css
        } > "$f.ather" && mv "$f.ather" "$f"
      done
      { printf '<?xml version="1.0" encoding="UTF-8"?>\n<gresources>\n'
        printf '  <gresource prefix="/org/gnome/shell/theme">\n'
        for p in $(gresource list "$GRES"); do
          printf '    <file>%s</file>\n' "${p#/org/gnome/shell/theme/}"
        done
        printf '  </gresource>\n</gresources>\n'
      } > "$TW/ather-theme.gresource.xml"
      if glib-compile-resources --sourcedir="$TW/org/gnome/shell/theme" \
           --target="$GRES" "$TW/ather-theme.gresource.xml"; then
        echo "ATHER: theme gresource replaced, $(grep -c '{' "$TW/org/gnome/shell/theme/gnome-shell-dark.css") rules"
      else
        cp -f "$GRES.stock" "$GRES"
        echo "ATHER: theme gresource FAILED, the stock one is back in place" >&2
      fi
    else
      echo "ATHER: no glib-compile-resources, the shell keeps its stock stylesheet" >&2
    fi
  fi
  # which theme actually landed: the package's shell stylesheet is not the tree's,
  # so its size and hash say whether the rpm took or the hand copy did
  echo "ATHER: shell theme on disk: $(stat -c %s /usr/share/themes/Ather/gnome-shell/gnome-shell.css 2>/dev/null) bytes sha $(sha256sum /usr/share/themes/Ather/gnome-shell/gnome-shell.css 2>/dev/null | cut -c1-16)"
  echo "ATHER: theme path used: $([ "$THEME_RPM_OK" = "1" ] && echo package || echo tree-fallback)"
  # what the package was supposed to leave, measured on disk rather than assumed
  for f in /usr/share/themes/Ather/gnome-shell/gnome-shell.css /usr/share/themes/Ather/gtk-3.0/gtk.css /usr/share/themes/Ather/index.theme /etc/gtk-4.0/gtk.css /etc/gtk-3.0/settings.ini /etc/dconf/db/local.d/00-ather-theme; do
    if [ -f "$f" ]; then echo "ATHER: theme file present: $f ($(stat -c %s "$f") bytes)"; else echo "ATHER: theme file MISSING: $f" >&2; fi
  done
else
  echo "ATHER: the theme did not arrive" >&2
fi

# ---- Ather settings -------------------------------------------------------
# As a package, because the tree's copy went stale the moment the app's owner
# fixed the network names and the switch state. The desktop entry is copied over
# gnome-control-center's so the gear in the dock opens ours, and it keeps an
# English keyword so a search for "settings" still finds it.
if [ -f /tmp/ather-settings.rpm ]; then
  if rpm -Uvh --replacepkgs --nosignature --nodeps /tmp/ather-settings.rpm >/tmp/ather-settings.log 2>&1; then
    echo "ATHER: settings package installed: $(rpm -q --qf '%{NAME}-%{VERSION}-%{RELEASE}' ather-settings 2>/dev/null)"
  else
    echo "ATHER: the settings package failed:" >&2
    tail -5 /tmp/ather-settings.log >&2
  fi
fi
# One gear, one name. The package ships os.ather.Settings.desktop and this step
# copies it over org.gnome.Settings.desktop - and the copy is what the shell shows,
# so the package's own file has to go or the grid carries the same gear twice with
# the same Arabic name. The stock gnome-control-center is hidden rather than
# removed: it is still what some deep links and the "Open settings" buttons call.
if [ -f /usr/share/applications/os.ather.Settings.desktop ]; then
  cp -a /usr/share/applications/os.ather.Settings.desktop /usr/share/applications/org.gnome.Settings.desktop
  sed -i 's/^Keywords=/Keywords=settings;system;control;إعدادات;/' /usr/share/applications/org.gnome.Settings.desktop
  rm -f /usr/share/applications/os.ather.Settings.desktop
  echo "ATHER: the gear opens our settings app, and only once"
fi
for f in /usr/share/applications/org.gnome.Settings.desktop /usr/share/applications/gnome-control-center.desktop; do
  [ -f "$f" ] || continue
  case "$f" in
    *gnome-control-center.desktop)
      grep -q '^NoDisplay=' "$f" && sed -i 's/^NoDisplay=.*/NoDisplay=true/' "$f" || sed -i '/^Name\[/i NoDisplay=true' "$f"
      echo "ATHER: the stock settings panel is hidden: $f" ;;
  esac
done
echo "ATHER: application entries named الإعدادات: $(grep -l '^Name\[ar\]=الإعدادات' /usr/share/applications/*.desktop 2>/dev/null | wc -l) (must be 1)"
echo "ATHER: settings app on disk: $(ls /usr/libexec/ather-settings 2>/dev/null | tr '\n' ' ')"

# ---- the installer's own page -------------------------------------------
# Anaconda's pixmaps are the GTK interface's, and this image ships the web one:
# run 85's install frame is cockpit blue and flat grey while our three pixmaps sit
# in /usr/share/anaconda/pixmaps at the right sizes. The page's stylesheet is the
# only surface a product may touch here, so the colours are set at the end of it,
# after every framework rule, and the frame is the judge.
# The page's stylesheet, wherever the package puts it. Run 86 printed nothing here
# because this build asked for index.css.gz and the package ships another name, so
# the page kept PatternFly's blue: the frame showed the masthead and the Next button
# at (81,162,218). The listing below is part of the step, not debugging - a stylesheet
# this build cannot find is a design that never lands.
WEBROOT=/usr/share/cockpit/anaconda-webui
echo "ATHER: installer page files:"
ls -l "$WEBROOT" 2>/dev/null | head -25
echo "ATHER: stylesheets in the page:"
find "$WEBROOT" \( -name '*.css' -o -name '*.css.gz' \) 2>/dev/null | head -10
OVER=/tmp/ather-override.css
cat > "$OVER" <<'WEBOVR'

/* ---- Ather OS: the installer's surface ----
   Everything here is a value the approved mockup already settled: the masthead and
   the steps panel are the desktop's surfaces, the primary action is a white pill
   with dark ink, and the type is the desktop's type. */
body, .pf-v6-c-page, .pf-v6-c-content, button, input, select, textarea,
.pf-v6-c-title, .pf-v6-c-form__label, .pf-v6-c-nav__link, .pf-v6-c-menu-toggle {
  font-family: "IBM Plex Sans Arabic", "Noto Sans Arabic", sans-serif !important;
}
i[class*="fa-"], .pf-v6-c-icon__content, .pf-v6-c-button__icon i {
  font-family: "Font Awesome 6 Free", "Font Awesome 6 Brands" !important;
}

/* The brand colour. PatternFly paints every primary action with it, so this one
   value decides what the Next button looks like; the mockup's Next is white with
   dark ink, and the digits on it stay dark so they read. */
:root, body, .pf-v6-theme-dark, .pf-v6-c-page {
  --pf-t--global--color--brand--default: #f4f4f5;
  --pf-t--global--color--brand--hover: #ffffff;
  --pf-t--global--color--brand--clicked: #dedee3;
  --pf-t--global--color--brand--accent--default: #f4f4f5;
  --pf-t--global--color--brand--accent--hover: #ffffff;
  --pf-t--global--color--brand--accent--clicked: #dedee3;
  --pf-t--global--text--color--on-brand--default: #101013;
  --pf-t--global--text--color--on-brand--hover: #101013;
  --pf-t--global--text--color--on-brand--clicked: #101013;
  --pf-t--global--text--color--on-brand--accent--default: #101013;
  --pf-t--global--text--color--on-brand--accent--hover: #101013;
  --pf-t--global--text--color--on-brand--accent--clicked: #101013;
  --pf-t--global--icon--color--on-brand--default: #101013;
  --pf-t--global--icon--color--on-brand--accent--default: #101013;
  --pf-t--global--background--color--primary--default: #0d0d0f;
  --pf-t--global--background--color--secondary--default: #101014;
  --pf-t--global--text--color--regular: #e9e9ee;
  --pf-t--global--border--color--default: rgba(255,255,255,0.10);
  --pf-v6-c-page__sidebar--Width: 240px;
}
.pf-v6-c-button, .pf-v6-c-button.pf-m-primary, .pf-v6-c-button.pf-m-secondary,
.pf-v6-c-button.pf-m-tertiary, .pf-v6-c-button.pf-m-control,
.pf-v6-c-button.pf-m-link {
  border-radius: 999px !important;
}
.pf-v6-c-button.pf-m-primary,
.pf-v6-c-button.pf-m-primary.pf-m-display-lg {
  background-color: #f4f4f5 !important;
  color: #101013 !important;
}
.pf-v6-c-button.pf-m-primary:hover,
.pf-v6-c-button.pf-m-primary:focus {
  background-color: #ffffff !important;
  color: #101013 !important;
}
.pf-v6-c-button.pf-m-secondary, .pf-v6-c-button.pf-m-tertiary {
  background-color: transparent !important;
  border: 1px solid rgba(255,255,255,0.22) !important;
  color: #e9e9ee !important;
}
/* "Quit" is a link button, and PatternFly paints those in the link colour: run 93's
   frame has it at (185,218,252), a blue that belongs to no part of this design. */
.pf-v6-c-button.pf-m-link, .pf-v6-c-button.pf-m-link .pf-v6-c-button__text,
.pf-v6-c-button.pf-m-link:visited {
  color: #e9e9ee !important;
}
.pf-v6-c-button.pf-m-link:hover { color: #ffffff !important; }
/* the footer's three actions, left to right: next, cancel, finish */
.pf-v6-c-wizard__footer, .pf-v6-c-form__actions, footer .pf-v6-c-action-list__group {
  flex-direction: row-reverse !important;
}

/* The approved mockup draws the installer as a card floating on the desktop:
   edges, corners, 96px of air on each side, and the desktop visible around it. Run
   104 filled the screen to the last pixel with one flat colour, which is the one
   structural difference the review found. */
html, body {
  background-color: #050506 !important;
  background-image: none !important;
}
#app, .pf-v6-c-page {
  background-color: transparent !important;
  background-image: none !important;
}
.pf-v6-c-page {
  margin: 40px 96px !important;
  height: calc(100vh - 80px) !important;
  border: 1px solid #2a2a30 !important;
  border-radius: 18px !important;
  background-color: #101013 !important;
  overflow: hidden !important;
  box-shadow: 0 24px 60px rgba(0,0,0,0.55) !important;
}
.pf-v6-c-page__main-container, .pf-v6-c-page__main,
.pf-v6-c-page__main-section, .pf-v6-c-wizard {
  background-color: #101013 !important;
  background-image: none !important;
}

/* surfaces: one shade apart, a fine light edge, no gradient anywhere */
body, .pf-v6-c-page, .pf-v6-c-page__main, .pf-v6-c-page__main-section,
.pf-v6-c-card, .pf-v6-c-panel {
  background-color: #0d0d0f !important;
  background-image: none !important;
}
.pf-v6-c-masthead, #topbar, header.pf-v6-c-masthead {
  background-color: #14141a !important;
  background-image: none !important;
  border-bottom: 1px solid rgba(255,255,255,0.09) !important;
  box-shadow: none !important;
}
.pf-v6-c-masthead__brand, .pf-v6-c-masthead .pf-v6-c-brand {
  color: #e9e9ee !important;
}
.pf-v6-c-page__sidebar, .pf-v6-c-page__sidebar-body, .pf-v6-c-page__sidebar-main,
#sidebar {
  background-color: #101014 !important;
  background-image: none !important;
  /* the edge that separates the steps from the page: 1px at brightness 77, which is
     what run 0685d6d had and run 93 lost */
  border-inline-end: 1px solid #4d4d4d !important;
  flex: 0 0 240px !important;
  max-inline-size: 240px !important;
}
.pf-v6-c-card {
  border: 1px solid rgba(255,255,255,0.08) !important;
  border-radius: 20px !important;
  box-shadow: none !important;
}
WEBOVR
PATCHED=0
for f in $(find "$WEBROOT" \( -name '*.css' -o -name '*.css.gz' \) 2>/dev/null); do
  case "$f" in
    *.css.gz)
      if gunzip -c "$f" > /tmp/one.css 2>/dev/null; then
        cat "$OVER" >> /tmp/one.css
        if gzip -9 -c /tmp/one.css > /tmp/one.css.gz 2>/dev/null; then
          cp -f /tmp/one.css.gz "$f" && PATCHED=$((PATCHED+1))
          echo "ATHER: patched $f ($(stat -c %s "$f") bytes)"
        fi
      fi ;;
    *.css)
      cat "$OVER" >> "$f" && PATCHED=$((PATCHED+1))
      echo "ATHER: patched $f ($(stat -c %s "$f") bytes)" ;;
  esac
done
echo "ATHER: installer stylesheets patched: $PATCHED"
if [ "$PATCHED" = "0" ]; then
  echo "ATHER: no stylesheet in the page was patched - the frame will be PatternFly blue" >&2
fi

# ---- Ather files ----------------------------------------------------------
# Our own file manager, as a package. It needs gtk4, webkitgtk6.0 and python3-gobject,
# which the package list already carries for the settings app. The folder icon in
# the dock opens ours: the desktop entry is copied over Nautilus's, so the thing
# people click is the thing we built.
if [ -f /tmp/ather-files.rpm ]; then
  if rpm -i --nodeps --nosignature --nodigest /tmp/ather-files.rpm >/tmp/ather-files.log 2>&1; then
    echo "ATHER: ather-files installed: $(rpm -q --qf '%{NAME}-%{VERSION}-%{RELEASE}' ather-files 2>/dev/null)"
  else
    echo "ATHER: ather-files did not install:" >&2
    tail -5 /tmp/ather-files.log >&2
  fi
  for f in /usr/bin/ather-files /usr/libexec/ather-files/ui/index.html /usr/share/applications/os.ather.Files.desktop; do
    if [ -e "$f" ]; then echo "ATHER: files app file present: $f"; else echo "ATHER: files app file MISSING: $f" >&2; fi
  done
  if [ -f /usr/share/applications/os.ather.Files.desktop ]; then
    cp -a /usr/share/applications/os.ather.Files.desktop /usr/share/applications/org.gnome.Nautilus.desktop
    echo "ATHER: the folder icon opens our file manager"
  fi
  for p in gtk4 webkitgtk6.0 python3-gobject xdg-utils; do
    rpm -q "$p" >/dev/null 2>&1 && echo "ATHER: files dependency present: $p" || echo "ATHER: files dependency MISSING: $p" >&2
  done
else
  echo "ATHER: no file manager package in the tree" >&2
fi

# ---- our icon theme ------------------------------------------------------
# The whole set from the approved sheet, installed as a real theme so every name
# we do not draw falls back to Adwaita instead of disappearing.
ICONZIP=/usr/share/ather/branding/ather-icon-theme-04.tar.gz
ICONSHA=212fbd211940411ee4e598a6b2d1927a3d5643993c63296679b4fe2ac2446577
if [ -f "$ICONZIP" ]; then
  echo "ATHER: icon archive sha256 $(sha256sum "$ICONZIP" | awk '{print $1}')"
  [ "$(sha256sum "$ICONZIP" | awk '{print $1}')" = "$ICONSHA" ] || echo "ATHER: the icon archive is not theme 04, it is installed anyway" >&2
  rm -rf /tmp/iconx && mkdir -p /tmp/iconx
  tar -xzf "$ICONZIP" -C /tmp/iconx && echo "ATHER: icon theme unpacked"
  if [ -d /tmp/iconx/Ather ]; then
    rm -rf /usr/share/icons/Ather
    cp -a /tmp/iconx/Ather /usr/share/icons/Ather
    # theme 02 draws goa-daemon-symbolic and the desktop asks for
    # org.gnome.goa-daemon-symbolic. One name, so it is an alias of the drawing
    # that exists rather than a new icon. It goes in before the cache is built,
    # or the cache is indexed without it.
    for f in $(find /usr/share/icons/Ather -name 'goa-daemon-symbolic.*' 2>/dev/null); do
      ln -sf "$(basename "$f")" "$(dirname "$f")/org.gnome.$(basename "$f")"
    done
    gtk-update-icon-cache -f -t /usr/share/icons/Ather >/dev/null 2>&1 && echo "ATHER: icon cache built"
    echo "ATHER: icon theme files: $(find /usr/share/icons/Ather -type f | wc -l)"
    # The shell recolours a symbolic icon by rewriting its fill, and st-icon-theme.c
    # writes that rule for fill only - never for stroke - so a raster, or an outline
    # drawn with stroke, keeps whatever colour is baked into the file. The theme's
    # shell icons are baked light for that reason, and these three hashes are what
    # proves the light set is the one inside the image rather than the old dark one.
    for n in 16x16/devices/network-wired-symbolic.png 16x16/status/audio-volume-high-symbolic.png scalable/devices/network-wired-symbolic.svg; do
      [ -f "/usr/share/icons/Ather/$n" ] && echo "ATHER: icon $n $(sha256sum "/usr/share/icons/Ather/$n" | cut -d' ' -f1)"
    done
  fi
  [ -f /tmp/iconx/dconf/00-ather-icons ] && install -D -m644 /tmp/iconx/dconf/00-ather-icons /etc/dconf/db/local.d/00-ather-icons
  [ -f /tmp/iconx/dconf/user-profile ] && install -D -m644 /tmp/iconx/dconf/user-profile /etc/dconf/profile/user
  # every icon name an application actually asks for, checked against our theme
  MISS=0
  for n in $(grep -h '^Icon=' /usr/share/applications/*.desktop 2>/dev/null | cut -d= -f2 | sort -u); do
    [ -z "$n" ] && continue
    case "$n" in /*) continue ;; esac
    if ! find /usr/share/icons/Ather -name "$n.*" -o -name "$n-*.*" | grep -q .; then
      echo "ATHER-ICON-MISSING $n"; MISS=$((MISS+1))
    fi
  done
  echo "ATHER: icon names not in our theme: $MISS"
else
  echo "ATHER: no icon theme archive in the tree" >&2
fi

# our marks in place of Fedora's, and the rest inherited: a half icon set of our
# own would look worse than stock icons beside our own
if [ -d /usr/share/ather/branding/icons/on-black ]; then
  for f in $(find /usr/share/icons /usr/share/pixmaps -iname '*fedora*' 2>/dev/null); do
    case "$f" in
      *.svg) cp -f /usr/share/ather/branding/logo.svg "$f" 2>/dev/null || true ;;
      *.png)
        case "$f" in
          *512*) s=512 ;; *256*) s=256 ;; *128*) s=128 ;; *64*) s=64 ;;
          *48*) s=48 ;; *32*) s=32 ;; *24*) s=24 ;; *22*) s=22 ;; *) s=16 ;;
        esac
        cp -f "/usr/share/ather/branding/icons/on-black/ather-icon-$s.png" "$f" 2>/dev/null || true ;;
    esac
  done
  echo "ATHER: fedora marks replaced: $(find /usr/share/icons /usr/share/pixmaps -iname '*fedora*' 2>/dev/null | wc -l) files"
fi

# the shell side of the theme, on by default
mkdir -p /etc/dconf/db/local.d
cat > /etc/dconf/db/local.d/10-ather-theme <<'DTH'
[org/gnome/desktop/interface]
gtk-theme='Ather'
icon-theme='Ather'
accent-color='slate'
color-scheme='prefer-dark'
clock-show-weekday=false
# the date is a label of ours in the panel's centre box, where the mockup puts it;
# the panel's own clock carries the time alone at the right
clock-show-date=false
clock-format='24h'
[org/gnome/shell]
enabled-extensions=['user-theme@gnome-shell-extensions.gcampax.github.com', 'dash-to-dock@micxgx.gmail.com']
# the approved dock starts with the brand mark, so the Ather launcher is pinned
# first; the rest is the short list the mockup shows
favorite-apps=['ather-slot.desktop', 'org.gnome.Nautilus.desktop', 'org.gnome.Calculator.desktop', 'org.gnome.Ptyxis.desktop', 'org.gnome.Calendar.desktop']
[org/gnome/shell/extensions/user-theme]
name='Ather'
[org/gnome/shell/extensions/dash-to-dock]
dock-position='BOTTOM'
extend-height=false
dock-fixed=true
autohide=false
intellihide=true
require-pressure-to-show=false
hide-delay=0
show-delay=0
icon-size=36
dash-max-icon-size=36
custom-background-color=true
background-color='rgba(16,16,20,0.66)'
transparency-mode='FIXED'
running-indicator-style='DOTS'
show-apps-at-top=false
show-trash=false
show-mounts=false
click-action='minimize-or-previews'
DTH
dconf update || true

# ---- the system says its own name ---------------------------------------
# The hostname was "fedora", which is what the prompt in a terminal reads:
# [ahmed@fedora ~]$. It is the first line of text a person types into on this
# system, so it says the system's name.
echo ather > /etc/hostname
if [ -f /etc/hosts ]; then
  sed -i 's/\bfedora\b/ather/g' /etc/hosts
fi
echo "ATHER: hostname: $(cat /etc/hostname)"
 ---------------------------------------
# The kernel's console banner, the login screen's footer and everything that reads
# os-release said "Fedora Linux 45 (Forty Five)". ID stays fedora because dnf,
# systemd and the release packages look at it, and everything a person reads says
# Ather OS.
if [ -f /usr/lib/os-release ]; then
  cat > /usr/lib/os-release <<'OSREL'
NAME="أثر"
VERSION="0.5.1"
ID=fedora
ID_LIKE="fedora"
VERSION_ID=45
VERSION_CODENAME=""
PLATFORM_ID="platform:f45"
PRETTY_NAME="أثر 0.5.1"
ANSI_COLOR="0;38;2;20;20;26"
LOGO=ather-logo
CPE_NAME="cpe:/o:ather:ather_os:0.5"
HOME_URL="https://github.com/proahmedhafez/ather-os"
DOCUMENTATION_URL="https://github.com/proahmedhafez/ather-os"
SUPPORT_URL="https://github.com/proahmedhafez/ather-os/issues"
BUG_REPORT_URL="https://github.com/proahmedhafez/ather-os/issues"
VARIANT="أثر"
VARIANT_ID=ather
OSREL
  cp -f /usr/lib/os-release /etc/os-release
  cat > /etc/issue <<'ISSUE'
أثر 0.5.1 \n \l
ISSUE
  echo "ATHER: os-release: $(grep PRETTY_NAME /etc/os-release)"
fi

# ---- the greeter wears the theme too -------------------------------------
# gdm runs the greeter as its own user with its own dconf database, so a theme
# installed for ahmed is invisible there. Run 83 photographed the greeter for the
# first time and it was stock GNOME: flat grey, no wallpaper, generic avatar. The
# greeter's own database is written here, with the wallpaper, the icon theme and
# the user-theme extension switched on for it.
mkdir -p /etc/dconf/db/gdm.d
cat > /etc/dconf/db/gdm.d/00-ather <<'DGDM'
[org/gnome/desktop/interface]
gtk-theme='Ather'
icon-theme='Ather'
font-name='IBM Plex Sans Arabic 11'
[org/gnome/desktop/background]
picture-uri='file:///usr/share/backgrounds/ather/wallpaper.png'
picture-uri-dark='file:///usr/share/backgrounds/ather/wallpaper.png'
picture-options='zoom'
primary-color='#050505'
[org/gnome/shell]
enabled-extensions=['user-theme@gnome-shell-extensions.gcampax.github.com', 'ather-widgets@ather.os']
[org/gnome/shell/extensions/user-theme]
name='Ather'
# the greeter has one keyboard layout and nothing to switch to, so it has no
# reason to carry a layout indicator in its bar
[org/gnome/desktop/input-sources]
sources=[('xkb','us')]
DGDM
if [ ! -f /etc/dconf/profile/gdm ]; then
  cat > /etc/dconf/profile/gdm <<'DGPROF'
user-db:user
system-db:gdm
DGPROF
elif ! grep -q '^system-db:gdm' /etc/dconf/profile/gdm; then
  echo 'system-db:gdm' >> /etc/dconf/profile/gdm
fi
dconf update || true
echo "ATHER: greeter theme: $(grep -c . /etc/dconf/db/gdm.d/00-ather) lines, profile $(tr '\n' ' ' < /etc/dconf/profile/gdm)"
# The greeter drew a flat (34,34,38) over 96.9% of the screen while the file, the
# profile and dconf update all looked right, so the next pass measures the compiled
# database instead of the file: dconf update's own exit code, what the gdm profile
# actually resolves the background keys to, and whether the compiled db exists.
if [ -f /etc/dconf/db/gdm.d/00-ather ]; then
  if dconf update; then echo "ATHER: dconf update: ok"; else echo "ATHER: dconf update: FAILED"; fi
  echo "ATHER: compiled gdm db: $(ls -l /etc/dconf/db/gdm 2>/dev/null | awk '{print $5}') bytes"
  echo "ATHER: gdm profile sees background: $(DCONF_PROFILE=gdm dconf read /org/gnome/desktop/background/picture-uri 2>&1)"
  echo "ATHER: gdm profile sees picture-options: $(DCONF_PROFILE=gdm dconf read /org/gnome/desktop/background/picture-options 2>&1)"
  echo "ATHER: gdm profile sees shell theme: $(DCONF_PROFILE=gdm dconf read /org/gnome/shell/extensions/user-theme/name 2>&1)"
  echo "ATHER: gdm profile sees extensions: $(DCONF_PROFILE=gdm dconf read /org/gnome/shell/enabled-extensions 2>&1)"
fi

# ---- nothing in English at first sight -----------------------------------
# A notification banner in English over an Arabic desktop is the first thing a
# person sees on this system, and it is not ours to translate: gnome-software's
# update monitor builds that string, and the Arabic catalogue does not carry it.
# So the update monitor does not run. allow-updates is the key its own source
# checks before it looks for updates at all; download-updates and its notify key
# stop the download side. The store can still install and update on demand.
cat > /etc/dconf/db/local.d/20-ather-quiet <<'DQUIET'
[org/gnome/desktop/interface]
clock-format='24h'

[org/gnome/software]
allow-updates=false
download-updates=false
download-updates-notify=false
DQUIET
dconf update || true
echo "ATHER: update banner off: $(grep -c . /etc/dconf/db/local.d/20-ather-quiet) lines written"

# ---- blur ---------------------------------------------------------------
# Real blur behind the shell's surfaces is not something a stylesheet can do: it
# needs a compositor effect, which lives in Blur my Shell. It is fetched here and
# left enabled, and the VM is the judge: if the shell comes up clean and the blur
# is visible in a capture it stays, and if it does not it comes out and the panels
# are translucent without blur. Every step is guarded, so a fetch that fails
# leaves a build with no blur rather than a build that fails.
BMS=/usr/share/gnome-shell/extensions/blur-my-shell@aunetx
BMSZIP=/usr/share/ather/branding/blur-my-shell-v81.zip
if [ -f "$BMSZIP" ]; then
  BMS_SHA=$(sha256sum "$BMSZIP" | awk '{print $1}')
  echo "ATHER: blur archive sha256 $BMS_SHA"
  if [ "$BMS_SHA" = "5a6d33791c03b43ec461d6b461ee39d84ee8d51c39074068edfd8c8cd8c45bde" ]; then
    mkdir -p "$BMS"
    if command -v unzip >/dev/null 2>&1; then
      unzip -oq "$BMSZIP" -d "$BMS" && echo "ATHER: blur v81 installed from the repository" || echo "ATHER: blur unzip failed"
    else
      echo "ATHER: no unzip in the image"
    fi
  else
    echo "ATHER: blur archive is not v81, refusing it" >&2
  fi
else
  echo "ATHER: no blur archive in the tree"
fi
[ -f "$BMS/metadata.json" ] && echo "ATHER: blur metadata: $(head -c 300 "$BMS/metadata.json")" || echo "ATHER: blur has no metadata"
# an extension that ships schemas has to have them compiled, or it fails at enable
# with "Failed to open gschemas.compiled" and the shell silently carries on
if [ -d "$BMS/schemas" ]; then
  glib-compile-schemas "$BMS/schemas" && echo "ATHER: blur schemas compiled" || echo "ATHER: blur schema compile failed"
fi
if [ -f "$BMS/metadata.json" ]; then
  sed -i "s/^enabled-extensions=.*/enabled-extensions=['user-theme@gnome-shell-extensions.gcampax.github.com', 'dash-to-dock@micxgx.gmail.com', 'blur-my-shell@aunetx']/" /etc/dconf/db/local.d/10-ather-theme
  dconf update || true
fi

# ---- the dock -----------------------------------------------------------
# The dock was enabled, configured and drawn nowhere, at any position. The reason
# is not the theme and not the settings: Fedora 45 packages dash-to-dock 105, whose
# metadata stops at shell 50, and this image runs gnome-shell 51, so the shell
# refuses it and the extension never loads. Upstream 111 is the release that names
# 51. It replaces the packaged copy whole (a mix of 105 and 111 files is worse than
# either), its schema is compiled into both its own directory and the system
# schemas, and the build prints the shell version beside the extension's own
# declared versions so the next capture is the judge.
DTD=/usr/share/gnome-shell/extensions/dash-to-dock@micxgx.gmail.com
DTDZIP=/usr/share/ather/branding/dash-to-dock-v111.zip
echo "ATHER: gnome-shell $(gnome-shell --version 2>&1)"
if [ -f "$DTDZIP" ]; then
  DTD_SHA=$(sha256sum "$DTDZIP" | awk '{print $1}')
  echo "ATHER: dock archive sha256 $DTD_SHA"
  if [ "$DTD_SHA" = "570c4f6ffffee71c13c6f97bc3beddf0f0edc3d0cef01dbc79473ffa3b2c92fb" ]; then
    rm -rf "$DTD"
    mkdir -p "$DTD"
    if command -v unzip >/dev/null 2>&1; then
      unzip -oq "$DTDZIP" -d "$DTD" && echo "ATHER: dock v111 installed from the repository" || echo "ATHER: dock unzip failed"
    else
      echo "ATHER: no unzip in the image"
    fi
    # the shell reads system extensions as the logged-in user, and unzip keeps the
    # modes the archive stored: metadata.json came out unreadable to anyone but
    # root, so the shell said "Failed to load metadata.json: Permission denied"
    # and the extension never loaded. Both modes are printed so the log carries
    # the measurement rather than the intention.
    if [ -f "$DTD/metadata.json" ]; then
      echo "ATHER: dock metadata mode as unpacked: $(stat -c %a "$DTD/metadata.json"), directory $(stat -c %a "$DTD")"
      chmod -R a+rX "$DTD"
      echo "ATHER: dock metadata mode after chmod: $(stat -c %a "$DTD/metadata.json"), directory $(stat -c %a "$DTD")"
      command -v restorecon >/dev/null 2>&1 && restorecon -R "$DTD" >/dev/null 2>&1 || true
    fi
  else
    echo "ATHER: dock archive is not v111, refusing it" >&2
  fi
else
  echo "ATHER: no dock archive in the tree"
fi
if [ -d "$DTD/schemas" ]; then
  glib-compile-schemas "$DTD/schemas" && echo "ATHER: dock schemas compiled" || echo "ATHER: dock schema compile failed"
  cp -f "$DTD/schemas/org.gnome.shell.extensions.dash-to-dock.gschema.xml" /usr/share/glib-2.0/schemas/ 2>/dev/null || true
  glib-compile-schemas /usr/share/glib-2.0/schemas && echo "ATHER: system schemas recompiled" || echo "ATHER: system schema compile failed"
fi
echo "ATHER: dock declares: $(grep -A9 'shell-version' "$DTD/metadata.json" 2>/dev/null | tr -d ' \n')"

# ---- the two cards on the desktop -----------------------------------------
# The approved desktop has a memory card on the left and a clock on the right, and
# stock GNOME has neither: they are shell actors, so they come from an extension of
# our own. It is installed here, made readable to the user the shell runs as, and
# switched on in the same dconf file as everything else.
WID=/usr/share/gnome-shell/extensions/ather-widgets@ather.os
WIDSRC=/usr/share/ather/branding/extensions/ather-widgets
if [ -d "$WIDSRC" ]; then
  rm -rf "$WID"
  mkdir -p "$WID"
  cp -a "$WIDSRC"/. "$WID"/
  chmod -R a+rX "$WID"
  echo "ATHER: widgets installed: $(ls "$WID" | tr '\n' ' ')"
  # which build of the extension actually went in: a frame can only be read against
  # the code that drew it, and two builds in a row reported behaviour their source
  # does not contain
  echo "ATHER: widgets extension.js $(stat -c %s "$WID/extension.js") bytes sha $(sha256sum "$WID/extension.js" | cut -c1-16)"
  # the bar and dock timings are gsettings keys, so the schema has to be compiled
  # into the system schemas or getSettings() finds nothing at all
  if [ -d "$WID/schemas" ]; then
    glib-compile-schemas "$WID/schemas" && echo "ATHER: widget schemas compiled" || echo "ATHER: widget schema compile failed"
    cp -f "$WID/schemas/org.gnome.shell.extensions.ather.shell.gschema.xml" /usr/share/glib-2.0/schemas/ 2>/dev/null || true
    glib-compile-schemas /usr/share/glib-2.0/schemas && echo "ATHER: system schemas recompiled with ours" || echo "ATHER: system schema compile failed"
  fi
  sed -i "s/^enabled-extensions=.*/enabled-extensions=['user-theme@gnome-shell-extensions.gcampax.github.com', 'dash-to-dock@micxgx.gmail.com', 'blur-my-shell@aunetx', 'ather-widgets@ather.os', 'ather-lock-clock@ather.os']/" /etc/dconf/db/local.d/10-ather-theme
  dconf update || true
  echo "ATHER: enabled extensions now $(grep '^enabled-extensions' /etc/dconf/db/local.d/10-ather-theme)"
else
  echo "ATHER: no widget extension in the tree" >&2
fi

# ---- the lock screen's clock and date -------------------------------------
# GLib formats both of them - the time through the shell's wall clock, the date
# through a C format string - and GLib localises names, never digits. On an Arabic
# desktop the bar reads ٢٢:٣٧ and the lock screen under it reads 22:37. This
# extension rewrites those two labels. It reaches into the shell's own unlock
# dialog, which is why it is a separate extension and a separate commit: deleting
# one uuid from enabled-extensions is the whole rollback.
LCK=/usr/share/gnome-shell/extensions/ather-lock-clock@ather.os
LCKSRC=/usr/share/ather/branding/extensions/ather-lock-clock
if [ -d "$LCKSRC" ]; then
  rm -rf "$LCK"
  mkdir -p "$LCK"
  cp -a "$LCKSRC"/. "$LCK"/
  chmod -R a+rX "$LCK"
  echo "ATHER: lock clock installed: $(ls "$LCK" | tr '\n' ' ')"
  echo "ATHER: lock clock extension.js $(stat -c %s "$LCK/extension.js") bytes sha $(sha256sum "$LCK/extension.js" | cut -c1-16)"
else
  echo "ATHER: no lock clock extension in the tree" >&2
fi

# One place owns the enabled list, last, so a block above can never leave an
# extension out because of the order it ran in. All four are named here whatever
# happened earlier, and the list is read back from disk afterwards rather than
# reported from the intention.
ENABLED="['user-theme@gnome-shell-extensions.gcampax.github.com', 'dash-to-dock@micxgx.gmail.com', 'blur-my-shell@aunetx', 'ather-widgets@ather.os', 'ather-lock-clock@ather.os']"
sed -i "s|^enabled-extensions=.*|enabled-extensions=$ENABLED|" /etc/dconf/db/local.d/10-ather-theme
# ---- the installer's two words -------------------------------------------
# anaconda's Arabic catalogue translates Quit as "أنه", which is not a word, and
# Back as "ارجع" where the mockup says "إلغاء". The catalogue is edited where it
# lives: msgunfmt, replace the two msgstrs, msgfmt back. gettext is in the package
# list for exactly this.
ANAMO=/usr/share/locale/ar/LC_MESSAGES/anaconda.mo
if [ -f "$ANAMO" ] && command -v msgunfmt >/dev/null 2>&1 && command -v msgfmt >/dev/null 2>&1; then
  if msgunfmt "$ANAMO" > /tmp/anaconda-ar.po 2>/dev/null; then
    python3 - <<'PYPO' 2>/dev/null || sed -i 's/^msgstr "أنه"$/msgstr "إنهاء"/; s/^msgstr "ارجع"$/msgstr "إلغاء"/' /tmp/anaconda-ar.po
import re
p = '/tmp/anaconda-ar.po'
s = open(p, encoding='utf-8').read()
s = re.sub(r'(?m)^(msgid "Quit"\n)msgstr ".*"$', r'\1msgstr "إنهاء"', s)
s = re.sub(r'(?m)^(msgid "Back"\n)msgstr ".*"$', r'\1msgstr "إلغاء"', s)
open(p, 'w', encoding='utf-8').write(s)
PYPO
    if msgfmt -o /tmp/anaconda-ar.mo /tmp/anaconda-ar.po 2>/dev/null; then
      cp -f /tmp/anaconda-ar.mo "$ANAMO"
      echo "ATHER: the installer's words: $(msgunfmt "$ANAMO" 2>/dev/null | grep -A1 -E '^msgid \"(Quit|Back)\"' | tr '\n' ' ')"
    else
      echo "ATHER: the installer's catalogue did not compile - the words stay as they are" >&2
    fi
  fi
else
  echo "ATHER: no Arabic anaconda catalogue or no gettext - the words stay as they are" >&2
fi

# ---- the names that are ours to give --------------------------------------
# Run 88's app grid still said "Utilities" under the folder while every other
# name on the screen was Arabic. That word is not in gnome-shell.mo: a folder's
# name comes from a .directory file, and this is that file. The scanner is the
# same story one level down - its Arabic name was cut to "ماسح المس..." in the
# grid, so it is given the short word the word list already settled on.
install -d /usr/share/desktop-directories
cat > /usr/share/desktop-directories/gnome-utilities.directory <<'UTILDIR'
[Desktop Entry]
Type=Directory
Name=الأدوات
Name[ar]=الأدوات
Comment=Utilities
Comment[ar]=أدوات النظام
Icon=applications-utilities
UTILDIR
# the id the shell asks for is "Utilities"; the file it finds is whichever of these
# the package shipped, and this build does not get to be sure which one that is, so
# both names carry the same entry and the listing below says what was there before
cp -f /usr/share/desktop-directories/gnome-utilities.directory /usr/share/desktop-directories/Utilities.directory
# The .directory file was written twice and the grid still said "Utilities", so the
# name is set where the shell keeps app folders: org.gnome.desktop.app-folders. The
# .directory file stays for anything that reads the XDG way.
cat > /etc/dconf/db/local.d/05-ather-app-folders <<'FOLDERS'
[org/gnome/desktop/app-folders]
folder-children=['Utilities']

[org/gnome/desktop/app-folders/folders/Utilities]
name='الأدوات'
categories=['X-GNOME-Utilities']
FOLDERS
echo "ATHER: the Utilities folder name: $(grep -m1 '^Name\[ar\]=' /usr/share/desktop-directories/gnome-utilities.directory), dconf: $(grep -m1 '^name=' /etc/dconf/db/local.d/05-ather-app-folders)"
echo "ATHER: directory files before this build: $(ls /usr/share/desktop-directories 2>/dev/null | wc -l) entries"
ls /usr/share/desktop-directories 2>/dev/null | grep -i -E 'utilit|gnome' | head -5
# A name that is cut with an ellipsis in the grid is a name that does not fit: the
# tile is 96px wide and Arabic needs fewer letters than the catalogue's wording.
# Each of these is the short word the word list already settled on, not a new one.
short_name() {
  f="$1"; name="$2"
  [ -f "$f" ] || return 0
  if grep -q '^Name\[ar\]=' "$f"; then
    sed -i "s/^Name\[ar\]=.*/Name[ar]=$name/" "$f"
  else
    sed -i "/^Name=/a Name[ar]=$name" "$f"
  fi
  echo "ATHER: name in $(basename "$f"): $(grep -m1 '^Name\[ar\]=' "$f")"
}
short_name /usr/share/applications/org.gnome.SimpleScan.desktop الماسح
short_name /usr/share/applications/simple-scan.desktop الماسح
short_name /usr/share/applications/org.gnome.TextEditor.desktop محرر
short_name /usr/share/applications/gnome-text-editor.desktop محرر
short_name /usr/share/applications/org.gnome.Terminal.desktop الطرفية
short_name /usr/share/applications/org.gnome.Ptyxis.desktop الطرفية
short_name /usr/share/applications/org.gnome.Snapshot.desktop الكاميرا
short_name /usr/share/applications/snapshot.desktop الكاميرا
short_name /usr/share/applications/org.gnome.Contacts.desktop الأشخاص
short_name /usr/share/applications/gnome-contacts.desktop الأشخاص
# the rest of the word list, approved one by one: each was a clipped, machine-cut
# or wrong Arabic name in the grid. Latin brand names are left alone on purpose -
# "Firefox" is a brand, not a translation.
short_name /usr/share/applications/org.gnome.Tour.desktop جولة تعريفية
short_name /usr/share/applications/org.gnome.TextEditor.desktop محرر
short_name /usr/share/applications/org.gnome.Software.desktop البرمجيات
short_name /usr/share/applications/org.gnome.SimpleScan.desktop الماسح
short_name /usr/share/applications/org.gnome.SystemMonitor.desktop المراقب
short_name /usr/share/applications/org.gnome.Logs.desktop السجلات
short_name /usr/share/applications/org.gnome.Decibels.desktop الصوتيات
short_name /usr/share/applications/org.gnome.Showtime.desktop الفيديوهات
short_name /usr/share/applications/org.gnome.Connections.desktop الاتصالات
short_name /usr/share/applications/org.gnome.ColorProfileViewer.desktop ملفات الألوان
# the tile is about eleven characters wide, and a name that does not fit is drawn
# with an ellipsis, which is what made the grid look broken: seven clipped names in
# one screen. These are the long ones, shortened before a frame has to say so.
short_name /usr/share/applications/org.gnome.Papers.desktop المستندات
short_name /usr/share/applications/org.gnome.baobab.desktop التخزين
short_name /usr/share/applications/org.freedesktop.MalcontentControl.desktop الرقابة
# two entries in the grid are not applications a person launches: a media-server
# preferences dialog and a second copy of the system monitor. Hidden, not removed.
hide_entry() {
  f="$1"
  [ -f "$f" ] || return 0
  if grep -q '^NoDisplay=' "$f"; then
    sed -i 's/^NoDisplay=.*/NoDisplay=true/' "$f"
  else
    sed -i '/^\[Desktop Entry\]/a NoDisplay=true' "$f"
  fi
  echo "ATHER: hidden from the grid: $(basename "$f")"
}
hide_entry /usr/share/applications/rygel-preferences.desktop
# a character map and a font manager side by side read as two font apps: the map is
# for people who need a code point, the font manager is the one a person opens
hide_entry /usr/share/applications/org.gnome.Characters.desktop
hide_entry /usr/share/applications/gnome-system-monitor-kde.desktop

# ---- the keyboard and the surfaces that still read as the distribution -----
# Measured on the shipped image: /etc/X11/xorg.conf.d was empty and no dconf key
# named an input source, so the desktop session had no Arabic layout at all while
# the console keymap was ara. An Arabic system you cannot type Arabic on. Both
# layouts are named here, Arabic first, and the console gets the Latin map so a
# rescue shell can be typed on an ordinary keyboard.
install -d /etc/X11/xorg.conf.d
cat > /etc/X11/xorg.conf.d/00-keyboard.conf <<'KBD'
Section "InputClass"
    Identifier "system-keyboard"
    MatchIsKeyboard "on"
    Option "XkbLayout" "ara,us"
EndSection
KBD
install -d /etc/dconf/db/local.d
cat > /etc/dconf/db/local.d/15-ather-input-sources <<'INPUTSRC'
[org/gnome/desktop/input-sources]
sources=[('xkb','ara'),('xkb','us')]
mru-sources=[('xkb','ara'),('xkb','us')]
INPUTSRC
# the lock screen has a background of its own and it is not
# org.gnome.desktop.background: nothing ever set it, so the lock screen fell back
# to the distribution's picture while the desktop showed ours.
cat > /etc/dconf/db/local.d/16-ather-lock-background <<'LOCKBG'
[org/gnome/desktop/screensaver]
picture-uri='file:///usr/share/backgrounds/ather/wallpaper.png'
picture-uri-dark='file:///usr/share/backgrounds/ather/wallpaper.png'
LOCKBG
# the top-left corner opens the overview on a stray move, which reads as the whole
# screen lifting for no reason. The overview stays where it is - on Super - and the
# corner stops being a trigger.
cat > /etc/dconf/db/local.d/17-ather-hot-corner <<'HOTC'
[org/gnome/desktop/interface]
enable-hot-corners=false
HOTC
# the dock hid itself whenever a window came near and slid back on the next move:
# it stays put, with no autohide and no intellihide, which is what a dock that is
# part of the desktop does.
if [ -f /etc/dconf/db/local.d/10-ather-theme ]; then
  sed -i 's/^intellihide=.*/intellihide=false/' /etc/dconf/db/local.d/10-ather-theme
  sed -i 's/^autohide=.*/autohide=false/' /etc/dconf/db/local.d/10-ather-theme
  echo "ATHER: dock intellihide/autohide: $(grep -E '^(intellihide|autohide)=' /etc/dconf/db/local.d/10-ather-theme | tr '\n' ' ')"
fi
echo "ATHER: x11 layout: $(grep -m1 XkbLayout /etc/X11/xorg.conf.d/00-keyboard.conf | tr -s ' ')"
echo "ATHER: input sources: $(grep -m1 '^sources' /etc/dconf/db/local.d/15-ather-input-sources)"
echo "ATHER: lock background: $(grep -m1 '^picture-uri=' /etc/dconf/db/local.d/16-ather-lock-background)"

# ---- the icon theme -------------------------------------------------------
# 146 names across seven sizes, installed as the theme the session asks for. The
# count is read back from disk: a theme with an index.theme and no icons looks
# exactly like a theme that works until the dock is photographed.
if [ -f /tmp/ather-icon-theme.tar.gz ]; then
  rm -rf /tmp/ather-icons && mkdir -p /tmp/ather-icons
  if tar -xzf /tmp/ather-icon-theme.tar.gz -C /tmp/ather-icons 2>/tmp/icons-untar.log; then
    install -d /usr/share/icons/Ather
    cp -a /tmp/ather-icons/Ather/. /usr/share/icons/Ather/
    gtk-update-icon-cache -f -t /usr/share/icons/Ather >/dev/null 2>&1 || true
    install -d /etc/dconf/db/local.d /etc/dconf/profile
    install -m 644 /tmp/ather-icons/dconf/00-ather-icons /etc/dconf/db/local.d/00-ather-icons
    install -m 644 /tmp/ather-icons/dconf/user-profile /etc/dconf/profile/user
    echo "ATHER: icon theme installed: $(ls /usr/share/icons/Ather | wc -l) entries, Name=$(grep -m1 '^Name=' /usr/share/icons/Ather/index.theme | cut -d= -f2)"
    # this block runs after the earlier one and copies over the same paths, so the
    # hashes are printed here as well: they are the only thing that says which set of
    # files the image ended up with.
    for n in 16x16/devices/network-wired-symbolic.png 16x16/status/audio-volume-high-symbolic.png scalable/devices/network-wired-symbolic.svg; do
      [ -f "/usr/share/icons/Ather/$n" ] && echo "ATHER: icon final $n $(sha256sum "/usr/share/icons/Ather/$n" | cut -d' ' -f1)"
    done
    echo "ATHER: icons in the theme: $(find /usr/share/icons/Ather -name '*.png' -o -name '*.svg' | wc -l) files"
    echo "ATHER: icon theme key: $(grep icon-theme /etc/dconf/db/local.d/00-ather-icons)"
  else
    echo "ATHER: the icon theme would not unpack" >&2
    tail -3 /tmp/icons-untar.log >&2
  fi
else
  echo "ATHER: no icon theme archive in the image" >&2
fi
dconf update || true
echo "ATHER: enabled-extensions in dconf: $(grep '^enabled-extensions' /etc/dconf/db/local.d/10-ather-theme)"
for e in user-theme@gnome-shell-extensions.gcampax.github.com dash-to-dock@micxgx.gmail.com blur-my-shell@aunetx ather-widgets@ather.os; do
  if [ -d "/usr/share/gnome-shell/extensions/$e" ]; then
    echo "ATHER: extension on disk: $e ($(stat -c %a "/usr/share/gnome-shell/extensions/$e/metadata.json" 2>/dev/null) metadata)"
  else
    echo "ATHER: extension MISSING from disk: $e" >&2
  fi
done

# ---- our own Arabic words in the catalogues -------------------------------
# The GNOME team's Arabic catalogue has no entry at all for a handful of strings
# the shell and the control centre draw, so those lines come out English on an
# Arabic desktop. Our own .po carries the approved words; it is merged into the
# installed catalogue here, and the ones that are still missing are printed so the
# next pass works from a list instead of from a screenshot.
LOCPO=/usr/share/ather/branding/locale/ather-ar.po
if [ -f "$LOCPO" ]; then
  command -v msgfmt >/dev/null 2>&1 || dnf -y install gettext >/dev/null 2>&1 || true
  if command -v msgfmt >/dev/null 2>&1; then
    for dom in gnome-shell gnome-control-center; do
      MO=/usr/share/locale/ar/LC_MESSAGES/$dom.mo
      [ -f "$MO" ] || continue
      msgunfmt "$MO" > /tmp/$dom.po 2>/dev/null || continue
      msgcat --use-first "$LOCPO" /tmp/$dom.po -o /tmp/$dom-merged.po 2>/dev/null || continue
      if msgfmt -o "$MO" /tmp/$dom-merged.po 2>/dev/null; then
        echo "ATHER: merged our words into $dom.mo"
      else
        echo "ATHER: could not merge into $dom.mo" >&2
      fi
    done
    # libnm and NetworkManager ship no Arabic in this image at all, and the quick
    # settings network tile asks libnm for the device's type description, so it reads
    # "Wired" while Settings already says «سلكي». The lang package is tried first
    # because it carries the whole catalogue; when it is not there, both domains are
    # built from our own file, and merged into them when a catalogue does exist.
    dnf -y install NetworkManager-lang >/dev/null 2>&1 &&
      echo "ATHER: NetworkManager-lang installed" ||
      echo "ATHER: no package NetworkManager-lang, building the two catalogues ourselves"
    NPO=/usr/share/ather/branding/locale/ather-network-ar.po
    if [ -f "$NPO" ]; then
      mkdir -p /usr/share/locale/ar/LC_MESSAGES
      for dom in libnm NetworkManager; do
        MO=/usr/share/locale/ar/LC_MESSAGES/$dom.mo
        if [ -f "$MO" ]; then
          msgunfmt "$MO" > /tmp/$dom.po 2>/dev/null || continue
          msgcat --use-first "$NPO" /tmp/$dom.po -o /tmp/$dom-merged.po 2>/dev/null || continue
          msgfmt -o "$MO" /tmp/$dom-merged.po 2>/dev/null &&
            echo "ATHER: merged our words into $dom.mo" ||
            echo "ATHER: could not merge into $dom.mo" >&2
        else
          msgfmt -o "$MO" "$NPO" 2>/dev/null &&
            echo "ATHER: $dom.mo built from our file: $(stat -c %s "$MO") bytes" ||
            echo "ATHER: $dom.mo would not compile" >&2
        fi
      done
    fi
    # ptyxis ships no Arabic at all, so its catalogue is ours from nothing
    PPO=/usr/share/ather/branding/locale/ather-ptyxis-ar.po
    if [ -f "$PPO" ]; then
      mkdir -p /usr/share/locale/ar/LC_MESSAGES
      if msgfmt -o /usr/share/locale/ar/LC_MESSAGES/ptyxis.mo "$PPO" 2>/dev/null; then
        echo "ATHER: ptyxis catalogue built: $(stat -c %s /usr/share/locale/ar/LC_MESSAGES/ptyxis.mo) bytes"
      else
        echo "ATHER: the ptyxis catalogue would not compile" >&2
      fi
    fi
    # the strings this release still draws in English, by name
    echo "ATHER: still untranslated in gnome-shell:"
    msgattrib --untranslated /tmp/gnome-shell.po 2>/dev/null | grep '^msgid' | head -20
  else
    echo "ATHER: gettext is not in this image, the words were not merged" >&2
  fi
fi
# the terminal's own name, which is the string the dock and the app grid draw
for f in /usr/share/applications/*ptyxis*.desktop /usr/share/applications/*gnome-terminal*.desktop; do
  [ -f "$f" ] || continue
  grep -q '^Name\[ar\]=' "$f" || sed -i '/^Name=/a Name[ar]=الطرفية' "$f"
  echo "ATHER: $(basename "$f") name in Arabic: $(grep '^Name\[ar\]=' "$f")"
done

# ---- Arabic has to reach the strings that are actually drawn. The locale was set and
# the clock came up Arabic while every window still spoke English: the langpacks
# meta package does not pull the per-package translations for the desktop stack.
# Each one is installed on its own so a name that does not exist in this release
# costs nothing but its own line.
for p in glib2 gtk3 gtk4 gnome-shell mutter gdm gnome-session gnome-desktop4 \
         gnome-control-center gnome-shell-extensions nautilus gnome-terminal \
         gnome-software gnome-settings-daemon gnome-text-editor gnome-calculator \
         xdg-desktop-portal-gnome flatpak gvfs libadwaita; do
  dnf -y install "$p-lang" >/dev/null 2>&1 && echo "ATHER: lang $p" || echo "ATHER: no lang pack for $p"
done
echo "ATHER: arabic catalogues: $(ls /usr/share/locale/ar/LC_MESSAGES/ 2>/dev/null | wc -l) files"
ls -l /usr/share/locale/ar/LC_MESSAGES/gtk40.mo /usr/share/locale/ar/LC_MESSAGES/glib20.mo /usr/share/locale/ar/LC_MESSAGES/gnome-shell.mo 2>&1 | tail -4

# plymouth has to be in the initramfs by name, with its script plugin and the
# theme's own directory: the last image installed the theme and still booted
# Fedora's stock spinner, which means the theme never got inside.
#
# The theme is written as the daemon's own default too, not only through
# plymouth-set-default-theme. A theme that fails to load is never reported on
# screen: plymouth silently draws its built-in splash instead, which is how a
# fully installed theme still produced a Fedora boot screen.
mkdir -p /etc/plymouth
cat > /etc/plymouth/plymouthd.conf <<'PLYCONF'
[Daemon]
Theme=ather
ShowDelay=0
DeviceTimeout=8
PLYCONF
if [ -f /usr/share/plymouth/plymouthd.defaults ]; then
  sed -i 's/^Theme=.*/Theme=ather/' /usr/share/plymouth/plymouthd.defaults || true
fi
echo "ATHER: plymouth defaults:"; head -5 /usr/share/plymouth/plymouthd.defaults 2>&1
PLUG=$(ls /usr/lib64/plymouth/script.so /usr/lib/plymouth/script.so 2>/dev/null | head -1)
# Before the first dracut run, not after it: the file was written below this point,
# so the initramfs this script builds never saw it, and neither did any later one that
# read the same configuration.
mkdir -p /etc/dracut.conf.d
THEME_FILES=$(find /usr/share/plymouth/themes/ather -type f | tr '\n' ' ')
{
  echo 'add_dracutmodules+=" plymouth "'
  echo "install_items+=\" /etc/plymouth/plymouthd.conf $THEME_FILES \""
} > /etc/dracut.conf.d/99-ather-plymouth.conf
echo "ATHER: dracut plymouth conf:"; cat /etc/dracut.conf.d/99-ather-plymouth.conf

dracut --force --no-hostonly --omit "resume" \
       --add "dmsquash-live livenet pollcdrom plymouth" \
       --install "/usr/share/plymouth/themes/ather${PLUG:+ $PLUG}" \
       "/boot/initramfs-${KV}.img" "$KV"
ls -l "/boot/initramfs-${KV}.img" /boot/vmlinuz-* || true
echo "ATHER: plymouth config:"; cat /etc/plymouth/plymouthd.conf 2>&1
echo "ATHER: theme inside the initramfs:"
lsinitrd "/boot/initramfs-${KV}.img" 2>/dev/null | grep -E "plymouth/themes/ather|plymouth/script.so|plymouthd.conf" | head -20
echo "ATHER: theme files inside: $(lsinitrd "/boot/initramfs-${KV}.img" 2>/dev/null | grep -c "plymouth/themes/ather")"

echo "ATHER: translations inside gtk4: $(rpm -ql gtk4 2>/dev/null | grep -c '/usr/share/locale')"
echo "ATHER: locale dirs: $(ls /usr/share/locale 2>/dev/null | wc -l)"; ls /usr/share/locale 2>/dev/null | head -8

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

# ---- the greeter, for the one capture nobody has made ---------------------
# This image logs in by itself, which is right for live media and is exactly why
# gdm's own login screen has never been photographed. The lab boots the same ISO a
# second time with the serial ATHER-LAB-GREETER, and on that machine only,
# autologin is switched off before gdm starts so the greeter is what the screen
# shows. The main pass keeps the serial ATHER-LAB and logs in as it always did. A
# real machine never runs this: the first thing the script does is check the
# serial.
cat > /usr/libexec/ather-lab-greeter <<'LABG'
#!/bin/sh
[ "$(cat /sys/class/dmi/id/product_serial 2>/dev/null)" = "ATHER-LAB-GREETER" ] || exit 0
[ -f /etc/gdm/custom.conf ] || exit 0
sed -i 's/^AutomaticLoginEnable=.*/AutomaticLoginEnable=False/' /etc/gdm/custom.conf
sed -i '/^AutomaticLogin=/d' /etc/gdm/custom.conf
echo "ATHER-LAB: autologin off, gdm shows the greeter"
LABG
chmod 755 /usr/libexec/ather-lab-greeter
cat > /etc/systemd/system/ather-lab-greeter.service <<'LABU'
[Unit]
Description=Ather lab: show gdm's greeter instead of logging in
DefaultDependencies=no
After=local-fs.target
Before=gdm.service
[Service]
Type=oneshot
ExecStart=/usr/libexec/ather-lab-greeter
[Install]
WantedBy=basic.target
LABU
systemctl enable ather-lab-greeter.service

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
# The account's display name, not its login name: the greeter, the logout dialog and
# the user menu all draw RealName, and they were drawing "ahmed" in Latin inside an
# Arabic sentence. The login name stays ahmed, which is what the shell, the paths and
# the password prompt use. The owner's own mark stays Latin everywhere else.
usermod -c 'أحمد' ahmed || true
mkdir -p /home/ahmed
if [ -z "$(ls -A /home/ahmed 2>/dev/null)" ]; then
  cp -a /etc/skel/. /home/ahmed/ 2>/dev/null || true
fi
chown -R ahmed:ahmed /home/ahmed
touch /var/lib/gnome-initial-setup-done
# the greeter draws a stock silhouette for a user with no icon. The account gets
# our mark instead, which is the first thing a person sees of this system.
install -d /var/lib/AccountsService/users
if [ -f /var/lib/AccountsService/users/ahmed ]; then
  sed -i '/^Icon=/d' /var/lib/AccountsService/users/ahmed
  sed -i '/^\[User\]/a Icon=/usr/share/ather/branding/icon.svg' /var/lib/AccountsService/users/ahmed
  grep -q '^RealName=' /var/lib/AccountsService/users/ahmed || \
    sed -i '/^\[User\]/a RealName=أحمد' /var/lib/AccountsService/users/ahmed
else
  printf '[User]\nIcon=/usr/share/ather/branding/icon.svg\nRealName=أحمد\nSystemAccount=false\n' \
    > /var/lib/AccountsService/users/ahmed
fi
echo "ATHER: account icon: $(grep -m1 '^Icon=' /var/lib/AccountsService/users/ahmed), file $([ -f /usr/share/ather/branding/icon.svg ] && echo present || echo MISSING)"

# The session draws a bar and a blue dither and nothing else. A frame cannot say
# why, so the image says it itself: this runs after the session is up and writes
# to the serial console the lab already records.
# Everything the shell says after the diag has finished goes to the journal and
# nowhere else: the serial console only ever carried the boot-time snapshot, which
# is why two builds in a row looked silent while the frames showed their effects.
# This keeps the shell's own words on the wire for the whole session.
cat > /etc/systemd/system/ather-watch.service <<'AWATCH'
[Unit]
Description=Ather: the shell's own lines to the serial console
After=multi-user.target

[Service]
ExecStart=/bin/sh -c 'journalctl -b -f -o cat | grep --line-buffered -E "ather-widgets|ATHER:" > /dev/ttyS0'
Restart=always
RestartSec=2

[Install]
WantedBy=multi-user.target
AWATCH
systemctl enable ather-watch.service >/dev/null 2>&1 || true
echo "ATHER: journal watch enabled: $(systemctl is-enabled ather-watch.service 2>&1)"

# Whether a key reaches the guest at all is a question about the guest's input stack,
# not about pixels: a key that never arrives is a harness problem, and a key that
# arrives and is consumed by nothing is a compositor problem. These two are told apart
# here, in the guest's own words, for the first four minutes of the session.
cat > /etc/systemd/system/ather-input-probe.service <<'AINPUT'
[Unit]
Description=Ather: every input event the guest receives, to the serial console
After=graphical.target

[Service]
Type=simple
ExecStart=/bin/sh -c 'timeout 240 /usr/bin/libinput debug-events --show-keycodes > /dev/ttyS0 2>&1'
Restart=no

[Install]
WantedBy=graphical.target
AINPUT
systemctl enable ather-input-probe.service >/dev/null 2>&1 || true
echo "ATHER: input probe enabled: $(systemctl is-enabled ather-input-probe.service 2>&1) package $(rpm -q libinput-utils 2>&1)"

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
echo "--- extensions"
gsettings get org.gnome.shell enabled-extensions 2>&1
echo "--- icon theme"
gsettings get org.gnome.desktop.interface icon-theme 2>&1
ls /usr/share/icons/Ather 2>/dev/null | wc -l
find /usr/share/icons/Ather -name '*.png' -o -name '*.svg' 2>/dev/null | wc -l
gsettings get org.gnome.shell disable-user-extensions 2>&1
gnome-extensions list --enabled 2>&1 | head -12
gsettings get org.gnome.shell.extensions.user-theme name 2>&1
gsettings get org.gnome.shell.extensions.dash-to-dock dock-position 2>&1
gsettings get org.gnome.shell.extensions.dash-to-dock autohide 2>&1
gsettings get org.gnome.shell.extensions.dash-to-dock intellihide 2>&1
ls /usr/share/gnome-shell/extensions 2>&1
echo "--- fonts in the running session"
for k in font-name document-font-name; do
  echo "interface $k = $(gsettings get org.gnome.desktop.interface "$k" 2>&1)"
done
echo "wm titlebar-font = $(gsettings get org.gnome.desktop.wm.preferences titlebar-font 2>&1)"
echo "wm monospace-font-name = $(gsettings get org.gnome.desktop.wm.preferences monospace-font-name 2>&1)"
fc-match "IBM Plex Sans Arabic" 2>&1 | head -1
fc-match "IBM Plex Sans Arabic:bold" 2>&1 | head -1
echo "--- our extension"
UBUSW=unix:path=/run/user/$(id -u ahmed 2>/dev/null)/bus
echo "info: $(su - ahmed -c "DBUS_SESSION_BUS_ADDRESS=$UBUSW gnome-extensions info ather-widgets@ather.os" 2>&1 | tr '\n' ' ')"
journalctl -b --no-pager 2>/dev/null | grep -i "ather-widgets" | head -12
echo "--- ather shell keys"
for k in autohide reveal-hold hide-delay; do
  echo "$k = $(gsettings get org.gnome.shell.extensions.ather.shell "$k" 2>&1)"
done
echo "--- dash-to-dock in detail"
echo "shell version: $(gnome-shell --version 2>&1)"
echo "dock metadata: $(tr -d ' \n' < /usr/share/gnome-shell/extensions/dash-to-dock@micxgx.gmail.com/metadata.json 2>&1 | head -c 400)"
UBUSX=unix:path=/run/user/$(id -u ahmed 2>/dev/null)/bus
echo "uuid state: $(su - ahmed -c "DBUS_SESSION_BUS_ADDRESS=$UBUSX gnome-extensions info dash-to-dock@micxgx.gmail.com" 2>&1 | tr '\n' ' ')"
journalctl -b --no-pager 2>/dev/null | grep -i 'dash-to-dock@micxgx' | head -12
echo "--- dock test: is it clipped at the bottom, or never drawn at all"
UBUS=unix:path=/run/user/$(id -u ahmed 2>/dev/null)/bus
dock_set () {
  su - ahmed -c "DBUS_SESSION_BUS_ADDRESS=$UBUS gsettings set org.gnome.shell.extensions.dash-to-dock dock-position '$1'" 2>&1 && echo "dock-position -> $1"
}
dock_set LEFT
sleep 45
dock_set BOTTOM
sleep 5
ls -l /usr/share/gnome-shell/extensions/dash-to-dock@micxgx.gmail.com 2>&1 | head -12
ls -l /usr/share/gnome-shell/extensions/dash-to-dock@micxgx.gmail.com/schemas/ 2>&1 | head -6
gsettings list-schemas 2>/dev/null | grep -i dash
dconf dump /org/gnome/shell/ 2>&1 | head -30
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
ls -l /usr/share/locale/ar/LC_MESSAGES/gnome-software.mo 2>&1
echo "--- the clock card's own reading"
journalctl -b --no-pager 2>/dev/null | grep -F 'ather-widgets: clock card' | tail -6
echo "--- the greeter's database"
ls -l /etc/dconf/db/gdm /etc/dconf/profile/gdm 2>&1
grep -c . /etc/dconf/db/gdm.d/00-ather 2>/dev/null
grep -ao 'ather-widgets@ather.os' /etc/dconf/db/gdm 2>/dev/null | head -2
echo "--- update banner settings"
gsettings get org.gnome.software allow-updates 2>&1
gsettings get org.gnome.software download-updates 2>&1
echo "--- catalogues that exist in German but not in Arabic"
# a package translated into German and not into Arabic draws English on an Arabic
# desktop. This is the list to work through, measured rather than felt.
for f in /usr/share/locale/de/LC_MESSAGES/*.mo; do
  b=$(basename "$f")
  [ -f "/usr/share/locale/ar/LC_MESSAGES/$b" ] || echo "ATHER-ENGLISH $b"
done | head -40
echo "--- plymouth"
cat /etc/plymouth/plymouthd.conf 2>&1
head -5 /usr/share/plymouth/plymouthd.defaults 2>&1
ls /usr/share/plymouth/themes 2>&1
journalctl -b --no-pager 2>/dev/null | grep -iE 'plymouth|theme' | head -30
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

# ---- one icon, one place ----------------------------------------------------
# Ahmed's own answer: "في اللايف تفتح التثبيت وبعد التسطيب تبقى انفو". One dock entry
# with one id and one icon, whose name and command change with the system it is in.
# The live session runs liveinst; the installed system opens the About page. Nothing
# is left behind and nothing appears twice.
cat > /usr/libexec/ather-slot <<'SLOT'
#!/bin/sh
# the command behind the dock's Ather icon: install on the live media, About after
if [ -e /run/initramfs/live ]; then
  exec liveinst
fi
exec gnome-control-center info-overview
SLOT
chmod 755 /usr/libexec/ather-slot
cat > /usr/share/applications/ather-slot.desktop <<'SLOTDESK'
[Desktop Entry]
Type=Application
Name=ثبّت أثر
Name[ar]=ثبّت أثر
Comment=ثبّت أثر على القرص
Comment[ar]=ثبّت أثر على القرص
Exec=/usr/libexec/ather-slot
Icon=ather-logo
Terminal=false
Categories=System;
StartupNotify=true
SLOTDESK
chmod 755 /usr/share/applications/ather-slot.desktop
# the installed system renames the same id once, in the user's own application
# directory, so the name reads "عن هذا النظام" and the command is the About page
cat > /usr/libexec/ather-slot-installed <<'SINST'
#!/bin/sh
# runs on an installed system only: same id, same icon, the name and command of a
# system that no longer has an installer on it
set -e
for h in /home/*; do
  [ -d "$h" ] || continue
  u=$(stat -c %U "$h" 2>/dev/null) || continue
  [ "$u" = root ] && continue
  d="$h/.local/share/applications"
  mkdir -p "$d"
  cat > "$d/ather-slot.desktop" <<'DESK'
[Desktop Entry]
Type=Application
Name=عن هذا النظام
Name[ar]=عن هذا النظام
Comment=أثر 0.5.1
Comment[ar]=أثر 0.5.1
Exec=gnome-control-center info-overview
Icon=ather-logo
Terminal=false
Categories=System;
DESK
  chown -R "$u": "$d" 2>/dev/null || true
  echo "ATHER-SLOT: $d/ather-slot.desktop -> عن هذا النظام"
done
SINST
chmod 755 /usr/libexec/ather-slot-installed
cat > /etc/systemd/system/ather-slot-installed.service <<'UNIT'
[Unit]
Description=Ather OS: the dock icon becomes the system page on an installed system
ConditionPathExists=!/run/initramfs/live
After=graphical.target

[Service]
Type=oneshot
ExecStart=/usr/libexec/ather-slot-installed

[Install]
WantedBy=graphical.target
UNIT
systemctl enable ather-slot-installed.service >/dev/null 2>&1 || true
# the old two-entry arrangement goes
rm -f /usr/share/applications/ather.desktop /usr/share/applications/ather-install.desktop
rm -f /etc/skel/Desktop/ather-install.desktop /home/ahmed/Desktop/ather-install.desktop 2>/dev/null || true
echo "ATHER: the dock's Ather entry: $(grep -m1 '^Name=' /usr/share/applications/ather-slot.desktop) / $(grep -m1 '^Exec=' /usr/share/applications/ather-slot.desktop)"
echo "ATHER: in the live session the icon runs: $(grep -A2 'initramfs/live' /usr/libexec/ather-slot | head -2 | tr '\n' ' ')"
echo "ATHER: on an installed system the icon becomes: $(grep -m1 '^Name\[ar\]=' /usr/libexec/ather-slot-installed)"
echo "ATHER: installed-name unit: $(systemctl is-enabled ather-slot-installed.service 2>/dev/null || echo NOT-ENABLED)"
echo "ATHER: other Ather entries left: $(ls /usr/share/applications/ather*.desktop 2>/dev/null | tr '\n' ' ')"

# ---- size ------------------------------------------------------------------
# Run 93's image was 2,332,643,859 bytes and a GitHub release refuses any file of
# 2 GiB or more (2,147,483,648). None of this is content anyone asked for: the
# manual pages and the documentation trees, and every translation catalogue except
# Arabic and English. Nothing here is a driver, a network package, an application
# or a font.
# Step one (docs and the other languages) freed 5 MB, because livecd-creator had
# already taken them: run 96's log says 6780 MB -> 6775 MB. What is actually large
# here is a handful of packages nobody on a personal desktop needs, and none of them
# is a driver, a network package, an audio package or a font:
#   gnome-boxes            a virtual machine manager, useless on a live image
#   webkit2gtk4.1          the GTK3 web engine; our settings app uses webkitgtk6.0
#   javascriptcoregtk4.1   its JavaScript engine
#   intel-mediasdk         video encode/decode libraries; software decode covers it
#   intel-vpl-gpu-rt       the same, oneAPI runtime
#   linux-firmware-whence  licence texts, not firmware
# Second pass, from run 101's own size report: glibc-all-langpacks (227 MB) is every
# locale for every language while glibc-langpack-ar and glibc-langpack-en are
# already installed beside it, and anaconda-install-img-deps (which brings
# qemu-system-x86-core, qt6-qtwebengine and qt6-qtdeclarative - 398 MB together)
# exists to build an install.img that this ISO does not carry: there is no
# /images/install.img in it, the installer runs from the live root.
# Arabic is not negotiable in an Arabic distribution: the locale packs are only
# removed if the Arabic one is installed and the locale actually resolves.
echo "ATHER: arabic locale before the cut: $(rpm -q glibc-langpack-ar glibc-langpack-en 2>&1 | tr '\n' ' ')"
AR_OK=0
if rpm -q glibc-langpack-ar >/dev/null 2>&1 && locale -a 2>/dev/null | grep -qi '^ar_EG'; then
  AR_OK=1
  echo "ATHER: locale -a says: $(locale -a 2>/dev/null | grep -i '^ar' | tr '\n' ' ')"
echo "ATHER: the installer's own default language: $(grep -m1 '^default_language' /etc/anaconda/anaconda.conf 2>/dev/null)"
echo "ATHER: en_US resolves: $(locale -a 2>/dev/null | grep -ci '^en_US')"
else
  echo "ATHER: the Arabic locale does not resolve - glibc-all-langpacks stays" >&2
fi
CUT="gnome-boxes webkit2gtk4.1 javascriptcoregtk4.1 intel-mediasdk intel-vpl-gpu-rt linux-firmware-whence anaconda-install-img-deps qemu-system-x86-core qt6-qtwebengine qt6-qtdeclarative"
[ "$AR_OK" = "1" ] && CUT="$CUT glibc-all-langpacks"
for pkg in $CUT; do
  if rpm -q "$pkg" >/dev/null 2>&1; then
    if rpm -e --nodeps "$pkg" >/dev/null 2>&1; then
      echo "ATHER: removed $pkg"
    else
      echo "ATHER: could not remove $pkg" >&2
    fi
  fi
done
echo "ATHER: largest packages left:"
rpm -qa --qf '%{SIZE} %{NAME}\n' 2>/dev/null | sort -rn | head -15 | awk '{printf "  %6.1f MB  %s\n", $1/1048576, $2}'
before=$(du -sm / 2>/dev/null | cut -f1)
rm -rf /usr/share/doc/* /usr/share/man/* /usr/share/info/* 2>/dev/null
for d in /usr/share/help/*; do
  [ -d "$d" ] || continue
  case "$(basename "$d")" in
    ar|ar_*|en|en_*|C|posix) ;;
    *) rm -rf "$d" ;;
  esac
done
find /usr/share/locale -mindepth 1 -maxdepth 1 -type d   ! -name 'ar' ! -name 'ar_*' ! -name 'en' ! -name 'en_*' -exec rm -rf {} + 2>/dev/null
find /usr/share/locale -mindepth 1 -maxdepth 1 -type l -exec rm -f {} + 2>/dev/null
after=$(du -sm / 2>/dev/null | cut -f1)
echo "ATHER: size after removing docs and the other languages: ${before} MB -> ${after} MB, freed $((before-after)) MB"
echo "ATHER: locales left: $(ls /usr/share/locale 2>/dev/null | tr '\n' ' ' | head -c 200)"
%end
