# Implementation Tasks: Telegram Super-Swarm V2

## Phase 1: Contracts & Storage (<= 200 LOC per file)
- [ ] Create `backend/app/tools/swarm_v2/__init__.py` and `backend/app/tools/swarm_v2/schemas.py` with Pydantic v2 request/response models for Agents #41–#46.
- [ ] Create `backend/app/services/swarm_v2/swarm_v2_store.py` (SQLite/PostgreSQL persistence for `sniper_watches`, `trip_diary_entries`, `shabbat_reminders` — zero GPS/PNR persistence).

## Phase 2: Six Agent Tool Engines (<= 200 LOC per file)
- [ ] Implement `backend/app/tools/swarm_v2/sniper_tool.py` (Agent #41: `/sniper` parser, all-in baggage/FX math, mistake-fare detector).
- [ ] Implement `backend/app/tools/swarm_v2/gps_guide_tool.py` (Agent #42: Haversine `<=250m` POI matcher, 30-min ephemeral cooldown, 30s Hebrew narration + voice hook).
- [ ] Implement `backend/app/tools/swarm_v2/claim_tool.py` (Agent #43: Israeli Aviation Law / חוק טיבי & EU261 calculator + bilingual claim letter + disclaimer).
- [ ] Implement `backend/app/tools/swarm_v2/shabbat_tool.py` (Agent #44: candle-lighting/Havdalah calculator, walking-distance Chabad/Kosher filter, T-2h checklist).
- [ ] Implement `backend/app/tools/swarm_v2/diary_tool.py` (Agent #45: daily RTL summary builder, HTML/PDF journal export, Agent #40 Blender 3D tour handoff).
- [ ] Implement `backend/app/tools/swarm_v2/radar_tool.py` (Agent #46: FX spread & taxi benchmark analyzer, 3-tier verdict, local bargaining phrase + voice trigger).

## Phase 3: Orchestration, Telegram Handlers, API & MCP
- [ ] Implement `backend/app/services/swarm_v2/swarm_v2_service.py` bridging Vision, Voice (`sendVoice`), HITL email drafts, and Blender 3D Worker.
- [ ] Implement `backend/app/bot/handlers/swarm_v2_handlers.py` handling `/sniper`, `/guide`, `/claim`, `/shabbat`, `/diary`, `/radar` and callbacks `sn_`, `gd_`, `cl_`, `sh_`, `dy_`, `rd_`.
- [ ] Wire thin delegation into `backend/app/bot/telegram_service.py` and update `/help` command catalog.
- [ ] Create `backend/app/api/swarm_v2_routes.py` and mount `/api/v1/swarm-v2` in `backend/app/main.py`.
- [ ] Register MCP tools `#21`–`#26` in `backend/app/mcp_server.py`.

## Phase 4: Verification & Git Hygiene
- [ ] Create `backend/tests/test_telegram_super_swarm_v2.py` with >= 18 deterministic tests (all 6 agents, zero-GPS-persistence assertion, PII redaction, 5MB magic-byte guard, cross-chat HITL rejection, MCP & FastAPI endpoints).
- [ ] Run `cd backend && pytest` and verify all existing + new tests pass (`0 failed`).
- [ ] Verify every new module is `<= 200 LOC` and commit cleanly on a fresh branch `feat/telegram-super-swarm-v2` cut from `origin/main`.
