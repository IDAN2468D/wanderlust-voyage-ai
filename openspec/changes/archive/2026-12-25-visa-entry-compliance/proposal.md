# Proposal: Proactive Visa, Passport 6-Month Rule & Entry Compliance Agent (#34)

## Why
Visa requirements, electronic travel authorizations (ESTA, ETIAS, UK ETA, Japan/Thailand digital arrival cards), and destination-specific passport validity rules (the "6-month rule") frequently catch travelers off guard right before departure. Adding Agent #34 (`visa_compliance_agent`) gives Wanderlust Voyage AI automated, itinerary-aware entry compliance checks across web, MCP, and Telegram—tailored especially for Israeli and dual-citizenship travelers.

## What Changes
- Implement Agent #34 (`backend/app/tools/visa_compliance_tools.py`, `<= 200 LOC`) with a structured, versioned entry-requirements ruleset (covering Israeli, EU, US, and UK passports across top 40+ destinations), passport 6-month / 3-month validity calculator, and optional live enrichment with deterministic offline fallback.
- Wire Agent #34 into `backend/app/agents/orchestrator.py` (emitting SSE `[STAGE: VISA_COMPLIANCE]`), `backend/app/mcp/travel_mcp_server.py` (`check_visa_and_passport_compliance`), and `.agents/agents.json` (total: 34 verified agents).
- Expose `POST /api/v1/compliance/visa-check` returning strict Pydantic `VisaComplianceResponse` with per-destination status (`visa_free` | `eta_required` | `visa_required` | `passport_invalid`), official government application links, lead-time warnings, and fees in `USD`/`EUR`/`ILS`.
- Add a `/visa <destination>` command and pre-trip alert hook in the Telegram bot (`backend/app/bot/`).
- Build a Liquid Glass 4.0 Pro `VisaComplianceCard.tsx` (`<= 200 LOC`) integrated into `TripResultView.tsx` with Hebrew RTL badges, `DD/MM/YYYY` passport expiry validation, and disclaimer notice.

### Scope Boundaries
- **In Scope:** Passport validity check (6-month / 3-month rules), visa & ETA/ESTA/ETIAS/UK-ETA status per destination & nationality, official portal links, lead-time checklists, SSE stage streaming, MCP tool, Telegram `/visa` command, and deterministic fallback dataset.
- **Out of Scope:** Submitting visa applications on behalf of users, storing passport numbers or scanned passport images (privacy-first: only nationality + expiry date), or providing formal immigration legal advice.

## Capabilities

### New Capabilities
- `visa-entry-compliance`: Automated passport validity and visa/ETA entry compliance verification per traveler nationality and multi-stop itinerary.

### Modified Capabilities
- `travel-orchestrator`: Add Agent #34 (`visa_compliance_agent`) to parallel itinerary execution with `[STAGE: VISA_COMPLIANCE]` SSE telemetry.
- `telegram-swarm-bot`: Add `/visa` command and proactive pre-trip passport/ETA reminders.

## Impact
- **Backend:** New `visa_compliance_tools.py`, new agent registration (#34) in `orchestrator.py` and `verify_agent_suite.py`, FastAPI endpoint, Pydantic schemas, and MCP tool.
- **Telegram Bot:** `/visa` command handler and Hebrew/English formatted compliance summary.
- **Frontend:** Zod schema (`visaComplianceSchemas.ts`), Next.js proxy route, and `VisaComplianceCard.tsx` (`<= 200 LOC`) with RTL badges and `DD/MM/YYYY` + `USD/EUR/ILS` fees.
- **Docs/Registry:** Update `.agents/agents.json` and create `.agents/Skills/visa-entry-compliance/SKILL.md`.
