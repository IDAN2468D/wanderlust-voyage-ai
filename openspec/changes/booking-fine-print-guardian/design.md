# Design: Booking Fine-Print & Free-Cancellation Guardian (Agent #53)

## Architecture & Modularity (`<= 200 LOC` per File)
1. `backend/app/api/fine_print_schemas.py` (`<= 100 LOC`): Strict Pydantic v2 models (`extra="forbid"`).
2. `backend/app/tools/fine_print_guardian_tools.py` (`<= 200 LOC`): PII scrubber, Gemini 3.5 structured extractor + deterministic regex fallback for tourist taxes, resort fees, deposits, and cancellation dates (`DD/MM/YYYY`).
3. `backend/app/api/fine_print_routes.py` (`<= 145 LOC`): FastAPI router `/api/v1/bookings/fine-print-audit`.
4. `backend/app/bot/handlers/fine_print_handler.py` (`<= 150 LOC`): Telegram `/fineprint` command (text/PDF/photo) + `fp_rem:` opt-in `T-48h` reminder callback.
5. `frontend/components/track-h/FinePrintAuditCard.tsx` (`<= 195 LOC`): Editorial V6 RTL card with risk gauge, hidden-fee breakdown (`dir="ltr"` currency pills), and cancellation countdown.

## Deployment & Security
- **Privacy:** Strictly RAM-only parsing; strips 13–19 digit card numbers and passport IDs before logging or LLM calls.
- **Render & Vercel:** Zero heavy PDF/OCR native dependencies required; pure Python fallback + strict TypeScript SSR safety.
