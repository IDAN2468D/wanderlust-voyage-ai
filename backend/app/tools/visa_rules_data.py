"""Versioned entry-requirements ruleset for Agent #34 (top 40+ destinations).

Covers IL, EU, US, and UK passports with Hebrew/English city-to-country normalization.
"""
from typing import Dict, Optional, Tuple

RULESET_VERSION = "2026.05.1"
LAST_VERIFIED_DATE = "01/05/2026"

# Tuple: (category, program_en, program_he, fee_usd, lead_days)
PassportRule = Tuple[str, str, str, float, int]
# Tuple: (en, he, val_months, anchor, schengen, max_stay, url, arrival_card, overrides)
CountryEntry = Tuple[str, str, int, str, bool, int, str, Optional[str], Dict[str, PassportRule]]

_SCH_FREE: PassportRule = ("visa_free", "EU Freedom of Movement", "חופש תנועה לאזרחי האיחוד", 0.0, 0)
_SCH_ETIAS: PassportRule = ("eta_required", "ETIAS / Schengen 90d", "אישור ETIAS / שנגן (עד 90 יום)", 8.0, 7)
_ESTA: PassportRule = ("eta_required", "US ESTA", "אישור ESTA לארה\"ב", 21.0, 3)
_UK_ETA: PassportRule = ("eta_required", "UK ETA", "אישור ETA לבריטניה", 13.0, 3)
_FREE_90: PassportRule = ("visa_free", "Visa Free (90d)", "פטור מוויזה (עד 90 יום)", 0.0, 0)
_FREE_30: PassportRule = ("visa_free", "Visa Free (30d)", "פטור מוויזה (עד 30 יום)", 0.0, 0)
_FREE_180: PassportRule = ("visa_free", "Visa Free (180d)", "פטור מוויזה (עד 180 יום)", 0.0, 0)
_UAE_EVISA: PassportRule = ("visa_free", "Visa on Arrival (90d)", "פטור/ויזה בנחיתה (עד 90 יום)", 0.0, 0)
_TH_TDAC: PassportRule = ("visa_free", "Visa Exempt + TDAC", "פטור מוויזה + טופס TDAC", 0.0, 3)
_CA_ETA: PassportRule = ("eta_required", "Canada eTA", "אישור eTA לקנדה", 5.5, 3)
_AU_ETA: PassportRule = ("eta_required", "Australia ETA/eVisitor", "אישור ETA/eVisitor לאוסטרליה", 14.0, 7)
_AU_VIS: PassportRule = ("evisa_required", "Australia Visitor 600", "ויזת תייר לאוסטרליה (600)", 130.0, 21)
_NZ_ETA: PassportRule = ("eta_required", "New Zealand NZeTA", "אישור NZeTA לניו זילנד", 14.0, 4)
_IN_EV: PassportRule = ("evisa_required", "India e-Visa", "ויזה אלקטרונית להודו (e-Visa)", 25.0, 7)
_VN_EV: PassportRule = ("evisa_required", "Vietnam e-Visa", "ויזה אלקטרונית לווייטנאם", 25.0, 7)
_ID_VOA: PassportRule = ("evisa_required", "Indonesia e-VOA", "ויזה אלקטרונית לאינדונזיה (e-VOA)", 35.0, 5)
_EG_EV: PassportRule = ("evisa_required", "Egypt e-Visa", "ויזה אלקטרונית למצרים", 25.0, 10)
_CN_V: PassportRule = ("visa_required", "China Tourist Visa (L)", "ויזת תייר לסין (שגרירות)", 140.0, 21)
_BR_EV: PassportRule = ("evisa_required", "Brazil e-Visa", "ויזה אלקטרונית לברזיל", 80.9, 10)
_KR_KETA: PassportRule = ("eta_required", "South Korea K-ETA", "אישור K-ETA לדרום קוריאה", 8.0, 3)
_JP_FREE: PassportRule = ("visa_free", "Visa Free + Visit Japan", "פטור מוויזה + Visit Japan Web", 0.0, 0)
_LK_ETA: PassportRule = ("eta_required", "Sri Lanka ETA", "אישור ETA לסרי לנקה", 50.0, 5)
_SG_FREE: PassportRule = ("visa_free", "Visa Free + SG Arrival", "פטור מוויזה + SG Arrival Card", 0.0, 3)

