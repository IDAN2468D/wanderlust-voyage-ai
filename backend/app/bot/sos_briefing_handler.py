"""
Instant /sos Emergency Card and /morning Daily Briefing handler.
Zero external network blocking on emergencies; Hebrew RTL HTML with DD/MM/YYYY dates.
"""
import html
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional

from app.bot.telegram_client import TelegramBotClient

MFA_HOTLINE = "+972 2 530 3155"
_MORNING_SUBS: Dict[str, Dict[str, Any]] = {}

_SOS_HUBS: Dict[str, Dict[str, str]] = {
    "rome": {
        "label": "רומא, איטליה", "police": "112 / 113", "ambulance": "118",
        "embassy": "שגרירות ישראל ברומא: +39 06 3619 8500 (Via Michele Mercati 14)",
        "chabad": "בית חב״ד רומא — הגטו היהודי (Portico d'Ottavia)",
        "phrase": "Aiuto! Chiamate un'ambulanza / la polizia",
        "phonetics": "אַיוּטוֹ! קְיָאמָאטֶה אוּנ'אַמְבּוּלָנְצָה / לָה פּוֹלִיצְיָה",
        "rights": "תקנת EU261 (פיצוי עד €600 בעיכוב 3+ שעות) + חוק טיבי לטיסות מ/אל ישראל.",
        "weather": "16–24°C, בהיר ונעים", "attire": "שכבות קלות, צעיף לכנסיות ונעלי הליכה",
        "packing": "בקבוק מים למילוי במזרקות Nasoni ומטען נייד", "first_stop": "פיאצה נאבונה והפנתיאון (09:00)",
    },
    "tokyo": {
        "label": "טוקיו, יפן", "police": "110", "ambulance": "119",
        "embassy": "שגרירות ישראל בטוקיו: +81 3 3264 0911 (Nibancho 3, Chiyoda)",
        "chabad": "בית חב״ד טוקיו — רובע מינאטו (Moto-Azabu)",
        "phrase": "助けて！救急車 / 警察を呼んでください",
        "phonetics": "טָאסְקֶטֶה! קְיוּקְיוּשָׁה / קֶייסָאצוּ אוֹ יוֹנְדֶה קוּדָסָאי",
        "rights": "חוק טיבי (שירותי התעופה) לטיסות TLV–NRT/HND — פיצוי, לינה ושתייה בעיכוב.",
        "weather": "15–23°C, נעים ומעונן חלקית", "attire": "נעליים נוחות לחליצה מהירה ושכבת רוח דקה",
        "packing": "כרטיס Suica/Pasmo, מטרייה קומפקטית ומתאם Type A", "first_stop": "מקדש סנסו-ג'י באסקוסה (08:30)",
    },
    "paris": {
        "label": "פריז, צרפת", "police": "17 / 112", "ambulance": "15 / 112",
        "embassy": "שגרירות ישראל בפריז: +33 1 40 76 55 00 (3 Rue Rabelais)",
        "chabad": "בית חב״ד פריז — רובע המארה (Le Marais)",
        "phrase": "Au secours ! Appelez une ambulance / la police",
        "phonetics": "אוֹ סְקוּר! אַפְּלֶה אוּן אַמְבּוּלָנְס / לָה פּוֹלִיס",
        "rights": "תקנת EU261 (עד €600) + חוק טיבי לטיסות מ/אל נתב״ג.",
        "weather": "12–19°C, אביבי מעונן חלקית", "attire": "אלגנט-קז'ואל עם ז'קט קל לערב",
        "packing": "מטרייה מתקפלת, ארנק פנימי במטרו וכרטיס Navigo", "first_stop": "אי הסן וקתדרלת נוטרדאם (09:30)",
    },
    "london": {
        "label": "לונדון, בריטניה", "police": "999 / 112", "ambulance": "999 / 112",
        "embassy": "שגרירות ישראל בלונדון: +44 20 7957 9500 (2 Palace Green)",
        "chabad": "בית חב״ד בלומסברי / גולדרס גרין (NW11)",
        "phrase": "Help! Please call an ambulance / the police",
        "phonetics": "הֶלְפּ! פְּלִיז קוֹל אֶן אַמְבּוּלֶנְס / דֶה פּוֹלִיס",
        "rights": "תקנת UK261 (פיצוי עד £520) + חוק טיבי לטיסות ישירות מ/אל ישראל.",
        "weather": "10–17°C, קריר עם סיכוי לטפטוף", "attire": "שכבות ומעיל גשם דק, נעליים אטומות",
        "packing": "מתאם Type G בריטי, מטרייה ואשראי ללא מגע ל-Tube", "first_stop": "שוק בורו וקובנט גארדן (09:00)",
    },
    "athens": {
        "label": "אתונה, יוון", "police": "100 / 112", "ambulance": "166 / 112",
        "embassy": "שגרירות ישראל באתונה: +30 210 670 5155 (1 Marathonodromon)",
        "chabad": "בית חב״ד אתונה — רחוב איסופו 10, פסירי",
        "phrase": "Βοήθεια! Καλέστε ασθενοφόρο / αστυνομία",
        "phonetics": "ווֹאִיתְיָה! קָאלֶסְטֶה אַסְתֶנוֹפוֹרוֹ / אַסְטִינוֹמִיָה",
        "rights": "תקנת EU261 + חוק טיבי לטיסות קצרות מ/אל נתב״ג.",
        "weather": "19–27°C, שמשי ים-תיכוני", "attire": "בגדים קלים, כובע ונעלי הליכה לאבני השיש",
        "packing": "משקפי שמש, קרם הגנה ובקבוק מים", "first_stop": "האקרופוליס ומוזיאון האקרופוליס (08:30)",
    },
    "new york": {
        "label": "ניו יורק, ארה״ב", "police": "911", "ambulance": "911",
        "embassy": "הקונסוליה הישראלית בניו יורק: +1 212 499 5400",
        "chabad": "בית חב״ד אפר ווסט סייד / מידטאון מנהטן",
        "phrase": "Help! Please call 911 — I need an ambulance / police",
        "phonetics": "הֶלְפּ! פְּלִיז קוֹל נַיין וַואן וַואן",
        "rights": "חוק טיבי לטיסות TLV–JFK/EWR + כללי DOT לאיחורים ופיצוי כבודה.",
        "weather": "13–21°C, נעים וממוזג", "attire": "שכבות נוחות וסניקרס להליכות ארוכות",
        "packing": "מתאם Type A, אשראי לסאבוויי (OMNY) ועותק ESTA", "first_stop": "סנטרל פארק (09:00)",
    },
}

