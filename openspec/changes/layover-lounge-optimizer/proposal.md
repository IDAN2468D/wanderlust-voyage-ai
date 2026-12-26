# Proposal: Smart Layover & Airport Lounge Navigator (Agent #38)

## Why
While `tlv_flight_board_tools.py` tracks TLV flights, `protection_rerouting_tools.py` audits MCT connection risk, and `loyalty_vault_tools.py` tracks frequent-flyer points, no agent currently optimizes **the airport and layover hours themselves**. Israeli travelers frequently miss free lounge entitlements tied to their credit cards (Dan Lounge TLV, Fattal Terminal discounts, Priority Pass, DragonPass, Mastercard Travel Pass, Amex Platinum/Centurion) or waste 5–10 hour layovers in hubs like Dubai (DXB), Athens (ATH), Rome (FCO), Frankfurt (FRA), London (LHR), or Doha/Abu Dhabi without knowing whether leaving the airport is safe and worthwhile. Agent #38 (`layover_lounge_agent`) turns airport waiting time into a curated, stress-free mini-experience.

## What Changes
- Implement Agent #38 (`backend/app/tools/layover_lounge_tools.py`, `<= 200 LOC`) + versioned airport/lounge dataset (`backend/app/tools/airport_lounge_data.py`, `<= 200 LOC`) covering TLV (Ben Gurion T3/T1) and top 20 international transit hubs.
- Calculate:
  - **Israeli & Global Credit Card Lounge Eligibility**: Matches user's card tiers (`max_executive`, `isracard_top`, `amex_platinum`, `diners_club`, `cal_fix`, `priority_pass`, `mastercard_world_elite`) to eligible lounges, guest fees (`ILS/USD/EUR`), shower/sleep-pod availability, and kosher snack notes.
  - **Leave-Airport Feasibility & Micro-Itinerary**: For layovers >= 4.5 hours, computes immigration + luggage-storage + express-rail round-trip + 120-minute gate buffer, outputting a safe GO/STAY verdict and a timed micro-itinerary.
  - **Terminal Transfer & Duty-Free Value Tip**: Estimates walking/shuttle minutes between gates and highlights worthwhile vs. overpriced Duty-Free categories.
- Expose `POST /api/v1/layover/optimize` (`backend/app/api/layover_routes.py`, `<= 200 LOC`), register Agent #38 in `orchestrator.py` (SSE `[STAGE: LAYOVER_LOUNGE]`), `.agents/agents.json` (total: 38 agents), `.agents/Skills/layover-lounge-optimizer/SKILL.md`, `travel_mcp_server.py` (`optimize_airport_layover_and_lounges`, MCP tool #18), and Telegram `/lounge <airport>` command.
- Build `frontend/components/track-h/LayoverLoungeCard.tsx` (`<= 195 LOC`) in Liquid Glass 4.0 Pro RTL with card-selector pills, GO/STAY layover gauge, and multi-currency guest fee display (`₪/$/€`).

### Scope Boundaries
- **In Scope:** Lounge eligibility matching for Israeli & international credit cards, TLV + top 20 hub lounge directory, layover leave-airport safety calculator & micro-itinerary, terminal transfer estimates, MCP tool, Telegram `/lounge` command, and deterministic offline dataset.
- **Out of Scope:** Real-time airport security-queue sensors (uses conservative buffer estimates with disclaimer), or direct paid lounge pass checkout (delegates to existing ACP gateway if needed).

## Capabilities

### New Capabilities
- `layover-lounge-optimizer`: Credit-card lounge entitlement matching, airport hub navigation, and safe layover micro-itinerary planning.

### Modified Capabilities
- `travel-orchestrator`: Add Agent #38 (`layover_lounge_agent`) with `[STAGE: LAYOVER_LOUNGE]` SSE telemetry for trips with TLV departure or layovers.
- `telegram-swarm-bot`: Add `/lounge <IATA>` command returning eligible lounges and terminal info in Hebrew.

## Impact
- **Backend:** New `layover_schemas.py`, `airport_lounge_data.py`, `layover_lounge_tools.py`, and `layover_routes.py` (all `<= 200 LOC`), plus MCP & Telegram hooks.
- **Frontend:** Zod validators (`layoverSchemas.ts`), Next.js proxy route, and `LayoverLoungeCard.tsx` (`<= 195 LOC`, Hebrew RTL + `₪/$/€`).
- **Privacy:** Never asks for or stores credit card numbers—only card tier/program names (e.g., `amex_platinum`, `priority_pass`).
