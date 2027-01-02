"""Rudra wire protocol: envelope framing, message types, chunking.

Reference implementation of docs/PROTOCOL.md. All components (server,
python agent, android agent) must use these helpers so framing stays
byte-compatible.
"""
from __future__ import annotations

import base64
import json
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Optional

PROTOCOL_VERSION = 1
DEFAULT_CHUNK_SIZE = 256_000
DEFAULT_HEARTBEAT_MS = 5_000
DEFAULT_TTL_MS = 30_000

# Message types
M_HEARTBEAT = "heartbeat"
M_ACK = "ack"
M_TASK = "task"
M_TASK_RESULT = "task_result"
M_CHUNK = "chunk"
M_AGENT_LOG = "agent_log"
M_MODULE_LIST = "module_list"
M_MODULE_LIST_REQ = "module_list_req"
M_PERSIST = "persist"
M_AGENT_REBOOT = "agent_reboot"

# Task result statuses
S_OK = "ok"
S_ERROR = "error"
S_TIMEOUT = "timeout"
S_UNSUPPORTED = "unsupported"

# Ack codes
ACK_OK = "ok"
ACK_ERROR = "error"

# Handshake (pre-session, text frames)
HS_HELLO = "hello"
HS_WELCOME = "welcome"
HS_REJECT = "reject"
REASON_UNKNOWN_AGENT = "unknown_agent"
REASON_REVOKED = "revoked"

WS_CLOSE_REJECTED = 4004


def now_ms() -> int:
    return int(time.time() * 1000)


def new_id() -> str:
    return str(uuid.uuid4())


def b64e(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def b64d(s: str) -> bytes:
    return base64.b64decode(s.encode("ascii"))


@dataclass
class Envelope:
    """One protocol message (post-handshake)."""

    type: str
    payload: dict = field(default_factory=dict)
    id: str = field(default_factory=new_id)
    ts: int = field(default_factory=now_ms)
    src: str = "agent"
    reply_to: Optional[str] = None

    def to_json(self) -> bytes:
        obj = {
            "v": PROTOCOL_VERSION,
            "id": self.id,
            "ts": self.ts,
            "src": self.src,
            "type": self.type,
            "reply_to": self.reply_to,
            "payload": self.payload,
        }
        return json.dumps(obj, separators=(",", ":")).encode("utf-8")

    @classmethod
    def from_json(cls, raw: bytes) -> "Envelope":
        obj = json.loads(raw.decode("utf-8"))
        if obj.get("v") != PROTOCOL_VERSION:
            raise ValueError(f"unsupported protocol version: {obj.get('v')}")
        return cls(
            type=obj["type"],
            payload=obj.get("payload") or {},
            id=obj["id"],
            ts=int(obj.get("ts") or 0),
            src=obj.get("src", "?"),
            reply_to=obj.get("reply_to"),
        )


def make_ack(reply_to: str, code: str = ACK_OK, message: Optional[str] = None,
             src: str = "agent") -> Envelope:
    return Envelope(
        type=M_ACK,
        payload={"code": code, "message": message},
        reply_to=reply_to,
        src=src,
    )


# ---------------------------------------------------------------------------
# Chunking (docs/PROTOCOL.md section 4 "Chunking rules")
# ---------------------------------------------------------------------------

def split_payload(data: bytes, chunk_size: int = DEFAULT_CHUNK_SIZE) -> list[bytes]:
    """Split binary payload into chunks of at most chunk_size bytes."""
    if not data:
        return []
    return [data[i:i + chunk_size] for i in range(0, len(data), chunk_size)]


@dataclass
class ResultParts:
    """task_result payload (+ chunk messages) for a binary result."""

    task_id: str
    status: str
    code: Optional[str]
    meta: dict
    data: Optional[bytes]  # full binary payload (may be None for meta-only)
    inline: Optional[str]  # b64 if it fit inline, else None
    chunks: int
    sha256: Optional[str]
    size: int


def build_result(task_id: str, status: str, code: Optional[str] = None,
                 meta: Optional[dict] = None, data: Optional[bytes] = None,
                 chunk_size: int = DEFAULT_CHUNK_SIZE) -> tuple[dict, list[tuple[int, bytes]]]:
    """Build (task_result_payload, [(seq, chunk_bytes), ...]).

    data=None  -> meta-only result.
    data small -> inline b64, chunks=0.
    data large -> chunks=1..N to be sent as separate `chunk` messages.
    """
    import hashlib

    meta = meta or {}
    if data is None:
        payload = {
            "task_id": task_id, "status": status, "code": code,
            "meta": meta, "data": None, "data_b64": None,
            "chunks": 0, "sha256": None, "size": 0,
        }
        return payload, []

    digest = hashlib.sha256(data).hexdigest()
    parts = split_payload(data, chunk_size)
    if len(parts) <= 1:
        payload = {
            "task_id": task_id, "status": status, "code": code,
            "meta": meta, "data": None, "data_b64": b64e(data),
            "chunks": 0, "sha256": digest, "size": len(data),
        }
        return payload, []

    payload = {
        "task_id": task_id, "status": status, "code": code,
        "meta": meta, "data": None, "data_b64": None,
        "chunks": len(parts), "sha256": digest, "size": len(data),
    }
    chunk_msgs = [(i + 1, part) for i, part in enumerate(parts)]
    return payload, chunk_msgs


class ChunkAssembler:
    """Server-side reassembly of chunked task results."""

    def __init__(self, total: int, expected_sha256: Optional[str], expected_size: int):
        self.total = total
        self.expected_sha256 = expected_sha256
        self.expected_size = expected_size
        self.parts: dict[int, bytes] = {}

    def add(self, seq: int, data: bytes) -> bool:
        if not (1 <= seq <= self.total):
            raise ValueError(f"chunk seq out of range: {seq}")
        if seq in self.parts:
            raise ValueError(f"duplicate chunk seq: {seq}")
        self.parts[seq] = data
        return len(self.parts) == self.total

    def finalize(self) -> bytes:
        import hashlib

        if len(self.parts) != self.total:
            raise ValueError("incomplete chunk set")
        out = b"".join(self.parts[i] for i in range(1, self.total + 1))
        if self.expected_size and len(out) != self.expected_size:
            raise ValueError("chunked payload size mismatch")
        if self.expected_sha256:
            got = hashlib.sha256(out).hexdigest()
            if got != self.expected_sha256:
                raise ValueError("chunked payload sha256 mismatch")
        return out


def encode_handshake(obj: dict) -> str:
    return json.dumps(obj, separators=(",", ":"))


def decode_handshake(raw: str) -> dict:
    return json.loads(raw)
