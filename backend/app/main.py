import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.db.database import init_db, get_active_db_backend
from app.api.auth import router as auth_router
from app.api.routes import router as trip_router, core_router as trip_compat_router
from app.api.track_h_routes import track_h_core_router, track_h_v1_router
from app.api.telegram_routes import router as telegram_router
from app.api.telegram_webapp_routes import telegram_webapp_router
from app.api.visa_routes import router as visa_router
from app.api.reel_routes import router as reel_router
from app.api.group_room_routes import router as group_room_router
from app.api.reservation_import_routes import router as reservation_import_router
from app.api.a2a_routes import (
    router as a2a_router,
    well_known_router as a2a_well_known_router,
)
from app.api.vision_scan_routes import router as vision_scan_router
from app.api.swarm_v2_routes import router as swarm_v2_router
from app.api.blender_tour_routes import router as blender_tour_router
from app.api.hotel_twin_routes import router as hotel_twin_router
from app.api.disruption_swap_routes import router as disruption_swap_router
from app.api.circadian_routes import router as circadian_router
from app.api.multi_city_routes import router as multi_city_router
from app.api.vat_tracker_routes import router as vat_tracker_router
from app.api.street_lens_routes import router as street_lens_router
from app.api.voice_routes import router as voice_router
from app.api.offline_vault_routes import router as offline_vault_router
from app.api.layover_routes import router as layover_router
from app.api.trip_studio_routes import router as trip_studio_router
from app.api.family_balancer_routes import router as family_balancer_router
from app.api.traveler_dna_routes import router as traveler_dna_router
from app.api.fine_print_routes import router as fine_print_router
from app.api.baggage_auditor_routes import router as baggage_auditor_router
from app.api.bleisure_routes import router as bleisure_router
from app.api.aircraft_seat_routes import router as aircraft_seat_router
from app.tools.acp_gateway_tools import get_acp_manifest

# Configure structured logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
# Prevent httpx/httpcore INFO request-URL logs from leaking GPS query params (Agent #42) or secrets.
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logger = logging.getLogger("travel_app")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle initialization and cleanup."""
    logger.info(f"Starting {settings.PROJECT_NAME} v{settings.VERSION}...")
    logger.info(f"Target Gemini Model: {settings.GEMINI_MODEL}")
    init_db()
    logger.info(f"Active database backend: {get_active_db_backend()}")
    # Point Telegram at this deployment (no-op without token/public URL).
    from app.bot.webhook_setup import ensure_telegram_webhook

    await ensure_telegram_webhook()
    yield
    logger.info("Shutting down AI Multi-Agent Travel Planner...")


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Full-stack AI Multi-Agent Travel Planner powered by FastAPI, Agno, Google Gemini, and PostgreSQL.",
    lifespan=lifespan,
)

# Configure Cross-Origin Resource Sharing (CORS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins if settings.cors_origins != ["*"] else ["*"],
    allow_origin_regex=r"^https?:\/\/.*$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Catch-all global exception handler."""
    logger.error(f"Unhandled error processing {request.method} {request.url.path}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An internal server error occurred. Please check server logs."},
    )


@app.get("/health", tags=["System"])
async def health_check():
    """Health check endpoint to verify backend operational readiness."""
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "gemini_model": settings.GEMINI_MODEL,
        "environment": settings.APP_ENV,
        "database_backend": get_active_db_backend(),
    }


@app.get("/.well-known/agent-commerce.json", tags=["ACP/UCP"])
async def well_known_agent_commerce():
    """Standard ACP/UCP external AI shopping agent capability manifest."""
    return get_acp_manifest()


# Register API subrouters (/api/v1/* and unversioned /api/* compatibility)
app.include_router(auth_router, prefix="/api")
app.include_router(trip_router, prefix="/api")
app.include_router(trip_compat_router, prefix="/api")
app.include_router(track_h_v1_router, prefix="/api")
app.include_router(track_h_core_router, prefix="/api")
app.include_router(telegram_router, prefix="/api")
app.include_router(telegram_webapp_router, prefix="/api")
app.include_router(visa_router, prefix="/api")
app.include_router(reel_router, prefix="/api")
app.include_router(group_room_router, prefix="/api")
app.include_router(reservation_import_router, prefix="/api")
app.include_router(a2a_well_known_router)
app.include_router(a2a_router, prefix="/api")
app.include_router(vision_scan_router, prefix="/api")
app.include_router(swarm_v2_router, prefix="/api")
app.include_router(blender_tour_router, prefix="/api")
app.include_router(hotel_twin_router, prefix="/api")
app.include_router(disruption_swap_router, prefix="/api")
app.include_router(circadian_router, prefix="/api")
app.include_router(multi_city_router, prefix="/api")
app.include_router(vat_tracker_router, prefix="/api")
app.include_router(street_lens_router, prefix="/api")
app.include_router(voice_router, prefix="/api")
app.include_router(offline_vault_router, prefix="/api")
app.include_router(layover_router, prefix="/api")
app.include_router(trip_studio_router, prefix="/api")
app.include_router(family_balancer_router, prefix="/api")
app.include_router(traveler_dna_router, prefix="/api")
app.include_router(fine_print_router, prefix="/api")
app.include_router(baggage_auditor_router, prefix="/api")
app.include_router(bleisure_router, prefix="/api")
app.include_router(aircraft_seat_router, prefix="/api")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=settings.PORT,
        reload=True,
    )
