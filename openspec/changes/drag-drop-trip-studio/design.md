# Design: Interactive Drag-and-Drop Trip Studio with Live Recalc (Agent #59)

## Architecture & Modularity (`<= 200 LOC` per File)
1. `backend/app/api/trip_studio_schemas.py` (`<= 115 LOC`): Strict Pydantic v2 contracts (`extra="forbid"`).
2. `backend/app/tools/trip_studio_recalc_tools.py` (`<= 200 LOC`): Haversine transit estimator, daily/total budget aggregator, overload checker (`> 4` activities), and Shabbat cutoff verifier.
3. `backend/app/api/trip_studio_routes.py` (`<= 140 LOC`): FastAPI router `/api/v1/trips/studio/recalculate`.
4. `frontend/hooks/useTripStudioDnd.ts` (`<= 140 LOC`): Native HTML5 DnD + accessible keyboard/mobile move helpers + Undo stack + debounced API recalc call.
5. `frontend/components/track-h/TripStudioBoard.tsx` (`<= 195 LOC`): Editorial V6 RTL interactive day columns with drag handles, mobile move buttons, live `₪` counter, and Shabbat/Budget conflict badges.

## Deployment & Accessibility
- Zero third-party DnD bloat; works on desktop mouse drag, keyboard arrows, and mobile touch buttons; zero Vercel SSR hydration issues.
