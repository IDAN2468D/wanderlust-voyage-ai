# Design: Multi-City Open-Jaw & Rail-vs-Flight Route Optimizer (Agent #47)

## Architecture & Modularity (`<= 200 LOC` per File)
1. `backend/app/api/multi_city_schemas.py` (`<= 120 LOC`): Strict Pydantic v2 input/output models.
2. `backend/app/tools/rail_corridor_data.py` (`<= 180 LOC`): Curated European & East Asian high-speed rail corridors (Italy, France, Spain, UK, Benelux, Germany, Japan Shinkansen) with realistic duration, base fare, CO2, and operator metadata.
3. `backend/app/tools/multi_city_route_tools.py` (`<= 200 LOC`): Pure sequencing (2-opt Haversine), Open-Jaw vs. Round-Trip estimator, door-to-door Rail-vs-Flight scorer, and nights allocator.
4. `backend/app/api/multi_city_routes.py` (`<= 150 LOC`): FastAPI router mounted at `/api/v1/routes/multi-city` with SSE hook and exception-safe fallback.
5. `backend/app/bot/handlers/multi_city_handler.py` (`<= 140 LOC`): Thin Telegram `/multicity` handler formatting RTL leg cards.
6. `frontend/components/track-h/MultiCityRouteCard.tsx` (`<= 195 LOC`): Editorial Luxury UI V6 card (Light `#FAF8F5` / Dark `#0B0F17`, `tabular-nums`, Hebrew RTL + English LTR, rail/flight toggle pills).

## Deployment & Resilience
- **Render Backend:** Zero new heavy dependencies; pure Python + `httpx` with 5s timeout and instant deterministic corridor fallback.
- **Vercel Frontend:** Strictly typed TypeScript + Zod validation via Next.js proxy route; zero client-only hydration mismatches during SSR.
- **K8s / Telegram:** Thin command registration in `telegram_service.py` without bloating core files.
