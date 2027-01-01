# Proposal: Aircraft & Smart Seat Intelligence Advisor (Agent #58)

## Why
Choosing the wrong seat on a 5–12 hour flight from Ben Gurion (`TLV`) — such as a non-reclining row before an exit, a misaligned/missing window, a bulkhead with fixed armrests, or the row right beside the lavatory/galley — degrades the entire flight experience. Meanwhile, knowing which side of the aircraft (`A` left vs. `K` right) faces the sunset or scenic approach, and whether the aircraft has USB-C power and Wi-Fi, is scattered across obscure seatmap forums. Agent #58 (`aircraft_seat_agent`) analyzes common TLV fleet aircraft (`Boeing 787-9 Dreamliner`, `737-800/900`, `Airbus A321neo`, `A320`, `A350-900`, `777-300ER`) and outputs personalized best/avoid seat recommendations by traveler priority (`legroom`, `quiet_sleep`, `window_view`, `couple_two_seater`, `fast_exit`).

## What Changes
- Implement Agent #58 (`backend/app/tools/aircraft_seat_tools.py`, `<= 200 LOC`) + curated fleet cabin dataset (`backend/app/tools/aircraft_cabin_data.py`, `<= 180 LOC`) covering top aircraft flown on TLV routes (El Al 787-9 & 737-800, Wizz/Lufthansa/Aegean A321neo & A320, Emirates/United/Delta 777 & A350).
- Recommend top 3 seat zones to pick, top 3 rows to avoid (galley/lavatory/limited recline/missing window), optimal side (`Left A` vs `Right F/K`) for sun/scenic views based on heading, and cabin Wi-Fi / USB / AC power specs.
- Expose `POST /api/v1/flights/seat-advisor` in `backend/app/api/aircraft_seat_routes.py` (`<= 145 LOC`) with SSE stage `[STAGE: AIRCRAFT_SEATS]`.
- Register Agent #58 in `.agents/agents.json`, `backend/app/mcp/travel_mcp_server.py` (`recommend_aircraft_seats`, MCP Tool #38), and Telegram `/seats <airline/aircraft> [priority]` command.
- Build `frontend/components/track-h/AircraftSeatCard.tsx` (`<= 195 LOC`) in Editorial Luxury UI V6 (Light/Dark, Hebrew RTL, `dir="ltr"` seat/row badges, green Pick / red Avoid strips, Wi-Fi & power icons).

### Scope Boundaries
- **In Scope:** Fleet cabin seat-zone recommendations, avoid-row warnings, left/right sun-view heuristic, cabin Wi-Fi/power metadata, MCP Tool #38, Telegram `/seats`, and 100% deterministic offline fleet database.
- **Out of Scope:** Live airline seat-inventory availability scraping or paid seat-selection checkout.

## Capabilities
### New Capabilities
- `aircraft-seat-intelligence`: Fleet-aware best/avoid seat recommendations and cabin amenity lookup.
### Modified Capabilities
- `travel-mcp-server`: Register `recommend_aircraft_seats` (MCP Tool #38).
- `telegram-swarm-bot`: Add `/seats` command.

## Impact
- **Backend:** New `aircraft_seat_schemas.py`, `aircraft_cabin_data.py`, `aircraft_seat_tools.py`, `aircraft_seat_routes.py`, `aircraft_seat_handler.py` (all `<= 200 LOC`).
- **Frontend:** `aircraftSeatSchemas.ts`, Next.js proxy route, and `AircraftSeatCard.tsx` (`<= 195 LOC`, Editorial V6 RTL).
- **Resilience:** 100% offline fleet dataset; zero external dependencies on Render & CI.
