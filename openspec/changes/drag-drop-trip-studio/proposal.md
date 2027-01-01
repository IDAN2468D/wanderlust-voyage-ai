# Proposal: Interactive Drag-and-Drop Trip Studio with Live Recalc (Agent #59)

## Why
Most AI travel planners generate a static day-by-day list that breaks the moment a user wants to move a museum from Day 2 morning to Day 4 afternoon. As leading 2026–2027 planners demonstrate, turning a static itinerary into a **live drag-and-drop workspace** where every move automatically recalculates transit minutes, daily budget in `₪`, and Shabbat/Halacha cutoffs transforms Wanderlust Voyage AI from a one-time generator into an active trip studio. Agent #59 (`trip_studio_recalc_agent`) powers fast deterministic recalculation + Trip Critic conflict checks whenever activities are reordered across days or slots.

## What Changes
- Implement Agent #59 (`backend/app/tools/trip_studio_recalc_tools.py`, `<= 200 LOC`) recalculating a mutated day-by-day itinerary in `< 50ms`:
  - Recomputes daily and total trip cost (`₪ / $ / €`), daily estimated walking/transit minutes (Haversine between consecutive stops when coordinates exist), and pacing overload warnings (`> 4` major stops/day).
  - Runs live **Shabbat & Conflict Gate**: warns immediately if a motorized/paid activity is dragged onto Friday after `14:00` or Saturday daytime when `shabbat_observant=True`.
- Expose `POST /api/v1/trips/studio/recalculate` in `backend/app/api/trip_studio_routes.py` (`<= 145 LOC`) with SSE stage `[STAGE: TRIP_STUDIO_RECALC]`.
- Register Agent #59 in `.agents/agents.json` and `backend/app/mcp/travel_mcp_server.py` (`recalculate_drag_drop_itinerary`, MCP Tool #39).
- Build `frontend/components/track-h/TripStudioBoard.tsx` (`<= 195 LOC`) + `frontend/hooks/useTripStudioDnd.ts` (`<= 140 LOC`) in Editorial Luxury UI V6 (Light/Dark, Hebrew RTL, native HTML5 Drag-and-Drop + keyboard/button Up/Down/Move-Day accessibility for mobile touch, instant optimistic UI + debounced backend recalculation, Undo last move).

### Scope Boundaries
- **In Scope:** Cross-day & within-day activity drag-and-drop + mobile tap-to-move controls, Undo stack, live backend recalculation of budget (`₪`), transit minutes, pacing overload, and Shabbat cutoff conflicts, MCP Tool #39, and 100% deterministic offline execution.
- **Out of Scope:** Real-time multi-user CRDT concurrent cursor editing (single-editor optimistic studio; group sharing remains in `/room/[token]`), or heavy third-party DnD libraries that bloat the bundle.

## Capabilities
### New Capabilities
- `drag-drop-trip-studio`: Interactive drag-and-drop itinerary studio with instant budget, transit, and Shabbat conflict recalculation.
### Modified Capabilities
- `travel-mcp-server`: Register `recalculate_drag_drop_itinerary` (MCP Tool #39).

## Impact
- **Backend:** New `trip_studio_schemas.py`, `trip_studio_recalc_tools.py`, `trip_studio_routes.py` (all `<= 200 LOC`).
- **Frontend:** `tripStudioSchemas.ts`, `useTripStudioDnd.ts`, Next.js proxy route, and `TripStudioBoard.tsx` (`<= 195 LOC`, Editorial V6 RTL, keyboard + mobile accessible, zero SSR mismatch).
- **Resilience:** Zero external API calls; `< 50ms` deterministic recalculation on Render and CI.
