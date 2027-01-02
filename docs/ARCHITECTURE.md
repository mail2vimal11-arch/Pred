# Rudra — Architecture

Rudra is a research replica of the architecture of the Predator surveillance
platform (developed by Cytrox, sold under the Intellexa alliance). It reproduces
the *architecture* of that system — a two-stage delivery (stager + core agent),
an encrypted command-and-control channel, modular remote capabilities, beacon
persistence, and an operator console — as a clean-room, educational implementation.
It contains no actual exploit code; the delivery stage is a simulation of a
one-click link.

## Components

| Component | Location | Role (Predator analogue) |
|---|---|---|
| Rudra Core (C2 server) | `server/` | Cytrox C2 backend: agent registry, task dispatch, artifact store, beacon tracking |
| Rudra Agent (Python) | `agent/` | Core implant (Predator core): modular capabilities on desktop/mobile |
| Rudra Agent (Android) | `android/` | Core implant for Android (source project; build with Android Studio) |
| Rudra Stager | `server/delivery.py` | "Alien" stager analogue: tokenized link that provisions an agent |
| Operator Console | `server/console/` | Operator web UI (build-free SPA served by Rudra Core) |
| Shared library | `rudra/` | Wire protocol, cryptography, models — the contract all components implement |

## Topology

```
                    +---------------------------+
   Operator  <----> |  Console (SPA, /)         |
   (browser)  API   |  Rudra Core (FastAPI)     |
                    |  - /api/*  operator REST  |
                    |  - /c2     agent C2 (WS)  |
                    |  - /dl/*   stager links   |
                    |  - SQLite store (data/)   |
                    +---------------------------+
                       ^ encrypted WS
                       | (X25519 ECDH + AES-GCM)
        +--------------+--------------+
        |              |              |
   Python agent   Android agent   (future iOS)
   (agent/)       (android/)
```

## Key design decisions

1. **Two-stage delivery.** A stager link (`/dl/{token}`) provisions the agent:
   the stager registers a new agent identity with the core and returns the
   agent key material. This mirrors Predator's Alien (stager) -> Predator
   (core) split. No exploit chain is implemented.
2. **Per-connection session crypto.** Each C2 connection performs a fresh
   X25519 ephemeral key exchange; an AES-256-GCM session key derived via HKDF
   protects every subsequent frame. Agent identity = long-lived X25519 public
   key registered at provisioning time.
3. **Beacon persistence.** Agents heartbeat every 5 s with exponential
   backoff reconnect. The server marks an agent offline after 3 missed
   heartbeats. Agent state (key, id) is persisted on disk so restarts keep
   the same identity — the analogue of Predator's reboot persistence.
4. **Modular capabilities.** The agent exposes a module registry
   (`agent/modules/`); the server dispatches tasks by module name. Modules
   report `unsupported` rather than failing when a capability is absent on
   the host.
5. **Single SQLite store.** All state (agents, tasks, results, artifacts,
   events, links) lives in `data/rudra.db`; artifacts as blobs.

## Capability matrix (Predator analogue mapping)

| Rudra module | Predator analogue | Python agent | Android agent |
|---|---|---|---|
| `system.info` | device fingerprinting | yes | yes |
| `system.battery` | battery telemetry | best-effort | yes |
| `net.info` | network recon | yes | yes |
| `geo.location` | location tracking | simulated/null | yes (GPS) |
| `screen.capture` | screen grab | yes (mss) / null headless | yes (MediaProjection) |
| `audio.record` | audio capture | yes (sounddevice) / null | yes (MediaRecorder) |
| `comm.sms` | SMS interception | unsupported | yes |
| `comm.contacts` | contact harvesting | unsupported | yes |
| `clipboard.get` | clipboard theft | unsupported | yes |
| `fs.list` / `fs.read` | file access | yes (sandboxed to cwd) | yes (scoped) |
| `proc.list` | process enumeration | yes | yes |
| `keylog.start/stop` | keylogging | optional (pynupt not required; simulated) | accessibility stub |
| `agent.status` / `agent.selftest` | implant health | yes | yes |
| `persist.status` | persistence state | yes | yes (BootReceiver) |

## Security notes (research build)

- Operator API key and agent keys are generated server-side; transport for
  `/api/*` should be TLS in real deployments (use a reverse proxy).
- `/c2` crypto is per-connection; replay across connections is not possible
  because the session key is ephemeral.
- This is an educational system: do not deploy against hosts you do not own
  or have consent to instrument.
