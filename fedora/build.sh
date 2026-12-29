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
rpm --eval '%%{?_pkgverify_level}' || true
sed -i 's/^gpgcheck=.*/gpgcheck=0/' /etc/dnf/dnf.conf
grep -q '^gpgcheck=' /etc/dnf/dnf.conf || echo 'gpgcheck=0' >> /etc/dnf/dnf.conf

df -h /work / /var/lib/docker 2>/dev/null || true
mkdir -p /work/out /work/cache /work/tmp
cd /work/out

livecd-creator \
  --config=/work/fedora/ather.ks \
  --fslabel="Ather-OS-${VERSION:-0.5.0}-x86_64" \
  --releasever=45 \
  --cache=/work/cache \
  --tmpdir=/work/tmp
