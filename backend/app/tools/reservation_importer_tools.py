"""In-memory PDF/text reservation extraction, conflict detection, and Gmail MCP adapter."""
from datetime import datetime, timedelta
import hashlib
import io
import json
import logging
import os
import re
from typing import Any, Dict, List, Optional, Tuple
import httpx
from app.api.reservation_import_schemas import CurrencyCode, ImportedReservation, ImportSource, ScheduleConflict

logger = logging.getLogger("reservation_importer")
MAX_UPLOAD_BYTES = 5 * 1024 * 1024
FX_TO_ILS: Dict[str, float] = {"ILS": 1.0, "USD": 3.7, "EUR": 4.0}
CUR_MAP: Dict[str, CurrencyCode] = {"EUR": "EUR", "€": "EUR", "ILS": "ILS", "NIS": "ILS", "₪": "ILS"}
FLIGHT_RE = re.compile(r"\b(LY|IZ|6H|BA|LH|AF|KL|FR|W6|U2|EZ|TK|EK|DL|UA|AA|IB|AZ|OS|LX)\s?-?(\d{2,4})\b")
PNR_RE = re.compile(r"(?:PNR|Confirmation|Booking\s*Ref|Ref|אישור|קוד\s*הזמנה)[:\s#-]*([A-Z0-9]{5,12})", re.I)
ISO_DT_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2})(?:[T\s](\d{2}:\d{2}))?\b")
DMY_DT_RE = re.compile(r"\b(\d{2})/(\d{2})/(\d{4})(?:\s+(\d{2}:\d{2}))?\b")
PRICE_RE = re.compile(r"(?:(USD|EUR|ILS|NIS|₪|\$|€)\s*([\d,]+(?:\.\d{1,2})?)|(?<![:\d])([\d,]+(?:\.\d{1,2})?)\s*(USD|EUR|ILS|NIS|₪|\$|€))", re.I)
CC_RE = re.compile(r"\b(?:\d[ -]*?){13,19}\b")
PASS_RE = re.compile(r"(?:passport|דרכון)[:\s#-]*[A-Z0-9]{6,10}", re.I)
DATE_FMTS = ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M", "%Y-%m-%d", "%d/%m/%Y %H:%M", "%d/%m/%Y")


def redact_pii(text: str) -> str:
    return PASS_RE.sub("[PASSPORT_REDACTED]", CC_RE.sub("[CARD_REDACTED]", text or ""))


def _parse_dt(value: Optional[str]) -> Optional[datetime]:
    raw = str(value or "").strip().replace("Z", "")[:19]
    for fmt in DATE_FMTS:
        try:
            return datetime.strptime(raw, fmt)
        except ValueError:
            continue
    return None


def format_dmy(dt_str: Optional[str]) -> str:
    dt = _parse_dt(dt_str)
    return dt.strftime("%d/%m/%Y") if dt else (dt_str or "")


def _norm_cur(token: str) -> CurrencyCode:
    return CUR_MAP.get(token.upper().strip(), "USD")


def _extract_amount(line: str) -> Tuple[float, CurrencyCode]:
    m = PRICE_RE.search(line)
    if not m:
        return 0.0, "USD"
    return float((m.group(2) or m.group(3) or "0").replace(",", "")), _norm_cur(m.group(1) or m.group(4) or "USD")


def _extract_dates(text: str) -> List[str]:
    return [f"{d}T{t or '12:00'}:00" for d, t in ISO_DT_RE.findall(text)] + [f"{y}-{m}-{d}T{t or '12:00'}:00" for d, m, y, t in DMY_DT_RE.findall(text)]


def extract_text_from_bytes(data: bytes, filename: str = "", content_type: str = "") -> Tuple[str, str]:
    is_pdf = filename.lower().endswith(".pdf") or "pdf" in (content_type or "").lower() or data[:4] == b"%PDF"
    if is_pdf:
        try:
            from pypdf import PdfReader
            text = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(data)).pages).strip()
            if text:
                return redact_pii(text), "pypdf"
        except ImportError:
            logger.warning("pypdf not installed; falling back to raw text decode")
        except Exception as exc:
            logger.warning("pypdf extraction failed (%s); falling back to raw decode", exc)
    raw = data.decode("utf-8", errors="ignore").strip() or data.decode("latin-1", errors="ignore").strip()
    return redact_pii(raw), "raw_text"


