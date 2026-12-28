"""Phase 3A orchestration facade for Telegram Super-Swarm V2 (Agents #41-#46)."""
from __future__ import annotations

import hashlib
import re
import struct
from typing import Any, Optional

from app.services.swarm_v2.swarm_v2_store import (
    add_diary_entry, create_sniper_watch, get_sniper_watch, list_diary_entries,
    pause_sniper_watch, redact_pii, update_sniper_watch_price, upsert_shabbat_reminder,
)
from app.tools.swarm_v2.claim_tool import (
    MAX_MEDIA_BYTES, draft_claim_letter, evaluate_flight_claim, format_claim_card_html,
    parse_claim_command, redact_claim_pii, validate_media_bytes,
)
from app.tools.swarm_v2.diary_tool import (
    build_blender_tour_payload, build_daily_rtl_summary, format_diary_card_html, render_diary_html_album,
)
from app.tools.swarm_v2.gps_guide_tool import MAX_VOICE_BYTES, match_nearby_poi_async
from app.tools.swarm_v2.radar_tool import (
    analyze_tourist_quote, format_radar_card_html, get_negotiation_phrase, parse_radar_command,
)
from app.tools.swarm_v2.schemas import ClaimRequest, RadarRequest, SniperWatchCreateRequest, SniperWatchResponse
from app.tools.swarm_v2.shabbat_tool import format_shabbat_card_html, get_shabbat_concierge
from app.tools.swarm_v2.sniper_tool import FX_TO_USD, evaluate_sniper_fare, format_sniper_card_html, parse_sniper_command

# Ephemeral RAM-only ownership caches — NEVER persisted to DB.
_CLAIM_CACHE: dict[tuple[str, int], dict[str, Any]] = {}
_RADAR_CACHE: dict[tuple[str, int], dict[str, Any]] = {}
_LANG_BCP47 = {
    "th": "th-TH", "it": "it-IT", "fr": "fr-FR", "es": "es-ES", "ja": "ja-JP",
    "cs": "cs-CZ", "hu": "hu-HU", "el": "el-GR", "ar": "ar-AE", "he": "he-IL", "en": "en-US",
}


def _chat_int(chat_id: int | str) -> int:
    try:
        return int(str(chat_id).strip())
    except (TypeError, ValueError):
        return 0


def _stub_ogg_bytes(text: str, lang_code: str) -> bytes:
    """Deterministic valid OggS/OpusHead bytes for fully offline environments."""
    digest = hashlib.sha256(f"{lang_code}|{text}".encode("utf-8")).digest()
    serial = struct.unpack("<I", digest[:4])[0]
    opus = b"OpusHead" + struct.pack("<BBHIhB", 1, 1, 312, 48000, 0, 0)
    hdr = struct.pack("<4sBBQIIIBB", b"OggS", 0, 0x02, 0, serial, 0, 0, 1, len(opus)) + opus
    eos_p = b"OpusTags" + struct.pack("<II", 0, 0) + digest[:16]
    eos = struct.pack("<4sBBQIIIBB", b"OggS", 0, 0x04, 48000, serial, 1, 0, 1, len(eos_p)) + eos_p
    return (hdr + eos)[:MAX_VOICE_BYTES]


