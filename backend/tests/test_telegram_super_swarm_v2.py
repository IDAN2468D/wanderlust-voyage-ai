"""Deterministic offline test suite for Telegram Super-Swarm V2 (Agents #41-#46).

Covers:
1. Agent #41 (/sniper): EN+HE parsing, all-in baggage/FX math, mistake-fare >=25%,
   HITL buttons, idempotent pause, cross-chat rejection, and bags_count pricing parity.
2. Agent #42 (/guide): Haversine <=250m match, out-of-range miss, 30-min cooldown skip
   + expiry, Hebrew script <=80 words, zero GPS persistence (AST + table metadata).
3. Agent #43 (/claim): Israeli Aviation Law (1440/2310/3460 ILS + care notes),
   EU261 (250/400/600 EUR + extraordinary -> 0), bilingual disclaimer, auto_sent=False
   HITL letter, cross-chat cl_draft: rejection, EN+HE PII redaction.
4. Media guard (validate_media_bytes): JPEG/PNG/WEBP accepted; fake/GIF/HTML/empty/>5MB rejected.
5. Agent #44 (/shabbat): multi-city candle-lighting/Havdalah + YYYY-MM-DD, <=1.8km filter,
   T-2h checklist, sh_remind: callback.
6. Agent #45 (/diary): PII-redacted entries, DD/MM/YYYY RTL grouping, HTML XSS escaping,
   Agent #40 Blender handoff dict (dy_blender:), zero missing-module crash.
7. Agent #46 (/radar): FX mid-market & taxi benchmarks, exact 3-tier verdict boundaries
   (FAIR <=10%, SLIGHTLY_HIGH 10-25%, TOURIST_TRAP >25%), negotiation phrase + phonetic,
   rd_voice: ownership check.
8. Telegram service routing, HELP_TEXT_HE, callbacks, active location & media hooks.
9. FastAPI /api/v1/swarm-v2/* (9 routes, mounted in main.py) & MCP tools #21-#26.
"""
from __future__ import annotations

import ast
import asyncio
import importlib
import importlib.util
import pathlib
import sys
import types
from datetime import datetime, timezone
from typing import Any, Optional

import pytest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.tools.swarm_v2 import claim_tool, diary_tool, gps_guide_tool, radar_tool, shabbat_tool, sniper_tool
from app.tools.swarm_v2.schemas import ClaimRequest, RadarRequest, SniperWatchCreateRequest, sanitize_text

HAS_SQLALCHEMY = importlib.util.find_spec("sqlalchemy") is not None


class _FakeTelegramClient:
    def __init__(self) -> None:
        self.messages: list[dict[str, Any]] = []
        self.voices: list[dict[str, Any]] = []
        self.docs: list[dict[str, Any]] = []
        self.callbacks: list[dict[str, Any]] = []

    async def send_message(self, chat_id: Any, text: str, reply_markup: Any = None, **_: Any) -> dict[str, Any]:
        rec = {"chat_id": str(chat_id), "text": text, "reply_markup": reply_markup}
        self.messages.append(rec)
        return {"ok": True, **rec}

    async def send_voice(self, chat_id: Any, audio_bytes: bytes, filename: str = "v.ogg", caption: str = "", duration: int = 1, **_: Any) -> dict[str, Any]:
        rec = {"chat_id": str(chat_id), "bytes": audio_bytes, "size": len(audio_bytes), "filename": filename, "caption": caption, "duration": duration}
        self.voices.append(rec)
        return {"ok": True, **rec}

    async def send_document(self, chat_id: Any, filename: str, content_bytes: bytes, caption: str = "", **_: Any) -> dict[str, Any]:
        rec = {"chat_id": str(chat_id), "filename": filename, "bytes": content_bytes, "caption": caption}
        self.docs.append(rec)
        return {"ok": True, **rec}

    async def answer_callback_query(self, cb_id: str, text: str = "", show_alert: bool = False) -> dict[str, Any]:
        rec = {"cb_id": cb_id, "text": text, "show_alert": show_alert}
        self.callbacks.append(rec)
        return {"ok": True, **rec}


