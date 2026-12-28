# Technical Design: Telegram Super-Swarm V2 (Agents #41–#46)

## 1. Architectural Overview
To keep `telegram_service.py` thin and respect the strict `<= 200 LOC` per-module rule, all six new capabilities are organized into three decoupled layers:

1. **Domain Schemas & Pure Tools (`backend/app/tools/swarm_v2/`)**
   - `schemas.py` — Pydantic v2 contracts for all 6 agents (strict validation, sanitized text, bounded numeric ranges).
   - `sniper_tool.py` — Agent #41: parses target city/month/budget, computes true all-in fare (base + carry-on/checked bag + FX spread), detects mistake-fare drops (`>= 25%` below median), and formats HITL alert cards.
   - `gps_guide_tool.py` — Agent #42: Haversine matcher (`<= 250m`) against curated + OSM POI catalog, ephemeral per-chat cooldown cache (`dict[tuple[int, str], float]`, 30-min TTL, **never persisted to DB**), 30s Hebrew narration generator + OGG/Opus voice synthesis hook.
   - `claim_tool.py` — Agent #43: deterministic rule engine for **Israeli Aviation Services Law (חוק טיבי)** and **EU Regulation 261/2004** (delay tiers, distance bands `<=1500/2000km`, `2000–4500km`, `>4500km`, extraordinary circumstances flag) + formal bilingual Hebrew/English airline demand letter generator.
   - `shabbat_tool.py` — Agent #44: solar/candle-lighting time calculator (with curated city fallback table), walking-distance (`<= 1.8km`) Chabad/Kosher directory filter, and T-2h pre-Shabbat preparation checklist.
   - `diary_tool.py` — Agent #45: trip journal entry aggregator (photos, voice transcripts, stop metadata), daily RTL Hebrew digest builder, HTML/PDF export payload, and direct handoff to `generate_blender_city_tour_video()` (Agent #40).
   - `radar_tool.py` — Agent #46: FX mid-market vs. exchange-board spread calculator, local taxi/Uber/Bolt benchmark estimator, 3-tier traffic-light verdict (`FAIR` / `SLIGHTLY_HIGH` / `TOURIST_TRAP`), and localized polite bargaining phrase + phonetic/voice output.

2. **Persistence & Services (`backend/app/services/swarm_v2/`)**
   - `swarm_v2_store.py` — SQLAlchemy models/repository (SQLite + PostgreSQL compatible) for:
     - `sniper_watches` (chat_id, destination, max_budget_usd, active, last_price_usd, updated_at)
     - `trip_diary_entries` (chat_id, trip_id, entry_type, caption_or_transcript, city, created_at)
     - `shabbat_reminders` (chat_id, city, candle_lighting_iso, reminded_at)
     - **Explicitly excluded**: no GPS coordinate tables for Agent #42; no raw passport/PNR storage for Agent #43.
   - `swarm_v2_service.py` — Async orchestration facade bridging Vision (`gemini-3.5-flash-lite` with deterministic offline fallback), Voice (`sendVoice` OGG/Opus <= 1MB cap), Email draft generation (HITL-gated), and Agent #40 Blender 3D tour trigger.

3. **Telegram & API Integration (`backend/app/bot/` & `backend/app/api/`)**
   - `backend/app/bot/handlers/swarm_v2_handlers.py` — Handles `/sniper`, `/guide`, `/claim`, `/shabbat`, `/diary`, `/radar`, photo/voice/live-location hooks when a session mode is active, and inline callbacks (`sn_`, `gd_`, `cl_`, `sh_`, `dy_`, `rd_`).
   - `backend/app/bot/telegram_service.py` — Minimal delegation additions (routing the 6 commands + 6 callback prefixes to `swarm_v2_handlers.py`).
   - `backend/app/api/swarm_v2_routes.py` — FastAPI router mounted at `/api/v1/swarm-v2` exposing REST endpoints for frontend/Mini App parity.
   - `backend/app/mcp_server.py` — Registers 6 new MCP tools (`#21`–`#26`).

## 2. Security, Privacy & Reliability Invariants
- **Zero GPS Persistence (Agent #42)**: `lat`/`lon` from Telegram `live_location` are processed strictly in RAM and never written to SQLite/PostgreSQL or application logs.
- **Vision & Media Guards (Agents #43, #45, #46)**: Enforce magic-byte MIME verification (`JPEG`/`PNG`/`WEBP`), `5MB` upload cap, and automatic PII redaction (passport numbers, 6-char PNRs, credit card digits) before logging.
- **HITL Enforcement (Agents #41, #43)**: Neither booking locks nor airline compensation emails are ever auto-executed; both present a signed inline confirmation card (`cb_data` bound to `chat_id`).
- **Legal Disclaimer (Agent #43)**: Every `/claim` response appends a concise Hebrew/English note stating that figures are statutory estimates and not formal legal advice.
- **Offline CI Determinism**: Every Gemini/FX/OSM/Voice call gracefully falls back to deterministic local logic when API keys or network are absent.
