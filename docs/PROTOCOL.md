# Rudra Wire Protocol — v1

Authoritative contract for all components. The reference implementation of the
framing/crypto primitives lives in `rudra/protocol.py` and `rudra/crypto.py`;
this document describes the wire behavior.

## 1. Transport

- WebSocket endpoint: `ws(s)://<host>:<port>/c2`
- Frame types used:
  - **Text frames** — only during the pre-session handshake (`hello`, `welcome`, `reject`).
  - **Binary frames** — every message after the session is established:
    `nonce(12 bytes) || AES-GCM ciphertext(+16 byte tag)` of a UTF-8 JSON envelope.

## 2. Handshake

1. **Agent -> Server** (text): `hello`
   ```json
   {"type":"hello","agent_key":"<b64 X25519 pub, 32B>","agent_id":"<uuid4>",
    "nonce":"<b64 32B random>","version":"1.0.0",
    "platform":"python|android|ios","app_version":"1.0.0",
    "device":{"model":"...","os":"...","os_version":"..."}}
   ```
2. **Server -> Agent** (text):
   - Unknown/revoked `agent_key`: `{"type":"reject","reason":"unknown_agent"}` then close (code 4004).
   - Known: `welcome`
     ```json
     {"type":"welcome","server_pub":"<b64 X25519 ephemeral pub 32B>",
      "server_nonce":"<b64 32B random>","heartbeat_ms":5000,
      "modules":["system.info","net.info","..."],
      "config":{"chunk_size":256000,"screenshot_max_width":1280,"audio_format":"wav","audio_max_seconds":300}}
     ```
3. **Session key derivation** (both sides, must match):
   ```
   shared    = X25519(agent_priv, server_pub)      # == X25519(server_priv, agent_pub)
   session   = HKDF-SHA256(ikm=shared,
                           salt=agent_nonce || server_nonce,
                           info=b"rudra/v1/session", length=32)
   ```
4. From this point on, every message is an encrypted binary frame (section 3).
   The agent sends the first encrypted message: a `heartbeat` (section 4).

## 3. Envelope

All post-handshake messages are JSON envelopes:

```json
{"v":1,"id":"<uuid4>","ts":1735700000000,"src":"agent|server",
 "type":"<message type>","reply_to":null,"payload":{...}}
```

- `id` — unique per message; used for `ack`/`reply_to`.
- `ts` — sender epoch milliseconds.
- `reply_to` — envelope `id` being answered (may be null).
- Envelopes are serialized UTF-8, then sealed with the session key.

## 4. Message types

| type | direction | payload | notes |
|---|---|---|---|
| `heartbeat` | agent→server | `{"battery":int\|null,"network":"wifi\|cellular\|ethernet\|unknown","uptime_s":float,"tasks_pending":int,"state":"idle\|busy"}` | every `heartbeat_ms`; server replies `ack` |
| `ack` | both | `{"code":"ok\|error","message":str\|null}` | `reply_to` set to the acked envelope id |
| `task` | server→agent | `{"task_id":"<uuid4>","module":"<name>","params":{...},"ttl_ms":int,"priority":0\|1\|2}` | priority 2 = urgent, preempts queue |
| `task_result` | agent→server | `{"task_id":"<uuid4>","status":"ok\|error\|timeout\|unsupported","code":str\|null,"meta":{...},"data":{...}\|null,"data_b64":str\|null,"chunks":int,"sha256":str\|null,"size":int}` | see chunking below |
| `chunk` | agent→server | `{"task_id":"<uuid4>","seq":int,"total":int,"data_b64":"<b64 ≤ chunk_size bytes>"}` | seq is 1-based; sent immediately after a chunked `task_result` |
| `agent_log` | agent→server | `{"level":"info\|warn\|error","msg":"..."}` | server stores as event |
| `module_list` | server→agent | `{"modules":[{"name":"...","description":"...","risk":"low\|medium\|high","params":{"type":"object","properties":{...}}}]}` | sent after welcome on request (agent may send `module_list_req`) |
| `module_list_req` | agent→server | `{}` | request module_list |
| `persist` | agent→server | `{"installed":bool,"state_file":str,"boot_count":int}` | sent on connect after heartbeat |
| `agent_reboot` | server→agent | `{}` | agent records request, sends `persist` with `reboot_requested:true` on next connect (python: no-ops) |

### Chunking rules (large binary results)

- `chunk_size` from `welcome.config` (default 256,000 bytes).
- If the binary payload `data` is `<= chunk_size`: put base64 in `task_result.data_b64`, `chunks=0`.
- Otherwise: `task_result.data_b64=null`, `chunks=N`, `sha256` and `size` of the
  full payload; then send `chunk` messages `seq=1..N`, each carrying
  `base64(payload[(seq-1)*chunk_size : seq*chunk_size])` (last chunk shorter).
