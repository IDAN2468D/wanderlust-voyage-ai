"""Offline deterministic test suite for Aircraft & Smart Seat Intelligence (Agent #58)."""

from __future__ import annotations

import ast
import asyncio
import importlib
import importlib.util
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

from app.api.aircraft_seat_schemas import SeatAdvisorRequest  # noqa: E402
from app.tools.aircraft_seat_tools import (  # noqa: E402
    build_seat_advisor_sse_event,
    format_seat_advisor_sse,
    list_supported_fleet,
    recommend_aircraft_seats,
    resolve_aircraft_key,
)


def _load_handler_offline(monkeypatch: pytest.MonkeyPatch):
    """Import aircraft_seat_handler cleanly even when sqlalchemy is absent."""
    if importlib.util.find_spec("sqlalchemy") is not None:
        return importlib.import_module("app.bot.handlers.aircraft_seat_handler")
    bot_pkg = types.ModuleType("app.bot")
    bot_pkg.__path__ = [str(BACKEND_DIR / "app" / "bot")]
    handlers_pkg = types.ModuleType("app.bot.handlers")
    handlers_pkg.__path__ = [str(BACKEND_DIR / "app" / "bot" / "handlers")]
    monkeypatch.setitem(sys.modules, "app.bot", bot_pkg)
    monkeypatch.setitem(sys.modules, "app.bot.handlers", handlers_pkg)
    sys.modules.pop("app.bot.handlers.aircraft_seat_handler", None)
    return importlib.import_module("app.bot.handlers.aircraft_seat_handler")


class _FakeTelegramClient:
    def __init__(self) -> None:
        self.messages: list[dict[str, Any]] = []

    async def send_message(self, chat_id: Any, text: str, **_: Any) -> dict[str, Any]:
        rec = {"chat_id": str(chat_id), "text": text}
        self.messages.append(rec)
        return {"ok": True, **rec}


def test_el_al_ly001_787_9_quiet_sleep():
    req = SeatAdvisorRequest(aircraft_or_flight="LY001", priority="quiet_sleep")
    res = recommend_aircraft_seats(req)
    assert res.aircraft_model == "Boeing 787-9 Dreamliner"
    assert res.cabin_layout == "3-3-3"
    assert res.has_wifi is True
    assert "USB-A" in res.power_outlets
    assert res.fallback_used is False
    assert len(res.best_seats) >= 2 and all(z.verdict == "BEST_PICK" for z in res.best_seats)
    assert len(res.avoid_seats) >= 2 and all(z.verdict == "AVOID" for z in res.avoid_seats)
    assert "צ'ק-אין" in res.disclaimer_he


def test_wizz_a321neo_legroom_and_ryanair_737_fast_exit():
    wizz = recommend_aircraft_seats(SeatAdvisorRequest(aircraft_or_flight="W6", priority="legroom"))
    assert wizz.aircraft_model == "Airbus A321neo"
    assert wizz.cabin_layout == "3-3"
    assert wizz.has_wifi is False
    assert any("Row 18" in z.rows_label for z in wizz.best_seats)

    ryan = recommend_aircraft_seats(SeatAdvisorRequest(aircraft_or_flight="FR123", priority="fast_exit"))
    assert ryan.aircraft_model == "Boeing 737-800"
    assert ryan.cabin_layout == "3-3"
    assert any("Rows 1-3" in z.rows_label for z in ryan.best_seats)


def test_widebody_a350_777_a320_and_all_priorities():
    a350 = recommend_aircraft_seats(SeatAdvisorRequest(aircraft_or_flight="A350-900", priority="window_view"))
    assert a350.cabin_layout == "3-3-3" and a350.has_wifi is True
    b777 = recommend_aircraft_seats(SeatAdvisorRequest(aircraft_or_flight="EK 777-300ER", priority="couple_two_seater"))
    assert b777.cabin_layout == "3-4-3" and b777.has_wifi is True
    a320 = recommend_aircraft_seats(SeatAdvisorRequest(aircraft_or_flight="U2 456", priority="quiet_sleep"))
    assert a320.aircraft_model == "Airbus A320"
    assert resolve_aircraft_key("LY315") == ("737-800", False)
    assert len(list_supported_fleet()) == 6


def test_unknown_aircraft_deterministic_fallback():
    res = recommend_aircraft_seats(SeatAdvisorRequest(aircraft_or_flight="ZZ999 UNKNOWN"))
    assert res.fallback_used is True
    assert "ZZ999 UNKNOWN" in res.aircraft_model
    assert len(res.best_seats) >= 2
    assert len(res.avoid_seats) >= 2


def test_pydantic_extra_forbid_and_dmy_date_validation():
    with pytest.raises(ValidationError):
        SeatAdvisorRequest(aircraft_or_flight="LY001", unexpected_field="nope")  # type: ignore[call-arg]

    valid = SeatAdvisorRequest(aircraft_or_flight="LY001", travel_date="15/07/2027")
    assert valid.travel_date == "15/07/2027"

    with pytest.raises(ValidationError):
        SeatAdvisorRequest(aircraft_or_flight="LY001", travel_date="2027-07-15")

    with pytest.raises(ValidationError):
        SeatAdvisorRequest(aircraft_or_flight="LY001", travel_date="31/02/2027")


