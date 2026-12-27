# telegram-live-voice-translator Specification

## Purpose
Connect **Live Voice Concierge (Agent #37)** to **Telegram (`TelegramVacationBotService`)** with native `sendVoice` audio bubbles, bidirectional real-time voice translation with Hebrew phonetics, and on-demand spoken travel phrasebooks—while preserving `<= 200 LOC` per new module, zero disk audio storage, and deterministic offline simulation for CI/CD.

## ADDED Requirements

### Requirement: Native Telegram `sendVoice` Client Support & Simulation Mode
The system SHALL extend `TelegramBotClient` with `send_voice(chat_id, voice_bytes, filename, caption, duration, reply_markup, parse_mode)` using `multipart/form-data` against Telegram's `sendVoice` endpoint, sending `record_voice` chat action before synthesis and recording structured voice payloads in `self.simulated_voices` when running in offline Simulation Mode.

#### Scenario: Bot dispatches a spoken voice bubble in Simulation Mode
- **WHEN** `TelegramBotClient.send_voice` is called without a live `TELEGRAM_BOT_TOKEN`
- **THEN** it returns `{"ok": True, "mode": "simulated", ...}` without making external network calls and appends the voice payload (`chat_id`, `size_bytes`, `caption`, `duration`, `reply_markup`) to `client.simulated_voices`.

### Requirement: Voice-to-Voice Concierge Replies (`/voice on|off`)
The system SHALL synthesize a concise spoken summary (`<= 450 characters`, HTML/Markdown stripped) and dispatch it via `sendVoice` whenever a traveler sends a voice note in standard concierge mode (unless disabled via `/voice off`), or whenever `/voice on` is active for text queries.

#### Scenario: Traveler sends a Hebrew voice note asking for a kosher trip plan
- **WHEN** a user sends a voice note to the bot without active translator mode
- **THEN** the bot transcribes the audio, invokes the travel concierge/swarm pipeline, replies with the structured HTML text card, AND sends a concise spoken Hebrew `sendVoice` audio bubble summarizing the recommendation.

### Requirement: Bidirectional Live Voice Translator (`/translate` / `/tr`)
The system SHALL support `/translate <language>` (and `/tr <language>`) to activate a stateful live translation session (supporting Hebrew, English, Japanese, Italian, French, Spanish, Greek, Thai, German, and Arabic), translating subsequent voice notes or text into a playable target-language `sendVoice` bubble with an RTL caption containing original text, local script, and Hebrew phonetic transliteration, plus `[🔄 החלף כיוון]` (`tr_swap:`) and `[⏹️ סיים תרגום]` (`tr_off`) inline buttons.

#### Scenario: Traveler translates a Hebrew allergy question into spoken Japanese
- **WHEN** a user runs `/translate יפנית` and sends a voice note saying `"יש בזה אגוזים? אני אלרגי"`
- **THEN** the bot translates the utterance to Japanese, synthesizes `ja-JP` audio bytes in memory, dispatches `sendVoice` with an HTML-escaped caption showing Hebrew source, Japanese text, and Hebrew phonetic pronunciation, and includes a 1-tap direction-swap button (`ja -> he`) so the waiter can reply in Japanese and be translated back into spoken Hebrew.

#### Scenario: User exits translator mode
- **WHEN** a user sends `/translate off` or taps `[⏹️ סיים תרגום]` (`tr_off`)
- **THEN** the chat's translator session is cleared and subsequent voice notes return to standard travel concierge routing.

### Requirement: On-Demand Spoken Travel Phrasebook (`/phrasebook`)
The system SHALL support `/phrasebook <destination> [category]` (categories: `kosher`, `allergy`, `taxi`, `hotel`, `medical`, `emergency`) bridging Agent #37 (`voice_concierge_tools.py` with built-in offline fallback) and attaching `[🔊 השמע]` (`voice_play:`) inline buttons that synthesize and send the selected phrase via `sendVoice` on tap.

#### Scenario: Traveler taps Play Audio on a phrasebook card
- **WHEN** a user runs `/phrasebook טוקיו allergy` and clicks an inline `[🔊 השמע]` button (`voice_play:...`)
- **THEN** the bot answers the callback query, synthesizes the local-language phrase in memory, and sends a native `sendVoice` bubble with the phrase's local script and Hebrew phonetic reading.

### Requirement: Audio Privacy, Resource Limits & Offline Fallback
The system SHALL process all incoming voice downloads and outgoing TTS audio strictly in memory (zero disk writes), enforce `<= 5 MB` incoming / `<= 2 MB` outgoing (`<= 60s`) caps, escape all caption content with `html.escape(..., quote=False)`, and fall back deterministically to valid offline OGG bytes and built-in translation/phrasebook tables when live AI/TTS providers are unavailable.

#### Scenario: Live TTS provider is unavailable or offline
- **WHEN** `synthesize_speech_ogg` runs without network access or TTS API keys
- **THEN** it returns deterministic valid OGG-header bytes (`fallback_used=True`, `size_bytes <= 2 MB`) without raising an unhandled exception.
