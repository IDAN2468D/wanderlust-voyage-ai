# Proposal: Zero-Friction Email & PDF Reservation Importer

## Why
After booking flights, hotels, and car rentals across multiple providers, travelers end up with scattered PDF confirmations and emails. Manually re-entering PNR codes, check-in times, and addresses breaks the planning flow. A Zero-Friction Reservation Importer lets Wanderlust Voyage AI parse PDF confirmations and Gmail booking emails (via Google Flow MCP) directly into a unified live trip timeline with conflict detection.

## What Changes
- Add `backend/app/tools/reservation_importer_tools.py` (`<= 200 LOC`) to extract structured flight, hotel, and activity reservations from uploaded PDFs/images or raw email text using `pypdf` + `google-genai` structured output with deterministic fallback parsers.
- Add conflict-detection logic (`detect_schedule_conflicts`) that flags overlapping bookings, impossible airport-to-hotel transfer windows, or missing hotel nights.
- Integrate optional Gmail reservation lookup via the existing Google Flow MCP bridge so users can import recent booking emails in one click.
- Expose FastAPI endpoints (`POST /api/v1/reservations/import-file`, `POST /api/v1/reservations/import-gmail`) with SSE progress streaming (`[STAGE: PARSE_DOC]`, `[STAGE: CONFLICT_CHECK]`, `[STAGE: TIMELINE_MERGE]`).
- Add `frontend/components/track-h/ReservationImportModal.tsx` (`<= 200 LOC`) with drag-and-drop PDF/email upload, Hebrew RTL conflict alerts, `DD/MM/YYYY` formatting, and one-click merge into `TripResultView.tsx` + `.ics` calendar export.

### Scope Boundaries
- **In Scope:** PDF/text/image reservation parsing, Gmail booking search via Google Flow MCP, structured Pydantic/TS normalization, schedule conflict/gap detection, SQLAlchemy persistence into `bookings`/`trips`, and RTL UI merge modal.
- **Out of Scope:** Modifying or canceling live airline/hotel PNRs with external GDS providers, or storing raw uploaded PDF binaries permanently in the database.

## Capabilities

### New Capabilities
- `auto-reservation-import`: Parse PDF confirmations and Gmail booking emails into typed reservations, detect schedule conflicts or missing nights, and merge them into a Wanderlust trip timeline.

### Modified Capabilities
- `trip-timeline`: Merge imported external bookings alongside AI-generated itinerary days with visual confirmation badges.

## Impact
- **Backend:** New tool module (`reservation_importer_tools.py`), FastAPI router, Pydantic schemas, SQLAlchemy booking persistence helper, and MCP tool registration.
- **Integrations:** Reuses Google Flow MCP Gmail tools when connected, with graceful offline/manual upload fallback.
- **Frontend:** New Zod schema (`reservationImportSchemas.ts`), Next.js proxy route, and Liquid Glass 4.0 Pro `ReservationImportModal.tsx`.
- **Localization & Currencies:** Supports Hebrew & English confirmation texts, `DD/MM/YYYY` Israeli dates, and multi-currency normalization (`USD`, `EUR`, `ILS`).
