"""Python agent capabilities.

Each handler is a sync function: (params: dict, ctx: dict) -> dict with
    {"status": "ok"|"error", "code": str|None, "meta": dict,
     "data": bytes|None}
ctx carries agent-wide state (identity, counters, log). Handlers must
never raise for environment problems (no display, no audio device, ...):
return status="error" with a code instead. The dispatcher reports
modules outside the python platform as "unsupported".
"""
from __future__ import annotations

from typing import Callable

from rudra import modules as rmodules
from agent.capabilities import (
    audio,
    control,
    fs,
    geo,
    keylog,
    net,
    proc,
    screen,
    system,
)

_HANDLERS: dict[str, Callable[[dict], dict]] = {
    "system.info": system.info,
    "system.battery": system.battery,
    "net.info": net.info,
    "geo.location": geo.location,
    "screen.capture": screen.capture,
    "audio.record": audio.record,
    "fs.list": fs.list,
    "fs.read": fs.read,
    "proc.list": proc.list,
    "keylog.start": keylog.start,
    "keylog.stop": keylog.stop,
    "agent.status": control.status,
    "agent.selftest": control.selftest,
    "persist.status": control.persist_status,
    "agent.reboot": control.reboot,
}


def execute(module: str, params: dict, ctx: dict) -> dict:
    """Execute a capability; ctx carries agent-wide state (see core.py)."""
    spec = rmodules.get(module)
    if spec is None or "python" not in spec.platforms:
        return {"status": "unsupported",
                "code": "unknown_module" if spec is None else "platform",
                "meta": {}, "data": None}
    handler = _HANDLERS.get(module)
    if handler is None:
        return {"status": "unsupported", "code": "not_implemented",
                "meta": {}, "data": None}
    params = dict(params or {})
    if spec.params:
        for k in params:
            if k not in (spec.params.get("properties") or {}):
                ctx["log"]("warn", f"{module}: unknown param {k!r} ignored")
    return handler(params, ctx)
