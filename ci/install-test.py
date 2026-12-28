#!/usr/bin/env python3
"""Prove the Ather OS installer end to end on a throwaway virtual disk.

Boots the live ISO with an empty qcow2 attached, runs the installer headlessly
(ather.lab=install), then boots the installed disk on its own and screenshots
the second boot. Nothing here touches a real disk.
"""
import json
import os
import re
import socket
import subprocess
import sys
import time

ISO = os.path.abspath(sys.argv[1])
OUT = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else "ci-out/install")
os.makedirs(OUT, exist_ok=True)
DISK = os.path.join(OUT, "target.qcow2")
SERIAL = os.path.join(OUT, "serial.log")
QMP = os.path.join(OUT, "qmp.sock")
APPEND = ("boot=live components quiet splash systemd.show_status=1 console=ttyS0,115200n8 "
          "hostname=ather username=ahmed locales=ar_EG.UTF-8,en_US.UTF-8 "
          "keyboard-layouts=ara,us timezone=Africa/Cairo video=1920x1200 "
          "ather.lab=install ather.disk=/dev/vda")


class Qmp:
    def __init__(self, path, wait=90):
        end = time.time() + wait
        while time.time() < end:
            try:
                self.s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                self.s.connect(path)
                break
            except OSError:
                time.sleep(0.5)
        else:
            raise RuntimeError("qmp never appeared")
        self.f = self.s.makefile("rw", encoding="utf-8")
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
        path = os.path.join(OUT, name)
        self.cmd({"execute": "screendump", "arguments": {"filename": path, "format": "png"}})
        return os.path.exists(path) and os.path.getsize(path) > 5000


def start(args, log):
    if os.path.exists(QMP):
        os.unlink(QMP)
    open(SERIAL, "w").close()
    p = subprocess.Popen(["qemu-system-x86_64", "-machine", "q35", "-cpu", "max", "-m", "4096",
                          "-smp", "4", "-display", "none", "-device", "VGA,edid=on,xres=1920,yres=1200",
                          "-serial", f"file:{SERIAL}", "-qmp", f"unix:{QMP},server=on,wait=off",
                          "-no-reboot"] + args, stdout=open(log, "w"), stderr=subprocess.STDOUT)
    time.sleep(3)
    if p.poll() is not None:
        raise RuntimeError(f"qemu would not start: {open(log).read()[-300:]}")
    return p


def serial():
    try:
        with open(SERIAL, errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def main():
    subprocess.run(["qemu-img", "create", "-f", "qcow2", DISK, "40G"], check=True,
                   capture_output=True)
    kdir = os.path.join(OUT, "kernel")
    os.makedirs(kdir, exist_ok=True)
    subprocess.run(["xorriso", "-osirrox", "on", "-indev", ISO,
                    "-extract", "/live/vmlinuz", os.path.join(kdir, "vmlinuz"),
                    "-extract", "/live/initrd.img", os.path.join(kdir, "initrd.img")],
                   check=True, capture_output=True)

    print("== install pass", flush=True)
    proc = start(["-kernel", os.path.join(kdir, "vmlinuz"),
                  "-initrd", os.path.join(kdir, "initrd.img"), "-append", APPEND,
                  "-cdrom", ISO, "-drive", f"file={DISK},if=virtio,format=qcow2"],
                 os.path.join(OUT, "qemu-install.log"))
    q = None
    progress = {}
    shot_at = False
    deadline = time.time() + 60 * 50
    while time.time() < deadline:
        if q is None:
            try:
                q = Qmp(QMP, wait=2)
            except RuntimeError:
                pass
        for m in re.finditer(r"ATHER-INSTALL\|(\d+)\|([^|]*)\|", serial()):
            progress[int(m.group(1))] = m.group(2)
        if q and not shot_at and any(p >= 25 for p in progress):
            q.shot("01-installing.png")
            shot_at = True
        if "ATHER-INSTALL-DONE" in serial() or proc.poll() is not None:
            break
        time.sleep(2)
    if proc.poll() is None:
        proc.kill()
    text = serial()
    done = re.search(r"ATHER-INSTALL-DONE rc=(\d+)", text)
    installed = bool(done and done.group(1) == "0")
    print(f"install finished: {installed} ({done.group(0) if done else 'no marker'})", flush=True)

    print("== second boot from the installed disk", flush=True)
    proc2 = start(["-drive", f"file={DISK},if=virtio,format=qcow2", "-boot", "c"],
                  os.path.join(OUT, "qemu-boot.log"))
    q2 = None
    booted = False
    deadline = time.time() + 60 * 25
    while time.time() < deadline:
        if q2 is None:
            try:
                q2 = Qmp(QMP, wait=2)
            except RuntimeError:
                pass
        t = serial()
        if re.search(r"Reached target (Graphical Interface|Multi-User System)|login:", t):
            booted = True
            break
        if proc2.poll() is not None:
            break
        time.sleep(3)
    if q2:
        time.sleep(15)
        q2.shot("02-installed-boot.png")
    if proc2.poll() is None:
        proc2.kill()

    result = {"installed": installed, "second_boot": booted,
              "progress_seen": sorted(progress)[-1] if progress else 0,
              "ok": installed and booted}
    with open(os.path.join(OUT, "install-results.json"), "w") as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result), flush=True)
    sys.exit(0 if result["ok"] else 1)


if __name__ == "__main__":
    main()
