"""Core engine for Bleisure Corporate Policy & Per-Diem Expense Splitter (Agent #57)."""

from __future__ import annotations

import csv
import io
import re
from typing import Any

from app.api.bleisure_schemas import (
    BleisureExpenseItem,
    BleisureSplitItemResult,
    BleisureSplitRequest,
    BleisureSplitResponse,
    PolicyStatus,
)

OFFLINE_ILS_PER_USD = 3.70
OFFLINE_ILS_PER_EUR = 4.00
BLEISURE_DISCLAIMER_HE = (
    "המידע והדוח הינם לצורך ארגון פנימי ומידע כללי בלבד, ואינם מהווים ייעוץ מס, "
    "ייעוץ חשבונאי או חוות דעת של רואה חשבון (CPA). יש לאמת תקרות החזר והוצאות מוכרות "
    "מול מחלקת הכספים הארגונית ורואה חשבון מוסמך."
)
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")
_CATEGORY_LABELS_HE = {
    "flight": "טיסה",
    "hotel": "מלון",
    "meal": "ארוחה",
    "ground_transit": "תחבורה קרקעית",
    "leisure": "פנאי/אישי",
}


def _to_agorot(amount: float) -> int:
    return int(round(float(amount) * 100))


def _from_agorot(agorot: int) -> float:
    return round(agorot / 100.0, 2)


def sanitize_csv_cell(value: Any) -> str:
    """Neutralize Excel/Sheets CSV formula injection (=, +, -, @, tab, CR)."""
    text = str(value if value is not None else "")
    if text and (text[0] in _FORMULA_PREFIXES or text.lstrip()[:1] in _FORMULA_PREFIXES):
        return f"'{text}"
    return text


def sanitize_download_filename(name: str) -> str:
    """Return a safe ASCII CSV download filename free of header-injection chars."""
    slug = re.sub(r"[^A-Za-z0-9_-]+", "-", (name or "").strip()).strip("-").lower()
    return f"{slug[:48] or 'bleisure'}-expense-split.csv"


def ils_to_fx(amount_ils: float) -> tuple[float, float]:
    """Deterministic offline conversion from ILS to (USD, EUR)."""
    return round(amount_ils / OFFLINE_ILS_PER_USD, 2), round(amount_ils / OFFLINE_ILS_PER_EUR, 2)


def _split_single_item(
    item: BleisureExpenseItem,
    daily_per_diem_ag: int,
    max_hotel_ag: int,
) -> tuple[BleisureSplitItemResult, int, int, bool]:
    """Evaluate one expense item in integer agorot for exact penny balance."""
    amount_ag = _to_agorot(item.amount_ils)
    cat_he = _CATEGORY_LABELS_HE.get(item.category, item.category)

    if not item.is_work_day or item.category == "leisure":
        status: PolicyStatus = "PERSONAL_ONLY"
        reason = "הוצאת פנאי/יום אישי — על חשבון העובד" if item.category == "leisure" else "יום אישי — אינו בר החזר חברה"
        return (
            BleisureSplitItemResult(
                date_str=item.date_str, category=item.category, description=item.description,
                reimbursable_ils=0.0, personal_ils=_from_agorot(amount_ag),
                policy_status=status, note_he=f"{cat_he}: {reason}.",
            ),
            0, amount_ag, False,
        )

    cap_ag = max_hotel_ag if item.category == "hotel" else (daily_per_diem_ag if item.category == "meal" else None)
    cap_label = "תקרת לילה במלון" if item.category == "hotel" else "תקרת אש\"ל יומית"

    if cap_ag is not None and amount_ag > cap_ag:
        personal_ag = amount_ag - cap_ag
        note = (
            f"{cat_he} חרג מ{cap_label} (₪{_from_agorot(cap_ag):.2f}): "
            f"החזר חברה ₪{_from_agorot(cap_ag):.2f}, הפרש אישי ₪{_from_agorot(personal_ag):.2f}."
        )
        return (
            BleisureSplitItemResult(
                date_str=item.date_str, category=item.category, description=item.description,
                reimbursable_ils=_from_agorot(cap_ag), personal_ils=_from_agorot(personal_ag),
                policy_status="CAPPED_PARTIAL", note_he=note,
            ),
            cap_ag, personal_ag, True,
        )

    return (
        BleisureSplitItemResult(
            date_str=item.date_str, category=item.category, description=item.description,
            reimbursable_ils=_from_agorot(amount_ag), personal_ils=0.0,
            policy_status="COMPLIANT", note_he=f"{cat_he} עומד במדיניות החברה — החזר מלא.",
        ),
        amount_ag, 0, False,
    )


