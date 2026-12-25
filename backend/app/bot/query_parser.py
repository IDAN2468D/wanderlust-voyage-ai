"""
Bilingual (Hebrew & English) vacation query parser and RTL HTML renderers
for Telegram cards, inline keyboards, and Resend email forwarding.
"""
import html
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from app.bot.calendar_bridge import build_google_maps_url

_PRICE_PATTERNS = [
    re.compile(r"(?:עד|מתחת\s+ל-?|פחות\s+מ-?|תקציב)\s*[₪]?\s*(\d[\d,\.]*)\s*(?:₪|ש[\"״׳']?ח|ils|nis)?", re.IGNORECASE),
    re.compile(r"(?:under|below|max|up\s+to|budget|<=|<)\s*[₪]?\s*(\d[\d,\.]*)\s*(?:₪|ils|nis)?", re.IGNORECASE),
]

_KOSHER_RE = re.compile(r"(?:כשר(?:ות|ה|ים)?|kosher)", re.IGNORECASE)
_SHABBAT_RE = re.compile(r"(?:שומר\s+שבת|שבת|shabbat)", re.IGNORECASE)

_VIBE_KEYWORDS: Dict[str, tuple[str, ...]] = {
    "ROMANTIC": ("רומנט", "זוגי", "זוג", "ירח דבש", "romantic", "honeymoon", "couple"),
    "WELLNESS_SPA": ("ספא", "מרחצאות", "רוגע", "spa", "wellness", "thermal"),
    "SNOW_ALPINE": ("שלג", "סקי", "אלפים", "חורף", "snow", "ski", "alpine", "winter"),
    "KOSHER_FRIENDLY": ("כשר", "שבת", "kosher", "shabbat"),
    "BEACH_LUXURY": ("חוף", "ים", "בטן גב", "בטן-גב", "איים", "beach", "island", "resort"),
    "CULINARY": ("אוכל", "קולינר", "מסעדות", "שווקים", "food", "culinary", "gourmet"),
    "FAMILY": ("משפח", "ילדים", "family", "kids"),
    "URBAN_CULTURE": ("עיר", "שופינג", "אמנות", "מוזיאון", "city", "urban", "shopping", "culture"),
}


@dataclass
class ParsedVacationQuery:
    raw_query: str
    cleaned_query: str
    max_price_ils: Optional[float] = None
    shabbat_only: bool = False
    kosher_requested: bool = False
    vibe_tags: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "raw_query": self.raw_query,
            "cleaned_query": self.cleaned_query,
            "max_price_ils": self.max_price_ils,
            "shabbat_only": self.shabbat_only,
            "kosher_requested": self.kosher_requested,
            "vibe_tags": list(self.vibe_tags),
        }


