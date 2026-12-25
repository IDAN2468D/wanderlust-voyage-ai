"""Unit and API tests for Agent #34 — Proactive Visa & Passport Entry Compliance."""
from datetime import date, timedelta

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.visa_routes import router as visa_router
from app.api.visa_schemas import VisaCheckRequest
from app.tools.visa_compliance_tools import (
    add_months, check_visa_compliance_summary, convert_fee_usd,
    evaluate_visa_compliance, format_visa_telegram_message, resolve_destination_country,
)
from app.tools.visa_rules_data import COUNTRY_RULES


def _make_client() -> TestClient:
    app = FastAPI()
    app.include_router(visa_router, prefix="/api")
    return TestClient(app)


def test_ruleset_covers_top_40_plus_destinations():
    assert len(COUNTRY_RULES) >= 40
    for code in ("US", "FR", "GB", "JP", "TH", "AE", "IT", "ES", "GR", "AU", "IN", "VN"):
        assert code in COUNTRY_RULES


def test_add_months_handles_month_end_and_leap_year():
    assert add_months(date(2026, 8, 31), 6) == date(2027, 2, 28)
    assert add_months(date(2027, 8, 31), 6) == date(2028, 2, 29)
    assert add_months(date(2026, 1, 15), 3) == date(2026, 4, 15)


def test_hebrew_and_english_city_normalization():
    cases = {
        "טוקיו": "JP", "Tokyo": "JP", "פריז": "FR", "Paris, France": "FR",
        "בנגקוק": "TH", "דובאי": "AE", "לונדון": "GB", "ניו יורק": "US",
        "סנטוריני": "GR", "באלי": "ID", "AtlantisUnknownXYZ": None,
    }
    for raw, expected in cases.items():
        assert resolve_destination_country(raw) == expected


@pytest.mark.parametrize("dest", ["Thailand", "UAE"])
def test_six_month_rule_failure_critical(dest):
    res = evaluate_visa_compliance({
        "nationalities": ["IL"], "passport_expiry_date": date(2027, 2, 10),
        "destinations": [dest], "departure_date": date(2026, 10, 1),
        "return_date": date(2026, 10, 10), "currency": "ILS",
    })
    item = res.items[0]
    assert item.status == "passport_invalid"
    assert item.severity == "critical"
    assert item.passport_valid is False
    assert item.required_min_expiry_date == "10/04/2027"
    assert item.provided_expiry_date == "10/02/2027"
    assert res.has_critical_issue is True


def test_schengen_three_month_rule():
    return_dt = date(2026, 7, 1)
    fail_res = evaluate_visa_compliance({
        "nationalities": ["IL"], "passport_expiry_date": date(2026, 9, 1),
        "destinations": ["פריז"], "return_date": return_dt,
    })
    assert fail_res.items[0].status == "passport_invalid"
    assert fail_res.items[0].required_min_expiry_date == "01/10/2026"

    ok_res = evaluate_visa_compliance({
        "nationalities": ["IL"], "passport_expiry_date": date(2026, 11, 1),
        "destinations": ["Paris"], "return_date": return_dt, "currency": "ILS",
    })
    assert ok_res.items[0].passport_valid is True
    assert ok_res.items[0].status == "eta_required"
    assert "ETIAS" in ok_res.items[0].program_name
    assert ok_res.items[0].fee.ils > 0


def test_dual_passport_optimization_il_eu_for_france_and_us():
    res = evaluate_visa_compliance({
        "nationalities": ["IL", "EU"], "destinations": ["France", "United States"],
        "departure_date": date.today() + timedelta(days=60),
        "return_date": date.today() + timedelta(days=70), "currency": "ILS",
    })
    fr_item, us_item = res.items
    assert fr_item.selected_passport == "EU"
    assert fr_item.status == "visa_free"
    assert fr_item.fee.usd == 0.0
    assert fr_item.alternate_passport_note_he and "EU" in fr_item.alternate_passport_note_he
    assert us_item.selected_passport in ("IL", "EU")
    assert us_item.status == "eta_required" and "ESTA" in us_item.program_name
    assert us_item.fee.usd == 21.0 and us_item.fee.ils > 0


def test_multi_currency_fee_conversion():
    fx = {"USD": 1.0, "EUR": 0.92, "ILS": 3.70}
    assert convert_fee_usd(21.0, "ILS", fx).ils == 77.7
    assert "₪" in convert_fee_usd(21.0, "ILS", fx).display_formatted
    assert convert_fee_usd(21.0, "EUR", fx).eur == 19.32
    assert "€" in convert_fee_usd(21.0, "EUR", fx).display_formatted
    assert "$" in convert_fee_usd(21.0, "USD", fx).display_formatted


def test_offline_fallback_and_privacy_schema():
    res = evaluate_visa_compliance({"nationalities": ["IL"], "destinations": ["MysteryIsland99"]})
    assert res.fallback_used is True
    assert res.items[0].source_mode == "fallback_default"
    assert res.last_verified_date and "official" in res.disclaimer_en.lower()
    assert res.privacy_notice_he
    fields = set(VisaCheckRequest.model_fields.keys())
    assert not ({"passport_number", "document_number", "national_id"} & fields)


def test_summary_wrapper_and_telegram_formatter():
    summary = check_visa_compliance_summary(destination="יפן", nationality="IL", currency="ILS")
    assert summary["items"][0]["country_code"] == "JP"
    assert summary["items"][0]["status"] == "visa_free"
    res = evaluate_visa_compliance({"nationalities": ["IL"], "destinations": ["Japan"]})
    msg = format_visa_telegram_message(res)
    assert "יפן" in msg and "https://vjw-lp.digital.go.jp/en/" in msg and res.last_verified_date in msg


def test_fastapi_visa_check_endpoint():
    client = _make_client()
    r = client.post("/api/v1/compliance/visa-check", json={
        "nationalities": ["IL"], "passport_expiry_date": "2027-01-01",
        "destinations": ["טוקיו", "בנגקוק"], "departure_date": "2026-10-01",
        "return_date": "2026-10-15", "currency": "ILS",
    })
    assert r.status_code == 200
    body = r.json()
    assert [i["country_code"] for i in body["items"]] == ["JP", "TH"]
    assert body["items"][1]["status"] == "passport_invalid"
    assert body["items"][1]["required_min_expiry_date"] == "15/04/2027"
    bad = client.post("/api/v1/compliance/visa-check", json={
        "destinations": ["Paris"], "departure_date": "2026-10-10", "return_date": "2026-10-01",
    })
    assert bad.status_code == 422
    meta = client.get("/api/v1/compliance/visa-rules/meta")
    assert meta.status_code == 200 and meta.json()["destinations_count"] >= 40
