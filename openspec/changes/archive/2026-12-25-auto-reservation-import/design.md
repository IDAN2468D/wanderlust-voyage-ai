# Design: Zero-Friction Email & PDF Reservation Importer

## Context
Wanderlust Voyage AI already stores trips and bookings via SQLAlchemy (`backend/app/db/models.py`), connects to Google Workspace via Google Flow MCP, and exports `.ics` files via `calendar_tools.py`. See `proposal.md` for motivation and scope.

## Goals / Non-Goals

**Goals:**
- Extract structured reservation JSON reliably from heterogeneous airline/hotel PDFs and emails without brittle per-airline regexes.
- Keep PDF text extraction in-memory (no temp file leaks on Render) with strict size/MIME validation.
- Enforce `<= 200 LOC` per new module and provide deterministic fallback parsing when LLM keys or MCP tokens are unavailable.

**Non-Goals:**
- Real-time airline PNR sync via paid GDS APIs (Amadeus/Sabre).
- Automatic background inbox polling without explicit user action.

## Decisions
- **In-Memory `pypdf` + `google-genai` Structured Output:** Extract text in-memory via `io.BytesIO`, then parse into strict Pydantic `ImportedReservation` schemas, falling back to regex heuristics (flight numbers, ISO/DMY dates, PNR patterns) if `GEMINI_API_KEY` is absent. *Alternative considered:* Third-party email-parsing SaaS (AwardWallet/TripIt API) — rejected to avoid paid vendor lock-in.
- **Human-in-the-Loop Confirmation Step:** Parsed bookings are previewed in `ReservationImportModal.tsx` with conflict badges before committing to the database, preventing hallucinated dates from corrupting a live itinerary.
- **Reuse Existing `Booking` ORM Table:** Map imported reservations cleanly onto existing SQLAlchemy booking columns plus a JSON metadata field rather than introducing redundant tables.

## Risks / Trade-offs
- **Scanned image-only PDFs with no text layer** → Detect empty text extraction and route the page bytes to `google-genai` multimodal vision (reusing `vision_image_utils.py`).
- **PII in uploaded confirmations (passport/credit card digits)** → Strip sensitive token patterns before logging and never persist raw PDF bytes.