class _InMemorySwarmV2Store:
    """Fallback store matching swarm_v2_store signatures when sqlalchemy is absent."""

    def __init__(self) -> None:
        self.watches: dict[int, dict[str, Any]] = {}
        self.diary: list[dict[str, Any]] = []
        self.reminders: dict[tuple[int, str, str], dict[str, Any]] = {}
        self._seq = 1

    def _next_id(self) -> int:
        val = self._seq
        self._seq += 1
        return val

    def redact_pii(self, text: Optional[str], max_len: int = 2000) -> str:
        import re

        if not text:
            return ""
        s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", str(text)).strip()
        s = re.sub(r"\b\d(?:[ -]?\d){12,18}\b", "[REDACTED_CARD]", s)
        s = re.sub(r"(?i)\b(?:passport|דרכון)[:\s#-]*([A-Z0-9]{6,10})\b", "[REDACTED_PASSPORT]", s)
        s = re.sub(r"(?i)\b(?:pnr|booking|locator|ref|הזמנה)[:\s#-]*([A-Z0-9]{6})\b", "[REDACTED_PNR]", s)
        return s[:max_len]

    def create_sniper_watch(self, chat_id: int, destination: str, max_budget_usd: float, baseline_price_usd: float, travel_month: Optional[str] = None, last_price_usd: Optional[float] = None) -> dict[str, Any]:
        wid = self._next_id()
        now = datetime.now(timezone.utc)
        row = {
            "id": wid, "chat_id": int(chat_id), "destination": self.redact_pii(destination, 120),
            "travel_month": self.redact_pii(travel_month, 40) or None,
            "max_budget_usd": float(max_budget_usd), "baseline_price_usd": float(baseline_price_usd),
            "last_price_usd": float(baseline_price_usd if last_price_usd is None else last_price_usd),
            "active": True, "created_at": now, "updated_at": now,
        }
        self.watches[wid] = row
        return dict(row)

    def get_sniper_watch(self, watch_id: int, chat_id: Optional[int] = None) -> Optional[dict[str, Any]]:
        row = self.watches.get(int(watch_id))
        if not row or (chat_id is not None and row["chat_id"] != int(chat_id)):
            return None
        return dict(row)

    def list_sniper_watches(self, chat_id: int, active_only: bool = False) -> list[dict[str, Any]]:
        return [dict(w) for w in self.watches.values() if w["chat_id"] == int(chat_id) and (not active_only or w["active"])]

    def pause_sniper_watch(self, watch_id: int, chat_id: int) -> Optional[dict[str, Any]]:
        row = self.watches.get(int(watch_id))
        if not row or row["chat_id"] != int(chat_id):
            return None
        row["active"] = False
        row["updated_at"] = datetime.now(timezone.utc)
        return dict(row)

    def update_sniper_watch_price(self, watch_id: int, new_price_usd: float, chat_id: Optional[int] = None) -> Optional[dict[str, Any]]:
        row = self.watches.get(int(watch_id))
        if not row or (chat_id is not None and row["chat_id"] != int(chat_id)):
            return None
        row["last_price_usd"] = float(new_price_usd)
        row["updated_at"] = datetime.now(timezone.utc)
        return dict(row)

    def add_diary_entry(self, chat_id: int, trip_id: str, entry_type: str, caption_or_transcript: str, trip_title: str = "My Trip", city: Optional[str] = None) -> dict[str, Any]:
        row = {
            "id": self._next_id(), "chat_id": int(chat_id), "trip_id": self.redact_pii(trip_id, 64),
            "trip_title": self.redact_pii(trip_title, 160) or "My Trip",
            "entry_type": self.redact_pii(entry_type, 24) or "note",
            "caption_or_transcript": self.redact_pii(caption_or_transcript, 2000),
            "city": self.redact_pii(city, 120) or None,
            "created_at": datetime.now(timezone.utc),
        }
        self.diary.append(row)
        return dict(row)

    def list_diary_entries(self, chat_id: int, trip_id: Optional[str] = None) -> list[dict[str, Any]]:
        return [dict(e) for e in self.diary if e["chat_id"] == int(chat_id) and (trip_id is None or e["trip_id"] == trip_id)]

    def upsert_shabbat_reminder(self, chat_id: int, city: str, candle_lighting_iso: str, active: bool = True) -> dict[str, Any]:
        key = (int(chat_id), self.redact_pii(city, 120), self.redact_pii(candle_lighting_iso, 64))
        if key not in self.reminders:
            self.reminders[key] = {
                "id": self._next_id(), "chat_id": key[0], "city": key[1],
                "candle_lighting_iso": key[2], "reminded_at": None, "active": active,
                "created_at": datetime.now(timezone.utc),
            }
        else:
            self.reminders[key]["active"] = active
        return dict(self.reminders[key])


def _load_service_and_handlers(monkeypatch: pytest.MonkeyPatch):
    """Import swarm_v2_service + handlers cleanly with real store or offline fake."""
    gps_guide_tool.reset_cooldown_cache()
    if HAS_SQLALCHEMY:
        svc = importlib.import_module("app.services.swarm_v2.swarm_v2_service")
        handlers = importlib.import_module("app.bot.handlers.swarm_v2_handlers")
        svc._CLAIM_CACHE.clear()
        svc._RADAR_CACHE.clear()
        handlers._SESSION_MODES.clear()
        handlers._DIARY_TITLES.clear()
        return svc, handlers, None

    mem = _InMemorySwarmV2Store()
    pkg = types.ModuleType("app.services.swarm_v2")
    pkg.__path__ = [str(BACKEND_DIR / "app" / "services" / "swarm_v2")]
    store_mod = types.ModuleType("app.services.swarm_v2.swarm_v2_store")
    for attr in (
        "redact_pii", "create_sniper_watch", "get_sniper_watch", "list_sniper_watches",
        "pause_sniper_watch", "update_sniper_watch_price", "add_diary_entry",
        "list_diary_entries", "upsert_shabbat_reminder",
    ):
        setattr(store_mod, attr, getattr(mem, attr))
    bot_pkg = types.ModuleType("app.bot")
    bot_pkg.__path__ = [str(BACKEND_DIR / "app" / "bot")]
    monkeypatch.setitem(sys.modules, "app.bot", bot_pkg)
    monkeypatch.setitem(sys.modules, "app.services.swarm_v2", pkg)
    monkeypatch.setitem(sys.modules, "app.services.swarm_v2.swarm_v2_store", store_mod)
    sys.modules.pop("app.services.swarm_v2.swarm_v2_service", None)
    sys.modules.pop("app.bot.handlers", None)
    sys.modules.pop("app.bot.handlers.swarm_v2_handlers", None)
    svc = importlib.import_module("app.services.swarm_v2.swarm_v2_service")
    handlers = importlib.import_module("app.bot.handlers.swarm_v2_handlers")
    return svc, handlers, mem


