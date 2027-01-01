# Proposal: Bleisure Corporate Policy & Per-Diem Expense Splitter (Agent #57)

## Why
Business travelers extending a work conference into a personal weekend ("Bleisure") struggle with corporate expense compliance: separating **company-reimbursable work days** (hotel nights, flights, daily per-diem meal caps) from **personal leisure days** (weekend extensions, spouse/family upgrades, sightseeing) without violating company policy or spending hours building spreadsheets for finance. Inspired by the 2026–2027 rise of agentic corporate travel tools, Agent #57 (`bleisure_expense_agent`) enforces corporate policy caps, splits work vs. personal expenses cleanly in `₪/$/€`, and exports an accounting-ready CSV report.

## What Changes
- Implement Agent #57 (`backend/app/tools/bleisure_expense_tools.py`, `<= 200 LOC`) computing:
  - **Policy Compliance Audit**: Checks hotel nightly cap, flight cabin class rule, and daily meal per-diem ceiling (`ILS/USD/EUR`), flagging out-of-policy items with clear Hebrew/English rationale.
  - **Work vs. Personal Split Ledger**: Allocates shared flights/hotels proportionally by work vs. leisure days and tags each expense (`REIMBURSABLE`, `PARTIAL_SPLIT`, `PERSONAL_ONLY`).
  - **Accounting CSV Export**: Generates UTF-8-BOM CSV (Excel Hebrew-friendly) with `DD/MM/YYYY` dates, FX totals, and compliance status.
- Expose `POST /api/v1/business/bleisure-split` and `/csv` in `backend/app/api/bleisure_routes.py` (`<= 155 LOC`) with SSE stage `[STAGE: BLEISURE_SPLIT]`.
- Register Agent #57 in `.agents/agents.json`, `backend/app/mcp/travel_mcp_server.py` (`split_bleisure_corporate_expenses`, MCP Tool #37), and Telegram `/bleisure` summary command.
- Build `frontend/components/track-h/BleisureExpenseCard.tsx` (`<= 195 LOC`) in Editorial Luxury UI V6 (Light/Dark, Hebrew RTL, `₪/$/€` `tabular-nums`, Work-vs-Personal bar, 1-click CSV download).

### Scope Boundaries
- **In Scope:** Corporate per-diem & hotel-cap policy validation, Work-vs-Personal expense splitting, UTF-8-BOM CSV export, MCP Tool #37, Telegram `/bleisure`, deterministic offline FX math, and tax/accounting informational disclaimer.
- **Out of Scope:** Direct ERP/SAP/NetSuite API posting, payroll disbursement, or certified tax/CPA filing.

## Capabilities
### New Capabilities
- `bleisure-per-diem-split`: Corporate travel policy guard, work/leisure cost splitter, and Excel-ready CSV expense report generator.
### Modified Capabilities
- `travel-mcp-server`: Register `split_bleisure_corporate_expenses` (MCP Tool #37).
- `telegram-swarm-bot`: Add `/bleisure` command.

## Impact
- **Backend:** New `bleisure_schemas.py`, `bleisure_expense_tools.py`, `bleisure_routes.py`, `bleisure_handler.py` (all `<= 200 LOC`).
- **Frontend:** `bleisureSchemas.ts`, Next.js proxy route, and `BleisureExpenseCard.tsx` (`<= 195 LOC`, Editorial V6 RTL).
- **Resilience:** Pure Python deterministic math with offline FX fallback; zero PII/bank-account storage.
