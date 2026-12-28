#!/usr/bin/env python3
"""Differential control: does a stock Debian GNOME live image survive in this lab?

Same QEMU arguments as the Ather lab, a stock image instead of ours, and
screendumps at fixed intervals. If the stock desktop appears and stays, the
lab's display path is fine and any black frames from our image are ours to
fix. If the stock desktop is black or dies the same way, the lab is the
problem and no amount of tuning our image will change the picture.
"""
import json
import os
import socket
import subprocess
import sys
import time

ISO = os.path.abspath(sys.argv[1])
OUT = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else "ci-out/control")
SHOTS = os.path.join(OUT, "shots")
os.makedirs(SHOTS, exist_ok=True)
QMP = os.path.join(OUT, "qmp.sock")
SERIAL = os.path.join(OUT, "serial.log")

BASE = ["-machine", "q35", "-cpu", "max", "-m", "8192", "-smp", "4",
        "-display", "none", "-serial", f"file:{SERIAL}",
        "-qmp", f"unix:{QMP},server=on,wait=off", "-no-reboot"]
VIDEO = ["-device", "VGA,edid=on,xres=1280,yres=800,vgamem_mb=64"]


class Qmp:
    def __init__(self, path, wait=90):
        end = time.time() + wait
        while time.time() < end:
            try:
                s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                s.connect(path)
                break
            except OSError:
                time.sleep(0.5)
        else:
            raise RuntimeError("qmp never appeared")
        self.f = s.makefile("rw", encoding="utf-8")
        self.f.readline()
        self.cmd({"execute": "qmp_capabilities"})

    def cmd(self, obj):
        self.f.write(json.dumps(obj) + "\n")
        self.f.flush()
        while True:
            line = self.f.readline()
            if not line:
                return None
            msg = json.loads(line)
            if "return" in msg or "error" in msg:
                return msg

    def shot(self, name):
        path = os.path.join(SHOTS, name)
        try:
            self.cmd({"execute": "screendump",
                      "arguments": {"filename": path, "format": "png"}})
        except Exception as exc:
            print(f"  screendump {name} failed: {exc}", flush=True)
        return os.path.exists(path)


def main():
    if os.path.exists(QMP):
        os.unlink(QMP)
    open(SERIAL, "w").close()
    # the stock live ISO waits at its boot menu, so boot its kernel directly:
    # the same way the Ather lab boots ours, which is the point of a control
    kdir = os.path.join(OUT, "kernel")
    os.makedirs(kdir, exist_ok=True)
    k, i = os.path.join(kdir, "vmlinuz"), os.path.join(kdir, "initrd.img")
    if not (os.path.exists(k) and os.path.exists(i)):
        subprocess.run(["xorriso", "-osirrox", "on", "-indev", ISO,
                        "-extract", "/live/vmlinuz", k,
                        "-extract", "/live/initrd.img", i],
                       check=True, capture_output=True)
    proc = subprocess.Popen(["qemu-system-x86_64"] + BASE + VIDEO
                            + ["-kernel", k, "-initrd", i,
                               "-append", "boot=live components quiet splash console=tty0",
                               "-cdrom", ISO],
                            stdout=open(os.path.join(OUT, "qemu.log"), "w"),
                            stderr=subprocess.STDOUT)
    time.sleep(3)
    if proc.poll() is not None:
        print("qemu would not start", flush=True)
        return 1
    q = Qmp(QMP)
    for at in (30, 60, 90, 120, 180, 240, 300):
        while True:
            # sleep in steps so a dead qemu ends the run instead of hanging
            if proc.poll() is not None:
                print(f"  guest exited before {at}s", flush=True)
                break
            time.sleep(1)
            if time.time() - t0 >= at:
                break
        if proc.poll() is not None:
            break
        q.shot(f"stock-{at:03d}.png")
        print(f"  shot at {at}s", flush=True)
    if proc.poll() is None:
        proc.kill()
    try:
        from PIL import Image
    except ImportError:
        print("no PIL on the runner", flush=True)
        return 0
    print("\nframe                                   size        colours  largest", flush=True)
    for name in sorted(os.listdir(SHOTS)):
        path = os.path.join(SHOTS, name)
        try:
            im = Image.open(path).convert("RGB")
            cols = im.getcolors(1_000_000) or []
            top = max((c[0] for c in cols), default=0) / (im.width * im.height)
            print(f"{name:38s} {im.width}x{im.height:<6d} {len(cols):7d}  {top * 100:5.1f}%", flush=True)
        except Exception as exc:
            print(f"{name}: {exc}", flush=True)
    return 0


t0 = time.time()
sys.exit(main())
