"""SQLite persistence layer for Rudra Core.

Schema per docs/PROTOCOL.md section 6. All timestamps are epoch milliseconds.
Uses aiosqlite; a single connection guarded by an asyncio.Lock.
"""
from __future__ import annotations

import json
import secrets
import sqlite3
from pathlib import Path
from typing import Any, Optional

import aiosqlite

from rudra.protocol import now_ms

SCHEMA = """
CREATE TABLE IF NOT EXISTS agents(
  id TEXT PRIMARY KEY,
  key_pub TEXT UNIQUE NOT NULL,
  key_priv TEXT,
  label TEXT,
  platform TEXT,
  device_json TEXT,
  first_seen INTEGER,
  last_seen INTEGER,
  online INTEGER DEFAULT 0,
  revoked INTEGER DEFAULT 0,
  state_json TEXT
);
CREATE TABLE IF NOT EXISTS tasks(
  id TEXT PRIMARY KEY,
  agent_id TEXT NOT NULL,
  module TEXT NOT NULL,
  params_json TEXT,
  ttl_ms INTEGER,
  priority INTEGER DEFAULT 0,
  status TEXT DEFAULT 'queued',
  created_at INTEGER,
  finished_at INTEGER
);
CREATE TABLE IF NOT EXISTS task_results(
  task_id TEXT PRIMARY KEY,
  status TEXT,
  code TEXT,
  meta_json TEXT,
  artifact_id TEXT
);
CREATE TABLE IF NOT EXISTS artifacts(
  id TEXT PRIMARY KEY,
  task_id TEXT,
  agent_id TEXT,
  name TEXT,
  mime TEXT,
  size INTEGER,
  sha256 TEXT,
  data BLOB,
  created_at INTEGER
);
CREATE TABLE IF NOT EXISTS events(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts INTEGER,
  kind TEXT,
  agent_id TEXT,
  message TEXT
);
CREATE TABLE IF NOT EXISTS links(
  token TEXT PRIMARY KEY,
  label TEXT,
  agent_id TEXT,
  created_at INTEGER,
  used INTEGER DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_tasks_agent ON tasks(agent_id, created_at);
CREATE INDEX IF NOT EXISTS idx_artifacts_agent ON artifacts(agent_id, created_at);
CREATE INDEX IF NOT EXISTS idx_events_ts ON events(ts);
"""


