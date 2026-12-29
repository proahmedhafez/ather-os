"""Everything the file window shows and does, on the real filesystem.

The window is HTML, so every read and every change happens here: listing a
folder, the places in the sidebar, the space left on the disk, opening a file
with whatever the system says opens it, and the four edits a file manager owes
you — copy, cut, paste, rename — plus trash and search.
"""

from __future__ import annotations

import base64
import mimetypes
import os
import shutil
import subprocess
import time
from typing import Any

TIMEOUT = 15
ARABIC = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو",
          "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]

CLIPBOARD: dict[str, Any] = {"paths": [], "cut": False}

TYPE_WORDS = {
    "dir": "مجلد",
    "pdf": "مستند PDF",
    "txt": "نص",
    "md": "ملف Markdown",
    "svg": "رسم متجه",
    "image": "صورة",
    "zip": "أرشيف مضغوط",
    "ppt": "عرض تقديمي",
    "doc": "مستند",
    "sheet": "جدول",
    "video": "فيديو",
    "audio": "صوت",
    "code": "نص برمجي",
    "file": "ملف",
}

ICONS = {
    "dir": "i-folder", "pdf": "i-pdf", "txt": "i-doc", "md": "i-md", "svg": "i-svg",
    "image": "i-image", "zip": "i-zip", "ppt": "i-slides", "doc": "i-doc",
    "sheet": "i-sheet", "video": "i-video", "audio": "i-audio", "code": "i-doc",
    "file": "i-file",
}

EXT_KIND = {
    ".pdf": "pdf", ".txt": "txt", ".md": "md", ".svg": "svg",
    ".png": "image", ".jpg": "image", ".jpeg": "image", ".webp": "image",
    ".gif": "image", ".bmp": "image", ".heic": "image",
    ".zip": "zip", ".tar": "zip", ".gz": "zip", ".xz": "zip", ".7z": "zip",
    ".pptx": "ppt", ".ppt": "ppt", ".odp": "ppt",
    ".docx": "doc", ".doc": "doc", ".odt": "doc",
    ".xlsx": "sheet", ".csv": "sheet", ".ods": "sheet",
    ".mp4": "video", ".mkv": "video", ".webm": "video", ".mov": "video",
    ".mp3": "audio", ".wav": "audio", ".ogg": "audio", ".flac": "audio",
    ".py": "code", ".js": "code", ".sh": "code", ".json": "code", ".css": "code",
}


def ar(value: Any) -> str:
    return str(value).translate(ARABIC)


def run(args: list[str], timeout: int = TIMEOUT) -> tuple[int, str, str]:
    if shutil.which(args[0]) is None:
        return 127, "", f"{args[0]} not installed"
    try:
        done = subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=False)  # noqa: S603
        return done.returncode, done.stdout, done.stderr
    except (subprocess.TimeoutExpired, OSError) as exc:
        return 1, "", str(exc)


def kind_of(path: str, is_dir: bool) -> str:
    if is_dir:
        return "dir"
    ext = os.path.splitext(path)[1].lower()
    return EXT_KIND.get(ext, "file")


def decimal(value: float) -> str:
    """One decimal, Arabic-Indic digits, and the Arabic decimal separator the
    approved frames use (٫ U+066B) rather than a full stop."""
    text = f"{value:.1f}".rstrip('0').rstrip('.')
    return ar(text).replace('.', "\u066b")


def human_size(size: int) -> str:
    if size < 1024:
        return f"{ar(size)} بايت"
    if size < 1024 ** 2:
        return f"{ar(round(size / 1024))} كيلوبايت"
    if size < 1024 ** 3:
        return f"{decimal(size / 1024 ** 2)} ميجابايت"
    return f"{decimal(size / 1024 ** 3)} جيجابايت"


def items_label(count: int) -> str:
    """Arabic counts the way the approved frames write them: ١ عنصر واحد,
    ٢ عنصرين, ٣–١٠ عناصر, ١١+ عنصر."""
    if count == 1:
        return "عنصر واحد"
    if count == 2:
        return "عنصرين"
    if 3 <= count <= 10:
        return f"{ar(count)} عناصر"
    return f"{ar(count)} عنصر"