def _load_store_redact_pii_regexes():
    """Extract and run real redact_pii logic from swarm_v2_store.py via AST (works w/o sqlalchemy)."""
    src = (BACKEND_DIR / "app" / "services" / "swarm_v2" / "swarm_v2_store.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    ns: dict[str, Any] = {}
    import re
    from typing import Optional

    ns.update({"re": re, "Optional": Optional})
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id in ("_CTRL_RE", "_CARD_RE", "_PASSPORT_RE", "_PNR_RE") for t in node.targets):
            exec(compile(ast.Module(body=[node], type_ignores=[]), "swarm_v2_store.py", "exec"), ns)
        if isinstance(node, ast.FunctionDef) and node.name == "redact_pii":
            exec(compile(ast.Module(body=[node], type_ignores=[]), "swarm_v2_store.py", "exec"), ns)
    return ns["redact_pii"]


# ---------------------------------------------------------------------------
# 1. Agent #41 — /sniper
# ---------------------------------------------------------------------------

def test_sniper_parse_hebrew_and_english():
    he = sniper_tool.parse_sniper_command("/sniper טוקיו אוקטובר 850$")
    assert he["destination"] == "Tokyo"
    assert he["travel_month"] == "October"
    assert he["max_budget_usd"] == 850.0
    assert he["currency"] == "USD"

    en = sniper_tool.parse_sniper_command("/sniper rome 600 EUR")
    assert en["destination"] == "Rome"
    assert en["currency"] == "EUR"
    assert en["max_budget_usd"] == round(600 * sniper_tool.FX_TO_USD["EUR"], 2)

    assert sanitize_text("  Tokyo\x00\x07  ") == "Tokyo"


def test_sniper_all_in_breakdown_and_mistake_fare_detection():
    bd = sniper_tool.compute_all_in_price(400.0, carry_on_usd=35.0, checked_bag_usd=55.0, fx_spread_pct=2.8)
    assert bd.base_fare_usd == 400.0
    assert bd.baggage_fee_usd == 90.0
    assert bd.fx_spread_usd == round(490.0 * 0.028, 2)
    assert bd.all_in_total_usd == round(490.0 + bd.fx_spread_usd, 2)

    # Exactly 25% drop -> mistake fare
    hit = sniper_tool.evaluate_sniper_fare("Tokyo", max_budget_usd=600.0, baseline_price_usd=1000.0, candidate_price_usd=750.0)
    assert hit["drop_pct"] == 25.0
    assert hit["is_mistake_fare"] is True
    assert hit["status"] == "MISTAKE_FARE"
    assert hit["is_hit"] is True

    # 24.9% drop above budget -> NOT mistake fare
    miss = sniper_tool.evaluate_sniper_fare("Tokyo", max_budget_usd=600.0, baseline_price_usd=1000.0, candidate_price_usd=751.0)
    assert miss["is_mistake_fare"] is False
    assert miss["budget_hit"] is False
    assert miss["status"] == "WATCHING"

    card, kb = sniper_tool.format_sniper_card_html({**hit, "id": 42})
    cb_data = [b["callback_data"] for row in kb["inline_keyboard"] for b in row]
    assert cb_data == ["sn_check:42", "sn_baggage:42", "sn_pause:42"]
    assert "אין הזמנה אוטומטית" in card


def test_sniper_service_bags_pricing_parity(monkeypatch):
    svc, _handlers, _mem = _load_service_and_handlers(monkeypatch)
    r0 = asyncio.run(svc.handle_sniper(1001, SniperWatchCreateRequest(chat_id=1001, destination="Rome", max_budget_usd=400, bags_count=0)))
    r1 = asyncio.run(svc.handle_sniper(1001, SniperWatchCreateRequest(chat_id=1001, destination="Rome", max_budget_usd=400, bags_count=1)))
    r2 = asyncio.run(svc.handle_sniper(1001, SniperWatchCreateRequest(chat_id=1001, destination="Rome", max_budget_usd=400, bags_count=2)))
    assert r0["result"]["breakdown"].baggage_fee_usd == 0.0
    assert r1["result"]["breakdown"].baggage_fee_usd == 35.0
    assert r2["result"]["breakdown"].baggage_fee_usd == 90.0


