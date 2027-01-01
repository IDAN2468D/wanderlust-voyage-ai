# Proposal: Family, Stroller & Multi-Generational Accessibility Balancer (Agent #56)

## Why
Standard AI itineraries assume fit young adults walking 14 km/day with zero breaks. In reality, Israeli family trips frequently combine **toddlers in strollers** (needing afternoon nap windows, step-free transit, changing facilities, and nearby playgrounds) and/or **older parents/grandparents** (needing low-slope walking caps, elevator access, bench breaks, and early dinners). Without pacing guardrails, families burn out by Day 2. Agent #56 (`family_accessibility_agent`) scores and re-balances any trip itinerary for mixed-age groups, flagging steep stairs/cobblestones and injecting nap, rest, and step-free transit windows.

## What Changes
- Implement Agent #56 (`backend/app/tools/family_accessibility_tools.py`, `<= 200 LOC`) computing:
  - **Group Energy & Walking Ceiling**: Derives safe daily walking km (`3.5–10 km`), max continuous standing minutes, and mandatory mid-day nap/rest block (`13:30–15:30`) based on traveler age bands (`toddler_0_3`, `kid_4_11`, `teen_12_17`, `adult`, `senior_65_plus`) and `stroller_or_wheelchair` flag.
  - **Activity Accessibility Audit**: Flags high-friction venues (steep hills, spiral stairs, long queues without shade/seating) and suggests step-free/elevator alternatives and nearby family break anchors.
- Expose `POST /api/v1/trips/family-balance` in `backend/app/api/family_balancer_routes.py` (`<= 150 LOC`) with SSE stage `[STAGE: FAMILY_BALANCER]`.
- Register Agent #56 in `.agents/agents.json`, `backend/app/mcp/travel_mcp_server.py` (`balance_family_accessibility_trip`, MCP Tool #36), and Telegram `/family <city> [ages]` command.
- Build `frontend/components/track-h/FamilyBalancerCard.tsx` (`<= 195 LOC`) in Editorial Luxury UI V6 (Light/Dark, Hebrew RTL, age-group pills, stroller/step-free toggle, and daily energy budget gauge).

### Scope Boundaries
- **In Scope:** Mixed-age energy pacing, stroller/wheelchair step-free heuristic flags, afternoon nap/rest block scheduling, accessible venue swap hints, MCP Tool #36, Telegram `/family`, and deterministic offline rules.
- **Out of Scope:** Real-time elevator outage sensors in municipal subways, or clinical medical mobility assessments (includes informational verification note).

## Capabilities
### New Capabilities
- `family-accessibility-balancer`: Multi-generational pacing, stroller/step-free audit, and family rest-window planner.
### Modified Capabilities
- `travel-mcp-server`: Register `balance_family_accessibility_trip` (MCP Tool #36).
- `telegram-swarm-bot`: Add `/family` command.

## Impact
- **Backend:** New `family_balancer_schemas.py`, `family_accessibility_tools.py`, `family_balancer_routes.py`, `family_balancer_handler.py` (all `<= 200 LOC`).
- **Frontend:** `familyBalancerSchemas.ts`, Next.js proxy route, and `FamilyBalancerCard.tsx` (`<= 195 LOC`, Editorial V6 RTL).
- **Resilience:** 100% pure deterministic Python engine with zero external API failures on Render/CI.
