#!/bin/bash
# Refuse an image that cannot boot. Run inside the Fedora container.
set -euxo pipefail
ISO=$(ls /work/out/*.iso | head -1)
echo "checking $ISO"
xorriso -indev "$ISO" -report_el_torito plain 2>&1 | grep -i "el torito" || {
  echo "::error::the image carries no El Torito boot record"; exit 1; }
for f in /isolinux/vmlinuz0 /isolinux/initrd0.img /isolinux/isolinux.bin; do
  if xorriso -indev "$ISO" -find "$f" 2>/dev/null | grep -qx "'$f'"; then
    echo "present: $f"
  else
    echo "::error::$f is missing from the image"
    exit 1
  fi
done
