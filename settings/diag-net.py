"""What the network card is actually reading, so a frame can be checked
against the machine instead of against an opinion."""

from __future__ import annotations

import json
import subprocess
import sys

sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else "/usr/libexec/ather-settings")
import ather_backend as backend  # noqa: E402


def main() -> int:
    print("nmcli device status")
    try:
        done = subprocess.run(  # noqa: S603
            ["nmcli", "-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "device", "status"],
            capture_output=True, text=True, timeout=10, check=False)
        print(done.stdout.strip() or done.stderr.strip())
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"nmcli failed: {exc}")
    answer = backend.handle("net.status", {})
    data = answer.get("data") if answer.get("ok") else answer
    print("wired rows:", json.dumps(data.get("wired"), ensure_ascii=False))
    print("wiredConnected:", data.get("wiredConnected"))
    print("wifi radio:", data.get("wifi"))
    active = data.get("active") or {}
    print("active ssid:", active.get("ssid"), "signal:", active.get("signal"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
