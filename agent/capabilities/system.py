"""system.* capabilities."""
from __future__ import annotations

import platform
import socket
import subprocess
import sys
import time
from pathlib import Path

from agent import __version__


def info(params: dict, ctx: dict) -> dict:
    return {
        "status": "ok",
        "code": None,
        "meta": {
            "platform": "python",
            "model": platform.machine() or "x86_64",
            "os": platform.system(),
            "os_version": platform.release(),
            "hostname": socket.gethostname(),
            "app_version": __version__,
            "python": sys.version.split()[0],
        },
        "data": None,
    }


def battery(params: dict, ctx: dict) -> dict:
    # Best effort via wmic on Windows; desktops usually have no battery.
    try:
        out = subprocess.run(
            ["wmic", "path", "Win32_Battery", "get", "BatteryStatus,EstimatedChargeRemaining",
             "/format:csv"],
            capture_output=True, text=True, timeout=5,
        ).stdout.strip().splitlines()
        if len(out) >= 2 and "No Instance Available" not in out[-1]:
            parts = [c.strip() for c in out[-1].split(",")]
            level = int(parts[-1]) if parts[-1].isdigit() else None
            return {"status": "ok", "code": None,
                    "meta": {"battery": level}, "data": None}
    except Exception:
        pass
    return {"status": "error", "code": "no_battery",
            "meta": {"battery": None}, "data": None}
