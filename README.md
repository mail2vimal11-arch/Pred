# Rudra

Rudra is a clean-room architectural replica of the Predator (Intellexa)
spyware system: an ECDH-encrypted C2 channel, a modular capability system,
chunked artifact transfer with SHA-256 integrity, an operator console, and a
one-click stager delivery link.

This is an architecture/protocol study, not a re-implementation of any
published exploits. The delivery stage is a simulated stager link: the
target operator (or a test device) explicitly runs the agent.

## Layout

```
pred/
├── rudra/            shared protocol + crypto library (Python)
│   ├── crypto.py     X25519 ECDH, HKDF-SHA256, AES-256-GCM session cipher
│   ├── protocol.py   envelope, handshake, result chunking, ChunkAssembler
│   └── modules.py    capability matrix (source of truth for all agents)
├── server/           Rudra Core — C2 server + operator API + stager delivery
│   ├── main.py       FastAPI app factory (WS /c2, HTTP API, console SPA)
│   ├── store.py      aiosqlite persistence (agents/tasks/artifacts/events)
│   ├── c2.py         agent websocket: handshake, task dispatch, artifacts
│   ├── api.py        operator REST API + SSE event stream
│   └── delivery.py   one-click stager link provisioning
├── agent/            Python reference agent (stager entry point)
│   ├── stager.py     CLI: fetch bootstrap by link, start agent
│   ├── core.py       C2 session loop with reconnect/backoff
│   └── capabilities/ fs, net, sysinfo, clipboard, geo (simulated)
├── android/          Android agent (Kotlin) — com.rudra.agent
├── tests/            pytest suite (crypto, protocol, server API, SSE)
└── docs/             ARCHITECTURE.md, PROTOCOL.md (wire contract), gantt
```

## Quick start (Core + Python agent)

```bash
pip install -r requirements.txt

# 1. start the C2 server
RUDRA_PORT=18443 python -m server.main

# 2. create an agent link (operator key printed on first start,
#    stored in data/operator_key)
curl -X POST http://127.0.0.1:18443/api/links -H "X-Rudra-Key: $KEY" \
     -H "Content-Type: application/json" -d '{"label":"demo"}'
# -> {"url": "http://127.0.0.1:18443/dl/<token>", ...}

# 3. run the agent from the stager link
python agent/stager.py "<the url above>" --yes

# 4. open the operator console
http://127.0.0.1:18443/
```

## Tests

```bash
python -m pytest tests -q        # 34 tests
python data/e2e_fixture.py run   # full E2E: agent + 600KB chunked artifact
```

## Android

```bash
cd android
gradle assembleDebug             # app/build/outputs/apk/debug/app-debug.apk
```

The app pastes a stager link on first run, derives the same session key as
the Python agent (X25519 + HKDF-SHA256 + AES-256-GCM, byte-identical wire
format), and registers on the same /c2 endpoint.

## Environment variables (server)

| var                | default | meaning                     |
|--------------------|---------|-----------------------------|
| RUDRA_DATA_DIR     | ./data  | SQLite + key storage        |
| RUDRA_HOST         | 0.0.0.0 | bind address                |
| RUDRA_PORT         | 8443    | listen port                 |
| RUDRA_OPERATOR_KEY | random  | operator API key (persisted)|

## Security notes

- Operator API: static key in `X-Rudra-Key` header (single-operator model).
- Stager links are bearer secrets; revoke via `DELETE /api/agents/{id}`.
- All C2 traffic after handshake is AES-256-GCM over ECDH(X25519) with
  per-message nonces; artifacts carry SHA-256 digests.
- The fs capability is sandboxed to a configured directory.
