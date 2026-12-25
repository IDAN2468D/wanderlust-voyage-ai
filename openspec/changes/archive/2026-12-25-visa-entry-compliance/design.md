# Design: Proactive Visa, Passport 6-Month Rule & Entry Compliance Agent (#34)

## Context
Wanderlust Voyage AI runs 33 verified Agno agents orchestrated via parallel SSE execution (`backend/app/agents/orchestrator.py`), stores traveler preferences in `TravelerProfileModel`, exposes 11+ tools via FastMCP, and runs a Telegram Swarm bot. See `proposal.md` for motivation and scope.

## Goals / Non-Goals

**Goals:**
- Provide instant, zero-billing, deterministic entry compliance checks that work identically in local Docker, K8s, and Render without paid Sherpa API subscriptions.
- Support dual-citizenship optimization (e.g., `["IL", "EU"]` automatically recommends using the EU passport for Schengen/US where advantageous).
- Keep all new files `<= 200 LOC` and maintain 100% pass rate on `verify_agent_suite.py` (updating verified count to 34 agents).

**Non-Goals:**
- Storing sensitive government ID numbers (passport number, Teudat Zehut) in PostgreSQL or logs.
- Guaranteeing legal immigration eligibility (UI and Telegram responses must display a concise verification disclaimer pointing to official embassy/government portals).

## Decisions
- **Versioned JSON/Python Ruleset (`visa_rules_data.py` + `visa_compliance_tools.py`):** Split static country rules from evaluation logic so both files stay cleanly `<= 200 LOC`, remain hermetic on Render, and are easy to update as ETIAS/ETA rules evolve. *Alternative considered:* Live scraping of government embassy pages — rejected due to brittle HTML and high latency.
- **Privacy-by-Design Schema:** `VisaCheckRequest` accepts only `nationalities: list[str]`, `passport_expiry_date: Optional[date]`, `destinations: list[str]`, `departure_date`, `return_date`, and `currency`. No PII document IDs.
- **Parallel Orchestrator Hook:** Execute Agent #34 concurrently inside `stream_multi_agent_execution` so it adds `< 50ms` overhead while streaming `[STAGE: VISA_COMPLIANCE]` to `AgentStreamLogs.tsx`.

## Risks / Trade-offs
- **Immigration rules can change over time** → Include `last_verified` timestamp + direct official government URL on every result and display a clear "verify with official portal before departure" badge.
- **Destination name variants (Hebrew vs. English cities/countries)** → Normalize city-to-country mapping (e.g., "טוקיו"/"Tokyo" → `JP`, "פריז"/"Paris" → `FR`) inside `visa_compliance_tools.py`.
