# Design: Airline Baggage Tetris & Carry-On Vision Auditor (Agent #54)

## Architecture & Modularity (`<= 200 LOC` per File)
1. `backend/app/api/baggage_auditor_schemas.py` (`<= 95 LOC`): Pydantic v2 schemas (`extra="forbid"`).
2. `backend/app/tools/airline_baggage_data.py` (`<= 170 LOC`): Versioned baggage limits, online upgrade fees, and gate penalty fees for 15 major TLV airlines.
3. `backend/app/tools/baggage_auditor_tools.py` (`<= 200 LOC`): Sorted-axis dimension checker, weight delta calculator, RAM-only Vision bag estimator (`<= 5MB`), and Hebrew packing tips.
4. `backend/app/api/baggage_auditor_routes.py` (`<= 140 LOC`): FastAPI router at `/api/v1/baggage/audit`.
5. `backend/app/bot/handlers/baggage_handler.py` (`<= 145 LOC`): Telegram `/baggage` handler (text + photo caption).
6. `frontend/components/track-h/BaggageAuditorCard.tsx` (`<= 195 LOC`): Editorial V6 RTL card with airline selector, `dir="ltr"` dimension badges, and gate-fine savings bar.

## Deployment & Resilience
- **Render & Vercel:** Zero native image dependencies; deterministic rules table; strict TypeScript SSR safety.
