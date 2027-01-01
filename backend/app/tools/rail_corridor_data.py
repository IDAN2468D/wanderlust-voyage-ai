"""Curated European & Japanese high-speed rail corridors and hub airport metadata."""

from typing import Any, Dict, FrozenSet, Tuple

# Offline reference FX factors relative to 1 ILS
OFFLINE_FX_FROM_ILS: Dict[str, float] = {
    "ILS": 1.0,
    "USD": 0.2717,
    "EUR": 0.25,
}

# Airport buffer vs city-center station buffer (minutes)
FLIGHT_BUFFER_MINUTES = 150
RAIL_BUFFER_MINUTES = 25
INTERNAL_BAG_FEE_ILS = 185.0
OPEN_JAW_BAG_FEE_ILS = 210.0

CITY_HUBS: Dict[str, Dict[str, Any]] = {
    "TLV": {"iata": "TLV", "name_he": "תל אביב", "lat": 32.0055, "lon": 34.8854, "one_way_ils": 0.0},
    "Rome": {"iata": "FCO", "name_he": "רומא", "lat": 41.9028, "lon": 12.4964, "one_way_ils": 780.0},
    "Florence": {"iata": "FLR", "name_he": "פירנצה", "lat": 43.7696, "lon": 11.2558, "one_way_ils": 920.0},
    "Venice": {"iata": "VCE", "name_he": "ונציה", "lat": 45.4408, "lon": 12.3155, "one_way_ils": 820.0},
    "Milan": {"iata": "MXP", "name_he": "מילאנו", "lat": 45.4642, "lon": 9.1900, "one_way_ils": 740.0},
    "Paris": {"iata": "CDG", "name_he": "פריז", "lat": 48.8566, "lon": 2.3522, "one_way_ils": 890.0},
    "London": {"iata": "LHR", "name_he": "לונדון", "lat": 51.5072, "lon": -0.1276, "one_way_ils": 960.0},
    "Brussels": {"iata": "BRU", "name_he": "בריסל", "lat": 50.8503, "lon": 4.3517, "one_way_ils": 840.0},
    "Amsterdam": {"iata": "AMS", "name_he": "אמסטרדם", "lat": 52.3676, "lon": 4.9041, "one_way_ils": 880.0},
    "Madrid": {"iata": "MAD", "name_he": "מדריד", "lat": 40.4168, "lon": -3.7038, "one_way_ils": 870.0},
    "Barcelona": {"iata": "BCN", "name_he": "ברצלונה", "lat": 41.3874, "lon": 2.1686, "one_way_ils": 790.0},
    "Seville": {"iata": "SVQ", "name_he": "סביליה", "lat": 37.3891, "lon": -5.9845, "one_way_ils": 980.0},
    "Berlin": {"iata": "BER", "name_he": "ברלין", "lat": 52.5200, "lon": 13.4050, "one_way_ils": 760.0},
    "Munich": {"iata": "MUC", "name_he": "מינכן", "lat": 48.1351, "lon": 11.5820, "one_way_ils": 810.0},
    "Frankfurt": {"iata": "FRA", "name_he": "פרנקפורט", "lat": 50.1109, "lon": 8.6821, "one_way_ils": 820.0},
    "Vienna": {"iata": "VIE", "name_he": "וינה", "lat": 48.2082, "lon": 16.3738, "one_way_ils": 680.0},
    "Prague": {"iata": "PRG", "name_he": "פראג", "lat": 50.0755, "lon": 14.4378, "one_way_ils": 660.0},
    "Budapest": {"iata": "BUD", "name_he": "בודפשט", "lat": 47.4979, "lon": 19.0402, "one_way_ils": 590.0},
    "Zurich": {"iata": "ZRH", "name_he": "ציריך", "lat": 47.3769, "lon": 8.5417, "one_way_ils": 890.0},
    "Geneva": {"iata": "GVA", "name_he": "ז'נבה", "lat": 46.2044, "lon": 6.1432, "one_way_ils": 870.0},
    "Tokyo": {"iata": "HND", "name_he": "טוקיו", "lat": 35.6762, "lon": 139.6503, "one_way_ils": 2250.0},
    "Kyoto": {"iata": "KIX", "name_he": "קיוטו", "lat": 35.0116, "lon": 135.7681, "one_way_ils": 2400.0},
    "Osaka": {"iata": "KIX", "name_he": "אוסקה", "lat": 34.6937, "lon": 135.5023, "one_way_ils": 2320.0},
    "Athens": {"iata": "ATH", "name_he": "אתונה", "lat": 37.9838, "lon": 23.7275, "one_way_ils": 460.0},
}

