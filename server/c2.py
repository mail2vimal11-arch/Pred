"""Rudra C2 session manager.

Implements the WebSocket command-and-control channel (docs/PROTOCOL.md):
plaintext hello/welcome handshake, then X25519+HKDF-derived AES-GCM
sessions, heartbeat/task/result/chunk handling, and queued-task flush on
agent connect.
"""
from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass, field
from typing import Optional

from fastapi import WebSocket, WebSocketDisconnect

from rudra import crypto, protocol as p
from rudra import modules as rmodules
from server.store import Store

log = logging.getLogger("rudra.c2")


@dataclass
class Session:
    agent_id: str
    ws: WebSocket
    cipher: crypto.SessionCipher
    send_lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    assembler: Optional[p.ChunkAssembler] = None
    assembler_task: str = ""
    pending_result: Optional[dict] = None

    async def send_envelope(self, env: p.Envelope) -> None:
        raw = self.cipher.seal(env.to_json())
        async with self.send_lock:
            await self.ws.send_bytes(raw)

    async def send_text(self, text: str) -> None:
        async with self.send_lock:
            await self.ws.send_text(text)


class C2Manager:
    def __init__(self, store: Store, config):
        self.store = store
        self.config = config
        self.sessions: dict[str, Session] = {}

    # ------------------------------------------------------------------
    async def handle(self, ws: WebSocket) -> None:
        await ws.accept()
        session: Optional[Session] = None
        try:
            session = await self._handshake(ws)
            if session is None:
                return
            self.sessions[session.agent_id] = session
            await self.store.agent_online(session.agent_id, True)
            await self.store.event("agent.connect", session.agent_id,
                                   "agent session established")
            await self._flush_queue(session)
            await self._loop(ws, session)
        except WebSocketDisconnect:
            pass
        except Exception:
            log.exception("c2 session error")
        finally:
            if session is not None:
                self.sessions.pop(session.agent_id, None)
                try:
                    await self.store.agent_online(session.agent_id, False)
                    await self.store.event("agent.disconnect", session.agent_id,
                                           "agent session ended")
                except Exception:
                    log.exception("agent offline update failed")

    # ------------------------------------------------------------------
    async def _handshake(self, ws: WebSocket) -> Optional[Session]:
        raw = await ws.receive_text()
        hello = p.decode_handshake(raw)
        if hello.get("type") != p.HS_HELLO:
            await ws.send_text(p.encode_handshake(
                {"type": p.HS_REJECT, "reason": "bad_hello"}))
            await ws.close(code=p.WS_CLOSE_REJECTED)
            return None

        agent_key = hello.get("agent_key", "")
        agent = await self.store.get_agent_by_key(agent_key)
        if agent is None or agent["revoked"]:
            reason = p.REASON_REVOKED if agent else p.REASON_UNKNOWN_AGENT
            await self.store.event("agent.reject",
                                   agent["id"] if agent else None,
                                   f"hello rejected: {reason}")
            await ws.send_text(p.encode_handshake(
                {"type": p.HS_REJECT, "reason": reason}))
            await ws.close(code=p.WS_CLOSE_REJECTED)
            return None

        # Ephemeral server key + session derivation (PROTOCOL.md section 2)
        srv_priv, srv_pub = crypto.generate_keypair()
        srv_nonce = crypto.random_nonce()
        salt = p.b64d(hello.get("nonce", "")) + srv_nonce
        shared = crypto.ecdh_shared(srv_priv, p.b64d(agent_key))
        key = crypto.derive_session_key(shared, salt)

        allowed = rmodules.module_names(hello.get("platform"))
        welcome = {
            "type": p.HS_WELCOME,
            "server_pub": p.b64e(srv_pub),
            "server_nonce": p.b64e(srv_nonce),
            "heartbeat_ms": self.config.heartbeat_ms,
            "modules": allowed,
            "config": {
                "chunk_size": self.config.chunk_size,
                "screenshot_max_width": 1280,
                "audio_format": "wav",
                "audio_max_seconds": 300,
            },
        }
        await ws.send_text(p.encode_handshake(welcome))

        device = hello.get("device") or {}
        await self.store.set_agent_device(agent["id"], device)
        await self.store.set_agent_state(agent["id"], {
            "platform": hello.get("platform"),
            "app_version": hello.get("app_version"),
        })
        return Session(agent_id=agent["id"], ws=ws,
                       cipher=crypto.SessionCipher(key))

    # ------------------------------------------------------------------
    async def _loop(self, ws: WebSocket, session: Session) -> None:
        while True:
            msg = await ws.receive()
            if msg.get("type") == "websocket.disconnect":
                raise WebSocketDisconnect(code=msg.get("code", 1000))
            data = msg.get("bytes")
            if data is None:
                continue
            try:
                env = p.Envelope.from_json(session.cipher.open(data))
            except Exception as e:
                log.warning("bad frame from %s: %s", session.agent_id, e)
                await self.store.event("agent.error", session.agent_id,
                                       f"bad frame: {e}")
                continue
            await self._dispatch(session, env)

    async def _dispatch(self, session: Session, env: p.Envelope) -> None:
        t = env.type
        if t == p.M_HEARTBEAT:
            await self.store.event("agent.heartbeat", session.agent_id,
                                   json.dumps(env.payload))
            await session.send_envelope(p.make_ack(env.id, src="server"))
        elif t == p.M_TASK_RESULT:
            await self._on_task_result(session, env)
        elif t == p.M_CHUNK:
            await self._on_chunk(session, env)
        elif t == p.M_AGENT_LOG:
            lvl = env.payload.get("level", "info")
            await self.store.event(f"agent.log.{lvl}", session.agent_id,
                                   env.payload.get("msg", ""))
        elif t == p.M_MODULE_LIST_REQ:
            specs = [
                {"name": s.name, "description": s.description, "risk": s.risk,
                 "params": s.params}
                for s in rmodules.MODULES.values()
            ]
            await session.send_envelope(p.Envelope(
                type=p.M_MODULE_LIST, payload={"modules": specs},
                src="server"))
        elif t == p.M_PERSIST:
            state = await self.store.get_agent(session.agent_id)
            cur = (state or {}).get("state_json")
            try:
                cur = json.loads(cur) if cur else {}
            except Exception:
                cur = {}
            cur["persist"] = env.payload
            await self.store.set_agent_state(session.agent_id, cur)
            await self.store.event("agent.persist", session.agent_id,
                                   json.dumps(env.payload))
        elif t == p.M_ACK:
            pass
        else:
            await session.send_envelope(p.make_ack(
                env.id, code=p.ACK_ERROR,
                message=f"unknown type {t}", src="server"))

    async def _on_task_result(self, session: Session, env: p.Envelope) -> None:
        pl = env.payload
        task_id = pl.get("task_id", "")
        status = pl.get("status", p.S_ERROR)
        if pl.get("chunks", 0) > 0:
            session.assembler = p.ChunkAssembler(
                total=pl["chunks"], expected_sha256=pl.get("sha256"),
                expected_size=pl.get("size", 0))
            session.assembler_task = task_id
            session.pending_result = {
                "status": status, "code": pl.get("code"),
                "meta": pl.get("meta") or {},
            }
            await self.store.set_task_status(task_id, "transferring")
            return
        artifact_id = None
        if pl.get("data_b64"):
            data = p.b64d(pl["data_b64"])
            artifact_id = await self._store_artifact(session, task_id, data,
                                                     pl.get("meta"))
        await self.store.save_result(task_id, status, pl.get("code"),
                                     pl.get("meta") or {}, artifact_id)
        await self.store.set_task_status(task_id, status, finished=True)
        await self.store.event("task.result", session.agent_id,
                               f"{task_id} {status} code={pl.get('code')}")
        await session.send_envelope(p.make_ack(env.id, src="server"))

    async def _on_chunk(self, session: Session, env: p.Envelope) -> None:
        if session.assembler is None:
            return
        pl = env.payload
        task_id = pl.get("task_id", "")
        data = p.b64d(pl.get("data_b64", ""))
        try:
            done = session.assembler.add(int(pl["seq"]), data)
        except ValueError as e:
            await self.store.event("task.error", session.agent_id,
                                   f"chunk error {task_id}: {e}")
            session.assembler = None
            return
        if not done:
            return
        full = session.assembler.finalize()
        session.assembler = None
        artifact_id = await self._store_artifact(session, task_id, full, None)
        pending = session.pending_result or {}
        session.pending_result = None
        meta = pending.get("meta") or {}
        status = pending.get("status") or "ok"
        code = pending.get("code")
        await self.store.save_result(task_id, status, code, meta, artifact_id)
        await self.store.set_task_status(task_id, status, finished=True)
        await self.store.event("task.result", session.agent_id,
                               f"{task_id} {status} artifact={artifact_id} "
                               f"size={len(full)}")

    async def _store_artifact(self, session: Session, task_id: str,
                              data: bytes, meta: Optional[dict]) -> str:
        import hashlib

        import uuid

        meta = meta or {}
        name = meta.get("name") or f"task_{task_id[:8]}"
        mime = meta.get("mime") or "application/octet-stream"
        aid = str(uuid.uuid4())
        await self.store.create_artifact(aid, task_id, session.agent_id,
                                         name, mime, data,
                                         hashlib.sha256(data).hexdigest())
        return aid

    # ------------------------------------------------------------------
    async def dispatch_task(self, task_id: str, agent_id: str, module: str,
                            params: dict, ttl_ms: int, priority: int) -> str:
        """Queue a task; if the agent is online, push it immediately."""
        await self.store.create_task(task_id, agent_id, module, params,
                                     ttl_ms, priority)
        await self.store.event("task.dispatch", agent_id,
                               f"{task_id} {module}")
        session = self.sessions.get(agent_id)
        if session is None:
            return "queued"
        env = p.Envelope(
            type=p.M_TASK,
            payload={"task_id": task_id, "module": module, "params": params,
                     "ttl_ms": ttl_ms, "priority": priority},
            src="server",
        )
        await session.send_envelope(env)
        await self.store.set_task_status(task_id, "sent")
        return "sent"

    async def _flush_queue(self, session: Session) -> None:
        for q in await self.store.queued_tasks(session.agent_id):
            env = p.Envelope(
                type=p.M_TASK,
                payload={"task_id": q["task_id"], "module": q["module"],
                         "params": q["params"], "ttl_ms": q["ttl_ms"],
                         "priority": q["priority"]},
                src="server",
            )
            await session.send_envelope(env)
            await self.store.set_task_status(q["task_id"], "sent")
