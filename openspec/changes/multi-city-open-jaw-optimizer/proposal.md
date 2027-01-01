# Proposal: Multi-City Open-Jaw & Rail-vs-Flight Route Optimizer (Agent #47)

## Why
Wanderlust Voyage AI currently optimizes point-to-point trips (`TLV <-> single destination`), which forces multi-city travelers (e.g., `TLV -> Rome -> Florence -> Venice -> TLV` or `TLV -> Tokyo -> Kyoto -> Osaka -> TLV`) to manually compare round-trip + backtracking costs against **Open-Jaw flights + High-Speed Rail** (Trenitalia, Eurail, Eurostar, Shinkansen, AVE). Travelers frequently overpay in both `₪` and wasted airport-transfer hours when choosing cheap internal low-cost flights with hidden baggage fees over city-center-to-city-center high-speed trains. Agent #47 (`multi_city_route_agent`) automates multi-city routing with true door-to-door time, baggage-inclusive cost math, and optimal city sequencing.

## What Changes
- Implement Agent #47 (`backend/app/tools/multi_city_route_tools.py`, `<= 200 LOC`) + curated rail/hub dataset (`backend/app/tools/rail_corridor_data.py`, `<= 180 LOC`) computing:
  - **Optimal City Ordering**: Haversine + corridor-aware TSP/2-opt sequencing minimizing backtracking and total transit hours.
  - **Open-Jaw vs. Round-Trip Flight Math**: Compares `TLV -> City A ... City N -> TLV` open-jaw pricing against round-trip + return leg, including realistic checked-baggage fees (`ILS ₪ / USD $ / EUR €`).
  - **Rail vs. Internal Flight Door-to-Door Matrix**: Adds airport security/transfer buffers (`+150 min` for internal flights vs. `+25 min` for city-center rail) and compares total cost, travel duration, luggage flexibility, and CO2 footprint.
- Expose `POST /api/v1/routes/multi-city/optimize` and SSE streaming stage `[STAGE: MULTI_CITY_ROUTE]` in `backend/app/api/multi_city_routes.py` (`<= 180 LOC`) with strict Pydantic v2 contracts and deterministic offline fallback.
- Register Agent #47 in `orchestrator.py`, `.agents/agents.json`, `backend/app/mcp_server.py` (`optimize_multi_city_open_jaw_route`, MCP Tool #27), and Telegram `/multicity <cities>` command.
- Build `frontend/components/track-h/MultiCityRouteCard.tsx` (`<= 195 LOC`) in Editorial Luxury UI V6 (Light/Dark, full Hebrew RTL, `DD/MM/YYYY` dates, `₪/$/€` tabular-nums) with interactive Rail-vs-Flight leg toggles and savings badge.

### Scope Boundaries
- **In Scope:** 2–5 city multi-destination loops originating from `TLV` (or custom origin), Open-Jaw vs. Round-Trip comparison, high-speed rail vs. internal flight door-to-door comparison, baggage-inclusive `ILS/USD/EUR` math, SSE telemetry, MCP Tool #27, Telegram `/multicity`, and deterministic offline corridor fallback.
- **Out of Scope:** Direct live rail ticket checkout/seat reservation (delegates to external booking links or existing ACP gateway), or overland bus/ferry ticketing for > 5 cities.

## Capabilities

### New Capabilities
- `multi-city-open-jaw-optimizer`: Multi-city loop sequencing, Open-Jaw flight comparison, and door-to-door Rail-vs-Flight optimization.

### Modified Capabilities
- `travel-orchestrator`: Add Agent #47 (`multi_city_route_agent`) emitting `[STAGE: MULTI_CITY_ROUTE]` SSE events.
- `travel-mcp-server`: Register `optimize_multi_city_open_jaw_route` (MCP Tool #27).
- `telegram-swarm-bot`: Add `/multicity` command with concise RTL leg-by-leg breakdown.

## Impact
- **Backend:** New `multi_city_schemas.py`, `rail_corridor_data.py`, `multi_city_route_tools.py`, and `multi_city_routes.py` (all `<= 200 LOC`).
- **Frontend:** Zod schema `multiCitySchemas.ts`, Next.js proxy `/api/routes/multi-city/optimize`, and `MultiCityRouteCard.tsx` (`<= 195 LOC`, Editorial V6 Light/Dark + Hebrew RTL).
- **Localization & Deployment:** Israeli `DD/MM/YYYY` leg dates, tri-currency `₪/$/€`, zero-network fallback for Render & CI, zero SSR hydration mismatch on Vercel.
