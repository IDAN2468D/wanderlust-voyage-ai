# Proposal: Booking Fine-Print & Free-Cancellation Guardian (Agent #53)

## Why
Travelers booking hotels and rental cars routinely get surprised at check-in by hidden fees buried in confirmation PDFs or emails: municipal city tourist taxes (`€5–€10/night` paid in cash at the desk), resort fees, steep credit-card security deposits, rental-car excess/ZTL clauses, and strict **free-cancellation deadlines** that silently pass before the traveler notices. While `auto-reservation-import` extracts basic dates and confirmation codes, no agent audits fine-print financial traps or schedules proactive `T-48h` cancellation-cutoff reminders. Agent #53 (`fine_print_guardian_agent`) parses hotel/car booking PDFs, screenshots, or pasted text in memory, surfaces hidden fees in `₪/$/€`, and registers an optional `T-48h` Telegram reminder.

## What Changes
- Implement Agent #53 (`backend/app/tools/fine_print_guardian_tools.py`, `<= 200 LOC`) parsing booking text/PDF/image bytes strictly in RAM (`<= 5MB`, magic-byte check, PII/card-number redaction) via `gemini-3.5-flash-lite` with deterministic regex/offline fallback to extract:
  - Free-cancellation deadline (`DD/MM/YYYY HH:MM`), penalty after cutoff, and `T-48h` reminder timestamp.
  - Hidden check-in fees (city tourist tax, resort/cleaning fee, parking, security deposit hold) converted to `₪/$/€`.
  - Car-rental excess, fuel policy (`Full-to-Full` vs. `Prepaid`), and ZTL/cross-border restrictions.
- Expose `POST /api/v1/bookings/fine-print-audit` in `backend/app/api/fine_print_routes.py` (`<= 160 LOC`) with SSE stage `[STAGE: FINE_PRINT_GUARDIAN]`.
- Register Agent #53 in `.agents/agents.json`, `backend/app/mcp/travel_mcp_server.py` (`audit_booking_fine_print`, MCP Tool #33), and Telegram `/fineprint` command (`backend/app/bot/handlers/fine_print_handler.py`, `<= 150 LOC`) with 1-tap `⏰ תזכיר לי 48 שעות לפני ביטול` HITL button.
- Build `frontend/components/track-h/FinePrintAuditCard.tsx` (`<= 195 LOC`) in Editorial Luxury UI V6 (Light/Dark, Hebrew RTL, `DD/MM/YYYY`, `₪/$/€` `tabular-nums`, severity badges).

### Scope Boundaries
- **In Scope:** In-memory PDF/image/text fine-print extraction, hidden-fee calculator (`₪/$/€`), free-cancellation deadline & `T-48h` Telegram reminder opt-in, MCP Tool #33, Telegram `/fineprint`, deterministic offline parser, and non-legal-advice disclaimer.
- **Out of Scope:** Persisting raw booking PDFs/images or payment card numbers to disk/DB, or autonomously canceling reservations without user action.

## Capabilities
### New Capabilities
- `booking-fine-print-guardian`: Hidden-fee & free-cancellation deadline auditor with `T-48h` Telegram alerts.
### Modified Capabilities
- `travel-mcp-server`: Register `audit_booking_fine_print` (MCP Tool #33).
- `telegram-swarm-bot`: Add `/fineprint` command and `fp_rem:` reminder callback.

## Impact
- **Backend:** New `fine_print_schemas.py`, `fine_print_guardian_tools.py`, `fine_print_routes.py`, `fine_print_handler.py` (all `<= 200 LOC`).
- **Frontend:** `finePrintSchemas.ts`, Next.js proxy route, and `FinePrintAuditCard.tsx` (`<= 195 LOC`, Editorial V6 RTL).
- **Privacy & Resilience:** Zero disk persistence, strict PII redaction (PNR/card digits), 100% offline CI fallback, explicit Hebrew informational disclaimer.
