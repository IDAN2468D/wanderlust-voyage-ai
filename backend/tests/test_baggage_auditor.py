"""Deterministic offline test suite for Agent #54 — Airline Baggage Vision Auditor."""
from __future__ import annotations

import asyncio
import importlib
import importlib.util
import json
import pathlib
import sys
from typing import Any

import pytest
from pydantic import ValidationError

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.api.baggage_auditor_schemas import (  # noqa: E402
    MAX_BAGGAGE_IMAGE_BYTES,
    BaggageAuditRequest,
)
from app.tools.airline_baggage_data import (  # noqa: E402
    TLV_AIRLINE_POLICIES,
    list_supported_airlines,
    normalize_airline,
)
from app.tools.baggage_auditor_tools import (  # noqa: E402
    DISCLAIMER_HE,
    audit_baggage,
    validate_baggage_image,
)

HAS_SQLALCHEMY = importlib.util.find_spec("sqlalchemy") is not None


def _load_baggage_handler():
    if HAS_SQLALCHEMY:
        return importlib.import_module("app.bot.handlers.baggage_handler")
    path = BACKEND_DIR / "app" / "bot" / "handlers" / "baggage_handler.py"
    spec = importlib.util.spec_from_file_location("_baggage_handler_offline", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


baggage_handler = _load_baggage_handler()

JPEG_BYTES = b"\xff\xd8\xff\xe0" + b"0" * 32
PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"0" * 32
WEBP_BYTES = b"RIFF\x24\x00\x00\x00WEBPVP8 "


class _FakeTelegramClient:
    def __init__(self) -> None:
        self.messages: list[dict[str, Any]] = []

    async def send_message(self, chat_id: Any, text: str, reply_markup: Any = None, **_: Any) -> dict[str, Any]:
        rec = {"chat_id": str(chat_id), "text": text, "reply_markup": reply_markup}
        self.messages.append(rec)
        return {"ok": True, **rec}


def test_15_tlv_airlines_and_normalization():
    airlines = list_supported_airlines()
    assert len(airlines) == 15
    assert len(TLV_AIRLINE_POLICIES) == 15
    for expected in ("Wizz Air", "Ryanair", "easyJet", "El Al", "Arkia", "Israir"):
        assert expected in airlines
    assert normalize_airline("וויזאייר")[0] == "Wizz Air"
    assert normalize_airline("LY")[0] == "El Al"
    assert normalize_airline("FR")[0] == "Ryanair"
    name, _pol, fallback = normalize_airline("UnknownJet999")
    assert name == "Standard Carrier" and fallback is True


def test_wizz_air_basic_trolley_gate_fine_risk():
    req = BaggageAuditRequest(
        airline="Wizz Air",
        fare_tier="basic_personal",
        length_cm=55,
        width_cm=40,
        depth_cm=20,
        weight_kg=9.5,
    )
    res = audit_baggage(req, force_offline=True)
    assert res.airline_normalized == "Wizz Air"
    assert res.allowed_dims_cm == "40x30x20"
    assert res.allowed_weight_kg == 10.0
    assert res.verdict == "GATE_FINE_RISK"
    assert res.overflow_cm == [15.0, 10.0, 0.0]
    assert res.overweight_kg == 0.0
    assert res.potential_savings_ils == pytest.approx(
        res.gate_penalty_cost_ils - res.online_upgrade_cost_ils
    )
    assert res.potential_savings_ils > 0
    assert any("Priority" in tip for tip in res.packing_tips_he)
    assert res.disclaimer_he == DISCLAIMER_HE
    assert res.stored_to_disk is False


def test_ryanair_rotated_dimensions_pass():
    req = BaggageAuditRequest(
        airline="Ryanair",
        fare_tier="basic_personal",
        length_cm=20,
        width_cm=40,
        depth_cm=25,
        weight_kg=8.0,
    )
    res = audit_baggage(req, force_offline=True)
    assert res.airline_normalized == "Ryanair"
    assert res.allowed_dims_cm == "40x25x20"
    assert res.verdict == "PASS"
    assert res.overflow_cm == [0.0, 0.0, 0.0]
    assert res.potential_savings_ils == 0.0
    assert res.gate_penalty_cost_ils == 0.0


def test_el_al_and_borderline_boundaries():
    ok_req = BaggageAuditRequest(airline="אל על", length_cm=56, width_cm=45, depth_cm=25, weight_kg=8.0)
    assert audit_baggage(ok_req, force_offline=True).verdict == "PASS"

    border_req = BaggageAuditRequest(airline="El Al", length_cm=58, width_cm=45, depth_cm=25, weight_kg=8.5)
    border_res = audit_baggage(border_req, force_offline=True)
    assert border_res.verdict == "BORDERLINE"
    assert border_res.overflow_cm[0] == 2.0
    assert border_res.overweight_kg == 0.5

    over_dim = BaggageAuditRequest(airline="El Al", length_cm=58.1, width_cm=45, depth_cm=25, weight_kg=8.0)
    assert audit_baggage(over_dim, force_offline=True).verdict == "GATE_FINE_RISK"

    over_wt = BaggageAuditRequest(airline="El Al", length_cm=56, width_cm=45, depth_cm=25, weight_kg=8.6)
    assert audit_baggage(over_wt, force_offline=True).verdict == "GATE_FINE_RISK"


def test_schema_extra_forbid_and_ddmmyyyy_validation():
    with pytest.raises(ValidationError):
        BaggageAuditRequest(
            airline="Wizz Air", length_cm=40, width_cm=30, depth_cm=20, weight_kg=8, unexpected="boom"  # type: ignore[call-arg]
        )
    valid = BaggageAuditRequest(
        airline="easyJet", length_cm=45, width_cm=36, depth_cm=20, weight_kg=10, flight_date="15/08/2027"
    )
    assert valid.flight_date == "15/08/2027"
    with pytest.raises(ValidationError):
        BaggageAuditRequest(
            airline="easyJet", length_cm=45, width_cm=36, depth_cm=20, weight_kg=10, flight_date="2027-08-15"
        )
    with pytest.raises(ValidationError):
        BaggageAuditRequest(
            airline="easyJet", length_cm=45, width_cm=36, depth_cm=20, weight_kg=10, flight_date="32/01/2027"
        )


def test_ram_only_photo_validation_and_classification():
    assert validate_baggage_image(JPEG_BYTES, "image/jpeg")[0] is True
    assert validate_baggage_image(PNG_BYTES, "image/png")[0] is True
    assert validate_baggage_image(WEBP_BYTES, "image/webp")[0] is True

    assert validate_baggage_image(b"")[1] == 400
    assert validate_baggage_image(b"GIF89a" + b"0" * 16)[1] == 400
    assert validate_baggage_image(b"<html>fake</html>", "image/jpeg")[1] == 400
    assert validate_baggage_image(JPEG_BYTES, "image/png")[1] == 400
    assert validate_baggage_image(b"\xff\xd8\xff" + b"x" * (MAX_BAGGAGE_IMAGE_BYTES + 1))[1] == 413

    req = BaggageAuditRequest(airline="Wizz Air", length_cm=55, width_cm=40, depth_cm=20, weight_kg=9.5)
    res = audit_baggage(req, image_bytes=JPEG_BYTES, declared_mime="image/jpeg", force_offline=True)
    assert res.bag_type_estimate == "cabin_trolley"
    assert res.stored_to_disk is False
    assert res.fallback_used is True
    assert len(res.photo_warnings_he) >= 1


def test_mcp_tool_34_and_agent_54_registered():
    import ast

    mcp_src = (BACKEND_DIR / "app" / "mcp" / "travel_mcp_server.py").read_text(encoding="utf-8")
    tree = ast.parse(mcp_src)
    tool_names = [
        node.name
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and any(isinstance(d, ast.Call) and ast.unparse(d.func) == "mcp.tool" for d in node.decorator_list)
    ]
    assert "audit_airline_baggage_rules" in tool_names

    if importlib.util.find_spec("mcp") is not None:
        from app.mcp import travel_mcp_server

        out = travel_mcp_server.audit_airline_baggage_rules(
            airline="Wizz Air", length_cm=55, width_cm=40, depth_cm=20, weight_kg=9.5
        )
        parsed = json.loads(out)
        assert parsed["airline_normalized"] == "Wizz Air"
        assert parsed["verdict"] == "GATE_FINE_RISK"
        assert parsed["potential_savings_ils"] > 0

    agents_cfg = json.loads((REPO_ROOT / ".agents" / "agents.json").read_text(encoding="utf-8"))
    matched = [a for a in agents_cfg["agents"] if a["name"] == "baggage-vision-auditor-specialist"]
    assert len(matched) == 1
    assert matched[0]["stage"] == "[STAGE: BAGGAGE_AUDITOR]"


def test_telegram_baggage_command_and_photo():
    client = _FakeTelegramClient()
    usage = asyncio.run(baggage_handler.handle_baggage_command(client, "101", ""))
    assert usage["status"] == "usage"

    ok = asyncio.run(baggage_handler.handle_baggage_command(client, "101", "Wizz Air 55x40x20 9.5kg"))
    assert ok["status"] == "ok" and ok["verdict"] == "GATE_FINE_RISK"
    assert "Wizz Air" in client.messages[-1]["text"]
    assert "dir=" not in client.messages[-1]["text"]
    assert "<code>40x30x20 cm</code>" in client.messages[-1]["text"]

    photo_ok = asyncio.run(
        baggage_handler.handle_baggage_photo(client, "101", PNG_BYTES, caption="/baggage Ryanair")
    )
    assert photo_ok["status"] == "ok" and photo_ok["airline"] == "Ryanair"
    assert photo_ok["bag_type_estimate"] == "cabin_trolley"

    photo_bad = asyncio.run(
        baggage_handler.handle_baggage_photo(client, "101", b"<html>bad</html>", caption="/baggage Ryanair")
    )
    assert photo_bad["status"] == "error"

    sub_src = (BACKEND_DIR / "app" / "bot" / "subscriber_store.py").read_text(encoding="utf-8")
    assert "/baggage" in sub_src
    tg_src = (BACKEND_DIR / "app" / "bot" / "telegram_service.py").read_text(encoding="utf-8")
    assert "handle_baggage_command" in tg_src and "/baggage" in tg_src
    media_src = (BACKEND_DIR / "app" / "bot" / "media_handler.py").read_text(encoding="utf-8")
    assert "is_baggage_caption" in media_src


def test_fastapi_baggage_routes_json_sse_and_multipart():
    import ast

    r_src = (BACKEND_DIR / "app" / "api" / "baggage_auditor_routes.py").read_text(encoding="utf-8")
    tree = ast.parse(r_src)
    assert "[STAGE: BAGGAGE_AUDITOR]" in r_src
    routes = {
        (dec.func.attr.upper(), ast.literal_eval(dec.args[0]))
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        for dec in node.decorator_list
        if isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute) and ast.unparse(dec.func.value) == "router"
    }
    assert ("GET", "/airlines") in routes and ("POST", "/audit") in routes
    main_src = (BACKEND_DIR / "app" / "main.py").read_text(encoding="utf-8")
    assert "baggage_auditor_router" in main_src

    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    if HAS_SQLALCHEMY:
        from app.main import app
    else:
        from app.api.baggage_auditor_routes import router as baggage_router

        app = FastAPI()
        app.include_router(baggage_router, prefix="/api")

    client = TestClient(app)
    r_air = client.get("/api/v1/baggage/airlines")
    assert r_air.status_code == 200 and len(r_air.json()["airlines"]) == 15

    r_json = client.post(
        "/api/v1/baggage/audit",
        json={"airline": "Wizz Air", "fare_tier": "basic_personal", "length_cm": 55, "width_cm": 40, "depth_cm": 20, "weight_kg": 9.5},
    )
    assert r_json.status_code == 200 and r_json.json()["verdict"] == "GATE_FINE_RISK"

    r_extra = client.post(
        "/api/v1/baggage/audit",
        json={"airline": "Wizz Air", "length_cm": 40, "width_cm": 30, "depth_cm": 20, "weight_kg": 8, "bad": 1},
    )
    assert r_extra.status_code == 422

    r_sse = client.post(
        "/api/v1/baggage/audit?stream=true",
        json={"airline": "Ryanair", "length_cm": 40, "width_cm": 25, "depth_cm": 20, "weight_kg": 8},
    )
    assert r_sse.status_code == 200
    assert "[STAGE: BAGGAGE_AUDITOR]" in r_sse.text
    assert '"verdict": "PASS"' in r_sse.text

    r_mp = client.post(
        "/api/v1/baggage/audit",
        data={"airline": "easyJet", "fare_tier": "basic_personal", "length_cm": "45", "width_cm": "36", "depth_cm": "20", "weight_kg": "10"},
        files={"file": ("bag.jpg", JPEG_BYTES, "image/jpeg")},
    )
    assert r_mp.status_code == 200 and r_mp.json()["bag_type_estimate"] == "underseat_backpack"
    assert r_mp.json()["stored_to_disk"] is False

    r_bad_mp = client.post(
        "/api/v1/baggage/audit",
        data={"airline": "easyJet", "length_cm": "45", "width_cm": "36", "depth_cm": "20", "weight_kg": "10"},
        files={"file": ("bag.jpg", b"GIF89a1234", "image/jpeg")},
    )
    assert r_bad_mp.status_code == 400


def test_new_modules_loc_budget_le_200():
    files = [
        BACKEND_DIR / "app" / "api" / "baggage_auditor_schemas.py",
        BACKEND_DIR / "app" / "tools" / "airline_baggage_data.py",
        BACKEND_DIR / "app" / "tools" / "baggage_auditor_tools.py",
        BACKEND_DIR / "app" / "api" / "baggage_auditor_routes.py",
        BACKEND_DIR / "app" / "bot" / "handlers" / "baggage_handler.py",
        REPO_ROOT / "frontend" / "lib" / "schemas" / "baggageAuditorSchemas.ts",
        REPO_ROOT / "frontend" / "app" / "api" / "baggage" / "audit" / "route.ts",
        REPO_ROOT / "frontend" / "components" / "track-h" / "BaggageAuditorCard.tsx",
    ]
    for path in files:
        loc = len(path.read_text(encoding="utf-8").splitlines())
        assert loc <= 200, f"{path} has {loc} LOC (> 200)"
