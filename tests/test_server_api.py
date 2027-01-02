"""Operator API tests against a live (in-memory-lifespan) Rudra Core app."""
from pathlib import Path

import httpx
import pytest

from server.config import Config
from server.main import create_app

H = {"X-Rudra-Key": "test-operator-key"}


@pytest.fixture
async def client(tmp_path: Path):
    cfg = Config(data_dir=tmp_path, operator_key="test-operator-key")
    app = create_app(cfg)
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport,
                                     base_url="http://test") as c:
            yield c


async def test_health(client):
    r = await client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["ok"] is True


async def test_auth_required(client):
    r = await client.get("/api/agents")
    assert r.status_code == 401


async def test_bad_key(client):
    r = await client.get("/api/agents", headers={"X-Rudra-Key": "wrong"})
    assert r.status_code == 401


async def test_modules_list(client):
    r = await client.get("/api/modules", headers=H)
    assert r.status_code == 200
    names = {m["name"] for m in r.json()}
    assert {"fs.list", "agent.selftest", "system.info"} <= names


async def test_provision_and_link(client):
    r = await client.post("/api/agents", headers=H,
                          json={"label": "api-test", "platform": "python"})
    assert r.status_code == 200
    body = r.json()
    assert set(body) == {"agent_id", "agent_key", "agent_priv"}
    agent_id = body["agent_id"]

    r = await client.get("/api/agents", headers=H)
    assert r.status_code == 200
    assert any(a["id"] == agent_id for a in r.json())

    r = await client.post("/api/links", headers=H,
                          json={"label": "l1", "agent_id": agent_id})
    assert r.status_code == 200
    link = r.json()
    assert link["token"]
    assert link["url"].endswith(f"/dl/{link['token']}")

    # stager bootstrap returns provisioning material
    r = await client.get(f"/dl/{link['token']}")
    assert r.status_code == 200
    boot = r.json()
    assert boot["agent_id"] == agent_id
    assert boot["agent_key"] == body["agent_key"]
    assert boot["agent_priv"] == body["agent_priv"]


async def test_dispatch_offline_agent_queued(client):
    r = await client.post("/api/agents", headers=H,
                          json={"label": "q", "platform": "python"})
    agent_id = r.json()["agent_id"]
    r = await client.post(f"/api/agents/{agent_id}/tasks", headers=H,
                          json={"module": "system.info"})
    assert r.status_code == 200
    task = r.json()
    assert task["status"] == "queued"
    task_id = task["task_id"]

    r = await client.get(f"/api/tasks/{task_id}", headers=H)
    assert r.status_code == 200
    row = r.json()
    assert row["id"] == task_id
    assert row["status"] == "queued"
    assert row["module"] == "system.info"


async def test_dispatch_unknown_module(client):
    r = await client.post("/api/agents", headers=H, json={"label": "u"})
    agent_id = r.json()["agent_id"]
    r = await client.post(f"/api/agents/{agent_id}/tasks", headers=H,
                          json={"module": "nope.nope"})
    assert r.status_code == 400


async def test_revoke(client):
    r = await client.post("/api/agents", headers=H, json={"label": "rvk"})
    agent_id = r.json()["agent_id"]
    r = await client.delete(f"/api/agents/{agent_id}", headers=H)
    assert r.status_code == 200
    r = await client.delete(f"/api/agents/{agent_id}", headers=H)
    assert r.status_code == 404


def test_events_stream_sse(tmp_path: Path):
    # SSE is an infinite stream: both httpx ASGITransport and starlette's
    # TestClient run the ASGI call inline and deadlock on it. Test against
    # a real uvicorn server instead (how the system actually runs).
    import socket
    import threading
    import time

    import uvicorn

    def free_port() -> int:
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()
        return port

    port = free_port()
    cfg = Config(data_dir=tmp_path, operator_key="test-operator-key")
    app = create_app(cfg)
    server = uvicorn.Server(
        uvicorn.Config(app, host="127.0.0.1", port=port,
                       log_level="warning"))
    t = threading.Thread(target=server.run, daemon=True)
    t.start()
    try:
        base = f"http://127.0.0.1:{port}"
        deadline = time.time() + 15
        while time.time() < deadline:
            try:
                if httpx.get(base + "/api/health", timeout=1).status_code == 200:
                    break
            except httpx.HTTPError:
                time.sleep(0.1)
        else:
            raise AssertionError("uvicorn test server did not start")

        with httpx.Client() as c:
            with c.stream("GET", base + "/api/events/stream",
                          params={"key": "test-operator-key"}) as r:
                assert r.status_code == 200
                assert r.headers["content-type"].startswith(
                    "text/event-stream")
                # the stream only emits events newer than its start time
                r2 = c.post(base + "/api/agents", headers=H,
                            json={"label": "sse"})
                assert r2.status_code == 200
                got = ""
                for line in r.iter_lines():
                    got += line + "\n"
                    if "agent.provision" in got:
                        break
        assert "agent.provision" in got
    finally:
        server.should_exit = True
        t.join(timeout=10)
