"""Versioned airport hub & lounge directory for Agent #38 (TLV + 20 major hubs).

Deterministic offline ruleset with zero external runtime dependencies.
Card identifiers are program/tier slugs only (never card numbers or PII).
"""
from __future__ import annotations

from typing import Any, Dict, List, Tuple

RULESET_VERSION = "2026.1"
LAST_VERIFIED_DATE = "01/05/2026"
DEFAULT_FX_RATES: Dict[str, float] = {"USD": 1.0, "EUR": 0.92, "ILS": 3.70}

CARD_PROGRAM_LABELS: Dict[str, Tuple[str, str]] = {
    "max_executive": ("מקס אקזקיוטיב", "MAX Executive"),
    "isracard_top": ("ישראכרט טופ", "Isracard Top"),
    "amex_platinum": ("אמריקן אקספרס פלטינום", "Amex Platinum"),
    "diners_club": ("דיינרס קלאב", "Diners Club"),
    "cal_fix": ("כאל פיקס", "CAL Fix"),
    "priority_pass": ("פריוריטי פאס", "Priority Pass"),
    "mastercard_world_elite": ("מאסטרקארד וורלד עלית", "Mastercard World Elite"),
    "dragonpass": ("דרגון פאס", "DragonPass"),
    "fly_card_premium": ("פליי קארד פרימיום", "Fly Card Premium"),
}

_ALL_IL = ("max_executive", "isracard_top", "amex_platinum", "diners_club", "cal_fix", "fly_card_premium")
_GLOBAL = ("priority_pass", "mastercard_world_elite", "dragonpass", "amex_platinum")
_GLOBAL_DINERS = ("priority_pass", "mastercard_world_elite", "dragonpass", "diners_club", "amex_platinum")


def _lounge(
    lid: str, name: str, term: str, cards: Tuple[str, ...], fee_usd: float,
    shower: bool = False, pods: bool = False, kosher: bool = False,
    k_he: str = "", k_en: str = "", hrs: str = "24/7", walk: int = 6,
) -> Dict[str, Any]:
    return {
        "id": lid, "name": name, "terminal": term, "cards": list(cards),
        "fee_usd": fee_usd, "shower": shower, "pods": pods, "kosher": kosher,
        "k_he": k_he, "k_en": k_en, "hrs": hrs, "walk": walk,
    }


def _hub(
    code: str, name_he: str, name_en: str, city_he: str, city_en: str,
    imm: int, transit_rt: int, sec: int, xfer_min: int,
    xfer_he: str, xfer_en: str, lug_he: str, lug_en: str,
    good_he: str, good_en: str, skip_he: str, skip_en: str,
    stops: List[Tuple[str, str, str, str, int]],
    lounges: List[Dict[str, Any]],
) -> Dict[str, Any]:
    return {
        "code": code, "name_he": name_he, "name_en": name_en,
        "city_he": city_he, "city_en": city_en,
        "imm": imm, "transit_rt": transit_rt, "sec": sec,
        "xfer_min": xfer_min, "xfer_he": xfer_he, "xfer_en": xfer_en,
        "lug_he": lug_he, "lug_en": lug_en,
        "good_he": good_he, "good_en": good_en, "skip_he": skip_he, "skip_en": skip_en,
        "stops": stops, "lounges": lounges,
    }


