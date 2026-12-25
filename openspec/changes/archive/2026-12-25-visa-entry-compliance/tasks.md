# Tasks: Proactive Visa, Passport 6-Month Rule & Entry Compliance Agent (#34)

## 1. Backend Ruleset, Schemas & Agent #34
- [x] 1.1 Define Pydantic schemas (`VisaCheckRequest`, `DestinationComplianceItem`, `VisaComplianceResponse`) in a modular schema file (`<= 200 LOC`).
- [x] 1.2 Create `backend/app/tools/visa_rules_data.py` (`<= 200 LOC`) with versioned entry rules, passport validity months, lead times, fees, and official government URLs for top 40+ destinations (IL/EU/US/UK passports + Hebrew/English city-to-country normalization).
- [x] 1.3 Implement `backend/app/tools/visa_compliance_tools.py` (`<= 200 LOC`) with 6-month/3-month validity calculator, dual-passport optimizer, multi-currency fee conversion (`USD/EUR/ILS`), and deterministic fallback.

## 2. Orchestrator, FastAPI, MCP & Telegram Wiring
- [x] 2.1 Register Agent #34 (`visa_compliance_agent`) in `backend/app/agents/orchestrator.py` (emitting SSE `[STAGE: VISA_COMPLIANCE]`), `.agents/agents.json`, and `.agents/Skills/visa-entry-compliance/SKILL.md`.
- [x] 2.2 Expose `POST /api/v1/compliance/visa-check` in FastAPI and register `check_visa_and_passport_compliance` in `backend/app/mcp/travel_mcp_server.py`.
- [x] 2.3 Add `/visa` command handling in `backend/app/bot/telegram_service.py` / `query_parser.py` (`<= 200 LOC`).

## 3. Frontend Liquid Glass UI (RTL)
- [x] 3.1 Create Zod validators and TypeScript interfaces in `frontend/lib/validators/visaComplianceSchemas.ts`.
- [x] 3.2 Add Next.js proxy route `frontend/app/api/compliance/visa/route.ts`.
- [x] 3.3 Build `frontend/components/track-h/VisaComplianceCard.tsx` (`<= 200 LOC`) with Liquid Glass 4.0 Pro badges, Hebrew RTL layout, `DD/MM/YYYY` passport expiry check, `USD/EUR/ILS` fee display, and official portal links; wire into `TripResultView.tsx`.

## 4. Verification & Hygiene
- [x] 4.1 Add `backend/tests/test_visa_compliance.py` covering 6-month rule failures, dual-passport optimization, Hebrew/English city normalization, MCP tool, and Telegram `/visa` command.
- [x] 4.2 Run `pytest`, `flake8`, `verify_agent_suite.py` (verify 34 agents), `<= 200 LOC` audit, `npx tsc --noEmit`, and `npm run build` in `frontend/`.
