"""keylog.* capabilities (python: simulated buffer, per registry note).

The reference agent does not install a global keyboard hook. start/stop
manage an in-memory buffer that selftest/stop can report; on a desktop it
stays empty unless the operator injects test keys via the console.
"""
from __future__ import annotations

from collections import deque

_buffer: deque[str] = deque(maxlen=10_000)
_started_at: float | None = None


def start(params: dict, ctx: dict) -> dict:
    global _started_at
    import time

    if _started_at is not None:
        return {"status": "ok", "code": "already_running",
                "meta": {"buffered": len(_buffer)}, "data": None}
    _started_at = time.time()
    return {"status": "ok", "code": None,
            "meta": {"simulated": True}, "data": None}


def stop(params: dict, ctx: dict) -> dict:
    global _started_at
    keys = list(_buffer)
    _buffer.clear()
    _started_at = None
    return {"status": "ok", "code": None,
            "meta": {"keys": keys, "count": len(keys),
                     "simulated": True},
            "data": None}