AIRPORT_ALIASES: Dict[str, str] = {
    "נתבג": "TLV", 'נתב"ג': "TLV", "בן גוריון": "TLV", "BEN GURION": "TLV", "TEL AVIV": "TLV",
    "דובאי": "DXB", "DUBAI": "DXB", "אתונה": "ATH", "ATHENS": "ATH",
    "רומא": "FCO", "ROME": "FCO", "פרנקפורט": "FRA", "FRANKFURT": "FRA",
    "לונדון": "LHR", "HEATHROW": "LHR", "LONDON": "LHR", "פריז": "CDG", "PARIS": "CDG",
    "אמסטרדם": "AMS", "AMSTERDAM": "AMS", "איסטנבול": "IST", "ISTANBUL": "IST",
    "מדריד": "MAD", "MADRID": "MAD", "ציריך": "ZRH", "ZURICH": "ZRH",
    "וינה": "VIE", "VIENNA": "VIE", "מינכן": "MUC", "MUNICH": "MUC",
    "ניו יורק": "JFK", "NEW YORK": "JFK", "ניוארק": "EWR", "NEWARK": "EWR",
    "בנגקוק": "BKK", "BANGKOK": "BKK", "טוקיו": "HND", "HANEDA": "HND", "TOKYO": "HND",
    "נריטה": "NRT", "NARITA": "NRT", "סינגפור": "SIN", "SINGAPORE": "SIN",
    "אבו דאבי": "AUH", "ABU DHABI": "AUH", "לרנקה": "LCA", "LARNACA": "LCA",
}