def parse_vacation_query(raw_text: str) -> ParsedVacationQuery:
    """Extract budget cap, kosher/shabbat flags, vibe tags, and clean query from Hebrew/English text."""
    text = (raw_text or "").strip()
    cleaned = text
    max_price: Optional[float] = None

    for pattern in _PRICE_PATTERNS:
        match = pattern.search(cleaned)
        if match:
            num_str = match.group(1).replace(",", "")
            try:
                max_price = float(num_str)
            except ValueError:
                max_price = None
            cleaned = (cleaned[: match.start()] + " " + cleaned[match.end() :]).strip()
            break

    kosher_req = bool(_KOSHER_RE.search(text))
    shabbat_req = kosher_req or bool(_SHABBAT_RE.search(text))

    lowered = text.lower()
    vibes: List[str] = []
    for tag, keywords in _VIBE_KEYWORDS.items():
        if any(kw in lowered for kw in keywords):
            vibes.append(tag)

    cleaned = _KOSHER_RE.sub(" ", cleaned)
    cleaned = _SHABBAT_RE.sub(" ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" ,.-!?")

    return ParsedVacationQuery(
        raw_query=text,
        cleaned_query=cleaned,
        max_price_ils=max_price,
        shabbat_only=shabbat_req,
        kosher_requested=kosher_req,
        vibe_tags=vibes,
    )


def _fmt_price(price_ils: Any) -> str:
    try:
        return f"₪{int(round(float(price_ils))):,}"
    except (TypeError, ValueError):
        return "₪0"


def render_telegram_package_card(pkg: Dict[str, Any]) -> str:
    """Render a Telegram HTML RTL vacation card for a single package."""
    dest_he = html.escape(str(pkg.get("destination_he") or pkg.get("destination_en") or "יעד מומלץ"))
    country_he = html.escape(str(pkg.get("country_he") or pkg.get("country_en") or ""))
    title_he = html.escape(str(pkg.get("title_he") or pkg.get("title_en") or dest_he))
    hotel = html.escape(str(pkg.get("hotel_name") or "מלון בוטיק נבחר"))
    desc = html.escape(str(pkg.get("description_he") or ""))
    stars = "⭐" * max(1, min(5, int(pkg.get("star_rating") or 5)))
    nights = int(pkg.get("duration_nights") or 4)
    flight_hrs = pkg.get("flight_hours_from_tlv")
    flight_line = f" | ✈️ {flight_hrs} שעות מנתב״ג" if flight_hrs else ""
    shabbat_badge = "\n🕍 <b>כשר וידידותי לשבת</b>" if pkg.get("shabbat_friendly") else ""
    loc = f"{dest_he}, {country_he}" if country_he else dest_he
    pid = html.escape(str(pkg.get("package_id") or ""))

    return (
        f"✈️ <b>{loc}</b> ({pid})\n"
        f"<b>{title_he}</b>\n\n"
        f"🏨 {hotel} {stars}\n"
        f"🌙 {nights} לילות{flight_line}\n"
        f"💰 מחיר משוער: <b>{_fmt_price(pkg.get('price_ils'))}</b>"
        f"{shabbat_badge}\n\n"
        f"<i>{desc}</i>"
    )


def build_package_inline_keyboard(pkg: Dict[str, Any], frontend_base_url: str) -> Dict[str, Any]:
    """Build Telegram InlineKeyboardMarkup with Email, Watch, Calendar, Maps, and Web View buttons."""
    pid = str(pkg.get("package_id") or "")
    dest = str(pkg.get("destination_he") or pkg.get("destination_en") or pid)
    base = (frontend_base_url or "https://wanderlust-frontend-rvw9.onrender.com").rstrip("/")
    return {
        "inline_keyboard": [
            [
                {"text": "📧 שלח למייל", "callback_data": f"email:{pid}"},
                {"text": "🔔 עקוב אחר דילים", "callback_data": f"watch:{pid}"},
            ],
            [
                {"text": "📅 יומן (.ics)", "callback_data": f"cal:{pid}"},
                {"text": "📍 Google Maps", "url": build_google_maps_url(dest)},
            ],
            [
                {"text": "🌐 צפה ב-Wanderlust AI", "url": f"{base}/discover?package={pid}"},
            ],
        ]
    }


def render_package_email_html(pkg: Dict[str, Any], frontend_base_url: str) -> str:
    """Render an executive RTL HTML email for forwarding a vacation package via Resend."""
    pid = html.escape(str(pkg.get("package_id") or ""))
    dest_he = html.escape(str(pkg.get("destination_he") or pkg.get("destination_en") or ""))
    country_he = html.escape(str(pkg.get("country_he") or pkg.get("country_en") or ""))
    title_he = html.escape(str(pkg.get("title_he") or pkg.get("title_en") or dest_he))
    hotel = html.escape(str(pkg.get("hotel_name") or ""))
    desc = html.escape(str(pkg.get("description_he") or ""))
    price = _fmt_price(pkg.get("price_ils"))
    nights = int(pkg.get("duration_nights") or 4)
    stars = int(pkg.get("star_rating") or 5)
    flight_hrs = pkg.get("flight_hours_from_tlv") or ""
    shabbat_html = (
        "<span style='display:inline-block;background:#065f46;color:#ecfdf5;padding:4px 10px;"
        "border-radius:999px;font-size:12px;margin-top:8px;'>🕍 כשר ושומר שבת</span>"
        if pkg.get("shabbat_friendly")
        else ""
    )
    base = (frontend_base_url or "https://wanderlust-frontend-rvw9.onrender.com").rstrip("/")
    cta_url = f"{base}/discover?package={pid}"

    return (
        "<!DOCTYPE html><html lang='he' dir='rtl'><head><meta charset='utf-8'></head>"
        "<body dir='rtl' style='margin:0;padding:24px;background:#0f172a;font-family:Arial,sans-serif;color:#f8fafc;'>"
        "<div dir='rtl' style='max-width:600px;margin:0 auto;background:#1e293b;border:1px solid #334155;"
        "border-radius:16px;padding:28px;text-align:right;'>"
        "<div style='font-size:13px;color:#38bdf8;font-weight:bold;'>✈️ Wanderlust Voyage AI — Telegram Relay</div>"
        f"<h1 style='margin:10px 0 6px;font-size:24px;color:#ffffff;'>{dest_he}, {country_he}</h1>"
        f"<p style='margin:0 0 14px;font-size:16px;color:#cbd5e1;'>{title_he}</p>"
        f"{shabbat_html}"
        "<div style='margin:18px 0;padding:16px;background:#0f172a;border-radius:12px;'>"
        f"<p style='margin:4px 0;'>🏨 <strong>מלון:</strong> {hotel} ({stars}⭐)</p>"
        f"<p style='margin:4px 0;'>🌙 <strong>משך החופשה:</strong> {nights} לילות</p>"
        f"<p style='margin:4px 0;'>✈️ <strong>זמן טיסה מנתב״ג:</strong> {flight_hrs} שעות</p>"
        f"<p style='margin:4px 0;'>💰 <strong>מחיר משוער:</strong> <strong style='color:#38bdf8;'>{price}</strong></p>"
        f"<p style='margin:4px 0;font-size:12px;color:#94a3b8;'>מזהה חבילה: {pid}</p>"
        "</div>"
        f"<p style='line-height:1.6;color:#e2e8f0;'>{desc}</p>"
        f"<div style='margin-top:24px;text-align:center;'>"
        f"<a href='{cta_url}' style='display:inline-block;background:#0284c7;color:#ffffff;"
        "text-decoration:none;padding:12px 24px;border-radius:10px;font-weight:bold;'>"
        "🌐 צפה בחבילה ב-Wanderlust AI</a></div></div></body></html>"
    )


async def handle_visa_command(client: Any, chat_id: str, arg: str) -> Dict[str, Any]:
    """Handle Telegram /visa <destination> command using Agent #34 compliance tools."""
    if not arg:
        await client.send_message(chat_id, "🛂 שימוש: <code>/visa Japan</code> או <code>/visa יפן</code>")
        return {"status": "invalid_arg", "action": "visa", "chat_id": chat_id}
    from app.tools.visa_compliance_tools import evaluate_visa_compliance, format_visa_telegram_message
    res = evaluate_visa_compliance({"nationalities": ["IL"], "destinations": [arg]})
    await client.send_message(chat_id, format_visa_telegram_message(res))
    return {"status": "ok", "action": "visa", "chat_id": chat_id, "country_code": res.items[0].country_code}
