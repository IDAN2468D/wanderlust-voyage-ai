# offline-pwa-trip-vault Specification

## Purpose
Enable reliable zero-internet access to critical trip data (itinerary, booking codes, emergency numbers, currency cheat sheet, and bilingual Local-Script Taxi Cards) via a signed Offline Survival Pack synced to browser IndexedDB and PWA cache.

## ADDED Requirements

### Requirement: Signed Offline Survival Pack Compilation
The system SHALL generate a deterministic, SHA-256 checksummed `OfflineSurvivalPack` via `POST /api/v1/trips/offline-pack` containing trip dates (`DD/MM/YYYY`), hotel & flight confirmation references, local emergency numbers (police, medical, Israeli embassy), a quick currency conversion table (`ILS/USD/EUR` to local currency), and at least one Local-Script Taxi Card.

#### Scenario: Traveler generates an Offline Survival Pack for Tokyo
- **WHEN** a user triggers `POST /api/v1/trips/offline-pack` for a Tokyo itinerary with hotel address and confirmation code
- **THEN** the response returns `schema_version: "1.0"`, a valid `sha256_checksum`, Japanese + Hebrew Taxi Card text (`"このホテルまでお願いします"` + hotel address), emergency numbers (`110`, `119`, Israeli Embassy Tokyo), and streams `[STAGE: OFFLINE_VAULT]`.

### Requirement: Client-Side IndexedDB Sync & Zero-Network Rendering
The frontend SHALL persist the downloaded `OfflineSurvivalPack` in IndexedDB (falling back to `localStorage` if IndexedDB is blocked), verify its `sha256_checksum` or schema version on load, and render the complete `OfflineVaultDrawer` even when `navigator.onLine === false`.

#### Scenario: Traveler opens the vault in Airplane Mode
- **WHEN** the browser is offline (`navigator.onLine === false`) and the user opens `OfflineVaultDrawer`
- **THEN** the UI loads the cached pack from IndexedDB without network errors, shows an RTL "מצב אופליין פעיל" badge, and allows opening the fullscreen high-contrast Taxi Card.

### Requirement: Privacy & Minimal Footprint
The system SHALL never include raw passport numbers, payment card details, or auth tokens inside the `OfflineSurvivalPack` payload, and SHALL keep each pack compact (`<= 256 KB`).

#### Scenario: Pack size and PII hygiene validation
- **WHEN** `build_offline_survival_pack` runs in tests or production
- **THEN** the serialized JSON is `<= 256 KB`, omits any sensitive credential fields, and works identically in Render offline fallback mode.
