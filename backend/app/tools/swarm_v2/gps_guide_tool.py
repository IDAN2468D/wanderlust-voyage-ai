"""Agent #42 — Live GPS Audio Tour Guide (/guide).

STRICT PRIVACY INVARIANT:
- Pure Haversine matching in RAM only; NEVER imports swarm_v2_store or SQLAlchemy.
- NEVER logs raw lat/lon coordinates anywhere (not even DEBUG/ERROR).
- Ephemeral per-(chat_id, poi_id) cooldown cache (30 min TTL).
"""
import html
import math
import time
from typing import Any, Optional

from .gps_dynamic_lookup import (
    DYNAMIC_RADIUS_M,
    build_hebrew_narration,
    discover_dynamic_poi_async,
    format_guide_caption,
)
from .schemas import GuideAudioResponse, GuidePoiMatch

DEFAULT_RADIUS_M = 250.0
COOLDOWN_SECONDS = 1800
MAX_SCRIPT_WORDS = 80
MAX_VOICE_BYTES = 1_000_000

_COOLDOWN_CACHE: dict[tuple[int, str], float] = {}

# (poi_id, name, city, lat, lon, tip_he, script_he)
_POI_CATALOG: tuple[tuple[str, str, str, float, float, str, str], ...] = (
    ("rom_colosseum", "הקולוסיאום", "Rome", 41.8902, 12.4922, "תצפית שקיעה נהדרת מגשר Via Nicola Salvi וקפה ב-Caffè Propaganda.", "אתם עומדים מול הקולוסיאום, האמפיתיאטרון העתיק הגדול בעולם שנחנך בשנת 80 לספירה. כחמישים אלף צופים מילאו כאן את היציעים לצפות בגלדיאטורים ובמחזות מרהיבים. שימו לב לקשתות המסופררות שהיו כרטיס הכניסה הקדום."),
    ("rom_trevi", "מזרקת טרווי", "Rome", 41.9009, 12.4833, "הגיעו מוקדם לצילום נקי וקנו ג'לטו איכותי ב-Gelateria Valentino.", "מזרקת טרווי הושלמה במאה השמונה עשרה ומציגה את האל אוקיאנוס במרכבת צדף. לפי המסורת, זריקת מטבע אחד מעבר לכתף שמאל מבטיחה שתחזרו לרומא."),
    ("rom_pantheon", "הפנתאון", "Rome", 41.8986, 12.4769, "שבו לאספרסו קצר ב-Sant'Eustachio Il Caffè ממש מאחורי הכיכר.", "הכיפה העצומה של הפנתאון עומדת כבר כמעט אלפיים שנה והיא עדיין כיפת הבטון הבלתי מזוין הגדולה בעולם. הביטו למעלה לאוקולוס — הפתח המרכזי שמכניס אור שמש וגשם ישירות לרצפת השיש."),
    ("par_eiffel", "מגדל אייפל", "Paris", 48.8584, 2.2945, "הזווית היפה ביותר לצילום נמצאת ב-Rue de l'Université או מרחבת טרוקדרו.", "מגדל אייפל נבנה לתערוכה העולמית של 1889 ואמור היה לעמוד עשרים שנה בלבד. גוסטב אייפל הפך אותו למעבדת רוח ורדיו וכך הציל את המגדל שהפך לסמלה של פריז."),
    ("par_louvre", "פירמידת הלובר", "Paris", 48.8606, 2.3376, "קרואסון טרי ב-Café Marly מול החצר הפנימית בשעות אחר הצהריים.", "פירמידת הזכוכית שעיצב איי אם פיי ב-1989 עוררה סערה ציבורית כשהוקמה בלב הארמון ההיסטורי. היום היא מאחדת את שלושת אגפי המוזיאון ומכניסה אור טבעי למבואה התת קרקעית."),
    ("par_sacre", "בזיליקת סאקרה קר", "Paris", 48.8867, 2.3431, "תצפית פנורמית בחינם על כל פריז מהמדרגות העליונות לפני השקיעה.", "בזיליקת סאקרה קר יושבת בראש גבעת מונמארטר ואבניה מתבהרות בכל פעם שיורד גשם. לפני מאה שנה הסתובבו כאן פיקאסו וואן גוך והשאירו שכונה של אמנות וסיפורים."),
    ("lon_tower_bridge", "גשר המצודה", "London", 51.5055, -0.0754, "קפה ומאפה ב-WatchHouse בצד הדרומי עם פריים ישר אל המגדלים.", "גשר המצודה נפתח ב-1894 ומאז הוא מתרומם מאות פעמים בשנה כדי לאפשר לאוניות גבוהות לחצות את התמזה. סגנונו הגותי הוויקטוריאני הותאם בכוונה למצודת לונדון הסמוכה."),
    ("lon_big_ben", "ביג בן", "London", 51.5007, -0.1246, "עצירת צילום קלאסית מאמצע גשר וסטמינסטר בשעה כחולה.", "השם ביג בן שייך למעשה לפעמון הענק שבתוך מגדל אליזבת, ולא לשעון עצמו. הפעמון מצלצל כבר מאז 1859 והצליל שלו הפך לקול המזוהה ביותר עם לונדון."),
    ("tok_sensoji", "מקדש סנסו-ג'י", "Tokyo", 35.7148, 139.7967, "מאצ'ה לאטה ב-Suzukien וצילום הפנס האדום הענק מוקדם בבוקר.", "סנסו-ג'י הוא המקדש הבודהיסטי העתיק ביותר בטוקיו, ושורשיו חוזרים לשנת 645. לפני הכניסה עוברים ברחוב נאקאמיסה המלא בחטיפים יפניים מסורתיים ובעבודות יד בנות מאות שנים."),
    ("tok_shibuya", "מעבר שיבויה", "Tokyo", 35.6595, 139.7004, "תצפית מלמעלה ממרפסת Shibuya Sky או מקומה שנייה של בית הקפה שבפינה.", "מעבר החצייה של שיבויה הוא הצומת העמוס ביותר בעולם, ובכל אור ירוק חוצים כאן עד אלפיים וחמש מאות איש בבת אחת. מדהים לראות איך הסדר היפני הופך את ההמון לריקוד שקט ומדויק."),
    ("bcn_sagrada", "סגרדה פמיליה", "Barcelona", 41.4036, 2.1744, "צילום ההשתקפות הכי יפה מגיע מפארק Plaça de Gaudí שממול.", "אנטוני גאודי הקדיש יותר מארבעים שנה לחיזיון הארכיטקטוני הזה וידע שלא יזכה לראות את סיומו. עמודי הפנים בנויים כמו גזעי עצים ביער כדי לסנן את אור השמש ברוך."),
    ("bcn_guell", "פארק גואל", "Barcelona", 41.4145, 2.1527, "בוקר מוקדם מאפשר תמונות נקיות מספסל הפסיפס המפותל.", "פארק גואל תוכנן במקור כשכונת מגורים יוקרתית והפך לפארק הציבורי הקסום של ברצלונה. גאודי השתמש בשברי קרמיקה צבעונית בטכניקת טרנקאדיס שיוצרת גלים מרהיבים של אור וצבע."),
    ("prg_charles", "גשר קארל", "Prague", 50.0865, 14.4114, "בזריחה הגשר כמעט ריק; קינוח טרדלניק חם מחכה בקצה הרובע העתיק.", "גשר קארל מחבר את העיר העתיקה למצודה כבר מאז 1357 והוא מעוטר בשלושים פסלי ברונזה. לפי האגדה, הוסיפו ביצים לטיט הבנייה כדי שהגשר יעמוד בשיטפונות של נהר הוולטאבה."),
    ("ath_acropolis", "האקרופוליס והפרתנון", "Athens", 37.9715, 23.7257, "עצירת קפה יווני קר בפלקה ברחוב המדרגות Mnisikleous.", "הפרתנון ניצב מעל אתונה כמעט אלפיים וחמש מאות שנה ונבנה לכבוד האלה אתנה. האדריכלים היוונים עיקמו בעדינות את הקווים הישרים כדי שמרחוק הבניין ייראה מושלם וסימטרי לעין."),
    ("jrs_kotel", "הכותל המערבי", "Jerusalem", 31.7767, 35.2345, "תצפית מרשימה על כל הרחבה ממרפסת בית פנחס או מגגות הרובע היהודי.", "הכותל המערבי הוא שריד מקיר התמך ההרודיאני של הר הבית מלפני אלפיים שנה. לאורך הדורות הגיעו לכאן מתפללים מכל העולם כדי לשאת תפילה ולטמון פתקים בין אבני הגזית הענקיות."),
    ("jrs_jaffa_gate", "שער יפו", "Jerusalem", 31.7766, 35.2279, "כוס קפה שחור עם הל במדרגות העליונות מול מגדל דוד.", "שער יפו הוא השער המרכזי בחומות העיר העתיקה ומחבר את ירושלים החדשה לשווקים ההיסטוריים. שמו העתיק בערבית הוא באב אל-חליל, משום שממנו יצאה הדרך דרומה לחברון."),
    ("tlv_dizengoff", "כיכר דיזנגוף", "Tel Aviv", 32.0780, 34.7742, "גלידה או קפה קר בספסלי הדשא סביב המזרקה בשעות אחר הצהריים.", "כיכר דיזנגוף היא הלב הבאוהאוסי של תל אביב מאז שנות השלושים. במרכזה ניצבת מזרקה צבעונית מאת יעקב אגם שמשלבת מים ואמנות קינטית בלב הרחוב הסואן."),
    ("tlv_jaffa_clock", "מגדל השעון ביפו", "Tel Aviv", 32.0556, 34.7568, "אבולעפיה פתוח ממש מעבר לפינה; הזווית הכי יפה לצילום מהכיכר המערבית.", "מגדל השעון נבנה בתחילת המאה העשרים לכבוד הסולטאן העות'מאני עבדול חמיד השני. הוא שימש ציון דרך לכניסה לעיר הנמל העתיקה של יפו ומקשר עד היום בין השוק הפשפשים לנמל."),
    ("bud_parliament", "הפרלמנט ההונגרי", "Budapest", 47.5071, 19.0457, "צילום לילה הכי מרהיב נעשה מהגדה הנגדית של הדנובה מול כיכר Batthyány.", "בניין הפרלמנט של בודפשט נבנה לאורך שבע עשרה שנה וכולל כמעט שבע מאות חדרים וגרם מדרגות מצופה זהב. הוא נשקף ישירות במי הדנובה ומהווה את אחד מהשיאים הניאו-גותיים באירופה."),
    ("bud_bastion", "מבצר הדייגים", "Budapest", 47.5022, 19.0348, "קפה ועוגת דובוש בקונדיטוריית Ruszwurm במרחק כמה דקות הליכה.", "מבצר הדייגים הוקם ב-1902 ושבעת צריחיו מסמלים את שבעת השבטים המדיארים שהתיישבו בהונגריה. מהקשתות הלבנות נפתח אחד מהפריימים הפנורמיים היפים ביותר באירופה."),
    ("lis_belem", "מגדל בלן", "Lisbon", 38.6916, -9.2160, "אחרי הסיור לכו לטעום מאפה חם ב-Pastéis de Belém ההיסטורית.", "מגדל בלן שמר על הכניסה לנהר הטאז'ו בעידן התגליות הפורטוגזי במאה השש עשרה. אבן הגיר המקושטת שלו משלבת סמלי ספנות וחבלים ומעניקה לו מראה של תחרה מאבן."),
    ("ams_dam", "כיכר דאם", "Amsterdam", 52.3731, 4.8926, "צילום נעים לפני שקיעה מול הארמון המלכותי וסטרופול חם מהדוכן שבפינה.", "כיכר דאם הוקמה על הסכר המקורי שנתן לאמסטרדם את שמה. כאן ניצב הארמון המלכותי מהמאה השבע עשרה, שנבנה על יותר משלושה עשר אלף כלונסאות עץ שקועות בבוץ."),
    ("nyc_times", "טיימס סקוור", "New York", 40.7580, -73.9855, "טיפסו על המדרגות האדומות של TKTS לפריים פנורמי של כל שלטי הניאון.", "טיימס סקוור הפך ממסוף רכבות ותיאטראות למרכז הפרסום המואר ביותר בעולם. יותר משלוש מאות אלף איש עוברים כאן ביום, וערב השנה החדשה מושך לכאן מיליונים."),
    ("nyc_bethesda", "מרפסת בתסדה בסנטרל פארק", "New York", 40.7739, -73.9708, "עצירה שקטה מול האגם עם קפה לדרך מאחד העגלות שבפארק.", "מרפסת בתסדה תוכננה כלב הפועם של סנטרל פארק ונבנתה במאה התשע עשרה. שימו לב לאקוסטיקה הטבעית מתחת לקשתות ולאריחי הקרמיקה המקוריים שבתקרה."),
)


def haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance in meters using the Haversine formula."""
    earth_r = 6_371_000.0
    p1, p2 = math.radians(float(lat1)), math.radians(float(lat2))
    dp = math.radians(float(lat2) - float(lat1))
    dl = math.radians(float(lon2) - float(lon1))
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * earth_r * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))


def reset_cooldown_cache() -> None:
    """Clear the ephemeral in-memory cooldown cache (for unit tests)."""
    _COOLDOWN_CACHE.clear()


def _clamp_words(text: str, max_words: int = MAX_SCRIPT_WORDS) -> tuple[str, int]:
    words = text.split()
    if len(words) > max_words:
        words = words[:max_words]
    return " ".join(words), len(words)


def synthesize_guide_voice(script_he: str, lang_code: str = "he-IL") -> dict[str, Any]:
    """Synthesize Telegram-ready OGG/Opus voice bytes capped at 1MB in RAM."""
    try:
        from app.bot.voice_tts_engine import synthesize_speech_ogg

        result = synthesize_speech_ogg(script_he, lang_code=lang_code)
        audio = result.get("audio_bytes") or b""
        if isinstance(audio, (bytes, bytearray)) and 0 < len(audio) <= MAX_VOICE_BYTES:
            return {"audio_bytes": bytes(audio), "ready": True, "len": len(audio)}
        return {"audio_bytes": b"", "ready": False, "len": 0}
    except Exception:
        return {"audio_bytes": b"", "ready": False, "len": 0}


def _find_curated_poi(lat: float, lon: float, radius_m: float) -> Optional[tuple[float, tuple[str, str, str, float, float, str, str]]]:
    eff_radius = min(DEFAULT_RADIUS_M, max(1.0, float(radius_m)))
    nearest: Optional[tuple[float, tuple[str, str, str, float, float, str, str]]] = None
    for entry in _POI_CATALOG:
        dist = haversine_meters(lat, lon, entry[3], entry[4])
        if dist <= eff_radius and (nearest is None or dist < nearest[0]):
            nearest = (dist, entry)
    return nearest


def _is_on_cooldown(chat_id: int, poi_id: str, ts: float) -> bool:
    last_sent = _COOLDOWN_CACHE.get((int(chat_id), poi_id))
    return last_sent is not None and (ts - last_sent) < COOLDOWN_SECONDS


def _finalize_poi_response(chat_id: int, poi_match: GuidePoiMatch, raw_script: str, ts: float) -> GuideAudioResponse:
    """Apply 30-min RAM cooldown, clamp script, synthesize OGG voice, and build caption."""
    if _is_on_cooldown(chat_id, poi_match.poi_id, ts):
        return GuideAudioResponse(
            matched=True, cooldown_skipped=True, poi=poi_match,
            caption_html=f"🎧 כבר סיפרתי לך על <b>{html.escape(poi_match.name)}</b> ב-30 הדקות האחרונות.",
        )
    _COOLDOWN_CACHE[(int(chat_id), poi_match.poi_id)] = ts
    script_he, word_count = _clamp_words(raw_script, MAX_SCRIPT_WORDS)
    voice_info = synthesize_guide_voice(script_he, lang_code="he-IL")
    return GuideAudioResponse(
        matched=True, cooldown_skipped=False, poi=poi_match, script_he=script_he, word_count=word_count,
        caption_html=format_guide_caption(poi_match), voice_ogg_bytes_len=voice_info["len"], voice_ready=voice_info["ready"],
    )


def _curated_response(chat_id: int, hit: tuple[float, tuple[str, str, str, float, float, str, str]], ts: float) -> GuideAudioResponse:
    dist_m, (poi_id, name, city, _plat, _plon, tip_he, raw_script) = hit
    poi_match = GuidePoiMatch(
        poi_id=poi_id, name=name, city=city, distance_m=round(min(DEFAULT_RADIUS_M, max(0.0, dist_m)), 1), tip=tip_he, source="curated",
    )
    return _finalize_poi_response(chat_id, poi_match, raw_script, ts)


def match_nearby_poi(
    chat_id: int, lat: float, lon: float, radius_m: float = DEFAULT_RADIUS_M, now_ts: Optional[float] = None,
) -> GuideAudioResponse:
    """Match nearest curated POI within radius_m without persisting or logging GPS."""
    ts = float(now_ts) if now_ts is not None else time.time()
    nearest = _find_curated_poi(lat, lon, radius_m)
    if nearest is None:
        return GuideAudioResponse(matched=False, cooldown_skipped=False, caption_html="לא נמצאה נקודת עניין בטווח 250 מטר. המיקום אינו נשמר במערכת.")
    return _curated_response(chat_id, nearest, ts)


async def match_nearby_poi_async(
    chat_id: int, lat: float, lon: float, radius_m: float = DEFAULT_RADIUS_M,
    dynamic_radius_m: float = DYNAMIC_RADIUS_M, now_ts: Optional[float] = None,
    allow_dynamic: bool = True, client: Optional[Any] = None,
) -> GuideAudioResponse:
    """Tier 1 curated match, with optional async cascade (Wiki HE -> Wiki EN -> Nominatim)."""
    ts = float(now_ts) if now_ts is not None else time.time()
    nearest = _find_curated_poi(lat, lon, radius_m)
    if nearest is not None:
        return _curated_response(chat_id, nearest, ts)
    if not allow_dynamic:
        return GuideAudioResponse(matched=False, cooldown_skipped=False, caption_html="לא נמצאה נקודת עניין בטווח 250 מטר. המיקום אינו נשמר במערכת.")
    dyn = await discover_dynamic_poi_async(lat, lon, radius_m=dynamic_radius_m, client=client)
    if dyn is None:
        return GuideAudioResponse(matched=False, cooldown_skipped=False, caption_html="לא נמצאה נקודת עניין בטווח 1,000 מטר. המיקום אינו נשמר במערכת.")
    poi_id, name, city, source = str(dyn["poi_id"]), str(dyn["name"]), str(dyn.get("city") or ""), dyn["source"]
    dist_m = round(min(DYNAMIC_RADIUS_M, max(0.0, float(dyn.get("distance_m", 100.0)))), 1)
    if _is_on_cooldown(chat_id, poi_id, ts):
        return _finalize_poi_response(chat_id, GuidePoiMatch(poi_id=poi_id, name=name, city=city, distance_m=dist_m, tip="", source=source), "", ts)
    script_raw, tip_he = await build_hebrew_narration(name, city, str(dyn.get("extract") or ""), source, dist_m)
    return _finalize_poi_response(chat_id, GuidePoiMatch(poi_id=poi_id, name=name, city=city, distance_m=dist_m, tip=tip_he, source=source), script_raw, ts)
