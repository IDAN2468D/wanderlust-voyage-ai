"""Deterministic offline test suite for Agent #55 — Portable Traveler DNA."""
from __future__ import annotations

import ast
import asyncio
import importlib
import json
import pathlib
import sys
import types
from typing import Any

import pytest
from pydantic import ValidationError

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.api.traveler_dna_schemas import (
    DNA_CONTEXT_URN,
    TravelerDnaInput,
    TravelerDnaPassport,
)
from app.tools.traveler_dna_tools import (
    build_dna_stage_event,
    export_portable_traveler_dna,
    to_jsonld_passport,
    verify_traveler_dna_passport,
)


def _load_dna_handler(monkeypatch: pytest.MonkeyPatch):
    """Import traveler_dna_handler cleanly even when sqlalchemy is absent."""
    if "app.bot" not in sys.modules:
        bot_pkg = types.ModuleType("app.bot")
        bot_pkg.__path__ = [str(BACKEND_DIR / "app" / "bot")]
        monkeypatch.setitem(sys.modules, "app.bot", bot_pkg)
    if "app.bot.handlers" not in sys.modules:
        handlers_pkg = types.ModuleType("app.bot.handlers")
        handlers_pkg.__path__ = [str(BACKEND_DIR / "app" / "bot" / "handlers")]
        monkeypatch.setitem(sys.modules, "app.bot.handlers", handlers_pkg)
    return importlib.import_module("app.bot.handlers.traveler_dna_handler")


class _FakeTelegramClient:
    def __init__(self) -> None:
        self.messages: list[dict[str, Any]] = []
        self.docs: list[dict[str, Any]] = []

    async def send_message(self, chat_id: Any, text: str, **_: Any) -> dict[str, Any]:
        rec = {"chat_id": str(chat_id), "text": text}
        self.messages.append(rec)
        return {"ok": True, **rec}

    async def send_document(
        self, chat_id: Any, filename: str, content_bytes: bytes, caption: str = "", **_: Any
    ) -> dict[str, Any]:
        rec = {"chat_id": str(chat_id), "filename": filename, "bytes": content_bytes, "caption": caption}
        self.docs.append(rec)
        return {"ok": True, **rec}


