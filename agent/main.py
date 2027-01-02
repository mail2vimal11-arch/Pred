"""Rudra agent entry point.

Usage:
    python -m agent                     # run from saved state file
    python -m agent --state PATH        # explicit state file
    python -m agent --selftest          # run capability selftest, exit
"""
from __future__ import annotations

import argparse
import asyncio
import logging
import sys

from agent.state import Identity, DEFAULT_STATE_PATH


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="rudra-agent")
    ap.add_argument("--state", default=str(DEFAULT_STATE_PATH),
                    help="agent state file")
    ap.add_argument("--selftest", action="store_true",
                    help="run capability selftest and exit")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(name)s %(levelname)s %(message)s")
    try:
        ident = Identity.load(args.state)
    except FileNotFoundError:
        print(f"no state file at {args.state}; run the stager first: "
              "python agent/stager.py <stager-url>")
        return 2

    if args.selftest:
        from agent.core import Agent

        async def _st():
            a = Agent(ident)
            from agent.capabilities import execute

            r = execute("agent.selftest", {}, a.ctx)
            print(r["meta"]["capabilities"])

        asyncio.run(_st())
        return 0

    from agent.core import Agent

    ident.boot_count += 1
    ident.save()
    agent = Agent(ident)
    logging.getLogger("rudra.agent").info(
        "starting rudra agent %s (c2=%s, boot #%d)",
        ident.agent_id, ident.c2_url, ident.boot_count)
    try:
        asyncio.run(agent.run_forever())
    except KeyboardInterrupt:
        print("\nstopped")
    return 0


if __name__ == "__main__":
    sys.exit(main())
