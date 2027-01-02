"""geo.location capability (simulated on python).

The python reference agent has no GPS; per the registry it reports a
deterministic simulated fix so the full task/result pipeline (including
artifacts) can be exercised on a desktop.
"""
from __future__ import annotations

import math
import time


def location(params: dict, ctx: dict) -> dict:
    t = time.time()
    # deterministic pseudo-fix derived from wall clock
    lat = round(48.858 + 0.001 * math.sin(t / 3600), 6)
    lng = round(2.2945 + 0.001 * math.cos(t / 3600), 6)
    return {
        "status": "ok",
        "code": "simulated",
        "meta": {
            "lat": lat, "lng": lng,
            "accuracy_m": 5.0,
            "altitude_m": None,
            "provider": "simulated",
            "simulated": True,
        },
        "data": None,
    }
