"""Operator REST API (docs/PROTOCOL.md section 5).

The router is built with build_router(ctx) once the Store/C2Manager/config
triple is known, and included into the FastAPI app in server/main.py.
Auth: every endpoint except /api/health requires header X-Rudra-Key.
"""
from __future__ import annotations

import asyncio
import json
import uuid
from typing import Optional

from fastapi import APIRouter, Header, HTTPException, Query, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from rudra import crypto
from rudra import protocol as p
from rudra import modules as rmodules
from server.c2 import C2Manager
from server.store import Store


class AuthCtx:
    def __init__(self, store: Store, c2: C2Manager, config):
        self.store = store
        self.c2 = c2
        self.config = config


class AgentIn(BaseModel):
    label: str = "agent"
    platform: str = "python"


class TaskIn(BaseModel):
    module: str
    params: dict = {}
    ttl_ms: int = p.DEFAULT_TTL_MS
    priority: int = 0


class LinkIn(BaseModel):
    label: str = "link"
    agent_id: str


def build_router(ctx: AuthCtx) -> APIRouter:
    r = APIRouter(prefix="/api", tags=["operator"])

    def auth(x_rudra_key: Optional[str] = None) -> None:
        if not x_rudra_key or x_rudra_key != ctx.config.operator_key:
            raise HTTPException(401, "bad operator key")

    # ------------------------------------------------------------------
    # health / modules
    # ------------------------------------------------------------------

    @r.get("/health")
    async def health():
        return {"ok": True, "service": "rudra-core",
                "version": p.PROTOCOL_VERSION}

    @r.get("/modules")
    async def mods(x_rudra_key: Optional[str] = Header(None)):
        auth(x_rudra_key)
        return [
            {"name": s.name, "description": s.description, "risk": s.risk,
             "params": s.params, "platforms": list(s.platforms)}
            for s in rmodules.MODULES.values()
        ]

    # ------------------------------------------------------------------
    # agents
    # ------------------------------------------------------------------

    @r.post("/agents")
    async def create_agent(body: AgentIn, x_rudra_key: Optional[str] = Header(None)):
        auth(x_rudra_key)
        priv, pub = crypto.generate_keypair()
        agent_id = str(uuid.uuid4())
        key_pub = p.b64e(pub)
        key_priv = p.b64e(priv)
        await ctx.store.create_agent(agent_id, key_pub, key_priv,
                                     body.label, body.platform)
        await ctx.store.event("agent.provision", agent_id,
                              f"agent provisioned: {body.label}")
        return {
            "agent_id": agent_id,
            "agent_key": key_pub,     # public key (registered identity)
            "agent_priv": p.b64e(priv),  # delivered once at provisioning
        }

    @r.get("/agents")
    async def list_agents(x_rudra_key: Optional[str] = Header(None)):
        auth(x_rudra_key)
        agents = await ctx.store.list_agents()
        now = p.now_ms()
        out = []
        for a in agents:
            online = bool(a.get("online"))
            if not online and a.get("last_seen"):
                online = (now - a["last_seen"]) <= ctx.config.offline_after_ms
            a["status"] = "online" if online else "offline"
            out.append(a)
        return out

    @r.get("/agents/{agent_id}")
    async def get_agent(agent_id: str, x_rudra_key: Optional[str] = Header(None)):
        auth(x_rudra_key)
        a = await ctx.store.get_agent(agent_id)
        if not a:
            raise HTTPException(404, "agent not found")
        a["device"] = json.loads(a.pop("device_json") or "{}")
        a["state"] = json.loads(a.pop("state_json") or "{}")
        a["tasks"] = await ctx.store.list_tasks(agent_id, limit=20)
        return a

    @r.delete("/agents/{agent_id}")
    async def revoke_agent(agent_id: str, x_rudra_key: Optional[str] = Header(None)):
        auth(x_rudra_key)
        ok = await ctx.store.revoke_agent(agent_id)
        if not ok:
            raise HTTPException(404, "agent not found or already revoked")
        await ctx.store.event("agent.revoke", agent_id, "agent revoked")
        return {"ok": True}

    # ------------------------------------------------------------------
    # tasks
    # ------------------------------------------------------------------

    @r.post("/agents/{agent_id}/tasks")
    async def dispatch_task(agent_id: str, body: TaskIn,
                            x_rudra_key: Optional[str] = Header(None)):
        auth(x_rudra_key)
        a = await ctx.store.get_agent(agent_id)
        if not a or a["revoked"]:
            raise HTTPException(404, "agent not found")
        if rmodules.get(body.module) is None:
            raise HTTPException(400, f"unknown module: {body.module}")
        task_id = str(uuid.uuid4())
        status = await ctx.c2.dispatch_task(
            task_id, agent_id, body.module, body.params,
            body.ttl_ms, body.priority)
        return {"task_id": task_id, "status": status}

    @r.get("/tasks")
    async def list_tasks(agent_id: Optional[str] = None,
                         limit: int = Query(100, le=500),
                         x_rudra_key: Optional[str] = Header(None)):
        auth(x_rudra_key)
        return await ctx.store.list_tasks(agent_id, limit)

    @r.get("/tasks/{task_id}")
    async def get_task(task_id: str, x_rudra_key: Optional[str] = Header(None)):
        auth(x_rudra_key)
        t = await ctx.store.get_task(task_id)
        if not t:
            raise HTTPException(404, "task not found")
        return t

    # ------------------------------------------------------------------
    # artifacts
    # ------------------------------------------------------------------

    @r.get("/agents/{agent_id}/artifacts")
    async def list_artifacts(agent_id: str, x_rudra_key: Optional[str] = Header(None)):
        auth(x_rudra_key)
        return await ctx.store.list_artifacts(agent_id)

    @r.get("/artifacts/{artifact_id}")
    async def get_artifact(artifact_id: str, x_rudra_key: Optional[str] = Header(None)):
        auth(x_rudra_key)
        art = await ctx.store.get_artifact(artifact_id)
        if not art:
            raise HTTPException(404, "artifact not found")
        return Response(content=art["data"], media_type=art["mime"],
                        headers={"X-SHA256": art["sha256"],
                                 "X-Artifact-Name": art["name"]})

    # ------------------------------------------------------------------
    # events
    # ------------------------------------------------------------------

    @r.get("/events")
    async def list_events(limit: int = Query(200, le=1000),
                          x_rudra_key: Optional[str] = Header(None)):
        auth(x_rudra_key)
        return await ctx.store.events(limit)

    @r.get("/events/stream")
    async def event_stream(x_rudra_key: Optional[str] = Header(None),
                           key: Optional[str] = Query(None)):
        # EventSource cannot set custom headers, so the key may also be
        # supplied as a ?key= query parameter.
        auth(x_rudra_key or key)

        async def gen():
            yield ": connected\n\n"
            last = p.now_ms()
            while True:
                rows = await ctx.store.events(200)
                fresh = [row for row in rows if row["ts"] > last]
                for row in fresh:
                    yield f"data: {json.dumps(row)}\n\n"
                    last = max(last, row["ts"])
                await asyncio.sleep(2)

        return StreamingResponse(gen(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache",
                                          "X-Accel-Buffering": "no"})

    # ------------------------------------------------------------------
    # links (stager delivery)
    # ------------------------------------------------------------------

    @r.post("/links")
    async def create_link(body: LinkIn, x_rudra_key: Optional[str] = Header(None)):
        auth(x_rudra_key)
        agent = await ctx.store.get_agent(body.agent_id)
        if not agent or agent["revoked"]:
            raise HTTPException(404, "agent not found")
        if not agent["key_priv"]:
            raise HTTPException(409, "agent has no stored key for stager")
        token = await ctx.store.create_link(body.label, body.agent_id)
        host = "localhost" if ctx.config.host == "0.0.0.0" else ctx.config.host
        await ctx.store.event("link.create", body.agent_id,
                              f"stager link created: {body.label}")
        return {"token": token,
                "url": f"http://{host}:{ctx.config.port}/dl/{token}"}

    @r.get("/links")
    async def list_links(x_rudra_key: Optional[str] = Header(None)):
        auth(x_rudra_key)
        return await ctx.store.list_links()

    return r
