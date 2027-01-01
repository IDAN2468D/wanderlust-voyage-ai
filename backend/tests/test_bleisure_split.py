"""Deterministic offline test suite for Bleisure Corporate Policy & Per-Diem Splitter (Agent #57)."""

from __future__ import annotations

import ast
import asyncio
import csv
import importlib.util
import io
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

from app.api.bleisure_schemas import BleisureExpenseItem, BleisureSplitRequest
from app.tools.bleisure_expense_tools import (
    BLEISURE_DISCLAIMER_HE,
    evaluate_bleisure_split,
    export_bleisure_csv,
    sanitize_csv_cell,
    sanitize_download_filename,
)


def _load_bleisure_handler():
    """Load bleisure_handler.py directly without triggering app.bot.__init__ (sqlalchemy)."""
    path = BACKEND_DIR / "app" / "bot" / "handlers" / "bleisure_handler.py"
    spec = importlib.util.spec_from_file_location("bleisure_handler_offline", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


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


def test_hotel_cap_and_weekend_personal_split():
    req = BleisureSplitRequest(
        trip_name="Madrid Summit + Weekend",
        daily_per_diem_ils=320.0,
        max_hotel_night_ils=900.0,
        items=[
            BleisureExpenseItem(date_str="15/06/2027", category="hotel", description="Conference Hotel", amount_ils=1100.0, is_work_day=True),
            BleisureExpenseItem(date_str="18/06/2027", category="hotel", description="Weekend Personal Hotel", amount_ils=700.0, is_work_day=False),
        ],
    )
    res = evaluate_bleisure_split(req)
    assert res.items[0].reimbursable_ils == 900.0
    assert res.items[0].personal_ils == 200.0
    assert res.items[0].policy_status == "CAPPED_PARTIAL"
    assert res.items[1].reimbursable_ils == 0.0
    assert res.items[1].personal_ils == 700.0
    assert res.items[1].policy_status == "PERSONAL_ONLY"
    assert res.policy_violations_count == 1
    assert res.total_reimbursable_ils == 900.0
    assert res.total_personal_ils == 900.0
    assert res.total_trip_ils == 1800.0
    assert "רואה חשבון" in res.disclaimer_he or "CPA" in res.disclaimer_he


def test_meal_cap_compliant_items_and_sum_invariant():
    req = BleisureSplitRequest(
        trip_name="London Workshop",
        daily_per_diem_ils=300.0,
        max_hotel_night_ils=850.0,
        items=[
            BleisureExpenseItem(date_str="10/07/2027", category="flight", description="TLV-LHR Round Trip", amount_ils=2345.67, is_work_day=True),
            BleisureExpenseItem(date_str="10/07/2027", category="ground_transit", description="Heathrow Express", amount_ils=111.11, is_work_day=True),
            BleisureExpenseItem(date_str="11/07/2027", category="meal", description="Team Dinner", amount_ils=433.33, is_work_day=True),
            BleisureExpenseItem(date_str="11/07/2027", category="meal", description="Working Lunch", amount_ils=145.25, is_work_day=True),
            BleisureExpenseItem(date_str="12/07/2027", category="leisure", description="West End Show", amount_ils=520.99, is_work_day=True),
        ],
    )
    res = evaluate_bleisure_split(req)
    assert res.items[0].policy_status == "COMPLIANT"
    assert res.items[1].policy_status == "COMPLIANT"
    assert res.items[2].policy_status == "CAPPED_PARTIAL"
    assert res.items[3].policy_status == "COMPLIANT"
    assert res.items[4].policy_status == "PERSONAL_ONLY"
    assert res.policy_violations_count == 1
    for req_item, out_item in zip(req.items, res.items):
        assert abs((out_item.reimbursable_ils + out_item.personal_ils) - req_item.amount_ils) < 0.01
    assert abs((res.total_reimbursable_ils + res.total_personal_ils) - res.total_trip_ils) < 0.01


def test_schemas_forbid_extra_fields_and_invalid_dates():
    with pytest.raises(ValidationError):
        BleisureExpenseItem(date_str="15/06/2027", category="meal", description="Lunch", amount_ils=100.0, extra_field="boom")  # type: ignore[call-arg]
    with pytest.raises(ValidationError):
        BleisureSplitRequest(trip_name="Trip", items=[{"date_str": "15/06/2027", "category": "meal", "description": "Lunch", "amount_ils": 100.0}], unexpected=1)  # type: ignore[call-arg]
    for bad_date in ("31/02/2027", "99/99/2027", "2027-06-15", "1/6/2027"):
        with pytest.raises(ValidationError):
            BleisureExpenseItem(date_str=bad_date, category="meal", description="Lunch", amount_ils=50.0)


def test_csv_utf8_bom_and_formula_injection_guard():
    assert sanitize_csv_cell("=CMD|'/C calc'!A0").startswith("'=")
    assert sanitize_csv_cell("+SUM(A1:A2)").startswith("'+")
    assert sanitize_csv_cell("-2+3").startswith("'-")
    assert sanitize_csv_cell("@HYPERLINK(1)").startswith("'@")
    assert sanitize_csv_cell("  =1+1").startswith("'  =")
    assert sanitize_csv_cell("Hotel Madrid") == "Hotel Madrid"
    assert sanitize_download_filename('Trip\r\n"evil".csv') == "trip-evil-csv-expense-split.csv"

    req = BleisureSplitRequest(
        trip_name="=EVIL_TRIP",
        items=[
            BleisureExpenseItem(date_str="15/06/2027", category="hotel", description="=CMD|'calc'!A0", amount_ils=1100.0, is_work_day=True),
            BleisureExpenseItem(date_str="16/06/2027", category="meal", description="+1+2 Hebrew ארוחה", amount_ils=250.0, is_work_day=True),
            BleisureExpenseItem(date_str="17/06/2027", category="leisure", description="@SUM(A1)", amount_ils=180.0, is_work_day=False),
        ],
    )
    csv_bytes = export_bleisure_csv(evaluate_bleisure_split(req))
    assert csv_bytes.startswith(b"\xef\xbb\xbf")
    rows = list(csv.reader(io.StringIO(csv_bytes.decode("utf-8-sig"))))
    assert rows[1][2] == "'=CMD|'calc'!A0"
    assert rows[2][2] == "'+1+2 Hebrew ארוחה"
    assert rows[3][2] == "'@SUM(A1)"
    assert rows[4][2] == "'=EVIL_TRIP"
    assert "ארוחה" in csv_bytes.decode("utf-8-sig")
    assert BLEISURE_DISCLAIMER_HE in rows[4][-1]


def test_telegram_bleisure_handler_and_html_escape():
    handler = _load_bleisure_handler()
    client = _FakeTelegramClient()
    res = asyncio.run(handler.handle_bleisure_command(client, "12345", "כנס מדריד <script>"))
    assert res["status"] == "ok"
    assert len(client.messages) == 1
    assert len(client.docs) == 1
    msg = client.messages[0]["text"]
    assert "<script>" not in msg and "&lt;script&gt;" in msg
    assert "CPA" in msg or "רואה חשבון" in msg
    assert "<span" not in msg  # Telegram HTML disallows <span>
    assert client.docs[0]["bytes"].startswith(b"\xef\xbb\xbf")
    assert client.docs[0]["filename"].endswith(".csv")

    rendered = handler.render_bleisure_summary_html(
        evaluate_bleisure_split(
            BleisureSplitRequest(
                trip_name="Test Trip",
                items=[BleisureExpenseItem(date_str="15/06/2027", category="hotel", description="Hotel Night", amount_ils=1000.0, is_work_day=True)],
            )
        )
    )
    assert "₪" in rendered


def test_telegram_service_registers_bleisure_route():
    src = (BACKEND_DIR / "app" / "bot" / "telegram_service.py").read_text(encoding="utf-8")
    assert 'cmd == "/bleisure"' in src
    assert "handle_bleisure_command" in src


def test_mcp_tool_37_executes_offline():
    from app.mcp.travel_mcp_server import split_bleisure_corporate_expenses

    raw = split_bleisure_corporate_expenses(
        trip_name="Berlin Conf",
        daily_per_diem_ils=320.0,
        max_hotel_night_ils=900.0,
        items=[
            {"date_str": "20/09/2027", "category": "hotel", "description": "Expo Hotel", "amount_ils": 1100.0, "is_work_day": True},
            {"date_str": "22/09/2027", "category": "hotel", "description": "Weekend Stay", "amount_ils": 700.0, "is_work_day": False},
        ],
    )
    data = json.loads(raw)
    assert data["total_reimbursable_ils"] == 900.0
    assert data["total_personal_ils"] == 900.0
    assert data["policy_violations_count"] == 1


def test_fastapi_bleisure_routes_and_sse_stage():
    pytest.importorskip("fastapi")
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.api.bleisure_routes import router as bleisure_router

    app = FastAPI()
    app.include_router(bleisure_router, prefix="/api")
    client = TestClient(app)

    payload = {
        "trip_name": "Paris Summit",
        "daily_per_diem_ils": 320.0,
        "max_hotel_night_ils": 900.0,
        "items": [
            {"date_str": "15/06/2027", "category": "hotel", "description": "Work Night", "amount_ils": 1100.0, "is_work_day": True},
            {"date_str": "18/06/2027", "category": "hotel", "description": "Weekend Night", "amount_ils": 700.0, "is_work_day": False},
        ],
    }
    r_json = client.post("/api/v1/business/bleisure-split", json=payload)
    assert r_json.status_code == 200
    assert r_json.json()["total_reimbursable_ils"] == 900.0
    assert r_json.json()["total_personal_ils"] == 900.0

    r_sse = client.post("/api/v1/business/bleisure-split?stream=true", json=payload)
    assert r_sse.status_code == 200
    assert "text/event-stream" in r_sse.headers["content-type"]
    assert "[STAGE: BLEISURE_SPLIT]" in r_sse.text
    assert '"total_reimbursable_ils": 900.0' in r_sse.text

    r_csv = client.post("/api/v1/business/bleisure-split/csv", json=payload)
    assert r_csv.status_code == 200
    assert r_csv.content.startswith(b"\xef\xbb\xbf")
    assert "text/csv" in r_csv.headers["content-type"]


def test_agent_57_registered_and_loc_budget_le_200():
    agents_doc = json.loads((REPO_ROOT / ".agents" / "agents.json").read_text(encoding="utf-8"))
    match = [a for a in agents_doc["agents"] if a["name"] == "bleisure-per-diem-split-specialist"]
    assert len(match) == 1
    assert match[0]["stage"] == "[STAGE: BLEISURE_SPLIT]"

    new_files = [
        BACKEND_DIR / "app" / "api" / "bleisure_schemas.py",
        BACKEND_DIR / "app" / "tools" / "bleisure_expense_tools.py",
        BACKEND_DIR / "app" / "api" / "bleisure_routes.py",
        BACKEND_DIR / "app" / "bot" / "handlers" / "bleisure_handler.py",
        REPO_ROOT / "frontend" / "lib" / "schemas" / "bleisureSchemas.ts",
        REPO_ROOT / "frontend" / "app" / "api" / "business" / "bleisure-split" / "route.ts",
        REPO_ROOT / "frontend" / "app" / "api" / "business" / "bleisure-split" / "csv" / "route.ts",
        REPO_ROOT / "frontend" / "components" / "track-h" / "BleisureExpenseCard.tsx",
    ]
    for path in new_files:
        loc = len(path.read_text(encoding="utf-8").splitlines())
        assert loc <= 200, f"{path} exceeds 200 LOC ({loc})"

    main_src = (BACKEND_DIR / "app" / "main.py").read_text(encoding="utf-8")
    assert "bleisure_router" in main_src
    ast.parse((BACKEND_DIR / "app" / "api" / "bleisure_routes.py").read_text(encoding="utf-8"))
