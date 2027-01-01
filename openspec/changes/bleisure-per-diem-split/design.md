# Design: Bleisure Corporate Policy & Per-Diem Expense Splitter (Agent #57)

## Architecture & Modularity (`<= 200 LOC` per File)
1. `backend/app/api/bleisure_schemas.py` (`<= 110 LOC`): Pydantic v2 models (`extra="forbid"`).
2. `backend/app/tools/bleisure_expense_tools.py` (`<= 200 LOC`): Policy cap evaluator, work/personal split ledger, and UTF-8-BOM CSV serializer (with CSV formula-injection neutralization `= + - @`).
3. `backend/app/api/bleisure_routes.py` (`<= 150 LOC`): FastAPI router `/api/v1/business/bleisure-split` and `/csv`.
4. `backend/app/bot/handlers/bleisure_handler.py` (`<= 140 LOC`): Telegram `/bleisure` handler returning RTL totals + CSV document.
5. `frontend/components/track-h/BleisureExpenseCard.tsx` (`<= 195 LOC`): Editorial V6 RTL card with Work vs. Personal split bar and 1-click CSV export.

## Security & Deployment
- Sanitizes CSV cells against Excel formula injection (`=`, `+`, `-`, `@`); 100% deterministic offline execution on Render & CI.
