"""
Standard MCP Server for Wanderlust Voyage AI Travel Tools.
Exposes flight search, destination weather forecast, and trip budget calculator
for external MCP clients (Cursor, Claude Desktop, Antigravity) and Agno agents.
"""
from typing import Any, Dict, Optional

try:
    from mcp.server.fastmcp import FastMCP
except (ImportError, ModuleNotFoundError):
    from mcp.server.mcpserver import MCPServer as FastMCP

from app.tools.budget_tools import calculate_trip_budget as _calculate_trip_budget
from app.tools.flight_tools import search_flights as _search_flights
from app.tools.weather_tools import get_destination_weather as _get_destination_weather
from app.rag.retriever import search_travel_knowledge as _search_travel_knowledge

mcp = FastMCP("wanderlust-travel-mcp")


@mcp.tool()
def search_flights(
    origin: str,
    destination: str,
    departure_date: str,
    return_date: Optional[str] = None,
    max_stops: int = 1,
) -> str:
    """Search for commercial flights between origin and destination on given dates."""
    return _search_flights(
        origin=origin,
        destination=destination,
        departure_date=departure_date,
        return_date=return_date,
        max_stops=max_stops,
    )


@mcp.tool()
def get_destination_weather(
    destination: str,
    start_date: str,
    duration_days: int = 7,
) -> str:
    """Retrieve live or fallback weather forecast, climate metrics, and plug info."""
    return _get_destination_weather(
        destination=destination,
        start_date=start_date,
        duration_days=duration_days,
    )


@mcp.tool()
def calculate_trip_budget(
    total_budget: float,
    flight_cost: float,
    accommodation_cost: float,
    daily_food_estimate: float,
    activities_cost: float,
    duration_days: int,
    local_transit_estimate: float = 15.0,
    emergency_buffer_percentage: float = 10.0,
    currency: str = "USD",
) -> str:
    """Calculate and audit trip expenses with live FX rates and 10% contingency buffer."""
    return _calculate_trip_budget(
        total_budget=total_budget,
        flight_cost=flight_cost,
        accommodation_cost=accommodation_cost,
        daily_food_estimate=daily_food_estimate,
        activities_cost=activities_cost,
        duration_days=duration_days,
        local_transit_estimate=local_transit_estimate,
        emergency_buffer_percentage=emergency_buffer_percentage,
        currency=currency,
    )


@mcp.tool()
def search_travel_knowledge(
    query: str,
    destination: Optional[str] = None,
    top_k: int = 4,
) -> str:
    """Search the Wanderlust RAG VectorStore for destination guides, TLV tips, visas, and Tax-Free rules."""
    return _search_travel_knowledge(
        query=query,
        destination=destination,
        top_k=top_k,
    )


@mcp.tool()
def replan_trip_day(
    destination: str,
    day_number: int = 1,
    slot: str = "morning",
    trigger_type: str = "weather",
    constraint_note: str = "",
) -> str:
    """Re-plan a specific trip day/slot due to weather, strike, or budget constraints."""
    import json
    from app.tools.replan_tools import apply_itinerary_swap

    seed_plan = {
        "destination": destination,
        "duration_days": max(1, day_number),
        "total_budget": 2400.0,
        "flight_cost": 550.0,
        "hotel_cost": 700.0,
        "activities_cost": 120.0,
        "structured_days": [{"day_number": day_number, "morning": {"activity": f"סיור בוקר ב{destination}"}}],
    }
    return json.dumps(apply_itinerary_swap(seed_plan, day_number, slot, trigger_type, constraint_note), ensure_ascii=False)


@mcp.tool()
def get_booking_readiness_timeline(
    booking_ref: str,
    destination: str,
    start_date: str = "2026-10-15",
    duration_days: int = 7,
) -> str:
    """Build T-30d/T-7d/T-24h pre-departure readiness milestones for a confirmed booking."""
    import json
    from app.tools.concierge_tools import build_pre_departure_timeline

    return json.dumps(
        build_pre_departure_timeline(booking_ref=booking_ref, destination=destination, start_date=start_date, duration_days=duration_days),
        ensure_ascii=False,
    )


@mcp.tool()
def get_acp_commerce_manifest() -> str:
    """Return signed ACP/UCP travel commerce protocol capability manifest."""
    import json
    from app.tools.acp_gateway_tools import get_acp_manifest

    return json.dumps(get_acp_manifest(), ensure_ascii=False)


