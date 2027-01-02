"""Rudra Core — C2 server, operator API, stager, and console.

Run:  python -m server.main
or:   uvicorn server.main:app --host 0.0.0.0 --port 8443
"""
from __future__ import annotations

import asyncio
import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.websockets import WebSocket

from server import api, delivery
from server.config import Config
from server.c2 import C2Manager
from server.store import Store

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(name)s %(levelname)s %(message)s",
)
log = logging.getLogger("rudra.core")


def create_app(config: Config | None = None) -> FastAPI:
    config = config or Config.load()
    store = Store(config.db_path)
    c2 = C2Manager(store, config)
    ctx = api.AuthCtx(store, c2, config)

    app = FastAPI(title="Rudra Core", version="1.0.0")
    app.state.config = config
    app.state.store = store
    app.state.c2 = c2

    @app.on_event("startup")
    async def startup():
        await store.open()
        app.state.sweep_task = asyncio.create_task(_sweep(store, config))
        log.info("rudra core up: %s:%s data=%s",
                 config.host, config.port, config.data_dir)

    @app.on_event("shutdown")
    async def shutdown():
        if getattr(app.state, "sweep_task", None):
            app.state.sweep_task.cancel()
        await store.close()

    @app.websocket("/c2")
    async def c2_endpoint(ws: WebSocket):
        await c2.handle(ws)

    app.include_router(api.build_router(ctx))
    app.include_router(delivery.build_router(store, config))

    console_dir = Path(__file__).resolve().parent / "console"
    app.mount("/", StaticFiles(directory=console_dir, html=True),
              name="console")
    return app


async def _sweep(store: Store, config: Config) -> None:
    """Mark agents offline when their last heartbeat ages out."""
    from rudra.protocol import now_ms

    while True:
        await asyncio.sleep(config.heartbeat_ms)
        try:
            for a in await store.list_agents():
                if (a.get("online") and not a.get("revoked")
                        and a.get("last_seen")
                        and now_ms() - a["last_seen"]
                        > config.offline_after_ms):
                    await store.agent_online(a["id"], False)
                    await store.event("agent.offline", a["id"],
                                      "heartbeat timeout")
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("offline sweep failed")


app = create_app()


def main() -> None:
    import uvicorn

    cfg = app.state.config
    uvicorn.run(app, host=cfg.host, port=cfg.port, log_level="info")


if __name__ == "__main__":
    main()
