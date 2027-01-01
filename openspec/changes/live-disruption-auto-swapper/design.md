# Design: Live Rain, Crowd & Strike Proactive Auto-Swapper (Agent #51)

## Architecture & Modularity (`<= 200 LOC` per File)
1. `backend/app/api/disruption_swap_schemas.py` (`<= 100 LOC`): Pydantic v2 request/proposal/confirmation schemas.
2. `backend/app/tools/disruption_swap_tools.py` (`<= 200 LOC`): Evaluates rain/heat/strike triggers using `weather_tools` + `sentinel_tools`, selects budget- & Shabbat-safe indoor alternatives, and manages idempotent HITL state transitions.
3. `backend/app/api/disruption_swap_routes.py` (`<= 160 LOC`): FastAPI router for `/api/v1/disruptions/evaluate-swap` and `/confirm-swap/{swap_id}`.
4. `backend/app/bot/handlers/disruption_swap_handler.py` (`<= 150 LOC`): Telegram `/autoswap` command and `sw_ok:` / `sw_no:` HITL inline buttons with `chat_id` ownership verification.
5. `k8s/08-disruption-swap-cronjob.yaml`: Kubernetes CronJob (`0 */6 * * *`) calling the internal disruption scanner endpoint for active trips.
6. `frontend/components/track-h/DisruptionSwapBanner.tsx` (`<= 185 LOC`): Editorial V6 RTL alert banner with side-by-side activity diff and 1-click approve/dismiss.

## Deployment & Resilience
- **Render & K8s:** Uses existing SQLite/PostgreSQL persistence; CronJob fails gracefully if no active trips exist.
- **Vercel:** Strictly typed client action banner with optimistic loading state and zero SSR mismatch.
