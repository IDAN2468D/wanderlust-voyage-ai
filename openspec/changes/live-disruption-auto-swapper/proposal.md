# Proposal: Live Rain, Crowd & Strike Proactive Auto-Swapper (Agent #51)

## Why
Wanderlust Voyage AI already has `weather_tools.py` (Agent #5), `sentinel_tools.py` (Agent #13 — strike & ground advisories), and `replan_tools.py` (Agent #17 — stateful day/slot replanning), plus a Kubernetes CronJob infrastructure (`k8s/`). Today, those tools only run **reactively** when the user manually asks to replan. During an active trip, heavy rain, extreme heatwaves, or a sudden metro strike can ruin the next morning's outdoor itinerary before the traveler even checks the news. Agent #51 (`disruption_auto_swapper_agent`) proactively monitors active trips on a schedule, drafts an indoor/route-safe replacement block (preserving budget & Shabbat constraints), and sends a **1-tap HITL Swap Card** via Telegram and Web SSE so the user approves the swap in seconds.

## What Changes
- Implement Agent #51 (`backend/app/tools/disruption_swap_tools.py`, `<= 200 LOC`) evaluating tomorrow's outdoor slots against live Open-Meteo precipitation/heat thresholds (`>= 70%` rain or `>= 38°C`) and Ground Sentinel transit-strike advisories, generating a ranked indoor/nearby replacement swap proposal with cost delta in `₪`.
- Add lightweight persistence (`PendingSwapModel` in SQLAlchemy/SQLite/PG) with strict `chat_id` / `user_id` ownership and idempotency guards (reusing HITL approval invariants).
- Expose `POST /api/v1/disruptions/evaluate-swap` and `POST /api/v1/disruptions/confirm-swap/{swap_id}` in `backend/app/api/disruption_swap_routes.py` (`<= 175 LOC`) with SSE stage `[STAGE: DISRUPTION_SWAP]`.
- Add a K8s CronJob manifest (`k8s/08-disruption-swap-cronjob.yaml`) scanning active trips every 6 hours and dispatching Telegram HITL Swap Cards (`✅ החלף בלו"ז` / `❌ השאר מקורי`, callbacks `sw_ok:` / `sw_no:`) plus manual `/autoswap` check command.
- Register Agent #51 in `.agents/agents.json` and `backend/app/mcp_server.py` (`evaluate_live_disruption_swap`, MCP Tool #31).
- Build `frontend/components/track-h/DisruptionSwapBanner.tsx` (`<= 185 LOC`) in Editorial Luxury UI V6 (Light/Dark, Hebrew RTL, side-by-side "מקורי מול חלופה מקורה" diff + 1-click approve/dismiss).

### Scope Boundaries
- **In Scope:** Automated weather (rain/heat) and strike disruption scanning for active trips, indoor/nearby slot swap generation, strict HITL confirmation (never mutates a user's itinerary without explicit approval), Telegram HITL card + `/autoswap`, K8s CronJob manifest, MCP Tool #31, and deterministic offline fallback.
- **Out of Scope:** Autonomous paid ticket cancellation/rebooking without HITL, or real-time push notifications to native iOS/Android apps outside Telegram & Web.

## Capabilities

### New Capabilities
- `live-disruption-auto-swapper`: Proactive weather/strike disruption detector with indoor slot swap proposals and 1-tap HITL confirmation.

### Modified Capabilities
- `telegram-swarm-bot`: Add `/autoswap` command and `sw_ok:` / `sw_no:` HITL callbacks.
- `travel-mcp-server`: Register `evaluate_live_disruption_swap` (MCP Tool #31).

## Impact
- **Backend & K8s:** New `disruption_swap_schemas.py`, `disruption_swap_tools.py`, `disruption_swap_routes.py`, `disruption_swap_handler.py` (all `<= 200 LOC`), plus `k8s/08-disruption-swap-cronjob.yaml`.
- **Frontend:** `disruptionSwapSchemas.ts`, Next.js proxy routes, and `DisruptionSwapBanner.tsx` (`<= 185 LOC`, Editorial V6 RTL).
- **Safety & Privacy:** Strict HITL enforcement — zero silent itinerary mutations; idempotent double-tap protection on Telegram & Web.
