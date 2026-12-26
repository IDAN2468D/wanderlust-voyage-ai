# Design: Smart Layover & Airport Lounge Navigator (Agent #38)

## Context
Airport transitions and long layovers are high-stress moments where travelers often pay unnecessarily or miss entitlements they already hold via Israeli credit cards. Keeping the curated hub/lounge dataset separate (`airport_lounge_data.py`) from the calculation engine (`layover_lounge_tools.py`) keeps every module cleanly under 200 LOC and 100% deterministic on Render.

## Goals / Non-Goals
- **Goals:**
  - Deterministic, zero-latency airport/lounge ruleset covering TLV + 20 major transit hubs (DXB, ATH, FCO, FRA, LHR, CDG, AMS, IST, MAD, ZRH, VIE, MUC, JFK, EWR, BKK, HND, NRT, SIN, AUH, LCA).
  - Conservative safety buffers for leave-airport calculations so travelers never miss flights.
  - Strict privacy: only program slugs (never PAN/CVV/expiry).
  - Strict `<= 200 LOC` per file.
- **Non-Goals:**
  - Scraping live airline gate assignments without paid FlightStats/OAG keys.

## Architecture & Module Breakdown (`<= 200 LOC` per file)
1. `backend/app/api/layover_schemas.py` (`<= 140 LOC`): Pydantic models (`LoungeMatch`, `LayoverStep`, `LayoverOptimizeRequest`, `LayoverOptimizeResponse`).
2. `backend/app/tools/airport_lounge_data.py` (`<= 195 LOC`): Versioned hub metadata (immigration buffer, city express transit minutes, luggage storage, lounge list with card-program mappings and kosher/shower flags).
3. `backend/app/tools/layover_lounge_tools.py` (`<= 195 LOC`): Agent #38 eligibility matcher, leave-airport math engine, currency converter (`ILS/USD/EUR`), and Hebrew/English micro-itinerary builder.
4. `backend/app/api/layover_routes.py` (`<= 130 LOC`): FastAPI router for `POST /api/v1/layover/optimize`.
5. `frontend/lib/validators/layoverSchemas.ts` (`<= 115 LOC`): Matching Zod validators & TypeScript types.
6. `frontend/app/api/layover/route.ts` (`<= 80 LOC`): Next.js proxy route.
7. `frontend/components/track-h/LayoverLoungeCard.tsx` (`<= 195 LOC`): Liquid Glass 4.0 Pro RTL card with interactive card-program toggles, GO/STAY safety pill, and lounge cards.

## Localization & Deployment
- **RTL & BiDi:** Hebrew cards with `dir="ltr"` IATA codes (`TLV`, `DXB`, `LHR`), 24h Israeli time format (`HH:mm`), and `₪ / $ / €` guest fee formatting.
- **Render & Vercel:** Pure Python math + JSON dataset (zero external runtime dependencies); Vercel SSR safe.
