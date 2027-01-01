# Tasks: Live Rain, Crowd & Strike Proactive Auto-Swapper (Agent #51)

## Phase 1: Backend Schemas & Disruption Evaluator
- [x] 1.1 Create `backend/app/api/disruption_swap_schemas.py` (`<= 100 LOC`).
- [x] 1.2 Create `backend/app/tools/disruption_swap_tools.py` (`<= 200 LOC`) implementing rain/heat/strike detection, indoor replacement ranking, and idempotent HITL state store.

## Phase 2: FastAPI, MCP, Telegram & K8s CronJob
- [x] 2.1 Create `backend/app/api/disruption_swap_routes.py` (`<= 160 LOC`) and mount in `main.py`.
- [x] 2.2 Register Agent #51 (`[STAGE: DISRUPTION_SWAP]`) in `.agents/agents.json` and MCP Tool #31 (`evaluate_live_disruption_swap`) in `mcp_server.py`.
- [x] 2.3 Create `backend/app/bot/handlers/disruption_swap_handler.py` (`<= 150 LOC`) and wire `/autoswap` + `sw_ok:`/`sw_no:` callbacks in `telegram_service.py`.
- [x] 2.4 Create `k8s/08-disruption-swap-cronjob.yaml` for 6-hour active-trip scanning.

## Phase 3: Editorial Luxury UI V6 Frontend
- [x] 3.1 Create `frontend/lib/schemas/disruptionSwapSchemas.ts` and Next.js proxy routes under `frontend/app/api/disruptions/`.
- [x] 3.2 Create `frontend/components/track-h/DisruptionSwapBanner.tsx` (`<= 185 LOC`) in Editorial V6 RTL.

## Phase 4: Verification & Git Hygiene
- [x] 4.1 Add offline `pytest` suite `backend/tests/test_disruption_auto_swapper.py` (>= 8 tests covering rain/strike triggers, HITL ownership & double-tap idempotency, fallback, MCP, and Telegram).
- [x] 4.2 Run `pytest`, `npx tsc --noEmit`, verify `<= 200 LOC`, and open PR `feat/live-disruption-auto-swapper`.