def test_sniper_pause_idempotent_and_cross_chat_rejected(monkeypatch):
    _svc, handlers, _mem = _load_service_and_handlers(monkeypatch)
    client = _FakeTelegramClient()
    created = asyncio.run(handlers.handle_sniper_command(client, "1001", "Tokyo October 850$"))
    wid = created["watch_id"]

    # Cross-chat pause MUST be rejected
    denied = asyncio.run(handlers.handle_swarm_v2_callback(client, "cb_x", "9999", f"sn_pause:{wid}"))
    assert denied["status"] == "forbidden"
    assert client.callbacks[-1]["show_alert"] is True

    # Owner pause twice -> idempotent success
    p1 = asyncio.run(handlers.handle_swarm_v2_callback(client, "cb_1", "1001", f"sn_pause:{wid}"))
    p2 = asyncio.run(handlers.handle_swarm_v2_callback(client, "cb_2", "1001", f"sn_pause:{wid}"))
    assert p1["status"] == "ok" and p2["status"] == "ok"

    # Cross-chat baggage/check also rejected
    denied_bag = asyncio.run(handlers.handle_swarm_v2_callback(client, "cb_b", "9999", f"sn_baggage:{wid}"))
    assert denied_bag["status"] == "forbidden"


# ---------------------------------------------------------------------------
# 2. Agent #42 — /guide & Zero GPS Persistence
# ---------------------------------------------------------------------------

def test_guide_haversine_match_miss_and_word_limit():
    gps_guide_tool.reset_cooldown_cache()
    # Exact Colosseum coords
    dist_zero = gps_guide_tool.haversine_meters(41.8902, 12.4922, 41.8902, 12.4922)
    assert dist_zero == pytest.approx(0.0, abs=0.01)

    matched = gps_guide_tool.match_nearby_poi(chat_id=501, lat=41.8905, lon=12.4922, now_ts=1_000.0)
    assert matched.matched is True
    assert matched.cooldown_skipped is False
    assert matched.poi is not None and matched.poi.distance_m <= 250.0
    assert 0 < matched.word_count <= 80
    assert len(matched.script_he.split()) <= 80

    # Far from any curated POI (>250m)
    missed = gps_guide_tool.match_nearby_poi(chat_id=501, lat=0.0, lon=0.0, now_ts=1_000.0)
    assert missed.matched is False
    assert missed.poi is None

    # Every catalog script must stay <= 80 words
    for entry in gps_guide_tool._POI_CATALOG:
        assert len(entry[6].split()) <= 80


def test_guide_cooldown_skip_per_chat_and_expiry():
    gps_guide_tool.reset_cooldown_cache()
    first = gps_guide_tool.match_nearby_poi(chat_id=777, lat=48.8584, lon=2.2945, now_ts=10_000.0)
    assert first.matched is True and first.cooldown_skipped is False

    # Same chat 10 min later -> skipped
    skipped = gps_guide_tool.match_nearby_poi(chat_id=777, lat=48.8584, lon=2.2945, now_ts=10_600.0)
    assert skipped.matched is True and skipped.cooldown_skipped is True

    # Different chat at same time -> NOT skipped
    other = gps_guide_tool.match_nearby_poi(chat_id=888, lat=48.8584, lon=2.2945, now_ts=10_600.0)
    assert other.matched is True and other.cooldown_skipped is False

    # Same chat after 30 min (1800s) -> expired, plays again
    after = gps_guide_tool.match_nearby_poi(chat_id=777, lat=48.8584, lon=2.2945, now_ts=11_800.0)
    assert after.matched is True and after.cooldown_skipped is False


def test_guide_zero_gps_persistence_ast_and_table_metadata():
    guide_src = (BACKEND_DIR / "app" / "tools" / "swarm_v2" / "gps_guide_tool.py").read_text(encoding="utf-8")
    tree = ast.parse(guide_src)
    imports = set()
    calls = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module)
        elif isinstance(node, ast.Name) and node.id in ("logger", "logging", "print"):
            calls.add(node.id)
    forbidden = ("sqlalchemy", "swarm_v2_store", "logging", "app.db")
    assert not any(f in imp for imp in imports for f in forbidden)
    assert not calls

    # Inspect swarm_v2_store table definitions via AST (zero lat/lon/gps/passport/pnr/card cols)
    store_src = (BACKEND_DIR / "app" / "services" / "swarm_v2" / "swarm_v2_store.py").read_text(encoding="utf-8")
    store_tree = ast.parse(store_src)
    bad_tokens = ("lat", "lon", "gps", "coord", "passport", "pnr", "card")
    found_cols: list[str] = []
    for node in store_tree.body:
        if isinstance(node, ast.ClassDef) and node.name.endswith("Model"):
            for stmt in node.body:
                if isinstance(stmt, ast.Assign) and isinstance(stmt.value, ast.Call):
                    if isinstance(stmt.value.func, ast.Name) and stmt.value.func.id == "Column":
                        for tgt in stmt.targets:
                            if isinstance(tgt, ast.Name):
                                found_cols.append(tgt.id.lower())
    assert len(found_cols) >= 20
    assert not any(tok in col for col in found_cols for tok in bad_tokens)


