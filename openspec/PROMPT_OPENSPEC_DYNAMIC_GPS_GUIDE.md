# Master Implementation Prompt — Dynamic Global GPS Audio Tour Guide (`/guide` V2)

> **Project:** `wanderlust-voyage-ai` (Telegram Super-Swarm V2 — Agent #42)  
> **OpenSpec Change:** `openspec/changes/dynamic-gps-audio-guide/`  
> **Branch Policy:** Feature branch only (never push directly to `main`); Conventional Commits.

---

## 1. Mission
Upgrade **Agent #42 (`Live GPS Audio Tour Guide`, `/guide`)** so that when a traveler shares their location anywhere on Earth (including cities outside the 23 curated landmarks, such as Rishon LeZion or secondary global destinations), the bot dynamically discovers the nearest real-world landmark, neighborhood, or street and delivers a **<= 80-word Hebrew voice guide (`sendVoice` OGG/Opus)** + a practical local tip — with **zero paid APIs** and **zero GPS storage or logging**.

---

## 2. Read the OpenSpec First (Source of Truth)
Before writing any code, inspect:
- `openspec/changes/dynamic-gps-audio-guide/proposal.md`
- `openspec/changes/dynamic-gps-audio-guide/design.md`
- `openspec/changes/dynamic-gps-audio-guide/specs/dynamic-gps-audio-guide/spec.md`
- `openspec/changes/dynamic-gps-audio-guide/tasks.md`

---

## 3. Target 3-Tier Discovery Architecture
Resolve `(lat, lon)` in strict priority order:

1. **Tier 1 — Curated Instant Match (`<= 250m`, `0ms`, RAM-only):**
   - Check `_POI_CATALOG` in `backend/app/tools/swarm_v2/gps_guide_tool.py`.
   - On hit: return immediately (`source="curated"`), making **zero** external HTTP calls.
2. **Tier 2 — Dynamic Wikipedia GeoSearch (`<= 1,000m`, `3.0s` timeout):**
   - Query `https://he.wikipedia.org/w/api.php` (`action=query&list=geosearch&gscoord={lat}|{lon}&gsradius=1000&gslimit=3&format=json`), then fetch `https://he.wikipedia.org/api/rest_v1/page/summary/{urlencoded_title}` (`source="wikipedia_he"`).
   - If empty, repeat on `en.wikipedia.org` (`source="wikipedia_en"`).
3. **Tier 3 — OpenStreetMap Nominatim Reverse Fallback (`zoom=16`, `3.0s` timeout):**
   - Query `https://nominatim.openstreetmap.org/reverse?lat={lat}&lon={lon}&format=jsonv2&zoom=16&addressdetails=1&accept-language=he,en` (`source="nominatim"`).
   - Extract best display name (`name` > `attraction`/`tourism`/`park`/`suburb`/`neighbourhood` > `road`) and `city`/`town`/`village`.
4. **Hebrew Narration & Voice Synthesis:**
   - Optional Gemini Flash call (`4.0s` timeout when `GEMINI_API_KEY` is set) to produce a warm 45–75 word Hebrew tour script + 1 local tip.
   - **Mandatory Deterministic Fallback:** If `GEMINI_API_KEY` is unset or times out, deterministically synthesize a clean Hebrew script (`<= 80` words) + local tip directly from the Wikipedia extract or Nominatim place context.
   - Convert to OGG/Opus (`<= 1,000,000` bytes) via existing `voice_tts_engine.py`.

---

## 4. Non-Negotiable Guardrails
- **Strict Zero-Retention GPS Privacy:**
  - `gps_guide_tool.py` and `gps_dynamic_lookup.py` MUST NEVER import `sqlalchemy`, `swarm_v2_store`, or any DB session.
  - NEVER log raw `lat`/`lon` coordinates at any log level (`DEBUG`, `INFO`, `WARNING`, `ERROR`) or inside exception messages or `caption_html`.
- **Module Size Cap (`<= 200 LOC`):**
  - Keep both `backend/app/tools/swarm_v2/gps_guide_tool.py` and `backend/app/tools/swarm_v2/gps_dynamic_lookup.py` strictly `<= 200` lines each.
- **Security & Network Hygiene:**
  - Allow-listed HTTPS hosts only (`he.wikipedia.org`, `en.wikipedia.org`, `nominatim.openstreetmap.org`).
  - Compliant `User-Agent`: `WanderlustVoyageAI/2.0 (Telegram GPS Audio Guide; zero-retention)`.
  - Short-circuit Null Island (`abs(lat) < 0.01 and abs(lon) < 0.01`) and return graceful `matched=False` on ocean/timeout/HTTP errors without raising unhandled exceptions.
- **Cooldown & Sanitization:**
  - Dynamic POI IDs (`dyn_wiki_he_{pageid}`, `dyn_wiki_en_{pageid}`, `dyn_osm_{type}_{id}`) MUST reuse the existing 30-minute RAM-only `_COOLDOWN_CACHE[(chat_id, poi_id)]`.
  - Clamp `script_he` to `<= 80` words and apply `html.escape()` to all dynamic values in `caption_html`.
- **Backwards Compatibility:**
  - Keep synchronous `match_nearby_poi(...)` backwards-compatible so every existing test in `backend/tests/test_telegram_super_swarm_v2.py` stays green.
  - Never commit `.env`, `JULES_REPORT.md`, `Microsoft/`, or `tsconfig.tsbuildinfo`.

---

## 5. Exact File-by-File Plan

1. **`backend/app/tools/swarm_v2/schemas.py`**
   - Add `GuidePoiSource = Literal["curated", "wikipedia_he", "wikipedia_en", "nominatim"]`.
   - Relax `GuidePoiMatch.distance_m` to `Field(..., ge=0, le=1000.0)` and add `source: GuidePoiSource = "curated"`.
   - Add `allow_dynamic: bool = True` to `GuideLocationRequest`.
2. **`backend/app/tools/swarm_v2/gps_dynamic_lookup.py`** *(new, `<= 200 LOC`)*
   - Implement `fetch_wikipedia_poi(...)`, `fetch_nominatim_poi(...)`, `discover_dynamic_poi_async(...)`, and `build_hebrew_narration(...)`.
3. **`backend/app/tools/swarm_v2/gps_guide_tool.py`** *(update, `<= 200 LOC`)*
   - Extract `_finalize_poi_response(...)` for shared cooldown, word clamping, TTS, and `caption_html` formatting (including live-discovery badge for dynamic hits).
   - Add `async def match_nearby_poi_async(chat_id, lat, lon, radius_m=DEFAULT_RADIUS_M, dynamic_radius_m=1000.0, now_ts=None, allow_dynamic=True) -> GuideAudioResponse`.
4. **`backend/app/services/swarm_v2/swarm_v2_service.py`**
   - Update `handle_guide_location` to `await match_nearby_poi_async(_chat_int(chat_id), float(lat), float(lon), allow_dynamic=True)`.
5. **`backend/app/api/swarm_v2_routes.py`**
   - Update `POST /api/v1/swarm-v2/guide` to `await match_nearby_poi_async(chat_id=payload.chat_id, lat=payload.lat, lon=payload.lon, allow_dynamic=payload.allow_dynamic)`.
6. **`backend/app/mcp/travel_mcp_server.py`**
   - Wire MCP tool #22 (`gps_audio_guide`) to `match_nearby_poi_async(..., allow_dynamic=True)`.
7. **`backend/tests/test_dynamic_gps_guide.py`** *(new, 100% mocked HTTP/LLM — zero live network in CI)*
   - Curated priority (0 HTTP calls within `250m`).
   - `wikipedia_he` dynamic hit (e.g., Rishon LeZion) + `<= 80` words + `html.escape()` verification.
   - `wikipedia_en` fallback when `he` is empty.
   - `nominatim` fallback when both Wikipedia tiers are empty.
   - Graceful miss on `(0.0, 0.0)` and simulated timeout/500 with zero `lat`/`lon` in captured logs.
   - 30-min RAM cooldown for dynamic `poi_id` (same chat skipped, other chat allowed, expired allowed).
   - Static AST import audit verifying zero `sqlalchemy`/`swarm_v2_store` imports in both guide modules.

---

## 6. Verification & Definition of Done
Run and confirm all pass before committing:

```powershell
# 1. Run unit & regression tests
pytest backend/tests/test_dynamic_gps_guide.py backend/tests/test_telegram_super_swarm_v2.py -q

# 2. Verify <= 200 LOC module cap
(Get-Content backend/app/tools/swarm_v2/gps_guide_tool.py).Count
(Get-Content backend/app/tools/swarm_v2/gps_dynamic_lookup.py).Count

# 3. Rebuild and roll out to local Kubernetes
.\k8s\deploy-docker-k8s.ps1
```

Finally, verify live in Telegram: send `/guide on` and share your current location in Rishon LeZion — confirm you receive a dynamic Hebrew audio guide (`sendVoice`) + local tip.