@mcp.tool()
def create_travel_interest_watcher(
    user_id: str,
    raw_prompt_hebrew: str,
    target_category: str = "ALL",
    max_price_ils: float = 4500.0,
    auto_reserve_vip: bool = False,
) -> str:
    """Create a proactive natural-language travel interest watcher with semantic scoring."""
    import json
    from app.tools.interests_scout_tools import create_interest_watcher

    return json.dumps(
        create_interest_watcher(
            user_id=user_id,
            raw_prompt_hebrew=raw_prompt_hebrew,
            target_category=target_category,
            max_price_ils=max_price_ils,
            auto_reserve_vip=auto_reserve_vip,
        ),
        ensure_ascii=False,
    )


@mcp.tool()
def decompose_travel_screenshot(
    scene_type: str = "SANTORINI_CLIFFSIDE",
    travelers: int = 2,
    budget_ceiling_ils: float = 8500.0,
    image_source_url: Optional[str] = None,
    image_base64: Optional[str] = None,
    file_name: Optional[str] = None,
    custom_hint: Optional[str] = None,
) -> str:
    """Decompose a travel inspiration screenshot into bounding-box hotspots and a -10% bundle."""
    import json
    from app.tools.vision_trip_tools import decompose_travel_screenshot as _decompose

    return json.dumps(
        _decompose(
            scene_type=scene_type,
            image_source_url=image_source_url,
            image_base64=image_base64,
            file_name=file_name,
            custom_hint=custom_hint,
            travelers=travelers,
            budget_ceiling_ils=budget_ceiling_ils,
        ),
        ensure_ascii=False,
    )


@mcp.tool()
def scan_booking_price_drops(
    user_id: str,
    booking_ref: str,
    paid_amount_ils: float,
    destination: str = "Rome",
    vip_tier: str = "PLATINUM",
) -> str:
    """Scan live fare drops for a confirmed booking and issue automatic ILS wallet credits."""
    import json
    from app.tools.price_guard_tools import scan_price_drops_and_credit_wallet

    return json.dumps(
        scan_price_drops_and_credit_wallet(
            user_id=user_id,
            booking_ref=booking_ref,
            destination=destination,
            paid_amount_ils=paid_amount_ils,
            vip_tier=vip_tier,
        ),
        ensure_ascii=False,
    )


@mcp.tool()
async def search_vacations_elasticsearch(
    query: str,
    max_price_ils: float = 10000.0,
    vibe_tags: Optional[str] = None,
    shabbat_only: bool = False,
    limit: int = 6,
) -> str:
    """Hybrid BM25 + 768d kNN Elasticsearch 8 vacation search with RRF ranking, facets, and geo distance."""
    import json
    from app.tools.elasticsearch_vacation_tools import get_elastic_search_engine

    parsed_vibes = [v.strip().upper() for v in vibe_tags.split(",") if v.strip()] if vibe_tags else None
    engine = get_elastic_search_engine()
    res = await engine.hybrid_search(
        query=query,
        vibe_tags=parsed_vibes,
        max_price_ils=max_price_ils,
        shabbat_only=shabbat_only,
        limit=limit,
    )
    return json.dumps(res, ensure_ascii=False)


@mcp.tool()
def check_visa_and_passport_compliance(
    destination: str,
    nationality: str = "IL",
    passport_expiry_date: Optional[str] = None,
    return_date: Optional[str] = None,
    currency: str = "ILS",
) -> str:
    """Verify passport 6-month/3-month validity, visa/ETA rules, and fees (no passport numbers)."""
    import json
    from app.tools.visa_compliance_tools import check_visa_compliance_summary

    return json.dumps(
        check_visa_compliance_summary(
            destination=destination,
            nationality=nationality,
            passport_expiry_date=passport_expiry_date,
            return_date=return_date,
            currency=currency,
        ),
        ensure_ascii=False,
    )


@mcp.tool()
async def extract_itinerary_from_reel(
    url: str,
    hotel_address: Optional[str] = None,
    caption_hint: Optional[str] = None,
    trip_date: Optional[str] = None,
    currency: str = "ILS",
    locale: str = "he",
) -> str:
    """Extract deduplicated POIs from a TikTok/Reel/Short URL and return a 2-opt walking route."""
    import json
    from app.tools.reel_itinerary_tools import extract_itinerary_from_reel as _extract_reel

    res = await _extract_reel({
        "url": url,
        "hotel_address": hotel_address,
        "caption_hint": caption_hint,
        "trip_date": trip_date,
        "currency": currency,
        "locale": locale,
    })
    return json.dumps(res, ensure_ascii=False)


