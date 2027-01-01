"""Deterministic destination, local-script taxi phrase, emergency, and FX tables."""

from typing import Any, Dict, Tuple

# Offline reference FX rates expressed as: 1 USD = X local units
OFFLINE_FX_PER_USD: Dict[str, float] = {
    "USD": 1.0,
    "ILS": 3.68,
    "EUR": 0.92,
    "GBP": 0.79,
    "JPY": 152.0,
    "THB": 35.5,
    "AED": 3.67,
    "CHF": 0.88,
    "CZK": 23.2,
    "HUF": 365.0,
}

# Local-script taxi card templates keyed by BCP-47 language code
TAXI_TEMPLATES: Dict[str, Dict[str, str]] = {
    "ja": {
        "hotel": "このホテルまでお願いします",
        "airport": "空港までお願いします",
        "custom": "この住所までお願いします",
        "phonetic_hotel": "Kono hoteru made onegai shimasu",
        "phonetic_airport": "Kūkō made onegai shimasu",
    },
    "th": {
        "hotel": "กรุณาพาไปส่งที่โรงแรมนี้ด้วยครับ/ค่ะ",
        "airport": "กรุณาพาไปส่งที่สนามบินด้วยครับ/ค่ะ",
        "custom": "กรุณาพาไปส่งที่อยู่นี้ด้วยครับ/ค่ะ",
        "phonetic_hotel": "Karuna pha pai song thi rong-raem ni duay",
        "phonetic_airport": "Karuna pha pai song thi sa-nam-bin duay",
    },
    "el": {
        "hotel": "Παρακαλώ, πηγαίνετέ με σε αυτό το ξενοδοχείο",
        "airport": "Παρακαλώ, πηγαίνετέ με στο αεροδρόμιο",
        "custom": "Παρακαλώ, πηγαίνετέ με σε αυτή τη διεύθυνση",
        "phonetic_hotel": "Parakalo, pigenete me se afto to xenodocheio",
        "phonetic_airport": "Parakalo, pigenete me sto aerodromio",
    },
    "it": {
        "hotel": "Per favore, mi porti a questo hotel",
        "airport": "Per favore, mi porti all'aeroporto",
        "custom": "Per favore, mi porti a questo indirizzo",
        "phonetic_hotel": "Per favore, mi porti a questo hotel",
        "phonetic_airport": "Per favore, mi porti all'aeroporto",
    },
    "fr": {
        "hotel": "S'il vous plaît, conduisez-moi à cet hôtel",
        "airport": "S'il vous plaît, conduisez-moi à l'aéroport",
        "custom": "S'il vous plaît, conduisez-moi à cette adresse",
        "phonetic_hotel": "Sil vu ple, konduize-mwa a set otel",
        "phonetic_airport": "Sil vu ple, konduize-mwa a la-e-ro-por",
    },
    "es": {
        "hotel": "Por favor, lléveme a este hotel",
        "airport": "Por favor, lléveme al aeropuerto",
        "custom": "Por favor, lléveme a esta dirección",
        "phonetic_hotel": "Por favor, yeveme a este otel",
        "phonetic_airport": "Por favor, yeveme al aeropuerto",
    },
    "ar": {
        "hotel": "من فضلك، خذني إلى هذا الفندق",
        "airport": "من فضلك، خذني إلى المطار",
        "custom": "من فضلك، خذني إلى هذا العنوان",
        "phonetic_hotel": "Min fadlak, khudhni ila hadha al-funduq",
        "phonetic_airport": "Min fadlak, khudhni ila al-matar",
    },
    "en": {
        "hotel": "Please take me to this hotel",
        "airport": "Please take me to the airport",
        "custom": "Please take me to this address",
        "phonetic_hotel": "Please take me to this hotel",
        "phonetic_airport": "Please take me to the airport",
    },
}

