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

# every 60-second timeout in the session (the wallpaper, the portals, the
# screensaver state) is the guest being starved by emulation. Use the
# accelerator when the runner has one, and say which way it went.
# -cpu takes one value only: passing max and host together makes qemu refuse to
# start at all, which is how the run after the last one died with no frames.
KVM = ["-enable-kvm"] if os.path.exists("/dev/kvm") else []
CPU = ["-cpu", "host"] if KVM else ["-cpu", "max"]
print(f"  acceleration: {'kvm' if KVM else 'none, /dev/kvm is absent'}", flush=True)

BASE = ["-machine", "q35"] + CPU + ["-m", "8192", "-smp", "4",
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

    def chord(self, *qcodes):
        try:
            self.cmd({"execute": "send-key",
                      "arguments": {"keys": [{"type": "qcode", "data": q}
                                             for q in qcodes]}})
            return True
        except Exception as exc:
            print(f"  could not press {'+'.join(qcodes)}: {exc}", flush=True)
            return False

    def pointer(self, x, y, width=1280, height=800):
        """Put the pointer at an absolute place on the guest's screen.

        The lab has never been able to do this, so every hover-driven behaviour -
        the bar and the dock coming back when the pointer reaches an edge - has been
        written but never seen. The tablet device makes the position absolute."""
        try:
            self.cmd({"execute": "input-send-event", "arguments": {"events": [
                {"type": "abs", "data": {"axis": "x",
                                         "value": int(x * 32767 / width)}},
                {"type": "abs", "data": {"axis": "y",
                                         "value": int(y * 32767 / height)}}]}})
            return True
        except Exception as exc:
            print(f"  could not move the pointer to {x},{y}: {exc}", flush=True)
            return False

    def text(self, word):
        """Type a word one key at a time.

        send-key presses a list as a chord, so a word has to go one qcode per
        call to come out in order."""
        names = {" ": "spc", "-": "minus", "/": "slash", ".": "dot"}
        for ch in word:
            if not self.key(names.get(ch, ch)):
                return False
            time.sleep(0.06)
        return True

    def click(self, button="right"):
        """Press and release a mouse button where the pointer already is."""
        try:
            self.cmd({"execute": "input-send-event", "arguments": {"events": [
                {"type": "btn", "data": {"down": True, "button": button}},
                {"type": "btn", "data": {"down": False, "button": button}}]}})
            return True
        except Exception as exc:
            print(f"  could not click {button}: {exc}", flush=True)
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


def colour_count(path):
    try:
        from PIL import Image
    except ImportError:
        return 0
    try:
        im = Image.open(path).convert("RGB")
        return len(im.getcolors(1_000_000) or [])
    except Exception:
        return 0


def session_visible(q, mdir):
    """Put the user's session on screen before photographing it.

    gdm decides which seat the session gets and does not always pick the same
    one: run 81's session sat on tty3 while this script pressed ctrl+alt+f2 for
    tty2, so every frame from 330s on was a getty login prompt and the run read
    as a dead session. Try each seat and keep the one that actually carries the
    desktop, measured as colour count rather than assumed."""
    best = (0, None)
    for n in (1, 2, 3, 4, 5):
        q.chord("ctrl", "alt", f"f{n}")
        time.sleep(3)
        name = f"vt-f{n}.png"
        if not q.shot(name, mdir):
            continue
        c = colour_count(os.path.join(mdir, name))
        print(f"  seat tty{n}: {c} colours", flush=True)
        if c > best[0]:
            best = (c, n)
    if best[1] is None:
        print("  no seat could be photographed", flush=True)
        return None
    q.chord("ctrl", "alt", f"f{best[1]}")
    time.sleep(2)
    for n in (1, 2, 3, 4, 5):
        p = os.path.join(mdir, f"vt-f{n}.png")
        if os.path.exists(p) and n != best[1]:
            os.unlink(p)
    print(f"  the session is on tty{best[1]} ({best[0]} colours); staying there", flush=True)
    return best[1]


def menu_pass(iso):
    """Photograph the image's own boot menu, on the ISO itself.

    The menu is a designed screen, so it has to be captured from a real boot of
    the image rather than skipped by booting the kernel directly."""
    mdir = os.path.join(OUT, "main")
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
            # the image switches its autologin off only when this string says the
            # machine is the lab, because gdm's own login screen is the one surface
            # nobody has photographed and autologin skips it entirely
            "-smbios", "type=1,serial=ATHER-LAB",
            "-display", "none", "-serial", f"file:{ser}",
            "-qmp", f"unix:{qmp},server=on,wait=off", "-no-reboot",
            "-device", "virtio-tablet-pci"]
    # try the accelerator, and fall back rather than fail the run: /dev/kvm
    # existing does not mean this machine can use it
    proc = None
    for accel in ([KVM, []] if KVM else [[]]):
        qlog = os.path.join(mdir, "qemu.log")
        proc = subprocess.Popen(["qemu-system-x86_64"] + args
                                + VIDEO + accel + ["-cdrom", iso, "-boot", "d"],
                                stdout=open(qlog, "w"),
                                stderr=subprocess.STDOUT)
        time.sleep(3)
        if proc.poll() is None:
            print(f"  menu pass: running {'with kvm' if accel else 'without kvm'}", flush=True)
            break
        print(f"  qemu refused to start with {'kvm' if accel else 'no accelerator'}:",
              flush=True)
        try:
            print(open(qlog, errors="replace").read()[-1500:], flush=True)
        except OSError:
            pass
        proc = None
    if proc is None:
        print("  menu pass: qemu would not start at all", flush=True)
        return []
    q = Qmp(qmp)
    shots = []
    installer_started = False
    t0 = time.time()
    # this path reaches plymouth at 30 seconds, so it is the one that can
    # paint a desktop; the window is long enough to see it if it does
    for at in (8, 12, 16, 20, 30, 45, 60, 90, 120, 150, 180, 210, 240, 270,
               300, 330, 360, 390, 420, 480, 540, 600, 660, 720, 780, 840, 900):
        while time.time() - t0 < at:
            if proc.poll() is not None:
                break
            time.sleep(1)
        if proc.poll() is not None:
            break
        if at == 660 and not installer_started:
            # the pointer to the top edge: the bar should come back, stay for the
            # hold time, and go again after the delay. Three frames, one behaviour.
            try:
                q.pointer(640, 2)
                time.sleep(2)
                q.shot("reveal-top.png", mdir)
                shots.append("reveal-top.png")
                print("  pointer to the top edge, photographed the reveal", flush=True)
                q.pointer(640, 400)
                time.sleep(24)
                q.shot("reveal-gone.png", mdir)
                shots.append("reveal-gone.png")
                print("  pointer away, photographed 24s later", flush=True)
            except Exception as exc:
                print(f"  the hover proof did not run: {exc}", flush=True)
        if at in (600, 900):
            # the extension says what it did in the guest's journal, and the serial
            # console only carries the boot-time diag. Printing the matching lines
            # here is the difference between reading a frame and guessing at it.
            try:
                txt = open(ser, errors="replace").read()
                lines = [ln for ln in txt.splitlines() if "ather-widgets" in ln]
                print(f"  ather-widgets journal at {at}s:", flush=True)
                for ln in lines[-12:]:
                    print(f"    {ln}", flush=True)
            except OSError as exc:
                print(f"  could not read the serial log: {exc}", flush=True)

        name = (f"install-{at:03d}.png" if installer_started
                else f"menu-{at:03d}.png")
        if q.shot(name, mdir):
            shots.append(name)
        print(f"  {'install' if installer_started else 'menu'} shot at {at}s", flush=True)
        if at == 210:
            session_visible(q, mdir)
        if at == 150:
            # the app grid first: the folder names come from gnome-shell's own
            # catalogue, so the merged Arabic words show there before anywhere else
            q.chord("meta_l", "a")
            print("  opened the app grid", flush=True)
        if at == 180:
            q.key("esc")
            time.sleep(1)
            q.chord("meta_l")
            time.sleep(2)
            q.text("settings")
            time.sleep(1)
            q.enter()
            print("  opened the settings app", flush=True)
        if at == 210:
            # the appearance row of the settings sidebar: the window is 1060x630 in
            # the middle of a 1280x800 screen, so the row sits at the same place in
            # every run, and run 82's frame is where these numbers were measured
            q.pointer(1080, 345)
            time.sleep(1)
            q.click("left")
            print("  clicked the appearance row", flush=True)
        if at == 240:
            q.chord("alt_l", "f4")
            time.sleep(2)
            q.chord("meta_l")
            time.sleep(2)
            q.text("terminal")
            time.sleep(1)
            q.enter()
            print("  opened the terminal", flush=True)
        if at == 270:
            # our file manager, on a folder that actually has pictures in it
            q.text("ather-files --path /usr/share/ather/branding/installer")
            time.sleep(1)
            q.enter()
            print("  started the file manager", flush=True)
        if at == 300:
            q.pointer(400, 300)
            time.sleep(1)
            q.click("left")
            time.sleep(0.12)
            q.click("left")
            print("  double-clicked a picture to open the viewer", flush=True)
        if at == 330:
            # run 86 pressed Alt+F4 here and the file manager stayed on screen for the
            # rest of the pass, so the installer was never asked for. The viewer's own
            # close button is at 145,118 - measured in that frame - and it is the
            # control the application actually draws.
            q.pointer(145, 118)
            time.sleep(1)
            q.click("left")
            time.sleep(2)
            print("  closed the file manager with its own close button", flush=True)
        if at == 360:
            q.pointer(640, 400)
            time.sleep(1)
            q.click("left")
            time.sleep(1)
            # the installer, typed into the terminal that is still open behind it
            q.text("liveinst")
            time.sleep(1)
            q.enter()
            installer_started = True
            print("  asked the session to start liveinst", flush=True)
        if at == 390:
            # run 84 stopped here: pkexec put up "Authentication is required to run
            # the installer" and nothing typed into it. The polkit rule should stop
            # that dialog appearing at all; this is the fallback if it did not.
            q.text("ather")
            time.sleep(1)
            q.enter()
            print("  answered the authentication dialog if it was up", flush=True)
        if at == 480 and not installer_started:
            # the app grid is a designed surface and it cannot be judged from a
            # bare desktop, so open it here and photograph it. Guarded: a key
            # the guest ignores costs a frame, not the run.
            try:
                q.chord("meta_l", "a")
                time.sleep(4)
                if q.shot("grid-480.png", mdir):
                    shots.append("grid-480.png")
                print("  opened the app grid and photographed it", flush=True)
            except Exception as exc:
                print(f"  could not open the app grid: {exc}", flush=True)
        if at == 540 and not installer_started:
            # a settings window, through the overview's own search, so the icon
            # family is photographed inside a real application
            try:
                q.key("esc")
                time.sleep(1)
                q.key("esc")
                time.sleep(2)
                q.chord("meta_l")
                time.sleep(2)
                for c in "settings":
                    q.key(c)
                    time.sleep(0.2)
                time.sleep(1)
                q.enter()
                time.sleep(8)
                if q.shot("settings-540.png", mdir):
                    shots.append("settings-540.png")
                print("  opened settings and photographed it", flush=True)
            except Exception as exc:
                print(f"  could not open settings: {exc}", flush=True)
        if at == 90:
            # plymouth hides the kernel log. Escape puts it back, so the rest of
            # the window shows what dracut is actually doing instead of a
            # spinner that says nothing.
            q.key("esc")
            print("  pressed Escape to reveal the console behind plymouth", flush=True)
    if proc.poll() is None:
        proc.kill()
    return shots