@mcp.tool()
def import_travel_reservations(
    raw_text: Optional[str] = None,
    destination: Optional[str] = None,
    source_mode: str = "text",
    max_results: int = 5,
) -> str:
    """Parse pasted reservation confirmations or discover Gmail bookings with conflict detection."""
    import json
    from app.tools.reservation_importer_tools import (
        detect_schedule_conflicts,
        extract_reservations_from_content,
        fetch_gmail_reservations,
    )

    if source_mode == "gmail" or not (raw_text and raw_text.strip()):
        items, engine, warnings = fetch_gmail_reservations(
            destination=destination, max_results=max_results
        )
    else:
        items, engine, warnings = extract_reservations_from_content(
            raw_text.encode("utf-8"), filename="confirmation.txt", content_type="text/plain"
        )
    conflicts = detect_schedule_conflicts(items)
    return json.dumps(
        {
            "parser_engine": engine,
            "reservations": [i.model_dump() for i in items],
            "conflicts": [c.model_dump() for c in conflicts],
            "total_amount_ils": round(sum(float(i.amount_ils) for i in items), 2),
            "warnings": warnings,
        },
        ensure_ascii=False,
    )


@mcp.tool()
def delegate_external_a2a_task(
    agent_url: str,
    message: str,
    metadata: Optional[Dict[str, Any]] = None,
    tenant_id: str = "default",
) -> str:
    """Delegate a travel task to an allowlisted external A2A agent with SSRF guardrails."""
    import json
    from app.tools.a2a_gateway_tools import delegate_a2a_task

    result = delegate_a2a_task(
        agent_url=agent_url,
        message=message,
        metadata=metadata,
        tenant_id=tenant_id,
    )
    return json.dumps(result, ensure_ascii=False)


@mcp.tool()
def scan_menu_or_receipt_image(
    image_base64: str,
    mode: str = "menu",
    target_currency: str = "ILS",
    language: str = "he",
    mime_type: Optional[str] = None,
) -> str:
    """Scan a base64 menu or receipt image (<=8MB) for translations, kosher/allergen flags, or itemized totals."""
    import base64
    import json
    from app.tools.receipt_menu_vision_tools import (
        scan_menu_or_receipt,
        validate_image_payload,
    )

    try:
        raw_b64 = image_base64.split(",", 1)[1] if image_base64.startswith("data:") and "," in image_base64 else image_base64
        image_bytes = base64.b64decode(raw_b64, validate=True)
    except Exception:
        return json.dumps({"error": "Invalid base64 image payload / קובץ base64 לא תקין"}, ensure_ascii=False)

    ok, err_msg, detected_mime = validate_image_payload(image_bytes, declared_mime=mime_type)
    if not ok:
        return json.dumps({"error": err_msg}, ensure_ascii=False)

    result = scan_menu_or_receipt(
        image_bytes=image_bytes,
        mode=mode,
        target_currency=target_currency,
        language=language,
        mime_type=detected_mime or mime_type,
    )
    return json.dumps(result, ensure_ascii=False)


@mcp.tool()
def create_price_sniper_watch(
    chat_id: int,
    destination: str,
    max_budget_usd: float,
    travel_month: Optional[str] = None,
    bags_count: int = 1,
    persist: bool = True,
) -> str:
    """MCP #21 (Agent #41): Evaluate a flight fare/mistake-fare drop and optionally persist a sniper watch."""
    import json
    from app.tools.swarm_v2.sniper_tool import evaluate_sniper_fare, format_sniper_card_html

    carry_on = 35.0 if bags_count >= 1 else 0.0
    checked_bag = 55.0 * max(0, bags_count - 1)
    eval_res = evaluate_sniper_fare(
        destination=destination,
        max_budget_usd=max_budget_usd,
        travel_month=travel_month,
        carry_on_usd=carry_on,
        checked_bag_usd=checked_bag,
    )
    payload: Dict[str, Any] = {
        **eval_res,
        "chat_id": chat_id,
        "breakdown": eval_res["breakdown"].model_dump(),
        "persisted": False,
    }
    if persist:
        try:
            from app.services.swarm_v2.swarm_v2_store import create_sniper_watch

            watch = create_sniper_watch(
                chat_id=chat_id,
                destination=eval_res["destination"],
                max_budget_usd=eval_res["max_budget_usd"],
                baseline_price_usd=eval_res["baseline_price_usd"],
                travel_month=eval_res["travel_month"],
                last_price_usd=eval_res["last_price_usd"],
            )
            payload.update({"watch": watch, "id": watch["id"], "persisted": True})
        except Exception as exc:
            payload["persist_error"] = type(exc).__name__
    alert_html, _kb = format_sniper_card_html(payload)
    payload["alert_html"] = alert_html
    return json.dumps(payload, ensure_ascii=False, default=str)


