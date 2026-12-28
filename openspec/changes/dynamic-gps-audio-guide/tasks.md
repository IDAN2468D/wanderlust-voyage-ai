# Tasks: Dynamic Global GPS Audio Tour Guide (`/guide` V2)

## Phase 1 — Schema & Contracts
- [ ] **T1.1** Update `backend/app/tools/swarm_v2/schemas.py`:
  - Add `GuidePoiSource = Literal["curated", "wikipedia_he", "wikipedia_en", "nominatim"]`.
  - Relax `GuidePoiMatch.distance_m` upper bound from `le=250.0` to `le=1000.0`.
  - Add `source: GuidePoiSource = "curated"` to `GuidePoiMatch`.
  - Add `allow_dynamic: bool = True` to `GuideLocationRequest`.

## Phase 2 — Dynamic Global Lookup Module (`<= 200 LOC`)
- [ ] **T2.1** Create `backend/app/tools/swarm_v2/gps_dynamic_lookup.py` (`<= 200` lines, zero DB imports, zero GPS logging):
  - Implement `fetch_wikipedia_poi(lat, lon, lang, radius_m, client)` (GeoSearch + REST page summary, `3.0s` timeout, compliant `User-Agent`).
  - Implement `fetch_nominatim_poi(lat, lon, client)` (Nominatim reverse geocode `zoom=16`, `accept-language=he,en`, `3.0s` timeout).
  - Implement `discover_dynamic_poi_async(lat, lon, radius_m=1000.0)` chaining `wikipedia_he -> wikipedia_en -> nominatim`, short-circuiting Null Island `(0, 0)` and catching all network/parse errors silently without logging coordinates.
  - Implement `build_hebrew_narration(name, city, extract, source, distance_m)` with optional Gemini Flash (`4.0s` timeout) + deterministic Hebrew fallback (`<= 80` words + local tip).

## Phase 3 — Guide Tool & Service Integration
- [ ] **T3.1** Update `backend/app/tools/swarm_v2/gps_guide_tool.py` (`<= 200` lines):
  - Extract shared response/cooldown/caption builder helper `_finalize_poi_response(...)`.
  - Keep `match_nearby_poi(...)` 100% backwards-compatible for existing sync callers/tests.
  - Add `async def match_nearby_poi_async(chat_id, lat, lon, radius_m=DEFAULT_RADIUS_M, dynamic_radius_m=1000.0, now_ts=None, allow_dynamic=True) -> GuideAudioResponse`.
  - Include `source_label` in dynamic `caption_html` and `html.escape()` all external text.
- [ ] **T3.2** Update `backend/app/services/swarm_v2/swarm_v2_service.py`:
  - Switch `handle_guide_location` to call `await match_nearby_poi_async(..., allow_dynamic=True)`.
- [ ] **T3.3** Update `backend/app/api/swarm_v2_routes.py`:
  - Switch `POST /api/v1/swarm-v2/guide` to call `await match_nearby_poi_async(..., allow_dynamic=payload.allow_dynamic)`.
- [ ] **T3.4** Update `backend/app/mcp/travel_mcp_server.py`:
  - Ensure MCP tool #22 (`gps_audio_guide`) uses `match_nearby_poi_async` with `allow_dynamic=True`.

## Phase 4 — Tests & Verification
- [ ] **T4.1** Create `backend/tests/test_dynamic_gps_guide.py` covering:
  - Curated priority (verifies zero HTTP calls when within `250m` of curated POI).
  - `wikipedia_he` dynamic hit (e.g., Rishon LeZion coordinates) + `<= 80` words + HTML escaping.
  - `wikipedia_en` fallback when `he` returns empty.
  - `nominatim` fallback when both Wikipedia tiers return empty.
  - Graceful miss on `(0.0, 0.0)` and on simulated HTTP timeout/500 (no exception, no `lat`/`lon` in logs).
  - 30-minute RAM cooldown for dynamic `poi_id` (same chat skipped, different chat allowed, expired allowed).
  - Static AST/import privacy check ensuring `gps_dynamic_lookup.py` and `gps_guide_tool.py` never import `sqlalchemy` or `swarm_v2_store`.
- [ ] **T4.2** Run full backend test suite:
  - `pytest backend/tests/test_dynamic_gps_guide.py backend/tests/test_telegram_super_swarm_v2.py -q`
- [ ] **T4.3** Verify line counts (`<= 200 LOC` for both `gps_guide_tool.py` and `gps_dynamic_lookup.py`).
- [ ] **T4.4** Rebuild & deploy to local Kubernetes (`.\k8s\deploy-docker-k8s.ps1`) and test `/guide on` + Rishon LeZion location in Telegram.
