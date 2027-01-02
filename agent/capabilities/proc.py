"""proc.list capability."""
from __future__ import annotations

import platform
import subprocess


def list(params: dict, ctx: dict) -> dict:
    limit = int(params.get("limit", 200))
    procs: list[dict] = []
    try:
        if platform.system() == "Windows":
            out = subprocess.run(
                ["tasklist", "/fo", "csv", "/nh"],
                capture_output=True, text=True, timeout=10).stdout
            for line in out.splitlines():
                parts = [c.strip('"') for c in line.split('","')]
                if len(parts) >= 2 and parts[0]:
                    procs.append({"pid": parts[1], "name": parts[0]})
        else:
            out = subprocess.run(
                ["ps", "-eo", "pid,comm"],
                capture_output=True, text=True, timeout=10).stdout
            for line in out.splitlines()[1:]:
                parts = line.split(None, 1)
                if len(parts) == 2:
                    procs.append({"pid": parts[0], "name": parts[1]})
    except Exception as e:
        return {"status": "error", "code": "list_failed",
                "meta": {"error": str(e)}, "data": None}
    return {"status": "ok", "code": None,
            "meta": {"count": len(procs[:limit])},
            "data": None, "entries": procs[:limit]}