@mcp.tool()
async def trigger_gps_audio_guide(
    chat_id: int,
    lat: float,
    lon: float,
    radius_m: float = 250.0,
    allow_dynamic: bool = True,
) -> str:
    """MCP #22 (Agent #42): Match nearest POI via 3-tier dynamic discovery in RAM (NEVER logs or persists GPS)."""
    import json
    from app.tools.swarm_v2.gps_guide_tool import match_nearby_poi_async

    resp = await match_nearby_poi_async(
        chat_id=chat_id,
        lat=lat,
        lon=lon,
        radius_m=radius_m,
        allow_dynamic=allow_dynamic,
    )
    return json.dumps(resp.model_dump(), ensure_ascii=False)


@mcp.tool()
def evaluate_flight_compensation_claim(
    flight_no: str,
    delay_hours: float,
    distance_km: float,
    cancelled: bool = False,
    extraordinary_circumstances: bool = False,
    eu_carrier_or_departure: bool = True,
    israel_departure_or_arrival: bool = True,
    passenger_name: str = "Traveler",
    flight_date: Optional[str] = None,
    chat_id: int = 0,
) -> str:
    """MCP #23 (Agent #43): Evaluate Israeli Tibi Law & EU261 compensation with bilingual non-legal-advice disclaimer."""
    import json
    from app.tools.swarm_v2.claim_tool import evaluate_flight_claim
    from app.tools.swarm_v2.schemas import ClaimRequest

    req = ClaimRequest(
        chat_id=chat_id,
        flight_no=flight_no,
        delay_hours=delay_hours,
        distance_km=distance_km,
        cancelled=cancelled,
        extraordinary_circumstances=extraordinary_circumstances,
        eu_carrier_or_departure=eu_carrier_or_departure,
        israel_departure_or_arrival=israel_departure_or_arrival,
        passenger_name=passenger_name,
        flight_date=flight_date,
    )
    resp = evaluate_flight_claim(req)
    return json.dumps(resp.model_dump(), ensure_ascii=False)


@mcp.tool()
def get_shabbat_kosher_concierge(
    city: str,
    target_date: Optional[str] = None,
    max_walk_km: float = 1.8,
    chat_id: int = 0,
    remind: bool = False,
) -> str:
    """MCP #24 (Agent #44): Compute candle-lighting, Havdalah, nearby kosher spots, and optional T-2h reminder."""
    import json
    from app.tools.swarm_v2.shabbat_tool import get_shabbat_concierge

    resp = get_shabbat_concierge(city=city, target_date=target_date, max_walk_km=max_walk_km)
    if remind and chat_id:
        try:
            from app.services.swarm_v2.swarm_v2_store import upsert_shabbat_reminder

            rem = upsert_shabbat_reminder(
                chat_id=chat_id,
                city=resp.city,
                candle_lighting_iso=resp.candle_lighting_iso,
                active=True,
            )
            resp.reminder_registered = True
            resp.reminder_id = rem["id"]
        except Exception:
            pass
    return json.dumps(resp.model_dump(), ensure_ascii=False)


@mcp.tool()
def compile_trip_memory_diary(
    chat_id: int,
    trip_id: str,
    trip_title: Optional[str] = None,
    include_html: bool = False,
    include_blender_payload: bool = True,
) -> str:
    """MCP #25 (Agent #45): Compile RTL Hebrew travel diary highlights, optional HTML album, and Blender 3D payload."""
    import json
    from app.tools.swarm_v2.diary_tool import build_blender_tour_payload, build_daily_rtl_summary

    entries = []
    store_error: Optional[str] = None
    try:
        from app.services.swarm_v2.swarm_v2_store import list_diary_entries

        entries = list_diary_entries(chat_id=chat_id, trip_id=trip_id)
    except Exception as exc:
        store_error = type(exc).__name__
    compiled = build_daily_rtl_summary(trip_id=trip_id, entries=entries, trip_title=trip_title)
    if not include_html:
        compiled.export_html = ""
    payload = compiled.model_dump()
    if include_blender_payload:
        payload["blender_job"] = build_blender_tour_payload(compiled)
    if store_error:
        payload["store_error"] = store_error
    return json.dumps(payload, ensure_ascii=False, default=str)


