#!/usr/bin/env python3
"""Boot the live ISO in the lab and photograph the surfaces a person opens.

The lab pass that runs in the build photographs the desktop and the greeter, and
nothing else: the quick settings panel, the overview, the app grid and the lock
screen are all one click or one key away and have never been seen. This pass opens
each of them and takes a real frame, so a claim about how they look is a claim
about a photograph of a running system.

Usage: capture-menus.py <iso> <outdir>
"""
import json
import os
import socket
import shutil
import subprocess
import sys
import time

ISO = os.path.abspath(sys.argv[1])
OUT = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else "ci-out/menus")
os.makedirs(OUT, exist_ok=True)
QMP = os.path.join(OUT, "qmp.sock")
SERIAL = os.path.join(OUT, "serial.log")
for p in (QMP, SERIAL):
    if os.path.exists(p):
        os.unlink(p)

KVM = ["-enable-kvm"] if os.path.exists("/dev/kvm") else []
CPU = ["-cpu", "host"] if KVM else ["-cpu", "max"]
print(f"  acceleration: {'kvm' if KVM else 'none, /dev/kvm is absent'}", flush=True)

BASE = ["qemu-system-x86_64", "-machine", "q35"] + CPU + KVM + [
    "-m", "8192", "-smp", "4",
    "-device", "VGA,edid=on,xres=1280,yres=800,vgamem_mb=64",
    "-device", "virtio-tablet-pci",
    "-smbios", "type=1,serial=ATHER-LAB",
    "-display", "none",
    "-serial", f"file:{SERIAL}",
    "-qmp", f"unix:{QMP},server=on,wait=off",
    "-no-reboot",
]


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

    def wake(self):
        """Touch the session so the screen is not blanked when the frame is taken.

        Emulated (no kvm) the guest takes three minutes to reach a panel, and the
        screen had already blanked by the time the first frame was written: five
        frames of one colour, every one of them a black rectangle."""
        self.pointer(600, 400)
        self.key("shift")
        time.sleep(1.5)
        self.pointer(900, 300)
        time.sleep(0.5)

    def shot(self, name):
        self.wake()
        path = os.path.join(OUT, name)
        try:
            self.cmd({"execute": "screendump",
                      "arguments": {"filename": path, "format": "png"}})
        except Exception as exc:
            print(f"  screendump {name} failed: {exc}", flush=True)
        ok = os.path.exists(path)
        print(f"  frame {name}: {'written' if ok else 'MISSING'}", flush=True)
        return ok

    def shot_now(self, name):
        """A frame with no pointer move and no key press.

        The login screen is on this image for a second or two before automatic login
        takes it away again, and shot() spends two of them waking the session."""
        path = os.path.join(OUT, name)
        try:
            self.cmd({"execute": "screendump",
                      "arguments": {"filename": path, "format": "png"}})
        except Exception as exc:
            print(f"  screendump {name} failed: {exc}", flush=True)
        ok = os.path.exists(path)
        print(f"  frame {name}: {'written' if ok else 'MISSING'}", flush=True)
        return ok

    def key(self, qcode):
        return self.cmd({"execute": "send-key",
                         "arguments": {"keys": [{"type": "qcode", "data": qcode}]}})

    def chord(self, *qcodes):
        return self.cmd({"execute": "send-key",
                         "arguments": {"keys": [{"type": "qcode", "data": q}
                                                for q in qcodes]}})

    def pointer(self, x, y, width=1280, height=800):
        return self.cmd({"execute": "input-send-event", "arguments": {"events": [
            {"type": "abs", "data": {"axis": "x", "value": int(x * 32767 / width)}},
            {"type": "abs", "data": {"axis": "y", "value": int(y * 32767 / height)}}]}})

    def click(self, button="left"):
        return self.cmd({"execute": "input-send-event", "arguments": {"events": [
            {"type": "btn", "data": {"down": True, "button": button}},
            {"type": "btn", "data": {"down": False, "button": button}}]}})


def colours(path):
    """How many distinct colours a frame carries.

    A black screen has one; a painted desktop has hundreds. This is how the pass
    knows the session is up rather than counting seconds and hoping."""
    try:
        from PIL import Image
        im = Image.open(path).convert("RGB")
        im.thumbnail((320, 200))
        return len(set(im.getdata()))
    except Exception:
        return 0


def panel_bright(path):
    """Bright pixels in the top forty rows.

    The top bar's clock and status icons are near-white; plymouth's splash has
    nothing in those rows at all. This is the difference between a boot and a
    session, which a colour count cannot tell apart."""
    try:
        from PIL import Image
        im = Image.open(path).convert("L")
        w, h = im.size
        top = im.crop((0, 0, w, 40))
        return sum(1 for p in top.getdata() if p > 140)
    except Exception:
        return 0


