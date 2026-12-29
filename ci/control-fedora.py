#!/usr/bin/env python3
"""Does Fedora's GNOME paint in this lab?

The question he asked: if Fedora works here and ours does not, the problem is in
our base; if Fedora paints nothing either, the lab is the variable. Same QEMU
machine, same display device, same capture path as the Ather lab. One variable
changed: the distribution.

Fedora's live ISO carries its own bootloader, so this boots the ISO the way a
person would, presses Enter on the menu, and photographs it at fixed intervals.
"""
import json
import os
import socket
import subprocess
import sys
import time

ISO = os.path.abspath(sys.argv[1])
OUT = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else "ci-out/fedora")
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

    def shot(self, name, where=None):
        path = os.path.join(where or SHOTS, name)
        try:
            self.cmd({"execute": "screendump",
                      "arguments": {"filename": path, "format": "png"}})
        except Exception as exc:
            print(f"  screendump {name} failed: {exc}", flush=True)
        return os.path.exists(path)

    def key(self, qcode):
        try:
            self.cmd({"execute": "send-key",
                      "arguments": {"keys": [{"type": "qcode", "data": qcode}]}})
            return True
        except Exception as exc:
            print(f"  could not press {qcode}: {exc}", flush=True)
            return False

    def enter(self):
        try:
            self.cmd({"execute": "send-key",
                      "arguments": {"keys": [{"type": "qcode", "data": "ret"}]}})
        except Exception as exc:
            print(f"  could not press Enter: {exc}", flush=True)


def boot_record_ok(iso):
    """The image has to carry a boot record, or the machine boots the network."""
    r = subprocess.run(["xorriso", "-indev", iso, "-report_el_torito", "plain"],
                       capture_output=True, text=True)
    text = (r.stdout + r.stderr).lower()
    ok = "el torito" in text and "boot" in text and "no boot" not in text
    print(f"  boot record: {'present' if ok else 'MISSING'}", flush=True)
    return ok


def image_cmdline(iso):
    """The command line the image itself boots with.

    A hand-written one is a guess at what livecd-creator produced, and a wrong
    guess hangs at switch-root with nothing on screen to say why."""
    cfg = os.path.join(OUT, "isolinux.cfg")
    r = subprocess.run(["xorriso", "-osirrox", "on", "-indev", iso,
                        "-extract", "/isolinux/isolinux.cfg", cfg],
                       capture_output=True, text=True)
    if not os.path.exists(cfg):
        print("  could not read /isolinux/isolinux.cfg from the image", flush=True)
        return None
    for line in open(cfg, errors="replace"):
        s = line.strip()
        if s.startswith("append"):
            return s[len("append"):].strip()
    return None


def menu_pass(iso):
    """Photograph the image's own boot menu, on the ISO itself.

    The menu is a designed screen, so it has to be captured from a real boot of
    the image rather than skipped by booting the kernel directly."""
    mdir = os.path.join(OUT, "menu")
    os.makedirs(mdir, exist_ok=True)
    if not boot_record_ok(iso):
        # photographing the firmware and calling it a menu is worse than nothing
        print("  menu pass: the image has no boot record; not booting it", flush=True)
        return []
    qmp = os.path.join(mdir, "qmp.sock")
    ser = os.path.join(mdir, "serial.log")
    if os.path.exists(qmp):
        os.unlink(qmp)
    open(ser, "w").close()
    args = ["-machine", "q35", "-cpu", "max", "-m", "8192", "-smp", "4",
            "-display", "none", "-serial", f"file:{ser}",
            "-qmp", f"unix:{qmp},server=on,wait=off", "-no-reboot"]
    proc = subprocess.Popen(["qemu-system-x86_64"] + args
                            + VIDEO + ["-cdrom", iso, "-boot", "d"],
                            stdout=open(os.path.join(mdir, "qemu.log"), "w"),
                            stderr=subprocess.STDOUT)
    time.sleep(3)
    if proc.poll() is not None:
        print("  menu pass: qemu would not start", flush=True)
        return []
    q = Qmp(qmp)
    shots = []
    t0 = time.time()
    # this path reaches plymouth at 30 seconds, so it is the one that can
    # paint a desktop; the window is long enough to see it if it does
    for at in (8, 12, 16, 20, 30, 45, 60, 90, 150, 210, 270, 330, 420,
               480, 540, 600, 660, 720, 780, 840, 900):
        while time.time() - t0 < at:
            if proc.poll() is not None:
                break
            time.sleep(1)
        if proc.poll() is not None:
            break
        name = f"menu-{at:03d}.png"
        if q.shot(name, mdir):
            shots.append(name)
        print(f"  menu shot at {at}s", flush=True)
        if at == 90:
            # plymouth hides the kernel log. Escape puts it back, so the rest of
            # the window shows what dracut is actually doing instead of a
            # spinner that says nothing.
            q.key("esc")
            print("  pressed Escape to reveal the console behind plymouth", flush=True)
    if proc.poll() is None:
        proc.kill()
    return shots


