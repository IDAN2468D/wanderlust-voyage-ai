# auto-reservation-import Specification

## Purpose

TBD - created by archiving change auto-reservation-import. Update Purpose after archive.

## Requirements

### Requirement: Structured Reservation Parsing from PDF and Email Text
The system SHALL accept an uploaded PDF confirmation (max 5 MB) or pasted/MCP-fetched email content and extract typed `ImportedReservation` records (type: `flight` | `hotel` | `activity` | `transfer`, confirmation code, start/end timestamps, location, and cost in `USD`/`EUR`/`ILS`).

#### Scenario: Upload flight and hotel PDF confirmation
- **WHEN** a user uploads a booking confirmation PDF via `POST /api/v1/reservations/import-file`
- **THEN** the backend streams SSE events (`[STAGE: PARSE_DOC]`, `[STAGE: CONFLICT_CHECK]`, `[STAGE: TIMELINE_MERGE]`) and returns a validated `ReservationImportResponse` with extracted bookings and zero unhandled exceptions.

#### Scenario: Gmail reservation discovery via Google Flow MCP
- **WHEN** a user triggers `POST /api/v1/reservations/import-gmail` with an optional destination or date range
- **THEN** the backend queries matching booking confirmation emails via Google Flow MCP (or returns a clean fallback sample when MCP credentials are absent in local/Render environments) and normalizes them into the same `ImportedReservation` schema.

### Requirement: Schedule Conflict and Missing-Night Detection
The system SHALL analyze imported reservations against each other and against an existing trip itinerary to detect timing overlaps, tight layovers (< 90 minutes), and uncovered overnight gaps.

#### Scenario: Flight arrival conflicts with hotel check-in date
- **WHEN** an imported flight lands after the booked hotel check-in date or leaves an uncovered night between two hotels
- **THEN** the response includes a typed `ScheduleConflict` entry with severity (`warning` | `critical`), localized Hebrew/English message, and dates formatted as `DD/MM/YYYY`.

### Requirement: Merge into Trip Timeline and Persistence
The system SHALL allow the user to confirm and persist parsed reservations into SQLAlchemy `bookings` linked to a `trip_id` without overwriting existing AI-planned activities.

#### Scenario: Confirmed import persists and updates UI timeline
- **WHEN** the user reviews parsed items in `ReservationImportModal.tsx` and clicks confirm
- **THEN** the bookings are saved to PostgreSQL/SQLite, appear with a verified badge in `TripResultView.tsx`, and can be exported immediately as `.ics`.