def _build_item(raw: Dict[str, Any], source: ImportSource, idx: int) -> ImportedReservation:
    cur, amt = _norm_cur(str(raw.get("currency") or "USD")), max(0.0, float(raw.get("amount") or 0.0))
    start, end = str(raw.get("start_datetime") or "2026-06-10T10:00:00"), (str(raw["end_datetime"]) if raw.get("end_datetime") else None)
    code, rtype = str(raw.get("confirmation_code") or f"REF{idx:03d}")[:64], str(raw.get("type") or "activity").lower()
    rtype = rtype if rtype in ("flight", "hotel", "activity", "transfer") else "activity"
    rid = str(raw.get("id") or f"imp_{hashlib.sha1(f'{rtype}:{code}:{start}:{idx}'.encode()).hexdigest()[:10]}")
    return ImportedReservation(id=rid, type=rtype, title=str(raw.get("title") or "Imported Reservation")[:200], provider=raw.get("provider"), confirmation_code=code, start_datetime=start, end_datetime=end, start_date_dmy=format_dmy(start), end_date_dmy=format_dmy(end) if end else None, location=str(raw.get("location") or raw.get("destination") or "")[:200], origin=raw.get("origin"), destination=raw.get("destination"), amount=round(amt, 2), currency=cur, amount_ils=round(amt * FX_TO_ILS[cur], 2), source=source, verified=bool(raw.get("verified", True)), notes=raw.get("notes"))  # type: ignore[arg-type]


def parse_reservations_regex(text: str, source: ImportSource = "text") -> List[ImportedReservation]:
    clean = redact_pii(text)
    blocks = [b.strip() for b in re.split(r"\n\s*---+\s*\n|\n{2,}", clean) if b.strip()] or [clean]
    items: List[ImportedReservation] = []
    for idx, block in enumerate(blocks, 1):
        dates = _extract_dates(block)
        if not dates:
            continue
        low, start, end = block.lower(), dates[0], (dates[1] if len(dates) > 1 else None)
        pnr_m = PNR_RE.search(block)
        pnr = pnr_m.group(1).upper() if pnr_m else f"AUTO{idx:03d}"
        amt, cur = _extract_amount(block)
        fl_m, route_m = FLIGHT_RE.search(block.upper()), re.search(r"\b([A-Z]{3})\s*(?:->|→|to|-)\s*([A-Z]{3})\b", block)
        first, base_dt = block.splitlines()[0][:70], (_parse_dt(start) or datetime(2026, 6, 10, 12, 0))
        if fl_m or "flight" in low or "טיסה" in block:
            code = f"{fl_m.group(1)}{fl_m.group(2)}" if fl_m else pnr
            orig, dest = (route_m.group(1), route_m.group(2)) if route_m else ("TLV", "FCO")
            rec = {"type": "flight", "title": f"Flight {code} {orig}→{dest}", "provider": fl_m.group(1) if fl_m else "Airline", "origin": orig, "destination": dest, "location": f"{orig} → {dest}", "end_datetime": end or (base_dt + timedelta(hours=3.5)).strftime("%Y-%m-%dT%H:%M:00")}
        elif any(k in low for k in ("hotel", "check-in", "check in", "night", "resort", "מלון", "צ'ק-אין")):
            name_m = re.search(r"(?:hotel|מלון)[:\s-]+([^\n,]{3,60})", block, re.I)
            title = name_m.group(1).strip() if name_m else first[:60]
            rec = {"type": "hotel", "title": title, "provider": "Hotel", "location": title, "end_datetime": end or (base_dt + timedelta(days=2)).strftime("%Y-%m-%dT11:00:00")}
        else:
            is_tr = any(k in low for k in ("transfer", "car rental", "taxi", "shuttle", "הסעה", "רכב"))
            rec = {"type": "transfer" if is_tr else "activity", "title": first, "provider": "Transfer" if is_tr else "Experience", "location": first, "end_datetime": end}
        rec.update({"confirmation_code": pnr, "start_datetime": start, "amount": amt, "currency": cur})
        items.append(_build_item(rec, source, idx))
    return items