def main():
    t0 = time.time()
    menu_shots = menu_pass(ISO)
    print(f"menu pass frames: {len(menu_shots)}", flush=True)
    if os.path.exists(QMP):
        os.unlink(QMP)
    open(SERIAL, "w").close()
    # Boot the image's own kernel, the way the Debian lab does, instead of
    # sitting on its boot menu: livecd-creator writes an isolinux menu with no
    # timeout, so the machine waits there forever unless a key is pressed, and a
    # keypress lands wherever the selection happens to be.
    kdir = os.path.join(OUT, "kernel")
    os.makedirs(kdir, exist_ok=True)
    k, i = os.path.join(kdir, "vmlinuz"), os.path.join(kdir, "initrd.img")
    label = ""
    for cand in ("/isolinux/vmlinuz", "/isolinux/initrd.img"):
        pass
    if not (os.path.exists(k) and os.path.exists(i)):
        got = []
        # livecd-creator names the live kernel vmlinuz0 and its initramfs
        # initrd0.img, which is why the first three paths found nothing
        for d, kname, iname in (("isolinux", "vmlinuz0", "initrd0.img"),
                                ("isolinux", "vmlinuz", "initrd.img"),
                                ("syslinux", "vmlinuz", "initrd.img"),
                                ("images/pxeboot", "vmlinuz", "initrd.img")):
            # separately, so a missing initramfs does not make the kernel look
            # missing too: that is exactly what it did last run
            rk = subprocess.run(["xorriso", "-osirrox", "on", "-indev", ISO,
                                 "-extract", f"/{d}/{kname}", k],
                                capture_output=True, text=True)
            ri = subprocess.run(["xorriso", "-osirrox", "on", "-indev", ISO,
                                 "-extract", f"/{d}/{iname}", i],
                                capture_output=True, text=True)
            r = rk if rk.returncode else ri
            if r.returncode == 0 and os.path.exists(k) and os.path.exists(i):
                got.append(f"{d}/{kname}")
                print(f"  kernel from /{d}/{kname}", flush=True)
                break
            print(f"  no kernel at /{d}/{kname}", flush=True)
        if not got:
            print("  the image carries no kernel this script can find; listing it", flush=True)
            listing = subprocess.run(["xorriso", "-indev", ISO, "-find", "/", "-maxdepth", "2"],
                                     capture_output=True, text=True)
            print(listing.stdout[:4000], flush=True)
            return 1
    probe = subprocess.run(["xorriso", "-indev", ISO, "-pvd_info"],
                           capture_output=True, text=True)
    for line in probe.stdout.splitlines():
        if line.lower().startswith("volume id"):
            label = line.split(":", 1)[1].strip()
    print(f"  volume id: {label}", flush=True)
    own = image_cmdline(ISO)
    if own:
        print(f"  image cmdline: {own}", flush=True)
        tokens = [t for t in own.split() if not t.startswith("initrd=")]
        append = " ".join(tokens) + " console=ttyS0"
    else:
        append = (f"root=live:CDLABEL={label} rd.live.image rd.live.overlay.overlayfs=1 "
                  f"quiet console=tty0 console=ttyS0")
    print(f"  kernel pass cmdline: {append}", flush=True)
    proc = subprocess.Popen(["qemu-system-x86_64"] + BASE + VIDEO
                            + ["-kernel", k, "-initrd", i, "-append", append,
                               "-cdrom", ISO],
                            stdout=open(os.path.join(OUT, "qemu.log"), "w"),
                            stderr=subprocess.STDOUT)
    time.sleep(3)
    if proc.poll() is not None:
        print("qemu would not start", flush=True)
        return 1
    q = Qmp(QMP)
    # No key is sent. Pressing Enter on the isolinux menu landed in its
    # Troubleshooting submenu and stayed there for seven minutes; the image has
    # its own timeout and boots the default entry by itself.
    # this image takes ten minutes to reach switch-root in this lab, so the
    # window is long: a desktop that appears at minute twelve is still an answer
    for at in (20, 45, 90, 150, 210, 270, 300):
        while time.time() - t0 < at:
            if proc.poll() is not None:
                print(f"  guest exited before {at}s", flush=True)
                break
            time.sleep(1)
        if proc.poll() is not None:
            break
        q.shot(f"fedora-{at:03d}.png")
        print(f"  shot at {at}s", flush=True)
    if proc.poll() is None:
        proc.kill()
    try:
        from PIL import Image
    except ImportError:
        print("no PIL on the runner", flush=True)
        return 0
    print(f"\nmenu frames: {menu_shots}", flush=True)
    text = open(SERIAL, errors="replace").read() if os.path.exists(SERIAL) else ""
    print(f"serial lines: {len(text.splitlines())}", flush=True)
    print("\nframe                                   size        colours  largest", flush=True)
    for name in sorted(os.listdir(SHOTS)):
        path = os.path.join(SHOTS, name)
        try:
            im = Image.open(path).convert("RGB")
            cols = im.getcolors(1_000_000) or []
            top = max((c[0] for c in cols), default=0) / (im.width * im.height)
            print(f"{name:38s} {im.width}x{im.height:<6d} {len(cols):7d}  {top * 100:5.1f}%",
                  flush=True)
        except Exception as exc:
            print(f"{name}: {exc}", flush=True)
    return 0


sys.exit(main())
