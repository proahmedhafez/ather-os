"""Exercise every filesystem operation the window offers, on the real machine.

Run it on the target image: it prints one PASS/FAIL line per operation and
exits non-zero if any of them failed.
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile

sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else "/usr/libexec/ather-files")
import ather_files_backend as backend  # noqa: E402

FAILED = 0


def check(name: str, condition: bool, detail: str = "") -> None:
    global FAILED
    if not condition:
        FAILED += 1
    print(f"{'PASS' if condition else 'FAIL'}  {name}{('  ' + detail) if detail else ''}")


def call(cmd: str, **args):
    answer = backend.handle(cmd, args)
    return answer.get("data") if answer.get("ok") else answer


def main() -> int:
    root = tempfile.mkdtemp(prefix="ather-files-diag-")
    try:
        os.makedirs(os.path.join(root, "sub"))
        with open(os.path.join(root, "note.txt"), "w") as handle:
            handle.write("hello")
        with open(os.path.join(root, "sub", "deep.md"), "w") as handle:
            handle.write("x" * 3000)

        listing = call("fs.list", path=root)
        names = [e["name"] for e in listing["entries"]]
        check("list a folder", names == ["sub", "note.txt"], str(names))
        check("folder first, then files", listing["entries"][0]["dir"] is True)
        sizes = [e["sizeLabel"] for e in listing["entries"] if not e["dir"]]
        check("size label in Arabic digits", sizes and "بايت" in sizes[0], str(sizes))
        check("breadcrumbs", [c["name"] for c in listing["crumbs"]][-1] == os.path.basename(root))

        check("space of the disk", "من" in call("fs.space", path=root)["label"],
              call("fs.space", path=root)["label"])

        props = call("fs.props", path=os.path.join(root, "sub"))
        check("properties count the tree", props["items"] == 1, str(props["items"]))
        check("properties read the mode", len(props["mode"]) == 3, props["mode"])

        found = call("fs.search", root=root, query="deep")
        check("search by name", [e["name"] for e in found["entries"]] == ["deep.md"])

        call("fs.clip", paths=[os.path.join(root, "note.txt")], cut=False)
        pasted = call("fs.paste", path=os.path.join(root, "sub"))
        check("copy + paste", os.path.exists(os.path.join(root, "sub", "note.txt")),
              str(pasted.get("moved")))

        call("fs.clip", paths=[os.path.join(root, "note.txt")], cut=True)
        call("fs.paste", path=os.path.join(root, "sub"))
        check("cut moves the file", not os.path.exists(os.path.join(root, "note.txt")))

        renamed = call("fs.rename", path=os.path.join(root, "sub", "note.txt"), name="renamed.txt")
        check("rename", renamed.get("ok") is True and
              os.path.exists(os.path.join(root, "sub", "renamed.txt")))

        made = call("fs.mkdir", path=root, name="مجلد جديد")
        check("new folder", made.get("ok") is True and os.path.isdir(made["path"]), str(made))

        trashed = call("fs.trash", paths=[os.path.join(root, "sub", "renamed.txt")])
        check("trash", not os.path.exists(os.path.join(root, "sub", "renamed.txt")),
              str(trashed.get("failed")))
        check("trash reports no failure", not trashed.get("failed"), str(trashed.get("failed")))

        image = os.path.join(root, "pixel.png")
        with open(image, "wb") as handle:
            handle.write(bytes.fromhex(
                "89504e470d0a1a0a0000000d4948445200000001000000010806000000"
                "1f15c4890000000d49444154789c6360000002000100ffff030000060005"
                "57bfabd40000000049454e44ae426082"))
        loaded = call("fs.image", path=image)
        check("image for the viewer", str(loaded.get("src", "")).startswith("data:image/png;base64,"))

        check("unknown command is refused", backend.handle("nope", {}).get("ok") is False)
        check("missing file is refused",
              backend.handle("fs.open", {"path": os.path.join(root, "nope")}).get("ok") is False)
    finally:
        shutil.rmtree(root, ignore_errors=True)
    print(f"ATHER-FILES DIAG: {'all passed' if not FAILED else str(FAILED) + ' failed'}")
    return 1 if FAILED else 0


if __name__ == "__main__":
    raise SystemExit(main())