def arabic_date(stamp: float) -> str:
    when = time.localtime(stamp)
    return f"{ar(when.tm_mday)} {MONTHS[when.tm_mon - 1]} {ar(when.tm_year)}"


def places() -> list[dict[str, Any]]:
    home = os.path.expanduser("~")
    table = [
        ("home", "المنزل", home, "i-home"),
        ("downloads", "التنزيلات", os.path.join(home, "Downloads"), "i-download"),
        ("documents", "المستندات", os.path.join(home, "Documents"), "i-doc"),
        ("pictures", "الصور", os.path.join(home, "Pictures"), "i-image"),
    ]
    out = [{"key": k, "label": l, "path": p, "icon": i, "exists": os.path.isdir(p)}
           for k, l, p, i in table]
    trash = os.path.join(os.path.expanduser("~"), ".local", "share", "Trash", "files")
    out.append({"key": "trash", "label": "سلة المهملات", "path": trash, "icon": "i-trash",
                "exists": os.path.isdir(trash), "after": True})
    mounts = network_mounts()
    out.append({"key": "network", "label": "مواقع الشبكة",
                "path": mounts[0]["path"] if mounts else "",
                "icon": "i-network", "exists": bool(mounts), "after": True,
                "mounts": mounts})
    return out


def network_mounts() -> list[dict[str, str]]:
    """What gvfs has mounted, if anything."""
    root = f"/run/user/{os.getuid()}/gvfs"
    out: list[dict[str, str]] = []
    if os.path.isdir(root):
        for name in sorted(os.listdir(root)):
            out.append({"name": name, "path": os.path.join(root, name)})
    return out


def directory(path: str) -> dict[str, Any]:
    target = os.path.abspath(os.path.expanduser(path or "~"))
    if not os.path.isdir(target):
        target = os.path.expanduser("~")
    entries: list[dict[str, Any]] = []
    try:
        with os.scandir(target) as scan:
            for item in scan:
                if item.name.startswith("."):
                    continue
                try:
                    info = item.stat(follow_symlinks=False)
                except OSError:
                    continue
                is_dir = item.is_dir(follow_symlinks=False)
                kind = kind_of(item.name, is_dir)
                size = 0 if is_dir else int(info.st_size)
                items = 0
                if is_dir:
                    try:
                        with os.scandir(item.path) as inner:
                            items = sum(1 for child in inner if not child.name.startswith("."))
                    except OSError:
                        items = 0
                entries.append({
                    "name": item.name,
                    "path": os.path.join(target, item.name),
                    "dir": is_dir,
                    "kind": kind,
                    "icon": ICONS[kind],
                    "typeLabel": TYPE_WORDS[kind],
                    "size": size,
                    "sizeLabel": items_label(items) if is_dir else human_size(size),
                    "sizeCell": "—" if is_dir else human_size(size),
                    "items": items,
                    "date": info.st_mtime,
                    "dateLabel": arabic_date(info.st_mtime),
                    "hidden": item.name.startswith("."),
                })
    except PermissionError:
        return {"path": target, "denied": True, "entries": [], "label": os.path.basename(target),
                "crumbs": crumbs(target), "total": 0, "bytesLabel": "—"}

    entries.sort(key=lambda e: (not e["dir"], e["name"].lower()))
    total_bytes = sum(e["size"] for e in entries)
    return {
        "path": target,
        "label": "المنزل" if target.rstrip("/") == os.path.expanduser("~").rstrip("/")
                 else (os.path.basename(target.rstrip("/")) or "/"),
        "crumbs": crumbs(target),
        "entries": entries,
        "total": len(entries),
        "bytes": total_bytes,
        "bytesLabel": human_size(total_bytes),
        "space": space(target),
    }


PLACE_NAMES = {
    "Downloads": "التنزيلات", "Documents": "المستندات", "Pictures": "الصور",
    "Music": "الموسيقى", "Videos": "الفيديو", "Desktop": "سطح المكتب",
}


