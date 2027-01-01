"""Offline unit, API, security, MCP, and Telegram tests for Agent #49 (street-transit-vision-lens)."""
from __future__ import annotations

import ast
import asyncio
import base64
import importlib.util
import json
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.street_lens_routes import router as street_lens_router
from app.api.street_lens_schemas import MAX_LENS_IMAGE_BYTES
from app.mcp.travel_mcp_server import analyze_street_transit_product_photo
from app.tools.street_vision_lens_tools import (
    analyze_street_lens_image, detect_lens_mime, infer_category_hint,
    redact_ocr_pii, validate_lens_image,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
_JPEG = b"\xff\xd8\xff\xe0\x00\x10JFIF" + b"\x00" * 32
_PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
_WEBP = b"RIFF\x24\x00\x00\x00WEBP" + b"\x00" * 32


def _load_lens_handler():
    path = REPO_ROOT / "backend" / "app" / "bot" / "handlers" / "street_lens_handler.py"
    spec = importlib.util.spec_from_file_location("_street_lens_handler_mod", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _StubClient:
    def __init__(self) -> None:
        self.sent: list[tuple[str, str]] = []

    async def send_message(self, chat_id: str, text: str, reply_markup=None):
        self.sent.append((str(chat_id), text))
        return {"ok": True}


def _make_client() -> TestClient:
    app = FastAPI()
    app.include_router(street_lens_router, prefix="/api")
    return TestClient(app)


def test_magic_byte_detection_and_mime_mismatch():
    assert detect_lens_mime(_JPEG) == "image/jpeg"
    assert detect_lens_mime(_PNG) == "image/png"
    assert detect_lens_mime(_WEBP) == "image/webp"
    assert detect_lens_mime(b"MZ\x90\x00fakeexe") is None
    ok, code, _msg, mime = validate_lens_image(_PNG, "image/png")
    assert ok and code == 200 and mime == "image/png"
    bad_ok, bad_code, _, _ = validate_lens_image(_PNG, "image/jpeg")
    assert not bad_ok and bad_code == 400


def test_rejects_oversize_and_non_image_payloads():
    huge = _JPEG + b"\x00" * MAX_LENS_IMAGE_BYTES
    ok, code, msg, _ = validate_lens_image(huge, "image/jpeg")
    assert not ok and code == 413 and "5MB" in msg
    empty_ok, empty_code, _, _ = validate_lens_image(b"", "image/jpeg")
    assert not empty_ok and empty_code == 400
    exe_ok, exe_code, _, _ = validate_lens_image(b"MZ\x90\x00notanimage", "image/jpeg")
    assert not exe_ok and exe_code == 400


def test_pii_redaction_strips_card_and_plate_sequences():
    raw = "Card 4580 1234 5678 9012 Plate 123-45-678"
    cleaned = redact_ocr_pii(raw)
    assert "4580" not in cleaned and "123-45-678" not in cleaned and "[REDACTED]" in cleaned


@pytest.mark.parametrize("hint,cat,verdict", [
    ("transit_kiosk", "transit_kiosk", "SAFE_CLEAR"),
    ("parking_ztl_sign", "parking_ztl_sign", "RISK_WARNING"),
    ("supermarket_product", "supermarket_product", "CAUTION"),
    ("pharmacy_label", "pharmacy_label", "CAUTION"),
])
def test_all_four_categories_offline_fallback(hint: str, cat: str, verdict: str):
    res = analyze_street_lens_image(_JPEG, declared_mime="image/jpeg", category_hint=hint, force_offline=True)
    assert res.category == cat and res.verdict == verdict
    assert res.fallback_used is True and res.stored_to_disk is False and res.pii_redacted is True
    assert len(res.step_by_step_he) >= 2 and res.date_formatted
    if cat == "pharmacy_label":
        assert res.disclaimer_he and "ייעוץ רפואי" in res.disclaimer_he
    if cat == "parking_ztl_sign":
        assert res.estimated_fine_or_price_ils and res.estimated_fine_or_price_ils > 0


def test_infer_hebrew_and_english_hints():
    assert infer_category_hint("תמרור חניה ברומא") == "parking_ztl_sign"
    assert infer_category_hint("Suica metro kiosk") == "transit_kiosk"
    assert infer_category_hint("תרופה בבית מרקחת") == "pharmacy_label"
    assert infer_category_hint("כשר בסופר") == "supermarket_product"


def test_fastapi_multipart_and_error_codes():
    client = _make_client()
    r = client.post(
        "/api/v1/vision/street-lens",
        files={"file": ("ztl.jpg", _JPEG, "image/jpeg")},
        data={"category_hint": "parking_ztl_sign"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["category"] == "parking_ztl_sign" and body["verdict"] == "RISK_WARNING" and body["fallback_used"] is True

    exe = client.post("/api/v1/vision/street-lens", files={"file": ("bad.exe", b"MZ\x90\x00bad", "image/jpeg")})
    assert exe.status_code == 400

    big = client.post("/api/v1/vision/street-lens", files={"file": ("big.jpg", _JPEG + b"\x00" * MAX_LENS_IMAGE_BYTES, "image/jpeg")})
    assert big.status_code == 413


def test_fastapi_json_base64_and_sse_stream():
    client = _make_client()
    b64 = base64.b64encode(_PNG).decode("ascii")
    r = client.post("/api/v1/vision/street-lens", json={"image_base64": b64, "mime_type": "image/png", "category_hint": "pharmacy_label", "stream": True})
    assert r.status_code == 200 and "STREET_VISION_LENS" in r.text and "ייעוץ רפואי" in r.text


def test_mcp_tool_registered_and_valid_json():
    b64 = base64.b64encode(_WEBP).decode("ascii")
    data = json.loads(analyze_street_transit_product_photo(image_base64=b64, category_hint="parking_ztl_sign", mime_type="image/webp"))
    assert data["category"] == "parking_ztl_sign" and data["verdict"] == "RISK_WARNING" and data["fallback_used"] is True


def test_telegram_lens_handler_and_wiring():
    handler = _load_lens_handler()
    stub = _StubClient()
    assert handler.is_lens_caption("/lens parking") is True
    assert handler.is_lens_caption("/menu pasta") is False
    cmd_res = asyncio.run(handler.handle_lens_command(stub, "7", "pharmacy"))
    assert cmd_res["status"] == "awaiting_photo" and cmd_res["category_hint"] == "pharmacy_label"
    photo_res = asyncio.run(handler.handle_lens_photo(stub, "7", _JPEG, caption="/lens pharmacy"))
    assert photo_res["status"] == "ok" and photo_res["category"] == "pharmacy_label"
    assert "ייעוץ רפואי" in stub.sent[-1][1]
    bad_res = asyncio.run(handler.handle_lens_photo(stub, "7", b"MZbad", caption="/lens"))
    assert bad_res["status"] == "error"

    media_src = (REPO_ROOT / "backend" / "app" / "bot" / "media_handler.py").read_text(encoding="utf-8")
    tg_src = (REPO_ROOT / "backend" / "app" / "bot" / "telegram_service.py").read_text(encoding="utf-8")
    orch_src = (REPO_ROOT / "backend" / "app" / "agents" / "orchestrator.py").read_text(encoding="utf-8")
    assert "is_lens_caption" in media_src and 'cmd == "/lens"' in tg_src
    assert "[STAGE: STREET_VISION_LENS]" in orch_src and "def street_vision_lens_agent(" in orch_src
    tree = ast.parse((REPO_ROOT / "backend" / "app" / "mcp" / "travel_mcp_server.py").read_text(encoding="utf-8"))
    assert "analyze_street_transit_product_photo" in [n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