CITY_ALIASES: Dict[str, str] = {
    "רומא": "Rome", "roma": "Rome", "fco": "Rome",
    "פירנצה": "Florence", "firenze": "Florence", "flr": "Florence",
    "ונציה": "Venice", "venezia": "Venice", "vce": "Venice",
    "מילאנו": "Milan", "milano": "Milan", "mxp": "Milan",
    "פריז": "Paris", "cdg": "Paris",
    "לונדון": "London", "lhr": "London",
    "בריסל": "Brussels", "bru": "Brussels",
    "אמסטרדם": "Amsterdam", "ams": "Amsterdam",
    "מדריד": "Madrid", "mad": "Madrid",
    "ברצלונה": "Barcelona", "bcn": "Barcelona",
    "סביליה": "Seville", "sevilla": "Seville", "svq": "Seville",
    "ברלין": "Berlin", "ber": "Berlin",
    "מינכן": "Munich", "muc": "Munich",
    "פרנקפורט": "Frankfurt", "fra": "Frankfurt",
    "וינה": "Vienna", "vie": "Vienna",
    "פראג": "Prague", "prg": "Prague",
    "בודפשט": "Budapest", "bud": "Budapest",
    "ציריך": "Zurich", "zrh": "Zurich",
    "ז'נבה": "Geneva", "ג'נבה": "Geneva", "gva": "Geneva",
    "טוקיו": "Tokyo", "hnd": "Tokyo", "nrt": "Tokyo",
    "קיוטו": "Kyoto",
    "אוסקה": "Osaka", "kix": "Osaka",
    "אתונה": "Athens", "ath": "Athens",
    "תל אביב": "TLV", "tlv": "TLV",
}