@mcp.tool()
def analyze_tourist_price_radar(
    city: str,
    item_or_route: str,
    quoted_price: float,
    currency: str = "EUR",
    mode: str = "item",
    chat_id: int = 0,
) -> str:
    """MCP #26 (Agent #46): Compare a tourist quote/taxi/FX rate against benchmarks and return local negotiation phrase."""
    import json
    from app.tools.swarm_v2.radar_tool import analyze_tourist_quote
    from app.tools.swarm_v2.schemas import RadarRequest

    req = RadarRequest(
        chat_id=chat_id,
        city=city,
        mode=mode if mode in ("taxi", "fx", "item") else "item",
        item_or_route=item_or_route,
        quoted_price=quoted_price,
        currency=currency,
    )
    resp = analyze_tourist_quote(req)
    return json.dumps(resp.model_dump(), ensure_ascii=False)


@mcp.tool()
async def generate_blender_city_tour_video(
    stops: list[str],
    profile: str = "preview",
    title: str | None = None,
    trip_id: str | None = None,
    lighting: str = "golden_hour",
) -> str:
    """Build a zero-RCE 3D city tour plan and submit a Blender 5.3 MP4 render."""
    import json

    from app.tools.blender_tour_tools import (
        generate_blender_city_tour_video as _generate_blender_city_tour_video,
    )

    result = await _generate_blender_city_tour_video(
        stops=stops,
        profile=profile,
        title=title,
        trip_id=trip_id,
        lighting=lighting,
    )
    return json.dumps(result, ensure_ascii=False)


@mcp.tool()
async def generate_hotel_3d_neighborhood_twin(
    hotel_name: str,
    city: str,
    check_in_date: str,
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    render_mode: str = "auto_gpu",
) -> str:
    """MCP #28 (Agent #48): Analyze hotel sun, nightlife noise & DEM slope with Zero-RCE 3D twin."""
    import json

    from app.api.hotel_twin_schemas import HotelTwinRequest
    from app.services.hotel_twin_service import create_hotel_twin

    req = HotelTwinRequest(
        hotel_name=hotel_name,
        city=city,
        check_in_date=check_in_date,
        lat=lat,
        lon=lon,
        render_mode=render_mode if render_mode in ("auto_gpu", "webgl_only") else "auto_gpu",
    )
    result = await create_hotel_twin(req)
    return json.dumps(result.model_dump(), ensure_ascii=False)


@mcp.tool()
def evaluate_live_disruption_swap(
    trip_id: str,
    city: str,
    target_date: str,
    planned_activity: str,
    is_outdoor: bool = True,
    shabbat_observant: bool = False,
    max_delta_ils: float = 150.0,
) -> str:
    """Agent #51: Evaluate rain/heat/strike disruption and draft a pending_hitl indoor swap (never auto-mutates)."""
    import json

    from app.api.disruption_swap_schemas import DisruptionCheckRequest
    from app.tools.disruption_swap_tools import evaluate_live_disruption_swap as _eval_swap

    prop = _eval_swap(
        DisruptionCheckRequest(
            trip_id=trip_id,
            city=city,
            target_date=target_date,
            planned_activity=planned_activity,
            is_outdoor=is_outdoor,
            shabbat_observant=shabbat_observant,
            max_delta_ils=max_delta_ils,
        )
    )
    return json.dumps(prop.model_dump(), ensure_ascii=False)


@mcp.tool()
def build_jet_lag_circadian_plan(
    destination_city: str,
    departure_date: str,
    origin_tz: str = "Asia/Jerusalem",
    destination_tz: Optional[str] = None,
    arrival_local_hour: int = 10,
    chronotype: str = "balanced",
) -> str:
    """Agent #50 (MCP #24 on branch / V16 codename #30): Build a DST-safe circadian jet-lag plan."""
    import json
    from app.api.circadian_schemas import CircadianPlanRequest
    from app.tools.circadian_pacer_tools import build_circadian_plan

    safe_chrono = chronotype if chronotype in ("early_bird", "balanced", "night_owl") else "balanced"
    req = CircadianPlanRequest(
        origin_tz=origin_tz,
        destination_city=destination_city,
        destination_tz=destination_tz,
        departure_date=departure_date,
        arrival_local_hour=arrival_local_hour,
        chronotype=safe_chrono,  # type: ignore[arg-type]
    )
    return json.dumps(build_circadian_plan(req).model_dump(), ensure_ascii=False)