_SCH_OVR = {"EU": _SCH_FREE, "IL": _SCH_ETIAS, "US": _SCH_ETIAS, "UK": _SCH_ETIAS}
_US_OVR = {"US": ("visa_free", "Citizen Entry", "כניסת אזרח אמריקאי", 0.0, 0), "IL": _ESTA, "EU": _ESTA, "UK": _ESTA}
_UK_OVR = {"UK": ("visa_free", "Citizen Entry", "כניסת אזרח בריטי", 0.0, 0), "IL": _UK_ETA, "EU": _UK_ETA, "US": _UK_ETA}
_TH_OVR = {"IL": _TH_TDAC, "EU": _TH_TDAC, "US": _TH_TDAC, "UK": _TH_TDAC}
_AU_OVR = {"IL": _AU_VIS, "EU": _AU_ETA, "US": _AU_ETA, "UK": _AU_ETA}
_BR_OVR = {"US": _BR_EV, "IL": _FREE_90, "EU": _FREE_90, "UK": _FREE_90}
_VN_OVR = {"UK": _FREE_30, "IL": _VN_EV, "EU": _VN_EV, "US": _VN_EV}
_CN_OVR = {"IL": _CN_V, "US": _CN_V, "UK": _CN_V, "EU": ("visa_free", "Visa-Free Pilot (30d)", "פטור מוויזה זמני (30 יום)", 0.0, 0)}


def _sc(en: str, he: str, url: str) -> CountryEntry:
    return (en, he, 3, "return_date", True, 90, url, None, _SCH_OVR)


