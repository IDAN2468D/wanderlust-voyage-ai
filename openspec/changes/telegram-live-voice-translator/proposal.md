# Proposal: Telegram Live Voice Concierge & Real-Time Voice Translator (`sendVoice` + Agent #37)

## Why
`TelegramVacationBotService` (Agent #33) currently transcribes incoming Telegram voice notes in `media_handler.py`, but replies strictly with text. Travelers actively navigating a trip—speaking to a taxi driver in Tokyo, explaining kosher or allergy rules to a waiter in Rome, or checking into a hotel in Paris—need **two-way spoken audio directly inside Telegram**:
1. **Voice-to-Voice Concierge (`sendVoice`):** When a traveler sends a voice note (or enables `/voice on`), the bot replies with a native Telegram voice bubble (`sendVoice` OGG/Opus) summarizing the swarm's answer in natural spoken Hebrew/English alongside a concise HTML caption.
2. **Real-Time Bidirectional Voice Translator (`/translate <lang>` / `/tr <lang>`):** The traveler records a Hebrew voice note (e.g., *"יש בזה אגוזים או חלב? אני שומר כשרות"*), and the bot immediately returns a **playable local-language voice message** (`sendVoice` in Japanese, Italian, French, Spanish, Greek, Thai, German, Arabic, or English) plus local script and Hebrew phonetic transliteration (`קריאה בעברית`)—and supports 1-tap direction swap (`🔄 החלף כיוון`) so a local speaker can reply directly into the mic and be translated back into spoken Hebrew.
3. **Spoken Travel Phrasebook (`/phrasebook <destination> [category]`):** Connects Agent #37 (`live-voice-concierge` / `voice_concierge_tools.py`) to Telegram with categorized phrase cards (`allergy`, `kosher`, `taxi`, `hotel`, `medical`, `emergency`) and `[🔊 השמע]` inline buttons that synthesize and send audio on demand.

## What Changes
- **Native Telegram Voice API (`backend/app/bot/telegram_client.py`):** Add `send_voice(chat_id, voice_bytes, filename, caption, duration, reply_markup)` using multipart `POST /sendVoice`, plus `send_chat_action(chat_id, "record_voice")` and deterministic offline Simulation Mode (`self.simulated_voices`).
- **In-Memory TTS Audio Engine (`backend/app/bot/voice_tts_engine.py`, `<= 180 LOC`):** Pure in-memory text-to-speech synthesizer converting concise replies and translations into Telegram-ready OGG/Opus audio bytes (`<= 2 MB`, `<= 60s`), with Gemini/TTS provider adapter and a deterministic valid-header offline audio fallback for CI/pytest/Render environments without external TTS keys.
- **Live Translator & Spoken Phrasebook Handler (`backend/app/bot/live_translator_handler.py`, `<= 195 LOC`):**
  - `/translate <lang>` / `/tr <lang>` — activates live voice translator mode for the chat (and translates inline text immediately if provided).
  - `/translate off` — exits live translator mode back to standard travel concierge mode.
  - `/voice on|off` — toggles automatic `sendVoice` spoken replies for concierge queries.
  - `/phrasebook <destination> [category]` — pulls destination phrasebook from Agent #37 (`voice_concierge_tools.py`, with built-in fallback) and attaches `[🔊 השמע]` inline callbacks (`voice_play:<key>`).
  - Bidirectional voice translation pipeline (`handle_translator_voice_note`) returning local-language `sendVoice` + RTL HTML card (Original, Translation, Hebrew Phonetics) + `[🔄 החלף כיוון]` & `[⏹️ סיים תרגום]` buttons.
- **Thin Router & Media Integration (`backend/app/bot/media_handler.py`, `telegram_service.py`, `subscriber_store.py`):**
  - Store lightweight per-chat preferences (`voice_reply_enabled`, `translator_target_lang`, `translator_source_lang`) in `subscriber_store.py`.
  - Route incoming voice notes in `media_handler.py`: if translator mode is active -> `handle_translator_voice_note`; otherwise run existing transcription + swarm/catalog flow and attach a `sendVoice` spoken summary when `voice_reply_enabled` is true (or on voice-triggered requests).
  - Register `/translate`, `/tr`, `/voice`, `/phrasebook` commands and `voice_play:` / `tr_swap:` / `tr_off` callbacks in `telegram_service.py` and update `HELP_TEXT_HE`.

### Scope Boundaries
- **In Scope:** `TelegramBotClient.send_voice`, in-memory TTS synthesis (`voice_tts_engine.py`), bidirectional voice/text translator (`/translate`, `/tr`, `tr_swap`), `/voice on|off` concierge voice replies, `/phrasebook` bridged to Agent #37 (`live-voice-concierge`), HTML-escaped RTL cards, deterministic offline fallback, and comprehensive `pytest` suite.
- **Out of Scope:** Persisting raw user voice recordings or generated TTS files to disk/S3, Telegram Voice Calls (VoIP/MTProto), or paid third-party telephony SIP trunks.

## Capabilities

### New Capabilities
- `telegram-live-voice-translator`: Voice-to-Voice Telegram concierge (`sendVoice`), bidirectional live voice translator with Hebrew phonetics, and on-demand spoken travel phrasebook bridged to Agent #37.

### Modified Capabilities
- `telegram-swarm-bot`: Extend `TelegramBotClient` with `send_voice` (`multipart/form-data` + Simulation Mode), extend `subscriber_store.py` with per-chat voice/translator state, and route `/translate`, `/tr`, `/voice`, `/phrasebook`, and `voice_play:`/`tr_swap:` callbacks in `telegram_service.py` and `media_handler.py`.

## Impact
- **Backend:** 2 new single-purpose modules (`voice_tts_engine.py`, `live_translator_handler.py`, each `<= 200 LOC`), clean extensions to `telegram_client.py`, `media_handler.py`, `telegram_service.py`, and `subscriber_store.py`, plus `backend/tests/test_telegram_live_voice_translator.py`.
- **Privacy & Performance:** 100% transient in-memory audio bytes (zero disk persistence), strict `<= 2 MB` and `<= 60s` audio caps, `<= 450 chars` spoken summary cap for fast TTS latency, and zero-network deterministic Simulation Mode for CI/CD.