def text_bands(path, box):
    """Bands of text in a region of a frame, as (top, bottom) rows.

    The power menu's rows are not at fixed heights: run 52954838106's menu carried
    one item more than the run before it, so the height that was right once landed
    in the gap under «إطفاء الحاسوب...» and only dismissed the menu."""
    try:
        from PIL import Image
        im = Image.open(path).convert("L").crop(box)
        w, h = im.size
        px = im.load()
        bands, start, last = [], None, None
        for y in range(h):
            values = [px[x, y] for x in range(w)]
            is_text = max(values) > 200 and sum(1 for v in values if v > 110) >= 3
            if is_text:
                if start is None:
                    start = y
                last = y
            elif start is not None and y - last > 5:
                bands.append((start + box[1], last + box[1]))
                start = last = None
        if start is not None:
            bands.append((start + box[1], last + box[1]))
        return [b for b in bands if b[1] - b[0] + 1 >= 6]
    except Exception as exc:
        print(f"  could not read the frame for its text rows: {exc}", flush=True)
        return []


def logout_row(path):
    """The centre of the power menu's last row, which is always «تسجيل الخروج...»."""
    bands = text_bands(path, (20, 100, 385, 332))
    print(f"  power menu text rows: {bands}", flush=True)
    if len(bands) < 2:
        return None
    top, bottom = bands[-1]   # bands[0] is the menu's own title, not an item
    return (top + bottom) // 2


def end_session_dialog(path):
    """Whether a frame is the end-session dialog, measured rather than assumed.

    The dialog dims the whole screen - mean brightness 6.5 against 10.8 to 20.8 for
    every other surface photographed here - and carries the account name in white at
    its top. Both numbers are printed so the answer is checkable."""
    try:
        from PIL import Image, ImageStat
        im = Image.open(path).convert("L")
        mean = ImageStat.Stat(im).mean[0]
        title = max(im.crop((580, 340, 700, 368)).getdata())
        print(f"  end-session check on {os.path.basename(path)}: mean {mean:.2f}, "
              f"title max {title}", flush=True)
        return mean < 10 and title > 200
    except Exception as exc:
        print(f"  could not measure {path}: {exc}", flush=True)
        return False


def serial_since(offset):
    try:
        with open(SERIAL, "rb") as f:
            f.seek(offset)
            return f.read().decode("utf-8", "replace")
    except OSError:
        return ""


def serial_size():
    try:
        return os.path.getsize(SERIAL)
    except OSError:
        return 0


def wait_for_greeter(q, since, deadline=45):
    """Photograph the login screen the moment its own shell says it is up.

    The greeter writes its own line into this serial log - runs 52924615744 and
    52929096005 both carry «ATHER: greeter theme loaded» - so the line arriving is
    the login screen arriving, and a frame taken then is the login screen rather
    than the session that replaced it."""
    end = time.time() + deadline
    while time.time() < end:
        text = serial_since(since)
        if "greeter theme loaded" in text or "greeter mode" in text:
            print(f"  the greeter logged itself at t+{deadline - (end - time.time()):.0f}s", flush=True)
            q.shot_now("07-greeter.png")
            time.sleep(1.5)
            q.shot_now("08-greeter-later.png")
            return True
        time.sleep(0.5)
    print(f"  no «greeter theme loaded» line in {deadline}s of serial log after the "
          f"logout click: the login screen never started", flush=True)
    return False