def crumb_name(walk: str, part: str) -> str:
    home = os.path.expanduser("~").rstrip("/")
    if walk.rstrip("/") == home:
        return "المنزل"
    if os.path.dirname(walk.rstrip("/")) == home and part in PLACE_NAMES:
        return PLACE_NAMES[part]
    return part


def crumbs(path: str) -> list[dict[str, str]]:
    home = os.path.expanduser("~")
    parts = [p for p in path.split(os.sep) if p]
    out = []
    walk = os.sep
    for part in parts:
        walk = os.path.join(walk, part)
        out.append({"name": crumb_name(walk, part), "path": walk})
    if path.rstrip("/") == home:
        return [{"name": "المنزل", "path": home}]
    if path.startswith(home + os.sep):
        head = [{"name": "المنزل", "path": home}]
        rest = os.path.relpath(path, home).split(os.sep)
        walk = home
        for part in rest:
            walk = os.path.join(walk, part)
            head.append({"name": crumb_name(walk, part), "path": walk})
        return head
    return out


def space(path: str) -> dict[str, Any]:
    path = os.path.expanduser(path)
    try:
        usage = shutil.disk_usage(path)
    except OSError:
        return {"total": 0, "used": 0, "free": 0, "percent": 0, "label": ""}
    used = usage.total - usage.free
    gib = 1024 ** 3
    return {
        "total": usage.total,
        "used": used,
        "free": usage.free,
        "percent": round(used / usage.total * 100) if usage.total else 0,
        "usedLabel": f"{ar(round(used / gib))} جيجابايت",
        "totalLabel": f"{ar(round(usage.total / gib))}",
        "label": f"{ar(round(used / gib))} جيجابايت من {ar(round(usage.total / gib))}",
        "percent": round(used / usage.total * 100) if usage.total else 0,
    }


def list_dir(args: dict[str, Any]) -> dict[str, Any]:
    return directory(str(args.get("path") or "~"))


