# Design: Live Voice Concierge & Spatial Audio Phrasebook (Agent #37)

## Context
Voice interaction is the most natural UX when a traveler is actively navigating a trip. By pairing browser-native Web Speech API + Web Audio API spatial synthesis on the client with a concise, speech-formatted FastAPI SSE endpoint on the backend, we achieve zero-latency voice UX with zero heavy audio-server overhead on Render.

## Goals / Non-Goals
- **Goals:**
  - Speech-friendly concise SSE responses (`<= 3 sentences` spoken summary + full visual card).
  - Real Web Audio API (`PannerNode` + `BiquadFilterNode`) tactile audio feedback with mute control.
  - 120Hz zero-reflow GPU animations (`transform-gpu`, `opacity`) on `VoiceConciergeOrb.tsx`.
  - Strict `<= 200 LOC` per module and SSR-safe browser API guards (`typeof window !== "undefined"`).
- **Non-Goals:**
  - Server-side audio file storage or custom Whisper GPU hosting on Render.

## Architecture & Module Breakdown (`<= 200 LOC` per file)
1. `backend/app/api/voice_schemas.py` (`<= 140 LOC`): Pydantic models (`PhraseCard`, `PhrasebookRequest`, `PhrasebookResponse`, `VoiceQueryRequest`).
2. `backend/app/tools/voice_concierge_tools.py` (`<= 195 LOC`): Agent #37 phrasebook builder (with built-in deterministic ruleset for Japan, Italy, France, Spain, Thailand, Greece, UAE, UK/US) and speech-optimized response formatter.
3. `backend/app/api/voice_routes.py` (`<= 165 LOC`): FastAPI router for `/api/v1/voice/phrasebook` and `/api/v1/voice/concierge-stream` (SSE).
4. `frontend/hooks/useSpatialAudioCue.ts` (`<= 120 LOC`): Client-only Web Audio API synthesizer (`OscillatorNode` -> `BiquadFilterNode` -> `PannerNode` -> `GainNode`) with mute preference.
5. `frontend/lib/validators/voiceSchemas.ts` (`<= 110 LOC`): Zod validators + TypeScript types.
6. `frontend/app/api/voice/route.ts` (`<= 90 LOC`): Next.js proxy route.
7. `frontend/components/track-h/VoiceConciergeOrb.tsx` (`<= 195 LOC`): Floating Liquid Glass 4.0 Pro RTL voice orb with STT/TTS, spatial audio triggers, and text fallback.
8. `frontend/components/track-h/PhrasebookCards.tsx` (`<= 180 LOC`): RTL phrasebook grid with 1-tap TTS play button and large "Show to Local" fullscreen toggle.

## Security, Localization & Deployment
- **Privacy:** Voice transcripts are processed transiently in memory; microphone access is strictly push-to-talk.
- **RTL & BiDi:** Hebrew explanations and phonetics flow RTL; local script & BCP-47 tags stay isolated cleanly.
- **Vercel & Render:** All `window.AudioContext` / `SpeechRecognition` references are gated inside `useEffect` / click handlers so `next build` SSR succeeds with zero warnings.
