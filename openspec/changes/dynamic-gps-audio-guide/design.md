# Design: Dynamic Global GPS Audio Tour Guide (`/guide` V2)

## 1. Architecture Overview

```text
Telegram Live/Selected Location (lat, lon)
   │
   ▼
handle_swarm_v2_location (swarm_v2_handlers.py)
   │
   ▼
handle_guide_location (swarm_v2_service.py)
   │
   ├──► Tier 1: match_curated_poi(lat, lon, radius_m=250.0) [RAM, 0ms]
   │       └─ hit ──► Cooldown check (30 min RAM) ──► OGG TTS ──► sendVoice
   │
   └──► miss & allow_dynamic=True:
           │
           ▼
        discover_dynamic_poi(lat, lon, radius_m=1000.0) [gps_dynamic_lookup.py]
           ├──► Tier 2a: he.wikipedia.org GeoSearch (gsradius<=1000, gslimit=3)
           │       └─ hit ──► REST summary (/api/rest_v1/page/summary/{title})
           ├──► Tier 2b: en.wikipedia.org GeoSearch (fallback if he empty)
           │       └─ hit ──► REST summary
           └──► Tier 3:  nominatim.openstreetmap.org/reverse (zoom=16, he,en)
                   └─ hit ──► neighborhood / attraction / road + city
           │
           ▼
        build_hebrew_narration(place_name, city, extract, source)
           ├──► Gemini Flash (optional, 4.0s timeout, strict 80-word Hebrew JSON/text)
           └──► Deterministic fallback (clean Hebrew template from extract/city)
           │
           ▼
        Cooldown check on (chat_id, dynamic_poi_id) [30 min RAM]
           │
           ▼
        synthesize_guide_voice(script_he, "he-IL") [<= 1 MB OGG]
           │
           ▼
        GuideAudioResponse + sendVoice (fallback to sendMessage if TTS empty)
```

## 2. Schema Updates (`backend/app/tools/swarm_v2/schemas.py`)
Update `GuidePoiMatch` while keeping all existing fields backwards-compatible:
```python
GuidePoiSource = Literal["curated", "wikipedia_he", "wikipedia_en", "nominatim"]

class GuidePoiMatch(_SwarmBase):
    poi_id: str
    name: str
    city: str
    distance_m: float = Field(..., ge=0, le=1000.0)
    tip: str = ""
    source: GuidePoiSource = "curated"
```
Update `GuideLocationRequest` with an optional toggle (defaults to `True`):
```python
class GuideLocationRequest(_SwarmBase):
    chat_id: int
    lat: float = Field(..., ge=-90.0, le=90.0)
    lon: float = Field(..., ge=-180.0, le=180.0)
    city_hint: Optional[ShortStr] = Field(default=None, max_length=120)
    language: Literal["he", "en"] = "he"
    allow_dynamic: bool = True
```

## 3. New Module: `backend/app/tools/swarm_v2/gps_dynamic_lookup.py` (`<= 200 LOC`)
### Key Responsibilities
1. **Strict Privacy & Security:**
   - Never import `logging` to log coordinates; any caught exception is swallowed or emits a static message (`"dynamic_poi_lookup_unavailable"`) with **zero** `lat`/`lon` or URL query strings.
   - Strict allow-listed HTTPS hosts only (`he.wikipedia.org`, `en.wikipedia.org`, `nominatim.openstreetmap.org`) — prevents SSRF.
   - Mandatory descriptive `User-Agent`: `WanderlustVoyageAI/2.0 (Telegram GPS Audio Guide; zero-retention)` (required by Wikimedia & Nominatim usage policies).
   - Strict HTTP timeouts: `3.0s` per external lookup, `4.0s` for optional Gemini narration; total dynamic budget `<= 7.0s`.
   - Short-circuit obvious uninhabited/sentinel points (e.g., `abs(lat) < 0.01 and abs(lon) < 0.01` Null Island) or ocean misses where all tiers return empty -> returns `None`.