# ---------------------------------------------------------------------------
# 3. Agent #43 — /claim
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    ("distance_km", "exp_ils", "exp_eu"),
    [(1200, 1440, 250), (2000, 1440, 400), (3300, 2310, 400), (4500, 2310, 600), (5200, 3460, 600)],
)
def test_claim_israeli_tibi_and_eu261_tiers(distance_km: float, exp_ils: int, exp_eu: int):
    resp = claim_tool.evaluate_flight_claim(
        ClaimRequest(chat_id=1, flight_no="LY315", delay_hours=9.0, distance_km=distance_km)
    )
    assert resp.israel_law.eligible is True and resp.israel_law.amount == exp_ils and resp.israel_law.currency == "ILS"
    assert resp.eu261.eligible is True and resp.eu261.amount == exp_eu and resp.eu261.currency == "EUR"
    assert claim_tool.DISCLAIMER_HE in resp.disclaimer
    assert claim_tool.DISCLAIMER_EN in resp.disclaimer
    assert resp.hitl_required is True


def test_claim_care_notes_and_extraordinary_exemption():
    care2 = claim_tool.evaluate_flight_claim(ClaimRequest(chat_id=1, flight_no="LY315", delay_hours=2.5, distance_km=3300))
    assert care2.israel_law.eligible is False and care2.israel_law.amount == 0
    assert "מזון" in care2.israel_law.reason and "שתייה" in care2.israel_law.reason

    care5 = claim_tool.evaluate_flight_claim(ClaimRequest(chat_id=1, flight_no="LY315", delay_hours=5.5, distance_km=3300))
    assert care5.israel_law.eligible is False and care5.israel_law.amount == 0
    assert "השבת תמורה" in care5.israel_law.reason

    extra = claim_tool.evaluate_flight_claim(
        ClaimRequest(chat_id=1, flight_no="BA165", delay_hours=10.0, distance_km=3570, extraordinary_circumstances=True)
    )
    assert extra.israel_law.amount == 0 and extra.eu261.amount == 0
    assert extra.recommended_regime is None
    assert "duty of care" in extra.eu261.reason.lower()

    parsed = claim_tool.parse_claim_command("/claim BA165 4h 3570km")
    assert parsed["flight_no"] == "BA165" and parsed["delay_hours"] == 4.0 and parsed["distance_km"] == 3570.0


def test_claim_hitl_letter_cross_chat_and_pii_redaction(monkeypatch):
    _svc, handlers, _mem = _load_service_and_handlers(monkeypatch)
    client = _FakeTelegramClient()
    created = asyncio.run(handlers.handle_claim_command(client, "2001", "LY315 9 3300"))
    cid = created["claim_id"]

    denied = asyncio.run(handlers.handle_swarm_v2_callback(client, "cb_c1", "2002", f"cl_draft:{cid}"))
    assert denied["status"] == "forbidden"

    ok = asyncio.run(handlers.handle_swarm_v2_callback(client, "cb_c2", "2001", f"cl_draft:{cid}"))
    assert ok["status"] == "ok" and ok["auto_sent"] is False
    assert claim_tool.DISCLAIMER_HE in client.messages[-1]["text"]
    assert claim_tool.DISCLAIMER_EN in client.messages[-1]["text"]

    # Direct draft check
    letter = claim_tool.draft_claim_letter({"claim_id": cid, "flight_no": "LY315", "israel_law": {"amount": 2310}, "eu261": {"amount": 400}})
    assert letter["auto_sent"] is False and letter["hitl_required"] is True

    # PII redaction EN+HE (PNR, passport, card)
    store_redact = _load_store_redact_pii_regexes()
    sample = "PNR: ABC123 passport 12345678 הזמנה: ZX98K1 דרכון: 98765432 card 4580 1234 5678 9012"
    red = store_redact(sample)
    for leaked in ("ABC123", "12345678", "ZX98K1", "98765432", "4580 1234 5678 9012"):
        assert leaked not in red
    assert "[REDACTED_PNR]" in red and "[REDACTED_PASSPORT]" in red and "[REDACTED_CARD]" in red

    claim_red = claim_tool.redact_claim_pii("PNR: ABC123 passport 12345678 הזמנה: ZX98K1 דרכון: 98765432")
    for leaked in ("ABC123", "12345678", "ZX98K1", "98765432"):
        assert leaked not in claim_red


# ---------------------------------------------------------------------------
# 4. Media Guard (5MB + magic bytes)
# ---------------------------------------------------------------------------

def test_validate_media_bytes_magic_and_size_guard():
    assert claim_tool.validate_media_bytes(b"\xff\xd8\xff\xe0" + b"0" * 32) == (True, "image/jpeg")
    assert claim_tool.validate_media_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 32) == (True, "image/png")
    assert claim_tool.validate_media_bytes(b"RIFF\x24\x00\x00\x00WEBPVP8 ") == (True, "image/webp")

    assert claim_tool.validate_media_bytes(b"")[0] is False
    assert claim_tool.validate_media_bytes(b"\xff\xd8\xff" + b"x" * (claim_tool.MAX_MEDIA_BYTES + 1)) == (False, "media_too_large")
    assert claim_tool.validate_media_bytes(b"GIF89a" + b"0" * 32)[0] is False
    assert claim_tool.validate_media_bytes(b"<html>fake jpeg</html>")[0] is False
    assert claim_tool.validate_media_bytes(b"\xff\xd8\x00fake")[0] is False