def greeter_pass(iso):
    """Photograph gdm's own login screen, on a boot that stops there.

    The image logs in by itself, so the greeter is never on screen in the main
    pass. This boots the same ISO with a different SMBIOS serial, which is the
    only thing that switches autologin off in the image, and stops after the
    greeter has been photographed. It is short on purpose: nothing else happens
    on this boot."""
    gdir = os.path.join(OUT, "greeter")
    os.makedirs(gdir, exist_ok=True)
    qmp = os.path.join(gdir, "qmp.sock")
    ser = os.path.join(gdir, "serial.log")
    for p in (qmp,):
        if os.path.exists(p):
            os.unlink(p)
    open(ser, "w").close()
    args = ["-machine", "q35", "-cpu", "max", "-m", "8192", "-smp", "4",
            "-smbios", "type=1,serial=ATHER-LAB-GREETER",
            "-display", "none", "-serial", f"file:{ser}",
            "-qmp", f"unix:{qmp},server=on,wait=off", "-no-reboot",
            "-device", "virtio-tablet-pci"]
    proc = None
    for accel in ([KVM, []] if KVM else [[]]):
        qlog = os.path.join(gdir, "qemu.log")
        proc = subprocess.Popen(["qemu-system-x86_64"] + args + VIDEO + accel
                                + ["-cdrom", iso, "-boot", "d"],
                                stdout=open(qlog, "w"),
                                stderr=subprocess.STDOUT)
        time.sleep(3)
        if proc.poll() is None:
            break
        print("  greeter pass: qemu refused to start", flush=True)
        proc = None
    if proc is None:
        return []
    q = Qmp(qmp)
    shots = []
    t0 = time.time()
    for at in (45, 60, 75, 90, 120):
        while time.time() - t0 < at:
            if proc.poll() is not None:
                break
            time.sleep(1)
        if proc.poll() is not None:
            break
        name = f"greeter-{at:03d}.png"
        if q.shot(name, gdir):
            shots.append(name)
        print(f"  greeter shot at {at}s", flush=True)
    try:
        proc.terminate()
        proc.wait(timeout=15)
    except Exception:
        proc.kill()
    return shots


