"""Agent #41 — Price Drop & Mistake-Fare Sniper (/sniper).

Pure parsing, all-in baggage/FX calculation, deterministic baseline comparison,
mistake-fare detection (>= 25% below baseline), and HITL Telegram alert formatting.
Never auto-books flights.
"""
import html
import re
from typing import Any, Optional

from .schemas import SniperPriceBreakdown, sanitize_text

MISTAKE_FARE_DROP_PCT = 25.0
FX_TO_USD: dict[str, float] = {"USD": 1.0, "EUR": 1.09, "GBP": 1.27, "ILS": 0.275}
_SYMBOL_TO_CCY = {"$": "USD", "€": "EUR", "£": "GBP", "₪": "ILS"}

_BASELINE_FARES_USD: dict[str, float] = {
    "Tokyo": 980.0, "Rome": 320.0, "Paris": 380.0, "London": 410.0,
    "Barcelona": 340.0, "Madrid": 360.0, "Athens": 210.0, "Prague": 290.0,
    "Budapest": 260.0, "Vienna": 310.0, "Lisbon": 420.0, "Amsterdam": 390.0,
    "Berlin": 300.0, "New York": 820.0, "Bangkok": 760.0, "Dubai": 330.0,
    "Santorini": 270.0, "Larnaca": 160.0, "Milan": 295.0, "Zurich": 370.0,
    "Istanbul": 240.0,
}

_CITY_ALIASES: dict[str, str] = {
    "טוקיו": "Tokyo", "tokyo": "Tokyo", "רומא": "Rome", "rome": "Rome",
    "פריז": "Paris", "פריס": "Paris", "paris": "Paris", "לונדון": "London", "london": "London",
    "ברצלונה": "Barcelona", "barcelona": "Barcelona", "מדריד": "Madrid", "madrid": "Madrid",
    "אתונה": "Athens", "athens": "Athens", "פראג": "Prague", "prague": "Prague",
    "בודפשט": "Budapest", "budapest": "Budapest", "וינה": "Vienna", "vienna": "Vienna",
    "ליסבון": "Lisbon", "lisbon": "Lisbon", "אמסטרדם": "Amsterdam", "amsterdam": "Amsterdam",
    "ברלין": "Berlin", "berlin": "Berlin", "ניו יורק": "New York", "new york": "New York",
    "nyc": "New York", "בנגקוק": "Bangkok", "bangkok": "Bangkok", "דובאי": "Dubai", "dubai": "Dubai",
    "סנטוריני": "Santorini", "santorini": "Santorini", "לרנקה": "Larnaca", "larnaca": "Larnaca",
    "מילאנו": "Milan", "milan": "Milan", "ציריך": "Zurich", "zurich": "Zurich",
    "איסטנבול": "Istanbul", "istanbul": "Istanbul",
}

_MONTH_MAP: dict[str, str] = {
    "january": "January", "jan": "January", "ינואר": "January",
    "february": "February", "feb": "February", "פברואר": "February",
    "march": "March", "mar": "March", "מרץ": "March",
    "april": "April", "apr": "April", "אפריל": "April",
    "may": "May", "מאי": "May",
    "june": "June", "jun": "June", "יוני": "June",
    "july": "July", "jul": "July", "יולי": "July",
    "august": "August", "aug": "August", "אוגוסט": "August",
    "september": "September", "sep": "September", "sept": "September", "ספטמבר": "September",
    "october": "October", "oct": "October", "אוקטובר": "October",
    "november": "November", "nov": "November", "נובמבר": "November",
    "december": "December", "dec": "December", "דצמבר": "December",
}

_BUDGET_RE = re.compile(
    r"(?:([$€£₪]|USD|EUR|GBP|ILS)\s*)?(\d{2,5}(?:[.,]\d{1,2})?)(?:\s*([$€£₪]|USD|EUR|GBP|ILS))?",
    re.IGNORECASE,
)


def _normalize_destination(raw: str) -> str:
    cleaned = sanitize_text(raw, 120)
    low = cleaned.lower()
    if low in _CITY_ALIASES:
        return _CITY_ALIASES[low]
    return cleaned.title() if cleaned.isascii() else cleaned


def parse_sniper_command(text: str) -> dict[str, Any]:
    """Parse Hebrew or English `/sniper <dest> [month] [budget]` command text."""
    body = re.sub(r"^\s*/sniper(?:@\w+)?\s*", "", sanitize_text(text, 240), flags=re.IGNORECASE)
    budget_val: Optional[float] = None
    currency = "USD"
    budget_match = _BUDGET_RE.search(body)
    if budget_match:
        tok = (budget_match.group(1) or budget_match.group(3) or "$").strip()
        currency = _SYMBOL_TO_CCY.get(tok, tok.upper())
        currency = currency if currency in FX_TO_USD else "USD"
        budget_val = float(budget_match.group(2).replace(",", ""))
        body = (body[:budget_match.start()] + " " + body[budget_match.end():]).strip()

    travel_month: Optional[str] = None
    dest_tokens: list[str] = []
    for tok in (t for t in re.split(r"[\s,|]+", body) if t):
        norm_m = _MONTH_MAP.get(tok.lower().strip(".,"))
        if norm_m and travel_month is None:
            travel_month = norm_m
        elif tok.lower() not in {"usd", "eur", "gbp", "ils", "in", "under", "max", "עד", "ב"}:
            dest_tokens.append(tok)

    destination = _normalize_destination(" ".join(dest_tokens)) if dest_tokens else "Rome"
    original_amount = budget_val if budget_val is not None else _BASELINE_FARES_USD.get(destination, 450.0)
    return {
        "destination": destination,
        "travel_month": travel_month,
        "max_budget_usd": round(original_amount * FX_TO_USD[currency], 2),
        "currency": currency,
        "original_amount": round(original_amount, 2),
    }