AIRPORT_HUBS: Dict[str, Dict[str, Any]] = {
    "TLV": _hub(
        "TLV", "נמל התעופה בן גוריון", "Ben Gurion Airport", "תל אביב", "Tel Aviv",
        40, 45, 120, 12, "שאטל פנימי חינם בין טרמינל 1 ל-3", "Free internal shuttle between T1 & T3",
        "שמירת חפצים בטרמינל 3 אולם קבלת פנים (רציף G)", "Left luggage in T3 Arrivals Hall (Level G)",
        "בשמים, אלכוהול ומוצרי פארם במבצעי 3+1", "Perfumes, spirits & cosmetics bundle deals",
        "אלקטרוניקה בסיסית וביגוד מותגים במחיר שדה", "Basic electronics & full-price apparel",
        [("שרונה מרקט", "Sarona Market", "ארוחה קלה וקפה ישראלי 18 דק׳ ברכבת", "Quick bite & coffee, 18 min by rail", 70),
         ("טיילת תל אביב", "Tel Aviv Promenade", "הליכה קצרה לאורך הים", "Breezy coastal stroll", 55)],
        [_lounge("tlv-dan-b", "Dan Lounge B (טרקלין דן)", "T3-B", _ALL_IL + ("priority_pass", "dragonpass"), 42.0,
                 kosher=True, k_he="חלבי כשר בהשגחה מלאה", k_en="Supervised kosher dairy buffet", walk=5),
         _lounge("tlv-dan-c", "Dan Lounge C (טרקלין דן)", "T3-C", _ALL_IL + ("priority_pass", "mastercard_world_elite"), 42.0,
                 kosher=True, k_he="חטיפים חלביים כשרים", k_en="Kosher dairy snacks", walk=6),
         _lounge("tlv-kd", "EL AL King David Lounge", "T3-D", ("fly_card_premium", "amex_platinum"), 55.0,
                 shower=True, kosher=True, k_he="כשרות מלאה למהדרין", k_en="Full certified kosher dining", hrs="04:00-01:00", walk=8),
         _lounge("tlv-fattal", "Fattal Terminal VIP (הנחה למחזיקי כרטיס)", "T3-VIP", ("amex_platinum", "isracard_top", "max_executive"), 115.0,
                 shower=True, pods=True, kosher=True, k_he="בופה שף כשר", k_en="Chef kosher buffet", walk=10)],
    ),
    "DXB": _hub(
        "DXB", "נמל התעופה הבינלאומי דובאי", "Dubai International Airport", "דובאי", "Dubai",
        40, 60, 120, 15, "רכבת מטרו אדומה / שאטל טרמינלים", "Red Line Metro / inter-terminal bus",
        "שמירת חפצים בטרמינל 3 אולם הגעה", "Left luggage at T3 Arrivals",
        "זהב, בשמי עוד ושוקולד גורמה", "Gold, oud fragrances & gourmet chocolate",
        "קפה וציוד אלקטרוני בודד בשער", "Gate cafes & single electronics",
        [("בורג׳ ח׳ליפה ודובאי מול", "Burj Khalifa & Dubai Mall", "תצפית מהקרקע ומופע מזרקות", "Skyline walk & fountain view", 75),
         ("שכונת אל פהידי", "Al Fahidi Historic District", "סמטאות מסורתיות וקפה ערבי", "Heritage alleys & Arabic coffee", 60)],
        [_lounge("dxb-marhaba-t3", "Marhaba Lounge T3 (Concourse B)", "T3", _GLOBAL_DINERS + ("max_executive",), 48.0,
                 shower=True, k_he="מנות צמחוניות ארוזות בלבד", k_en="Sealed vegetarian snacks only", walk=6),
         _lounge("dxb-ahlan", "Ahlan Business Lounge T1", "T1", ("priority_pass", "dragonpass", "mastercard_world_elite"), 45.0,
                 shower=True, pods=True, walk=7)],
    ),
    "ATH": _hub(
        "ATH", "נמל התעופה הבינלאומי אתונה", "Athens International Airport", "אתונה", "Athens",
        30, 80, 120, 10, "הליכה פנימית בין שערים A/B", "Indoor walk between Gates A & B",
        "שמירת מזוודות במפלס ההגעה (Care4Bag)", "Care4Bag storage at Arrivals level",
        "שמן זית בוטיק, גבינות ויינות יווניים", "Olive oil, Greek wines & artisan treats",
        "מזכרות תיירותיות ואוזניות בשער", "Generic souvenirs & gate headphones",
        [("כיכר סינטגמה ופלאקה", "Syntagma & Plaka", "מטרו M3 ישיר לקפה וטברנה", "Direct M3 metro stroll & cafe", 75),
         ("שוק מונסטירקי", "Monastiraki Square", "נוף לאקרופוליס ומסחר מקומי", "Acropolis view & local market", 55)],
        [_lounge("ath-skyserv", "Skyserv Aristotle Onassis Lounge", "Main-B", _GLOBAL_DINERS + ("max_executive", "isracard_top"), 38.0, hrs="05:00-23:30", walk=5),
         _lounge("ath-goldair", "Goldair Handling Lounge", "Main-A", ("priority_pass", "dragonpass", "amex_platinum"), 40.0, hrs="04:30-23:30", walk=6)],
    ),
    "FCO": _hub(
        "FCO", "רומא פיומיצ׳ינו", "Rome Fiumicino Airport", "רומא", "Rome",
        35, 65, 120, 12, "הליכה / רכבת פנימית לטרמינל 3 (E)", "Walk or SkyBridge train to T3/E",
        "שמירת חפצים בטרמינל 3 הגעות", "Left luggage at T3 Arrivals",
        "יינות איטלקיים, בלסמי ומותגי עור", "Italian wines, balsamic & leather goods",
        "מזון ארוז בשערים המרוחקים", "Overpriced snacks at E gates",
        [("טרסטוורה ומרכז רומא", "Trastevere & Centro", "רכבת Leonardo Express לטרמיני", "Leonardo Express rail to Termini", 75),
         ("מזרקת טרווי ופנתאון", "Trevi & Pantheon Walk", "מסלול רגלי קצר בלב רומא", "Compact historic walk", 60)],
        [_lounge("fco-prima-vista", "Prima Vista Lounge (T3)", "T3", _GLOBAL_DINERS, 42.0, shower=True, hrs="05:30-22:30", walk=7),
         _lounge("fco-plaza-e", "Plaza Premium Lounge (T3-E)", "T3-E", ("amex_platinum", "priority_pass", "dragonpass"), 52.0, shower=True, pods=True, hrs="05:00-23:00", walk=6)],
    ),
    "FRA": _hub(
        "FRA", "נמל התעופה פרנקפורט", "Frankfurt Airport", "פרנקפורט", "Frankfurt",
        40, 30, 120, 18, "רכבת SkyLine בין טרמינלים 1 ו-2", "SkyLine train between T1 & T2",
        "שמירת חפצים בטרמינל 1 שדרת B", "Left luggage at T1 Concourse B",
        "שוקולד גרמני, בירה ומותגי טיפוח", "German chocolate, beer & skincare",
        "שעונים ואלקטרוניקה בשערי Z", "Watches & electronics at Z gates",
        [("רומרברג (העיר העתיקה)", "Römerberg Old Town", "12 דק׳ ברכבת S8/S9 למרכז", "12 min on S8/S9 rail", 70),
         ("טיילת נהר המיין", "Main River Promenade", "הליכה מרגיעה וקפה", "Relaxing river walk", 45)],
        [_lounge("fra-luxx", "LUXX Lounge (T1 Public/Landside)", "T1", _GLOBAL_DINERS, 39.0, shower=True, hrs="06:30-21:30", walk=9),
         _lounge("fra-primeclass", "Primeclass Lounge T2", "T2", ("priority_pass", "dragonpass", "mastercard_world_elite"), 44.0, shower=True, hrs="06:00-22:00", walk=8)],
    ),
    "LHR": _hub(
        "LHR", "לונדון הית׳רו", "London Heathrow Airport", "לונדון", "London",
        45, 45, 120, 22, "רכבת Elizabeth Line חינם בין טרמינלים", "Free Elizabeth Line transfer between terminals",
        "Excess Baggage בכל טרמינל (אולם הגעה)", "Excess Baggage Co. in each Arrivals hall",
        "וויסקי סינגל מאלט, תה ואיפור בריטי", "Single malt whisky, tea & UK beauty",
        "כריכים וחטיפים יקרים במתחם השערים", "Markup snacks near gates",
        [("פדינגטון והייד פארק", "Paddington & Hyde Park", "15 דק׳ ב-Heathrow Express", "15 min via Heathrow Express", 75),
         ("נוטינג היל וקפה", "Notting Hill Stroll", "סיור רחוב קצר לפני החזרה", "Short neighborhood walk", 55)],
        [_lounge("lhr-plaza-t2", "Plaza Premium Lounge T2", "T2", ("amex_platinum", "priority_pass", "dragonpass"), 58.0, shower=True, pods=True, hrs="05:00-22:00", walk=7),
         _lounge("lhr-club-aspire", "Club Aspire T5", "T5", _GLOBAL_DINERS, 49.0, shower=True, hrs="05:00-22:00", walk=8),
         _lounge("lhr-no1-t3", "No1 Lounge T3", "T3", ("priority_pass", "mastercard_world_elite", "amex_platinum"), 52.0, shower=True, hrs="04:30-22:30", walk=6)],
    ),
    "CDG": _hub("CDG", "פריז שארל דה גול", "Paris Charles de Gaulle", "פריז", "Paris", 45, 70, 120, 20, "רכבת CDGVAL חינם בין טרמינלים", "Free CDGVAL shuttle train", "Bagages du Monde בטרמינל 2", "Bagages du Monde storage at T2", "בשמי צרפת, קוסמטיקה ושמפניה", "French perfume, skincare & champagne", "מאפים יקרים בשערים מרוחקים", "Overpriced gate bakeries", [("הרובע הלטיני ונוטרדאם", "Latin Quarter & Seine", "נסיעה ישירה ב-RER B", "Direct RER B rail", 70), ("שדרות סן-מישל", "Saint-Michel Cafe Stop", "אספרסו וקרואסון צרפתי", "Quick espresso & pastry", 50)], [_lounge("cdg-extime", "Extime Lounge T1", "T1", ("priority_pass", "dragonpass", "amex_platinum"), 54.0, shower=True, hrs="05:00-22:00", walk=7), _lounge("cdg-yotel", "YOTELAir Transit T2E", "T2E", ("priority_pass", "mastercard_world_elite"), 49.0, shower=True, pods=True, hrs="06:00-23:00", walk=8)]),
    "AMS": _hub("AMS", "אמסטרדם סכיפהול", "Amsterdam Schiphol", "אמסטרדם", "Amsterdam", 35, 35, 120, 10, "הליכה פנימית רציפה תחת גג אחד", "Single-terminal walk under one roof", "Baggage Storage בין הגעות 1-2", "Baggage Storage below Arrivals 1-2", "גבינות גאודה, פרחים ושוקולד", "Gouda cheese, bulbs & chocolate", "ציוד חשמל ומתאמים בשערים", "Adapters & cables at gates", [("תעלות מרכז אמסטרדם", "Amsterdam Canal Ring", "17 דק׳ ברכבת NS ישירה", "17 min direct NS train", 75), ("כיכר דאם", "Dam Square & Bakery", "הליכה קלה מהתחנה המרכזית", "Easy walk from Centraal", 50)], [_lounge("ams-aspire-26", "Aspire Lounge 26 (Schengen)", "Schengen", _GLOBAL_DINERS, 44.0, hrs="06:00-21:00", walk=6), _lounge("ams-aspire-41", "Aspire Lounge 41 (Non-Schengen)", "Non-Sch", _GLOBAL_DINERS, 49.0, shower=True, pods=True, hrs="06:00-22:00", walk=7)]),
    "IST": _hub("IST", "נמל התעופה איסטנבול", "Istanbul Airport", "איסטנבול", "Istanbul", 40, 80, 120, 18, "הליכה ארוכה — קחו רכבת פנימית", "Large terminal — allow extra walk time", "שמירת חפצים במפלס ההגעות", "Left luggage on Arrivals floor", "רחת לוקום, תבלינים וקפה טורקי", "Turkish delight, spices & coffee", "ביגוד מעצבים בשערים", "Luxury gate apparel", [("כיכר טקסים ואיסטיקלל", "Taksim & Istiklal", "מטרו M11 מהיר למרכז", "M11 express metro to center", 70)], [_lounge("ist-iga", "iGA International Lounge", "Main-INT", _GLOBAL_DINERS + ("max_executive",), 65.0, shower=True, pods=True, walk=10)]),
    "MAD": _hub("MAD", "מדריד ברחס", "Madrid-Barajas Airport", "מדריד", "Madrid", 35, 50, 120, 16, "אוטובוס שאטל חינם T1-T4", "Free shuttle bus T1-T4", "שמירת חפצים ב-T1 ו-T4", "Left luggage at T1 & T4", "יינות ריוחה, שמן זית וקוסמטיקה", "Rioja wine, olive oil & beauty", "אלקטרוניקה בסיסית", "Basic electronics", [("פוארטה דל סול וגרן ויה", "Puerta del Sol & Gran Vía", "מטרו/רכבת ישירה למרכז", "Direct metro/rail to center", 75)], [_lounge("mad-cibeles", "Sala VIP Cibeles (T1)", "T1", _GLOBAL_DINERS, 41.0, shower=True, hrs="05:00-23:00", walk=6), _lounge("mad-neptuno", "Sala VIP Neptuno (T4S)", "T4S", ("priority_pass", "dragonpass", "amex_platinum"), 46.0, shower=True, hrs="05:30-23:00", walk=8)]),
    "ZRH": _hub("ZRH", "ציריך", "Zurich Airport", "ציריך", "Zurich", 30, 24, 120, 10, "מטרו Skymetro לטרמינל E", "Skymetro train to Gates E", "שמירת חפצים ב-Check-in 2", "Storage at Check-in 2", "שוקולד שוויצרי וגבינות", "Swiss chocolate & cheese", "בתי קפה ואוכל מהיר", "Casual gate dining", [("אגם ציריך ובאנהופשטראסה", "Lake Zurich & Bahnhofstrasse", "10 דק׳ ברכבת SBB", "10 min SBB train", 75)], [_lounge("zrh-aspire", "Aspire Lounge (E Gates)", "E", _GLOBAL_DINERS, 48.0, shower=True, hrs="06:00-21:30", walk=6)]),
    "VIE": _hub("VIE", "וינה שווכאט", "Vienna Airport", "וינה", "Vienna", 30, 32, 120, 10, "מעבר רגלי קצר בין שערים F/G", "Short indoor walk F/G gates", "שמירת חפצים ב-Terminal 3", "Storage at Terminal 3", "שוקולד מוצרט וקפה וינאי", "Mozart chocolate & coffee", "מותגי ביגוד מלאי מחיר", "Full-price apparel", [("קתדרלת סן שטפן", "St. Stephen's Cathedral", "16 דק׳ ברכבת CAT", "16 min CAT express", 70)], [_lounge("vie-vienna", "Vienna Lounge (T1-C/D)", "T1", _GLOBAL_DINERS, 45.0, shower=True, hrs="04:30-22:00", walk=5)]),
    "MUC": _hub("MUC", "מינכן", "Munich Airport", "מינכן", "Munich", 30, 75, 120, 12, "שאטל מהיר בין T1 ו-T2", "Express bus T1-T2", "שמירת חפצים במרכז השדה (MAC)", "Storage at Munich Airport Center", "בירה בווארית ומתנות", "Bavarian beer & gifts", "ציוד סלולר", "Mobile accessories", [("מריאנפלאץ", "Marienplatz", "רכבת S8 ישירה למרכז", "Direct S8 train", 65)], [_lounge("muc-airport", "Airport Lounge Europe (T1)", "T1", _GLOBAL_DINERS, 42.0, shower=True, hrs="06:00-21:30", walk=6)]),
    "JFK": _hub("JFK", "ניו יורק JFK", "John F. Kennedy Intl", "ניו יורק", "New York", 65, 95, 130, 20, "רכבת AirTrain בין כל הטרמינלים", "AirTrain linking all terminals", "שמירת חפצים ב-T1 ו-T4", "Storage at T1 & T4", "טיפוח אמריקאי ואלכוהול", "US skincare & spirits", "בגדי ספורט ואוזניות", "Gate electronics", [("דמבו / גשר ברוקלין", "DUMBO Waterfront", "עצירת גשר ברוקלין מהירה", "Quick skyline stop", 60)], [_lounge("jfk-centurion", "Centurion Lounge T4", "T4", ("amex_platinum",), 50.0, shower=True, kosher=True, k_he="אופציות צמחוניות/כשרות בתיאום", k_en="Kosher meal option on request", hrs="05:00-23:00", walk=8), _lounge("jfk-primeclass", "Primeclass Lounge T1", "T1", ("priority_pass", "dragonpass", "mastercard_world_elite"), 55.0, hrs="06:00-23:00", walk=7)]),
    "EWR": _hub("EWR", "ניוארק ליברטי", "Newark Liberty Intl", "ניוארק / ניו יורק", "Newark / NYC", 60, 70, 125, 18, "AirTrain בין טרמינלים A/B/C", "AirTrain between A/B/C", "שמירה ציבורית מוגבלת בטרמינל", "Limited public storage — carry-on only", "בשמים ומתנות ארה״ב", "Fragrance & US gifts", "ארוחות מהירות בשער", "Gate dining", [("הובוקן מול מנהטן", "Hoboken Waterfront", "נוף למנהטן ב-NJ Transit", "Manhattan view via rail", 65)], [_lounge("ewr-virgin", "Virgin Atlantic Clubhouse (B)", "B", ("priority_pass", "amex_platinum"), 60.0, shower=True, hrs="05:30-22:30", walk=8)]),
    "BKK": _hub("BKK", "בנגקוק סוברנבומי", "Bangkok Suvarnabhumi", "בנגקוק", "Bangkok", 45, 60, 120, 12, "הליכה פנימית בין שערים A-G", "Indoor walk across concourses A-G", "שמירת חפצים במפלס 2/4", "Storage on Levels 2 & 4", "משי תאילנדי, תבלינים וביוטי", "Thai silk, spices & beauty", "אלקטרוניקה", "Electronics", [("סיאם סנטר וספא", "Siam Center & Quick Spa", "26 דק׳ ב-Airport Rail Link", "26 min Airport Rail Link", 80)], [_lounge("bkk-miracle", "Miracle First Class Lounge", "Concourse-D", _GLOBAL_DINERS, 36.0, shower=True, walk=5)]),
    "HND": _hub("HND", "טוקיו הנדה", "Tokyo Haneda Airport", "טוקיו", "Tokyo", 40, 45, 120, 15, "שאטל חינם T1-T3", "Free shuttle T1-T3", "לוקרים ודלפק JAL ABC", "Coin lockers & JAL ABC counter", "מאצ׳ה, וויסקי יפני וקיט-קט", "Matcha, Japanese whisky & snacks", "ביגוד בסיסי", "Basic clothing", [("שינגאווה / טוקיו טאואר", "Shinagawa & Shiba Park", "15 דק׳ ברכבת Keikyu", "15 min Keikyu train", 75)], [_lounge("hnd-tiat", "TIAT Lounge (T3)", "T3", ("priority_pass", "dragonpass", "amex_platinum"), 46.0, shower=True, walk=6)]),
    "NRT": _hub("NRT", "טוקיו נריטה", "Tokyo Narita Airport", "טוקיו", "Tokyo", 45, 85, 120, 15, "אוטובוס חינם T1-T3", "Free bus T1-T3", "שמירת חפצים בכל טרמינל", "Left luggage in all terminals", "שוקולד רויס, קוסמטיקה יפנית", "Royce chocolate & J-beauty", "גאדג׳טים בשער", "Gate gadgets", [("מקדש נריטה-סאן", "Naritasan Shinsho-ji", "10 דק׳ מהשדה — פנינת קונקשן", "10 min from airport — top pick", 90)], [_lounge("nrt-iass", "IASS Superior Lounge (T1)", "T1", ("priority_pass", "dragonpass", "mastercard_world_elite"), 42.0, hrs="07:30-21:00", walk=7)]),
    "SIN": _hub("SIN", "סינגפור צ׳נגי", "Singapore Changi Airport", "סינגפור", "Singapore", 25, 50, 120, 12, "Skytrain חינם T1-T3 + Jewel", "Free Skytrain T1-T3 + Jewel", "שמירת חפצים בכל טרמינל ו-Jewel", "Storage at every terminal & Jewel", "ביוטי אסייתי, תה TWG ואלכוהול", "Asian beauty, TWG tea & spirits", "טלפונים", "Phones", [("מפל Jewel Changi ו-Marina Bay", "Jewel Waterfall & Marina Bay", "צמוד לשדה + MRT מהיר", "Adjacent Jewel + fast MRT", 90)], [_lounge("sin-marhaba", "Marhaba Lounge (T3)", "T3", _GLOBAL_DINERS, 44.0, shower=True, pods=True, walk=5)]),
    "AUH": _hub("AUH", "אבו דאבי זאיד", "Zayed International Airport", "אבו דאבי", "Abu Dhabi", 35, 55, 120, 10, "טרמינל A חדש ונוח להליכה", "Single walkable Terminal A", "שמירת חפצים בטרמינל A הגעות", "Storage at Terminal A Arrivals", "תמרים פרימיום, זהב ובשמים", "Luxury dates, gold & perfume", "בגדי ספורט", "Sportswear", [("מסגד שייח׳ זאיד וקורניש", "Sheikh Zayed Mosque", "20 דק׳ מונית מהשדה", "20 min taxi from airport", 85)], [_lounge("auh-pearl", "Pearl Lounge (Terminal A)", "T-A", _GLOBAL_DINERS, 52.0, shower=True, pods=True, walk=6)]),
    "LCA": _hub("LCA", "לרנקה קפריסין", "Larnaca Airport", "לרנקה", "Larnaca", 25, 25, 110, 5, "טרמינל יחיד וקומפקטי", "Single compact terminal", "דלפק שמירת חפצים באולם יציאות", "Storage desk in Departures hall", "שמן זית, הלומי ויין קפריסאי", "Olive oil, halloumi & wine", "מזכרות שדה", "Generic souvenirs", [("טיילת פיניקודס", "Finikoudes Beachfront", "10 דק׳ נסיעה לחוף וקפה", "10 min ride to beach & cafe", 75)], [_lounge("lca-aspire", "Aspire Aphrodite Lounge", "Main", _GLOBAL_DINERS + ("max_executive", "isracard_top"), 38.0, hrs="05:00-23:30", walk=4)]),
}
