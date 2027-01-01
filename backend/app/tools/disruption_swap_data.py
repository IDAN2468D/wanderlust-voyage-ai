"""Curated indoor, Shabbat-safe, and strike-safe fallback venues for Agent #51."""

from __future__ import annotations

from typing import Dict, List, Tuple

# city_key -> list of (activity_he, cost_delta_ils, shabbat_safe, transit_safe)
INDOOR_ALTERNATIVES: Dict[str, List[Tuple[str, float, bool, bool]]] = {
    "rome": [
        ("מוזיאוני הוותיקן והקפלה הסיסטינית (מקורה)", 110.0, False, True),
        ("הגלריה הלאומית לאמנות מודרנית וסיור רגלי מקורה בוויה דל קורסו", 0.0, True, True),
        ("פנתיאון והשוק המקורה קמפו די פיורי (קרוב למרכז)", 35.0, True, True),
    ],
    "tokyo": [
        ("מוזיאון לאומי של טוקיו ומתחם הקניות המקורה באואנו", 45.0, True, True),
        ("teamLab Planets (חוויה מקורה וממוזגת)", 135.0, False, True),
        ("גלריית מוריי וסמטאות מדרחוב מקורות בשיבויה", 0.0, True, True),
    ],
    "paris": [
        ("מוזיאון הלובר — אגפי הפיסול והציור (מקורה)", 95.0, False, True),
        ("המעברים המקורים (Passages Couverts) וסיור אדריכלות", 0.0, True, True),
        ("מוזיאון ד'אורסיי (חלופה מקורה בלב העיר)", 75.0, False, True),
    ],
    "london": [
        ("המוזיאון הבריטי (כניסה חינם, מקורה וממוזג)", 0.0, True, True),
        ("הגלריה הלאומית בכיכר טרפלגר (חינם, מקורה)", 0.0, True, True),
        ("מוזיאון הטבע ודרום קנזינגטון המקורה", 0.0, True, True),
    ],
    "barcelona": [
        ("שוק לה בוקריה ומוזיאון פיקאסו המקורה", 65.0, False, True),
        ("סיור מקורה בגלריות הרובע הגותי ובאולם הקונצרטים", 0.0, True, True),
    ],
    "athens": [
        ("מוזיאון האקרופוליס (מקורה וממוזג)", 65.0, False, True),
        ("המוזיאון הלאומי לארכיאולוגיה ושוק מונסטיראקי המקורה", 0.0, True, True),
    ],
    "berlin": [
        ("אי המוזיאונים — פרגמון והמוזיאון החדש (מקורה)", 70.0, False, True),
        ("מרכז האמנות המקורה והגלריות במיטה", 0.0, True, True),
    ],
    "default": [
        ("מוזיאון עירוני מקורה / גלריית אמנות מרכזית (חינם)", 0.0, True, True),
        ("מתחם תרבות ושוק מקורה במרחק הליכה מהמלון", 45.0, True, True),
        ("ביקור באטרקציה מקורה וממוזגת מובילה בעיר", 90.0, False, True),
    ],
}

CITY_COORDS: Dict[str, Tuple[float, float]] = {
    "rome": (41.9028, 12.4964),
    "tokyo": (35.6762, 139.6503),
    "paris": (48.8566, 2.3522),
    "london": (51.5072, -0.1276),
    "barcelona": (41.3874, 2.1686),
    "athens": (37.9838, 23.7275),
    "berlin": (52.5200, 13.4050),
    "dubai": (25.2048, 55.2708),
    "new york": (40.7128, -74.0060),
    "amsterdam": (52.3676, 4.9041),
}

CITY_ALIASES: Dict[str, str] = {
    "רומא": "rome", "טוקיו": "tokyo", "פריז": "paris", "לונדון": "london",
    "ברצלונה": "barcelona", "אתונה": "athens", "ברלין": "berlin",
    "דובאי": "dubai", "ניו יורק": "new york", "אמסטרדם": "amsterdam",
}

TRIGGER_REASONS_HE: Dict[str, str] = {
    "HEAVY_RAIN": "צפי לגשם כבד ({rain:.0f}%) ב-{city} ב-{date} — מומלץ להחליף לפעילות מקורה.",
    "EXTREME_HEAT": "עומס חום קיצוני ({temp:.0f}°C) ב-{city} ב-{date} — מומלץ לעבור למתחם ממוזג.",
    "TRANSIT_STRIKE": "אזהרת שביתת תחבורה ציבורית ב-{city} ב-{date} — מוצעת חלופה במרחק הליכה.",
    "NONE": "לא זוהתה הפרעה משמעותית ב-{city} ב-{date} — ניתן להמשיך כמתוכנן.",
}
