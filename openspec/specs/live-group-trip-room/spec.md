# live-group-trip-room Specification

## Purpose

TBD - created by archiving change live-group-trip-room. Update Purpose after archive.

## Requirements

### Requirement: Shareable Zero-Signup Guest Room Access
The system SHALL allow an authenticated trip owner to generate a revocable share token via `POST /api/v1/rooms` and SHALL allow companions to open `GET /api/v1/rooms/{token}` and submit actions using only a guest display name without creating an account.

#### Scenario: Companion joins room via share link without signup
- **WHEN** a companion opens `/room/{token}` and enters a display name (e.g., "דני")
- **THEN** the system returns the full trip itinerary, current votes, shared packing checklist, and activity feed without requiring login or JWT credentials.

#### Scenario: Owner revokes a share link
- **WHEN** the trip owner calls `DELETE /api/v1/rooms/{token}`
- **THEN** subsequent guest requests to that token receive HTTP 404/410 and cannot mutate votes or packing items.

### Requirement: Real-Time SSE Activity Feed and Shared Packing Checklist
The system SHALL broadcast room mutations (votes, suggested stops, packing item toggles, and expense-split updates) over `GET /api/v1/rooms/{token}/events` (SSE) and persist each event in `RoomActivityEventModel`.

#### Scenario: Companion votes on a stop or checks off a packing item
- **WHEN** a guest submits a vote (`POST /api/v1/rooms/{token}/vote`) or toggles a packing item (`PATCH /api/v1/rooms/{token}/packing/{item_id}`)
- **THEN** the backend persists the change, appends a timestamped `RoomActivityEvent` (`DD/MM/YYYY HH:MM`), and pushes an SSE event to all connected clients within 1 second (with clean polling fallback if SSE disconnects on Render).

### Requirement: Per-Person Split Visibility in Multi-Currency
The system SHALL compute and display per-person trip cost estimates inside the room in `USD ($)`, `EUR (€)`, or `ILS (₪)` using the unified Frankfurter FX helper with offline fallback.

#### Scenario: Room switches display currency to ILS
- **WHEN** a guest toggles the room currency selector from `USD` to `ILS`
- **THEN** all per-person split amounts update consistently without mutating the underlying trip record.
