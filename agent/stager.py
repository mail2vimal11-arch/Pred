"""Rudra stager — Python reference agent bootstrap.

Usage:  python agent/stager.py <stager-url>

Fetches the bootstrap JSON served at /dl/{token} by Rudra Core, shows
what it will do, writes the agent state file, and runs the agent.
Nothing executes before the operator deliberately runs this script; the
delivered page itself is inert JSON.
"""
from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

# Allow running as a plain script: `python agent/stager.py <url>` from the
# repo root (or anywhere) without installing the package.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

BANNER = r"""
    _        _                 _
   / \  _ __| |__  ___   __ _ | |_
  / _ \| '__| '_ \/ _ \ / _` || __|
 / ___ \ |  |   __/ (_) | (_| || |_
/_/   \_\_|  |_|\___ \ \__,_|\__|
        |__/        \__/\____/

RUDRA reference agent (python) — stager bootstrap
"""


def fetch(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


def main(argv: list[str]) -> int:
    print(BANNER)
    if len(argv) < 2:
        print("usage: python agent/stager.py <stager-url>")
        return 2
    url = argv[1]
    print(f"* fetching bootstrap from {url}")
    try:
        body = fetch(url)
    except Exception as e:
        print(f"  failed: {e}")
        return 1

    from agent.state import Identity

    ident = Identity(
        agent_id=body["agent_id"],
        agent_key=body["agent_key"],
        agent_priv=body["agent_priv"],
        c2_url=body["c2_url"],
        http_base=body.get("http_base", ""),
        label=body.get("label", "agent"),
        persist_installed=True,
    )
    ident.save()
    print(f"* agent id   : {ident.agent_id}")
    print(f"* c2 endpoint: {ident.c2_url}")
    print(f"* state file : {ident.state_path}")
    print("* this agent will now connect and stay resident until stopped "
          "(Ctrl-C)")
    if "--yes" not in argv:
        ans = input("  proceed? [y/N] ").strip().lower()
        if ans not in ("y", "yes"):
            print("aborted; state file kept for 'python -m agent'")
            return 0

    from agent.core import Agent
    import asyncio

    agent = Agent(ident)
    try:
        asyncio.run(agent.run_forever())
    except KeyboardInterrupt:
        print("\nstopped")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
