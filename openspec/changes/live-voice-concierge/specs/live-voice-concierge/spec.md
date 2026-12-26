# live-voice-concierge Specification

## Purpose
Deliver hands-free Hebrew/English browser voice interaction with the Wanderlust multi-agent orchestrator, spatial Web Audio feedback, and spoken destination phrasebook cards with Hebrew phonetic guides.

## ADDED Requirements

### Requirement: Destination-Aware Phrasebook with Hebrew Phonetics
The system SHALL generate categorized travel phrasebook cards (`taxi`, `hotel`, `allergy_kosher`, `emergency`, `shopping`) for any destination via `POST /api/v1/voice/phrasebook`, returning each phrase in Hebrew, English, local script, Hebrew phonetic pronunciation, and BCP-47 TTS locale code (e.g., `ja-JP`, `it-IT`, `fr-FR`, `th-TH`).

#### Scenario: Israeli traveler requests a Tokyo allergy & taxi phrasebook
- **WHEN** a client sends `{ "destination": "Tokyo", "categories": ["taxi", "allergy_kosher"], "language": "he" }` to `POST /api/v1/voice/phrasebook`
- **THEN** the backend returns structured cards containing Japanese script, Hebrew phonetic guide (e.g., תעתיק עברי קריא), English/Hebrew meaning, and `tts_locale: "ja-JP"`.

### Requirement: Live Voice Concierge SSE Streaming
The system SHALL stream voice-transcribed user queries through `POST /api/v1/voice/concierge-stream`, emitting `[STAGE: VOICE_CONCIERGE]` and concise speech-optimized responses (`<= 3 sentences` per spoken chunk) suitable for immediate browser TTS playback.

#### Scenario: User asks a live voice question in Hebrew
- **WHEN** the user speaks "מה מזג האוויר בטוקיו מחר ואיפה יש אוכל כשר קרוב?" via `VoiceConciergeOrb`
- **THEN** the frontend streams the SSE stages live (no static spinner), displays the Hebrew RTL response card, and optionally plays it via browser TTS with a spatial completion chime.

### Requirement: Spatial Audio Cues & Graceful Browser Fallback
The frontend SHALL synthesize subtle spatial feedback tones via Web Audio API (`AudioContext`, `PannerNode`, `BiquadFilterNode`) only after explicit user gesture, respect mute toggle, and gracefully fall back to text mode when `SpeechRecognition` is unavailable.

#### Scenario: Browser without Web Speech API support
- **WHEN** a user opens `VoiceConciergeOrb` in a browser lacking `SpeechRecognition`
- **THEN** the component renders cleanly without runtime errors (zero SSR crash), displays an informative Hebrew/English badge, and switches seamlessly to instant text input + phrasebook playback.