def _tts_ogg(text: str, lang_code: str = "he-IL") -> dict[str, Any]:
    """Synthesize OGG/Opus bytes strictly in memory (<= 1MB) with offline fallback."""
    try:
        from app.bot.voice_tts_engine import synthesize_speech_ogg

        res = synthesize_speech_ogg(text, lang_code=lang_code)
        raw = bytes(res.get("audio_bytes") or b"")
        if 0 < len(raw) <= MAX_VOICE_BYTES:
            return {"audio_bytes": raw, "duration_sec": int(res.get("duration_sec") or 2), "fallback_used": bool(res.get("fallback_used"))}
    except Exception:
        pass
    return {"audio_bytes": _stub_ogg_bytes(text, lang_code), "duration_sec": max(1, min(15, len(text) // 12 + 1)), "fallback_used": True}


async def handle_sniper(chat_id: int | str, text_or_req: str | SniperWatchCreateRequest | dict[str, Any]) -> dict[str, Any]:
    cid = _chat_int(chat_id)
    if isinstance(text_or_req, str):
        parsed = parse_sniper_command(text_or_req)
        dest, month, budget, bags = parsed["destination"], parsed["travel_month"], float(parsed["max_budget_usd"]), 1
    else:
        req = text_or_req if isinstance(text_or_req, SniperWatchCreateRequest) else SniperWatchCreateRequest.model_validate({"chat_id": cid, **text_or_req})
        dest, month, bags = req.destination, req.travel_month, req.bags_count
        budget = round(req.max_budget_usd * FX_TO_USD.get(req.currency, 1.0), 2)
    carry, checked = (35.0 if bags >= 1 else 0.0), (55.0 * max(0, bags - 1))
    ev = evaluate_sniper_fare(dest, budget, travel_month=month, carry_on_usd=carry, checked_bag_usd=checked)
    watch = create_sniper_watch(cid, ev["destination"], ev["max_budget_usd"], ev["baseline_price_usd"], travel_month=ev["travel_month"], last_price_usd=ev["last_price_usd"])
    card_html, keyboard = format_sniper_card_html({**ev, **watch, "breakdown": ev["breakdown"]})
    resp = SniperWatchResponse(
        id=int(watch["id"]), chat_id=cid, destination=watch["destination"], travel_month=watch.get("travel_month"),
        max_budget_usd=watch["max_budget_usd"], baseline_price_usd=watch["baseline_price_usd"], last_price_usd=watch["last_price_usd"],
        drop_pct=ev["drop_pct"], is_mistake_fare=ev["is_mistake_fare"], budget_hit=ev["budget_hit"],
        active=bool(watch.get("active", True)), breakdown=ev["breakdown"], alert_html=card_html,
        created_at=watch.get("created_at"), updated_at=watch.get("updated_at"),
    )
    return {"watch": watch, "result": ev, "response": resp, "card_html": card_html, "keyboard": keyboard}


async def pause_sniper_for_chat(watch_id: int, chat_id: int | str) -> Optional[dict[str, Any]]:
    return pause_sniper_watch(int(watch_id), _chat_int(chat_id))


async def check_sniper_watch(watch_id: int, chat_id: int | str, candidate_price_usd: Optional[float] = None) -> Optional[dict[str, Any]]:
    cid = _chat_int(chat_id)
    watch = get_sniper_watch(int(watch_id), chat_id=cid)
    if not watch:
        return None
    price = candidate_price_usd if candidate_price_usd is not None else float(watch["last_price_usd"])
    ev = evaluate_sniper_fare(watch["destination"], watch["max_budget_usd"], travel_month=watch.get("travel_month"), candidate_price_usd=price, baseline_price_usd=watch["baseline_price_usd"])
    if candidate_price_usd is not None:
        watch = update_sniper_watch_price(int(watch_id), ev["last_price_usd"], chat_id=cid) or watch
    card_html, keyboard = format_sniper_card_html({**ev, **watch, "breakdown": ev["breakdown"]})
    return {"watch": watch, "result": ev, "card_html": card_html, "keyboard": keyboard}


async def handle_guide_location(chat_id: int | str, lat: float, lon: float) -> dict[str, Any]:
    """Match nearby POI via 3-tier discovery strictly in RAM; never logs or persists lat/lon."""
    resp = await match_nearby_poi_async(_chat_int(chat_id), float(lat), float(lon), allow_dynamic=True)
    voice_bytes: Optional[bytes] = None
    if resp.matched and not resp.cooldown_skipped and resp.script_he:
        voice_bytes = _tts_ogg(resp.script_he, "he-IL")["audio_bytes"]
        resp.voice_ogg_bytes_len, resp.voice_ready = len(voice_bytes), bool(voice_bytes)
    return {"response": resp, "voice_bytes": voice_bytes, "filename": "guide.ogg"}


async def handle_claim(chat_id: int | str, text_or_req: str | ClaimRequest | dict[str, Any], image_bytes: Optional[bytes] = None) -> dict[str, Any]:
    cid = _chat_int(chat_id)
    if image_bytes is not None:
        ok, info = validate_media_bytes(image_bytes, MAX_MEDIA_BYTES)
        if not ok:
            return {"status": "invalid_media", "error": info}
    if isinstance(text_or_req, str):
        safe_txt = redact_claim_pii(text_or_req)
        req = ClaimRequest(chat_id=cid, **parse_claim_command(safe_txt if safe_txt.strip() else "LY315 9 3300"))
    else:
        req = text_or_req if isinstance(text_or_req, ClaimRequest) else ClaimRequest.model_validate({"chat_id": cid, **text_or_req})
    resp = evaluate_flight_claim(req)
    _CLAIM_CACHE[(resp.claim_id, cid)] = {"claim": resp, "passenger_name": req.passenger_name, "flight_date": req.flight_date or "[DD/MM/YYYY]"}
    card_html, keyboard = format_claim_card_html(resp)
    return {"status": "ok", "response": resp, "card_html": card_html, "keyboard": keyboard}


async def build_claim_draft_for_chat(claim_id: str, chat_id: int | str) -> Optional[dict[str, Any]]:
    entry = _CLAIM_CACHE.get((str(claim_id), _chat_int(chat_id)))
    return draft_claim_letter(entry["claim"], passenger_name=entry["passenger_name"], flight_date=entry["flight_date"]) if entry else None


async def handle_shabbat(chat_id: int | str, city: str, target_date: Optional[str] = None, remind: bool = False) -> dict[str, Any]:
    cid = _chat_int(chat_id)
    resp = get_shabbat_concierge(city, target_date=target_date)
    if remind:
        rem = upsert_shabbat_reminder(cid, resp.city, resp.candle_lighting_iso, active=True)
        resp.reminder_registered, resp.reminder_id = True, rem.get("id")
    card_html, keyboard = format_shabbat_card_html(resp)
    return {"response": resp, "card_html": card_html, "keyboard": keyboard}


async def handle_diary_entry(chat_id: int | str, trip_id: str, entry_type: str, content: str, trip_title: str = "My Trip", city: Optional[str] = None) -> dict[str, Any]:
    return {"entry": add_diary_entry(_chat_int(chat_id), trip_id, entry_type, redact_pii(content), trip_title=trip_title, city=city)}


async def compile_diary_for_chat(chat_id: int | str, trip_id: str, with_blender: bool = False) -> dict[str, Any]:
    entries = list_diary_entries(_chat_int(chat_id), trip_id=trip_id)
    compiled = build_daily_rtl_summary(trip_id, entries)
    card_html, keyboard = format_diary_card_html(compiled)
    return {
        "response": compiled, "card_html": card_html, "keyboard": keyboard,
        "html_album": compiled.export_html or render_diary_html_album(compiled, entries),
        "blender_payload": build_blender_tour_payload(compiled) if with_blender else None,
    }


async def handle_radar(chat_id: int | str, text_or_req: str | RadarRequest | dict[str, Any], image_bytes: Optional[bytes] = None) -> dict[str, Any]:
    cid = _chat_int(chat_id)
    if image_bytes is not None:
        ok, info = validate_media_bytes(image_bytes, MAX_MEDIA_BYTES)
        if not ok:
            return {"status": "invalid_media", "error": info}
    if isinstance(text_or_req, str):
        raw = re.sub(r"^\s*/radar(?:@\w+)?\s*", "", text_or_req, flags=re.IGNORECASE).strip() or "Rome taxi airport 90 EUR"
        req = RadarRequest(chat_id=cid, **parse_radar_command(raw))
    else:
        req = text_or_req if isinstance(text_or_req, RadarRequest) else RadarRequest.model_validate({"chat_id": cid, **text_or_req})
    resp = analyze_tourist_quote(req)
    neg = get_negotiation_phrase(resp.city)
    _RADAR_CACHE[(resp.radar_id, cid)] = {"phrase": resp.bargain_phrase_local, "phonetic": resp.bargain_phonetic, "lang_code": neg["local_lang_code"], "city": resp.city}
    card_html, keyboard = format_radar_card_html(resp, resp.radar_id)
    return {"status": "ok", "response": resp, "card_html": card_html, "keyboard": keyboard}


async def synthesize_radar_voice_for_chat(quote_id: str, chat_id: int | str) -> Optional[dict[str, Any]]:
    cached = _RADAR_CACHE.get((str(quote_id), _chat_int(chat_id)))
    if not cached:
        return None
    bcp47 = _LANG_BCP47.get(cached["lang_code"], "en-US")
    tts = _tts_ogg(cached["phrase"], bcp47)
    return {
        "audio_bytes": tts["audio_bytes"], "filename": "bargain.ogg", "duration_sec": tts["duration_sec"],
        "lang_code": bcp47, "phrase": cached["phrase"], "phonetic": cached["phonetic"], "fallback_used": tts["fallback_used"],
    }
