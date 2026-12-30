#!/usr/bin/env python3
"""Take real frames from the running machine, without any tunnel.

Used when no way out works: the frames travel to a branch as base64, so they can be
looked at from anywhere. Every frame is a QMP screendump of the live display.
"""
import base64
import json
import os
import socket
import subprocess
import sys
import time

QMP = "/tmp/qmp.sock"
OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/shots"
COUNT = int(sys.argv[2]) if len(sys.argv) > 2 else 6
GAP = float(sys.argv[3]) if len(sys.argv) > 3 else 5.0


def qmp(cmd, args=None, raw=False):
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.connect(QMP)
    s.settimeout(20)
    f = s.makefile("rw")
    f.readline()
    f.write(json.dumps({"execute": "qmp_capabilities"}) + "\n"); f.flush(); f.readline()
    f.write(json.dumps({"execute": cmd, "arguments": args or {}}) + "\n"); f.flush()
    line = f.readline()
    s.close()
    return line


os.makedirs(OUT, exist_ok=True)
made = []
for i in range(COUNT):
    path = os.path.join(OUT, f"shot-{i:02d}.png")
    qmp("screendump", {"filename": path})
    time.sleep(1.5)
    if os.path.exists(path) and os.path.getsize(path) > 1000:
        small = os.path.join(OUT, f"shot-{i:02d}-small.png")
        subprocess.run(["convert", path, "-resize", "800x500", small], check=False)
        target = small if os.path.exists(small) else path
        made.append(target)
        print(f"ATHER-SHOT: {target} {os.path.getsize(target)} bytes", flush=True)
    time.sleep(GAP)
print(f"ATHER-SHOT: {len(made)} frames", flush=True)
for p in made:
    print("ATHER-SHOT-B64:" + os.path.basename(p) + ":" + base64.b64encode(open(p, "rb").read()).decode(), flush=True)