@mcp.tool()
def optimize_multi_city_open_jaw_route(
    cities: list[str],
    start_date: str = "15/06/2027",
    total_days: int = 9,
    origin_iata: str = "TLV",
    travelers: int = 2,
    checked_bags: int = 1,
    currency: str = "ILS",
    prefer_rail: bool = True,
) -> str:
    """Agent #47: 2-opt multi-city sequencing, Open-Jaw vs round-trip math, and Rail-vs-Flight comparison."""
    import json

    from app.tools.multi_city_route_tools import (
        optimize_multi_city_open_jaw_route as _optimize_route,
    )

    resp = _optimize_route({
        "origin_iata": origin_iata,
        "cities": cities,
        "start_date": start_date,
        "total_days": total_days,
        "travelers": travelers,
        "checked_bags": checked_bags,
        "currency": currency if currency in ("ILS", "USD", "EUR") else "ILS",
        "prefer_rail": prefer_rail,
    })
    return json.dumps(resp.model_dump(), ensure_ascii=False)


@mcp.tool()
def calculate_duty_free_vat_refund(
    trip_id: str,
    receipts: list[dict[str, Any]],
    travelers_count: int = 1,
) -> str:
    """MCP #32 (Agent #52): Estimate VAT refunds (top-20 countries) and Israeli Customs $200/person status."""
    import json

    from app.api.vat_tracker_schemas import ShoppingReceiptItem, VatTrackerRequest
    from app.tools.duty_free_vat_tools import calculate_vat_and_customs

    items = [ShoppingReceiptItem.model_validate(r) for r in receipts]
    req = VatTrackerRequest(trip_id=trip_id, travelers_count=travelers_count, receipts=items)
    resp = calculate_vat_and_customs(req, allow_live_fx=False)
    return json.dumps(resp.model_dump(), ensure_ascii=False)


@mcp.tool()
def analyze_street_transit_product_photo(
    image_base64: str,
    category_hint: str = "general_sign",
    city_hint: str | None = None,
    mime_type: str | None = None,
) -> str:
    """MCP #24 (Agent #49): Decode transit kiosks, ZTL signs, kosher/allergen & OTC labels in RAM (<=5MB)."""
    import base64
    import json
    from app.tools.street_vision_lens_tools import analyze_street_lens_image

    raw = image_base64.split(",", 1)[1] if image_base64.startswith("data:") and "," in image_base64 else image_base64
    data = base64.b64decode(raw, validate=True)
    res = analyze_street_lens_image(
        image_bytes=data,
        declared_mime=mime_type,
        category_hint=category_hint,
        city_hint=city_hint,
    )
    return json.dumps(res.model_dump(), ensure_ascii=False)


@mcp.tool()
def generate_travel_phrasebook(
    destination: str,
    categories: Optional[list[str]] = None,
    language: str = "he",
) -> str:
    """Agent #37: Generate a destination-aware travel phrasebook with Hebrew phonetics and BCP-47 TTS locales."""
    import json

    from app.tools.voice_concierge_tools import build_phrasebook_response

    result = build_phrasebook_response(
        destination=destination,
        categories=categories,
        language=language if language in ("he", "en") else "he",
    )
    return json.dumps(result, ensure_ascii=False)


@mcp.tool()
def build_offline_survival_pack(
    destination: str,
    start_date: Optional[str] = None,
    duration_days: int = 5,
    hotel_name: Optional[str] = None,
    hotel_address: Optional[str] = None,
    hotel_confirmation_code: Optional[str] = None,
    flight_number: Optional[str] = None,
    flight_confirmation_code: Optional[str] = None,
    airport_code: Optional[str] = None,
    language: str = "he",
) -> str:
    """Agent #39: Compile a SHA-256 checksummed, PII-free OfflineSurvivalPack with local-script Taxi Cards."""
    import json

    from app.tools.offline_vault_tools import build_offline_survival_pack as _build_pack

    pack = _build_pack({
        "destination": destination,
        "start_date": start_date,
        "duration_days": duration_days,
        "hotel_name": hotel_name,
        "hotel_address": hotel_address,
        "hotel_confirmation_code": hotel_confirmation_code,
        "flight_number": flight_number,
        "flight_confirmation_code": flight_confirmation_code,
        "airport_code": airport_code,
        "language": language if language in ("he", "en") else "he",
    })
    return json.dumps(pack.model_dump(), ensure_ascii=False)