_ALIASES: Dict[str, str] = {
    "רומא": "rome", "איטליה": "rome", "italy": "rome", "milan": "rome", "מילאנו": "rome",
    "טוקיו": "tokyo", "יפן": "tokyo", "japan": "tokyo", "osaka": "tokyo", "kyoto": "tokyo",
    "פריז": "paris", "צרפת": "paris", "france": "paris",
    "לונדון": "london", "אנגליה": "london", "בריטניה": "london", "uk": "london",
    "אתונה": "athens", "יוון": "athens", "greece": "athens",
    "ניו יורק": "new york", "ארה\"ב": "new york", "nyc": "new york", "usa": "new york",
}


def _match_sos_hub(destination: str) -> tuple[str, Dict[str, str]]:
    raw, low = (destination or "").strip(), (destination or "").strip().lower()
    for key in _SOS_HUBS:
        if key in low:
            return key, _SOS_HUBS[key]
    for alias, key in _ALIASES.items():
        if alias in low or alias in raw:
            return key, _SOS_HUBS[key]
    label = raw or "יעד בינלאומי"
    return "generic", {
        "label": label, "police": "112 / 911", "ambulance": "112",
        "embassy": f"מוקד חירום משרד החוץ (24/7): {MFA_HOTLINE}",
        "chabad": f"בית חב״ד {label} — לאיתור מיקום עדכני: chabad.org",
        "phrase": "Help! Please call the police / an ambulance",
        "phonetics": "הֶלְפּ! פְּלִיז קוֹל דֶה פּוֹלִיס / אֶן אַמְבּוּלֶנְס",
        "rights": "חוק טיבי לטיסות מ/אל ישראל ותקנת EU261 בטיסות מאירופה.",
        "weather": "18–25°C, נעים לסיור עירוני", "attire": "לבוש שכבות נוח ונעלי הליכה",
        "packing": "דרכון בתוקף, מתאם אוניברסלי וסוללת גיבוי", "first_stop": "סיור היכרות במרכז העיר (09:00)",
    }


def _render_sos_html(hub: Dict[str, str]) -> str:
    return "\n".join([
        f"🚨 <b>כרטיס חירום מיידי — {html.escape(hub['label'])}</b>", "",
        f"👮 משטרה: <code>{html.escape(hub['police'])}</code> | 🚑 אמבולנס: <code>{html.escape(hub['ambulance'])}</code>",
        f"🇮🇱 {html.escape(hub['embassy'])}", f"☎️ משרד החוץ (24/7): <code>{MFA_HOTLINE}</code>",
        f"✡️ {html.escape(hub['chabad'])}", "",
        f"🗣️ <b>משפט מצוקה מקומי:</b>\n<code>{html.escape(hub['phrase'])}</code>",
        f"🔊 הגייה: <i>{html.escape(hub['phonetics'])}</i>", "",
        f"⚖️ <b>זכויות טיסה:</b> {html.escape(hub['rights'])}",
        "💡 <i>במקרה חירום — חייגו למוקד המקומי ושתפו מיקום חי (📍).</i>",
    ])