def main():
    # try the accelerator, and fall back rather than fail the run: /dev/kvm
    # existing does not mean this machine can use it
    accel = KVM
    qlog = os.path.join(OUT, "qemu.log")
    proc = subprocess.Popen(BASE + ["-cdrom", ISO, "-boot", "d"],
                            stdout=open(qlog, "w"),
                            stderr=subprocess.STDOUT)
    time.sleep(4)
    if proc.poll() is not None:
        print("  qemu refused to start with kvm, its own words:", flush=True)
        try:
            print(open(qlog, errors="replace").read()[-2000:], flush=True)
        except OSError:
            pass
        BASE[:] = [a for a in BASE if a not in ("-enable-kvm",)]
        for i, a in enumerate(BASE):
            if a == "-cpu" and i + 1 < len(BASE):
                BASE[i + 1] = "max"
        proc = subprocess.Popen(BASE + ["-cdrom", ISO, "-boot", "d"],
                                stdout=open(qlog, "w"),
                                stderr=subprocess.STDOUT)
        time.sleep(4)
        if proc.poll() is not None:
            print("  qemu would not start at all, its own words:", flush=True)
            try:
                print(open(qlog, errors="replace").read()[-2000:], flush=True)
            except OSError:
                pass
            sys.exit(1)
        print("  running without kvm", flush=True)
    print(f"  qemu pid {proc.pid}", flush=True)
    q = Qmp(QMP)

    # wait for the panel, not for a stopwatch and not for "some colours".
    # The first attempt counted colours and called plymouth's splash a session:
    # five frames of the boot logo, every one of them reported as a surface. The
    # panel's clock and status icons are bright pixels in the top forty rows, and
    # the splash has none there, so that is the signal.
    up = False
    probe = os.path.join(OUT, "probe.png")
    # the login screen is on screen before the session is, and it is the one surface
    # nobody has photographed from this image: the greeter's own dconf now carries a
    # wallpaper, our icon theme and one keyboard layout, and none of that can be
    # claimed without a frame. So every probe taken while the panel is still dark is
    # kept, and the login screen is whichever of them turns out to be one.
    gdir = os.path.join(OUT, "greeter")
    os.makedirs(gdir, exist_ok=True)
    # two seconds, not eight: the login screen on this image is on screen only while
    # gdm waits for the automatic login, and the pass that probed every eight seconds
    # saw the splash at t+48 and the session at t+56 and never the greeter between
    for i in range(45):
        time.sleep(2)
        q.cmd({"execute": "screendump", "arguments": {"filename": probe, "format": "png"}})
        bright = panel_bright(probe)
        print(f"  t+{(i + 1) * 2}s bright pixels in the top rows: {bright}", flush=True)
        if bright > 30:
            up = True
            break
        try:
            shutil.copyfile(probe, os.path.join(gdir, f"early-{(i + 1) * 2:03d}.png"))
        except OSError as exc:
            print(f"  kept no early frame at t+{(i + 1) * 2}s: {exc}", flush=True)
    print(f"  session up: {up}", flush=True)
    if not up:
        q.shot("00-not-up.png")
        sys.exit(1)
    # the shell draws the panel before the session has finished starting, and a
    # first-run dialog or the wallpaper still settling would land in the frames
    time.sleep(8)

    # the session on this image comes up in the overview, not on the desktop: the
    # first real pass photographed the overview four times and named it the
    # desktop, the quick settings panel and the app grid. Escape leaves it first.
    q.key("esc")
    time.sleep(3)
    q.shot("01-desktop.png")

    # the quick settings panel. The session is RTL, so the status cluster - power,
    # volume, network - sits at the LEFT end of the bar, not the right; the clock in
    # the middle opens the calendar instead, which is what the first attempt
    # photographed twice and called a quick settings panel.
    q.pointer(50, 15)
    time.sleep(1)
    q.click()
    time.sleep(4)
    q.shot("02-quick-settings.png")
    q.key("esc")
    time.sleep(3)

    # the overview
    q.chord("meta_l")
    time.sleep(4)
    q.shot("03-overview.png")

    # the app grid: Super+A is the shell's own binding for it, and a click on the
    # nine-dot button only worked while the pointer happened to be over the dock
    q.chord("meta_l", "a")
    time.sleep(4)
    q.shot("04-app-grid.png")
    q.key("esc")
    time.sleep(3)

    # the login screen is hidden by the automatic login, so the pass asks the session
    # to log out and photographs what comes up. The power button sits at the LEFT end
    # of the quick settings panel in an RTL session, which is where frame 02 shows it.
    q.pointer(50, 15)
    time.sleep(1)
    q.click()
    time.sleep(3)
    q.pointer(30, 62)
    time.sleep(1)
    q.click()
    time.sleep(3)
    q.shot("06-power-menu.png")

    # «تسجيل الخروج...» is the last row of that menu, and its height is read out of
    # the frame instead of remembered: the menu carried four items in run 52954838106
    # and three in 52924615744, and the height that was right for one dismissed the
    # other without logging out.
    row = logout_row(os.path.join(OUT, "06-power-menu.png"))
    if row is None:
        print("  no logout row found in the power menu frame, not clicking blind", flush=True)
    else:
        print(f"  clicking the logout row at y={row}", flush=True)
        q.pointer(200, row)
        time.sleep(1)
        q.click()
        time.sleep(5)
    q.shot("07-logout-dialog.png")

    # Log Out opens the end-session dialog first, with «اخرج» as its left button at
    # 548,454 in every frame that carried one (runs 52874172117 and 52924615744).
    # Clicking that blind when the dialog is not there dismisses something else.
    before = serial_size()
    if end_session_dialog(os.path.join(OUT, "07-logout-dialog.png")):
        q.pointer(548, 454)
        time.sleep(1)
        q.click()
        wait_for_greeter(q, before)
    else:
        print("  the end-session dialog is not in that frame, so the logout click is "
              "skipped rather than fired at whatever is on screen", flush=True)
        q.shot_now("08-greeter-later.png")

    # the lock screen, if a session is still there to lock
    q.chord("meta_l", "l")
    time.sleep(6)
    q.shot("05-lock-screen.png")

    time.sleep(2)
    proc.terminate()
    try:
        proc.wait(timeout=30)
    except subprocess.TimeoutExpired:
        proc.kill()

    frames = sorted(f for f in os.listdir(OUT) if f.endswith(".png") and f != "probe.png")
    print(f"  frames written: {len(frames)} -> {', '.join(frames)}", flush=True)
    for f in frames:
        print(f"  {f}: {colours(os.path.join(OUT, f))} distinct colours", flush=True)
    if not frames:
        sys.exit(1)


if __name__ == "__main__":
    main()
