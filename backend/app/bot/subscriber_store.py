"""
SQLAlchemy repository helpers for TelegramSubscriberModel (telegram_subscribers)
and static Hebrew bot copy used by TelegramVacationBotService.
"""
import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from app.core.config import settings
from app.db.database import get_db_session
from app.db.models import TelegramSubscriberModel

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
HELP_INTENT_RE = re.compile(
    r"(איזה משימות|מה אתה יודע|מה אפשר לעשות|איך משתמשים|יכולות|פקודות|תפריט|what can you do|capabilities)",
    re.IGNORECASE,
)


def is_help_intent(text: str) -> bool:
    """Return True when free-text asks about bot capabilities, commands, or menu."""
    return bool(text and HELP_INTENT_RE.search(text))


HELP_TEXT_HE = (
    "✈️ <b>ברוכים הבאים לבוט החופשות של Wanderlust Voyage AI!</b>\n\n"
    "פקודות זמינות:\n"
    "• <code>/search בודפשט עד 4000 כשר</code> — חיפוש חכם לפי יעד, תקציב וכשרות\n"
    "• <code>/plan שבוע ברומא באוקטובר לזוג שומר שבת עד 7500</code> — תכנון מסלול מלא ע״י צוות הסוכנים\n"
    "• <code>/watch טיסות ישירות לטוקיו עד 3400</code> — התראת מחיר ורדאר דילים פרואקטיבי\n"
    "• <code>/calendar רומא 15/10/2026 6</code> — הוספת חופשה ל-Google Calendar, קובץ <code>.ics</code> ומפה\n"
    "• <code>/poll ארוחת ערב בטוקיו</code> — סקר הצבעה מהיר לקבוצת הטיול\n"
    "• <code>/split [room_code]</code> — סיכום הוצאות קבוצתיות ב-₪ / $ / €\n"
    "• <code>/sos רומא</code> — כרטיס חירום מיידי (משטרה, אמבולנס, שגרירות, חב״ד)\n"
    "• <code>/morning on רומא</code> | <code>/morning off</code> — תדריך בוקר יומי (מזג אוויר ולבוש)\n"
    "• <code>/translate יפנית</code> | <code>/tr it</code> | <code>/translate off</code> — מתרגם קולי חי דו-כיווני עם הגייה בעברית\n"
    "• <code>/voice on</code> | <code>/voice off</code> — הפעלה/כיבוי של תשובות קוליות אוטומטיות\n"
    "• <code>/phrasebook טוקיו allergy</code> — שיחון נסיעות קולי (כשרות, אלרגיות, מונית, מלון, רפואי, חירום)\n"
    "• <b>Super-Swarm V2:</b> <code>/sniper</code> (ציד מחירים) · <code>/guide</code> (מדריך GPS קולי) · <code>/claim</code> (פיצוי טיסות) · <code>/shabbat</code> (זמני שבת וכשרות) · <code>/diary</code> (יומן מסע ו-3D) · <code>/radar</code> (רדאר הונאות והמרות)\n"
    "• <code>/tourvideo preview</code> | <code>/tourvideo cinematic רומא, פריז</code> — סרטון סיור 3D (MP4)\n"
    "• <code>/autoswap רומא [DD/MM/YYYY]</code> — סריקת גשם/חום/שביתות והצעת חלופה מקורה באישור HITL\n"
    "• <code>/multicity רומא, פירנצה, ונציה</code> — אופטימיזציית Open-Jaw ורכבת מהירה מול טיסה\n"
    "• <code>/lens</code> (+ תמונה עד 5MB) — פענוח מכונות כרטיסים, שלטי ZTL, מוצרים ותרופות (זמני בזיכרון בלבד)\n"
    "• <code>/baggage Wizz Air 55x40x20 9.5kg</code> (+ תמונה אופציונלית) — בודק כבודה ל-15 חברות מנתב״ג וחיסכון קנס שער\n"
    "• <code>/lounge LHR</code> | <code>/lounge DXB 8</code> — טרקליני כרטיס אשראי וחישוב יציאה לעיר בקונקשן\n"
    "• <code>/vault רומא 15/07/2027 5</code> — כספת אופליין להורדה: כרטיסי מונית, חירום והמרת מטבע בלי רשת\n"
    "• <code>/vat</code> — מעקב החזר מע״מ (Duty-Free) על קבלות\n"
    "• <code>/fineprint</code> — בדיקת אותיות קטנות, מס תיירות, פיקדון ותזכורת T-48h לביטול חינם\n"
    "• <code>/bleisure [שם טיול]</code> — פיצול הוצאות עבודה מול פנאי, תקרות אש״ל/מלון ודוח CSV\n"
    "• <code>/jetlag Tokyo 10/04/2027</code> — תוכנית הסתגלות לג׳ט-לג + קובץ <code>.ics</code>\n"
    "• <code>/family Athens toddler senior stroller</code> — איזון הליכה, מנוחה ונגישות עגלות למשפחה\n"
    "• <code>/seats LY001 legroom</code> — מדריך מושבים חכם לפי דגם מטוס, צד שמש ו-Wi-Fi\n"
    "• <code>/hoteltwin Hotel Eden, Rome 15/07/2027</code> — תאום 3D למלון: שמש, רעש ונגישות רגלית\n"
    "• <code>/dna [בוטיק שקט שומר שבת]</code> — ייצוא דרכון Traveler DNA חתום (ללא PII) לשיתוף A2A\n"
    "• <code>/deals</code> — 3 הדילים החמים ביותר כרגע\n"
    "• <code>/setemail name@example.com</code> — שמירת מייל לשליחת חבילות\n"
    "• <code>/alerts on</code> | <code>/alerts off</code> — הפעלה/כיבוי של התראות דילים\n"
    "• <code>/help</code> — הצגת תפריט זה\n\n"
    "📍 <b>שיתוף מיקום חי:</b> שלחו סיכת מיקום לקבלת כשרות/חב״ד, תחבורה, התראות בטיחות ומפות\n"
    "📄 <b>ייבוא PDF:</b> שלחו כרטיס טיסה או שובר מלון (עד 5MB) לחילוץ תאריכים, התראות ו-<code>.ics</code>\n"
    "📸 <b>צילום מסך (Lookbook):</b> שלחו תמונה של יעד או מלון ונתאים חבילות עם 10% הנחה\n"
    "🎙️ <b>הודעה קולית:</b> הקליטו בקשת חופשה בעברית או באנגלית ונאתר לכם את הדיל המתאים\n"
    "💡 ניתן גם לשלוח הודעה חופשית בעברית או באנגלית, למשל: <i>ספא רומנטי עד 4500</i>"
)


