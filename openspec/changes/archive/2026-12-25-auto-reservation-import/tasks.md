# Tasks: Zero-Friction Email & PDF Reservation Importer

## 1. Backend Schemas & Parser Engine
- [x] 1.1 Define Pydantic models (`ImportedReservation`, `ScheduleConflict`, `ReservationImportResponse`, `ConfirmImportRequest`) in a modular schema file (`<= 200 LOC`).
- [x] 1.2 Implement `backend/app/tools/reservation_importer_tools.py` (`<= 200 LOC`) with in-memory `pypdf` extraction, `google-genai` structured parsing, regex fallback parser, and `detect_schedule_conflicts`.
- [x] 1.3 Add Gmail booking search adapter using Google Flow MCP with graceful fallback when MCP is unconfigured.

## 2. FastAPI Endpoints & Persistence
- [x] 2.1 Expose `POST /api/v1/reservations/import-file` (multipart PDF/text with 5 MB cap + SSE stages), `POST /api/v1/reservations/import-gmail`, and `POST /api/v1/reservations/confirm` in a dedicated FastAPI router.
- [x] 2.2 Persist confirmed reservations into SQLAlchemy `bookings` linked to `trip_id` and register `import_travel_reservations` in `backend/app/mcp/travel_mcp_server.py`.

## 3. Frontend Liquid Glass UI (RTL)
- [x] 3.1 Create Zod validators and TypeScript interfaces in `frontend/lib/validators/reservationImportSchemas.ts`.
- [x] 3.2 Add Next.js proxy route `frontend/app/api/reservations/import/route.ts`.
- [x] 3.3 Build `frontend/components/track-h/ReservationImportModal.tsx` (`<= 200 LOC`) with drag-and-drop upload, live SSE progress, RTL conflict alert cards (`DD/MM/YYYY`, `USD/EUR/ILS`), and one-click timeline merge.

## 4. Verification & Hygiene
- [x] 4.1 Add `backend/tests/test_reservation_importer.py` testing PDF parsing, regex fallback, missing-night/overlap conflict detection, and DB persistence.
- [x] 4.2 Run `pytest`, `flake8`, `<= 200 LOC` check, `npx tsc --noEmit`, and `npm run build` in `frontend/`.