2. **Dynamic POI ID & Cooldown Key:**
   - Stable normalized ID: `dyn_wiki_he_{pageid}`, `dyn_wiki_en_{pageid}`, or `dyn_osm_{osm_type}_{osm_id}` (fallback `dyn_place_{slug}`).
   - Feeds directly into existing `_COOLDOWN_CACHE[(chat_id, poi_id)]` with `COOLDOWN_SECONDS = 1800` (30 min, RAM-only).
3. **Wikipedia GeoSearch Query:**
   - `GET https://{lang}.wikipedia.org/w/api.php` with params:
     `action=query&list=geosearch&gscoord={lat}|{lon}&gsradius={int(radius_m)}&gslimit=3&format=json`
   - Picks closest result (`dist`), then fetches `GET https://{lang}.wikipedia.org/api/rest_v1/page/summary/{urlencoded_title}` for clean `extract` and `description`.
4. **Nominatim Reverse Fallback:**
   - `GET https://nominatim.openstreetmap.org/reverse` with params:
     `lat={lat}&lon={lon}&format=jsonv2&zoom=16&addressdetails=1&accept-language=he,en`
   - Rejects empty/ocean responses (`"error": "Unable to geocode"`).
   - Extracts best display name (`name` > `attraction`/`tourism`/`park`/`suburb`/`neighbourhood` > `road`) and `city`/`town`/`village`.
5. **Hebrew Narration Builder (`build_hebrew_narration`):**
   - If `GEMINI_API_KEY` is set and `enable_llm=True`: prompts Gemini (`gemini-2.0-flash` or configured model, `4.0s` timeout) to output 2 lines: a warm 45–75 word Hebrew spoken tour script + 1 practical local tip.
   - Deterministic fallback (always available offline/without key/on timeout):
     - From `wikipedia_he`: cleans parenthetical clutter from `extract`, clamps to `<= 80` words, adds a clean Hebrew walking/photo tip.
     - From `wikipedia_en` / `nominatim`: builds a crisp natural Hebrew intro naming the place, city, and distance + local exploration tip.
   - All strings passed through `_clamp_words(..., MAX_SCRIPT_WORDS)` and `html.escape(...)` before composing `caption_html`.

## 4. Integration Points
- **`gps_guide_tool.py`:**
  - Keep `match_nearby_poi(chat_id, lat, lon, radius_m=DEFAULT_RADIUS_M, now_ts=None, allow_dynamic=False)` synchronous and 100% backwards-compatible by default for existing sync callers/tests, OR add `match_nearby_poi_async(..., allow_dynamic=True)` (preferred — avoids blocking FastAPI/Telegram async event loops on HTTP calls!).
  - `match_nearby_poi` stays synchronous for Tier 1 + optional sync fallback, while `match_nearby_poi_async` runs Tier 1 instantly and awaits `discover_dynamic_poi_async` on miss.
- **`swarm_v2_service.py`:**
  - `handle_guide_location(chat_id, lat, lon)` calls `await match_nearby_poi_async(_chat_int(chat_id), float(lat), float(lon), allow_dynamic=True)`.
- **`swarm_v2_routes.py`:**
  - `POST /api/v1/swarm-v2/guide` calls `await match_nearby_poi_async(chat_id=payload.chat_id, lat=payload.lat, lon=payload.lon, allow_dynamic=payload.allow_dynamic)`.
- **`travel_mcp_server.py`:**
  - MCP tool #22 (`gps_audio_guide`) calls `await match_nearby_poi_async(...)` (or sync wrapper) with `allow_dynamic=True`.

## 5. Caption Format (Telegram HTML)
- Curated hit: unchanged (`🎧 <b>{name}</b> — {city} (~{dist} מ')`).
- Dynamic hit: includes subtle source badge so the traveler knows it was discovered live:
  ```html
  🎧 <b>{name}</b> — {city} (~{dist} מ')
  ☕📸 <b>טיפ מקומי:</b> {tip}
  🌍 <i>זוהה בזמן אמת ({source_label}) · המיקום מעובד בזיכרון בלבד ואינו נשמר.</i>
  ```
- True miss (e.g., middle of the ocean or all providers unreachable):
  ```html
  לא נמצאה נקודת עניין בטווח 1,000 מטר. המיקום אינו נשמר במערכת.
  ```