COUNTRY_RULES: Dict[str, CountryEntry] = {
    "FR": _sc("France", "צרפת", "https://travel-europe.europa.eu/etias_en"),
    "IT": _sc("Italy", "איטליה", "https://travel-europe.europa.eu/etias_en"),
    "ES": _sc("Spain", "ספרד", "https://travel-europe.europa.eu/etias_en"),
    "DE": _sc("Germany", "גרמניה", "https://travel-europe.europa.eu/etias_en"),
    "NL": _sc("Netherlands", "הולנד", "https://travel-europe.europa.eu/etias_en"),
    "PT": _sc("Portugal", "פורטוגל", "https://travel-europe.europa.eu/etias_en"),
    "GR": _sc("Greece", "יוון", "https://travel-europe.europa.eu/etias_en"),
    "AT": _sc("Austria", "אוסטריה", "https://travel-europe.europa.eu/etias_en"),
    "CH": _sc("Switzerland", "שוויץ", "https://travel-europe.europa.eu/etias_en"),
    "CZ": _sc("Czechia", "צ'כיה", "https://travel-europe.europa.eu/etias_en"),
    "HU": _sc("Hungary", "הונגריה", "https://travel-europe.europa.eu/etias_en"),
    "PL": _sc("Poland", "פולין", "https://travel-europe.europa.eu/etias_en"),
    "BE": _sc("Belgium", "בלגיה", "https://travel-europe.europa.eu/etias_en"),
    "DK": _sc("Denmark", "דנמרק", "https://travel-europe.europa.eu/etias_en"),
    "SE": _sc("Sweden", "שוודיה", "https://travel-europe.europa.eu/etias_en"),
    "NO": _sc("Norway", "נורווגיה", "https://travel-europe.europa.eu/etias_en"),
    "FI": _sc("Finland", "פינלנד", "https://travel-europe.europa.eu/etias_en"),
    "IS": _sc("Iceland", "איסלנד", "https://travel-europe.europa.eu/etias_en"),
    "HR": _sc("Croatia", "קרואטיה", "https://travel-europe.europa.eu/etias_en"),
    "RO": _sc("Romania", "רומניה", "https://travel-europe.europa.eu/etias_en"),
    "BG": _sc("Bulgaria", "בולגריה", "https://travel-europe.europa.eu/etias_en"),
    "IE": ("Ireland", "אירלנד", 3, "return_date", False, 90, "https://www.irishimmigration.ie/", None, {"IL": _FREE_90, "EU": _SCH_FREE, "US": _FREE_90, "UK": _SCH_FREE}),
    "CY": ("Cyprus", "קפריסין", 3, "return_date", False, 90, "https://www.mfa.gov.cy/", None, {"IL": _FREE_90, "EU": _SCH_FREE, "US": _FREE_90, "UK": _FREE_90}),
    "GB": ("United Kingdom", "בריטניה", 0, "return_date", False, 180, "https://www.gov.uk/guidance/apply-for-an-electronic-travel-authorisation-eta", None, _UK_OVR),
    "US": ("United States", "ארצות הברית", 0, "return_date", False, 90, "https://esta.cbp.dhs.gov/", None, _US_OVR),
    "CA": ("Canada", "קנדה", 0, "return_date", False, 180, "https://www.canada.ca/en/immigration-refugees-citizenship/services/visit-canada/eta.html", None, {"IL": _CA_ETA, "EU": _CA_ETA, "UK": _CA_ETA, "US": _FREE_180}),
    "MX": ("Mexico", "מקסיקו", 0, "return_date", False, 180, "https://www.gob.mx/inm", None, {"IL": _FREE_180, "EU": _FREE_180, "US": _FREE_180, "UK": _FREE_180}),
    "JP": ("Japan", "יפן", 0, "return_date", False, 90, "https://vjw-lp.digital.go.jp/en/", "Visit Japan Web", {"IL": _JP_FREE, "EU": _JP_FREE, "US": _JP_FREE, "UK": _JP_FREE}),
    "KR": ("South Korea", "דרום קוריאה", 6, "return_date", False, 90, "https://www.k-eta.go.kr/", None, {"IL": _KR_KETA, "EU": _FREE_90, "US": _FREE_90, "UK": _FREE_90}),
    "TH": ("Thailand", "תאילנד", 6, "return_date", False, 60, "https://tdac.immigration.go.th/", "Thailand Digital Arrival Card (TDAC)", _TH_OVR),
    "AE": ("United Arab Emirates", "איחוד האמירויות", 6, "return_date", False, 90, "https://u.ae/en/information-and-services/visa-and-emirates-id", None, {"IL": _UAE_EVISA, "EU": _UAE_EVISA, "US": _UAE_EVISA, "UK": _UAE_EVISA}),
    "SG": ("Singapore", "סינגפור", 6, "return_date", False, 90, "https://eservices.ica.gov.sg/sgarrivalcard/", "SG Arrival Card", {"IL": _SG_FREE, "EU": _SG_FREE, "US": _SG_FREE, "UK": _SG_FREE}),
    "ID": ("Indonesia (Bali)", "אינדונזיה (באלי)", 6, "return_date", False, 30, "https://molina.imigrasi.go.id/", "All Indonesia Card", {"IL": _ID_VOA, "EU": _ID_VOA, "US": _ID_VOA, "UK": _ID_VOA}),
    "VN": ("Vietnam", "וייטנאם", 6, "return_date", False, 90, "https://evisa.gov.vn/", None, _VN_OVR),
    "IN": ("India", "הודו", 6, "return_date", False, 30, "https://indianvisaonline.gov.in/evisa/", None, {"IL": _IN_EV, "EU": _IN_EV, "US": _IN_EV, "UK": _IN_EV}),
    "CN": ("China", "סין", 6, "return_date", False, 30, "https://www.visaforchina.cn/", None, _CN_OVR),
    "HK": ("Hong Kong", "הונג קונג", 1, "return_date", False, 90, "https://www.immd.gov.hk/", None, {"IL": _FREE_90, "EU": _FREE_90, "US": _FREE_90, "UK": _FREE_90}),
    "AU": ("Australia", "אוסטרליה", 6, "return_date", False, 90, "https://immi.homeaffairs.gov.au/", None, _AU_OVR),
    "NZ": ("New Zealand", "ניו זילנד", 3, "return_date", False, 90, "https://nzeta.immigration.govt.nz/", "NZTD", {"IL": _NZ_ETA, "EU": _NZ_ETA, "US": _NZ_ETA, "UK": _NZ_ETA}),
    "LK": ("Sri Lanka", "סרי לנקה", 6, "return_date", False, 30, "https://eta.gov.lk/", None, {"IL": _LK_ETA, "EU": _LK_ETA, "US": _LK_ETA, "UK": _LK_ETA}),
    "MV": ("Maldives", "האיים המלדיביים", 1, "return_date", False, 30, "https://imuga.immigration.gov.mv/", "IMUGA", {"IL": _FREE_30, "EU": _FREE_30, "US": _FREE_30, "UK": _FREE_30}),
    "GE": ("Georgia", "גאורגיה", 0, "return_date", False, 365, "https://www.evisa.gov.ge/", None, {"IL": _FREE_90, "EU": _FREE_90, "US": _FREE_90, "UK": _FREE_90}),
    "TR": ("Turkey", "טורקיה", 6, "return_date", False, 90, "https://www.evisa.gov.tr/", None, {"IL": _FREE_90, "EU": _FREE_90, "US": _FREE_90, "UK": _FREE_90}),
    "EG": ("Egypt", "מצרים", 6, "return_date", False, 30, "https://visa2egypt.gov.eg/", None, {"IL": _EG_EV, "EU": _EG_EV, "US": _EG_EV, "UK": _EG_EV}),
    "JO": ("Jordan", "ירדן", 6, "return_date", False, 30, "https://eservices.moi.gov.jo/", None, {"IL": ("evisa_required", "Jordan e-Visa / Border", "ויזה אלקטרונית/במעבר", 56.0, 5), "EU": _UAE_EVISA, "US": _UAE_EVISA, "UK": _UAE_EVISA}),
    "MA": ("Morocco", "מרוקו", 6, "return_date", False, 30, "https://www.acces-maroc.ma/", None, {"IL": ("evisa_required", "Morocco e-Visa", "ויזה אלקטרונית למרוקו", 77.0, 7), "EU": _FREE_90, "US": _FREE_90, "UK": _FREE_90}),
    "ZA": ("South Africa", "דרום אפריקה", 1, "return_date", False, 90, "https://www.dha.gov.za/", None, {"IL": _FREE_90, "EU": _FREE_90, "US": _FREE_90, "UK": _FREE_90}),
    "SC": ("Seychelles", "סיישל", 0, "return_date", False, 90, "https://seychelles.govtas.com/", "Travel Authorization", {"IL": ("eta_required", "Seychelles ETA", "אישור כניסה לסיישל", 12.0, 3), "EU": ("eta_required", "Seychelles ETA", "אישור כניסה לסיישל", 12.0, 3), "US": ("eta_required", "Seychelles ETA", "אישור כניסה לסיישל", 12.0, 3), "UK": ("eta_required", "Seychelles ETA", "אישור כניסה לסיישל", 12.0, 3)}),
    "BR": ("Brazil", "ברזיל", 6, "return_date", False, 90, "https://brazil.vfsevisa.com/", None, _BR_OVR),
    "AR": ("Argentina", "ארגנטינה", 0, "return_date", False, 90, "https://www.migraciones.gov.ar/", None, {"IL": _FREE_90, "EU": _FREE_90, "US": _FREE_90, "UK": _FREE_90}),
    "PE": ("Peru", "פרו", 6, "return_date", False, 90, "https://www.gob.pe/migraciones", None, {"IL": _FREE_90, "EU": _FREE_90, "US": _FREE_90, "UK": _FREE_90}),
}