def _parse_with_gemini(text: str, source: ImportSource) -> Optional[List[ImportedReservation]]:
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key or (os.getenv("PYTEST_CURRENT_TEST") and not os.getenv("ALLOW_PYTEST_GEMINI")):
        return None
    try:
        from google import genai
        prompt = "Extract travel reservations as JSON array (type, title, provider, confirmation_code, start_datetime, end_datetime, location, origin, destination, amount, currency).\n" + redact_pii(text[:6000])
        resp = genai.Client(api_key=api_key).models.generate_content(model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"), contents=prompt)
        parsed = json.loads(re.sub(r"^```(?:json)?|```$", "", (resp.text or "").strip(), flags=re.M).strip())
        if isinstance(parsed, list) and parsed:
            return [_build_item(x, source, i + 1) for i, x in enumerate(parsed) if isinstance(x, dict)]
    except Exception as exc:
        logger.warning("Gemini parsing failed, falling back to regex: %s", exc)
    return None


def extract_reservations_from_content(data: bytes, filename: str = "", content_type: str = "") -> Tuple[List[ImportedReservation], str, List[str]]:
    text, text_engine = extract_text_from_bytes(data, filename, content_type)
    source: ImportSource = "pdf" if (filename.lower().endswith(".pdf") or data[:4] == b"%PDF") else "text"
    warnings = ["PDF extracted via raw text fallback (pypdf unavailable or scanned PDF)."] if text_engine == "raw_text" and source == "pdf" else []
    parsed = _parse_with_gemini(text, source)
    return (parsed, f"{text_engine}+gemini", warnings) if parsed else (parse_reservations_regex(text, source), f"{text_engine}+regex", warnings)


def _mk_conflict(cid: str, ctype: str, sev: str, ids: List[str], dmy: str, he: str, en: str) -> ScheduleConflict:
    return ScheduleConflict(conflict_id=cid, conflict_type=ctype, severity=sev, related_reservation_ids=ids, date_dmy=dmy, message_he=he, message_en=en)  # type: ignore[arg-type]


def detect_schedule_conflicts(reservations: List[ImportedReservation]) -> List[ScheduleConflict]:
    conflicts: List[ScheduleConflict] = []
    enriched = sorted(((r, _parse_dt(r.start_datetime), _parse_dt(r.end_datetime or r.start_datetime)) for r in reservations), key=lambda x: x[1] or datetime.max)
    for i, (r1, s1, e1) in enumerate(enriched):
        if not s1 or not e1 or r1.type == "hotel":
            continue
        for r2, s2, e2 in enriched[i + 1:]:
            if not s2 or not e2 or r2.type == "hotel":
                continue
            dmy = s2.strftime("%d/%m/%Y")
            if s2 < e1:
                conflicts.append(_mk_conflict(f"ovr_{r1.id}_{r2.id}", "overlap", "critical", [r1.id, r2.id], dmy, f"חפיפת זמנים קריטית ב-{dmy} בין '{r1.title}' ל-'{r2.title}'.", f"Critical overlap on {dmy} between '{r1.title}' and '{r2.title}'."))
            elif 0 <= (s2 - e1).total_seconds() < 5400:
                mins = int((s2 - e1).total_seconds() // 60)
                conflicts.append(_mk_conflict(f"tht_{r1.id}_{r2.id}", "tight_transfer", "warning", [r1.id, r2.id], dmy, f"מרווח קצר של {mins} דק' ב-{dmy} בין '{r1.title}' ל-'{r2.title}'.", f"Tight {mins}-min gap on {dmy} between '{r1.title}' and '{r2.title}'."))
    hotels = [(r, s, e) for r, s, e in enriched if r.type == "hotel" and s and e]
    flights = [(r, s, e) for r, s, e in enriched if r.type == "flight" and s and e]
    for (h1, _, e1), (h2, s2, _) in zip(hotels, hotels[1:]):
        gap = (s2.date() - e1.date()).days
        if gap >= 1:
            conflicts.append(_mk_conflict(f"gap_{h1.id}_{h2.id}", "missing_night", "warning", [h1.id, h2.id], e1.strftime("%d/%m/%Y"), f"חסרים {gap} לילות לינה בין {e1.strftime('%d/%m/%Y')} ל-{s2.strftime('%d/%m/%Y')}.", f"Missing {gap} hotel night(s) between {e1.strftime('%d/%m/%Y')} and {s2.strftime('%d/%m/%Y')}."))
        elif gap < 0:
            conflicts.append(_mk_conflict(f"hov_{h1.id}_{h2.id}", "overlap", "critical", [h1.id, h2.id], s2.strftime("%d/%m/%Y"), f"חפיפת לילות מלון ב-{s2.strftime('%d/%m/%Y')} בין '{h1.title}' ל-'{h2.title}'.", f"Overlapping hotel stay on {s2.strftime('%d/%m/%Y')} between '{h1.title}' and '{h2.title}'."))
    if flights and hotels and flights[0][2] and hotels[0][1] and flights[0][2].date() > hotels[0][1].date():
        fl, ht = flights[0][0], hotels[0][0]
        arr_dmy, in_dmy = flights[0][2].strftime("%d/%m/%Y"), hotels[0][1].strftime("%d/%m/%Y")
        conflicts.append(_mk_conflict(f"arr_{fl.id}_{ht.id}", "arrival_after_checkin", "critical", [fl.id, ht.id], in_dmy, f"הטיסה נוחתת ב-{arr_dmy} אחרי צ'ק-אין ({in_dmy}).", f"Flight arrives on {arr_dmy} after check-in ({in_dmy})."))
    return conflicts


def fetch_gmail_reservations(destination: Optional[str] = None, start_date: Optional[str] = None, end_date: Optional[str] = None, query: Optional[str] = None, max_results: int = 5) -> Tuple[List[ImportedReservation], str, List[str]]:
    mcp_url = os.getenv("GOOGLE_FLOW_MCP_URL", "").strip()
    if mcp_url and not os.getenv("PYTEST_CURRENT_TEST"):
        try:
            with httpx.Client(timeout=6.0) as client:
                r = client.post(f"{mcp_url.rstrip('/')}/gmail/search", json={"query": query or f"booking confirmation {destination or ''}".strip(), "max_results": max_results})
                if r.status_code == 200:
                    joined = "\n---\n".join(str(m.get("body") or m.get("snippet") or "") for m in (r.json().get("messages") or []))
                    items = parse_reservations_regex(joined, source="gmail")
                    if items:
                        return items[:max_results], "google_flow_mcp", []
        except Exception as exc:
            logger.warning("Google Flow MCP Gmail lookup failed; using fallback: %s", exc)
    dest = (destination or "Rome").strip()
    base = _parse_dt((start_date or "2026-07-10")[:10]) or datetime(2026, 7, 10)
    samples = [
        _build_item({"type": "flight", "title": f"Flight LY385 TLV→{dest[:3].upper()}", "provider": "El Al", "confirmation_code": "ELAL7X", "start_datetime": f"{base:%Y-%m-%d}T07:30:00", "end_datetime": f"{base:%Y-%m-%d}T11:15:00", "origin": "TLV", "destination": dest, "location": f"TLV → {dest}", "amount": 420.0, "currency": "USD"}, "fallback", 1),
        _build_item({"type": "hotel", "title": f"Grand Boutique {dest}", "provider": "Booking.com", "confirmation_code": "BKG94821", "start_datetime": f"{base:%Y-%m-%d}T15:00:00", "end_datetime": f"{(base + timedelta(days=3)):%Y-%m-%d}T11:00:00", "destination": dest, "location": f"Center, {dest}", "amount": 690.0, "currency": "EUR"}, "fallback", 2),
    ]
    return samples[:max_results], "gmail_mcp_fallback", ["Google Flow MCP Gmail credentials unavailable; returned sample fallback reservations."]