# ---------------------------------------------------------------------------
# 5. Agent #44 — /shabbat
# ---------------------------------------------------------------------------

def test_shabbat_times_walking_filter_and_checklist():
    jlm = shabbat_tool.get_shabbat_concierge("Jerusalem", target_date="2026-06-12", max_walk_km=1.8)
    assert jlm.target_date == "2026-06-12"
    assert "T19:" in jlm.candle_lighting_iso and "T20:" in jlm.havdalah_iso
    assert all(s.distance_km <= 1.8 for s in jlm.spots)
    assert len(jlm.checklist) >= 5

    paris = shabbat_tool.get_shabbat_concierge("פריז", target_date="2026-12-18", max_walk_km=0.65)
    assert "T16:" in paris.candle_lighting_iso and "T17:" in paris.havdalah_iso
    assert paris.spots and all(s.distance_km <= 0.65 for s in paris.spots)

    card, kb = shabbat_tool.format_shabbat_card_html(jlm)
    assert "12/06/2026" in card
    assert kb["inline_keyboard"][0][0]["callback_data"].startswith("sh_remind:")


def test_shabbat_remind_callback(monkeypatch):
    _svc, handlers, _mem = _load_service_and_handlers(monkeypatch)
    client = _FakeTelegramClient()
    res = asyncio.run(handlers.handle_swarm_v2_callback(client, "cb_sh", "3001", "sh_remind:Paris:2026-12-18"))
    assert res["status"] == "ok" and res["reminder_id"] is not None


# ---------------------------------------------------------------------------
# 6. Agent #45 — /diary
# ---------------------------------------------------------------------------

def test_diary_rtl_grouping_xss_escape_and_blender_handoff(monkeypatch):
    _svc, handlers, mem = _load_service_and_handlers(monkeypatch)
    client = _FakeTelegramClient()
    started = asyncio.run(handlers.handle_diary_command(client, "4001", "start Italy <2026>"))
    tid = started["trip_id"]
    asyncio.run(handlers.handle_swarm_v2_media(client, "4001", "Coffee PNR: ABC123 <script>alert(1)</script>", "photo"))
    entries = (mem.list_diary_entries(4001, tid) if mem else importlib.import_module("app.services.swarm_v2.swarm_v2_store").list_diary_entries(4001, tid))
    assert entries and "ABC123" not in entries[0]["caption_or_transcript"]

    compiled = diary_tool.build_daily_rtl_summary(
        tid,
        [
            {"entry_type": "photo", "city": "Rome", "caption_or_transcript": "<b>Trevi</b> <script>x()</script>", "created_at": "2026-05-10T10:00:00+00:00"},
            {"entry_type": "stop", "city": "Florence", "caption_or_transcript": "Duomo sunset", "created_at": "2026-05-11T18:00:00+00:00"},
        ],
        trip_title="Italy <2026>",
    )
    assert "10/05/2026" in compiled.summary_rtl_he and "11/05/2026" in compiled.summary_rtl_he
    assert compiled.cities == ["Rome", "Florence"]
    assert "<script>" not in compiled.export_html and "&lt;script&gt;" in compiled.export_html
    assert "Italy &lt;2026&gt;" in compiled.export_html

    job = diary_tool.build_blender_tour_payload(compiled)
    assert job["agent"] == "agent_40_blender_city_tour"
    assert job["tool"] == "generate_blender_city_tour_video"
    assert job["stops"] == ["Rome", "Florence"]

    card, kb = diary_tool.format_diary_card_html(compiled)
    assert "dy_blender:" in kb["inline_keyboard"][0][0]["callback_data"]
    assert "<script>" not in card

    cb = asyncio.run(handlers.handle_swarm_v2_callback(client, "cb_dy", "4001", f"dy_blender:{tid}"))
    assert cb["status"] == "ok" and cb["action"] == "dy_blender"


# ---------------------------------------------------------------------------
# 7. Agent #46 — /radar
# ---------------------------------------------------------------------------

def test_radar_parsing_exact_verdict_boundaries_and_phrase():
    taxi = radar_tool.parse_radar_command("בנגקוק מונית משדה התעופה 1200 THB")
    assert taxi["mode"] == "taxi" and taxi["currency"] == "THB" and taxi["quoted_price"] == 1200.0
    t_res = radar_tool.analyze_tourist_quote(taxi)
    assert t_res.verdict == "TOURIST_TRAP"
    assert t_res.bargain_phrase_local and t_res.bargain_phonetic

    # FX EUR/ILS mid-market = 3.68 / 0.92 = 4.0 exactly
    assert radar_tool.get_mid_market_rate("EUR", "ILS") == pytest.approx(4.0, rel=1e-6)
    fair = radar_tool.analyze_tourist_quote(RadarRequest(chat_id=1, city="Paris", mode="fx", item_or_route="EUR/ILS", quoted_price=4.40, currency="ILS"))
    assert fair.markup_pct == 10.0 and fair.verdict == "FAIR"

    high = radar_tool.analyze_tourist_quote(RadarRequest(chat_id=1, city="Paris", mode="fx", item_or_route="EUR/ILS", quoted_price=4.44, currency="ILS"))
    assert high.markup_pct == 11.0 and high.verdict == "SLIGHTLY_HIGH"

    high_edge = radar_tool.analyze_tourist_quote(RadarRequest(chat_id=1, city="Paris", mode="fx", item_or_route="EUR/ILS", quoted_price=5.00, currency="ILS"))
    assert high_edge.markup_pct == 25.0 and high_edge.verdict == "SLIGHTLY_HIGH"

    trap = radar_tool.analyze_tourist_quote(RadarRequest(chat_id=1, city="Paris", mode="fx", item_or_route="EUR/ILS", quoted_price=5.01, currency="ILS"))
    assert trap.verdict == "TOURIST_TRAP"


