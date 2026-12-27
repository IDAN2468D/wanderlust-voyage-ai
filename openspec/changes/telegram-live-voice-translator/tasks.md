# Tasks: Telegram Live Voice Concierge & Real-Time Voice Translator

## 1. Telegram Voice API & Per-Chat Voice Preferences
- [x] 1.1 Extend `backend/app/bot/telegram_client.py` with `send_voice(...)` (`multipart/form-data` for live mode + `self.simulated_voices` in Simulation Mode) and verify `send_chat_action(chat_id, "record_voice")`.
- [x] 1.2 Extend `backend/app/bot/subscriber_store.py` with lightweight per-chat helpers (`get_voice_prefs`, `set_voice_reply_enabled`, `set_translator_session`) and update `HELP_TEXT_HE` with `/translate`, `/voice`, and `/phrasebook`.

## 2. In-Memory TTS Engine
- [x] 2.1 Create `backend/app/bot/voice_tts_engine.py` (`<= 180 LOC`) implementing `sanitize_for_speech`, `synthesize_speech_ogg` (BCP-47 locale support, `<= 450 chars`, `<= 2 MB`, `<= 60s`, zero disk writes), and deterministic offline OGG fallback.

## 3. Live Translator & Spoken Phrasebook Handler
- [x] 3.1 Create `backend/app/bot/live_translator_handler.py` (`<= 195 LOC`) with `SUPPORTED_LANGUAGES` (Hebrew/English/Japanese/Italian/French/Spanish/Greek/Thai/German/Arabic), `translate_travel_utterance` (Gemini + deterministic offline fallback), `/translate` (`/tr`), `/voice`, `/phrasebook` (bridging Agent #37 `voice_concierge_tools.py` with fallback), `handle_translator_voice_note`, and `handle_voice_callback` (`voice_play:`, `tr_swap:`, `tr_off`).

## 4. Thin Router & Media Pipeline Wiring
- [x] 4.1 Update `backend/app/bot/media_handler.py` so incoming voice notes route to `handle_translator_voice_note` when translator mode is active, and attach a concise `sendVoice` spoken summary when in concierge mode with voice replies enabled.
- [x] 4.2 Update `backend/app/bot/telegram_service.py` to delegate `/translate`, `/tr`, `/voice`, `/phrasebook` commands and `voice_play:`, `tr_swap:`, `tr_off` callbacks to `live_translator_handler.py`.

## 5. Verification, Tests & PR Hygiene Gate
- [x] 5.1 Add `backend/tests/test_telegram_live_voice_translator.py` covering `send_voice` simulation, `/translate <lang>` + voice note translation + `tr_swap` bidirectional flow, `/translate off`, `/voice on|off`, `/phrasebook` + `voice_play:` callback, HTML escaping, and offline fallback.
- [x] 5.2 Verify every new file (`voice_tts_engine.py`, `live_translator_handler.py`) is strictly `<= 200 LOC`.
- [x] 5.3 Run `cmd /c pytest backend/tests/test_telegram_live_voice_translator.py backend/tests/test_telegram_super_concierge.py` and `cmd /c ruff check backend/app/bot/` with zero failures.
- [x] 5.4 Cut fresh branch `feat/openspec-telegram-live-voice-translator` from `origin/main`, commit with Conventional Commits, push, and open a PR against `main` via `gh pr create`.
