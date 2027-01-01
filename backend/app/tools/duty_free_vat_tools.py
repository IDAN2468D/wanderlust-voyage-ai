"""Core VAT refund, Israeli Customs ($200/person) & airport checklist engine (Agent #52)."""

from __future__ import annotations

import logging
import os
import re
from datetime import date
from typing import Any

import httpx

from app.api.vat_tracker_schemas import (
    CustomsStatus, ReceiptVatResult, ShoppingReceiptItem,
    SupportedCurrency, VatTrackerRequest, VatTrackerResponse,
)
from app.tools.vat_rules_data import (
    CUSTOMS_ALLOWANCE_PER_TRAVELER_USD, DEFAULT_RULE, DISCLAIMER_HE,
    OFFLINE_FX_PER_USD, VAT_RULES_BY_COUNTRY, resolve_country_code,
)

logger = logging.getLogger("duty_free_vat_tools")
FRANKFURTER_URL = "https://api.frankfurter.app/latest"
_SUPPORTED_CURS = ("EUR", "USD", "ILS", "JPY", "GBP", "AED", "THB")
_TRIP_LEDGERS: dict[str, dict[str, Any]] = {}


def fetch_fx_rates_sync(allow_live: bool = True, timeout_sec: float = 5.0) -> tuple[dict[str, float], bool]:
    """Return (rates_per_usd, fallback_used). Uses deterministic offline rates on CI/errors."""
    if not allow_live or os.getenv("PYTEST_CURRENT_TEST"):
        return dict(OFFLINE_FX_PER_USD), True
    try:
        with httpx.Client(timeout=timeout_sec) as client:
            resp = client.get(FRANKFURTER_URL, params={"from": "USD", "to": "ILS,EUR,JPY,GBP,AED,THB"})
            resp.raise_for_status()
            raw_rates = (resp.json() or {}).get("rates") or {}
        merged = dict(OFFLINE_FX_PER_USD)
        for cur, val in raw_rates.items():
            if cur in merged and isinstance(val, (int, float)) and val > 0:
                merged[cur] = float(val)
        return merged, False
    except Exception as exc:
        logger.warning("Frankfurter FX fetch failed, using offline fallback: %s", exc)
        return dict(OFFLINE_FX_PER_USD), True


def convert_currency(amount: float, from_cur: str, to_cur: str, rates_per_usd: dict[str, float]) -> float:
    """Convert amount between supported currencies using USD-anchored FX table."""
    src_rate = rates_per_usd.get(from_cur.upper(), OFFLINE_FX_PER_USD.get(from_cur.upper(), 1.0))
    dst_rate = rates_per_usd.get(to_cur.upper(), OFFLINE_FX_PER_USD.get(to_cur.upper(), 1.0))
    return (float(amount) / src_rate) * dst_rate


def classify_customs_status(total_spend_usd: float, allowance_usd: float) -> CustomsStatus:
    """Classify Israeli Customs channel relative to $200/adult allowance."""
    if total_spend_usd > allowance_usd:
        return "RED_CHANNEL_DECLARE"
    if total_spend_usd > allowance_usd * 0.80:
        return "APPROACHING_LIMIT"
    return "GREEN_CHANNEL_SAFE"


