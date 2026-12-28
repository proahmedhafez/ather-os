# Ather OS 0.5.0 — Fedora live kickstart (step one: a minimal GNOME that boots)
#
# Everything here is the base only. The branding, the Arabic setup, the store and
# the installer come in later steps; this file exists to answer one question:
# does our own Fedora build paint a desktop in the lab.

# Repositories come from fedora/fedora.repo via livecd-creator's --repo: the
# kickstart repo line has no way to name a key, and an unsigned build is not
# something to ship.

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
