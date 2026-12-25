# Proposal: Reel-to-Itinerary & Walking Route Optimizer

## Why
Travelers increasingly discover restaurants, viewpoints, and hidden gems via TikTok, Instagram Reels, and YouTube Shorts, yet turning saved short-form videos into a walkable, non-zigzagging daily itinerary remains manual. Adding a Reel-to-Itinerary pipeline extends Wanderlust Voyage AI's multimodal vision stack (Agent #28) and Telegram Swarm Bot into a viral, zero-friction discovery-to-plan loop.

## What Changes
- Add a backend media-extraction and route-optimization module (`backend/app/tools/reel_itinerary_tools.py`, `<= 200 LOC`) that accepts a public TikTok, Instagram Reel, or YouTube Short URL (or uploaded video clip / keyframes) and extracts named places, city grouping, and coordinates via `google-genai` + OSM Nominatim with deterministic offline fallback mocks.
- Add a nearest-neighbor / 2-opt walking-route optimizer and KML exporter (`backend/app/tools/route_optimizer_tools.py`, `<= 200 LOC`) that sequences stops to eliminate zigzagging and generates Google My Maps `.kml` downloads.
- Expose FastAPI endpoints (`POST /api/v1/reel-to-itinerary/extract`, `POST /api/v1/reel-to-itinerary/export-kml`) with SSE streaming (`[STAGE: REEL_EXTRACT]`, `[STAGE: ROUTE_OPTIMIZE]`).
- Wire automatic TikTok/Instagram/YouTube URL detection into `backend/app/bot/media_handler.py` so users can forward a Reel link directly to the Telegram bot and receive a mapped route + `.kml`/`.ics` pack.
- Add a modular Liquid Glass 4.0 Pro frontend modal (`frontend/components/track-h/ReelToItineraryModal.tsx`, `<= 200 LOC`) and Zod schema (`frontend/lib/validators/reelItinerarySchemas.ts`) with full Hebrew RTL, `DD/MM/YYYY`, and `USD/EUR/ILS` support.

### Scope Boundaries
- **In Scope:** Public short-form video URLs (TikTok, Instagram Reels, YouTube Shorts), keyframe/caption/audio place extraction, city deduplication, single-day walking route ordering, KML export, SSE progress events, Telegram forwarding, and fallback mock mode for Render deployments.
- **Out of Scope:** Private/authenticated social account scraping, bulk Chrome extension imports, or live video transcoding pipelines requiring GPU workers.

## Capabilities

### New Capabilities
- `reel-to-itinerary`: Extract travel POIs from short-form social videos, deduplicate by city, optimize a timed walking route, and export as KML or inject into a Wanderlust trip.

### Modified Capabilities
- `telegram-media-handler`: Detect forwarded TikTok, Instagram Reel, and YouTube Short URLs in Telegram messages and route them to the Reel-to-Itinerary pipeline.

## Impact
- **Backend:** New tools (`reel_itinerary_tools.py`, `route_optimizer_tools.py`), new FastAPI router/endpoints, Pydantic schemas in `backend/app/api/schemas.py`, and MCP tool registration in `backend/app/mcp/travel_mcp_server.py`.
- **Telegram Bot:** URL dispatch hook in `backend/app/bot/media_handler.py`.
- **Frontend:** New Zod schemas, Next.js API proxy route, and `ReelToItineraryModal.tsx` wired into `/discover` and `TripResultView.tsx`.
- **Localization & Currencies:** Full Hebrew RTL labels, `DD/MM/YYYY` day headers, and estimated stop budgets in `USD ($)`, `EUR (€)`, or `ILS (₪)`.