async def handle_sos_command(client: TelegramBotClient, chat_id: str | int, destination: str = "") -> Dict[str, Any]:
    """Handle /sos [destination] with immediate Hebrew RTL HTML emergency card."""
    cid = str(chat_id)
    key, hub = _match_sos_hub(destination)
    await client.send_message(cid, _render_sos_html(hub))
    return {"status": "ok", "action": "sos", "chat_id": cid, "destination": hub["label"], "matched_hub": key,
            "police": hub["police"], "ambulance": hub["ambulance"], "embassy": hub["embassy"]}


def build_morning_digest_html(destination: str = "רומא", target_date: Optional[date] = None) -> str:
    """Build Hebrew RTL daily morning briefing HTML with DD/MM/YYYY date."""
    _, hub = _match_sos_hub(destination)
    date_str = (target_date or datetime.now(timezone.utc).date()).strftime("%d/%m/%Y")
    return "\n".join([
        f"☀️ <b>תדריך בוקר יומי — {html.escape(hub['label'])}</b> ({date_str})", "",
        f"🌡️ <b>מזג אוויר:</b> {html.escape(hub['weather'])}", f"👕 <b>לבוש:</b> {html.escape(hub['attire'])}",
        f"🎒 <b>טיפ אריזה:</b> {html.escape(hub['packing'])}", f"📍 <b>תחנה ראשונה:</b> {html.escape(hub['first_stop'])}",
        "", "🚨 <i>לכרטיס חירום מיידי שלחו <code>/sos</code></i>",
    ])


def set_morning_preference(chat_id: str | int, enabled: bool, destination: Optional[str] = None) -> Dict[str, Any]:
    cid = str(chat_id)
    existing = _MORNING_SUBS.get(cid, {})
    dest = (destination or existing.get("destination") or "רומא").strip()
    _MORNING_SUBS[cid] = {"enabled": bool(enabled), "destination": dest}
    return dict(_MORNING_SUBS[cid])


def get_morning_preference(chat_id: str | int) -> Dict[str, Any]:
    return dict(_MORNING_SUBS.get(str(chat_id), {"enabled": False, "destination": "רומא"}))


async def handle_morning_command(client: TelegramBotClient, chat_id: str | int, arg: str = "") -> Dict[str, Any]:
    """Handle /morning on|off [destination] and return instant preview digest when enabled."""
    cid = str(chat_id)
    parts = (arg or "").strip().split(maxsplit=1)
    mode = parts[0].lower() if parts else ""
    dest_arg = parts[1].strip() if len(parts) > 1 else ""
    if mode not in ("on", "off"):
        await client.send_message(cid, "☀️ שימוש: <code>/morning on רומא</code> או <code>/morning off</code>")
        return {"status": "invalid_arg", "action": "morning", "chat_id": cid}
    enabled = mode == "on"
    pref = set_morning_preference(cid, enabled=enabled, destination=dest_arg or None)
    if not enabled:
        await client.send_message(cid, "🌙 תדריכי הבוקר היומיים כובו עבור הצ׳אט הזה.")
        return {"status": "ok", "action": "morning", "chat_id": cid,
                "enabled": False, "destination": pref["destination"]}
    digest = build_morning_digest_html(pref["destination"])
    await client.send_message(cid, f"✅ <b>תדריך בוקר הופעל!</b>\n\n{digest}")
    return {
        "status": "ok", "action": "morning", "chat_id": cid, "enabled": True,
        "destination": pref["destination"], "date": datetime.now(timezone.utc).strftime("%d/%m/%Y"),
    }


async def send_morning_briefings(
    client: TelegramBotClient,
    chat_ids: Optional[List[str]] = None,
    default_destination: str = "רומא",
) -> Dict[str, Any]:
    """Broadcast daily morning digest to opted-in subscribers or explicit chat_ids."""
    targets = (
        [str(c) for c in chat_ids] if chat_ids is not None
        else [cid for cid, p in _MORNING_SUBS.items() if p.get("enabled")]
    )
    today = datetime.now(timezone.utc).date()
    sent = 0
    for cid in targets:
        dest = _MORNING_SUBS.get(cid, {}).get("destination") or default_destination
        res = await client.send_message(cid, build_morning_digest_html(dest, target_date=today))
        sent += 1 if res.get("ok") else 0
    return {
        "status": "ok", "mode": "live" if client.is_configured else "simulated",
        "targeted": len(targets), "sent": sent, "date": today.strftime("%d/%m/%Y")}