COUNTRY_PROFILES: Dict[str, Dict[str, Any]] = {
    "JP": {
        "country_name_he": "יפן", "country_name_en": "Japan",
        "lang": "ja", "currency": "JPY", "symbol": "¥", "sample_amounts": [500, 1000, 2000, 5000, 10000, 20000],
        "airport_code": "HND", "airport_name": "Haneda / Narita Airport (羽田空港 / 成田空港)",
        "police": "110", "ambulance": "119", "fire": "119", "general_sos": "110",
        "embassy_name": "שגרירות ישראל בטוקיו", "embassy_phone": "+81-3-3264-0911",
        "embassy_addr": "3 Nibancho, Chiyoda-ku, Tokyo 102-0084",
        "chabad": "Chabad House Japan (Tokyo) • +81-3-5789-2846",
        "fare_note": "מונית מנמל התעופה האנדה: ~¥7,000–¥9,500 | נאריטה: תעריף קבוע ~¥24,000",
    },
    "TH": {
        "country_name_he": "תאילנד", "country_name_en": "Thailand",
        "lang": "th", "currency": "THB", "symbol": "฿", "sample_amounts": [50, 100, 250, 500, 1000, 2000],
        "airport_code": "BKK", "airport_name": "Suvarnabhumi Airport (สนามบินสุวรรณภูมิ)",
        "police": "191", "ambulance": "1669", "fire": "199", "general_sos": "1155",
        "embassy_name": "שגרירות ישראל בבנגקוק", "embassy_phone": "+66-2-204-9200",
        "embassy_addr": "Ocean Tower II, Sukhumvit Soi 19, Bangkok 10110",
        "chabad": "Chabad Bangkok (Khaosan) • +66-2-629-2770",
        "fare_note": "מונית ממונה מ-BKK למרכז: ~฿350–฿550 + אגרת כביש מהיר ~฿75",
    },
    "GR": {
        "country_name_he": "יוון", "country_name_en": "Greece",
        "lang": "el", "currency": "EUR", "symbol": "€", "sample_amounts": [5, 10, 20, 50, 100, 200],
        "airport_code": "ATH", "airport_name": "Athens Intl Airport (Αεροδρόμιο Αθηνών)",
        "police": "100", "ambulance": "166", "fire": "199", "general_sos": "112",
        "embassy_name": "שגרירות ישראל באתונה", "embassy_phone": "+30-210-670-5500",
        "embassy_addr": "1 Marathonodromon St., Paleo Psychiko 154 52, Athens",
        "chabad": "Chabad of Athens • +30-210-520-2880",
        "fare_note": "תעריף קבוע משדה התעופה למרכז אתונה: €40 יום / €55 לילה",
    },
    "IT": {
        "country_name_he": "איטליה", "country_name_en": "Italy",
        "lang": "it", "currency": "EUR", "symbol": "€", "sample_amounts": [5, 10, 20, 50, 100, 200],
        "airport_code": "FCO", "airport_name": "Fiumicino Airport (Aeroporto di Fiumicino)",
        "police": "112", "ambulance": "118", "fire": "115", "general_sos": "112",
        "embassy_name": "שגרירות ישראל ברומא", "embassy_phone": "+39-06-361-98500",
        "embassy_addr": "Via Michele Mercati 14, 00197 Roma",
        "chabad": "Chabad Rome • +39-06-6830-0595",
        "fare_note": "מונית לבנה רשמית מפיומיצ'ינו למרכז רומא: תעריף קבוע €55",
    },
    "FR": {
        "country_name_he": "צרפת", "country_name_en": "France",
        "lang": "fr", "currency": "EUR", "symbol": "€", "sample_amounts": [5, 10, 20, 50, 100, 200],
        "airport_code": "CDG", "airport_name": "Charles de Gaulle Airport (Aéroport CDG)",
        "police": "17", "ambulance": "15", "fire": "18", "general_sos": "112",
        "embassy_name": "שגרירות ישראל בפריז", "embassy_phone": "+33-1-4076-5500",
        "embassy_addr": "3 Rue Rabelais, 75008 Paris",
        "chabad": "Beth Lubavitch Paris • +33-1-4526-8760",
        "fare_note": "תעריף קבוע מ-CDG: €56 גדה ימנית / €65 גדה שמאלית",
    },
    "ES": {
        "country_name_he": "ספרד", "country_name_en": "Spain",
        "lang": "es", "currency": "EUR", "symbol": "€", "sample_amounts": [5, 10, 20, 50, 100, 200],
        "airport_code": "BCN", "airport_name": "El Prat / Barajas Airport (Aeropuerto)",
        "police": "091", "ambulance": "061", "fire": "080", "general_sos": "112",
        "embassy_name": "שגרירות ישראל במדריד", "embassy_phone": "+34-91-782-9500",
        "embassy_addr": "Calle Velázquez 150, 28002 Madrid",
        "chabad": "Chabad Barcelona / Madrid • +34-93-419-5780",
        "fare_note": "מונית רשמית משדה התעופה למרכז: ~€33–€40",
    },
    "AE": {
        "country_name_he": "איחוד האמירויות", "country_name_en": "United Arab Emirates",
        "lang": "ar", "currency": "AED", "symbol": "د.إ", "sample_amounts": [10, 25, 50, 100, 250, 500],
        "airport_code": "DXB", "airport_name": "Dubai Intl Airport (مطار دبي الدولي)",
        "police": "999", "ambulance": "998", "fire": "997", "general_sos": "999",
        "embassy_name": "שגרירות ישראל באבו דאבי", "embassy_phone": "+971-2-234-5500",
        "embassy_addr": "Al Bateen Area, Abu Dhabi",
        "chabad": "Chabad UAE (Dubai) • +971-50-240-3149",
        "fare_note": "מונית RTA רשמית מ-DXB למרכז דובאי: ~70–110 AED",
    },
    "GB": {
        "country_name_he": "בריטניה", "country_name_en": "United Kingdom",
        "lang": "en", "currency": "GBP", "symbol": "£", "sample_amounts": [5, 10, 20, 50, 100, 200],
        "airport_code": "LHR", "airport_name": "London Heathrow Airport",
        "police": "999", "ambulance": "999", "fire": "999", "general_sos": "999",
        "embassy_name": "שגרירות ישראל בלונדון", "embassy_phone": "+44-20-7957-9500",
        "embassy_addr": "2 Palace Green, London W8 4QB",
        "chabad": "Chabad Bloomsbury / Central London • +44-20-7636-6251",
        "fare_note": "Black Cab מהית'רו למרכז: ~£60–£95 | רכבת Elizabeth Line מומלצת",
    },
    "US": {
        "country_name_he": "ארצות הברית", "country_name_en": "United States",
        "lang": "en", "currency": "USD", "symbol": "$", "sample_amounts": [5, 10, 20, 50, 100, 200],
        "airport_code": "JFK", "airport_name": "John F. Kennedy Intl Airport (JFK)",
        "police": "911", "ambulance": "911", "fire": "911", "general_sos": "911",
        "embassy_name": "קונסוליית ישראל בניו יורק / שגרירות וושינגטון", "embassy_phone": "+1-212-499-5300",
        "embassy_addr": "800 Second Ave, New York, NY 10017",
        "chabad": "Chabad Midtown / Central • +1-212-972-0770",
        "fare_note": "תעריף קבוע JFK למנהטן: $70 + אגרות + טיפ נהוג (15–20%)",
    },
}

