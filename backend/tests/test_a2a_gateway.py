"""Unit and API tests for Agent #35 — A2A Protocol Gateway & Federation."""
import json
import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.a2a_routes import router as a2a_router, well_known_router
from app.api.a2a_schemas import A2AMessage, A2APart, AgentCard
from app.core.security import create_access_token
from app.services.a2a_task_store import a2a_task_store
from app.tools.a2a_gateway_tools import delegate_a2a_task, discover_remote_agent_card, validate_a2a_target_url


def _make_client() -> TestClient:
    app = FastAPI()
    app.include_router(well_known_router)
    app.include_router(a2a_router, prefix="/api")
    return TestClient(app)


def _sample_payload(task_id: str | None = None) -> dict:
    body = {
        "destination": "Tokyo",
        "start_date": "10/10/2026",
        "end_date": "15/10/2026",
        "currency": "ILS",
        "message": {"role": "user", "parts": [{"type": "text", "text": "Plan a 5-day Tokyo itinerary."}]},
    }
    if task_id:
        body["id"] = task_id
    return body


@pytest.fixture(autouse=True)
def _reset_store(monkeypatch):
    a2a_task_store.clear()
    monkeypatch.setenv("A2A_API_KEY", "test-secret-a2a-key")
    monkeypatch.delenv("A2A_MOCK_MODE", raising=False)
    monkeypatch.delenv("A2A_ALLOWED_HOSTS", raising=False)
    yield
    a2a_task_store.clear()


def test_agent_card_discovery_public_and_valid():
    client = _make_client()
    resp = client.get("/.well-known/agent.json")
    assert resp.status_code == 200
    card = AgentCard.model_validate(resp.json())
    assert card.capabilities.streaming is True
    assert card.capabilities.pushNotifications is False
    assert card.authentication.credentials is None
    assert "bearer" in card.authentication.schemes
    skill_ids = {s.id for s in card.skills}
    assert {"trip_planning", "visa_compliance", "flight_search", "reservation_import"}.issubset(skill_ids)


def test_send_task_auth_and_lifecycle():
    client = _make_client()
    assert client.post("/api/v1/a2a/tasks/send", json=_sample_payload()).status_code == 401
    assert client.post(
        "/api/v1/a2a/tasks/send",
        json=_sample_payload(),
        headers={"Authorization": "Bearer wrong-key"},
    ).status_code == 401

    headers = {"Authorization": "Bearer test-secret-a2a-key", "X-A2A-Tenant": "crew-alpha"}
    resp = client.post("/api/v1/a2a/tasks/send", json=_sample_payload("task-alpha-1"), headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["id"] == "task-alpha-1"
    assert data["status"]["state"] == "completed"
    budget = data["artifacts"][0]["parts"][1]["data"]["budget_summary"]
    assert {"ILS", "USD", "EUR"}.issubset(budget.keys())

    get_resp = client.get("/api/v1/a2a/tasks/task-alpha-1", headers=headers)
    assert get_resp.status_code == 200
    assert get_resp.json()["status"]["state"] == "completed"


def test_send_subscribe_sse_streams_stages_and_currencies():
    client = _make_client()
    headers = {"Authorization": "Bearer test-secret-a2a-key", "X-A2A-Tenant": "crew-sse"}
    with client.stream("POST", "/api/v1/a2a/tasks/sendSubscribe", json=_sample_payload("task-sse-1"), headers=headers) as resp:
        assert resp.status_code == 200
        assert "text/event-stream" in resp.headers["content-type"]
        events = [
            json.loads(line[len("data: "):])
            for line in resp.iter_lines()
            if line.startswith("data: ")
        ]
    assert events[0]["state"] == "submitted"
    assert any(ev.get("stage") == "[STAGE: A2A_FEDERATION]" for ev in events)
    assert any(ev.get("state") == "working" for ev in events)
    artifact_events = [ev for ev in events if "artifact" in ev]
    assert len(artifact_events) == 1
    budget = artifact_events[0]["artifact"]["parts"][1]["data"]["budget_summary"]
    assert budget["ILS"] > 0 and budget["USD"] > 0 and budget["EUR"] > 0
    assert events[-1]["state"] == "completed"


def test_tenant_isolation_cancel_and_404():
    client = _make_client()
    msg = A2AMessage(role="user", parts=[A2APart(type="text", text="Pending task")])
    a2a_task_store.create_task(tenant_id="tenant-a", message=msg, task_id="task-owned-a")

    headers_a = {"Authorization": "Bearer test-secret-a2a-key", "X-A2A-Tenant": "tenant-a"}
    headers_b = {"Authorization": "Bearer test-secret-a2a-key", "X-A2A-Tenant": "tenant-b"}

    assert client.get("/api/v1/a2a/tasks/task-owned-a", headers=headers_b).status_code == 403
    assert client.post("/api/v1/a2a/tasks/task-owned-a/cancel", headers=headers_b).status_code == 403
    assert client.get("/api/v1/a2a/tasks/does-not-exist", headers=headers_a).status_code == 404

    canceled = client.post("/api/v1/a2a/tasks/task-owned-a/cancel", headers=headers_a)
    assert canceled.status_code == 200
    assert canceled.json()["status"]["state"] == "canceled"


def test_jwt_auth_and_invalid_date_rejected():
    client = _make_client()
    jwt_token = create_access_token({"sub": "alice@example.com", "user_id": "usr_alice"})
    headers = {"Authorization": f"Bearer {jwt_token}"}
    ok = client.post("/api/v1/a2a/tasks/send", json=_sample_payload("task-jwt-1"), headers=headers)
    assert ok.status_code == 200

    bad = _sample_payload()
    bad["start_date"] = "2026-10-10"
    assert client.post("/api/v1/a2a/tasks/send", json=bad, headers=headers).status_code == 422


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1:8000",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.5/agent",
        "http://192.168.1.10/agent",
        "http://[::1]:8000",
        "https://localhost/agent",
        "https://evil.example.com",
    ],
)
def test_ssrf_and_untrusted_hosts_blocked(url, monkeypatch):
    monkeypatch.setenv("A2A_ALLOWED_HOSTS", "partner.example.com")
    ok, _ = validate_a2a_target_url(url)
    assert ok is False
    res = delegate_a2a_task(url, "test delegation")
    assert res["status"] == "blocked_untrusted_host"
    assert res["source"] == "security_guard"


def test_deterministic_fallback_mock_mode_and_network_error(monkeypatch):
    monkeypatch.setenv("A2A_ALLOWED_HOSTS", "partner.example.com")
    monkeypatch.setenv("A2A_MOCK_MODE", "true")

    disc_mock = discover_remote_agent_card("https://partner.example.com")
    assert disc_mock["source"] == "deterministic_fallback"
    del_mock = delegate_a2a_task("https://partner.example.com", "Check hotel rates")
    assert del_mock["status"] == "completed"
    assert del_mock["source"] == "deterministic_fallback"

    monkeypatch.delenv("A2A_MOCK_MODE", raising=False)

    def _boom(*args, **kwargs):
        raise httpx.ConnectError("offline")

    monkeypatch.setattr(httpx, "get", _boom)
    monkeypatch.setattr(httpx, "post", _boom)

    assert discover_remote_agent_card("https://partner.example.com")["source"] == "deterministic_fallback"
    offline_res = delegate_a2a_task("https://partner.example.com", "Sync calendar")
    assert offline_res["status"] == "completed"
    assert offline_res["source"] == "deterministic_fallback"
