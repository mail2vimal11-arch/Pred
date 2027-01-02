"""agent.* control capabilities."""
from __future__ import annotations

import time

from rudra import modules as rmodules
from agent import __version__

_STARTED_AT = time.time()


def status(params: dict, ctx: dict) -> dict:
    return {
        "status": "ok",
        "code": None,
        "meta": {
            "uptime_s": round(time.time() - _STARTED_AT, 1),
            "app_version": __version__,
            "modules": len(rmodules.MODULES),
            "tasks_done": ctx.get("tasks_done", 0),
            "tasks_failed": ctx.get("tasks_failed", 0),
            "last_heartbeat_ms": ctx.get("last_heartbeat_ms", 0),
            "chunk_size": ctx.get("chunk_size"),
        },
        "data": None,
    }


def selftest(params: dict, ctx: dict) -> dict:
    from agent.capabilities import _HANDLERS

    report = {}
    for name, spec in sorted(rmodules.MODULES.items()):
        if "python" not in spec.platforms:
            report[name] = "unsupported"
        elif name in _HANDLERS:
            report[name] = "available"
        else:
            report[name] = "unimplemented"
    return {"status": "ok", "code": None,
            "meta": {"capabilities": report}, "data": None}


def persist_status(params: dict, ctx: dict) -> dict:
    ident = ctx.get("identity")
    return {
        "status": "ok",
        "code": None,
        "meta": {
            "installed": bool(ident and ident.persist_installed),
            "state_file": str(ident.state_path) if ident else None,
            "boot_count": int(ident.boot_count) if ident else 0,
        },
        "data": None,
    }


def reboot(params: dict, ctx: dict) -> dict:
    # Python reference agent: no-op (protocol note).
    return {"status": "ok", "code": "noop",
            "meta": {"reboot_requested": True,
                     "note": "python agent no-ops reboot"},
            "data": None}