def test_sun_side_directions_and_sse_telemetry():
    west = recommend_aircraft_seats(SeatAdvisorRequest(aircraft_or_flight="LY001", direction="westbound_europe_us"))
    east = recommend_aircraft_seats(SeatAdvisorRequest(aircraft_or_flight="LY081", direction="eastbound_asia"))
    short = recommend_aircraft_seats(SeatAdvisorRequest(aircraft_or_flight="FR123", direction="short_haul"))
    assert west.recommended_side_he != east.recommended_side_he
    assert "תל אביב" in short.recommended_side_he

    evt = build_seat_advisor_sse_event(west)
    assert evt == {"stage": "AIRCRAFT_SEATS", "aircraft_model": "Boeing 787-9 Dreamliner"}
    sse_line = format_seat_advisor_sse(west)
    assert sse_line.startswith("data: [STAGE: AIRCRAFT_SEATS] ")


def test_telegram_seats_command_and_hebrew_aliases(monkeypatch: pytest.MonkeyPatch):
    handler = _load_handler_offline(monkeypatch)
    assert handler.parse_seats_args("") is None
    assert handler.parse_seats_args("W6 רגליים") == ("W6", "legroom", "westbound_europe_us")
    assert handler.parse_seats_args("LY001 east") == ("LY001", "quiet_sleep", "eastbound_asia")

    client = _FakeTelegramClient()
    usage = asyncio.run(handler.handle_seats_command(client, 12345, ""))
    assert usage["status"] == "usage" and "/seats LY001" in client.messages[-1]["text"]

    ok = asyncio.run(handler.handle_seats_command(client, 12345, "LY001 legroom"))
    assert ok["status"] == "ok"
    assert ok["aircraft_model"] == "Boeing 787-9 Dreamliner"
    msg = client.messages[-1]["text"]
    assert "<code>Rows" in msg or "<code>Row" in msg
    assert "Wi-Fi" in msg and "צ'ק-אין" in msg


def test_fastapi_routes_and_sse_stream():
    fastapi = pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient
    from app.api.aircraft_seat_routes import router

    app = fastapi.FastAPI()
    app.include_router(router, prefix="/api")
    client = TestClient(app)

    r_ok = client.post("/api/v1/flights/seat-advisor", json={"aircraft_or_flight": "LY001", "priority": "quiet_sleep"})
    assert r_ok.status_code == 200
    body = r_ok.json()
    assert body["aircraft_model"] == "Boeing 787-9 Dreamliner" and body["has_wifi"] is True

    r_extra = client.post("/api/v1/flights/seat-advisor", json={"aircraft_or_flight": "LY001", "extra": 1})
    assert r_extra.status_code == 422

    r_fleet = client.get("/api/v1/flights/seat-advisor/fleet")
    assert r_fleet.status_code == 200 and r_fleet.json()["count"] == 6

    r_stream = client.post("/api/v1/flights/seat-advisor/stream", json={"aircraft_or_flight": "W6", "priority": "legroom"})
    assert r_stream.status_code == 200
    assert "[STAGE: AIRCRAFT_SEATS]" in r_stream.text
    assert "Airbus A321neo" in r_stream.text
    assert "data: [DONE]" in r_stream.text


def test_mcp_tool_38_and_agent_58_registered():
    agents_data = json.loads((REPO_ROOT / ".agents" / "agents.json").read_text(encoding="utf-8"))
    names = [a["name"] for a in agents_data["agents"]]
    assert "aircraft-seat-specialist" in names

    mcp_src = (BACKEND_DIR / "app" / "mcp" / "travel_mcp_server.py").read_text(encoding="utf-8")
    tree = ast.parse(mcp_src)
    tools = [
        node.name
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and any(isinstance(d, ast.Call) and ast.unparse(d.func) == "mcp.tool" for d in node.decorator_list)
    ]
    assert "recommend_aircraft_seats" in tools
    assert tools[-1] == "recommend_aircraft_seats"

    # Also verify offline callable wrapper works cleanly
    from app.api.aircraft_seat_schemas import SeatAdvisorRequest as _Req
    from app.tools.aircraft_seat_tools import recommend_aircraft_seats as _rec

    dumped = json.dumps(_rec(_Req(aircraft_or_flight="787-9")).model_dump(), ensure_ascii=False)
    assert "Boeing 787-9 Dreamliner" in dumped


def test_loc_budgets_all_new_files():
    budgets = {
        BACKEND_DIR / "app" / "api" / "aircraft_seat_schemas.py": 90,
        BACKEND_DIR / "app" / "tools" / "aircraft_cabin_data.py": 180,
        BACKEND_DIR / "app" / "tools" / "aircraft_seat_tools.py": 200,
        BACKEND_DIR / "app" / "api" / "aircraft_seat_routes.py": 140,
        BACKEND_DIR / "app" / "bot" / "handlers" / "aircraft_seat_handler.py": 135,
        REPO_ROOT / "frontend" / "lib" / "schemas" / "aircraftSeatSchemas.ts": 200,
        REPO_ROOT / "frontend" / "app" / "api" / "flights" / "seat-advisor" / "route.ts": 200,
        REPO_ROOT / "frontend" / "components" / "track-h" / "AircraftSeatCard.tsx": 195,
    }
    for path, limit in budgets.items():
        loc = len(path.read_text(encoding="utf-8").splitlines())
        assert loc <= limit, f"{path.name} has {loc} LOC (limit {limit})"
