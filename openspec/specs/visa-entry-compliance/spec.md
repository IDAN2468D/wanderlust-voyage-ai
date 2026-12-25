# visa-entry-compliance Specification

## Purpose

TBD - created by archiving change visa-entry-compliance. Update Purpose after archive.

## Requirements

### Requirement: Passport Validity and 6-Month Rule Verification
The system SHALL evaluate a traveler's `passport_expiry_date` against the trip's `return_date` (and `departure_date`) according to each destination country's validity rule (e.g., 6 months beyond return, 3 months beyond Schengen departure, or valid for stay).

#### Scenario: Passport expires within 6 months of return for a strict destination
- **WHEN** a traveler with an Israeli passport (`IL`) plans a trip to Thailand or UAE with a passport expiring 4 months after `return_date`
- **THEN** `POST /api/v1/compliance/visa-check` returns `status: "passport_invalid"`, `severity: "critical"`, exact required minimum expiry date formatted as `DD/MM/YYYY`, and a clear Hebrew/English renewal warning.

### Requirement: Visa, ETA, ESTA, and ETIAS Determination per Nationality
The system SHALL classify each destination leg in a trip (`visa_free`, `eta_required`, `evisa_required`, `visa_required`) based on `passport_nationality` (supporting dual-passport selection to pick the best passport), returning processing lead time, official government URL, and estimated government fee in `USD`, `EUR`, and `ILS`.

#### Scenario: Israeli passport traveler planning a multi-city Europe + US trip
- **WHEN** the user runs a compliance check for `IL` passport visiting France (Schengen) and the United States
- **THEN** the response flags `ESTA` for the US and `ETIAS` / Schengen rules for France, includes fee estimates converted to `ILS (₪)`, and streams `[STAGE: VISA_COMPLIANCE]` during orchestrator execution.

#### Scenario: Offline / Render fallback reliability
- **WHEN** external enrichment is unavailable or disabled
- **THEN** `visa_compliance_tools.py` serves deterministic results from the built-in versioned ruleset with `last_verified_date` and an explicit informational disclaimer without failing.

### Requirement: Privacy-First Input Handling and Telegram `/visa` Command
The system SHALL never require or persist passport numbers, and SHALL expose `/visa <destination>` in the Telegram bot returning a concise Hebrew/English compliance card.

#### Scenario: User sends `/visa Japan` in Telegram
- **WHEN** a Telegram user sends `/visa Japan` (or `/visa יפן`)
- **THEN** the bot replies with the entry rule for Israeli passports by default, passport validity requirement, lead time, and official portal link.
