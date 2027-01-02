"""net.info capability."""
from __future__ import annotations

import platform
import socket
import subprocess


def _local_ips() -> list[str]:
    ips: list[str] = []
    try:
        out = subprocess.run(
            ["ipconfig", "getaddr"] if platform.system() == "Windows"
            else ["hostname", "-I"],
            capture_output=True, text=True, timeout=5,
        )
        text = out.stdout or ""
        if platform.system() == "Windows":
            for line in text.splitlines():
                line = line.strip()
                if line.startswith("IPv4"):
                    ips.append(line.split(":", 1)[-1].strip())
        else:
            ips = [i for i in text.split() if ":" not in i]
    except Exception:
        pass
    if not ips:
        try:
            ips = [s[4][0] for s in socket.getaddrinfo(
                socket.gethostname(), None, socket.AF_INET)]
        except Exception:
            pass
    return sorted(set(ips))


def info(params: dict, ctx: dict) -> dict:
    external = None
    if params.get("external"):
        try:
            import urllib.request

            external = urllib.request.urlopen(
                "https://api.ipify.org", timeout=5).read().decode().strip()
        except Exception as e:
            return {"status": "error", "code": "external_failed",
                    "meta": {"error": str(e)}, "data": None}
    return {
        "status": "ok",
        "code": None,
        "meta": {
            "hostname": socket.gethostname(),
            "local_ips": _local_ips(),
            "external_ip": external,
        },
        "data": None,
    }
