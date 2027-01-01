# Design: Smart Duty-Free, VAT Refund & Customs Threshold Tracker (Agent #52)

## Architecture & Modularity (`<= 200 LOC` per File)
1. `backend/app/api/vat_tracker_schemas.py` (`<= 115 LOC`): Strict Pydantic v2 models.
2. `backend/app/tools/vat_rules_data.py` (`<= 160 LOC`): Versioned VAT thresholds, standard VAT rates, net-refund factors (post-operator commission), and offline FX fallback rates for top 20 destinations.
3. `backend/app/tools/duty_free_vat_tools.py` (`<= 200 LOC`): Per-receipt VAT math, `$200/traveler` Israeli Customs channel classifier (`GREEN_CHANNEL_SAFE <= 80%`, `APPROACHING_LIMIT 81-100%`, `RED_CHANNEL_DECLARE > 100%`), and airport checklist generator.
4. `backend/app/api/vat_tracker_routes.py` (`<= 150 LOC`): FastAPI router at `/api/v1/shopping/vat-tracker/*`.
5. `backend/app/bot/handlers/vat_tracker_handler.py` (`<= 145 LOC`): Telegram `/vat` summary command + callback hook from `/receipt` Vision cards.
6. `frontend/components/track-h/DutyFreeVatTrackerCard.tsx` (`<= 195 LOC`): Editorial V6 RTL card with `$200` customs progress bar, VAT refund total in `₪`, and expandable airport checklist.

## Deployment & Privacy
- **Privacy:** Zero passport numbers, payment card digits, or raw receipt images stored in the VAT ledger.
- **Render & Vercel:** Zero external heavy libraries; 100% offline fallback; clean SSR/TypeScript parity.
