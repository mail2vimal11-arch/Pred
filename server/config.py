"""Rudra Core server configuration."""
from __future__ import annotations

import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path

from rudra.protocol import DEFAULT_CHUNK_SIZE, DEFAULT_HEARTBEAT_MS


@dataclass
class Config:
    host: str = "0.0.0.0"
    port: int = 8443
    data_dir: Path = field(default_factory=lambda: Path(__file__).resolve().parent.parent / "data")
    operator_key: str | None = None
    chunk_size: int = DEFAULT_CHUNK_SIZE
    heartbeat_ms: int = DEFAULT_HEARTBEAT_MS
    offline_after_ms: int = 3 * DEFAULT_HEARTBEAT_MS
    fs_sandbox: Path | None = None

    @classmethod
    def load(cls) -> "Config":
        data_dir = Path(os.environ.get("RUDRA_DATA_DIR",
                                       Path(__file__).resolve().parent.parent / "data"))
        data_dir.mkdir(parents=True, exist_ok=True)
        cfg = cls(
            host=os.environ.get("RUDRA_HOST", "0.0.0.0"),
            port=int(os.environ.get("RUDRA_PORT", "8443")),
            data_dir=data_dir,
        )
        key_file = data_dir / "operator_key"
        env_key = os.environ.get("RUDRA_OPERATOR_KEY")
        if env_key:
            cfg.operator_key = env_key
        elif key_file.exists():
            cfg.operator_key = key_file.read_text().strip()
        else:
            cfg.operator_key = secrets.token_urlsafe(32)
            key_file.write_text(cfg.operator_key + "\n")
            key_file.chmod(0o600)
        return cfg

    @property
    def db_path(self) -> Path:
        return self.data_dir / "rudra.db"

    @property
    def artifacts_dir(self) -> Path:
        d = self.data_dir / "artifacts"
        d.mkdir(parents=True, exist_ok=True)
        return d
