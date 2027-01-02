"""Rudra module registry — single source of truth for capability names.

Each module is a remote-executable capability the agent exposes and the
server can dispatch. Names are stable `<domain>.<capability>` strings.
`platforms` lists which agent platforms implement it; others report
`unsupported`.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass(frozen=True)
class ModuleSpec:
    name: str
    description: str
    risk: str = "low"  # low | medium | high
    platforms: tuple[str, ...] = ("python", "android")
    params: dict = field(default_factory=dict)  # JSON-schema-ish


MODULES: dict[str, ModuleSpec] = {}


def _reg(name, description, risk="low", platforms=("python", "android"), params=None):
    spec = ModuleSpec(name=name, description=description, risk=risk,
                      platforms=tuple(platforms), params=params or {})
    MODULES[name] = spec
    return spec


# system
_reg("system.info",
     "Device/host fingerprint: platform, model, OS, app version, hostname.",
     risk="low",
     params={"type": "object", "properties": {}})
_reg("system.battery",
     "Battery level and charging state (best-effort on desktop).",
     risk="low",
     params={"type": "object", "properties": {}})

# network
_reg("net.info",
     "Network interfaces, local IPs, default route, and (android) wifi SSID.",
     risk="low",
     params={"type": "object", "properties": {
         "external": {"type": "boolean", "description": "Resolve public IP (outbound call).",
                      "default": False}}})

# geo
_reg("geo.location",
     "Current geographic position (GPS on android; null/simulated on python).",
     risk="medium",
     params={"type": "object", "properties": {
         "timeout_ms": {"type": "integer", "default": 10000}}})

# screen
_reg("screen.capture",
     "Capture the current screen as a PNG.",
     risk="medium",
     platforms=("python", "android"),
     params={"type": "object", "properties": {
         "max_width": {"type": "integer", "default": 1280}}})

# audio
_reg("audio.record",
     "Record microphone audio for up to N seconds as WAV.",
     risk="high",
     platforms=("python", "android"),
     params={"type": "object", "properties": {
         "seconds": {"type": "integer", "default": 10, "maximum": 300}}})

# communications (android)
_reg("comm.sms",
     "List and read SMS messages (android).",
     risk="high",
     platforms=("android",),
     params={"type": "object", "properties": {
         "action": {"type": "string", "enum": ["list", "read"], "default": "list"},
         "limit": {"type": "integer", "default": 50},
         "thread_id": {"type": "string"}}})
_reg("comm.contacts",
     "Read the contact list (android).",
     risk="high",
     platforms=("android",),
     params={"type": "object", "properties": {
         "limit": {"type": "integer", "default": 200}}})
_reg("clipboard.get",
     "Read the clipboard text (android).",
     risk="medium",
     platforms=("android",),
     params={"type": "object", "properties": {}})

# filesystem
_reg("fs.list",
     "List a directory (sandboxed to the agent working directory).",
     risk="medium",
     params={"type": "object", "properties": {
         "path": {"type": "string", "default": "."}}})
_reg("fs.read",
     "Read a file (sandboxed; size capped) and return bytes.",
     risk="high",
     params={"type": "object", "properties": {
         "path": {"type": "string"},
         "max_bytes": {"type": "integer", "default": 5242880}}})

# process
_reg("proc.list",
     "Enumerate running processes.",
     risk="medium",
     params={"type": "object", "properties": {
         "limit": {"type": "integer", "default": 200}}})

# keylogging
_reg("keylog.start",
     "Start keylogging (python: simulated buffer; android: accessibility stub).",
     risk="high",
     params={"type": "object", "properties": {}})
_reg("keylog.stop",
     "Stop keylogging and flush buffered keys.",
     risk="high",
     params={"type": "object", "properties": {}})

# agent control
_reg("agent.status",
     "Implant health: uptime, queue depth, last heartbeat, module count.",
     risk="low",
     params={"type": "object", "properties": {}})
_reg("agent.selftest",
     "Run a capability self-test and report per-module availability.",
     risk="low",
     params={"type": "object", "properties": {}})
_reg("persist.status",
     "Persistence state: installed flag, state file, boot count.",
     risk="low",
     params={"type": "object", "properties": {}})
_reg("agent.reboot",
     "Request agent reboot (recorded; python no-ops).",
     risk="medium",
     params={"type": "object", "properties": {}})


def module_names(platform: Optional[str] = None) -> list[str]:
    if platform is None:
        return sorted(MODULES)
    return sorted(n for n, s in MODULES.items() if platform in s.platforms)


def get(name: str) -> Optional[ModuleSpec]:
    return MODULES.get(name)
