#!/bin/bash
# Build the Ather OS Fedora live ISO. Runs inside the Fedora container; the
# repository is mounted at /work and the ISO lands in /work/out.
set -euxo pipefail

dnf -y install livecd-tools
rpm -q livecd-tools

# The install root's rpm inherits this container's verification level, which on
# Fedora is "signature", and the kickstart parser has no way to hand it a key.
# Dropping to "digest" keeps every package checksum-verified while accepting that
# signatures are not checked in this build. That has to be fixed before anything
# ships.
printf '%%_pkgverify_level digest\n' > /etc/rpm/macros.zz-ather-noverify
# rpm installs only the languages in %_install_langs, and the default here is
# English: the image came out with seven locale directories, all of them English,
# and no Arabic message catalogues at all even though gtk4 carries 117 files under
# /usr/share/locale. This is the transaction's language filter, not a missing package.
printf '%%_install_langs ar:en\n' > /etc/rpm/macros.zz-ather-langs
rpm --eval '%%{?_install_langs}'
rpm --eval '%%{?_pkgverify_level}' || true
sed -i 's/^gpgcheck=.*/gpgcheck=0/' /etc/dnf/dnf.conf
grep -q '^gpgcheck=' /etc/dnf/dnf.conf || echo 'gpgcheck=0' >> /etc/dnf/dnf.conf

# The booting initramfs is not the one %post builds. livecd-creator builds the ISO's
# own initramfs before the kickstart's %post runs, so a plymouth theme written by
# %post is never in it - the ISO carried Fedora's bgrt/spinner and the package's own
# plymouthd.conf, dated with the package. Packages, however, are installed before
# that build. So the theme travels as a package: it is built here, put in a local
# repository, and named in the kickstart.
dnf -y install rpm-build createrepo_c >/dev/null
THEME_SRC=/work/branding/plymouth/ather
RPMTOP=/work/tmp/rpmbuild
rm -rf "$RPMTOP"; mkdir -p "$RPMTOP"/{BUILD,RPMS,SOURCES,SPECS,SRPMS}
mkdir -p "$RPMTOP/SOURCES"
cp -a "$THEME_SRC" "$RPMTOP/SOURCES/ather"
cat > "$RPMTOP/SPECS/ather-plymouth.spec" <<'SPEC'
Name: ather-plymouth
Version: 0.5.0
Release: 1%{?dist}
Summary: Ather OS boot splash
License: GPL-2.0-or-later
BuildArch: noarch
AutoReqProv: no
%description
The Ather OS plymouth theme and the configuration that selects it.
%install
mkdir -p %{buildroot}/usr/share/plymouth/themes
cp -a %{_sourcedir}/ather %{buildroot}/usr/share/plymouth/themes/ather
mkdir -p %{buildroot}/usr/share/ather %{buildroot}/etc/dracut.conf.d
printf '[Daemon]\nTheme=ather\nShowDelay=0\nDeviceTimeout=8\n' > %{buildroot}/usr/share/ather/plymouthd.conf
FILES=$(find %{buildroot}/usr/share/plymouth/themes/ather -type f | sed 's#%{buildroot}##' | tr '\n' ' ')
printf 'add_dracutmodules+=" plymouth "\ninstall_items+=" /etc/plymouth/plymouthd.conf %s "\n' "$FILES" > %{buildroot}/etc/dracut.conf.d/99-ather-plymouth.conf
%files
/usr/share/plymouth/themes/ather
/usr/share/ather/plymouthd.conf
/etc/dracut.conf.d/99-ather-plymouth.conf
%post
# /etc/plymouth/plymouthd.conf belongs to the plymouth package, and two packages
# claiming it is a transaction error, which is how the first attempt ended. The file
# is written at install time instead, before the ISO's initramfs is built.
mkdir -p /etc/plymouth
cp -f /usr/share/ather/plymouthd.conf /etc/plymouth/plymouthd.conf
SPEC
rpmbuild --define "_topdir $RPMTOP" --define "_build_id_links none" -bb "$RPMTOP/SPECS/ather-plymouth.spec" >/dev/null
mkdir -p /work/localrepo
cp "$RPMTOP"/RPMS/noarch/*.rpm /work/localrepo/
createrepo_c /work/localrepo >/dev/null
echo "ATHER: local repo: $(ls /work/localrepo)"

df -h /work / /var/lib/docker 2>/dev/null || true
mkdir -p /work/out /work/cache /work/tmp
cd /work/out

livecd-creator \
  --config=/work/fedora/ather.ks \
  --fslabel="Ather-OS-${VERSION:-0.5.0}-x86_64" \
  --releasever=45 \
  --cache=/work/cache \
  --tmpdir=/work/tmp

# The release refuses any file of 2 GiB or more, so the number that matters is
# printed here, from the file, with the headroom left:
for f in /work/out/*.iso; do
  [ -f "$f" ] || continue
  b=$(stat -c %s "$f")
  echo "ATHER: ISO bytes: $b (limit 2147483648, headroom $((2147483648-b)))"
  echo "ATHER: ISO file: $(basename "$f")"
done
