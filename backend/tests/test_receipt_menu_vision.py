"""Unit and API tests for Agent #36 — Multimodal Receipt & Menu Vision Scanner."""
import base64
import json
import sys
import types
from types import SimpleNamespace

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.api.vision_scan_routes import router as vision_router
from app.tools.receipt_menu_vision_tools import (
    MAX_IMAGE_BYTES,
    detect_image_mime,
    validate_image_payload,
)

_TINY_JPEG = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00\xff\xd9"
_TINY_PNG = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
_TINY_WEBP = b"RIFF\x18\x00\x00\x00WEBPVP8 \x0c\x00\x00\x00\x00\x00\x00\x00"


def _make_client() -> TestClient:
    app = FastAPI()
    app.include_router(vision_router, prefix="/api")
    return TestClient(app)


def test_magic_byte_mime_detection_and_validation():
    assert detect_image_mime(_TINY_JPEG) == "image/jpeg"
    assert detect_image_mime(_TINY_PNG) == "image/png"
    assert detect_image_mime(_TINY_WEBP) == "image/webp"
    assert detect_image_mime(b"plain text") is None

    ok, _, mime = validate_image_payload(_TINY_JPEG, "image/jpeg")
    assert ok is True and mime == "image/jpeg"

    bad_ok, bad_msg, _ = validate_image_payload(_TINY_PNG, "image/jpeg")
    assert bad_ok is False and "MIME" in bad_msg


def test_menu_mode_fallback_kosher_allergens_and_currency(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    client = _make_client()
    resp = client.post(
        "/api/v1/vision/scan-menu-receipt",
        files={"file": ("ramen.jpg", _TINY_JPEG, "image/jpeg")},
        data={"mode": "menu", "target_currency": "ILS", "language": "he"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["mode"] == "menu"
    assert body["fallback_used"] is True
    assert body["stage"] == "[STAGE: RECEIPT_MENU_VISION]"
    assert "כשרות" in body["disclaimer"]
    assert body["original_currency"] == "JPY"
    flags = {d["kosher_flag"] for d in body["dishes"]}
    assert "non_kosher_ingredient" in flags
    allergens = {a for d in body["dishes"] for a in d["allergens"]}
    assert "pork" in allergens and "shellfish" in allergens
    assert body["dishes"][0]["converted_prices"]["ils"] > 0
    assert body["dishes"][0]["converted_prices"]["usd"] > 0
    assert body["dishes"][0]["converted_prices"]["eur"] > 0


def test_receipt_mode_json_base64_and_ddmmyyyy_date(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    client = _make_client()
    resp = client.post(
        "/api/v1/vision/scan-menu-receipt",
        json={
            "image_base64": base64.b64encode(_TINY_PNG).decode("ascii"),
            "mime_type": "image/png",
            "mode": "receipt",
            "target_currency": "ILS",
            "language": "he",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["mode"] == "receipt"
    assert body["fallback_used"] is True
    assert body["merchant_name"]
    assert body["receipt_date"] == "15/10/2026"
    assert len(body["items"]) >= 3
    assert body["total"] > body["subtotal"]
    assert body["converted_total"]["ils"] > 0
    assert body["converted_total"]["eur"] > 0


def test_receipt_mode_pushes_expense_to_group_room_and_handles_missing(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    captured = {}

    db_mod = types.ModuleType("app.db.database")
    db_mod.get_db = lambda: iter([object()])
    grs_mod = types.ModuleType("app.services.group_room_service")

    def _get_active_room(db, token):
        if token == "ROOM-OK":
            return SimpleNamespace(token=token, session_id="sess-1")
        raise HTTPException(status_code=404, detail="חדר הטיול לא נמצא")

    def _append_event(db, room, ev_type, actor, summary, payload=None):
        captured.update(room=room.token, ev_type=ev_type, actor=actor, summary=summary, payload=payload)
        return SimpleNamespace(event_id="evt_test_123")

    grs_mod.get_active_room = _get_active_room
    grs_mod._append_event = _append_event
    monkeypatch.setitem(sys.modules, "app.db.database", db_mod)
    monkeypatch.setitem(sys.modules, "app.services.group_room_service", grs_mod)
    if "app.db" in sys.modules:
        monkeypatch.setattr(sys.modules["app.db"], "database", db_mod, raising=False)
    if "app.services" in sys.modules:
        monkeypatch.setattr(sys.modules["app.services"], "group_room_service", grs_mod, raising=False)

    client = _make_client()
    ok = client.post(
        "/api/v1/vision/scan-menu-receipt",
        files={"file": ("bill.png", _TINY_PNG, "image/png")},
        data={"mode": "receipt", "room_code": "ROOM-OK", "paid_by": "דנה", "target_currency": "ILS"},
    )
    assert ok.status_code == 200
    sync = ok.json()["group_room_sync"]
    assert sync["synced"] is True and sync["event_id"] == "evt_test_123"
    assert captured["room"] == "ROOM-OK" and captured["ev_type"] == "receipt_expense"
    assert captured["actor"] == "דנה" and captured["payload"]["amount_ils"] > 0

    missing = client.post(
        "/api/v1/vision/scan-menu-receipt",
        files={"file": ("bill.png", _TINY_PNG, "image/png")},
        data={"mode": "receipt", "room_code": "NO-SUCH-ROOM", "paid_by": "דנה"},
    )
    assert missing.status_code == 200
    assert missing.json()["group_room_sync"]["synced"] is False
    assert missing.json()["group_room_sync"]["status"] == "room_unavailable"


def test_sse_streaming_emits_stage_and_result(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    client = _make_client()
    with client.stream(
        "POST",
        "/api/v1/vision/scan-menu-receipt",
        files={"file": ("menu.webp", _TINY_WEBP, "image/webp")},
        data={"mode": "menu", "stream": "true"},
        headers={"Accept": "text/event-stream"},
    ) as resp:
        assert resp.status_code == 200
        assert "text/event-stream" in resp.headers["content-type"]
        events = [json.loads(line[6:]) for line in resp.iter_lines() if line.startswith("data: ")]
    assert events[0]["stage"] == "[STAGE: RECEIPT_MENU_VISION]"
    assert events[1]["event"] == "result" and events[1]["data"]["mode"] == "menu"
    assert events[2]["event"] == "done"


def test_oversized_invalid_mime_and_bad_base64_rejected():
    client = _make_client()
    oversized = _TINY_JPEG + (b"\x00" * (MAX_IMAGE_BYTES + 10))
    r_big = client.post(
        "/api/v1/vision/scan-menu-receipt",
        files={"file": ("huge.jpg", oversized, "image/jpeg")},
        data={"mode": "menu"},
    )
    assert r_big.status_code == 400 and "8 MB" in r_big.json()["detail"]

    r_txt = client.post(
        "/api/v1/vision/scan-menu-receipt",
        files={"file": ("note.txt", b"hello world", "text/plain")},
        data={"mode": "menu"},
    )
    assert r_txt.status_code == 400

    r_spoof = client.post(
        "/api/v1/vision/scan-menu-receipt",
        files={"file": ("fake.jpg", b"not really jpeg", "image/jpeg")},
        data={"mode": "receipt"},
    )
    assert r_spoof.status_code == 400

    r_b64 = client.post(
        "/api/v1/vision/scan-menu-receipt",
        json={"image_base64": "!!!not-base64!!!", "mode": "menu"},
    )
    assert r_b64.status_code == 400
