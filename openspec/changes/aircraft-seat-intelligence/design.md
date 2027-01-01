# Design: Aircraft & Smart Seat Intelligence Advisor (Agent #58)

## Architecture & Modularity (`<= 200 LOC` per File)
1. `backend/app/api/aircraft_seat_schemas.py` (`<= 90 LOC`): Pydantic v2 contracts (`extra="forbid"`).
2. `backend/app/tools/aircraft_cabin_data.py` (`<= 180 LOC`): Curated TLV fleet database (`787-9`, `737-800`, `A321neo`, `A320`, `A350-900`, `777-300ER`) with layouts, Wi-Fi/power specs, best zones, and avoid rows.
3. `backend/app/tools/aircraft_seat_tools.py` (`<= 200 LOC`): Flight/aircraft resolver, priority ranker, sun-side advisor, and deterministic fallback for unknown aircraft.
4. `backend/app/api/aircraft_seat_routes.py` (`<= 140 LOC`): FastAPI router at `/api/v1/flights/seat-advisor`.
5. `backend/app/bot/handlers/aircraft_seat_handler.py` (`<= 135 LOC`): Telegram `/seats` command formatting RTL cabin cards.
6. `frontend/components/track-h/AircraftSeatCard.tsx` (`<= 195 LOC`): Editorial V6 RTL card with priority pills, `dir="ltr"` row badges, and cabin amenity strip.

## Deployment & Resilience
- 100% deterministic offline execution; zero external API dependencies; clean Next.js SSR.
