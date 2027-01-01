---
name: layover-lounge-optimizer
description: 'Matches Israeli & global credit-card lounge tier entitlements across TLV and top 20 hubs, calculates safe 4.5h+ GO/STAY layover feasibility, and serves Telegram /lounge <IATA> (Agent #38).'
license: MIT
---

# Smart Layover & Airport Lounge Navigator (Agent #38)

## Protocol Flow
1. Accept privacy-first input (`airport_code`, `layover_hours`, `card_programs` tier slugs only — **never request or store credit card numbers, CVV, or PII**).
2. Resolve Hebrew/English airport names and IATA codes against the deterministic 21-hub directory (`backend/app/tools/airport_lounge_data.py`: `TLV` + 20 global transit hubs).
3. Match Israeli & global card programs (`max_executive`, `isracard_top`, `amex_platinum`, `diners_club`, `cal_fix`, `priority_pass`, `mastercard_world_elite`, `dragonpass`, `fly_card_premium`) to eligible lounges with `ILS`/`USD`/`EUR` guest fees, showers, sleep pods, and kosher notes.
4. Compute exact net city time (`layover_minutes - immigration - transit_roundtrip - security_reentry`). Return `safe_city_excursion` (GO) only when `layover_hours >= 4.5` and `net_city_minutes >= 90`; otherwise `stay_in_airport` (STAY).
5. Stream `[STAGE: LAYOVER_LOUNGE]` in `orchestrator.py`, expose `optimize_airport_layover_and_lounges` via FastMCP, expose `POST /api/v1/layover/optimize`, and support `/lounge <IATA>` in Telegram.
6. Return graceful offline fallback (`fallback_used=True`) for unknown airports and always display conservative buffer disclaimers.
