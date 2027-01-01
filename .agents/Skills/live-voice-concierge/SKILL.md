---
name: live-voice-concierge
description: Provides hands-free Hebrew/English browser voice concierge SSE streaming, Web Audio API spatial cues, and destination-aware travel phrasebooks with Hebrew phonetic guides and BCP-47 TTS locales (Agent #37).
---

# Live Voice Concierge & Spatial Audio Phrasebook (Agent #37)

- **Backend tool:** `backend/app/tools/voice_concierge_tools.py`
  - Bridges `backend/app/bot/live_translator_handler.py` via `get_phrasebook_cards(destination, category)`.
  - Enforces RAM-only audio payloads (`<= 2MB`), zero disk media writes, zero PII persistence.
  - 100% deterministic offline fallback (`fallback_used=True`, 5s `httpx` timeout for Gemini).
- **API routes:** `backend/app/api/voice_routes.py`
  - `POST /api/v1/voice/phrasebook`
  - `POST /api/v1/voice/concierge-stream` (SSE `[STAGE: VOICE_CONCIERGE]`, `<= 3` spoken sentences)
- **MCP tool:** `generate_travel_phrasebook` in `backend/app/mcp/travel_mcp_server.py`
- **Frontend UI:**
  - `frontend/hooks/useSpatialAudioCue.ts` (`PannerNode` + `BiquadFilterNode`, user-gesture gated, mute toggle)
  - `frontend/components/track-h/VoiceConciergeOrb.tsx` (120Hz `transform-gpu`, Web Speech API + text fallback)
  - `frontend/components/track-h/PhrasebookCards.tsx` (RTL, 1-tap TTS, fullscreen Show-to-Local)
