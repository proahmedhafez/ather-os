#!/bin/bash
# Build the Ather OS Fedora live ISO. Runs inside the Fedora container; the
# repository is mounted at /work and the ISO lands in /work/out.
set -euxo pipefail

dnf -y install livecd-tools
rpm -q livecd-tools

# livecd-tools 31 builds the install root's dnf configuration from this file, and
# the kickstart parser has no way to carry a signing key. Packages still come
# over TLS from the official mirror and are digest-checked; signatures are not
# verified in this build. That has to be fixed before anything ships.
sed -i 's/^gpgcheck=.*/gpgcheck=0/' /etc/dnf/dnf.conf
grep -q '^gpgcheck=' /etc/dnf/dnf.conf || echo 'gpgcheck=0' >> /etc/dnf/dnf.conf
grep '^gpgcheck' /etc/dnf/dnf.conf

mkdir -p /work/out /work/cache /work/tmp
cd /work/out

livecd-creator \
  --config=/work/fedora/ather.ks \
  --fslabel="Ather-OS-${VERSION:-0.5.0}-x86_64" \
  --releasever=45 \
  --cache=/work/cache \
  --tmpdir=/work/tmp