@mcp.tool()
def optimize_airport_layover_and_lounges(
    airport_code: str,
    layover_hours: float = 3.0,
    card_programs: list[str] | None = None,
    arrival_time_hhmm: str = "10:00",
    currency: str = "ILS",
    language: str = "he",
) -> str:
    """MCP #24 (Agent #38): Match credit-card lounge tiers and compute GO/STAY layover safety."""
    import json
    from app.api.layover_schemas import LayoverOptimizeRequest
    from app.tools.layover_lounge_tools import optimize_layover_and_lounges

    req = LayoverOptimizeRequest(
        airport_code=airport_code,
        layover_hours=layover_hours,
        card_programs=card_programs or ["amex_platinum", "priority_pass"],
        arrival_time_hhmm=arrival_time_hhmm,
        currency=currency if currency in ("ILS", "USD", "EUR") else "ILS",
        language=language if language in ("he", "en") else "he",
    )
    return json.dumps(optimize_layover_and_lounges(req).model_dump(), ensure_ascii=False)


@mcp.tool()
def recalculate_drag_drop_itinerary(
    days: list[dict[str, Any]],
    shabbat_observant: bool = False,
    budget_cap_ils: float = 10000.0,
) -> str:
    """MCP #39 (Agent #59): Recalculate budget (ILS), transit minutes, pacing, and Shabbat conflicts."""
    import json
    from app.api.trip_studio_schemas import TripStudioRecalcRequest
    from app.tools.trip_studio_recalc_tools import (
        recalculate_drag_drop_itinerary as _recalc_studio,
    )

    req = TripStudioRecalcRequest(
        shabbat_observant=shabbat_observant,
        budget_cap_ils=budget_cap_ils,
        days=days,  # type: ignore[arg-type]
    )
    return json.dumps(_recalc_studio(req).model_dump(mode="json"), ensure_ascii=False)


@mcp.tool()
def balance_family_accessibility_trip(
    city: str,
    age_groups: list[str],
    planned_activities: list[str],
    needs_stroller_or_step_free: bool = False,
    trip_date: Optional[str] = None,
) -> str:
    """MCP #36 (Agent #56): Balance mixed-age walking caps, nap windows, and step-free flags."""
    import json

    from app.api.family_balancer_schemas import FamilyBalanceRequest
    from app.tools.family_accessibility_tools import balance_family_accessibility

    req = FamilyBalanceRequest(
        city=city,
        age_groups=age_groups,  # type: ignore[arg-type]
        needs_stroller_or_step_free=needs_stroller_or_step_free,
        planned_activities=planned_activities,
        trip_date=trip_date,
    )
    return json.dumps(balance_family_accessibility(req).model_dump(), ensure_ascii=False)

@mcp.tool()
def export_portable_traveler_dna(
    pace_score: int = 60,
    luxury_score: int = 55,
    culinary_score: int = 70,
    quiet_sleep_priority: int = 75,
    max_daily_walk_km: float = 8.0,
    kosher_level: str = "none",
    shabbat_observant: bool = False,
    preferred_currency: str = "ILS",
    allergies_tags: Optional[list[str]] = None,
) -> str:
    """MCP #35 (Agent #55): Export a zero-PII, HMAC-SHA256 signed JSON-LD Traveler DNA passport."""
    import json
    from app.api.traveler_dna_schemas import TravelerDnaInput
    from app.tools.traveler_dna_tools import (
        export_portable_traveler_dna as _export_dna,
        to_jsonld_passport,
    )

    safe_kosher = kosher_level if kosher_level in ("none", "kosher_style", "strict_glatt") else "none"
    safe_currency = preferred_currency if preferred_currency in ("ILS", "USD", "EUR") else "ILS"
    req = TravelerDnaInput(
        pace_score=pace_score,
        luxury_score=luxury_score,
        culinary_score=culinary_score,
        quiet_sleep_priority=quiet_sleep_priority,
        max_daily_walk_km=max_daily_walk_km,
        kosher_level=safe_kosher,  # type: ignore[arg-type]
        shabbat_observant=shabbat_observant,
        preferred_currency=safe_currency,  # type: ignore[arg-type]
        allergies_tags=allergies_tags or [],
    )
    passport = _export_dna(req)
    return json.dumps(to_jsonld_passport(passport), ensure_ascii=False)

