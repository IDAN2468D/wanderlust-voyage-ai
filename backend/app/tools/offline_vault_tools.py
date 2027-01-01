"""Agent #39 — Offline Survival Pack compiler with 5s live FX fallback."""

from datetime import datetime, timezone
import hashlib
import os
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.api.offline_vault_schemas import (
    CurrencyQuickRow,
    EmergencyContacts,
    OfflinePackRequest,
    OfflineSurvivalPack,
    TaxiCard,
    VaultBookingRef,
    VaultDaySummary,
)
from app.tools.offline_vault_data import OFFLINE_FX_PER_USD, TAXI_TEMPLATES, resolve_country_profile
from app.tools.offline_vault_security import (
    MAX_PACK_BYTES,
    canonical_json,
    compute_pack_checksum,
    format_date_dmy,
    has_pii_leak,
    render_offline_pack_html,
    scrub_pii_text,
    verify_pack_checksum,
)

__all__ = [
    "MAX_PACK_BYTES", "build_offline_survival_pack", "compute_pack_checksum",
    "format_date_dmy", "has_pii_leak", "offline_vault_agent",
    "render_offline_pack_html", "scrub_pii_text", "verify_pack_checksum",
]


def _fetch_live_fx_rates(local_currency: str) -> Optional[Dict[str, float]]:
    """Fetch live USD-based FX rates with strict 5s timeout; returns None on error."""
    try:
        with httpx.Client(timeout=5.0) as client:
            resp = client.get("https://open.er-api.com/v6/latest/USD")
            resp.raise_for_status()
            rates = resp.json().get("rates", {})
            if all(k in rates and float(rates[k]) > 0 for k in ("ILS", "EUR", local_currency)):
                return {"USD": 1.0, "ILS": float(rates["ILS"]), "EUR": float(rates["EUR"]), local_currency: float(rates[local_currency])}
    except Exception:
        return None
    return None


def _resolve_fx(local_currency: str) -> Tuple[Dict[str, float], bool]:
    """Use live FX only when explicitly enabled; default to deterministic offline table."""
    if os.getenv("OFFLINE_VAULT_LIVE_FX") == "1":
        live = _fetch_live_fx_rates(local_currency)
        if live:
            return live, False
    local_rate = OFFLINE_FX_PER_USD.get(local_currency, 1.0)
    return {"USD": 1.0, "ILS": OFFLINE_FX_PER_USD["ILS"], "EUR": OFFLINE_FX_PER_USD["EUR"], local_currency: local_rate}, True


def _build_taxi_cards(req: OfflinePackRequest, profile: Dict[str, Any]) -> List[TaxiCard]:
    lang = profile["lang"]
    tpl = TAXI_TEMPLATES.get(lang, TAXI_TEMPLATES["en"])
    hotel_name = scrub_pii_text(req.hotel_name or f"Hotel in {req.destination}")
    hotel_addr = scrub_pii_text(req.hotel_address or f"Central District, {req.destination}")
    airport_code = scrub_pii_text(req.airport_code or profile["airport_code"])
    airport_name = scrub_pii_text(req.airport_name or profile["airport_name"])
    cards = [
        TaxiCard(
            id="taxi-hotel", card_type="hotel",
            title_he="כרטיס מונית למלון", title_en="Hotel Taxi Card", language_code=lang,
            local_instruction=tpl["hotel"], local_destination_name=hotel_name, local_address=hotel_addr,
            phonetic_guide=tpl["phonetic_hotel"],
            hebrew_translation=f"בבקשה קח אותי למלון {hotel_name}",
            english_translation=f"Please take me to {hotel_name}",
            estimated_fare_note=profile["fare_note"],
        ),
        TaxiCard(
            id="taxi-airport", card_type="airport",
            title_he="כרטיס מונית לשדה התעופה", title_en="Airport Taxi Card", language_code=lang,
            local_instruction=tpl["airport"], local_destination_name=f"{airport_name} ({airport_code})",
            local_address=f"{airport_name} — International Departures",
            phonetic_guide=tpl["phonetic_airport"],
            hebrew_translation=f"בבקשה קח אותי לשדה התעופה {airport_code}",
            english_translation=f"Please take me to {airport_code} airport",
            estimated_fare_note=profile["fare_note"],
        ),
    ]
    for idx, stop in enumerate(req.custom_taxi_stops[:6], start=1):
        stop_name = scrub_pii_text(stop.name)
        cards.append(TaxiCard(
            id=f"taxi-custom-{idx}", card_type="custom",
            title_he=scrub_pii_text(stop.title_he),
            title_en=scrub_pii_text(stop.title_en or stop.name),
            language_code=lang, local_instruction=tpl["custom"],
            local_destination_name=stop_name, local_address=scrub_pii_text(stop.address),
            phonetic_guide=tpl["phonetic_hotel"],
            hebrew_translation=f"בבקשה קח אותי ל-{stop_name}",
            english_translation=f"Please take me to {stop_name}",
        ))
    return cards