def upsert_subscriber(
    chat_id: str,
    username: Optional[str] = None,
    email: Optional[str] = None,
    alerts_enabled: Optional[bool] = None,
    max_price_ils: Optional[float] = None,
    shabbat_only: Optional[bool] = None,
) -> Dict[str, Any]:
    cid = str(chat_id)
    with get_db_session() as db:
        sub = db.query(TelegramSubscriberModel).filter(TelegramSubscriberModel.chat_id == cid).first()
        if sub is None:
            sub = TelegramSubscriberModel(chat_id=cid, telegram_username=username)
            db.add(sub)
        if username is not None:
            sub.telegram_username = username
        if email is not None:
            sub.email = email
        if alerts_enabled is not None:
            sub.alerts_enabled = alerts_enabled
        if max_price_ils is not None:
            sub.max_price_ils = max_price_ils
        if shabbat_only is not None:
            sub.shabbat_only = shabbat_only
        db.commit()
        db.refresh(sub)
        return {
            "chat_id": sub.chat_id,
            "telegram_username": sub.telegram_username,
            "email": sub.email,
            "alerts_enabled": sub.alerts_enabled,
            "max_price_ils": sub.max_price_ils,
            "shabbat_only": sub.shabbat_only,
        }


def resolve_recipient_email(chat_id: str, explicit_email: Optional[str] = None) -> str:
    if explicit_email and EMAIL_RE.match(explicit_email.strip()):
        return explicit_email.strip()
    with get_db_session() as db:
        sub = db.query(TelegramSubscriberModel).filter(TelegramSubscriberModel.chat_id == str(chat_id)).first()
        if sub and sub.email and EMAIL_RE.match(sub.email.strip()):
            return sub.email.strip()
    default_email = (getattr(settings, "TELEGRAM_DEFAULT_EMAIL", "") or "").strip()
    return default_email if EMAIL_RE.match(default_email) else ""


def get_subscriber_counts() -> Tuple[int, int]:
    with get_db_session() as db:
        total = db.query(TelegramSubscriberModel).count()
        active = db.query(TelegramSubscriberModel).filter(TelegramSubscriberModel.alerts_enabled.is_(True)).count()
    return total, active


def list_active_alert_subscribers() -> List[Tuple[str, Optional[float], bool]]:
    with get_db_session() as db:
        subs = db.query(TelegramSubscriberModel).filter(TelegramSubscriberModel.alerts_enabled.is_(True)).all()
        return [(s.chat_id, s.max_price_ils, bool(s.shabbat_only)) for s in subs]


def mark_digest_sent(chat_id: str, sent_at: datetime) -> None:
    with get_db_session() as db:
        row = db.query(TelegramSubscriberModel).filter(TelegramSubscriberModel.chat_id == str(chat_id)).first()
        if row:
            row.last_digest_at = sent_at
            db.commit()


_VOICE_PREFS: Dict[str, Dict[str, Any]] = {}


def get_voice_prefs(chat_id: str | int) -> Dict[str, Any]:
    """Return per-chat voice reply and live translator session preferences."""
    base: Dict[str, Any] = {
        "voice_reply_enabled": True,
        "voice_text_enabled": False,
        "translator_source_lang": None,
        "translator_target_lang": None,
    }
    stored = _VOICE_PREFS.get(str(chat_id))
    return {**base, **stored} if stored else base


def set_voice_reply_enabled(chat_id: str | int, enabled: bool) -> Dict[str, Any]:
    """Toggle automatic spoken concierge replies for the chat."""
    cid = str(chat_id)
    prefs = get_voice_prefs(cid)
    prefs["voice_reply_enabled"] = bool(enabled)
    prefs["voice_text_enabled"] = bool(enabled)
    _VOICE_PREFS[cid] = prefs
    return dict(prefs)


def set_translator_session(
    chat_id: str | int,
    source_lang: Optional[str],
    target_lang: Optional[str],
) -> Dict[str, Any]:
    """Activate bidirectional translator session or clear it when either lang is None."""
    cid = str(chat_id)
    prefs = get_voice_prefs(cid)
    if not source_lang or not target_lang:
        prefs["translator_source_lang"] = None
        prefs["translator_target_lang"] = None
    else:
        prefs["translator_source_lang"] = str(source_lang).lower().strip()
        prefs["translator_target_lang"] = str(target_lang).lower().strip()
    _VOICE_PREFS[cid] = prefs
    return dict(prefs)
