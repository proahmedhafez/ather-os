#!/bin/bash
# Boot the built ISO in QEMU (no KVM on hosted runners), prove it reaches a
# live session, and grab a screenshot of the desktop over QMP.
set -uo pipefail
ISO=$(readlink -f "$1")
OUT=${2:-ci-out}
mkdir -p "$OUT"
rm -f "$OUT/serial.log" "$OUT/qmp.sock" "$OUT/screen.png"
: > "$OUT/serial.log"

qemu-system-x86_64 \
  -machine q35 -cpu max -m 4096 -smp 4 \
  -cdrom "$ISO" -boot d \
  -display none -vga std \
  -serial "file:$OUT/serial.log" \
  -qmp "unix:$OUT/qmp.sock,server=on,wait=off" \
  -no-reboot -daemonize -pidfile "$OUT/qemu.pid"

echo "qemu started, pid $(cat "$OUT/qemu.pid")"
ok=0
for i in $(seq 1 180); do   # up to 30 min
  sleep 10
  if grep -qiE 'Reached target (Graphical Interface|Multi-User System)|Startup finished in|live-config: .*finished' "$OUT/serial.log"; then
    ok=1; echo "userspace reached after ~$((i*10))s"; break
  fi
  if ! kill -0 "$(cat "$OUT/qemu.pid" 2>/dev/null)" 2>/dev/null; then echo "qemu exited early"; break; fi
done
echo "--- last 40 lines of serial ---"
tail -n 40 "$OUT/serial.log" || true

# give the desktop time to come up, then screenshot it
sleep 90
python3 - "$OUT" <<'PY'
import json, socket, sys, time
out = sys.argv[1]
s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
s.connect(f"{out}/qmp.sock")
f = s.makefile("rw", encoding="utf-8")
f.readline()
def cmd(obj):
    f.write(json.dumps(obj) + "\n"); f.flush()
    while True:
        line = f.readline()
        if not line: return None
        msg = json.loads(line)
        if "return" in msg or "error" in msg: return msg
cmd({"execute": "qmp_capabilities"})
time.sleep(1)
print("desktop:", cmd({"execute": "screendump", "arguments": {"filename": f"{out}/screen.png", "format": "png"}}))

# open the store through GNOME's search and screenshot it
def key(k):
    cmd({"execute": "send-key", "arguments": {"keys": [{"type": "qcode", "data": k}]}, "id": "k"})
    time.sleep(0.25)

key("meta_l")
time.sleep(3)
for ch in "ather":
    key(ch)
time.sleep(3)
key("ret")
time.sleep(20)
print("store:", cmd({"execute": "screendump", "arguments": {"filename": f"{out}/store.png", "format": "png"}}))
PY

kill "$(cat "$OUT/qemu.pid")" 2>/dev/null || true
sleep 2

if [ "$ok" != 1 ]; then
  echo "::error::the ISO did not reach a live session within the timeout"
  exit 1
fi
if [ ! -s "$OUT/screen.png" ]; then
  echo "::warning::no screenshot captured (desktop state unverified)"
else
  echo "screenshot: $OUT/screen.png"
fi
echo "boot test passed"
