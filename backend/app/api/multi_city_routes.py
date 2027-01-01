"""FastAPI router for Agent #47 — Multi-City Open-Jaw & Rail-vs-Flight Optimizer."""

from fastapi import APIRouter

from app.api.multi_city_schemas import MultiCityOptimizationResponse, MultiCityRequest
from app.tools.multi_city_route_tools import optimize_multi_city_open_jaw_route
from app.tools.rail_corridor_data import (
    CITY_HUBS,
    FLIGHT_BUFFER_MINUTES,
    RAIL_BUFFER_MINUTES,
    RAIL_CORRIDORS,
)

router = APIRouter(prefix="/v1/routes/multi-city", tags=["Multi-City Open-Jaw Optimizer"])


@router.post("/optimize", response_model=MultiCityOptimizationResponse, status_code=200)
async def optimize_multi_city_endpoint(payload: MultiCityRequest) -> MultiCityOptimizationResponse:
    """Optimize city order (2-opt), open-jaw savings, and door-to-door rail vs flight legs."""
    return optimize_multi_city_open_jaw_route(payload)


@router.get("/corridors", status_code=200)
async def list_rail_corridors_endpoint() -> dict:
    """Return supported city hubs, corridor count, and door-to-door buffer constants."""
    return {
        "hubs_count": len(CITY_HUBS) - 1,
        "corridors_count": len(RAIL_CORRIDORS),
        "flight_buffer_minutes": FLIGHT_BUFFER_MINUTES,
        "rail_buffer_minutes": RAIL_BUFFER_MINUTES,
        "supported_cities": sorted(k for k in CITY_HUBS if k != "TLV"),
    }