def evaluate_bleisure_split(request: BleisureSplitRequest) -> BleisureSplitResponse:
    """Compute policy-compliant work vs. personal split totals for a bleisure trip."""
    per_diem_ag = _to_agorot(request.daily_per_diem_ils)
    hotel_cap_ag = _to_agorot(request.max_hotel_night_ils)
    results: list[BleisureSplitItemResult] = []
    total_reimb_ag = total_pers_ag = violations = 0

    for item in request.items:
        res, reimb_ag, pers_ag, violated = _split_single_item(item, per_diem_ag, hotel_cap_ag)
        results.append(res)
        total_reimb_ag += reimb_ag
        total_pers_ag += pers_ag
        violations += 1 if violated else 0

    return BleisureSplitResponse(
        trip_name=request.trip_name,
        total_trip_ils=_from_agorot(total_reimb_ag + total_pers_ag),
        total_reimbursable_ils=_from_agorot(total_reimb_ag),
        total_personal_ils=_from_agorot(total_pers_ag),
        policy_violations_count=violations,
        items=results,
        disclaimer_he=BLEISURE_DISCLAIMER_HE,
    )


def build_bleisure_sse_payload(response: BleisureSplitResponse) -> dict[str, Any]:
    """Build SSE [STAGE: BLEISURE_SPLIT] telemetry payload."""
    return {
        "stage": "BLEISURE_SPLIT",
        "trip_name": response.trip_name,
        "total_reimbursable_ils": response.total_reimbursable_ils,
        "total_personal_ils": response.total_personal_ils,
        "policy_violations_count": response.policy_violations_count,
    }


def export_bleisure_csv(response: BleisureSplitResponse) -> bytes:
    """Serialize split ledger to formula-safe UTF-8-BOM CSV bytes for Excel Hebrew."""
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\r\n")
    writer.writerow([
        "Date (DD/MM/YYYY)", "Category", "Description",
        "Reimbursable (ILS)", "Personal (ILS)",
        "Reimbursable (USD)", "Reimbursable (EUR)",
        "Personal (USD)", "Personal (EUR)",
        "Policy Status", "Hebrew Note",
    ])
    for row in response.items:
        r_usd, r_eur = ils_to_fx(row.reimbursable_ils)
        p_usd, p_eur = ils_to_fx(row.personal_ils)
        writer.writerow([
            sanitize_csv_cell(row.date_str), sanitize_csv_cell(row.category),
            sanitize_csv_cell(row.description),
            f"{row.reimbursable_ils:.2f}", f"{row.personal_ils:.2f}",
            f"{r_usd:.2f}", f"{r_eur:.2f}", f"{p_usd:.2f}", f"{p_eur:.2f}",
            sanitize_csv_cell(row.policy_status), sanitize_csv_cell(row.note_he),
        ])
    tr_usd, tr_eur = ils_to_fx(response.total_reimbursable_ils)
    tp_usd, tp_eur = ils_to_fx(response.total_personal_ils)
    writer.writerow([
        "TOTAL", "", sanitize_csv_cell(response.trip_name),
        f"{response.total_reimbursable_ils:.2f}", f"{response.total_personal_ils:.2f}",
        f"{tr_usd:.2f}", f"{tr_eur:.2f}", f"{tp_usd:.2f}", f"{tp_eur:.2f}",
        f"VIOLATIONS:{response.policy_violations_count}",
        sanitize_csv_cell(response.disclaimer_he),
    ])
    return buf.getvalue().encode("utf-8-sig")
