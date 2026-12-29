#!/bin/bash
# Give the built image's boot menu a timeout and a default entry.
#
# livecd-creator writes an isolinux menu with no timeout at all: the machine
# waits on it forever, and a keypress lands on whatever happens to be selected,
# which is how a capture ended up in the Troubleshooting submenu. The menu is the
# screen with the most settled design, so it has to be bootable-to and
# photographable, not skipped.
set -euxo pipefail

ISO="$1"
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

xorriso -osirrox on -indev "$ISO" -extract /isolinux/isolinux.cfg "$WORK/isolinux.cfg"
echo "===== isolinux.cfg as built ====="
cat "$WORK/isolinux.cfg"
echo "================================="

DEFAULT=$(awk '/^[[:space:]]*label[[:space:]]/ {print $2; exit}' "$WORK/isolinux.cfg")
[ -n "$DEFAULT" ] || { echo "no label in isolinux.cfg"; exit 1; }
echo "default label: $DEFAULT"

python3 - "$WORK/isolinux.cfg" "$DEFAULT" <<'PY'
import re, sys
path, default = sys.argv[1], sys.argv[2]
text = open(path).read()
lines = text.splitlines()
out = []
if not any(re.match(r'\s*timeout\s+\d+', l) for l in lines):
    out.append("timeout 100")          # tenths of a second: ten seconds
if not any(re.match(r'\s*ontimeout\s+', l) for l in lines):
    out.append(f"ontimeout {default}")
out.extend(lines)
# menu default belongs under the label it selects
final = []
for line in out:
    final.append(line)
    m = re.match(r'\s*label\s+(\S+)', line)
    if m and m.group(1) == default:
        final.append("  menu default")
open(path, "w").write("\n".join(final) + "\n")
print("\n".join(final[:6]))
PY

echo "===== isolinux.cfg after ====="
head -12 "$WORK/isolinux.cfg"

OUT="$ISO.new"
# -boot_image any keep is load-bearing: without it xorriso discards the image's
# El Torito record, the ISO stops being bootable, and the machine falls through
# to its network boot. That is exactly what happened once.
xorriso -indev "$ISO" -outdev "$OUT" \
  -boot_image any keep \
  -map "$WORK/isolinux.cfg" /isolinux/isolinux.cfg \
  -commit
mv "$OUT" "$ISO"
ls -lh "$ISO"

echo "===== boot record ====="
xorriso -indev "$ISO" -report_el_torito plain 2>&1 | grep -i "el torito" || true

echo "===== the files a boot needs ====="
for f in /isolinux/vmlinuz0 /isolinux/initrd0.img /isolinux/isolinux.bin; do
  if xorriso -indev "$ISO" -find "$f" 2>/dev/null | grep -qx "'$f'"; then
    echo "present: $f"
  else
    echo "MISSING: $f"
    exit 1
  fi
done