DESTINATION_ALIASES: Tuple[Tuple[Tuple[str, ...], str, str], ...] = (
    (("tokyo", "טוקיו", "kyoto", "קיוטו", "osaka", "אוסקה", "japan", "יפן"), "JP", "טוקיו"),
    (("bangkok", "בנגקוק", "phuket", "פוקט", "chiang mai", "צ'יאנג מאי", "thailand", "תאילנד"), "TH", "בנגקוק"),
    (("athens", "אתונה", "santorini", "סנטוריני", "crete", "כרתים", "thessaloniki", "greece", "יוון"), "GR", "אתונה"),
    (("rome", "רומא", "milan", "מילאנו", "florence", "פירנצה", "venice", "ונציה", "italy", "איטליה"), "IT", "רומא"),
    (("paris", "פריז", "nice", "ניס", "france", "צרפת"), "FR", "פריז"),
    (("barcelona", "ברצלונה", "madrid", "מדריד", "seville", "spain", "ספרד"), "ES", "ברצלונה"),
    (("dubai", "דובאי", "abu dhabi", "אבו דאבי", "uae", "אמירויות"), "AE", "דובאי"),
    (("london", "לונדון", "uk", "בריטניה", "manchester"), "GB", "לונדון"),
    (("new york", "ניו יורק", "nyc", "miami", "מיאמי", "los angeles", "usa", "ארה\"ב"), "US", "ניו יורק"),
)


def resolve_country_profile(destination: str, explicit_code: str | None = None) -> Tuple[str, Dict[str, Any], str]:
    """Resolve country code, offline profile, and Hebrew destination display label."""
    if explicit_code and explicit_code.upper() in COUNTRY_PROFILES:
        code = explicit_code.upper()
        return code, COUNTRY_PROFILES[code], destination
    lower = destination.strip().lower()
    for keywords, code, default_he in DESTINATION_ALIASES:
        if any(k in lower for k in keywords):
            he_label = destination if any("\u0590" <= ch <= "\u05ff" for ch in destination) else default_he
            return code, COUNTRY_PROFILES[code], he_label
    return "GB", COUNTRY_PROFILES["GB"], destination
