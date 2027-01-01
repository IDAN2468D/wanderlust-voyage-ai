"""Versioned offline baggage rules table for top 15 TLV airlines (Agent #54)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple

RULES_VERSION = "2026-Q4"
EUR_TO_ILS = 4.0
EUR_TO_USD = 1.09


@dataclass(frozen=True)
class FareTierRule:
    """Allowance and fee deltas (EUR baseline) for a single airline fare tier."""

    dims_cm: Tuple[float, float, float]  # sorted L >= W >= D
    max_weight_kg: float
    online_upgrade_eur: float
    gate_penalty_eur: float


@dataclass(frozen=True)
class AirlineBaggagePolicy:
    """Baggage rules across personal, priority cabin, and 20kg checked tiers."""

    canonical_name: str
    iata: str
    aliases: Tuple[str, ...]
    tiers: Dict[str, FareTierRule]
    version: str = RULES_VERSION


def _policy(
    name: str,
    iata: str,
    aliases: Tuple[str, ...],
    basic: Tuple[float, float, float, float, float, float],
    priority: Tuple[float, float, float, float, float, float],
    checked: Tuple[float, float, float, float, float, float],
) -> AirlineBaggagePolicy:
    return AirlineBaggagePolicy(
        canonical_name=name,
        iata=iata,
        aliases=aliases,
        tiers={
            "basic_personal": FareTierRule((basic[0], basic[1], basic[2]), basic[3], basic[4], basic[5]),
            "cabin_priority": FareTierRule((priority[0], priority[1], priority[2]), priority[3], priority[4], priority[5]),
            "checked_20kg": FareTierRule((checked[0], checked[1], checked[2]), checked[3], checked[4], checked[5]),
        },
    )


TLV_AIRLINE_POLICIES: Tuple[AirlineBaggagePolicy, ...] = (
    _policy(
        "Wizz Air", "W6", ("wizz", "wizzair", "ויז", "וויז", "ויזאייר"),
        (40, 30, 20, 10.0, 24.0, 62.0), (55, 40, 23, 10.0, 32.0, 68.0), (149, 119, 171, 20.0, 48.0, 85.0),
    ),
    _policy(
        "Ryanair", "FR", ("ryan", "ryan air", "ריאנאייר", "ריינאייר"),
        (40, 25, 20, 10.0, 22.0, 69.99), (55, 40, 20, 10.0, 34.0, 69.99), (119, 119, 81, 20.0, 45.0, 75.0),
    ),
    _policy(
        "easyJet", "U2", ("easy jet", "איזיגט", "איזיג'ט", "איזי גט"),
        (45, 36, 20, 15.0, 26.0, 58.0), (56, 45, 25, 15.0, 35.0, 58.0), (158, 100, 75, 23.0, 46.0, 72.0),
    ),
    _policy(
        "El Al", "LY", ("elal", "el al lite", "אל על", "אלעל", "סאן דור", "sundor"),
        (56, 45, 25, 8.0, 38.0, 70.0), (56, 45, 25, 8.0, 38.0, 70.0), (158, 100, 75, 23.0, 50.0, 90.0),
    ),
    _policy(
        "Arkia", "IZ", ("ארקיע",),
        (55, 40, 20, 7.0, 28.0, 55.0), (55, 40, 20, 8.0, 32.0, 60.0), (158, 100, 75, 20.0, 42.0, 75.0),
    ),
    _policy(
        "Israir", "6H", ("ישראייר",),
        (55, 40, 20, 8.0, 28.0, 55.0), (55, 40, 20, 8.0, 32.0, 60.0), (158, 100, 75, 23.0, 44.0, 78.0),
    ),
    _policy(
        "Aegean", "A3", ("aegean airlines", "אגאן", "אגיאן"),
        (56, 45, 25, 8.0, 30.0, 60.0), (56, 45, 25, 8.0, 30.0, 60.0), (158, 100, 75, 23.0, 45.0, 75.0),
    ),
    _policy(
        "Lufthansa", "LH", ("לופטהנזה",),
        (55, 40, 23, 8.0, 35.0, 65.0), (55, 40, 23, 8.0, 35.0, 65.0), (158, 100, 75, 23.0, 55.0, 95.0),
    ),
    _policy(
        "Air France", "AF", ("airfrance", "אייר פראנס"),
        (55, 35, 25, 12.0, 35.0, 65.0), (55, 35, 25, 12.0, 35.0, 65.0), (158, 100, 75, 23.0, 55.0, 95.0),
    ),
    _policy(
        "ITA", "AZ", ("ita airways", "alitalia", "איטה", "אליטליה"),
        (55, 35, 25, 8.0, 32.0, 60.0), (55, 35, 25, 8.0, 32.0, 60.0), (158, 100, 75, 23.0, 50.0, 88.0),
    ),
    _policy(
        "Turkish", "TK", ("turkish airlines", "טורקיש", "טורקיש איירליינס"),
        (55, 40, 23, 8.0, 30.0, 60.0), (55, 40, 23, 8.0, 30.0, 60.0), (158, 100, 75, 20.0, 48.0, 85.0),
    ),
    _policy(
        "FlyDubai", "FZ", ("fly dubai", "פליי דובאי", "פליידובאי"),
        (55, 38, 20, 7.0, 28.0, 58.0), (55, 38, 20, 7.0, 28.0, 58.0), (158, 100, 75, 20.0, 45.0, 80.0),
    ),
    _policy(
        "Emirates", "EK", ("אמירייטס", "אמירטס"),
        (55, 38, 20, 7.0, 32.0, 68.0), (55, 38, 20, 7.0, 32.0, 68.0), (158, 100, 75, 25.0, 55.0, 100.0),
    ),
    _policy(
        "United", "UA", ("united airlines", "יונייטד"),
        (43, 25, 22, 10.0, 40.0, 75.0), (56, 35, 22, 15.0, 45.0, 85.0), (158, 100, 75, 23.0, 60.0, 110.0),
    ),
    _policy(
        "Delta", "DL", ("delta air lines", "דלתא"),
        (45, 35, 20, 10.0, 40.0, 75.0), (56, 35, 23, 15.0, 45.0, 85.0), (158, 100, 75, 23.0, 60.0, 110.0),
    ),
)

_FALLBACK_POLICY = _policy(
    "Standard Carrier", "XX", (),
    (40, 30, 20, 8.0, 30.0, 65.0), (55, 40, 23, 10.0, 38.0, 72.0), (158, 100, 75, 20.0, 50.0, 88.0),
)


def _lookup_map() -> Dict[str, AirlineBaggagePolicy]:
    mapping: Dict[str, AirlineBaggagePolicy] = {}
    for pol in TLV_AIRLINE_POLICIES:
        mapping[pol.canonical_name.lower()] = pol
        mapping[pol.iata.lower()] = pol
        for alias in pol.aliases:
            mapping[alias.lower()] = pol
    return mapping


_AIRLINE_INDEX = _lookup_map()


def normalize_airline(raw_airline: str) -> Tuple[str, AirlineBaggagePolicy, bool]:
    """Resolve user input (EN/HE/IATA) to a versioned airline policy.

    Returns ``(normalized_name, policy, used_default_fallback)``.
    """
    cleaned = " ".join((raw_airline or "").strip().lower().replace("_", " ").replace("-", " ").split())
    if cleaned in _AIRLINE_INDEX:
        pol = _AIRLINE_INDEX[cleaned]
        return pol.canonical_name, pol, False
    for key, pol in _AIRLINE_INDEX.items():
        if key and (key in cleaned or cleaned in key):
            return pol.canonical_name, pol, False
    return _FALLBACK_POLICY.canonical_name, _FALLBACK_POLICY, True


def list_supported_airlines() -> list[str]:
    """Return canonical names of all 15 supported TLV airlines."""
    return [p.canonical_name for p in TLV_AIRLINE_POLICIES]
