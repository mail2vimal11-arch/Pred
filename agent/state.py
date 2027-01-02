"""Agent identity/state on disk.

The state file (default: ~/.rudra/agent.json) holds the identity the stager
delivered: agent_id, keys, C2 endpoint. The stager writes it; the agent
reads it. `boot_count` is incremented on every start (persistence metric).
"""
from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional

DEFAULT_STATE_PATH = Path.home() / ".rudra" / "agent.json"


@dataclass
class Identity:
    agent_id: str
    agent_key: str     # b64 X25519 public key (registered identity)
    agent_priv: str    # b64 X25519 private key
    c2_url: str        # ws(s)://host:port/c2
    http_base: str = ""
    label: str = "agent"
    boot_count: int = 0
    persist_installed: bool = False

    @property
    def state_path(self) -> Path:
        return DEFAULT_STATE_PATH

    @classmethod
    def load(cls, path: Optional[Path] = None) -> "Identity":
        path = path or DEFAULT_STATE_PATH
        obj = json.loads(Path(path).read_text())
        return cls(
            agent_id=obj["agent_id"],
            agent_key=obj["agent_key"],
            agent_priv=obj["agent_priv"],
            c2_url=obj["c2_url"],
            http_base=obj.get("http_base", ""),
            label=obj.get("label", "agent"),
            boot_count=int(obj.get("boot_count", 0)),
            persist_installed=bool(obj.get("persist_installed", False)),
        )

    def save(self, path: Optional[Path] = None) -> None:
        path = Path(path or self.state_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(asdict(self), indent=2))
        try:
            path.chmod(0o600)
        except OSError:
            pass