# Undirected high-speed rail corridors: per-person base ILS, transit mins, CO2 kg
RAIL_CORRIDORS: Dict[FrozenSet[str], Dict[str, Any]] = {
    frozenset(("Rome", "Florence")): {"operator": "Trenitalia Frecciarossa", "transit_min": 95, "base_ils_pp": 165.0, "co2_kg_pp": 4.2},
    frozenset(("Florence", "Venice")): {"operator": "Trenitalia Frecciarossa", "transit_min": 125, "base_ils_pp": 180.0, "co2_kg_pp": 4.8},
    frozenset(("Rome", "Venice")): {"operator": "Italo / Frecciarossa", "transit_min": 225, "base_ils_pp": 250.0, "co2_kg_pp": 8.1},
    frozenset(("Rome", "Milan")): {"operator": "Trenitalia Frecciarossa", "transit_min": 180, "base_ils_pp": 240.0, "co2_kg_pp": 7.4},
    frozenset(("Milan", "Florence")): {"operator": "Italo NTV", "transit_min": 115, "base_ils_pp": 155.0, "co2_kg_pp": 4.5},
    frozenset(("Milan", "Venice")): {"operator": "Trenitalia Frecciarossa", "transit_min": 145, "base_ils_pp": 170.0, "co2_kg_pp": 4.9},
    frozenset(("Tokyo", "Kyoto")): {"operator": "JR Shinkansen Nozomi", "transit_min": 135, "base_ils_pp": 335.0, "co2_kg_pp": 3.9},
    frozenset(("Kyoto", "Osaka")): {"operator": "JR Shinkansen / Special Rapid", "transit_min": 25, "base_ils_pp": 45.0, "co2_kg_pp": 0.9},
    frozenset(("Tokyo", "Osaka")): {"operator": "JR Shinkansen Nozomi", "transit_min": 150, "base_ils_pp": 360.0, "co2_kg_pp": 4.4},
    frozenset(("London", "Paris")): {"operator": "Eurostar", "transit_min": 136, "base_ils_pp": 420.0, "co2_kg_pp": 4.6},
    frozenset(("Paris", "Brussels")): {"operator": "Eurostar (ex-Thalys)", "transit_min": 82, "base_ils_pp": 230.0, "co2_kg_pp": 3.1},
    frozenset(("Brussels", "Amsterdam")): {"operator": "Eurostar / IC Direct", "transit_min": 112, "base_ils_pp": 195.0, "co2_kg_pp": 2.9},
    frozenset(("Paris", "Amsterdam")): {"operator": "Eurostar (ex-Thalys)", "transit_min": 200, "base_ils_pp": 360.0, "co2_kg_pp": 5.8},
    frozenset(("London", "Brussels")): {"operator": "Eurostar", "transit_min": 121, "base_ils_pp": 385.0, "co2_kg_pp": 4.1},
    frozenset(("London", "Amsterdam")): {"operator": "Eurostar", "transit_min": 235, "base_ils_pp": 455.0, "co2_kg_pp": 6.4},
    frozenset(("Madrid", "Barcelona")): {"operator": "Renfe AVE / Iryo", "transit_min": 150, "base_ils_pp": 190.0, "co2_kg_pp": 5.2},
    frozenset(("Madrid", "Seville")): {"operator": "Renfe AVE", "transit_min": 150, "base_ils_pp": 175.0, "co2_kg_pp": 4.9},
    frozenset(("Barcelona", "Seville")): {"operator": "Renfe AVE", "transit_min": 330, "base_ils_pp": 290.0, "co2_kg_pp": 9.6},
    frozenset(("Berlin", "Munich")): {"operator": "DB ICE Sprinter", "transit_min": 235, "base_ils_pp": 265.0, "co2_kg_pp": 7.2},
    frozenset(("Frankfurt", "Munich")): {"operator": "DB ICE", "transit_min": 195, "base_ils_pp": 225.0, "co2_kg_pp": 6.0},
    frozenset(("Berlin", "Frankfurt")): {"operator": "DB ICE", "transit_min": 235, "base_ils_pp": 260.0, "co2_kg_pp": 7.1},
    frozenset(("Vienna", "Prague")): {"operator": "OBB Railjet", "transit_min": 240, "base_ils_pp": 165.0, "co2_kg_pp": 5.5},
    frozenset(("Vienna", "Budapest")): {"operator": "OBB Railjet", "transit_min": 160, "base_ils_pp": 135.0, "co2_kg_pp": 3.8},
    frozenset(("Prague", "Budapest")): {"operator": "EC Metropolitan", "transit_min": 400, "base_ils_pp": 185.0, "co2_kg_pp": 8.4},
    frozenset(("Milan", "Zurich")): {"operator": "EuroCity SBB/Trenitalia", "transit_min": 195, "base_ils_pp": 270.0, "co2_kg_pp": 4.1},
    frozenset(("Zurich", "Paris")): {"operator": "TGV Lyria", "transit_min": 245, "base_ils_pp": 395.0, "co2_kg_pp": 6.3},
    frozenset(("Zurich", "Munich")): {"operator": "EuroCity Express", "transit_min": 210, "base_ils_pp": 240.0, "co2_kg_pp": 4.8},
    frozenset(("Geneva", "Paris")): {"operator": "TGV Lyria", "transit_min": 190, "base_ils_pp": 340.0, "co2_kg_pp": 5.2},
}


def canonical_city(raw_name: str) -> str:
    """Map Hebrew, lowercase, or IATA alias to canonical English city key."""
    key = raw_name.strip().lower()
    if key in CITY_ALIASES:
        return CITY_ALIASES[key]
    for canon in CITY_HUBS:
        if canon.lower() == key:
            return canon
    return raw_name.strip().title()


def get_hub_info(city: str) -> Dict[str, Any]:
    """Return known hub metadata or a deterministic synthetic fallback hub."""
    if city in CITY_HUBS:
        return CITY_HUBS[city]
    code = "".join(ch for ch in city.upper() if ch.isalpha())[:3].ljust(3, "X")
    seed = sum(ord(ch) for ch in city)
    return {
        "iata": code,
        "name_he": city,
        "lat": 42.0 + ((seed % 14) - 7) * 0.9,
        "lon": 10.0 + (((seed // 7) % 18) - 9) * 1.1,
        "one_way_ils": 920.0,
    }
