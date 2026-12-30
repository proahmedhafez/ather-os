"""Everything the settings window says about the machine, read and written here.

The window is HTML, so nothing in the page may talk to the system directly.
Each command in COMMANDS is one question or one change, and every answer is a
plain dict the page can draw. Commands that touch hardware go through the tool
that owns it on Fedora: nmcli for the network, bluetoothctl for radios,
wpctl for sound, powerprofilesctl for the power profile, gsettings for the
desktop, and /sys for the battery.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from typing import Any

TIMEOUT = 8

SHELL_SCHEMA = "org.gnome.shell.extensions.ather.shell"
DOCK_SCHEMA = "org.gnome.shell.extensions.dash-to-dock"

ARABIC = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def arabic(value: Any) -> str:
    """Digits as the interface writes them: ١٥, ٥, ١٤:٠٨."""
    return str(value).translate(ARABIC)


def run(args: list[str], timeout: int = TIMEOUT) -> tuple[int, str, str]:
    if shutil.which(args[0]) is None:
        return 127, "", f"{args[0]} not installed"
    try:
        done = subprocess.run(  # noqa: S603 - fixed argv, no shell
            args,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return done.returncode, done.stdout, done.stderr
    except subprocess.TimeoutExpired:
        return 124, "", "timeout"
    except OSError as exc:  # pragma: no cover - environment dependent
        return 1, "", str(exc)


def gget(schema: str, key: str) -> str | None:
    code, out, _ = run(["gsettings", "get", schema, key])
    if code != 0:
        return None
    text = out.strip()
    if len(text) >= 2 and text[0] == "'" and text[-1] == "'":
        return text[1:-1]
    return text


def gset(schema: str, key: str, value: str) -> tuple[bool, str]:
    code, _, err = run(["gsettings", "set", schema, key, value])
    return code == 0, err.strip()


def terse(line: str, fields: int) -> list[str]:
    """nmcli -t escapes the separator, so split on colons that are not escaped."""
    out: list[str] = []
    current: list[str] = []
    escaped = False
    for char in line:
        if escaped:
            current.append(char)
            escaped = False
        elif char == "\\":
            escaped = True
        elif char == ":" and len(out) < fields - 1:
            out.append("".join(current))
            current = []
        else:
            current.append(char)
    out.append("".join(current))
    return out


# ---------------------------------------------------------------- network ---
def _strength(signal: int) -> str:
    if signal >= 70:
        return "قوي"
    if signal >= 45:
        return "متوسط"
    return "ضعيف"


def _band(freq: str) -> str:
    try:
        mhz = int(float(freq))
    except (TypeError, ValueError):
        return ""
    if mhz >= 5925:
        return "٦ غيغاهرتز"
    if mhz >= 4900:
        return "٥ غيغاهرتز"
    return "٢٫٤ غيغاهرتز"


def _wifi_rows() -> list[dict[str, Any]]:
    code, out, _ = run(
        ["nmcli", "-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY,FREQ,RATE", "device", "wifi", "list", "--rescan", "no"]
    )
    if code != 0:
        return []
    seen: dict[str, dict[str, Any]] = {}
    for line in out.splitlines():
        if not line.strip():
            continue
        parts = terse(line, 6)
        if len(parts) < 6:
            continue
        in_use, ssid, signal, security, freq, rate = parts[:6]
        if not ssid:
            continue
        try:
            strength = int(signal)
        except ValueError:
            strength = 0
        row = {
            "ssid": ssid,
            "signal": strength,
            "security": security or "",
            "secure": bool(security) and security != "--",
            "band": _band(freq),
            "rate": rate.replace(" Mbit/s", "").strip(),
            "active": in_use.strip() == "*",
        }
        previous = seen.get(ssid)
        if previous is None or row["signal"] > previous["signal"] or row["active"]:
            seen[ssid] = row
    rows = list(seen.values())
    rows.sort(key=lambda r: (not r["active"], -r["signal"]))
    return rows


DEFAULT_WIRED = re.compile(r"^Wired connection (\d+)$")


DEVICE_NAME = re.compile(r"^(eth|en|ens|eno|enp|em|wl|wlan|wlp|lo|br|virbr|veth|docker|tun|tap|bond)\w*\d+$")


def wired_label(raw: str, index: int, device: str = "") -> tuple[str, bool]:
    """A profile's own name if a person gave it one, otherwise a readable
    Arabic label. NetworkManager's own "Wired connection 1" and the name our
    kickstart writes are machine names, not something to put in front of a
    reader."""
    if not raw:
        return f"اتصال سلكي {arabic(index)}", False
    match = DEFAULT_WIRED.match(raw)
    if match:
        return f"اتصال سلكي {arabic(match.group(1))}", False
    if raw in ("ather-wired", "ather", "Wired connection"):
        return f"اتصال سلكي {arabic(index)}", False
    # a connection named after its own interface ("eth0") is the system
    # talking to itself, not a name a person gave it
    if device and raw == device:
        return f"اتصال سلكي {arabic(index)}", False
    if DEVICE_NAME.match(raw):
        return f"اتصال سلكي {arabic(index)}", False
    return raw, True


def net_status(_: dict[str, Any] | None = None) -> dict[str, Any]:
    _, radio_out, _ = run(["nmcli", "radio", "wifi"])
    wifi_on = radio_out.strip() == "enabled"

    networks = _wifi_rows() if wifi_on else []
    active = next((n for n in networks if n["active"]), None)

    wired: list[dict[str, Any]] = []
    code, out, _ = run(["nmcli", "-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "device", "status"])
    if code == 0:
        for line in out.splitlines():
            parts = terse(line, 4)
            if len(parts) < 4 or parts[1] != "ethernet":
                continue
            raw = parts[3] if parts[3] != "--" else ""
            label, named = wired_label(raw, len(wired) + 1, parts[0])
            wired.append(
                {
                    "device": parts[0],
                    "state": parts[2],
                    # "connected (externally)" is a live link NetworkManager
                    # did not set up itself — still a cable you can use
                    "connected": parts[2].startswith("connected"),
                    "connection": raw,
                    "label": label,
                    "named": named,
                }
            )

    return {
        "wifi": wifi_on,
        "active": active,
        "networks": networks,
        "wired": wired,
        "wiredConnected": any(w["connected"] for w in wired),
        "manager": shutil.which("nmcli") is not None,
    }


def net_wifi(args: dict[str, Any]) -> dict[str, Any]:
    on = bool(args.get("on"))
    run(["nmcli", "radio", "wifi", "on" if on else "off"])
    return net_status()


def net_connect(args: dict[str, Any]) -> dict[str, Any]:
    ssid = str(args.get("ssid", ""))
    password = args.get("password") or None
    if not ssid:
        return {"ok": False, "error": "لا يوجد اسم شبكة"}
    cmd = ["nmcli", "device", "wifi", "connect", ssid]
    if password:
        cmd += ["password", str(password)]
    code, out, err = run(cmd, timeout=45)
    if code != 0:
        message = (err or out).strip().splitlines()
        return {"ok": False, "error": message[-1] if message else "فشل الاتصال", "status": net_status()}
    return {"ok": True, "status": net_status()}


def net_disconnect(_: dict[str, Any] | None = None) -> dict[str, Any]:
    run(["nmcli", "connection", "down", "id", "ather-wifi"])
    code, out, _ = run(["nmcli", "-t", "-f", "NAME,TYPE", "connection", "show", "--active"])
    if code == 0:
        for line in out.splitlines():
            parts = terse(line, 2)
            if len(parts) == 2 and parts[1] == "802-11-wireless":
                run(["nmcli", "connection", "down", "id", parts[0]])
    return net_status()


# ------------------------------------------------------------- appearance ---
WALLPAPERS = [
    ("bg.png", "أثر — نجوم"),
    ("bg2.png", "أثر — درب التبانة"),
    ("bg3.png", "أثر — سديم"),
]


def _wallpaper_paths() -> list[str]:
    """The wallpapers the desktop actually offers, the current one first."""
    root = os.environ.get("ATHER_SETTINGS_WALLPAPERS", "/usr/share/backgrounds/ather")
    names: list[str] = []
    if os.path.isdir(root):
        names = sorted(n for n in os.listdir(root) if n.lower().endswith((".png", ".jpg", ".jpeg")))
    current = (gget("org.gnome.desktop.background", "picture-uri") or "").replace("file://", "")
    base = os.path.basename(current)
    if base in names:
        names.remove(base)
        names.insert(0, base)
    paths = [os.path.join(root, name) for name in names[:3]]
    if not paths:
        bundled = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ui", "assets")
        paths = [os.path.join(bundled, n) for n in ("bg.png", "bg2.png", "bg3.png")
                 if os.path.exists(os.path.join(bundled, n))]
    return paths


def appearance_get(_: dict[str, Any] | None = None) -> dict[str, Any]:
    scheme = (gget("org.gnome.desktop.interface", "color-scheme") or "default").strip()
    mode = {"prefer-dark": "dark", "prefer-light": "light"}.get(scheme, "auto")
    scaling = gget("org.gnome.desktop.interface", "text-scaling-factor") or "1.0"
    try:
        percent = round(float(scaling) * 100)
    except ValueError:
        percent = 100
    picture = gget("org.gnome.desktop.background", "picture-uri") or ""
    picture = picture.replace("file://", "")
    paths = _wallpaper_paths()
    index = 0
    for i, path in enumerate(paths):
        if path and path == picture:
            index = i
    return {
        "mode": mode,
        "scale": percent,
        "wallpaper": picture,
        "wallpaperIndex": index,
        "wallpapers": paths,
        "autohide": (gget(SHELL_SCHEMA, "autohide") or "true") == "true",
        "hold": int(float(gget(SHELL_SCHEMA, "reveal-hold") or 15)),
        "hideDelay": int(float(gget(SHELL_SCHEMA, "hide-delay") or 5)),
        "iconBoost": (gget(DOCK_SCHEMA, "icon-size-fixed") or "true") == "false",
        "cursorBoost": (gget("org.gnome.desktop.interface", "cursor-size") or "24"),
    }


def appearance_mode(args: dict[str, Any]) -> dict[str, Any]:
    mode = args.get("mode", "dark")
    value = {"dark": "prefer-dark", "light": "prefer-light", "auto": "default"}.get(mode, "default")
    gset("org.gnome.desktop.interface", "color-scheme", value)
    gset("org.gnome.desktop.interface", "gtk-theme", "Ather" if mode != "light" else "Adwaita")
    return appearance_get()


def appearance_wallpaper(args: dict[str, Any]) -> dict[str, Any]:
    index = int(args.get("index", 0))
    paths = _wallpaper_paths()
    if 0 <= index < len(paths) and paths[index]:
        uri = "file://" + paths[index]
        gset("org.gnome.desktop.background", "picture-uri", uri)
        gset("org.gnome.desktop.background", "picture-uri-dark", uri)
        gset("org.gnome.desktop.background", "picture-options", "zoom")
    return appearance_get()


def appearance_scale(args: dict[str, Any]) -> dict[str, Any]:
    percent = max(90, min(130, int(args.get("percent", 100))))
    gset("org.gnome.desktop.interface", "text-scaling-factor", str(round(percent / 100, 2)))
    return appearance_get()


def shell_set(args: dict[str, Any]) -> dict[str, Any]:
    mapping = {"autohide": ("b", bool), "hold": ("i", int), "hideDelay": ("i", int)}
    for key, (kind, cast) in mapping.items():
        if key in args:
            value = cast(args[key])
            if kind == "b":
                gset(SHELL_SCHEMA, "autohide" if key == "autohide" else key, "true" if value else "false")
            else:
                name = {"hold": "reveal-hold", "hideDelay": "hide-delay"}[key]
                gset(SHELL_SCHEMA, name, str(max(0, min(600, value))))
    if "iconBoost" in args:
        # dash-to-dock keeps the icon size fixed by default, which is the same
        # thing as no zoom on hover; the switch is that key, inverted.
        gset(DOCK_SCHEMA, "icon-size-fixed", "false" if args["iconBoost"] else "true")
    return appearance_get()


# --------------------------------------------------------------- bluetooth ---
def bluetooth_status(_: dict[str, Any] | None = None) -> dict[str, Any]:
    if shutil.which("bluetoothctl") is None:
        return {"available": False, "powered": False, "devices": []}
    _, out, _ = run(["bluetoothctl", "show"], timeout=6)
    powered = "Powered: yes" in out
    devices: list[dict[str, Any]] = []
    _, listed, _ = run(["bluetoothctl", "devices"], timeout=6)
    for line in listed.splitlines():
        parts = line.split(" ", 2)
        if len(parts) < 3 or parts[0] != "Device":
            continue
        mac, name = parts[1], parts[2].strip()
        _, info, _ = run(["bluetoothctl", "info", mac], timeout=6)
        connected = "Connected: yes" in info
        paired = "Paired: yes" in info
        devices.append({"mac": mac, "name": name, "connected": connected, "paired": paired})
    devices.sort(key=lambda d: (not d["connected"], d["name"]))
    return {"available": True, "powered": powered, "devices": devices}


def bluetooth_power(args: dict[str, Any]) -> dict[str, Any]:
    run(["bluetoothctl", "power", "on" if args.get("on") else "off"], timeout=8)
    return bluetooth_status()


# ------------------------------------------------------------------- sound ---
def sound_status(_: dict[str, Any] | None = None) -> dict[str, Any]:
    volume, muted, sink = 0, False, ""
    if shutil.which("wpctl"):
        _, out, _ = run(["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"])
        match = re.search(r"Volume:\s*([0-9.]+)", out)
        if match:
            volume = round(float(match.group(1)) * 100)
        muted = "[MUTED]" in out
        _, info, _ = run(["wpctl", "inspect", "@DEFAULT_AUDIO_SINK@"])
        match = re.search(r'node\.description = "(.*)"', info)
        if match:
            sink = match.group(1)
    outputs: list[dict[str, Any]] = []
    _, status, _ = run(["wpctl", "status"])
    in_sinks = False
    for line in status.splitlines():
        if re.match(r"^\s*[├└]─\s*Sinks:", line):
            in_sinks = True
            continue
        if in_sinks:
            if not line.strip():
                in_sinks = False
                continue
            match = re.match(r"^\s*[│\s]*\*\s*(\d+)\.\s+(.*)$", line) or re.match(
                r"^\s*[│\s]*(\d+)\.\s+(.*)$", line
            )
            if match:
                outputs.append({"id": match.group(1), "name": match.group(2).strip(), "default": "*" in line})
    return {"volume": volume, "muted": muted, "sink": sink, "outputs": outputs}


def sound_set(args: dict[str, Any]) -> dict[str, Any]:
    if "volume" in args:
        value = max(0, min(150, int(args["volume"]))) / 100
        run(["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{value:.2f}"])
    if "muted" in args:
        run(["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "1" if args["muted"] else "0"])
    return sound_status()


# ------------------------------------------------------------------- power ---
def power_status(_: dict[str, Any] | None = None) -> dict[str, Any]:
    percent, state = None, ""
    for entry in sorted(os.listdir("/sys/class/power_supply")) if os.path.isdir("/sys/class/power_supply") else []:
        base = os.path.join("/sys/class/power_supply", entry)
        try:
            with open(os.path.join(base, "type"), encoding="utf-8") as handle:
                if handle.read().strip() != "Battery":
                    continue
            with open(os.path.join(base, "capacity"), encoding="utf-8") as handle:
                percent = int(handle.read().strip())
            with open(os.path.join(base, "status"), encoding="utf-8") as handle:
                state = handle.read().strip()
            break
        except (OSError, ValueError):
            continue
    profile = ""
    if shutil.which("powerprofilesctl"):
        _, out, _ = run(["powerprofilesctl", "get"])
        profile = out.strip()
    return {"battery": percent, "state": state, "profile": profile, "hasBattery": percent is not None}


def power_profile(args: dict[str, Any]) -> dict[str, Any]:
    profile = str(args.get("profile", "balanced"))
    run(["powerprofilesctl", "set", profile])
    return power_status()


# ---------------------------------------------------------------- displays ---
def display_status(_: dict[str, Any] | None = None) -> dict[str, Any]:
    code, out, _ = run(
        [
            "gdbus",
            "call",
            "--session",
            "--dest",
            "org.gnome.Mutter.DisplayConfig",
            "--object-path",
            "/org/gnome/Mutter/DisplayConfig",
            "--method",
            "org.gnome.Mutter.DisplayConfig.GetCurrentState",
        ],
        timeout=6,
    )
    if code != 0:
        return {"available": False, "monitors": []}
    monitors = []
    for match in re.finditer(
        r"\('([^']+)',\s*'([^']*)',\s*'([^']*)',\s*'([^']*)'\).*?\((\d+)x(\d+)@([0-9.]+)\)",
        out,
    ):
        monitors.append(
            {
                "connector": match.group(1),
                "vendor": match.group(2),
                "product": match.group(3),
                "width": int(match.group(5)),
                "height": int(match.group(6)),
                "rate": match.group(7),
            }
        )
    scale = 1.0
    match = re.search(r"double ([0-9.]+)\]", out)
    if match:
        try:
            scale = float(match.group(1))
        except ValueError:
            scale = 1.0
    return {"available": True, "monitors": monitors[:4], "scale": scale}


# ------------------------------------------------------------------- apps ---
def apps_list(_: dict[str, Any] | None = None) -> dict[str, Any]:
    seen: dict[str, str] = {}
    for folder in ("/usr/share/applications", "/var/lib/flatpak/exports/share/applications"):
        if not os.path.isdir(folder):
            continue
        for name in sorted(os.listdir(folder)):
            if not name.endswith(".desktop"):
                continue
            path = os.path.join(folder, name)
            try:
                with open(path, encoding="utf-8", errors="replace") as handle:
                    text = handle.read()
            except OSError:
                continue
            if "\nNoDisplay=true" in text:
                continue
            label = ""
            for line in text.splitlines():
                if line.startswith("Name[ar]="):
                    label = line.split("=", 1)[1].strip()
                    break
                if line.startswith("Name=") and not label:
                    label = line.split("=", 1)[1].strip()
            icon = ""
            for line in text.splitlines():
                if line.startswith("Icon="):
                    icon = line.split("=", 1)[1].strip()
                    break
            if label and label not in seen:
                seen[label] = icon
    return {"count": len(seen), "apps": [{"name": k, "icon": v} for k, v in sorted(seen.items())]}


# --------------------------------------------------------------- accounts ---
def accounts_list(_: dict[str, Any] | None = None) -> dict[str, Any]:
    people: list[dict[str, Any]] = []
    try:
        with open("/etc/passwd", encoding="utf-8") as handle:
            for line in handle:
                parts = line.strip().split(":")
                if len(parts) < 7:
                    continue
                try:
                    uid = int(parts[2])
                except ValueError:
                    continue
                if uid < 1000 or uid >= 65534:
                    continue
                gecos = parts[4].split(",")[0].strip()
                people.append({"user": parts[0], "name": gecos or parts[0], "home": parts[5]})
    except OSError:
        pass
    return {"users": people}


# ---------------------------------------------------------------- privacy ---
PRIVACY_KEYS = [
    ("location", "org.gnome.system.location", "enabled", "خدمة الموقع"),
    ("recent", "org.gnome.desktop.privacy", "remember-recent-files", "تذكّر الملفات المفتوحة"),
    ("lock", "org.gnome.desktop.screensaver", "lock-enabled", "قفل الشاشة تلقائيًا"),
    ("stats", "org.gnome.desktop.privacy", "send-software-usage-stats", "إرسال إحصاءات الاستخدام"),
]


def privacy_status(_: dict[str, Any] | None = None) -> dict[str, Any]:
    rows = []
    for key, schema, name, label in PRIVACY_KEYS:
        value = gget(schema, name)
        rows.append({"key": key, "label": label, "on": value == "true", "known": value is not None})
    return {"rows": rows}


def privacy_set(args: dict[str, Any]) -> dict[str, Any]:
    key = str(args.get("key", ""))
    for name, schema, setting, _label in PRIVACY_KEYS:
        if name == key:
            gset(schema, setting, "true" if args.get("on") else "false")
    return privacy_status()


COMMANDS = {
    "net.status": net_status,
    "net.wifi": net_wifi,
    "net.connect": net_connect,
    "net.disconnect": net_disconnect,
    "appearance.get": appearance_get,
    "appearance.mode": appearance_mode,
    "appearance.wallpaper": appearance_wallpaper,
    "appearance.scale": appearance_scale,
    "shell.set": shell_set,
    "bluetooth.status": bluetooth_status,
    "bluetooth.power": bluetooth_power,
    "sound.status": sound_status,
    "sound.set": sound_set,
    "power.status": power_status,
    "power.profile": power_profile,
    "display.status": display_status,
    "apps.list": apps_list,
    "accounts.list": accounts_list,
    "privacy.status": privacy_status,
    "privacy.set": privacy_set,
}


def handle(cmd: str, args: dict[str, Any] | None) -> dict[str, Any]:
    function = COMMANDS.get(cmd)
    if function is None:
        return {"ok": False, "error": f"أمر غير معروف: {cmd}"}
    try:
        data = function(args or {})
    except Exception as exc:  # noqa: BLE001 - the page gets a sentence, never a traceback
        return {"ok": False, "error": str(exc)}
    if isinstance(data, dict) and data.get("ok") is False:
        return data
    return {"ok": True, "data": data}