def build_offline_survival_pack(raw_req: OfflinePackRequest | Dict[str, Any]) -> OfflineSurvivalPack:
    """Compile a deterministic, SHA-256 checksummed, <= 256 KB OfflineSurvivalPack."""
    req = raw_req if isinstance(raw_req, OfflinePackRequest) else OfflinePackRequest.model_validate(raw_req)
    country_code, profile, dest_he = resolve_country_profile(req.destination, req.country_code)
    local_cur = profile["currency"]
    fx, fallback_used = _resolve_fx(local_cur)
    local_per_usd = fx[local_cur]
    now = datetime.now(timezone.utc)
    start_dmy = format_date_dmy(req.start_date) or now.strftime("%d/%m/%Y")
    end_dmy = format_date_dmy(req.end_date)
    date_range = f"{start_dmy} – {end_dmy}" if end_dmy else f"{start_dmy} ({req.duration_days} ימים)"

    cheat_sheet = [
        CurrencyQuickRow(
            local_amount=float(amt), local_currency=local_cur, local_symbol=profile["symbol"],
            ils_value=round((amt / local_per_usd) * fx["ILS"], 2),
            usd_value=round(amt / local_per_usd, 2),
            eur_value=round((amt / local_per_usd) * fx["EUR"], 2),
        )
        for amt in profile["sample_amounts"]
    ]
    refs: List[VaultBookingRef] = [
        VaultBookingRef(
            label_he=scrub_pii_text(r.label_he), label_en=scrub_pii_text(r.label_en),
            provider=scrub_pii_text(r.provider), confirmation_code=scrub_pii_text(r.confirmation_code),
            date_formatted=format_date_dmy(r.date_formatted), notes=scrub_pii_text(r.notes),
        ) for r in req.booking_refs
    ]
    if req.hotel_confirmation_code:
        refs.insert(0, VaultBookingRef(label_he="אישור מלון", label_en="Hotel Confirmation", provider=scrub_pii_text(req.hotel_name or "Hotel"), confirmation_code=scrub_pii_text(req.hotel_confirmation_code), date_formatted=start_dmy))
    if req.flight_confirmation_code:
        refs.insert(0, VaultBookingRef(label_he="אישור טיסה", label_en="Flight Confirmation", provider=scrub_pii_text(req.flight_number or "Flight"), confirmation_code=scrub_pii_text(req.flight_confirmation_code), date_formatted=start_dmy))
    days = [
        VaultDaySummary(
            day_number=d.day_number, date_formatted=format_date_dmy(d.date_formatted),
            title=scrub_pii_text(d.title), highlights=[scrub_pii_text(h) for h in d.highlights[:5]],
        ) for d in req.day_summaries
    ]
    emergency = EmergencyContacts(
        country_name_he=profile["country_name_he"], country_name_en=profile["country_name_en"],
        police=profile["police"], ambulance=profile["ambulance"], fire=profile["fire"],
        general_sos=profile["general_sos"], israeli_embassy_name=profile["embassy_name"],
        israeli_embassy_phone=profile["embassy_phone"], israeli_embassy_address=profile["embassy_addr"],
        chabad_info=profile["chabad"],
    )
    digest_seed = f"{req.destination}:{start_dmy}".encode("utf-8")
    pack_id = scrub_pii_text(req.trip_id or f"vault-{country_code.lower()}-{hashlib.sha256(digest_seed).hexdigest()[:8]}")
    draft: Dict[str, Any] = {
        "schema_version": "1.0", "pack_id": pack_id,
        "generated_at": now.isoformat().replace("+00:00", "Z"), "generated_date_formatted": now.strftime("%d/%m/%Y"),
        "destination": scrub_pii_text(req.destination), "destination_he": scrub_pii_text(dest_he),
        "country_code": country_code, "date_range_formatted": date_range,
        "duration_days": req.duration_days, "travelers_count": req.travelers_count,
        "local_currency": local_cur, "local_currency_symbol": profile["symbol"],
        "fx_rate_per_ils": round(local_per_usd / fx["ILS"], 4), "fx_rate_per_usd": round(local_per_usd, 4),
        "fx_rate_per_eur": round(local_per_usd / fx["EUR"], 4),
        "emergency_contacts": emergency.model_dump(), "currency_cheat_sheet": [c.model_dump() for c in cheat_sheet],
        "taxi_cards": [t.model_dump() for t in _build_taxi_cards(req, profile)],
        "booking_refs": [r.model_dump() for r in refs[:20]], "itinerary_days": [d.model_dump() for d in days],
        "offline_tips_he": ["שמרו צילום מסך נוסף של כרטיס המונית.", "ודאו שנפח הסוללה מעל 30% לפני הנחיתה."],
        "offline_tips_en": ["Keep a backup screenshot of your Taxi Card.", "Keep phone battery above 30% before landing."],
        "fallback_used": fallback_used, "payload_bytes": 1, "sha256_checksum": "0" * 64,
    }
    encoded_len = len(canonical_json(draft).encode("utf-8"))
    if encoded_len > MAX_PACK_BYTES:
        draft["itinerary_days"] = [{**d, "highlights": d["highlights"][:1]} for d in draft["itinerary_days"][:14]]
    validated = OfflineSurvivalPack.model_validate(draft)
    dumped = validated.model_dump()
    encoded_len = len(canonical_json(dumped).encode("utf-8"))
    if encoded_len > MAX_PACK_BYTES:
        dumped["itinerary_days"] = []
        dumped["offline_tips_he"] = dumped["offline_tips_he"][:1]
        dumped["offline_tips_en"] = dumped["offline_tips_en"][:1]
        encoded_len = len(canonical_json(dumped).encode("utf-8"))
    dumped["payload_bytes"] = min(encoded_len, MAX_PACK_BYTES)
    dumped["sha256_checksum"] = compute_pack_checksum(dumped)
    return OfflineSurvivalPack.model_validate(dumped)


def offline_vault_agent(destination: str, **kwargs: Any) -> Dict[str, Any]:
    """Thin Agent #39 wrapper returning a serialized OfflineSurvivalPack dict."""
    return build_offline_survival_pack({"destination": destination, **kwargs}).model_dump()
