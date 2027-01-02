"""fs.* capabilities (sandboxed to the agent working directory)."""
from __future__ import annotations

from pathlib import Path

SANDBOX = Path(".").resolve()
MAX_READ = 8 * 1024 * 1024


def _safe(params: dict, default: str = ".") -> Path:
    raw = str(params.get("path", default))
    p = (SANDBOX / raw).resolve()
    if SANDBOX != p and SANDBOX not in p.parents:
        raise ValueError("path escapes sandbox")
    return p


def list(params: dict, ctx: dict) -> dict:
    try:
        p = _safe(params)
        if not p.is_dir():
            return {"status": "error", "code": "not_a_dir",
                    "meta": {"path": str(p)}, "data": None}
        entries = []
        for e in sorted(p.iterdir())[:500]:
            entries.append({
                "name": e.name,
                "dir": e.is_dir(),
                "size": e.stat().st_size if e.is_file() else None,
            })
        return {"status": "ok", "code": None,
                "meta": {"path": str(p), "count": len(entries)},
                "data": None, "entries": entries}
    except ValueError as e:
        return {"status": "error", "code": "sandbox_escape",
                "meta": {"error": str(e)}, "data": None}
    except Exception as e:
        return {"status": "error", "code": "list_failed",
                "meta": {"error": str(e)}, "data": None}


def read(params: dict, ctx: dict) -> dict:
    try:
        p = _safe(params, default=".")
        if not p.is_file():
            return {"status": "error", "code": "not_a_file",
                    "meta": {"path": str(p)}, "data": None}
        max_bytes = int(params.get("max_bytes", 5242880))
        data = p.read_bytes()[:min(max_bytes, MAX_READ)]
        return {
            "status": "ok",
            "code": None,
            "meta": {"name": p.name, "mime": "application/octet-stream",
                     "size": len(data), "path": str(p)},
            "data": data,
        }
    except ValueError as e:
        return {"status": "error", "code": "sandbox_escape",
                "meta": {"error": str(e)}, "data": None}
    except Exception as e:
        return {"status": "error", "code": "read_failed",
                "meta": {"error": str(e)}, "data": None}
