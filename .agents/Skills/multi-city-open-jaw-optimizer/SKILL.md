---
name: multi-city-open-jaw-optimizer
description: 'Computes 2-opt multi-city ordering, Open-Jaw vs. Round-Trip flight savings, and door-to-door High-Speed Rail (+25m) vs. Internal Flight (+150m) scoring with baggage fees and Telegram /multicity (spec codename: Agent #47; 38th registered agent, 24th MCP tool on branch).'
license: MIT
---

# Multi-City Open-Jaw & Rail-vs-Flight Optimizer (spec codename: Agent #47)

> Registry totals on branch: **38** agents in `.agents/agents.json` (+1 over 37 on `origin/main`) and **24** `@mcp.tool()` tools in `backend/app/mcp/travel_mcp_server.py` (+1 over 23 on `origin/main`).

## Protocol Flow
1. Trigger `POST /api/v1/routes/multi-city/optimize`, MCP tool `optimize_multi_city_open_jaw_route`, or Telegram `/multicity <city1, city2, ...>`.
2. Sequence 2–5 cities via nearest-neighbor + **2-opt** Haversine optimization anchored near `origin_iata` (default `TLV`).
3. Compare **Open-Jaw** (`TLV -> City A ... City N -> TLV`) vs. **Round-Trip + backtrack** including checked baggage fees.
4. Score every inter-city segment comparing **High-Speed Rail** (`+25m` station buffer, `₪0` bag fee) vs. **Internal Flight** (`+150m` airport buffer, checked bag fee).
5. Fall back deterministically to `rail_corridor_data.py` + Haversine heuristics (`fallback_used=True`, 5s `httpx` timeout on opt-in FX). Zero PII stored.

## Key Modules
- `backend/app/api/multi_city_schemas.py` — Pydantic v2 contracts (`DD/MM/YYYY`).
- `backend/app/tools/rail_corridor_data.py` — European & Japanese rail corridors + hubs.
- `backend/app/tools/multi_city_route_tools.py` — 2-opt sequencer, Open-Jaw math, Rail-vs-Flight scorer.
- `backend/app/api/multi_city_routes.py` — FastAPI `/api/v1/routes/multi-city` router.
- `backend/app/bot/handlers/multi_city_handler.py` — Telegram `/multicity` handler (HTML-escaped RTL).
- `frontend/lib/schemas/multiCitySchemas.ts` & `frontend/app/api/routes/multi-city/optimize/route.ts` — Zod v4 + Next.js proxy.
- `frontend/components/track-h/MultiCityRouteCard.tsx` — Editorial Luxury V6 RTL/LTR card.
