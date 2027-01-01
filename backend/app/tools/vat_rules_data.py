"""Versioned VAT refund rules for top 20+ destinations and offline FX table (Agent #52)."""

from __future__ import annotations

from dataclasses import dataclass

RULESET_VERSION = "2027-01"
CUSTOMS_ALLOWANCE_PER_TRAVELER_USD = 200.0

DISCLAIMER_HE = (
    "המידע הינו להערכה בלבד ואינו מהווה ייעוץ מס או מכס רשמי. "
    "חוקי החזר מע\"מ (Global Blue / Planet / Tax-Free) ופטור המכס ($200 לאדם) "
    "עשויים להשתנות; יש לאמת מול רשות המסים הישראלית ומכס מדינת היעד."
)

# Deterministic offline fallback FX rates expressed as units per 1 USD.
OFFLINE_FX_PER_USD: dict[str, float] = {
    "USD": 1.0,
    "ILS": 3.70,
    "EUR": 0.92,
    "JPY": 150.0,
    "GBP": 0.79,
    "AED": 3.6725,
    "THB": 35.0,
}


@dataclass(frozen=True)
class CountryVatRule:
    country_code: str
    name_he: str
    vat_rate_pct: float
    threshold_currency: str
    min_threshold_local: float
    net_refund_factor: float  # Effective net refund share of gross receipt after operator fee
    vat_refund_available: bool
    operator_note_he: str
    kiosk_note_he: str


VAT_RULES_BY_COUNTRY: dict[str, CountryVatRule] = {
    "IT": CountryVatRule("IT", "איטליה", 22.0, "EUR", 70.01, 0.125, True, "Global Blue / Planet · עמדת Otello 2.0", "סריקת ברקוד בעמדת Otello 2.0 לפני מסירת מזוודות"),
    "FR": CountryVatRule("FR", "צרפת", 20.0, "EUR", 100.01, 0.120, True, "Global Blue / Planet · עמדת PABLO", "סריקה בעמדת PABLO בשדה (CDG / ORY)"),
    "DE": CountryVatRule("DE", "גרמניה", 19.0, "EUR", 50.00, 0.115, True, "Global Blue / Planet · חותמת מכס", "החתמת טופס במכס הגרמני לפני הטיסה"),
    "ES": CountryVatRule("ES", "ספרד", 21.0, "EUR", 0.01, 0.130, True, "ללא סף מינימום · עמדת DIVA", "סריקת טופס דיגיטלי בעמדת DIVA"),
    "GR": CountryVatRule("GR", "יוון", 24.0, "EUR", 50.00, 0.135, True, "Global Blue / Planet · החתמת מכס", "אישור מכס לפני מסירת המזוודות"),
    "PT": CountryVatRule("PT", "פורטוגל", 23.0, "EUR", 61.50, 0.130, True, "e-TaxFree Portugal · Planet / Global Blue", "אימות e-TaxFree בקיוסק הדיגיטלי"),
    "NL": CountryVatRule("NL", "הולנד", 21.0, "EUR", 50.00, 0.125, True, "Global Blue / Planet · Douane סכיפהול", "הצגת פריטים סגורים ודרכון במכס סכיפהול"),
    "AT": CountryVatRule("AT", "אוסטריה", 20.0, "EUR", 75.01, 0.120, True, "Global Blue / Planet · וינה (VIE)", "חותמת מכס לפני הצ'ק-אין או בגייט לפריטים יקרים"),
    "BE": CountryVatRule("BE", "בלגיה", 21.0, "EUR", 125.01, 0.125, True, "Global Blue / Planet · חותמת מכס", "אישור מכס בלגי לפני הטיסה"),
    "CY": CountryVatRule("CY", "קפריסין", 19.0, "EUR", 50.00, 0.115, True, "Global Blue · נמלי התעופה לרנקה/פאפוס", "החתמה בדלפק המכס לפני בידוק המזוודות"),
    "CZ": CountryVatRule("CZ", "צ'כיה", 21.0, "EUR", 80.00, 0.125, True, "סף מקומי ~2,001 CZK (~€80) · Global Blue", "אישור מכס לפני צ'ק-אין בפראג"),
    "HU": CountryVatRule("HU", "הונגריה", 27.0, "EUR", 175.00, 0.145, True, "סף מקומי ~65,000 HUF (~€175) · מע\"מ 27%", "החתמת מכס בבודפשט עם דרכון וטפסים מקוריים"),
    "PL": CountryVatRule("PL", "פולין", 23.0, "EUR", 48.00, 0.130, True, "סף מקומי ~200 PLN (~€48) · Global Blue", "אישור מכס פולני ביציאה מהאיחוד האירופי"),
    "RO": CountryVatRule("RO", "רומניה", 19.0, "EUR", 50.00, 0.110, True, "סף מקומי ~250 RON (~€50) · אישור מכס", "החתמת טפסים במכס בבוקרשט"),
    "BG": CountryVatRule("BG", "בולגריה", 20.0, "EUR", 128.00, 0.115, True, "סף מקומי ~250 BGN (~€128) · Global Blue", "אישור מכס לפני היציאה מהאיחוד"),
    "CH": CountryVatRule("CH", "שווייץ", 8.1, "EUR", 315.00, 0.055, True, "סף מקומי 300 CHF (~€315) · מע\"מ 8.1%", "החתמת מכס שווייצרי בגבול או בשדה"),
    "JP": CountryVatRule("JP", "יפן", 10.0, "JPY", 5000.0, 0.085, True, "Japan Tax-Free · סף ¥5,000 בחנות", "הצגת דרכון בקופת Tax-Free ושמירת קבלות עד היציאה"),
    "GB": CountryVatRule("GB", "בריטניה", 20.0, "GBP", 0.0, 0.0, False, "אין החזר מע\"מ קמעונאי לתיירים (לאחר הברקזיט)", "אין עמדת החזר מע\"מ בשדות התעופה בבריטניה"),
    "AE": CountryVatRule("AE", "איחוד האמירויות", 5.0, "AED", 250.0, 0.042, True, "Planet Tax Free · סף 250 AED", "אימות דרכון ומדבקת Tax-Free בעמדת Planet בשדה"),
    "TH": CountryVatRule("TH", "תאילנד", 7.0, "THB", 2000.0, 0.045, True, "Tourist VAT Refund · סף 2,000 THB", "החתמת מכס וגישה למשרד VAT Refund לאחר הביקורת"),
    "US": CountryVatRule("US", "ארצות הברית", 0.0, "USD", 0.0, 0.0, False, "ללא החזר מס מכירה פדרלי לתיירים", "לא קיים החזר מס קמעונאי כללי בשדות התעופה בארה\"ב"),
    "IL": CountryVatRule("IL", "ישראל", 18.0, "ILS", 0.0, 0.0, False, "רכישה מקומית — לא זכאי להחזר תייר", "החזר מע\"מ תקף לתיירים זרים בלבד"),
}