def test_export_and_verify_valid_passport(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TRAVELER_DNA_SECRET", "unit-test-dna-secret-v1")
    prefs = TravelerDnaInput(
        pace_score=70,
        luxury_score=55,
        culinary_score=85,
        quiet_sleep_priority=80,
        max_daily_walk_km=10.5,
        kosher_level="strict_glatt",
        shabbat_observant=True,
        preferred_currency="ILS",
        allergies_tags=["nuts", "gluten"],
    )
    passport = export_portable_traveler_dna(prefs, issued_at_date="15/06/2027")
    assert passport.context_urn == DNA_CONTEXT_URN
    assert passport.issued_at_date == "15/06/2027"
    assert passport.pii_stripped is True
    assert len(passport.signature_sha256) == 64

    verdict = verify_traveler_dna_passport(passport)
    assert verdict.valid is True
    assert verdict.reason is None
    assert verdict.pii_clean is True

    jsonld = to_jsonld_passport(passport)
    assert jsonld["@type"] == "TravelerDnaPassport"
    assert DNA_CONTEXT_URN in jsonld["@context"]["@vocab"]


def test_tampered_luxury_score_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TRAVELER_DNA_SECRET", "unit-test-dna-secret-v1")
    passport = export_portable_traveler_dna(TravelerDnaInput(luxury_score=55), issued_at_date="01/07/2027")
    tampered = passport.model_copy(
        update={"preferences": passport.preferences.model_copy(update={"luxury_score": 95})}
    )
    verdict = verify_traveler_dna_passport(tampered)
    assert verdict.valid is False
    assert verdict.reason == "signature_mismatch"

    unstripped = passport.model_copy(update={"pii_stripped": False})
    assert verify_traveler_dna_passport(unstripped).reason == "pii_not_stripped"


def test_zero_pii_scrubbing_removes_email_phone_card_passport() -> None:
    raw = TravelerDnaInput(
        allergies_tags=[
            "peanuts",
            "user@example.com",
            "050-1234567",
            "4580 1234 5678 9012",
            "passport A1234567",
            "shellfish +972-52-999-8888",
        ]
    )
    passport = export_portable_traveler_dna(raw, issued_at_date="10/08/2027")
    joined = " ".join(passport.preferences.allergies_tags)
    for secret in ("example.com", "050-1234567", "4580", "A1234567", "999-8888"):
        assert secret not in joined
    assert "peanuts" in joined
    assert "shellfish" in joined


def test_extra_forbid_and_date_validation() -> None:
    with pytest.raises(ValidationError):
        TravelerDnaInput.model_validate({"pace_score": 50, "passport_number": "12345678"})

    with pytest.raises(ValidationError):
        TravelerDnaPassport.model_validate({
            "context_urn": DNA_CONTEXT_URN,
            "schema_version": "1.0.0",
            "issued_at_date": "99/99/2027",
            "persona_label_he": "חוקר עירוני מאוזן",
            "preferences": TravelerDnaInput().model_dump(),
            "pii_stripped": True,
            "signature_sha256": "a" * 64,
        })

    with pytest.raises(ValidationError):
        TravelerDnaInput.model_validate({"pace_score": 150})


def test_secret_rotation_invalidates_old_signature(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TRAVELER_DNA_SECRET", "key-alpha")
    passport = export_portable_traveler_dna(TravelerDnaInput(), issued_at_date="20/05/2027")
    monkeypatch.setenv("TRAVELER_DNA_SECRET", "key-beta")
    verdict = verify_traveler_dna_passport(passport)
    assert verdict.valid is False
    assert verdict.reason == "signature_mismatch"


def test_persona_and_stage_telemetry() -> None:
    boutique = export_portable_traveler_dna(
        TravelerDnaInput(luxury_score=90, quiet_sleep_priority=85, kosher_level="none")
    )
    assert boutique.persona_label_he == "נופש בוטיק שקט"

    stage = build_dna_stage_event(boutique)
    assert stage["stage"] == "TRAVELER_DNA"
    assert stage["pii_stripped"] is True
    assert stage["persona_label_he"] == "נופש בוטיק שקט"


def test_fastapi_export_verify_and_sse_live() -> None:
    pytest.importorskip("fastapi")
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.api.traveler_dna_routes import router as dna_router

    app = FastAPI()
    app.include_router(dna_router, prefix="/api")
    client = TestClient(app)

    res = client.post(
        "/api/v1/profile/traveler-dna/export",
        json={"luxury_score": 55, "allergies_tags": ["sesame", "leak@mail.com"]},
    )
    assert res.status_code == 200
    assert res.headers["X-Agent-Stage"] == "[STAGE: TRAVELER_DNA]"
    passport = res.json()
    assert passport["preferences"]["allergies_tags"] == ["sesame"]

    ok = client.post("/api/v1/profile/traveler-dna/verify", json=passport)
    assert ok.status_code == 200 and ok.json()["valid"] is True

    passport["preferences"]["luxury_score"] = 95
    bad = client.post("/api/v1/profile/traveler-dna/verify", json=passport)
    assert bad.status_code == 200
    assert bad.json()["valid"] is False
    assert bad.json()["reason"] == "signature_mismatch"

    extra = client.post("/api/v1/profile/traveler-dna/export", json={"full_name": "Dana"})
    assert extra.status_code == 422

    sse = client.post("/api/v1/profile/traveler-dna/export?stream=true", json={"pace_score": 80})
    assert sse.status_code == 200
    assert "[STAGE: TRAVELER_DNA]" in sse.text
    assert "passport_ready" in sse.text


def test_telegram_dna_command_and_jsonld_attachment(monkeypatch: pytest.MonkeyPatch) -> None:
    handler = _load_dna_handler(monkeypatch)
    parsed = handler.parse_dna_args("בוטיק שקט שומר שבת גלאט currency=EUR allergies=nuts,<script>")
    assert parsed.shabbat_observant is True
    assert parsed.kosher_level == "strict_glatt"
    assert parsed.preferred_currency == "EUR"
    assert parsed.luxury_score == 85

    client = _FakeTelegramClient()
    result = asyncio.run(handler.handle_dna_command(client, "7701", "בוטיק שקט allergies=<script>x()</script>,peanuts"))
    assert result["status"] == "ok"
    assert result["document_sent"] is True
    msg_html = client.messages[0]["text"]
    assert "<script>" not in msg_html
    assert "<span" not in msg_html and "dir=" not in msg_html
    assert client.docs and client.docs[0]["filename"] == "traveler-dna-passport.jsonld"
    doc = json.loads(client.docs[0]["bytes"].decode("utf-8"))
    assert doc["@type"] == "TravelerDnaPassport"
    assert doc["pii_stripped"] is True


def test_mcp_agent_registry_and_wiring_static() -> None:
    agents = json.loads((REPO_ROOT / ".agents" / "agents.json").read_text(encoding="utf-8"))["agents"]
    dna_agent = next((a for a in agents if a["name"] == "traveler-dna-specialist"), None)
    assert dna_agent is not None
    assert dna_agent["stage"] == "[STAGE: TRAVELER_DNA]"

    mcp_src = (BACKEND_DIR / "app" / "mcp" / "travel_mcp_server.py").read_text(encoding="utf-8")
    tree = ast.parse(mcp_src)
    tool_names = [
        node.name
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and any(isinstance(d, ast.Call) and ast.unparse(d.func) == "mcp.tool" for d in node.decorator_list)
    ]
    assert "export_portable_traveler_dna" in tool_names

    main_src = (BACKEND_DIR / "app" / "main.py").read_text(encoding="utf-8")
    assert "traveler_dna_router" in main_src

    tg_src = (BACKEND_DIR / "app" / "bot" / "telegram_service.py").read_text(encoding="utf-8")
    assert '"/dna"' in tg_src and "handle_dna_command" in tg_src

    sub_src = (BACKEND_DIR / "app" / "bot" / "subscriber_store.py").read_text(encoding="utf-8")
    assert "/dna" in sub_src


def test_all_new_files_within_200_loc() -> None:
    files = [
        BACKEND_DIR / "app" / "api" / "traveler_dna_schemas.py",
        BACKEND_DIR / "app" / "tools" / "traveler_dna_tools.py",
        BACKEND_DIR / "app" / "api" / "traveler_dna_routes.py",
        BACKEND_DIR / "app" / "bot" / "handlers" / "traveler_dna_handler.py",
        REPO_ROOT / "frontend" / "lib" / "schemas" / "travelerDnaSchemas.ts",
        REPO_ROOT / "frontend" / "app" / "api" / "profile" / "traveler-dna" / "route.ts",
        REPO_ROOT / "frontend" / "components" / "track-h" / "TravelerDnaCard.tsx",
    ]
    for path in files:
        loc = len(path.read_text(encoding="utf-8").splitlines())
        assert loc <= 200, f"{path} exceeds 200 LOC ({loc})"