_RAW_ALIASES: Dict[str, Tuple[str, ...]] = {
    "FR": ("france", "paris", "nice", "lyon", "marseille", "צרפת", "פריז", "פריס", "ניס", "ליון"),
    "IT": ("italy", "rome", "milan", "venice", "florence", "naples", "amalfi", "איטליה", "רומא", "מילאנו", "ונציה", "פירנצה", "אמאלפי"),
    "ES": ("spain", "madrid", "barcelona", "seville", "valencia", "mallorca", "ibiza", "ספרד", "מדריד", "ברצלונה", "מיורקה", "איביזה"),
    "DE": ("germany", "berlin", "munich", "frankfurt", "hamburg", "גרמניה", "ברלין", "מינכן", "פרנקפורט"),
    "NL": ("netherlands", "holland", "amsterdam", "rotterdam", "הולנד", "אמסטרדם", "רוטרדם"),
    "PT": ("portugal", "lisbon", "porto", "madeira", "algarve", "פורטוגל", "ליסבון", "פורטו", "מדיירה"),
    "GR": ("greece", "athens", "santorini", "mykonos", "crete", "rhodes", "thessaloniki", "יוון", "אתונה", "סנטוריני", "מיקונוס", "כרתים", "רודוס", "סלוניקי"),
    "AT": ("austria", "vienna", "salzburg", "innsbruck", "אוסטריה", "וינה", "זלצבורג"),
    "CH": ("switzerland", "zurich", "geneva", "interlaken", "swiss alps", "שוויץ", "שווייץ", "ציריך", "ז'נבה", "אינטרלאקן", "האלפים"),
    "CZ": ("czechia", "czech republic", "prague", "צ'כיה", "צכיה", "פראג"),
    "HU": ("hungary", "budapest", "הונגריה", "בודפשט"),
    "PL": ("poland", "warsaw", "krakow", "פולין", "ורשה", "וורשה", "קרקוב"),
    "BE": ("belgium", "brussels", "bruges", "בלגיה", "בריסל", "ברוז'"),
    "DK": ("denmark", "copenhagen", "דנמרק", "קופנהגן"),
    "SE": ("sweden", "stockholm", "שוודיה", "שטוקהולם"),
    "NO": ("norway", "oslo", "bergen", "נורווגיה", "אוסלו"),
    "FI": ("finland", "helsinki", "lapland", "פינלנד", "הלסינקי", "לפלנד"),
    "IS": ("iceland", "reykjavik", "איסלנד", "רייקיאוויק"),
    "HR": ("croatia", "dubrovnik", "split", "zagreb", "קרואטיה", "דוברובניק", "זאגרב"),
    "RO": ("romania", "bucharest", "brasov", "רומניה", "בוקרשט", "בראשוב"),
    "BG": ("bulgaria", "sofia", "varna", "burgas", "בולגריה", "סופיה", "ורנה", "בורגס"),
    "IE": ("ireland", "dublin", "אירלנד", "דבלין"),
    "CY": ("cyprus", "larnaca", "limassol", "paphos", "ayia napa", "קפריסין", "לרנקה", "לימסול", "פאפוס", "איה נאפה"),
    "GB": ("uk", "united kingdom", "england", "britain", "london", "manchester", "edinburgh", "בריטניה", "אנגליה", "לונדון", "אדינבורו"),
    "US": ("us", "usa", "united states", "new york", "nyc", "miami", "los angeles", "las vegas", "san francisco", "chicago", "orlando", "boston", "ארה\"ב", "ארהב", "ארצות הברית", "ניו יורק", "מיאמי", "לוס אנג'לס", "לאס וגאס", "סן פרנסיסקו", "אורלנדו"),
    "CA": ("canada", "toronto", "vancouver", "montreal", "קנדה", "טורונטו", "ונקובר", "מונטריאול"),
    "MX": ("mexico", "cancun", "mexico city", "tulum", "מקסיקו", "קנקון", "טולום"),
    "JP": ("japan", "tokyo", "kyoto", "osaka", "sapporo", "hiroshima", "יפן", "טוקיו", "קיוטו", "אוסקה"),
    "KR": ("south korea", "korea", "seoul", "busan", "דרום קוריאה", "קוריאה", "סיאול", "בוסאן"),
    "TH": ("thailand", "bangkok", "phuket", "koh samui", "chiang mai", "krabi", "pattaya", "תאילנד", "בנגקוק", "פוקט", "קוסמוי", "צ'יאנג מאי", "קראבי"),
    "AE": ("uae", "united arab emirates", "dubai", "abu dhabi", "איחוד האמירויות", "דובאי", "אבו דאבי"),
    "SG": ("singapore", "סינגפור",),
    "ID": ("indonesia", "bali", "ubud", "jakarta", "אינדונזיה", "באלי", "אובוד"),
    "VN": ("vietnam", "hanoi", "ho chi minh", "da nang", "וייטנאם", "ויטנאם", "האנוי", "הו צ'י מין"),
    "IN": ("india", "delhi", "new delhi", "mumbai", "goa", "jaipur", "הודו", "דלהי", "ניו דלהי", "מומבאי", "גואה"),
    "CN": ("china", "beijing", "shanghai", "guangzhou", "סין", "בייג'ינג", "שנחאי"),
    "HK": ("hong kong", "הונג קונג"),
    "AU": ("australia", "sydney", "melbourne", "brisbane", "אוסטרליה", "סידני", "מלבורן"),
    "NZ": ("new zealand", "auckland", "queenstown", "ניו זילנד", "אוקלנד", "קווינסטאון"),
    "LK": ("sri lanka", "colombo", "סרי לנקה", "קולומבו"),
    "MV": ("maldives", "male", "מלדיביים", "האיים המלדיביים", "מאלה"),
    "GE": ("georgia", "tbilisi", "batumi", "גאורגיה", "טביליסי", "בטומי"),
    "TR": ("turkey", "istanbul", "antalya", "cappadocia", "טורקיה", "איסטנבול", "אנטליה"),
    "EG": ("egypt", "cairo", "sharm", "sinai", "hurghada", "מצרים", "קהיר", "שארם", "סיני"),
    "JO": ("jordan", "amman", "petra", "aqaba", "ירדן", "עמאן", "פטרה", "עקבה"),
    "MA": ("morocco", "marrakech", "casablanca", "fez", "מרוקו", "מרקש", "קזבלנקה"),
    "ZA": ("south africa", "cape town", "johannesburg", "דרום אפריקה", "קייפטאון"),
    "SC": ("seychelles", "mahe", "סיישל",),
    "BR": ("brazil", "rio", "rio de janeiro", "sao paulo", "ברזיל", "ריו", "סאו פאולו"),
    "AR": ("argentina", "buenos aires", "patagonia", "ארגנטינה", "בואנוס איירס", "פטגוניה"),
    "PE": ("peru", "lima", "cusco", "machu picchu", "פרו", "לימה", "קוסקו"),
}

CITY_COUNTRY_ALIASES: Dict[str, str] = {
    alias: code for code, aliases in _RAW_ALIASES.items() for alias in aliases
}
