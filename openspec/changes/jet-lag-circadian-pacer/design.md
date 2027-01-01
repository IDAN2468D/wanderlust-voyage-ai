# Design: Jet-Lag, Circadian & Chronotype Trip Pacing Engine (Agent #50)

## Architecture & Modularity (`<= 200 LOC` per File)
1. `backend/app/api/circadian_schemas.py` (`<= 95 LOC`): Pydantic v2 models.
2. `backend/app/tools/circadian_pacer_tools.py` (`<= 200 LOC`): City-to-IANA timezone resolver, `zoneinfo` DST-safe delta math, eastward/westward light-phase shifting heuristic, Day 1–2 itinerary pacing tips, and `.ics` builder.
3. `backend/app/api/circadian_routes.py` (`<= 140 LOC`): FastAPI router at `/api/v1/wellness/jet-lag-plan` (+ `/ics`).
4. `backend/app/bot/handlers/circadian_handler.py` (`<= 120 LOC`): Telegram `/jetlag` command formatting a compact RTL schedule card + `.ics` document attachment.
5. `frontend/components/track-h/CircadianPacerTimeline.tsx` (`<= 195 LOC`): Editorial V6 RTL horizontal day strip showing Sun / Coffee / Moon bands and 1-click `.ics` download.

## Deployment & Resilience
- **Render & Windows:** Uses Python 3.12 stdlib `zoneinfo` + `tzdata` fallback table for top 40 global cities so Windows/Linux containers never fail on missing OS tzdb.
- **Vercel:** Zero SSR hydration issues; pure declarative React component.
