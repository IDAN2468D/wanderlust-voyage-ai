"""
Group Trip Native Polls (/poll) and Multi-Currency Expense Split (/split) handler.
Integrates with Live Group Trip Room (group_rooms) and group_split_tools with
graceful deterministic fallback and native Hebrew RTL HTML formatting.
"""
import html
import json
import logging
from typing import Any, Dict, List, Optional

from app.bot.telegram_client import TelegramBotClient
from app.core.config import settings
from app.db.database import get_db_session
from app.db.models import SavedTripModel
from app.db.room_models import GroupRoomModel
from app.tools.budget_tools import EXCHANGE_RATES
from app.tools.group_split_tools import compute_group_cost_split

logger = logging.getLogger("group_poll_handler")

_DINING_KW = (
    "ארוח", "ארוחת", "אוכל", "מסעד", "קולינר", "ערב", "צהריים", "בוקר", "כשר",
    "סושי", "פיצה", "ראמן", "dinner", "lunch", "breakfast", "food", "restaurant",
    "dining", "eat", "sushi", "pizza", "ramen", "cafe",
)
_HOTEL_KW = ("מלון", "לינה", "ריזורט", "אזור", "שכונה", "hotel", "stay", "resort", "airbnb")
_ACTIVITY_KW = ("פעילות", "אטרקציה", "סיור", "מוזיאון", "טיול", "יום", "activity", "tour", "museum")
_TIMING_KW = ("טיסה", "שעה", "מתי", "תאריך", "יציאה", "flight", "time", "when", "date")

_CITY_DINING: Dict[str, List[str]] = {
    "tokyo": [
        "🍜 ראמן איכותי בשינג'וקו (אפשרות כשרה/ידידותית)",
        "🍣 סושי/טמפורה מוקפדת בגינזה",
        "🥗 בית חב״ד טוקיו — ארוחה כשרה מלאה",
        "🏙️ ביסטרו עם נוף פנורמי בשיבויה",
    ],
    "rome": [
        "🍝 מסעדה איטלקית כשרה בגטו היהודי",
        "🍕 פיצרייה בוטיק באזור טרסטוורה",
        "🥗 בית חב״ד רומא — ערב חברתי",
        "🍷 טרטוריה מקומית ליד כיכר נאבונה",
    ],
    "paris": [
        "🥐 ביסטרו כשר ברובע המארה (Le Marais)",
        "🍷 מסעדת שף צרפתית מול הסן",
        "🥗 בית חב״ד פריז — ארוחה מסורתית",
        "🍰 בראסרי קלאסי וקינוחים במונמארטר",
    ],
}
_CITY_ALIASES = {
    "tokyo": ("טוקיו", "יפן", "tokyo", "japan"),
    "rome": ("רומא", "איטליה", "rome", "italy"),
    "paris": ("פריז", "צרפת", "paris", "france"),
}


def build_poll_options(topic: str) -> List[str]:
    """Generate 4 contextual Hebrew poll options for a travel group topic."""
    clean, low = (topic or "").strip(), (topic or "").strip().lower()
    if any(k in low for k in _DINING_KW):
        city = next((k for k, v in _CITY_ALIASES.items() if any(a in low for a in v)), None)
        if city:
            return list(_CITY_DINING[city])
        return ["🍽️ מסעדה מקומית מומלצת במרכז", "🥗 מסעדה כשרה / בית חב״ד",
                "🍕 אוכל רחוב ושווקי אוכל", "✨ מסעדת שף לאווירה חגיגית"]
    if any(k in low for k in _HOTEL_KW):
        return ["🏨 מלון בוטיק במרכז העיר", "✡️ מלון קרוב לבית חב״ד (מפתח מכני)",
                "🛎️ ריזורט מפנק עם ספא", "🏠 דירה מרווחת לכל הקבוצה"]
    if any(k in low for k in _ACTIVITY_KW):
        return ["🏛️ סיור תרבות, היסטוריה ומוזיאונים", "🛍️ שופינג ושווקים מקומיים",
                "🌿 טבע, תצפית שקיעה ופארק", "😌 בוקר רגוע וספא / קפה"]
    if any(k in low for k in _TIMING_KW):
        return ["🌅 מוקדם בבוקר (08:00–10:00)", "☀️ לקראת צהריים (11:00–13:00)",
                "🌤️ אחר הצהריים (15:00–17:00)", "🌙 בערב (19:30+)"]
    return [f"👍 בעד — {clean[:48]}", "🔄 חלופה קרובה יותר למרכז",
            "🕒 גמיש/ה — מתי שנוח לקבוצה", "⏸️ נדחה להחלטה מאוחר יותר"]


async def handle_poll_command(
    client: TelegramBotClient,
    chat_id: str | int,
    topic: str,
    chat_type: str = "group",
    is_anonymous: bool = False,
) -> Dict[str, Any]:
    """Handle /poll <topic> by creating a native Telegram poll (non-anonymous in groups)."""
    cid, clean_topic = str(chat_id), (topic or "").strip()
    if not clean_topic:
        await client.send_message(
            cid, "🗳️ שימוש: <code>/poll ארוחת ערב בטוקיו</code>\nניצור סקר מובנה לקבוצה עם 4 אפשרויות מותאמות."
        )
        return {"status": "invalid_arg", "action": "poll", "chat_id": cid}
    options = build_poll_options(clean_topic)
    is_group = chat_type in ("group", "supergroup") or cid.startswith("-")
    anon = False if is_group else bool(is_anonymous)
    res = await client.send_poll(
        chat_id=cid, question=f"🗳️ {clean_topic}"[:300], options=options,
        is_anonymous=anon, allows_multiple_answers=False,
    )
    return {
        "status": "ok" if res.get("ok") else "error", "action": "poll", "chat_id": cid,
        "topic": clean_topic, "options": options, "is_anonymous": anon, "poll_result": res,
    }