def open_file(args: dict[str, Any]) -> dict[str, Any]:
    path = str(args.get("path", ""))
    if not os.path.exists(path):
        return {"ok": False, "error": "الملف مش موجود"}
    if os.path.isdir(path):
        return directory(path)
    opener = shutil.which("xdg-open")
    if opener is None:
        return {"ok": False, "error": "مفيش xdg-open على النظام"}
    try:
        subprocess.Popen([opener, path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)  # noqa: S603
    except OSError as exc:
        return {"ok": False, "error": str(exc)}
    return {"ok": True}


def open_terminal(_: dict[str, Any] | None = None) -> dict[str, Any]:
    return {"ok": True}


def clip(args: dict[str, Any]) -> dict[str, Any]:
    paths = [str(p) for p in (args.get("paths") or [])]
    CLIPBOARD["paths"] = paths
    CLIPBOARD["cut"] = bool(args.get("cut"))
    return {"paths": CLIPBOARD["paths"], "cut": CLIPBOARD["cut"]}


def paste(args: dict[str, Any]) -> dict[str, Any]:
    dest = str(args.get("path") or "~")
    moved, failed = [], []
    for source in CLIPBOARD["paths"]:
        if not os.path.exists(source):
            continue
        target = os.path.join(dest, os.path.basename(source))
        if os.path.abspath(target) == os.path.abspath(source):
            continue
        stem, ext = os.path.splitext(target)
        index = 1
        while os.path.exists(target):
            target = f"{stem} ({index}){ext}"
            index += 1
        try:
            if CLIPBOARD["cut"]:
                shutil.move(source, target)
            elif os.path.isdir(source):
                shutil.copytree(source, target)
            else:
                shutil.copy2(source, target)
            moved.append(target)
        except OSError as exc:
            failed.append(f"{os.path.basename(source)}: {exc}")
    if CLIPBOARD["cut"]:
        CLIPBOARD["paths"] = []
    return {"moved": moved, "failed": failed, "clipboard": dict(CLIPBOARD)}


def rename(args: dict[str, Any]) -> dict[str, Any]:
    path = str(args.get("path", ""))
    name = str(args.get("name", "")).strip()
    if not path or not name:
        return {"ok": False, "error": "الاسم فاضي"}
    target = os.path.join(os.path.dirname(path), name)
    if os.path.exists(target) and os.path.abspath(target) != os.path.abspath(path):
        return {"ok": False, "error": "فيه ملف بالاسم ده"}
    try:
        os.rename(path, target)
    except OSError as exc:
        return {"ok": False, "error": str(exc)}
    return {"ok": True, "path": target}


def trash_one(path: str) -> None:
    """gio knows the freedesktop trash layout, so use it. Without gio, write the
    .trashinfo file the spec asks for, so the desktop can put the file back."""
    if shutil.which("gio"):
        code, _out, err = run(["gio", "trash", path])
        if code != 0:
            raise OSError(err.strip() or "gio trash failed")
        return
    share = os.path.join(os.path.expanduser("~"), ".local", "share", "Trash")
    files = os.path.join(share, "files")
    info = os.path.join(share, "info")
    os.makedirs(files, exist_ok=True)
    os.makedirs(info, exist_ok=True)
    name = os.path.basename(path)
    stem, ext = os.path.splitext(name)
    index = 0
    while os.path.exists(os.path.join(files, name)):
        index += 1
        name = f"{stem}.{index}{ext}"
    with open(os.path.join(info, name + ".trashinfo"), "w") as handle:
        handle.write("[Trash Info]\n")
        handle.write("Path=" + path.replace(os.sep, "/").lstrip("/") + "\n")
        handle.write("DeletionDate=" + time.strftime("%Y-%m-%dT%H:%M:%S") + "\n")
    shutil.move(path, os.path.join(files, name))


def trash(args: dict[str, Any]) -> dict[str, Any]:
    paths = [str(p) for p in (args.get("paths") or [])]
    done, failed = [], []
    for path in paths:
        if not os.path.exists(path):
            continue
        try:
            trash_one(path)
            done.append(path)
        except OSError as exc:
            failed.append(f"{os.path.basename(path)}: {exc}")
    return {"trashed": done, "failed": failed}


def mkdir(args: dict[str, Any]) -> dict[str, Any]:
    parent = str(args.get("path", "~"))
    name = str(args.get("name", "مجلد جديد")).strip() or "مجلد جديد"
    target = os.path.join(parent, name)
    index = 1
    while os.path.exists(target):
        target = os.path.join(parent, f"{name} ({index})")
        index += 1
    try:
        os.makedirs(target)
    except OSError as exc:
        return {"ok": False, "error": str(exc)}
    return {"ok": True, "path": target}


def properties(args: dict[str, Any]) -> dict[str, Any]:
    path = str(args.get("path", ""))
    try:
        info = os.stat(path)
    except OSError as exc:
        return {"ok": False, "error": str(exc)}
    is_dir = os.path.isdir(path)
    items, size = 0, info.st_size
    if is_dir:
        size = 0
        try:
            for root, dirs, files in os.walk(path):
                items += len(files) + len(dirs)
                for name in files:
                    try:
                        size += os.path.getsize(os.path.join(root, name))
                    except OSError:
                        pass
        except OSError:
            pass
    kind = kind_of(path, is_dir)
    return {
        "name": os.path.basename(path),
        "path": path,
        "dir": is_dir,
        "typeLabel": TYPE_WORDS[kind],
        "mime": mimetypes.guess_type(path)[0] or ("inode/directory" if is_dir else "—"),
        "size": size,
        "sizeLabel": human_size(size),
        "items": items,
        "dateLabel": arabic_date(info.st_mtime),
        "mode": oct(info.st_mode & 0o777)[2:],
    }


def search(args: dict[str, Any]) -> dict[str, Any]:
    root = str(args.get("root") or "~")
    query = str(args.get("query", "")).strip().lower()
    if not query:
        return {"entries": [], "total": 0, "bytesLabel": "—"}
    found: list[dict[str, Any]] = []
    deadline = time.time() + 4
    for base, dirs, files in os.walk(root):
        if time.time() > deadline or len(found) >= 200:
            break
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for name in dirs + files:
            if query in name.lower():
                full = os.path.join(base, name)
                is_dir = os.path.isdir(full)
                kind = kind_of(full, is_dir)
                try:
                    info = os.stat(full)
                except OSError:
                    continue
                found.append({
                    "name": name, "path": full, "dir": is_dir, "kind": kind,
                    "icon": ICONS[kind], "typeLabel": TYPE_WORDS[kind],
                    "size": 0 if is_dir else info.st_size,
                    "sizeLabel": "—" if is_dir else human_size(info.st_size),
                    "date": info.st_mtime, "dateLabel": arabic_date(info.st_mtime),
                    "where": os.path.dirname(full),
                })
    return {"entries": found[:200], "total": len(found), "bytesLabel": "—",
            "path": root, "label": f"بحث: {query}"}


IMAGE_MIME = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
              ".webp": "image/webp", ".gif": "image/gif", ".bmp": "image/bmp"}


