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
        self.last_ok = True
        self.f.write(json.dumps(obj) + "\n")
        self.f.flush()
        while True:
            line = self.f.readline()
            if not line:
                return None
            msg = json.loads(line)
            if "error" in msg:
                # QMP rejects a bad key name with an error and sends nothing. Swallowing
                # that turned every ctrl_l/alt_l/shift_l chord into a frame that looked
                # like "the shortcut does nothing" - which is how five runs were read as
                # evidence about the image instead of about this file.
                self.last_ok = False
                print(f"  QMP ERROR for {obj.get('execute')}: {msg['error']}", flush=True)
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

    def shot_ok(self, name):
        """A frame whose name carries whether the input before it was accepted.

        A rejected chord sends nothing, and a screen that did not change then proves
        nothing about the image. -INVALID in the name makes that impossible to read as
        a measurement later."""
        return self.shot(f"{name}-{'OK' if getattr(self, 'last_ok', True) else 'INVALID'}.png")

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



QCODES = {
    " ": "spc", "-": "minus", ".": "dot", "/": "slash", "_": "minus",
    "0": "0", "1": "1", "2": "2", "3": "3", "4": "4",
    "5": "5", "6": "6", "7": "7", "8": "8", "9": "9",
}


def qtype(q, text):
    """Type an ASCII command into whatever has the keyboard.

    The run dialog is the only way to start an app from the outside without
    knowing where its icon sits, and every command here is ASCII, so a small
    table of qcodes is enough."""
    for ch in text:
        code = QCODES.get(ch, ch.lower() if ch.isalpha() else None)
        if code is None:
            continue
        q.key(code)
        time.sleep(0.03)


def main():
    accel = KVM
    qlog = os.path.join(OUT, "qemu.log")
    proc = subprocess.Popen(BASE + ["-cdrom", ISO, "-boot", "d"],
                            stdout=open(qlog, "w"),
                            stderr=subprocess.STDOUT)
    time.sleep(4)
    if proc.poll() is not None:
        BASE[:] = [a for a in BASE if a != "-enable-kvm"]
        for i, a in enumerate(BASE):
            if a == "-cpu" and i + 1 < len(BASE):
                BASE[i + 1] = "max"
        proc = subprocess.Popen(BASE + ["-cdrom", ISO, "-boot", "d"],
                                stdout=open(qlog, "w"),
                                stderr=subprocess.STDOUT)
        time.sleep(4)
    print(f"  qemu pid {proc.pid}", flush=True)
    q = Qmp(QMP)

    up = False
    probe = os.path.join(OUT, "probe.png")
    for i in range(45):
        time.sleep(2)
        q.cmd({"execute": "screendump", "arguments": {"filename": probe, "format": "png"}})
        bright = panel_bright(probe)
        print(f"  t+{(i + 1) * 2}s bright pixels in the top rows: {bright}", flush=True)
        if bright > 30:
            up = True
            break
    print(f"  session up: {up}", flush=True)
    if not up:
        q.shot("00-not-up.png")
        proc.terminate()
        sys.exit(1)
    time.sleep(8)
    q.key("esc")
    time.sleep(3)
    q.shot("00-desktop.png")

    # One question, four frames: does the keyboard reach a window that was opened from
    # the app grid? alt+F4 did nothing in run 53137295753 (frames 20-files-open.png and
    # 21-alt-f4.png are identical to the pixel), and so did Ctrl+Shift+N, while a click
    # on the close button did close the window. Two readings fit that: the keys never
    # arrive, or the window never takes keyboard focus. Ctrl+L tells them apart - it is
    # two keys and it opens a visible location bar if the window has the keyboard.

    # On this image the extension no longer opens the quick settings menu, so the
    # desktop is clean and Super is measured on nothing but Super.
    #
    # The two questions, in order. First: does the keyboard reach the shell at all -
    # Super alone, on an empty desktop, no menu anywhere. Second: do the modifiers reach
    # it, or only the letters - because a chord whose modifier is dropped arrives as a
    # bare letter, and a bare "a" in the file manager starts type-ahead while Ctrl+A
    # selects every item. Those two frames cannot be confused with each other.
    q.shot("30-desktop.png")
    q.key("meta_l")
    time.sleep(4)
    q.shot_ok("31-super")
    q.key("esc")
    time.sleep(3)
    q.shot_ok("32-after-esc")

    q.chord("meta_l", "a")
    time.sleep(4)
    q.shot_ok("33-super-a")
    q.pointer(579, 562)
    time.sleep(1)
    q.click()
    time.sleep(10)
    q.shot("40-files.png")

    # The chord, then the bare letter, with the focus put on the grid first: a click on
    # a folder, then Ctrl+A, then Esc, then the same click again, then "a". Without that
    # click the focus may sit on the sidebar, which has no select-all, and Ctrl+A would
    # read as "nothing" for a reason that has nothing to do with the key.
    q.pointer(400, 300)
    time.sleep(1)
    q.click()
    time.sleep(2)
    q.shot("40b-clicked-folder.png")
    q.chord("ctrl", "a")
    time.sleep(3)
    q.shot_ok("41-ctrl-a")
    q.key("esc")
    time.sleep(2)
    q.shot_ok("42-after-esc")
    q.pointer(400, 300)
    time.sleep(1)
    q.click()
    time.sleep(2)
    q.shot("42b-clicked-again.png")
    q.key("a")
    time.sleep(3)
    q.shot_ok("43-a-alone")
    q.key("esc")
    time.sleep(2)

    # a window manager chord, on a window that has just been clicked, so focus cannot
    # be the reason it does nothing
    q.pointer(640, 400)
    time.sleep(1)
    q.click()
    time.sleep(2)
    q.shot("44-clicked.png")
    q.chord("meta_l", "up")
    time.sleep(3)
    q.shot_ok("45-super-up")
    q.chord("meta_l", "down")
    time.sleep(3)
    q.shot_ok("46-super-down")
    q.chord("alt", "f4")
    time.sleep(4)
    q.shot_ok("47-alt-f4")
    q.chord("meta_l", "h")
    time.sleep(3)
    q.shot_ok("48-super-h")

    proc.terminate()
    try:
        proc.wait(timeout=30)
    except subprocess.TimeoutExpired:
        proc.kill()

    frames = sorted(f for f in os.listdir(OUT) if f.endswith(".png") and f != "probe.png")
    print(f"  frames written: {len(frames)} -> {', '.join(frames)}", flush=True)
    for f in frames:
        print(f"  {f}: {colours(os.path.join(OUT, f))} distinct colours", flush=True)


if __name__ == "__main__":
    main()
