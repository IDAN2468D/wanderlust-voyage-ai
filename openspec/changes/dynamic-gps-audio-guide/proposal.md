# Proposal: Dynamic Global GPS Audio Tour Guide (`/guide` V2)

## 1. Problem Statement
Agent #42 (`Live GPS Audio Tour Guide`, `/guide`) currently matches incoming Telegram locations solely against a static in-memory catalog of 23 curated global landmarks (`_POI_CATALOG` in `backend/app/tools/swarm_v2/gps_guide_tool.py`) within a strict `250m` radius.
When a traveler shares their location anywhere outside those 23 pins—such as Rishon LeZion, secondary European cities, neighborhood streets, parks, or smaller historic sites—the bot returns:
> `לא נמצאה נקודת עניין בטווח 250 מטר. המיקום אינו נשמר במערכת.`

This severely limits real-world usability for live walking tours and local testing.

## 2. Proposed Solution
Upgrade Agent #42 to a **3-tier zero-persistence discovery pipeline** that works anywhere on Earth while preserving 100% of existing privacy, latency, and backwards-compatibility guarantees:
1. **Tier 1 — Curated Instant Match (`<= 250m`, `0ms`):** Unchanged Haversine match against `_POI_CATALOG` for flagship landmarks with hand-crafted Hebrew scripts and local tips.
2. **Tier 2 — Dynamic Wikipedia GeoSearch (`<= 1,000m`):** On curated miss, query MediaWiki GeoSearch + Page Summary API (`he.wikipedia.org` first, `en.wikipedia.org` fallback) with strict `3.0s` timeout and `User-Agent` header to discover the nearest real-world notable landmark/place and its factual extract.
3. **Tier 3 — OpenStreetMap Nominatim Reverse Geocode (`<= 1,000m` fallback):** If Wikipedia returns no nearby article (e.g., residential neighborhoods, local parks, beaches, commercial centers), fall back to Nominatim reverse geocoding (`zoom=16`, `accept-language=he,en`) to identify the local neighborhood, landmark, or street context.
4. **Hebrew Audio Script Synthesis:** Generate a concise Hebrew tour script (`<= 80` words) and 1 local tip via Gemini (when `GEMINI_API_KEY` is configured, strict `4.0s` timeout) with a **deterministic zero-LLM fallback** built directly from the Wikipedia extract or Nominatim context, then synthesize Telegram OGG/Opus voice (`<= 1 MB`) via existing `voice_tts_engine.py`.

## 3. Non-Negotiable Invariants & Constraints
- **Zero GPS Persistence / Zero GPS Logging:** Raw `lat`/`lon` MUST NEVER be written to PostgreSQL, Elasticsearch, files, or any log level (including `DEBUG`/`ERROR`/exception tracebacks). `gps_guide_tool.py` and the new `gps_dynamic_lookup.py` MUST NEVER import SQLAlchemy or `swarm_v2_store`.
- **Module Size Cap (`<= 200 LOC`):** Dynamic lookup & narration live in a dedicated sibling module `backend/app/tools/swarm_v2/gps_dynamic_lookup.py` (`<= 200` lines), keeping `gps_guide_tool.py` (`<= 200` lines) clean and modular.
- **Zero Paid API Dependencies:** Wikipedia GeoSearch and Nominatim require no API keys and zero billing; Gemini narration is optional with a guaranteed deterministic fallback.
- **Backwards Compatibility:** All existing unit tests in `tests/test_telegram_super_swarm_v2.py` (including `(0.0, 0.0)` Null Island miss and 30-min cooldown) continue to pass unchanged.

## 4. Scope
- **In Scope:**
  - `backend/app/tools/swarm_v2/gps_dynamic_lookup.py` (new module, `<= 200 LOC`).
  - `backend/app/tools/swarm_v2/gps_guide_tool.py` (Tier 2/3 integration + dynamic `poi_id` cooldown).
  - `backend/app/tools/swarm_v2/schemas.py` (`GuidePoiMatch.distance_m <= 1000.0`, `source` field).
  - `backend/app/services/swarm_v2/swarm_v2_service.py` (async bridge calling dynamic fallback cleanly without blocking the event loop).
  - `backend/app/api/swarm_v2_routes.py` & `backend/app/mcp/travel_mcp_server.py` (pass through `allow_dynamic=True`).
  - Unit & contract tests in `backend/tests/test_dynamic_gps_guide.py` (fully mocked HTTP/LLM — zero live network calls in CI).
- **Out of Scope:**
  - Database migrations (none needed — zero GPS persistence).
  - Frontend UI changes (Telegram Bot + REST API + MCP tool only).
  - Paid Places APIs (Google Places / Foursquare).
