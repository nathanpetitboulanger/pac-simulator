import asyncio
import time
from pathlib import Path

import pytest
from aiosmtpd.controller import Controller
from fastapi.testclient import TestClient


class _Sink:
    def __init__(self) -> None:
        self.messages: list[tuple[str, str, bytes]] = []

    async def handle_DATA(self, server, session, envelope):  # noqa: N802
        self.messages.append((envelope.mail_from, envelope.rcpt_tos[0], envelope.content))
        return "250 OK"


def _free_port() -> int:
    import socket as _socket

    with _socket.socket(_socket.AF_INET, _socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def smtp_server():
    sink = _Sink()
    controller = Controller(sink, hostname="127.0.0.1", port=_free_port())
    controller.start()
    try:
        yield controller, sink
    finally:
        controller.stop()


@pytest.fixture
def client(tmp_path: Path, monkeypatch):
    # Isolate DB per test.
    monkeypatch.setenv("PAC_SIM_DB_PATH", str(tmp_path / "test.db"))
    # Reload modules so they pick up the env-driven settings.
    import importlib

    import pac_simulator.config
    import pac_simulator.db
    import pac_simulator.api.routes
    import pac_simulator.api.jobs
    import pac_simulator.main as main_mod

    for m in (
        pac_simulator.config,
        pac_simulator.db,
        pac_simulator.api.jobs,
        pac_simulator.api.routes,
        main_mod,
    ):
        importlib.reload(m)
    with TestClient(main_mod.app) as c:
        yield c


def test_templates_endpoint(client):
    r = client.get("/api/templates")
    assert r.status_code == 200
    body = r.json()
    assert len(body["pac"]) >= 5
    assert len(body["noise"]) >= 5


def test_preview(client):
    r = client.post("/api/preview", json={"category": "pac"})
    assert r.status_code == 200
    d = r.json()
    assert d["subject"] and d["body"]
    assert d["category"] == "pac"


def test_simulate_end_to_end(client, smtp_server):
    controller, sink = smtp_server
    payload = {
        "smtp": {
            "host": controller.hostname,
            "port": controller.port,
            "username": "",
            "password": "",
            "use_tls": False,
            "use_starttls": False,
        },
        "from_email": "sim@example.com",
        "target_email": "classifier@example.com",
        "count_min": 4,
        "count_max": 4,
        "pac_ratio": 0.5,
    }
    r = client.post("/api/simulate", json=payload)
    assert r.status_code == 200, r.text
    job_id = r.json()["job_id"]
    assert r.json()["count"] == 4

    # Poll until done (or timeout).
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        d = client.get(f"/api/jobs/{job_id}").json()
        if d["status"] in ("done", "error"):
            break
        time.sleep(0.1)

    assert d["status"] == "done", d
    assert d["sent_count"] == 4, d
    assert d["failed_count"] == 0
    assert len(d["emails"]) == 4
    assert len(sink.messages) == 4
    cats = sorted(e["category"] for e in d["emails"])
    assert all(c in ("pac", "noise") for c in cats)