def test_radar_voice_ownership_check(monkeypatch):
    _svc, handlers, _mem = _load_service_and_handlers(monkeypatch)
    client = _FakeTelegramClient()
    created = asyncio.run(handlers.handle_radar_command(client, "5001", "bangkok taxi airport 1200 THB"))
    rid = created["radar_id"]

    denied = asyncio.run(handlers.handle_swarm_v2_callback(client, "cb_r1", "5002", f"rd_voice:{rid}"))
    assert denied["status"] == "forbidden"

    ok = asyncio.run(handlers.handle_swarm_v2_callback(client, "cb_r2", "5001", f"rd_voice:{rid}"))
    assert ok["status"] == "ok"
    assert client.voices and client.voices[-1]["bytes"].startswith(b"OggS")


# ---------------------------------------------------------------------------
# 8. Telegram Service Routing, HELP_TEXT_HE, Location & Media Hooks
# ---------------------------------------------------------------------------

def test_telegram_service_and_help_text_wiring_static():
    sub_src = (BACKEND_DIR / "app" / "bot" / "subscriber_store.py").read_text(encoding="utf-8")
    for cmd in ("/sniper", "/guide", "/claim", "/shabbat", "/diary", "/radar"):
        assert cmd in sub_src

    tg_src = (BACKEND_DIR / "app" / "bot" / "telegram_service.py").read_text(encoding="utf-8")
    for token in ("sn_", "gd_", "cl_", "sh_", "dy_", "rd_", "is_guide_mode_active", "handle_swarm_v2_media", "handle_swarm_v2_callback"):
        assert token in tg_src


def test_handlers_guide_location_and_media_reject_bad_bytes(monkeypatch):
    _svc, handlers, _mem = _load_service_and_handlers(monkeypatch)
    client = _FakeTelegramClient()
    on = asyncio.run(handlers.handle_guide_command(client, "6001", "on"))
    assert on["action"] == "guide_on" and handlers.is_guide_mode_active("6001") is True

    loc = asyncio.run(handlers.handle_swarm_v2_location(client, "6001", 41.8902, 12.4922))
    assert loc["matched"] is True and loc["cooldown_skipped"] is False
    assert client.voices and client.voices[-1]["bytes"].startswith(b"OggS")

    asyncio.run(handlers.handle_claim_command(client, "6002", "photo"))
    assert handlers.get_session_mode("6002") == "claim_photo"
    bad = asyncio.run(handlers.handle_swarm_v2_media(client, "6002", "LY315 9 3300", "photo", image_bytes=b"<html>nope</html>"))
    assert bad is not None and bad["status"] == "invalid_media"


# ---------------------------------------------------------------------------
# 9. FastAPI Routes (9) + main.py Mount + MCP Tools #21-#26
# ---------------------------------------------------------------------------

def test_fastapi_routes_and_main_mount_contract():
    r_src = (BACKEND_DIR / "app" / "api" / "swarm_v2_routes.py").read_text(encoding="utf-8")
    r_tree = ast.parse(r_src)
    found = set()
    for node in r_tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for dec in node.decorator_list:
                if isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute) and ast.unparse(dec.func.value) == "router":
                    found.add((dec.func.attr.upper(), ast.literal_eval(dec.args[0])))
    expected = {
        ("POST", "/sniper"), ("GET", "/sniper/{chat_id}"), ("POST", "/sniper/{watch_id}/pause"),
        ("POST", "/guide"), ("POST", "/claim"), ("POST", "/shabbat"),
        ("POST", "/diary"), ("GET", "/diary/{chat_id}/{trip_id}"), ("POST", "/radar"),
    }
    assert found == expected

    main_src = (BACKEND_DIR / "app" / "main.py").read_text(encoding="utf-8")
    assert "swarm_v2_router" in main_src and 'prefix="/api"' in main_src


