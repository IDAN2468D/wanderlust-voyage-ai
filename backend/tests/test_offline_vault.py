"""Offline tests for Agent #39 — Offline Survival Pack & PWA Trip Vault."""

import json
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
import httpx
import pytest

from app.api.offline_vault_routes import router as offline_vault_router
from app.mcp.travel_mcp_server import build_offline_survival_pack as mcp_build_pack
from app.tools.offline_vault_tools import (
    MAX_PACK_BYTES,
    build_offline_survival_pack,
    has_pii_leak,
    offline_vault_agent,
    verify_pack_checksum,
)

BACKEND_DIR = Path(__file__).resolve().parent.parent


def _test_client() -> TestClient:
    app = FastAPI()
    app.include_router(offline_vault_router, prefix="/api")
    return TestClient(app)


def test_tokyo_survival_pack_local_script_and_emergency():
    pack = build_offline_survival_pack({
        "destination": "Tokyo",
        "start_date": "2027-05-10",
        "end_date": "2027-05-16",
        "duration_days": 6,
        "hotel_name": "Park Hyatt Tokyo",
        "hotel_address": "3-7-1-2 Nishi Shinjuku, Tokyo",
        "hotel_confirmation_code": "HTL-9876",
        "flight_number": "LY-091",
        "flight_confirmation_code": "FLT-1234",
    })
    assert pack.schema_version == "1.0"
    assert pack.country_code == "JP"
    assert pack.local_currency == "JPY"
    assert pack.fallback_used is True
    assert pack.date_range_formatted == "10/05/2027 – 16/05/2027"
    assert pack.emergency_contacts.police == "110"
    assert pack.emergency_contacts.ambulance == "119"
    assert "טוקיו" in pack.emergency_contacts.israeli_embassy_name
    hotel_card = next(c for c in pack.taxi_cards if c.card_type == "hotel")
    assert hotel_card.language_code == "ja"
    assert "このホテルまでお願いします" in hotel_card.local_instruction
    assert verify_pack_checksum(pack.model_dump()) is True


@pytest.mark.parametrize(
    ("destination", "expected_lang"),
    [
        ("Bangkok", "th"),
        ("Athens", "el"),
        ("Rome", "it"),
        ("Paris", "fr"),
        ("Barcelona", "es"),
        ("Dubai", "ar"),
        ("London", "en"),
    ],
)
def test_multi_script_taxi_cards(destination: str, expected_lang: str):
    pack = build_offline_survival_pack({"destination": destination, "hotel_name": "Central Hotel"})
    hotel_card = next(c for c in pack.taxi_cards if c.card_type == "hotel")
    assert hotel_card.language_code == expected_lang
    assert len(hotel_card.local_instruction) > 5
    assert verify_pack_checksum(pack.model_dump()) is True


def test_checksum_detects_tampering():
    dumped = build_offline_survival_pack({"destination": "Paris"}).model_dump()
    assert verify_pack_checksum(dumped) is True
    tampered = dict(dumped)
    tampered["destination"] = "London"
    assert verify_pack_checksum(tampered) is False


def test_currency_cheat_sheet_and_date_normalization():
    pack = build_offline_survival_pack({"destination": "Rome", "start_date": "2027-08-03"})
    assert pack.date_range_formatted.startswith("03/08/2027")
    assert len(pack.currency_cheat_sheet) >= 4
    first = pack.currency_cheat_sheet[0]
    assert first.local_currency == "EUR"
    assert first.ils_value > 0 and first.usd_value > 0 and first.eur_value > 0


def test_payload_size_under_256kb_and_custom_stops():
    days = [
        {
            "day_number": i,
            "date_formatted": f"2027-06-{min(i, 28):02d}",
            "title": f"Day {i} " + ("א" * 40),
            "highlights": ["סיור מרכז העיר " * 4 for _ in range(5)],
        }
        for i in range(1, 40)
    ]
    pack = build_offline_survival_pack({
        "destination": "Athens",
        "day_summaries": days,
        "custom_taxi_stops": [
            {"title_he": "אקרופוליס", "name": "Acropolis", "address": "Athens 105 58"}
        ],
    })
    serialized = json.dumps(pack.model_dump(), ensure_ascii=False).encode("utf-8")
    assert len(serialized) <= MAX_PACK_BYTES
    assert pack.payload_bytes <= MAX_PACK_BYTES
    assert any(c.card_type == "custom" for c in pack.taxi_cards)
    assert verify_pack_checksum(pack.model_dump()) is True


def test_pii_scrubbing_excludes_cards_passports_and_tokens():
    pack = build_offline_survival_pack({
        "destination": "London",
        "hotel_name": "Grand Hotel Bearer eyJhbGciOiJIUzI1NiJ9.abcdefghi.123456",
        "hotel_address": "123 Main St passport: AB1234567 4532 0151 1283 0366",
        "passport_number": "IL9999999",
        "credit_card": "4111-1111-1111-1111",
    })
    raw = json.dumps(pack.model_dump(), ensure_ascii=False)
    assert has_pii_leak(raw) is False
    assert "4532 0151 1283 0366" not in raw
    assert "4111-1111-1111-1111" not in raw
    assert "AB1234567" not in raw
    assert "IL9999999" not in raw
    assert "eyJhbGciOiJIUzI1NiJ9" not in raw


def test_live_fx_timeout_falls_back_deterministically(monkeypatch):
    monkeypatch.setenv("OFFLINE_VAULT_LIVE_FX", "1")

    class _TimeoutClient:
        def __init__(self, *args, **kwargs):
            assert kwargs.get("timeout") == 5.0

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def get(self, url):
            raise httpx.TimeoutException("timeout")

    monkeypatch.setattr(httpx, "Client", _TimeoutClient)
    pack = build_offline_survival_pack({"destination": "Tokyo"})
    assert pack.fallback_used is True
    assert pack.fx_rate_per_usd == 152.0


def test_api_endpoints_json_html_and_verify():
    client = _test_client()
    res = client.post(
        "/api/v1/trips/offline-pack",
        json={"destination": "Tokyo", "hotel_name": "<script>alert(1)</script> Hyatt"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["schema_version"] == "1.0"
    assert len(data["sha256_checksum"]) == 64

    html_res = client.post(
        "/api/v1/trips/offline-pack?output=html",
        json={"destination": "Tokyo", "hotel_name": "<script>alert(1)</script> Hyatt"},
    )
    assert html_res.status_code == 200
    assert "text/html" in html_res.headers["content-type"]
    assert "<script>alert(1)</script>" not in html_res.text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html_res.text

    verify_ok = client.post("/api/v1/trips/offline-pack/verify", json=data)
    assert verify_ok.status_code == 200
    assert verify_ok.json()["valid"] is True

    bad = dict(data, destination="Scam")
    verify_bad = client.post("/api/v1/trips/offline-pack/verify", json=bad)
    assert verify_bad.json()["valid"] is False
    assert verify_bad.json()["checksum_match"] is False


def test_mcp_tool_and_orchestrator_hook():
    raw = mcp_build_pack(destination="Tokyo", hotel_confirmation_code="MCP-77")
    parsed = json.loads(raw)
    assert parsed["schema_version"] == "1.0"
    assert verify_pack_checksum(parsed) is True

    agent_pack = offline_vault_agent("Dubai", start_date="2027-09-01")
    assert agent_pack["country_code"] == "AE"

    orch_src = (BACKEND_DIR / "app" / "agents" / "orchestrator.py").read_text(encoding="utf-8")
    assert "[STAGE: OFFLINE_VAULT]" in orch_src
    assert "def offline_vault_agent(" in orch_src
