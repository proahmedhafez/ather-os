#!/bin/bash
# Build the Ather OS Fedora live ISO. Runs inside the Fedora container; the
# repository is mounted at /work and the ISO lands in /work/out.
set -euxo pipefail

dnf -y install livecd-tools curl
rpm -q livecd-tools

mkdir -p /work/out /work/cache /work/tmp
# the release key, fetched once, so packages are checked against a signature
# rather than trusted blindly
[ -s /work/cache/fedora.gpg ] || curl -fsSL -o /work/cache/fedora.gpg https://fedoraproject.org/fedora.gpg
cd /work/out

livecd-creator \
  --config=/work/fedora/ather.ks \
  --repo=/work/fedora/fedora.repo \
  --pkgverify-level=all \
  --fslabel="Ather-OS-${VERSION:-0.5.0}-x86_64" \
  --releasever=45 \
  --cache=/work/cache \
  --tmpdir=/work/tmp
