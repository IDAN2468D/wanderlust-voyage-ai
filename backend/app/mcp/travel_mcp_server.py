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


if __name__ == "__main__":
    mcp.run()