DEFAULT_RULE = CountryVatRule(
    "XX", "יעד בינלאומי", 0.0, "USD", 0.0, 0.0, False,
    "מדינה אינה במאגר ה-20 המובילים — בדקו סף מקומי בחנות",
    "בררו בחנות האם קיים טופס Tax-Free ושמרו קבלה מקורית",
)

COUNTRY_ALIASES: dict[str, str] = {
    "it": "IT", "italy": "IT", "rome": "IT", "milan": "IT", "איטליה": "IT", "רומא": "IT", "מילאנו": "IT",
    "fr": "FR", "france": "FR", "paris": "FR", "צרפת": "FR", "פריז": "FR",
    "de": "DE", "germany": "DE", "berlin": "DE", "munich": "DE", "גרמניה": "DE", "ברלין": "DE",
    "es": "ES", "spain": "ES", "barcelona": "ES", "madrid": "ES", "ספרד": "ES", "ברצלונה": "ES", "מדריד": "ES",
    "gr": "GR", "greece": "GR", "athens": "GR", "יוון": "GR", "אתונה": "GR",
    "pt": "PT", "portugal": "PT", "lisbon": "PT", "פורטוגל": "PT", "ליסבון": "PT",
    "nl": "NL", "netherlands": "NL", "amsterdam": "NL", "הולנד": "NL", "אמסטרדם": "NL",
    "at": "AT", "austria": "AT", "vienna": "AT", "אוסטריה": "AT", "וינה": "AT",
    "be": "BE", "belgium": "BE", "brussels": "BE", "בלגיה": "BE",
    "cy": "CY", "cyprus": "CY", "larnaca": "CY", "קפריסין": "CY",
    "cz": "CZ", "czech": "CZ", "prague": "CZ", "צ'כיה": "CZ", "פראג": "CZ",
    "hu": "HU", "hungary": "HU", "budapest": "HU", "הונגריה": "HU", "בודפשט": "HU",
    "pl": "PL", "poland": "PL", "warsaw": "PL", "krakow": "PL", "פולין": "PL", "ורשה": "PL",
    "ro": "RO", "romania": "RO", "bucharest": "RO", "רומניה": "RO", "בוקרשט": "RO",
    "bg": "BG", "bulgaria": "BG", "sofia": "BG", "בולגריה": "BG",
    "ch": "CH", "switzerland": "CH", "zurich": "CH", "שווייץ": "CH",
    "jp": "JP", "japan": "JP", "tokyo": "JP", "osaka": "JP", "kyoto": "JP", "יפן": "JP", "טוקיו": "JP",
    "gb": "GB", "uk": "GB", "london": "GB", "england": "GB", "בריטניה": "GB", "לונדון": "GB", "אנגליה": "GB",
    "ae": "AE", "uae": "AE", "dubai": "AE", "אמירויות": "AE", "דובאי": "AE",
    "th": "TH", "thailand": "TH", "bangkok": "TH", "תאילנד": "TH", "בנגקוק": "TH",
    "us": "US", "usa": "US", "new york": "US", "miami": "US", "ארה\"ב": "US", "ניו יורק": "US",
    "il": "IL", "israel": "IL", "ישראל": "IL",
}


def resolve_country_code(raw: str | None) -> str:
    """Resolve an ISO-2 code or English/Hebrew city/country alias into ISO-2."""
    text = (raw or "").strip()
    if not text:
        return "IT"
    low = text.lower()
    if low in COUNTRY_ALIASES:
        return COUNTRY_ALIASES[low]
    for alias, code in COUNTRY_ALIASES.items():
        if len(alias) > 2 and alias in low:
            return code
    if len(text) == 2 and text.isalpha():
        return text.upper()
    return "XX"
