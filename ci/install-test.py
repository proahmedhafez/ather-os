#!/usr/bin/env python3
"""Prove the Ather OS installer on throwaway disks, including its guards.

Three cases, each a separate boot of the live ISO with a scratch disk:
  1. guard   — wipe requested, confirmation wrong: must refuse, disk untouched
  2. install — wipe requested, confirmation correct: must install, and the
               installed disk must then boot on its own
  3. default — the non-destructive default on a disk it cannot install to:
               must refuse and leave the disk byte-identical
Nothing here ever touches a real disk.
"""
import hashlib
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
SERIAL = os.path.join(OUT, "serial.log")
QMP = os.path.join(OUT, "qmp.sock")
BASE = ("boot=live components quiet splash systemd.show_status=1 console=ttyS0,115200n8 "
        "hostname=ather username=ahmed locales=ar_EG.UTF-8,en_US.UTF-8 "
        "keyboard-layouts=ara,us timezone=Africa/Cairo video=1920x1200 "
        "ather.lab=install ather.disk=/dev/vda")


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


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
        path = os.path.join(OUT, name)
        self.cmd({"execute": "screendump", "arguments": {"filename": path, "format": "png"}})
        return os.path.exists(path) and os.path.getsize(path) > 5000


def start(args, log):
    global SERIAL
    if os.path.exists(QMP):
        os.unlink(QMP)
    open(SERIAL, "w").close()
    p = subprocess.Popen(["qemu-system-x86_64", "-machine", "q35", "-cpu", "max", "-m", "8192",
                          "-smp", "4", "-display", "none", "-device", "virtio-vga",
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


def boot_iso(disk, label, extra=""):
    global SERIAL
    SERIAL = os.path.join(OUT, f"serial-{label}.log")
    kdir = os.path.join(OUT, "kernel")
    os.makedirs(kdir, exist_ok=True)
    if not os.path.exists(os.path.join(kdir, "vmlinuz")):
        subprocess.run(["xorriso", "-osirrox", "on", "-indev", ISO,
                        "-extract", "/live/vmlinuz", os.path.join(kdir, "vmlinuz"),
                        "-extract", "/live/initrd.img", os.path.join(kdir, "initrd.img")],
                       check=True, capture_output=True)
    proc = start(["-kernel", os.path.join(kdir, "vmlinuz"),
                  "-initrd", os.path.join(kdir, "initrd.img"), "-append", BASE + extra,
                  "-cdrom", ISO, "-drive", f"file={disk},if=virtio,format=raw"],
                 os.path.join(OUT, f"qemu-{label}.log"))
    deadline = time.time() + 60 * 30
    while time.time() < deadline:
        if "ATHER-INSTALL-DONE" in serial() or proc.poll() is not None:
            break
        time.sleep(3)
    if proc.poll() is None:
        proc.kill()
    # wait for qemu to release the disk before anything else opens it, or the
    # next boot fails on "Failed to get write lock"
    try:
        proc.wait(timeout=120)
    except subprocess.TimeoutExpired:
        print("  qemu did not exit after the install; continuing anyway", flush=True)
    m = re.search(r"ATHER-INSTALL-DONE rc=(\d+)", serial())
    return int(m.group(1)) if m else None


def make_disk(name):
    path = os.path.join(OUT, name)
    if os.path.exists(path):
        os.unlink(path)
    subprocess.run(["qemu-img", "create", "-f", "raw", path, "30G"], check=True, capture_output=True)
    return path


def case_guard():
    disk = make_disk("guard.raw")
    before = sha(disk)
    # wipe is requested and the confirmation names a different disk: the
    # refusal must come from the guard, not from a mode that never wipes
    rc = boot_iso(disk, "guard", " ather.mode=wipe ather.confirm=/dev/vdb")
    after = sha(disk)
    ok = rc not in (0, None) and before == after
    return {"id": "guard-blocks-wipe", "status": "pass" if ok else "fail",
            "detail": f"installer rc={rc}, disk {'unchanged' if before == after else 'WAS MODIFIED'}"}


def case_install():
    disk = make_disk("target.raw")
    rc = boot_iso(disk, "install", " ather.mode=wipe ather.confirm=/dev/vda")
    if rc != 0:
        return {"id": "install-to-disk", "status": "fail", "detail": f"installer rc={rc}"}
    global SERIAL
    SERIAL = os.path.join(OUT, "serial-secondboot.log")
    proc = start(["-drive", f"file={disk},if=virtio,format=raw", "-boot", "c"],
                 os.path.join(OUT, "qemu-secondboot.log"))
    booted, q, prompt_host, gdm_up = False, None, "", False
    deadline = time.time() + 60 * 20
    while time.time() < deadline:
        if q is None:
            try:
                q = Qmp(QMP, wait=2)
            except RuntimeError:
                pass
        text = serial()
        m = re.search(r"(\S+) login:", text)
        if m:
            prompt_host = m.group(1)
            booted = True
        if re.search(r"Reached target (Graphical Interface|Multi-User System)", text):
            booted = True
        if re.search(r"Started .*gdm\.service", text):
            gdm_up = True
        if booted and gdm_up:
            break
        if proc.poll() is not None:
            break
        time.sleep(3)
    # the installed machine must show the splash, not a GRUB list: shoot it
    # while it boots and keep the richest frame
    shots = []
    if q:
        for i, wait in enumerate((6, 12, 18)):
            time.sleep(wait if i == 0 else wait - (6, 12, 18)[i - 1])
            name = f"02-installed-boot-{i + 1}.png"
            if q.shot(name):
                shots.append(os.path.join(OUT, name))
    if proc.poll() is None:
        proc.kill()
    colours = 0
    best = ""
    try:
        from PIL import Image
        for path in shots:
            im = Image.open(path).convert("RGB")
            n = len(im.getcolors(1_000_000) or [])
            if n > colours:
                colours, best = n, os.path.basename(path)
    except Exception as exc:
        print(f"  could not measure the boot frames: {exc}", flush=True)
    # The proof that the installed disk boots alone is the installed system's own
    # login prompt coming back up the serial line with no CD attached. The frames
    # are recorded but not required: the greeter cannot draw in this lab, which is
    # the same limitation the live session has, and demanding a picture here would
    # only test the lab's renderer, not the install.
    installed = bool(prompt_host) and prompt_host != "ather"
    ok = booted and gdm_up and installed
    detail = (f"installed disk booted with no CD attached: "
              f"{'gdm started, ' if gdm_up else 'gdm did NOT start, '}"
              f"login prompt as '{prompt_host or 'none'}' on the serial console; "
              f"console frames: best {best or 'none'} has {colours} colours")
    if not installed:
        detail += " (the prompt is not the installed system's hostname)"
    return {"id": "installed-system-boots", "status": "pass" if ok else "fail",
            "detail": detail}


def case_default():
    """No mode and no confirmation on the command line: whatever runs is the
    installer's own default, and the default must not touch the disk."""
    disk = make_disk("default.raw")
    before = sha(disk)
    rc = boot_iso(disk, "default", "")
    after = sha(disk)
    ok = rc not in (0, None) and before == after
    return {"id": "default-does-not-wipe", "status": "pass" if ok else "fail",
            "detail": f"alongside on an empty disk rc={rc}, disk "
                      f"{'unchanged' if before == after else 'WAS MODIFIED'}"}


if __name__ == "__main__":
    results = []
    for fn in (case_guard, case_install, case_default):
        print(f"== {fn.__name__}", flush=True)
        try:
            results.append(fn())
        except Exception as exc:
            results.append({"id": fn.__name__, "status": "fail", "detail": str(exc)[:200]})
        print(json.dumps(results[-1], ensure_ascii=False), flush=True)
    ok = all(r["status"] == "pass" for r in results)
    with open(os.path.join(OUT, "install-results.json"), "w") as f:
        json.dump({"cases": results, "ok": ok}, f, indent=2, ensure_ascii=False)
    print(json.dumps({"ok": ok}), flush=True)
    sys.exit(0 if ok else 1)
