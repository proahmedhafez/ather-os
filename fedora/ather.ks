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
part / --fstype=ext4 --size=8192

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
rm -rf /usr/share/{doc,man,info,locale}/* 2>/dev/null || true
dracut --force --no-hostonly --omit "resume" \
       --add "dmsquash-live livenet pollcdrom" \
       "/boot/initramfs-${KV}.img" "$KV"
ls -l "/boot/initramfs-${KV}.img" /boot/vmlinuz-* || true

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
%end
