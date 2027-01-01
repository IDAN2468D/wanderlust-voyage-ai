# Proposal: Airline Baggage Tetris & Carry-On Vision Auditor (Agent #54)

## Why
Israeli travelers flying low-cost and hybrid carriers from Ben Gurion (`TLV`) — such as **Wizz Air, Ryanair, easyJet, El Al Lite, Arkia, Israir, Transavia, and Aegean** — frequently get hit with `€45–€75` (`₪180–₪300`) airport gate penalties because each airline enforces different personal-item vs. trolley dimensions (e.g., Wizz Air `40×30×20 cm` vs. Ryanair `40×20×25 cm` vs. El Al `56×45×25 cm / 8kg`). Agent #54 (`baggage_vision_auditor_agent`) audits luggage dimensions/weight or an in-memory suitcase photo against exact airline fare-tier rules, calculates gate-fine risk vs. online pre-purchase savings in `₪`, and generates a weight-saving packing split.

## What Changes
- Implement Agent #54 (`backend/app/tools/baggage_auditor_tools.py`, `<= 200 LOC`) + versioned airline baggage rules table (`backend/app/tools/airline_baggage_data.py`, `<= 170 LOC`) covering top 15 TLV airlines (`Wizz Air`, `Ryanair`, `easyJet`, `El Al`, `Arkia`, `Israir`, `Aegean`, `Lufthansa`, `Air France`, `ITA`, `Turkish`, `FlyDubai`, `Emirates`, `United`, `Delta`).
- Support both dimension/weight input and optional in-memory suitcase photo (`<= 5MB`, magic-byte check) via Gemini 3.5 Vision to estimate bag type (`underseat_backpack`, `cabin_trolley`, `oversized_checked`) and warn on soft-bag bulges or wheel height.
- Expose `POST /api/v1/baggage/audit` in `backend/app/api/baggage_auditor_routes.py` (`<= 150 LOC`) with SSE stage `[STAGE: BAGGAGE_AUDITOR]`.
- Register Agent #54 in `.agents/agents.json`, `backend/app/mcp/travel_mcp_server.py` (`audit_airline_baggage_rules`, MCP Tool #34), and Telegram `/baggage <airline> [L×W×H cm] [kg]` (plus photo support).
- Build `frontend/components/track-h/BaggageAuditorCard.tsx` (`<= 195 LOC`) in Editorial Luxury UI V6 (Light/Dark, RTL, `dir="ltr"` cm/kg specs, visual Pass/Borderline/Gate-Fine gauge, online vs. gate fee comparison in `₪`).

### Scope Boundaries
- **In Scope:** Top 15 TLV airline personal-item/cabin/checked rules, dimension & weight compliance scoring, optional RAM-only bag photo estimation, online pre-buy vs. gate penalty math in `₪/€/$`, MCP Tool #34, Telegram `/baggage`, and offline fallback.
- **Out of Scope:** LiDAR/AR 3D millimeter laser measurement, purchasing baggage add-ons directly on airline portals, or storing uploaded luggage photos.

## Capabilities
### New Capabilities
- `airline-baggage-vision-auditor`: Airline-specific carry-on/checked compliance checker and gate-fee savings calculator.
### Modified Capabilities
- `travel-mcp-server`: Register `audit_airline_baggage_rules` (MCP Tool #34).
- `telegram-swarm-bot`: Add `/baggage` command and photo caption routing.

## Impact
- **Backend:** New `baggage_auditor_schemas.py`, `airline_baggage_data.py`, `baggage_auditor_tools.py`, `baggage_auditor_routes.py`, `baggage_handler.py` (all `<= 200 LOC`).
- **Frontend:** `baggageAuditorSchemas.ts`, Next.js proxy route, and `BaggageAuditorCard.tsx` (`<= 195 LOC`, Editorial V6 RTL).
- **Resilience:** 100% deterministic offline rules engine when no API key is present; zero disk persistence for photos.