def _load_room_split(room_code: str) -> Optional[Dict[str, Any]]:
    code = (room_code or "").strip()
    if not code:
        return None
    try:
        with get_db_session() as db:
            room = db.query(GroupRoomModel).filter(GroupRoomModel.token == code).first()
            if not room or room.is_revoked:
                return None
            trip = db.query(SavedTripModel).filter(SavedTripModel.session_id == room.session_id).first()
            payload = json.loads(trip.plan_payload_json or "{}") if trip and trip.plan_payload_json else {}
            bd = payload.get("breakdown") or {}
            raw = json.loads(compute_group_cost_split(
                travelers=int(room.travelers_count or 2),
                flight_cost_per_trip=float(bd.get("flights") or 550.0),
                hotel_cost_total=float(bd.get("accommodation") or 700.0),
                activities_cost_total=float(bd.get("activities") or 150.0),
                duration_days=int(trip.duration_days if trip else (payload.get("duration_days") or 7)),
                fx_ils_rate=EXCHANGE_RATES["ILS"], fx_eur_rate=EXCHANGE_RATES["EUR"],
            ))
            return {
                "source": "live_group_room", "room_code": room.token,
                "title": room.title or f"טיול משותף: {room.destination}",
                "destination": room.destination or "היעד שלכם",
                "share_url": f"{settings.effective_frontend_url.rstrip('/')}/room/{room.token}", "split": raw,
            }
    except Exception as exc:
        logger.warning("Group room lookup failed, using fallback: %s", exc)
        return None


def _fallback_room_split(room_code: str) -> Dict[str, Any]:
    profiles = [{"name": n, "age_group": "adult"} for n in ("דניאל", "נועה", "תום")]
    raw = json.loads(compute_group_cost_split(
        travelers=3, flight_cost_per_trip=520.0, hotel_cost_total=680.0, activities_cost_total=160.0,
        duration_days=6, traveler_profiles=profiles,
        fx_ils_rate=EXCHANGE_RATES["ILS"], fx_eur_rate=EXCHANGE_RATES["EUR"],
    ))
    return {
        "source": "deterministic_fallback",
        "room_code": (room_code or "").strip() or "DEMO-GROUP",
        "title": "חדר טיול קבוצתי (הדמיה)", "destination": "רומא",
        "share_url": f"{settings.effective_frontend_url.rstrip('/')}/room", "split": raw,
    }


def _render_split_html(info: Dict[str, Any]) -> str:
    sp = info["split"]
    lines = [
        f"💸 <b>פיצול הוצאות קבוצתי — {html.escape(str(info['title']))}</b>",
        f"📍 יעד: {html.escape(str(info['destination']))} | 🔑 קוד חדר: "
        f"<code>{html.escape(str(info['room_code']))}</code>",
        f"👥 נוסעים: {sp['travelers_count']} | 🏨 חדרים: {sp['rooms_needed']}", "",
        f"<b>סה״כ:</b> ₪{sp['group_total_ils']:,.0f} | "
        f"${sp['group_total_usd']:,.0f} | €{sp['group_total_eur']:,.0f}",
        "", "<b>חלק לכל משתתף:</b>",
    ]
    for p in sp.get("per_person", []):
        name = html.escape(str(p["name"]))
        lines.append(
            f"• {name} ({p['share_pct']}%): ₪{p['share_ils']:,.0f} | "
            f"${p['share_usd']:,.0f} | €{p['share_eur']:,.0f}"
        )
    if sp.get("settlement_ledger"):
        lines.extend(["", "<b>סגירת חשבון (Bit / PayBox):</b>"])
        for s in sp["settlement_ledger"][:4]:
            src, dst = html.escape(str(s["from_traveler"])), html.escape(str(s["to_traveler"]))
            lines.append(f"↩️ {src} ➜ {dst}: ₪{s['amount_ils']:,.0f} (${s['amount_usd']:,.0f})")
    lines.append(f"\n🔗 <a href=\"{html.escape(info['share_url'])}\">פתיחת חדר הטיול המשותף</a>")
    if info["source"] == "deterministic_fallback":
        lines.append("<i>ℹ️ הערכת דמו. העבירו קוד חדר פעיל: <code>/split ROOM_TOKEN</code></i>")
    return "\n".join(lines)


async def handle_split_command(client: TelegramBotClient, chat_id: str | int, room_code: str = "") -> Dict[str, Any]:
    """Handle /split [room_code] with ILS/USD/EUR balances from Live Group Trip Room."""
    cid = str(chat_id)
    info = _load_room_split(room_code) or _fallback_room_split(room_code)
    sp = info["split"]
    await client.send_message(cid, _render_split_html(info))
    return {
        "status": "ok", "action": "split", "chat_id": cid, "room_code": info["room_code"],
        "source": info["source"], "travelers_count": sp["travelers_count"],
        "currency_totals": {"ILS": sp["group_total_ils"], "USD": sp["group_total_usd"], "EUR": sp["group_total_eur"]},
    }
