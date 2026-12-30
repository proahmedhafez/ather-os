#!/usr/bin/env python3
"""Boot the release ISO in QEMU and hand its screen to a browser.

The screen is the machine's own VNC server: noVNC serves the client, websockify
bridges it, and the tunnel makes it reachable. Nothing is written to the guest.
"""
import json
import os
import socket
import subprocess
import sys
import time

ISO = sys.argv[1]
PASSWORD = sys.argv[2] if len(sys.argv) > 2 else "ather-demo"
QMP = "/tmp/qmp.sock"

# the same machine the lab uses: 1280x800, the display device that has worked in
# every run, two cores and enough memory for the shell and the installer
BASE = [
    "qemu-system-x86_64", "-machine", "q35", "-m", "4096", "-smp", "2",
    "-device", "virtio-vga", "-display", "none",
    "-vnc", ":1,password=on",
    "-qmp", f"unix:{QMP},server,nowait",
    "-serial", "file:/tmp/demo-serial.log",
]


def qmp(cmd, args=None):
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.connect(QMP)
    s.settimeout(10)
    f = s.makefile("rw")
    f.readline()
    f.write(json.dumps({"execute": "qmp_capabilities"}) + "\n")
    f.flush()
    f.readline()
    f.write(json.dumps({"execute": cmd, "arguments": args or {}}) + "\n")
    f.flush()
    reply = f.readline()
    s.close()
    return reply.strip()


proc = subprocess.Popen(BASE + ["-cdrom", ISO, "-boot", "d"],
                        stdout=open("/tmp/demo-qemu.log", "w"),
                        stderr=subprocess.STDOUT)
print(f"ATHER-DEMO: qemu started pid {proc.pid}", flush=True)

for _ in range(60):
    if os.path.exists(QMP):
        break
    time.sleep(1)

print("ATHER-DEMO: password reply " + qmp("change-vnc-password", {"password": PASSWORD}), flush=True)
print(f"ATHER-DEMO: password={PASSWORD}", flush=True)
print("ATHER-DEMO: vnc on :5901", flush=True)
proc.wait()
