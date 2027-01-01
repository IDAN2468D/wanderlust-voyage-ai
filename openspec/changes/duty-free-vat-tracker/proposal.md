# Proposal: Smart Duty-Free, VAT Refund & Customs Threshold Tracker (Agent #52)

## Why
Israeli travelers shopping abroad frequently lose hundreds of shekels in unclaimed **VAT refunds** (Global Blue / Planet / Japan Tax-Free) because they don't know the country-specific minimum spend per receipt (e.g., `€70.01` in Italy, `€100.01` in France, `¥5,000` in Japan, `€50` in Germany) or forget to leave extra airport time for customs stamping before check-in. At the same time, they risk unexpected fines at Ben Gurion (`TLV`) red/green customs channels by losing track of the **$200 per-person personal exemption** threshold. While `Agent #36` already parses itemized receipts via `/receipt`, there is no cumulative trip shopping ledger linking scanned receipts to VAT refund eligibility and Israeli Customs thresholds. Agent #52 (`duty_free_vat_tracker_agent`) automates both.

## What Changes
- Implement Agent #52 (`backend/app/tools/duty_free_vat_tools.py`, `<= 200 LOC`) + country VAT rules dataset (`backend/app/tools/vat_rules_data.py`, `<= 160 LOC`) covering top 20 destinations for Israeli travelers (EU countries, Japan, UK, UAE, Thailand, US) with:
  - Per-receipt **VAT Refund Eligibility & Net Refund Estimator** (accounting for operator commission, showing net refund in local currency + `₪`).
  - Cumulative **Israeli Customs ($200/person) Gauge** across the trip's shopping receipts (per adult traveler, flagging when approaching/exceeding `$200`).
  - **Airport Tax-Free Readiness Checklist** (customs stamp before baggage drop, passport + original card + unused goods, recommended `+45 min` airport buffer).
- Hook directly into Receipt Vision (`Agent #36` / Telegram `/receipt`) so qualifying retail receipts automatically offer a 1-tap `🧾 הוסף למעקב מע"מ ומכס` action, plus standalone `/vat` Telegram command.
- Expose `POST /api/v1/shopping/vat-tracker/calculate` and `GET /api/v1/shopping/vat-tracker/{trip_id}` in `backend/app/api/vat_tracker_routes.py` (`<= 160 LOC`) with SSE stage `[STAGE: VAT_CUSTOMS_TRACKER]`.
- Register Agent #52 in `.agents/agents.json` and `backend/app/mcp_server.py` (`calculate_duty_free_vat_refund`, MCP Tool #32).
- Build `frontend/components/track-h/DutyFreeVatTrackerCard.tsx` (`<= 195 LOC`) in Editorial Luxury UI V6 (Light/Dark, Hebrew RTL, `₪/$/€` tabular-nums, `$200` customs progress bar, and VAT refund summary).

### Scope Boundaries
- **In Scope:** Country VAT minimum-spend & net-refund math, cumulative per-traveler Israeli Customs `$200` tracker, hook from `/receipt` Vision scanner, `/vat` Telegram command, airport refund checklist, MCP Tool #32, deterministic offline FX/VAT dataset, and explicit statutory-estimate disclaimer.
- **Out of Scope:** Filing official customs declarations with Israel Tax Authority or submitting live Global Blue API refund claims.

## Capabilities

### New Capabilities
- `duty-free-vat-tracker`: Cumulative trip VAT refund estimator, Israeli Customs `$200` threshold gauge, and airport tax-free checklist.

### Modified Capabilities
- `trip-expense-menu-vision`: Offer optional 1-tap hook from parsed retail receipts (`Agent #36`) into the trip's VAT/Customs ledger.
- `travel-mcp-server`: Register `calculate_duty_free_vat_refund` (MCP Tool #32).

## Impact
- **Backend:** New `vat_tracker_schemas.py`, `vat_rules_data.py`, `duty_free_vat_tools.py`, `vat_tracker_routes.py`, and `vat_tracker_handler.py` (all `<= 200 LOC`).
- **Frontend:** `vatTrackerSchemas.ts`, Next.js proxy route, and `DutyFreeVatTrackerCard.tsx` (`<= 195 LOC`, Editorial V6 RTL + `₪/$/€`).
- **Privacy & Accuracy:** Stores only receipt totals/categories/merchant country (zero card numbers or passport IDs); includes clear Hebrew disclaimer that customs/VAT rules are estimates and travelers must verify with official customs authorities.
