---
name: live-disruption-auto-swapper
description: Proactively detects heavy rain (>=70%), extreme heat (>=38C), and transit strikes for active trips, drafting Shabbat- and budget-safe indoor swap proposals gated by mandatory HITL confirmation (Agent #51).
---

# Live Disruption Proactive Auto-Swapper (Agent #51)

- **Backend tool:** `backend/app/tools/disruption_swap_tools.py`
  - Mandatory HITL gate: never mutates a trip without explicit `approve` / `sw_ok:{swap_id}` confirmation by the owning `owner_id` / `chat_id`.
  - Double-tap idempotency: second confirm returns `idempotent_replay=True`, `applied_to_itinerary=False`.
  - Deterministic offline fallback (`fallback_used=True`, 5s `httpx` timeout for Open-Meteo).
- **API routes:** `backend/app/api/disruption_swap_routes.py`
  - `POST /api/v1/disruptions/evaluate-swap` (JSON or SSE `[STAGE: DISRUPTION_SWAP]`)
  - `POST /api/v1/disruptions/confirm-swap/{swap_id}`
  - `GET /api/v1/disruptions/swap/{swap_id}`
  - `POST /api/v1/disruptions/scan-active` (K8s CronJob target)
- **Telegram & K8s:** `/autoswap`, `sw_ok:` / `sw_no:` callbacks, `k8s/08-disruption-swap-cronjob.yaml` (`0 */6 * * *`).
- **MCP tool:** `evaluate_live_disruption_swap` in `backend/app/mcp/travel_mcp_server.py`.
