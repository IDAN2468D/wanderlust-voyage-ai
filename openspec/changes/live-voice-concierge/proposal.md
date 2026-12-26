# Proposal: Live Voice Concierge & Spatial Audio Phrasebook (Agent #37)

## Why
While the Telegram bot supports voice-note transcription, the Next.js web platform still requires typing—and travelers on the move (walking through an airport, speaking to a taxi driver, or explaining food allergies abroad) need hands-free Hebrew voice interaction plus instant local-language spoken phrases. Furthermore, the Liquid Glass 4.0 Pro design standard calls for Web Audio API spatial feedback (`PannerNode` / `BiquadFilterNode`). Agent #37 (`voice_concierge_agent`) delivers a real-time browser Voice Concierge, spatial audio cues, and a context-aware bilingual travel phrasebook.

## What Changes
- Implement Agent #37 (`backend/app/tools/voice_concierge_tools.py`, `<= 200 LOC`) generating context-aware travel phrasebooks (taxi/hotel/dietary/medical/emergency) with original script, Hebrew phonetic transliteration, and TTS-ready text, plus voice-query intent routing into `orchestrator.py`.
- Expose `POST /api/v1/voice/concierge-stream` (SSE) and `POST /api/v1/voice/phrasebook` in `backend/app/api/voice_routes.py` (`<= 200 LOC`) with strict Pydantic contracts and deterministic offline fallback.
- Register Agent #37 in `orchestrator.py` (SSE `[STAGE: VOICE_CONCIERGE]`), `.agents/agents.json` (total: 37 agents), `.agents/Skills/live-voice-concierge/SKILL.md`, and `travel_mcp_server.py` (`generate_travel_phrasebook`, MCP tool #17).
- Build a decoupled Web Audio API spatial cue hook (`frontend/hooks/useSpatialAudioCue.ts`, `<= 120 LOC`) using `PannerNode` and `BiquadFilterNode` for subtle tactile voice-state feedback (listening, thinking, ready).
- Build `frontend/components/track-h/VoiceConciergeOrb.tsx` (`<= 195 LOC`) and `PhrasebookCards.tsx` (`<= 180 LOC`) in Liquid Glass 4.0 Pro RTL with 120Hz GPU-only animations (`transform-gpu`, `opacity`), Web Speech API (`he-IL` / `en-US` STT & destination-locale TTS), and graceful text fallback when microphone/Web Speech is unsupported.

### Scope Boundaries
- **In Scope:** Browser Web Speech STT/TTS (`he-IL`, `en-US`, destination locales), Web Audio API spatial cues (`PannerNode`/`BiquadFilterNode`), SSE streaming voice replies from the orchestrator, destination phrasebook with Hebrew phonetics, MCP tool, and offline fallback phrasebooks for top destinations.
- **Out of Scope:** Raw audio recording storage on servers, paid third-party WebRTC telephony SIP trunks, or continuous always-on background microphone listening.

## Capabilities

### New Capabilities
- `live-voice-concierge`: Real-time browser voice concierge with spatial audio UI cues and destination-aware spoken phrasebook cards.

### Modified Capabilities
- `travel-orchestrator`: Add Agent #37 (`voice_concierge_agent`) emitting `[STAGE: VOICE_CONCIERGE]` SSE telemetry.
- `travel-mcp-server`: Add `generate_travel_phrasebook` (MCP tool #17).

## Impact
- **Backend:** New `voice_schemas.py`, `voice_concierge_tools.py`, and `voice_routes.py` (all `<= 200 LOC`).
- **Frontend:** `useSpatialAudioCue.ts`, `voiceSchemas.ts`, Next.js proxy route, `VoiceConciergeOrb.tsx`, and `PhrasebookCards.tsx` (all `<= 200 LOC`, `transform-gpu`, RTL compliant).
- **Accessibility & Resilience:** Full keyboard + text-input fallback when browser microphone permissions are denied or Web Speech API is unavailable; zero SSR hydration mismatch on Vercel.