def image_size(blob: bytes, ext: str) -> tuple[int, int]:
    """Width and height from the header alone, so the viewer can fit the image
    before the bytes finish decoding."""
    try:
        if ext == ".png" and blob[:8] == b"\x89PNG\r\n\x1a\n":
            return int.from_bytes(blob[16:20], "big"), int.from_bytes(blob[20:24], "big")
        if ext in (".jpg", ".jpeg"):
            index = 2
            while index + 9 < len(blob):
                if blob[index] != 0xFF:
                    index += 1
                    continue
                marker = blob[index + 1]
                length = int.from_bytes(blob[index + 2:index + 4], "big")
                if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                    return (int.from_bytes(blob[index + 7:index + 9], "big"),
                            int.from_bytes(blob[index + 5:index + 7], "big"))
                index += 2 + length
        if ext == ".gif" and blob[:3] == b"GIF":
            return int.from_bytes(blob[6:8], "little"), int.from_bytes(blob[8:10], "little")
    except (IndexError, ValueError):
        pass
    return 0, 0


def image_data(args: dict[str, Any]) -> dict[str, Any]:
    path = str(args.get("path", ""))
    ext = os.path.splitext(path)[1].lower()
    if ext not in IMAGE_MIME:
        return {"ok": False, "error": "الملف ده مش صورة"}
    try:
        if os.path.getsize(path) > 48 * 1024 * 1024:
            return {"ok": False, "error": "الصورة كبيرة أوي على العرض"}
        with open(path, "rb") as handle:
            blob = handle.read()
    except OSError as exc:
        return {"ok": False, "error": str(exc)}
    width, height = image_size(blob, ext)
    return {"src": f"data:{IMAGE_MIME[ext]};base64," + base64.b64encode(blob).decode("ascii"),
            "width": width, "height": height}


def home_dir(_: dict[str, Any] | None = None) -> dict[str, Any]:
    return directory(os.path.expanduser("~"))


COMMANDS = {
    "fs.places": lambda _a: {"places": places()},
    "fs.list": list_dir,
    "fs.home": home_dir,
    "fs.space": lambda a: space(str(a.get("path") or "~")),
    "fs.open": open_file,
    "fs.clip": clip,
    "fs.paste": paste,
    "fs.rename": rename,
    "fs.trash": trash,
    "fs.mkdir": mkdir,
    "fs.props": properties,
    "fs.image": image_data,
    "fs.search": search,
}


def handle(cmd: str, args: dict[str, Any] | None) -> dict[str, Any]:
    function = COMMANDS.get(cmd)
    if function is None:
        return {"ok": False, "error": f"أمر غير معروف: {cmd}"}
    try:
        data = function(args or {})
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}
    if isinstance(data, dict) and data.get("ok") is False:
        return data
    return {"ok": True, "data": data}