def build_airport_checklist(country_codes: list[str], customs_status: CustomsStatus, has_eligible_vat: bool) -> list[str]:
    """Generate actionable Hebrew airport Tax-Free and Ben Gurion customs checklist."""
    items: list[str] = []
    if has_eligible_vat:
        items.extend([
            "הצטיידו בדרכון הפיזי, בכרטיס האשראי המקורי ובפריטים לא משומשים באריזתם.",
            "החתימו את טפסי ה-Tax-Free בעמדת המכס/הקיוסק הדיגיטלי לפני מסירת המזוודות בצ'ק-אין.",
            "הגיעו לשדה התעופה כ-45 דקות מוקדם יותר להחתמת טפסים והימנעות מתורים.",
        ])
        for code in dict.fromkeys(country_codes):
            rule = VAT_RULES_BY_COUNTRY.get(code)
            if rule and rule.vat_refund_available:
                items.append(f"{rule.name_he}: {rule.kiosk_note_he}.")
    else:
        items.append("לא זוהו קבלות זכאיות להחזר מע\"מ — שמרו קבלות לצורך בקרת מכס בנתב\"ג.")

    channel_notes = {
        "RED_CHANNEL_DECLARE": "נתב\"ג — מסלול אדום: סך הקניות עבר את פטור $200 לנוסע; יש להצהיר במכס.",
        "APPROACHING_LIMIT": "נתב\"ג — קרוב לסף הפטור ($200 לאדם): עקבו אחר קניות נוספות לפני החזרה.",
        "GREEN_CHANNEL_SAFE": "נתב\"ג — מסלול ירוק: סך הקניות בטווח הפטור האישי ($200 לנוסע).",
    }
    items.append(channel_notes[customs_status])
    return items


def calculate_vat_and_customs(
    request: VatTrackerRequest,
    fx_rates: dict[str, float] | None = None,
    allow_live_fx: bool = True,
) -> VatTrackerResponse:
    """Compute per-receipt VAT eligibility, net ILS refund, and Israeli Customs status."""
    rates, fallback_used = (fx_rates, True) if fx_rates is not None else fetch_fx_rates_sync(allow_live=allow_live_fx)
    results: list[ReceiptVatResult] = []
    total_usd = total_ils = total_refund_ils = 0.0
    seen_codes: list[str] = []

    for item in request.receipts:
        code = item.country_code.upper()
        seen_codes.append(code)
        rule = VAT_RULES_BY_COUNTRY.get(code, DEFAULT_RULE)
        amount_usd = round(convert_currency(item.amount_local, item.currency, "USD", rates), 2)
        amount_ils = round(convert_currency(item.amount_local, item.currency, "ILS", rates), 2)
        comparable_amt = convert_currency(item.amount_local, item.currency, rule.threshold_currency, rates)
        eligible = bool(rule.vat_refund_available and comparable_amt >= rule.min_threshold_local)
        net_refund_ils = round(amount_ils * rule.net_refund_factor, 2) if eligible else 0.0

        if not rule.vat_refund_available:
            note = rule.operator_note_he
        elif eligible:
            note = f"זכאי להחזר ({rule.vat_rate_pct:.1f}% מע\"מ) · {rule.operator_note_he}"
        else:
            note = f"מתחת לסף המינימום ({rule.min_threshold_local:g} {rule.threshold_currency}) · {rule.operator_note_he}"

        results.append(ReceiptVatResult(
            merchant=item.merchant, country_code=code, amount_usd=amount_usd, amount_ils=amount_ils,
            vat_eligible=eligible, min_threshold_local=rule.min_threshold_local,
            estimated_net_refund_ils=net_refund_ils, operator_note_he=note,
        ))
        total_usd += amount_usd
        total_ils += amount_ils
        total_refund_ils += net_refund_ils

    allowance_usd = round(request.travelers_count * CUSTOMS_ALLOWANCE_PER_TRAVELER_USD, 2)
    total_usd, total_ils, total_refund_ils = round(total_usd, 2), round(total_ils, 2), round(total_refund_ils, 2)
    status = classify_customs_status(total_usd, allowance_usd)
    return VatTrackerResponse(
        trip_id=request.trip_id, total_spend_usd=total_usd, total_spend_ils=total_ils,
        customs_allowance_usd=allowance_usd, customs_status=status,
        total_estimated_vat_refund_ils=total_refund_ils, receipt_results=results,
        airport_checklist_he=build_airport_checklist(seen_codes, status, any(r.vat_eligible for r in results)),
        disclaimer_he=DISCLAIMER_HE, fallback_used=fallback_used,
    )


