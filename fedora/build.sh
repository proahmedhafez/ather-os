#!/bin/bash
# Build the Ather OS Fedora live ISO. Runs inside the Fedora container; the
# repository is mounted at /work and the ISO lands in /work/out.
#
# Step one uses Fedora's own Workstation kickstart: it is the one that is known
# to produce a live image that paints, and it tells us whether this toolchain
# works in CI before any of our own changes go in.
set -euxo pipefail

dnf -y install livecd-tools spin-kickstarts
rpm -q livecd-tools
livecd-creator --help || true

mkdir -p /work/out /work/cache /work/tmp
cd /work/out

KS=${KS:-/usr/share/spin-kickstarts/fedora-live-workstation.ks}
echo "building from $KS"

livecd-creator \
  --config="$KS" \
  --fslabel="Ather-OS-${VERSION:-0.5.0}-x86_64" \
  --releasever=45 \
  --cache=/work/cache \
  --tmpdir=/work/tmp