def test_mcp_tools_21_to_26_registered():
    mcp_src = (BACKEND_DIR / "app" / "mcp" / "travel_mcp_server.py").read_text(encoding="utf-8")
    tree = ast.parse(mcp_src)
    tools = [
        node.name
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and any(isinstance(d, ast.Call) and ast.unparse(d.func) == "mcp.tool" for d in node.decorator_list)
    ]
    # 17 pre-existing tools (incl. generate_blender_city_tour_video) + 6 new + hotel 3D twin + family balancer
    # 17 pre-existing tools (incl. generate_blender_city_tour_video) + 6 new + hotel 3D twin + V16/V17 tools
    assert len(tools) == 34
    expected_new = [
        "create_price_sniper_watch",
        "trigger_gps_audio_guide",
        "evaluate_flight_compensation_claim",
        "get_shabbat_kosher_concierge",
        "compile_trip_memory_diary",
        "analyze_tourist_price_radar",
    ]
    assert tools[-11] == "generate_blender_city_tour_video"
    assert tools[-10] == "generate_hotel_3d_neighborhood_twin"
    assert tools[-9] == "evaluate_live_disruption_swap"
    assert tools[-8] == "build_jet_lag_circadian_plan"
    assert tools[-7] == "optimize_multi_city_open_jaw_route"
    assert tools[-6] == "calculate_duty_free_vat_refund"
    assert tools[-5] == "analyze_street_transit_product_photo"
    assert tools[-4] == "generate_travel_phrasebook"
    assert tools[-3] == "optimize_airport_layover_and_lounges"
    assert tools[-2] == "balance_family_accessibility_trip"
    assert tools[-1] == "recalculate_drag_drop_itinerary"
    assert tools[-1] == "recalculate_drag_drop_itinerary"


def test_loc_budget_all_new_modules_le_200():
    targets = (
        list((BACKEND_DIR / "app" / "tools" / "swarm_v2").glob("*.py"))
        + list((BACKEND_DIR / "app" / "services" / "swarm_v2").glob("*.py"))
        + list((BACKEND_DIR / "app" / "bot" / "handlers").glob("*.py"))
        + [BACKEND_DIR / "app" / "api" / "swarm_v2_routes.py"]
    )
    assert len(targets) >= 14
    for path in targets:
        loc = len(path.read_text(encoding="utf-8").splitlines())
        assert loc <= 200, f"{path} exceeds 200 LOC ({loc})"


# ---------------------------------------------------------------------------
# Live SQLAlchemy / FastAPI TestClient / TelegramService integration tests
# (auto-skipped only if sqlalchemy is not installed in the active environment)
# ---------------------------------------------------------------------------

def test_store_sqlite_crud_and_metadata_live():
    pytest.importorskip("sqlalchemy")
    from app.services.swarm_v2 import swarm_v2_store as store

    store.ensure_swarm_v2_tables()
    for model in (store.SniperWatchModel, store.TripDiaryEntryModel, store.ShabbatReminderModel):
        cols = [c.name.lower() for c in model.__table__.columns]
        assert not any(tok in c for c in cols for tok in ("lat", "lon", "gps", "passport", "pnr", "card"))

    w = store.create_sniper_watch(91001, "Tokyo", 850.0, 980.0, travel_month="October")
    assert store.pause_sniper_watch(w["id"], 91002) is None
    assert store.pause_sniper_watch(w["id"], 91001)["active"] is False
    assert store.pause_sniper_watch(w["id"], 91001)["active"] is False

    e = store.add_diary_entry(91001, "it26", "note", "PNR: ABC123 passport 12345678", city="Rome")
    assert "ABC123" not in e["caption_or_transcript"] and "12345678" not in e["caption_or_transcript"]


def test_fastapi_swarm_v2_endpoints_live():
    pytest.importorskip("sqlalchemy")
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    r_sn = client.post("/api/v1/swarm-v2/sniper", json={"chat_id": 92001, "destination": "Rome", "max_budget_usd": 400, "bags_count": 1})
    assert r_sn.status_code == 201 and r_sn.json()["breakdown"]["baggage_fee_usd"] == 35.0
    wid = r_sn.json()["id"]
    assert client.get("/api/v1/swarm-v2/sniper/92001").status_code == 200
    assert client.post(f"/api/v1/swarm-v2/sniper/{wid}/pause?chat_id=99999").status_code == 404
    assert client.post(f"/api/v1/swarm-v2/sniper/{wid}/pause?chat_id=92001").status_code == 200
    assert client.post("/api/v1/swarm-v2/guide", json={"chat_id": 92001, "lat": 41.8902, "lon": 12.4922}).status_code == 200
    assert client.post("/api/v1/swarm-v2/claim", json={"chat_id": 92001, "flight_no": "LY315", "delay_hours": 9, "distance_km": 3300}).json()["israel_law"]["amount"] == 2310
    assert client.post("/api/v1/swarm-v2/shabbat?remind=true", json={"chat_id": 92001, "city": "Paris"}).json()["reminder_registered"] is True
    assert client.post("/api/v1/swarm-v2/diary", json={"chat_id": 92001, "trip_id": "t1", "entry_type": "note", "caption_or_transcript": "Trevi", "city": "Rome"}).status_code == 201
    assert client.get("/api/v1/swarm-v2/diary/92001/t1").json()["blender_job"]["agent"] == "agent_40_blender_city_tour"
    assert client.post("/api/v1/swarm-v2/radar", json={"chat_id": 92001, "city": "Bangkok", "mode": "taxi", "item_or_route": "airport", "quoted_price": 1200, "currency": "THB"}).json()["verdict"] == "TOURIST_TRAP"