def save_trip_ledger(trip_id: str, receipts: list[ShoppingReceiptItem], travelers_count: int = 1) -> VatTrackerResponse:
    """Persist privacy-safe receipt totals in RAM and return updated calculation."""
    _TRIP_LEDGERS[trip_id] = {"travelers_count": travelers_count, "receipts": list(receipts)}
    return calculate_vat_and_customs(VatTrackerRequest(trip_id=trip_id, travelers_count=travelers_count, receipts=receipts))


def append_trip_receipt(trip_id: str, receipt: ShoppingReceiptItem, travelers_count: int | None = None) -> VatTrackerResponse:
    """Append a single receipt to a trip's in-memory ledger and recalculate."""
    entry = _TRIP_LEDGERS.get(trip_id) or {"travelers_count": travelers_count or 1, "receipts": []}
    count = travelers_count if travelers_count is not None else int(entry["travelers_count"])
    return save_trip_ledger(trip_id, list(entry["receipts"])[-49:] + [receipt], count)


def get_trip_ledger_response(trip_id: str) -> VatTrackerResponse | None:
    """Return calculated summary for a stored trip_id, or None if not found."""
    entry = _TRIP_LEDGERS.get(trip_id)
    if not entry or not entry["receipts"]:
        return None
    return calculate_vat_and_customs(
        VatTrackerRequest(trip_id=trip_id, travelers_count=int(entry["travelers_count"]), receipts=entry["receipts"])
    )


def clear_trip_ledger(trip_id: str) -> bool:
    """Remove a trip's in-memory VAT ledger."""
    return _TRIP_LEDGERS.pop(trip_id, None) is not None


def build_receipt_from_vision_scan(scan_res: dict[str, Any], country_code: str | None = None) -> ShoppingReceiptItem:
    """Convert an Agent #36 /receipt Vision scan dict into a privacy-safe ShoppingReceiptItem."""
    cur_raw = str(scan_res.get("original_currency") or "EUR").upper()
    currency: SupportedCurrency = cur_raw if cur_raw in _SUPPORTED_CURS else "USD"  # type: ignore[assignment]
    raw_date = str(scan_res.get("receipt_date") or "").strip()
    purchase_date = raw_date if re.match(r"^\d{2}/\d{2}/\d{4}$", raw_date) else date.today().strftime("%d/%m/%Y")
    inferred_cc = country_code or {"JPY": "JP", "GBP": "GB", "AED": "AE", "THB": "TH", "ILS": "IL", "USD": "US"}.get(currency, "IT")
    merchant = str(scan_res.get("merchant_name") or "Retail Merchant").strip()[:100] or "Retail Merchant"
    return ShoppingReceiptItem(
        merchant=merchant, country_code=resolve_country_code(inferred_cc),
        amount_local=round(max(0.01, float(scan_res.get("total") or 0.01)), 2),
        currency=currency, purchase_date=purchase_date, category="fashion",
    )


def summarize_vat_for_orchestrator(destination: str, estimated_spend_usd: float = 350.0, travelers: int = 1) -> dict[str, Any]:
    """Lightweight SSE telemetry helper for [STAGE: VAT_CUSTOMS_TRACKER]."""
    code = resolve_country_code(destination)
    sample = ShoppingReceiptItem(
        merchant=f"Shopping ({destination})"[:100], country_code=code if code != "XX" else "IT",
        amount_local=round(max(10.0, float(estimated_spend_usd)), 2), currency="USD",
        purchase_date=date.today().strftime("%d/%m/%Y"), category="fashion",
    )
    resp = calculate_vat_and_customs(
        VatTrackerRequest(trip_id="orchestrator-preview", travelers_count=max(1, min(10, travelers)), receipts=[sample]),
        allow_live_fx=False,
    )
    return {
        "stage": "VAT_CUSTOMS_TRACKER",
        "customs_status": resp.customs_status,
        "total_estimated_vat_refund_ils": resp.total_estimated_vat_refund_ils,
        "customs_allowance_usd": resp.customs_allowance_usd,
    }