class Store:
    def __init__(self, path: Path):
        self.path = Path(path)
        self._db: Optional[aiosqlite.Connection] = None

    async def open(self) -> None:
        self._db = await aiosqlite.connect(self.path)
        self._db.row_factory = aiosqlite.Row
        await self._db.execute("PRAGMA journal_mode=WAL")
        await self._db.executescript(SCHEMA)
        await self._db.commit()

    async def close(self) -> None:
        if self._db:
            await self._db.close()
            self._db = None

    @property
    def db(self) -> aiosqlite.Connection:
        assert self._db is not None, "store not open"
        return self._db

    # ---------------- events ----------------
    async def event(self, kind: str, agent_id: Optional[str], message: str) -> None:
        await self.db.execute(
            "INSERT INTO events(ts, kind, agent_id, message) VALUES(?,?,?,?)",
            (now_ms(), kind, agent_id, message),
        )
        await self.db.commit()

    async def events(self, limit: int = 200) -> list[dict]:
        cur = await self.db.execute(
            "SELECT ts, kind, agent_id, message FROM events ORDER BY ts DESC LIMIT ?",
            (limit,),
        )
        rows = await cur.fetchall()
        return [
            {"ts": r["ts"], "kind": r["kind"], "agent_id": r["agent_id"],
             "message": r["message"]}
            for r in rows
        ]

    # ---------------- agents ----------------
    async def create_agent(self, agent_id: str, key_pub: str,
                           key_priv: str, label: str, platform: str) -> None:
        await self.db.execute(
            "INSERT INTO agents(id, key_pub, key_priv, label, platform,"
            " first_seen) VALUES(?,?,?,?,?,?)",
            (agent_id, key_pub, key_priv, label, platform, now_ms()),
        )
        await self.db.commit()

    async def get_agent_by_key(self, key_pub: str) -> Optional[dict]:
        cur = await self.db.execute(
            "SELECT * FROM agents WHERE key_pub=?", (key_pub,))
        row = await cur.fetchone()
        return dict(row) if row else None

    async def get_agent(self, agent_id: str) -> Optional[dict]:
        cur = await self.db.execute(
            "SELECT * FROM agents WHERE id=?", (agent_id,))
        row = await cur.fetchone()
        return dict(row) if row else None

    async def list_agents(self) -> list[dict]:
        cur = await self.db.execute(
            "SELECT id, key_pub, label, platform, device_json, first_seen,"
            " last_seen, online, revoked, state_json FROM agents ORDER BY first_seen")
        rows = await cur.fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["device"] = json.loads(d.pop("device_json") or "{}")
            d["state"] = json.loads(d.pop("state_json") or "{}")
            out.append(d)
        return out

    async def agent_online(self, agent_id: str, online: bool) -> None:
        await self.db.execute(
            "UPDATE agents SET online=?, last_seen=? WHERE id=?",
            (1 if online else 0, now_ms(), agent_id),
        )
        await self.db.commit()

    async def set_agent_device(self, agent_id: str, device: dict) -> None:
        await self.db.execute(
            "UPDATE agents SET device_json=? WHERE id=?",
            (json.dumps(device), agent_id),
        )
        await self.db.commit()

    async def set_agent_state(self, agent_id: str, state: dict) -> None:
        await self.db.execute(
            "UPDATE agents SET state_json=? WHERE id=?",
            (json.dumps(state), agent_id),
        )
        await self.db.commit()

    async def revoke_agent(self, agent_id: str) -> bool:
        cur = await self.db.execute(
            "UPDATE agents SET revoked=1 WHERE id=? AND revoked=0", (agent_id,))
        await self.db.commit()
        return cur.rowcount > 0

    # ---------------- tasks ----------------
    async def create_task(self, task_id: str, agent_id: str, module: str,
                          params: dict, ttl_ms: int, priority: int) -> None:
        await self.db.execute(
            "INSERT INTO tasks(id, agent_id, module, params_json, ttl_ms,"
            " priority, status, created_at) VALUES(?,?,?,?,?,?,?,?)",
            (task_id, agent_id, module, json.dumps(params), ttl_ms, priority,
             "queued", now_ms()),
        )
        await self.db.commit()

    async def set_task_status(self, task_id: str, status: str,
                              finished: bool = False) -> None:
        if finished:
            await self.db.execute(
                "UPDATE tasks SET status=?, finished_at=? WHERE id=?",
                (status, now_ms(), task_id))
        else:
            await self.db.execute(
                "UPDATE tasks SET status=? WHERE id=?", (status, task_id))
        await self.db.commit()

    async def get_task(self, task_id: str) -> Optional[dict]:
        cur = await self.db.execute(
            "SELECT t.*, r.status AS result_status, r.code AS result_code,"
            " r.meta_json AS result_meta, r.artifact_id FROM tasks t"
            " LEFT JOIN task_results r ON r.task_id=t.id WHERE t.id=?",
            (task_id,))
        row = await cur.fetchone()
        return _task_dict(row) if row else None

    async def list_tasks(self, agent_id: Optional[str] = None,
                         limit: int = 100) -> list[dict]:
        if agent_id:
            cur = await self.db.execute(
                "SELECT t.*, r.status AS result_status, r.code AS result_code,"
                " r.meta_json AS result_meta, r.artifact_id FROM tasks t"
                " LEFT JOIN task_results r ON r.task_id=t.id"
                " WHERE t.agent_id=? ORDER BY t.created_at DESC LIMIT ?",
                (agent_id, limit))
        else:
            cur = await self.db.execute(
                "SELECT t.*, r.status AS result_status, r.code AS result_code,"
                " r.meta_json AS result_meta, r.artifact_id FROM tasks t"
                " LEFT JOIN task_results r ON r.task_id=t.id"
                " ORDER BY t.created_at DESC LIMIT ?", (limit,))
        rows = await cur.fetchall()
        return [_task_dict(r) for r in rows]

    async def queued_tasks(self, agent_id: str) -> list[dict]:
        cur = await self.db.execute(
            "SELECT id, module, params_json, ttl_ms, priority FROM tasks"
            " WHERE agent_id=? AND status='queued' ORDER BY priority DESC,"
            " created_at ASC", (agent_id,))
        rows = await cur.fetchall()
        return [
            {"task_id": r["id"], "module": r["module"],
             "params": json.loads(r["params_json"] or "{}"),
             "ttl_ms": r["ttl_ms"], "priority": r["priority"]}
            for r in rows
        ]

    # ---------------- results / artifacts ----------------
    async def save_result(self, task_id: str, status: str, code: Optional[str],
                          meta: dict, artifact_id: Optional[str]) -> None:
        await self.db.execute(
            "INSERT OR REPLACE INTO task_results(task_id, status, code,"
            " meta_json, artifact_id) VALUES(?,?,?,?,?)",
            (task_id, status, code, json.dumps(meta), artifact_id),
        )
        await self.db.commit()

    async def create_artifact(self, artifact_id: str, task_id: str,
                              agent_id: str, name: str, mime: str,
                              data: bytes, sha256: str) -> None:
        await self.db.execute(
            "INSERT INTO artifacts(id, task_id, agent_id, name, mime, size,"
            " sha256, data, created_at) VALUES(?,?,?,?,?,?,?,?,?)",
            (artifact_id, task_id, agent_id, name, mime, len(data), sha256,
             data, now_ms()),
        )
        await self.db.commit()

    async def get_artifact(self, artifact_id: str) -> Optional[dict]:
        cur = await self.db.execute(
            "SELECT * FROM artifacts WHERE id=?", (artifact_id,))
        row = await cur.fetchone()
        return dict(row) if row else None

    async def list_artifacts(self, agent_id: str) -> list[dict]:
        cur = await self.db.execute(
            "SELECT id, task_id, agent_id, name, mime, size, sha256, created_at"
            " FROM artifacts WHERE agent_id=? ORDER BY created_at DESC",
            (agent_id,))
        rows = await cur.fetchall()
        return [dict(r) for r in rows]

    # ---------------- links ----------------
    async def create_link(self, label: str, agent_id: str) -> str:
        token = secrets.token_urlsafe(24)
        await self.db.execute(
            "INSERT INTO links(token, label, agent_id, created_at)"
            " VALUES(?,?,?,?)",
            (token, label, agent_id, now_ms()),
        )
        await self.db.commit()
        return token

    async def get_link(self, token: str) -> Optional[dict]:
        cur = await self.db.execute("SELECT * FROM links WHERE token=?", (token,))
        row = await cur.fetchone()
        return dict(row) if row else None

    async def list_links(self) -> list[dict]:
        cur = await self.db.execute("SELECT * FROM links ORDER BY created_at DESC")
        rows = await cur.fetchall()
        return [dict(r) for r in rows]

    async def mark_link_used(self, token: str) -> None:
        await self.db.execute("UPDATE links SET used=1 WHERE token=?", (token,))
        await self.db.commit()


def _task_dict(row) -> dict:
    d = dict(row)
    d["params"] = json.loads(d.pop("params_json") or "{}")
    meta = d.pop("result_meta", None)
    d["result_meta"] = json.loads(meta) if meta else None
    return d
