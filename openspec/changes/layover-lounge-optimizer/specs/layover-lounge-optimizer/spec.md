# layover-lounge-optimizer Specification

## Purpose
Optimize airport departures from TLV and international flight layovers by matching user credit-card lounge entitlements, computing safe leave-the-airport feasibility, and generating timed layover micro-itineraries.

## ADDED Requirements

### Requirement: Privacy-First Credit Card Lounge Eligibility Matching
The system SHALL evaluate a traveler's declared card programs (program names only, never card numbers) against a versioned lounge directory for TLV and top 20 transit hubs via `POST /api/v1/layover/optimize`, returning eligible lounges, terminal locations, amenities (showers, Wi-Fi, kosher options), and guest fee estimates in `ILS`, `USD`, and `EUR`.

#### Scenario: Israeli traveler departing TLV T3 with Amex Platinum and Priority Pass
- **WHEN** a client sends `{ "airport_code": "TLV", "layover_hours": 3.0, "card_programs": ["amex_platinum", "priority_pass"] }`
- **THEN** the response lists eligible TLV Terminal 3 lounges (e.g., Dan Lounge B/C), entry rules, guest fees in `₪/$`, and streams `[STAGE: LAYOVER_LOUNGE]`.

### Requirement: Safe Leave-Airport Feasibility & Timed Micro-Itinerary
The system SHALL calculate net usable city time (`layover_minutes - immigration_buffer - transit_roundtrip - security_reentry_buffer`) and return a strict verdict (`stay_in_airport` vs. `safe_city_excursion`) plus luggage-storage guidance and a timed micro-itinerary when safe.

#### Scenario: Short 3-hour layover in Frankfurt (FRA)
- **WHEN** `layover_hours` is `3.0` at `FRA`
- **THEN** the system returns `verdict: "stay_in_airport"`, warns against exiting airside security, and recommends airside lounges/rest zones instead of city stops.

#### Scenario: Long 8-hour layover in Dubai (DXB) or Athens (ATH)
- **WHEN** `layover_hours` is `8.0` at `DXB`
- **THEN** the system returns `verdict: "safe_city_excursion"`, exact net city hours, metro transit time, luggage storage location, and a 2–3 stop timed micro-itinerary with a mandatory return-to-airport cutoff time.

### Requirement: Telegram `/lounge` Command & Deterministic Offline Fallback
The system SHALL expose `/lounge <IATA>` in the Telegram bot and serve deterministic results from `airport_lounge_data.py` with zero external API dependencies required on Render.

#### Scenario: User sends `/lounge LHR` in Telegram
- **WHEN** a Telegram user sends `/lounge LHR`
- **THEN** the bot replies in Hebrew with top London Heathrow lounges by terminal, card access tiers, and transfer tips.
