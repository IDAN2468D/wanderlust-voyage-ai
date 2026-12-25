# reel-to-itinerary Specification

## Purpose

TBD - created by archiving change reel-to-itinerary. Update Purpose after archive.

## Requirements

### Requirement: Short-Form Video POI Extraction
The system SHALL accept a public TikTok, Instagram Reel, or YouTube Short URL (or video metadata/transcript payload) via `POST /api/v1/reel-to-itinerary/extract`, validate the input with strict Pydantic schemas (`ReelExtractRequest` / `ReelExtractResponse`), and extract deduplicated points of interest grouped by city.

#### Scenario: Successful Reel extraction with live SSE progress
- **WHEN** a user submits a valid public Reel/TikTok/Short URL with optional `hotel_address`, `currency` (`USD`, `EUR`, or `ILS`), and `locale` (`he` or `en`)
- **THEN** the backend streams SSE stage events (`[STAGE: REEL_EXTRACT]`, `[STAGE: GEOCODE_PLACES]`, `[STAGE: ROUTE_OPTIMIZE]`) and returns a typed `ReelExtractResponse` containing city-grouped POIs, coordinates, estimated visit durations, and localized cost estimates.

#### Scenario: Graceful fallback when external metadata or geocoding fails
- **WHEN** the upstream video platform blocks metadata fetch or OSM Nominatim times out (5s limit) on Render
- **THEN** the tool falls back deterministically to curated city POI data without raising HTTP 500 and sets `fallback_used: true` in the response metadata.

### Requirement: Walking Route Optimization and KML Export
The system SHALL order extracted POIs into a timed walking route that minimizes total walking distance (starting from `hotel_address` when provided) and SHALL export valid KML via `POST /api/v1/reel-to-itinerary/export-kml`.

#### Scenario: Route ordering eliminates zigzagging
- **WHEN** 3 or more geocoded stops are extracted for the same city
- **THEN** the optimizer sequences the stops using nearest-neighbor + 2-opt refinement, assigns meal-aware time slots formatted as `DD/MM/YYYY` + `HH:MM`, and returns total walking distance in kilometers.

#### Scenario: KML export for Google My Maps
- **WHEN** the user requests KML export for an extracted itinerary
- **THEN** the API returns `application/vnd.google-earth.kml+xml` containing `<Placemark>` coordinates and a `<LineString>` walking path.

### Requirement: Telegram Reel Forwarding
The Telegram bot SHALL detect TikTok, Instagram Reel, and YouTube Short links sent by a user and return a formatted Hebrew/English itinerary summary with Google Maps links and a `.kml` file attachment.

#### Scenario: User forwards an Instagram Reel to the Telegram bot
- **WHEN** a Telegram message contains a supported Reel/TikTok/Short URL
- **THEN** `media_handler.py` invokes the Reel-to-Itinerary pipeline, sends typing feedback, replies with the ordered stops and Google Maps links, and attaches the generated `.kml` document.
