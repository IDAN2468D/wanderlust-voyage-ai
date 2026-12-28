# Specification: Dynamic Global GPS Audio Tour Guide (`/guide` V2)

## Capability: `dynamic-gps-audio-guide`

### Requirement 1: Three-Tier POI Discovery Cascade
The system MUST resolve incoming `(lat, lon)` coordinates through a strict priority cascade:
1. Curated local catalog (`_POI_CATALOG`, radius `<= 250m`).
2. Dynamic Hebrew Wikipedia GeoSearch (`he.wikipedia.org`, radius `<= 1,000m`).
3. Dynamic English Wikipedia GeoSearch (`en.wikipedia.org`, radius `<= 1,000m`).
4. Dynamic OpenStreetMap Nominatim reverse geocode (`nominatim.openstreetmap.org`, `zoom=16`).

#### Scenario 1.1: Curated Landmark Hit Takes Priority
- **Given** `/guide on` is active for `chat_id=101`
- **When** the user shares coordinates within `250m` of a curated POI (e.g., `32.0780, 34.7742` — Dizengoff Square)
- **Then** the system MUST return `matched=True`, `poi.source="curated"`, `poi.distance_m <= 250.0`
- **And** MUST NOT make any external HTTP requests to Wikipedia or Nominatim.

#### Scenario 1.2: Dynamic Hebrew Wikipedia Discovery (e.g., Rishon LeZion)
- **Given** `/guide on` is active for `chat_id=102`
- **And** no curated POI exists within `250m` of the shared location
- **When** the user shares coordinates in Rishon LeZion and `he.wikipedia.org` GeoSearch returns a nearby landmark within `1,000m`
- **Then** the system MUST fetch its summary extract, generate a Hebrew script (`<= 80` words) and local tip
- **And** return `matched=True`, `poi.source="wikipedia_he"`, `poi.distance_m <= 1000.0`, and synthesize OGG voice bytes (`<= 1,000,000` bytes).

#### Scenario 1.3: English Wikipedia Fallback
- **Given** no curated POI exists within `250m` and `he.wikipedia.org` returns zero GeoSearch results
- **When** `en.wikipedia.org` GeoSearch returns a landmark within `1,000m`
- **Then** the system MUST return `matched=True`, `poi.source="wikipedia_en"` with a valid Hebrew narration (`<= 80` words) and local tip.

#### Scenario 1.4: OpenStreetMap Nominatim Neighborhood Fallback
- **Given** curated catalog, Hebrew Wikipedia, and English Wikipedia all return zero results
- **When** Nominatim reverse geocoding returns a valid neighborhood, park, or street in a city
- **Then** the system MUST return `matched=True`, `poi.source="nominatim"` with a Hebrew script introducing the neighborhood/place and a practical local tip.

#### Scenario 1.5: True Miss / Ocean / Provider Outage Graceful Handling
- **Given** the user shares coordinates in the open ocean (e.g., `0.0, 0.0`) OR all external providers time out (`> 3.0s`) or fail
- **When** `match_nearby_poi_async` executes
- **Then** the system MUST NOT raise an unhandled exception
- **And** MUST return `matched=False`, `cooldown_skipped=False`, with a clean Hebrew message confirming no POI was found and no location was stored.

---

### Requirement 2: Strict Zero-Retention GPS Privacy Invariant
The system MUST treat all GPS coordinates as strictly ephemeral in-memory values.

#### Scenario 2.1: No Database Imports or Writes
- **Given** `gps_guide_tool.py` and `gps_dynamic_lookup.py`
- **When** inspected statically or executed during a dynamic match
- **Then** neither module MUST import `sqlalchemy`, `swarm_v2_store`, or any database session
- **And** zero database writes MUST occur during `/guide` location handling.

#### Scenario 2.2: No Coordinate Leakage in Logs or Captions
- **Given** any location lookup (hit, miss, timeout, or HTTP error)
- **When** processing `(lat, lon)`
- **Then** raw `lat` and `lon` values MUST NEVER appear in application logs, exception messages, or `caption_html`.

---

### Requirement 3: Ephemeral 30-Minute Cooldown for Dynamic POIs
The system MUST prevent repetitive voice spam when walking near the same dynamically discovered place.

#### Scenario 3.1: Repeat Dynamic POI Within 30 Minutes
- **Given** `chat_id=201` just received a dynamic guide for `poi_id="dyn_wiki_he_12345"` at `t=1000`
- **When** the same `chat_id=201` shares a nearby location resolving to `"dyn_wiki_he_12345"` at `t=1600` (`< 1800s`)
- **Then** the system MUST return `matched=True`, `cooldown_skipped=True`, and MUST NOT re-synthesize TTS audio.

#### Scenario 3.2: Different User or Expired Cooldown
- **Given** `chat_id=201` is on cooldown for `"dyn_wiki_he_12345"` at `t=1600`
- **When** `chat_id=202` shares the same location at `t=1600`, OR `chat_id=201` shares it at `t=2800` (`>= 1800s`)
- **Then** the system MUST return `matched=True`, `cooldown_skipped=False` and deliver the voice guide.

---

### Requirement 4: Narration Quality, Length Cap & Resilience
#### Scenario 4.1: Word Cap & HTML Escaping
- **Given** any dynamic place name, city, or Wikipedia extract containing HTML special characters (`<`, `>`, `&`) or >200 words
- **When** building `GuideAudioResponse`
- **Then** `word_count <= 80`, `len(script_he.split()) <= 80`, and all dynamic fields in `caption_html` MUST be `html.escape()`-sanitized.

#### Scenario 4.2: Deterministic Offline Fallback Without Gemini Key
- **Given** `GEMINI_API_KEY` is unset or the Gemini API times out (`> 4.0s`)
- **When** `build_hebrew_narration` runs on a dynamic POI
- **Then** it MUST deterministically produce a non-empty Hebrew `script_he` (`<= 80` words) and non-empty `tip` without failing.