def compute_all_in_price(
    base_usd: float,
    carry_on_usd: float = 35.0,
    checked_bag_usd: float = 55.0,
    fx_spread_pct: float = 2.8,
) -> SniperPriceBreakdown:
    """Compute true all-in fare including baggage and card FX conversion spread."""
    base = max(0.0, float(base_usd))
    bags = max(0.0, float(carry_on_usd)) + max(0.0, float(checked_bag_usd))
    fx_fee = round((base + bags) * (max(0.0, float(fx_spread_pct)) / 100.0), 2)
    return SniperPriceBreakdown(
        base_fare_usd=round(base, 2),
        baggage_fee_usd=round(bags, 2),
        fx_spread_usd=fx_fee,
        all_in_total_usd=round(base + bags + fx_fee, 2),
    )


def evaluate_sniper_fare(
    destination: str,
    max_budget_usd: float,
    travel_month: Optional[str] = None,
    candidate_price_usd: Optional[float] = None,
    baseline_price_usd: Optional[float] = None,
    carry_on_usd: float = 35.0,
    checked_bag_usd: float = 55.0,
    fx_spread_pct: float = 2.8,
) -> dict[str, Any]:
    """Compare a fare quote against curated baseline and budget cap."""
    dest = _normalize_destination(destination)
    baseline = float(baseline_price_usd) if baseline_price_usd and baseline_price_usd > 0 else _BASELINE_FARES_USD.get(dest, 450.0)
    candidate = float(candidate_price_usd) if candidate_price_usd is not None else round(baseline * 0.94, 2)
    budget = max(1.0, float(max_budget_usd))
    drop_pct = round(((baseline - candidate) / baseline) * 100.0, 2) if baseline > 0 else 0.0
    is_mistake_fare = drop_pct >= MISTAKE_FARE_DROP_PCT
    budget_hit = candidate <= budget
    return {
        "destination": dest,
        "travel_month": sanitize_text(travel_month, 40) if travel_month else None,
        "max_budget_usd": round(budget, 2),
        "baseline_price_usd": round(baseline, 2),
        "last_price_usd": round(candidate, 2),
        "drop_pct": drop_pct,
        "is_mistake_fare": is_mistake_fare,
        "budget_hit": budget_hit,
        "is_hit": budget_hit or is_mistake_fare,
        "status": "MISTAKE_FARE" if is_mistake_fare else ("BUDGET_HIT" if budget_hit else "WATCHING"),
        "breakdown": compute_all_in_price(candidate, carry_on_usd, checked_bag_usd, fx_spread_pct),
    }


def format_sniper_card_html(watch_or_result: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    """Build Telegram HTML flash-deal card and HITL inline keyboard (no auto-booking)."""
    data = watch_or_result.model_dump() if hasattr(watch_or_result, "model_dump") else dict(watch_or_result)
    wid = html.escape(str(data.get("id", "0")))
    dest = html.escape(str(data.get("destination", "Unknown")))
    month = html.escape(str(data.get("travel_month") or "גמיש"))
    budget, baseline = float(data.get("max_budget_usd", 0.0)), float(data.get("baseline_price_usd", 0.0))
    last, drop_pct = float(data.get("last_price_usd", 0.0)), float(data.get("drop_pct", 0.0))
    bd_raw = data.get("breakdown")
    bd = bd_raw.model_dump() if hasattr(bd_raw, "model_dump") else (bd_raw if isinstance(bd_raw, dict) else {})
    all_in, bag_fee, fx_fee = float(bd.get("all_in_total_usd", last)), float(bd.get("baggage_fee_usd", 0.0)), float(bd.get("fx_spread_usd", 0.0))
    badge = "🔥 <b>מחיר טעות!</b>" if data.get("is_mistake_fare") else ("🎯 <b>יעד תקציב הושג!</b>" if data.get("budget_hit") else "👁 <b>מעקב מחירים פעיל</b>")
    text = (
        f"{badge}\n✈️ <b>{dest}</b> ({month})\n"
        f"• תקציב יעד: <b>${budget:,.0f}</b> | בסיס שוק: ${baseline:,.0f}\n"
        f"• מחיר טיסה נוכחי: <b>${last:,.0f}</b> ({drop_pct:+.1f}%)\n"
        f"• הערכת All-In: <b>${all_in:,.2f}</b> (כבודה ${bag_fee:,.0f} + FX ${fx_fee:,.2f})\n"
        f"🔒 <i>אין הזמנה אוטומטית — יש לאשר ידנית לפני רכישה.</i>"
    )
    keyboard = {
        "inline_keyboard": [
            [{"text": "בדוק מחיר חי", "callback_data": f"sn_check:{wid}"},
             {"text": "פירוט כבודה", "callback_data": f"sn_baggage:{wid}"}],
            [{"text": "השהה מעקב", "callback_data": f"sn_pause:{wid}"}],
        ]
    }
    return text, keyboard
