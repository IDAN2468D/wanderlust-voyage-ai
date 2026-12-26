# Tasks: Live Voice Concierge & Spatial Audio Phrasebook (Agent #37)

## 1. Backend Schemas & Agent #37
- [ ] 1.1 Create `backend/app/api/voice_schemas.py` (`<= 200 LOC`) with Pydantic v2 models for phrasebooks and voice concierge requests.
- [ ] 1.2 Implement `backend/app/tools/voice_concierge_tools.py` (`<= 200 LOC`) with destination phrasebook generator (Hebrew phonetics + BCP-47 TTS locales) and deterministic offline fallback.

## 2. FastAPI, Orchestrator & MCP Wiring
- [ ] 2.1 Implement `backend/app/api/voice_routes.py` (`<= 200 LOC`) exposing `POST /api/v1/voice/phrasebook` and `POST /api/v1/voice/concierge-stream` (SSE); mount in `main.py`.
- [ ] 2.2 Register Agent #37 (`voice_concierge_agent`) in `orchestrator.py` (SSE `[STAGE: VOICE_CONCIERGE]`), `.agents/agents.json`, `.agents/Skills/live-voice-concierge/SKILL.md`, and `travel_mcp_server.py` (`generate_travel_phrasebook`).

## 3. Frontend Spatial Audio & Liquid Glass Voice UI (RTL)
- [ ] 3.1 Create `frontend/hooks/useSpatialAudioCue.ts` (`<= 200 LOC`) implementing Web Audio API (`PannerNode` + `BiquadFilterNode`) cues with mute support and SSR guards.
- [ ] 3.2 Create Zod schemas (`frontend/lib/validators/voiceSchemas.ts`) and Next.js proxy route (`frontend/app/api/voice/route.ts`).
- [ ] 3.3 Build `frontend/components/track-h/VoiceConciergeOrb.tsx` (`<= 200 LOC`) and `frontend/components/track-h/PhrasebookCards.tsx` (`<= 200 LOC`) using 120Hz `transform-gpu` animations, Web Speech API + text fallback, and RTL layout.

## 4. Verification & Hygiene
- [ ] 4.1 Add `backend/tests/test_voice_concierge.py` covering phrasebook generation, Hebrew phonetics, SSE concierge stream, MCP tool, and offline fallback.
- [ ] 4.2 Run `pytest`, `flake8`, `verify_agent_suite.py` (37 agents), `<= 200 LOC` check, `cmd /c npx tsc --noEmit`, and `cmd /c npm run build`.
