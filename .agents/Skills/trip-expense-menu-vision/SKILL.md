---
name: trip-expense-menu-vision
description: 'Translates foreign menus with allergen and kosher-risk flags, parses itemized receipts (DD/MM/YYYY) into ILS/USD/EUR totals, and pushes expenses to Live Group Trip Room purely in memory (Agent #36).'
license: MIT
---

# Multimodal Receipt & Menu Vision Scanner (Agent #36)

## Protocol Flow
1. Accept image uploads (`<= 8 MB`, JPEG/PNG/WebP verified by magic bytes) purely in memory via `POST /api/v1/vision/scan-menu-receipt` (`multipart/form-data` or base64 JSON). **Never write raw user images to disk.**
2. **`menu` mode:** Translate foreign dishes into Hebrew/English, flag allergens (`gluten`, `nuts`, `dairy`, `shellfish`, etc.), classify kosher compatibility (`kosher_friendly`, `dairy_meat_mix`, `non_kosher_ingredient`, `verify_locally`), and convert prices to `ILS (₪)`, `USD ($)`, and `EUR (€)`.
3. **`receipt` mode:** Extract merchant name, date (`DD/MM/YYYY`), itemized lines, subtotal, tax, tip, and grand total converted to `ILS/USD/EUR`. When `room_code` is provided, append the `ILS` expense directly to `live-group-trip-room` and emit a live room SSE update.
4. Stream `[STAGE: RECEIPT_MENU_VISION]` SSE progress when `Accept: text/event-stream` or `stream=true`.
5. Route Telegram photo captions matching `/menu`, `/receipt`, `תפריט`, or `קבלה` in `backend/app/bot/media_handler.py` directly to `scan_menu_or_receipt`.
6. Fall back cleanly to deterministic schema-valid sample fixtures (`fallback_used: true`) when `GEMINI_API_KEY` is unset or external Vision API fails.

## Security, Localization & Compliance
- **Validation:** Reject oversized (`> 8 MB`), empty, invalid base64, or spoofed MIME uploads with HTTP `400` and bilingual Hebrew/English errors.
- **Disclaimer:** Always display an informational kosher/allergen notice — never claim formal rabbinical certification.
- **BiDi & RTL:** Render Hebrew summaries and badges RTL while wrapping original foreign dish names in `dir="ltr"`, formatting receipt dates as `DD/MM/YYYY`, and displaying `₪ / $ / €` totals.

## Key Modules
- `backend/app/api/vision_scan_schemas.py` — Pydantic v2 contracts for `menu` and `receipt` modes.
- `backend/app/tools/receipt_menu_vision_tools.py` — Agent #36 Vision runner, magic-byte MIME validator, FX converter, and fallback.
- `backend/app/api/vision_scan_routes.py` — FastAPI `/api/v1/vision/scan-menu-receipt` router + group-room sync hook.
- `backend/app/bot/media_handler.py` — Telegram `/menu` & `/receipt` photo caption routing.
- `frontend/components/track-h/ReceiptMenuScannerModal.tsx` — Liquid Glass 4.0 Pro RTL scanner modal.