- Server reassembles, verifies sha256, stores the artifact (section 5).

### Task lifecycle

1. Server stores task (status `queued`), pushes `task` to the agent's live session if connected, else holds it (status `queued`).
2. Agent executes with `ttl_ms` deadline; overrun → `status:"timeout"`.
3. Agent sends `task_result` (+chunks). Server marks task `done`/`error`/`timeout`/`unsupported`, stores result, records event.
4. Unknown module name → `status:"unsupported", code:"unknown_module"`.

## 5. Operator REST API (console + humans)

Base: `/api`, auth header `X-Rudra-Key: <operator key>` (server-generated,
`data/operator_key`, env override `RUDRA_OPERATOR_KEY`). JSON bodies.

| Method & path | purpose |
|---|---|
| `GET /api/health` | liveness (no auth) |
| `POST /api/agents` body `{"label":str,"platform":str}` | provision agent (server generates the X25519 keypair) → returns `{"agent_id","agent_key","agent_priv"}` (base64). The server retains `key_priv` so stager links bound to the agent can bootstrap it |
| `GET /api/agents` | list agents with `status: online\|offline`, `last_seen`, `device`, `battery` |
| `GET /api/agents/{agent_id}` | detail incl. recent tasks |
| `DELETE /api/agents/{agent_id}` | revoke (C2 hello then rejected) |
| `POST /api/agents/{agent_id}/tasks` body `{"module":str,"params":{},"ttl_ms":30000,"priority":0}` | dispatch task → `{"task_id","status":"queued\|sent"}` |
| `GET /api/tasks?agent_id=...` | list tasks (newest first, limit 100) |
| `GET /api/tasks/{task_id}` | task + result meta |
| `GET /api/agents/{agent_id}/artifacts` | list artifacts |
| `GET /api/artifacts/{artifact_id}` | raw bytes download (`Content-Type: application/octet-stream`) |
| `GET /api/events?limit=200` | event feed (agent connect/disconnect, task lifecycle, errors) |
| `POST /api/links` body `{"label":str,"agent_id":str}` | create stager link bound to an agent → `{"token","url"}` |
| `GET /api/links` | list stager links |
| `GET /api/events/stream` | SSE stream of events (console live feed) |
| `GET /api/modules` | capability registry (module list with params schemas) for the console task picker |

Stager delivery (simulated one-click, consented): `GET /dl/{token}` (no
auth; the token is the secret) serves the bootstrap identity JSON for the
agent the link is bound to:

```json
{"agent_id":"...","agent_key":"<b64 pub>","agent_priv":"<b64 priv>",
 "c2_url":"ws://host:port/c2","http_base":"http://host:port",
 "label":"...","protocol_version":1}
```

The operator shares the link; the recipient deliberately opens it and the
implant (Rudra Android agent, or the Python reference agent via
`agent/stager.py`) fetches the JSON to learn its identity and C2 endpoint.
The page itself auto-executes nothing.

## 6. Data store (SQLite, `data/rudra.db`)

```sql
agents(id TEXT PK, key_pub B64 UNIQUE, key_priv B64, label TEXT,
       platform TEXT, device_json TEXT, first_seen INT, last_seen INT,
       online INT DEFAULT 0, revoked INT DEFAULT 0, state_json TEXT)
tasks(id TEXT PK, agent_id TEXT, module TEXT, params_json TEXT, ttl_ms INT,
      priority INT, status TEXT, created_at INT, finished_at INT)
task_results(task_id TEXT PK, status TEXT, code TEXT, meta_json TEXT,
             artifact_id TEXT)
artifacts(id TEXT PK, task_id TEXT, agent_id TEXT, name TEXT,
          mime TEXT, size INT, sha256 TEXT, data BLOB, created_at INT)
events(id INTEGER PK AUTOINCREMENT, ts INT, kind TEXT, agent_id TEXT,
       message TEXT)
links(token TEXT PK, label TEXT, agent_id TEXT, created_at INT,
      used INT DEFAULT 0)
```

## 7. Conventions

- All timestamps epoch **milliseconds** (UTC).
- All base64 is standard alphabet with padding.
- All module `params` are JSON objects; unknown params are ignored by modules
  but logged.
- Module names are stable strings (`<domain>.<capability>`); the registry in
  `rudra/modules.py` is the single source of truth for names, schemas, risk
  levels, and supported platforms.
- Errors never drop the C2 connection; connection-level errors do.
