# Proposal: Street Sign, Transit Machine & Product AR Vision Lens (Agent #49)

## Why
Agent #36 (`receipt-menu-vision-specialist`) handles restaurant menus and itemized receipts, and Agent #28 decomposes travel inspiration lookbooks. However, travelers on the ground constantly encounter three stressful visual obstacles in foreign scripts: (1) **Metro/train ticket kiosks** (e.g., Tokyo Suica/JR machines, Paris Navigo kiosks, Italian validation boxes), (2) **Street parking & ZTL/LEZ traffic signs** where misreading a rule triggers €100–€300 fines, and (3) **Supermarket/pharmacy labels** (checking kosher/gelatin/dairy/allergen ingredients or OTC medicine dosage equivalents). Agent #49 (`street_vision_lens_agent`) provides an instant, in-memory Gemini 3.5 Vision Lens via Telegram (`/lens`) and Next.js Web with step-by-step Hebrew instructions.

## What Changes
- Implement Agent #49 (`backend/app/tools/street_vision_lens_tools.py`, `<= 200 LOC`) performing strict in-memory magic-byte image validation (`JPEG/PNG/WEBP`, `<= 5MB`), PII redaction (license plates/faces/cards), auto-classification (`transit_kiosk`, `parking_ztl_sign`, `supermarket_product`, `pharmacy_label`), and structured Hebrew action guidance via `gemini-3.5-flash-lite` with deterministic offline fallback.
- Expose `POST /api/v1/vision/street-lens` in `backend/app/api/street_lens_routes.py` (`<= 160 LOC`) supporting multipart image upload and SSE stage `[STAGE: STREET_VISION_LENS]`.
- Register Agent #49 in `.agents/agents.json`, `backend/app/mcp_server.py` (`analyze_street_transit_product_photo`, MCP Tool #29), and Telegram `/lens` photo handler (`backend/app/bot/handlers/street_lens_handler.py`, `<= 150 LOC`) returning color-coded RTL verdicts (`🟢 מותר / ברור`, `🟡 שים לב`, `🔴 אזהרת קנס / אלרגן`) plus numbered button steps.
- Build `frontend/components/track-h/StreetVisionLensModal.tsx` (`<= 195 LOC`) in Editorial Luxury UI V6 (Light/Dark, RTL, mobile camera capture `capture="environment"`, step-by-step overlay cards).

### Scope Boundaries
- **In Scope:** In-memory photo analysis for transit kiosks, parking/ZTL signs, supermarket ingredients (kosher/allergen flags), and OTC pharmacy label translation (with explicit non-medical-advice disclaimer), Telegram `/lens`, MCP Tool #29, and deterministic offline mocks.
- **Out of Scope:** Persisting uploaded photos to disk/DB, live 30fps WebRTC video streaming, or formal legal/medical prescriptions.

## Capabilities

### New Capabilities
- `street-transit-vision-lens`: Instant in-memory visual decoder for foreign transit machines, parking/ZTL signs, and supermarket/pharmacy labels.

### Modified Capabilities
- `telegram-swarm-bot`: Route `/lens` photos to `street_lens_handler.py` without bloating `media_handler.py`.
- `travel-mcp-server`: Register `analyze_street_transit_product_photo` (MCP Tool #29).

## Impact
- **Backend:** New `street_lens_schemas.py`, `street_vision_lens_tools.py`, `street_lens_routes.py`, and `street_lens_handler.py` (all `<= 200 LOC`).
- **Frontend:** `streetLensSchemas.ts`, Next.js multipart proxy, and `StreetVisionLensModal.tsx` (`<= 195 LOC`, Editorial V6 RTL).
- **Privacy & Resilience:** Zero disk persistence, strict `5MB` + magic-byte MIME cap, automatic disclaimer on pharmacy/legal parking outputs, and 100% offline CI fallback.
