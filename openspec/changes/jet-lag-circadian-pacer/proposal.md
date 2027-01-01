# Proposal: Jet-Lag, Circadian & Chronotype Trip Pacing Engine (Agent #50)

## Why
Long-haul flights from Ben Gurion (`TLV`) to East Asia (Tokyo `+6/+7h`, Bangkok `+4/+5h`) or North America (New York `-7h`, Los Angeles `-10h`) ruin the first 2–3 days of a vacation when itineraries pack dense museums or late dinners right into a traveler's biological crash window. Currently, no agent adjusts itinerary pacing or pre-flight sleep/light habits for timezone shifts. Agent #50 (`circadian_pacer_agent`) computes a personalized pre-flight and arrival circadian schedule (light exposure, caffeine cutoff, sleep/nap anchors) and automatically reshapes Days 1–2 of the itinerary for peak energy, synced to `.ics` Calendar and Telegram nudges.

## What Changes
- Implement Agent #50 (`backend/app/tools/circadian_pacer_tools.py`, `<= 200 LOC`) computing eastward vs. westward timezone delta (`UTC` offset math), pre-flight shift blocks (`T-3d` to `T-0`), arrival daylight-seeking / light-avoidance windows, caffeine cutoff times, and Day 1–2 itinerary pacing rules (outdoor walking in bright light, low-cognitive-load afternoon, early local dinner).
- Expose `POST /api/v1/wellness/jet-lag-plan` and `POST /api/v1/wellness/jet-lag-plan/ics` in `backend/app/api/circadian_routes.py` (`<= 160 LOC`) with SSE stage `[STAGE: CIRCADIAN_PACER]`.
- Register Agent #50 in `orchestrator.py` (automatically triggered when `|tz_delta| >= 4` hours), `.agents/agents.json`, `backend/app/mcp_server.py` (`build_jet_lag_circadian_plan`, MCP Tool #30), and Telegram `/jetlag <destination> <date>`.
- Build `frontend/components/track-h/CircadianPacerTimeline.tsx` (`<= 195 LOC`) in Editorial Luxury UI V6 (Light/Dark, Hebrew RTL, `DD/MM/YYYY`, color-coded Sun/Coffee/Sleep timeline bands + 1-click `.ics` export).

### Scope Boundaries
- **In Scope:** Timezone shift calculation (`TLV` or custom origin to any destination), chronotype input (`early_bird`, `balanced`, `night_owl`), pre-flight & arrival light/caffeine/sleep windows, Day 1–2 itinerary pacing recommendations, RFC 5545 `.ics` calendar export, Telegram `/jetlag`, MCP Tool #30, and explicit general-wellness (non-medical) disclaimer.
- **Out of Scope:** Prescribing medications or clinical melatonin dosages (includes general behavioral light/sleep hygiene only with disclaimer), or wearable smartwatch Bluetooth sync.

## Capabilities

### New Capabilities
- `jet-lag-circadian-pacer`: Timezone-aware circadian schedule builder and Day 1–2 itinerary energy pacer with `.ics` export.

### Modified Capabilities
- `travel-orchestrator`: Trigger Agent #50 (`[STAGE: CIRCADIAN_PACER]`) automatically on long-haul itineraries (`|tz_delta| >= 4h`).
- `travel-mcp-server`: Register `build_jet_lag_circadian_plan` (MCP Tool #30).

## Impact
- **Backend:** New `circadian_schemas.py`, `circadian_pacer_tools.py`, `circadian_routes.py` (all `<= 200 LOC`).
- **Frontend:** `circadianSchemas.ts`, Next.js proxy route, and `CircadianPacerTimeline.tsx` (`<= 195 LOC`, Editorial V6 RTL).
- **Resilience:** 100% pure deterministic timezone math (Python `zoneinfo`), zero external API dependencies, instant offline execution on Render and CI.