def main():
    t0 = time.time()
    # One path only: boot the image the way a person does. The direct-kernel
    # path is gone. It photographed SeaBIOS and iPXE while reporting frames,
    # and the ISO path already proves everything it was there to prove.
    greeter_shots = greeter_pass(ISO)
    print(f"greeter frames: {len(greeter_shots)}", flush=True)
    menu_shots = menu_pass(ISO)
    print(f"frames: {len(menu_shots)}", flush=True)
    try:
        from PIL import Image
    except ImportError:
        print("no PIL on the runner", flush=True)
        return 0
    text = open(os.path.join(OUT, "main", "serial.log"), errors="replace").read() \
        if os.path.exists(os.path.join(OUT, "main", "serial.log")) else ""
    print(f"serial lines: {len(text.splitlines())}", flush=True)
    # print it as well as uploading it: an artifact path that misses the file
    # costs a whole run to find out, and this run's diagnostics were lost that way
    if text.strip():
        print("--- serial console ---", flush=True)
        print(text[-12000:], flush=True)
        print("--- end serial console ---", flush=True)
    print("\nframe                                   size        colours  largest", flush=True)
    paths = []
    for sub in ("greeter", "main"):
        d = os.path.join(OUT, sub)
        if os.path.isdir(d):
            paths += [os.path.join(d, n) for n in sorted(os.listdir(d)) if n.endswith(".png")]
    for path in paths:
        name = os.path.basename(path)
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
