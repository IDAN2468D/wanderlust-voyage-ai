"""FastAPI router for Telegram Super-Swarm V2 (Agents #41-#46).

Mounted under `/api` in `app.main` -> `/api/v1/swarm-v2/*`.
Privacy invariants:
- `/guide` NEVER persists or logs raw GPS latitude/longitude coordinates.
- `/claim` returns bilingual statutory disclaimer + HITL draft letters (no auto-send).
- `/diary` persists only PII-redacted text via `swarm_v2_store.add_diary_entry`.
"""
from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query

from app.services.swarm_v2.swarm_v2_store import (
    add_diary_entry,
    create_sniper_watch,
    list_diary_entries,
    list_sniper_watches,
    pause_sniper_watch,
    upsert_shabbat_reminder,
)
from app.tools.swarm_v2.claim_tool import evaluate_flight_claim
from app.tools.swarm_v2.diary_tool import build_blender_tour_payload, build_daily_rtl_summary
from app.tools.swarm_v2.gps_guide_tool import match_nearby_poi_async
from app.tools.swarm_v2.radar_tool import analyze_tourist_quote
from app.tools.swarm_v2.schemas import (
    ClaimRequest,
    ClaimResponse,
    DiaryEntryCreateRequest,
    DiaryEntryResponse,
    GuideAudioResponse,
    GuideLocationRequest,
    RadarRequest,
    RadarResponse,
    ShabbatRequest,
    ShabbatResponse,
    SniperWatchCreateRequest,
    SniperWatchResponse,
)
from app.tools.swarm_v2.shabbat_tool import get_shabbat_concierge
from app.tools.swarm_v2.sniper_tool import evaluate_sniper_fare, format_sniper_card_html

router = APIRouter(prefix="/v1/swarm-v2", tags=["Telegram Super-Swarm V2"])


@router.post("/sniper", response_model=SniperWatchResponse, status_code=201)
async def create_sniper_watch_endpoint(payload: SniperWatchCreateRequest) -> SniperWatchResponse:
    """Evaluate a flight fare against baseline/budget and persist an active sniper watch."""
    carry_on = 35.0 if payload.bags_count >= 1 else 0.0
    checked_bag = 55.0 * max(0, payload.bags_count - 1)
    eval_res = evaluate_sniper_fare(
        destination=payload.destination,
        max_budget_usd=payload.max_budget_usd,
        travel_month=payload.travel_month,
        carry_on_usd=carry_on,
        checked_bag_usd=checked_bag,
    )
    watch = create_sniper_watch(
        chat_id=payload.chat_id,
        destination=eval_res["destination"],
        max_budget_usd=eval_res["max_budget_usd"],
        baseline_price_usd=eval_res["baseline_price_usd"],
        travel_month=eval_res["travel_month"],
        last_price_usd=eval_res["last_price_usd"],
    )
    merged: dict[str, Any] = {
        **watch,
        "drop_pct": eval_res["drop_pct"],
        "is_mistake_fare": eval_res["is_mistake_fare"],
        "budget_hit": eval_res["budget_hit"],
        "breakdown": eval_res["breakdown"],
    }
    alert_html, _kb = format_sniper_card_html(merged)
    merged["alert_html"] = alert_html
    return SniperWatchResponse.model_validate(merged)


@router.get("/sniper/{chat_id}", status_code=200)
async def list_sniper_watches_endpoint(
    chat_id: int,
    active_only: bool = Query(default=False),
) -> dict[str, Any]:
    """List price sniper watches registered for a Telegram chat_id."""
    watches = list_sniper_watches(chat_id=chat_id, active_only=active_only)
    return {"chat_id": chat_id, "count": len(watches), "watches": watches}


@router.post("/sniper/{watch_id}/pause", status_code=200)
async def pause_sniper_watch_endpoint(
    watch_id: int,
    chat_id: int = Query(..., description="Owner Telegram chat_id"),
) -> dict[str, Any]:
    """Pause a sniper watch idempotently with strict chat_id ownership verification."""
    watch = pause_sniper_watch(watch_id=watch_id, chat_id=chat_id)
    if watch is None:
        raise HTTPException(status_code=404, detail="Sniper watch not found or not owned by chat_id.")
    return {"status": "paused", "watch": watch}


@router.post("/guide", response_model=GuideAudioResponse, status_code=200)
async def gps_audio_guide_endpoint(payload: GuideLocationRequest) -> GuideAudioResponse:
    """Match nearest POI via 3-tier dynamic discovery in RAM (zero GPS retention or logging)."""
    return await match_nearby_poi_async(
        chat_id=payload.chat_id,
        lat=payload.lat,
        lon=payload.lon,
        allow_dynamic=payload.allow_dynamic,
    )


@router.post("/claim", response_model=ClaimResponse, status_code=200)
async def flight_claim_endpoint(payload: ClaimRequest) -> ClaimResponse:
    """Evaluate flight delay/cancellation under Israeli Tibi Law and EU261 (HITL draft only)."""
    return evaluate_flight_claim(payload)


@router.post("/shabbat", response_model=ShabbatResponse, status_code=200)
async def shabbat_concierge_endpoint(
    payload: ShabbatRequest,
    remind: bool = Query(default=False, description="Optionally persist a T-2h Shabbat reminder"),
) -> ShabbatResponse:
    """Return candle-lighting, Havdalah, nearby kosher spots, and optional T-2h reminder."""
    resp = get_shabbat_concierge(
        city=payload.city,
        target_date=payload.target_date,
        max_walk_km=payload.max_walk_km,
    )
    if payload.remind or remind:
        rem = upsert_shabbat_reminder(
            chat_id=payload.chat_id,
            city=resp.city,
            candle_lighting_iso=resp.candle_lighting_iso,
            active=True,
        )
        resp.reminder_registered = True
        resp.reminder_id = rem["id"]
    return resp


@router.post("/diary", response_model=DiaryEntryResponse, status_code=201)
async def create_diary_entry_endpoint(payload: DiaryEntryCreateRequest) -> DiaryEntryResponse:
    """Persist a PII-redacted travel diary entry (caption/transcript + city stop)."""
    row = add_diary_entry(
        chat_id=payload.chat_id,
        trip_id=payload.trip_id,
        entry_type=payload.entry_type,
        caption_or_transcript=payload.caption_or_transcript,
        trip_title=payload.trip_title,
        city=payload.city,
    )
    return DiaryEntryResponse.model_validate(row)


@router.get("/diary/{chat_id}/{trip_id}", status_code=200)
async def compile_diary_endpoint(
    chat_id: int,
    trip_id: str,
    trip_title: Optional[str] = Query(default=None),
    include_html: bool = Query(default=True),
    blender: bool = Query(default=True),
) -> dict[str, Any]:
    """Compile RTL Hebrew diary highlights, optional HTML album, and Agent #40 Blender payload."""
    entries = list_diary_entries(chat_id=chat_id, trip_id=trip_id)
    compiled = build_daily_rtl_summary(trip_id=trip_id, entries=entries, trip_title=trip_title)
    if not include_html:
        compiled.export_html = ""
    result = compiled.model_dump()
    if blender:
        result["blender_job"] = build_blender_tour_payload(compiled)
    return result


@router.post("/radar", response_model=RadarResponse, status_code=200)
async def tourist_radar_endpoint(payload: RadarRequest) -> RadarResponse:
    """Compare a quoted tourist price/taxi/FX rate against local mid-market benchmarks."""
    return analyze_tourist_quote(payload)