@mcp.tool()
def audit_booking_fine_print(
    raw_text: str,
    booking_type: str = "hotel",
    nights_or_days: int = 3,
    travelers: int = 2,
    currency: str = "EUR",
) -> str:
    """MCP #33 (Agent #53): Audit booking terms for hidden fees (ILS), cancellation cutoffs, and T-48h alerts."""
    from app.api.fine_print_schemas import FinePrintAuditRequest
    from app.tools.fine_print_guardian_tools import (
        audit_booking_fine_print as _audit_fp,
        format_audit_json,
    )

    safe_type = booking_type if booking_type in ("hotel", "car_rental", "activity", "flight") else "hotel"
    safe_cur = currency.upper() if currency.upper() in ("ILS", "USD", "EUR") else "EUR"
    req = FinePrintAuditRequest(
        booking_type=safe_type,  # type: ignore[arg-type]
        raw_text=raw_text,
        nights_or_days=nights_or_days,
        travelers=travelers,
        currency=safe_cur,  # type: ignore[arg-type]
    )
    return format_audit_json(_audit_fp(req, allow_live_ai=False))

@mcp.tool()
def audit_airline_baggage_rules(
    airline: str,
    length_cm: float,
    width_cm: float,
    depth_cm: float,
    weight_kg: float,
    fare_tier: str = "basic_personal",
    flight_date: Optional[str] = None,
) -> str:
    """MCP #34 (Agent #54): Sorted-axis carry-on/checked audit & gate-fine savings in ILS across 15 TLV airlines."""
    import json
    from app.api.baggage_auditor_schemas import BaggageAuditRequest
    from app.tools.baggage_auditor_tools import audit_baggage

    tier = fare_tier if fare_tier in ("basic_personal", "cabin_priority", "checked_20kg") else "basic_personal"
    req = BaggageAuditRequest(
        airline=airline,
        fare_tier=tier,  # type: ignore[arg-type]
        length_cm=length_cm,
        width_cm=width_cm,
        depth_cm=depth_cm,
        weight_kg=weight_kg,
        flight_date=flight_date,
    )
    return json.dumps(audit_baggage(req).model_dump(), ensure_ascii=False)

@mcp.tool()
def split_bleisure_corporate_expenses(
    trip_name: str,
    items: list[dict[str, Any]],
    daily_per_diem_ils: float = 320.0,
    max_hotel_night_ils: float = 900.0,
) -> str:
    """MCP #37 (Agent #57): Enforce corporate per-diem/hotel caps and split work vs. personal bleisure expenses."""
    import json
    from app.api.bleisure_schemas import BleisureExpenseItem, BleisureSplitRequest
    from app.tools.bleisure_expense_tools import evaluate_bleisure_split

    parsed_items = [BleisureExpenseItem.model_validate(item) for item in items]
    req = BleisureSplitRequest(
        trip_name=trip_name,
        daily_per_diem_ils=daily_per_diem_ils,
        max_hotel_night_ils=max_hotel_night_ils,
        items=parsed_items,
    )
    return json.dumps(evaluate_bleisure_split(req).model_dump(), ensure_ascii=False)

@mcp.tool()
def recommend_aircraft_seats(
    aircraft_or_flight: str,
    priority: str = "quiet_sleep",
    direction: str = "westbound_europe_us",
    travel_date: Optional[str] = None,
) -> str:
    """MCP #38 (Agent #58): Recommend best/avoid seat zones, sun side, and Wi-Fi/power for TLV fleet."""
    import json
    from app.api.aircraft_seat_schemas import SeatAdvisorRequest
    from app.tools.aircraft_seat_tools import recommend_aircraft_seats as _recommend_seats

    valid_priorities = ("legroom", "quiet_sleep", "window_view", "couple_two_seater", "fast_exit")
    valid_directions = ("westbound_europe_us", "eastbound_asia", "short_haul")
    req = SeatAdvisorRequest(
        aircraft_or_flight=aircraft_or_flight,
        priority=priority if priority in valid_priorities else "quiet_sleep",
        direction=direction if direction in valid_directions else "westbound_europe_us",
        travel_date=travel_date,
    )
    return json.dumps(_recommend_seats(req).model_dump(), ensure_ascii=False)

if __name__ == "__main__":
    mcp.run()
