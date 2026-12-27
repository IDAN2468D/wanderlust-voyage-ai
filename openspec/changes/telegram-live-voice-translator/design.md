# Design: Telegram Live Voice Concierge & Real-Time Voice Translator

## Context
`backend/app/bot/media_handler.py` already downloads Telegram voice notes (`file_id` -> `get_file` -> `download_file_bytes`) and transcribes them via Gemini (with `OFFLINE_VOICE_STUB` fallback). Meanwhile, `openspec/changes/live-voice-concierge/` defines Agent #37 (`voice_concierge_tools.py`) for structured travel phrasebooks and speech-formatted responses. This design bridges both into a native **Voice-to-Voice Telegram Concierge & Live Translator** without bloating `telegram_service.py` or storing audio on disk.

## Architecture & Module Breakdown (`<= 200 LOC` per new file)
1. **`backend/app/bot/voice_tts_engine.py` (`<= 180 LOC`):**
   - `synthesize_speech_ogg(text: str, lang_code: str = "he-IL") -> Dict[str, Any]` returning `{"audio_bytes": bytes, "mime_type": "audio/ogg", "filename": "reply.ogg", "duration_sec": int, "provider": str, "fallback_used": bool}`.
   - Enforces spoken text sanitization (strips HTML tags, Markdown, emojis, URLs) and caps TTS input at `450` characters (`<= 60s` spoken audio) and output bytes at `2 MB`.
   - Provider chain:
     1. Live TTS adapter (Gemini/Google Cloud TTS or `edge-tts` if configured & online).
     2. Deterministic offline fallback generating a lightweight valid OGG/Opus-header byte payload (`b"OggS..."`) with estimated `duration_sec` so Simulation Mode and `pytest` run 100% offline with zero external calls.
2. **`backend/app/bot/live_translator_handler.py` (`<= 195 LOC`):**
   - Supported target language map (`SUPPORTED_LANGUAGES`) covering Hebrew (`he-IL`), English (`en-US`), Japanese (`ja-JP`), Italian (`it-IT`), French (`fr-FR`), Spanish (`es-ES`), Greek (`el-GR`), Thai (`th-TH`), German (`de-DE`), and Arabic (`ar-AE`), accepting both Hebrew names (`יפנית`, `איטלקית`, `צרפתית`, `ספרדית`, `יוונית`, `תאילנדית`, `אנגלית`, `גרמנית`, `ערבית`) and ISO codes (`ja`, `it`, `fr`, `es`, `el`, `th`, `en`, `de`, `ar`, `he`).
   - `translate_travel_utterance(text: str, source_lang: str, target_lang: str) -> Dict[str, str]`: Uses Gemini structured JSON output (with deterministic built-in phrase fallback when offline) returning `{"translated_text", "hebrew_phonetic", "cultural_note_he", "target_bcp47"}`.
   - Command handlers:
     - `handle_translate_command(client, chat_id, args_text)` — activates/deactivates live translator session or immediately translates inline text + sends `sendVoice`.
     - `handle_translator_voice_note(client, chat_id, transcript, state)` — translates transcribed voice note, sends `sendChatAction("record_voice")`, dispatches `sendVoice` in `target_bcp47` with RTL caption (Original + Local Script + Hebrew Phonetics), and attaches inline keyboard: `[🔄 החלף כיוון (מקומי -> עברית)]` (`tr_swap:<target>:<source>`) and `[⏹️ סיים תרגום]` (`tr_off`).
     - `handle_voice_mode_command(client, chat_id, args_text)` — toggles `/voice on|off`.
     - `handle_phrasebook_command(client, chat_id, args_text)` — fetches phrasebook via Agent #37 (`voice_concierge_tools.py` if present, else deterministic built-in emergency/dietary/taxi/hotel phrases) and renders an RTL card with `[🔊 השמע: ...]` inline buttons (`voice_play:<dest>:<cat>:<idx>`).
     - `handle_voice_callback(client, cb_id, chat_id, data)` — handles `voice_play:`, `tr_swap:`, and `tr_off` callbacks.
3. **`backend/app/bot/telegram_client.py` (Extension):**
   - Add `send_voice(self, chat_id, voice_bytes, filename="voice.ogg", caption=None, duration=None, reply_markup=None, parse_mode="HTML")`:
     - When `not self.is_configured`: records metadata (`chat_id`, `filename`, `size_bytes`, `caption`, `duration`, `reply_markup`) in `self.simulated_voices` and returns `{"ok": True, "mode": "simulated", "result": record}`.
     - When configured: sends `multipart/form-data` via `httpx.AsyncClient.post(self._endpoint("sendVoice"), data=form_data, files={"voice": (filename, voice_bytes, "audio/ogg")})`.
4. **`backend/app/bot/subscriber_store.py` (Extension):**
   - Add lightweight per-chat preference helpers: `get_voice_prefs(chat_id)`, `set_voice_reply_enabled(chat_id, enabled)`, `set_translator_session(chat_id, source_lang, target_lang)` (or `None` to clear).
5. **`backend/app/bot/media_handler.py` & `backend/app/bot/telegram_service.py` (Thin Wiring):**
   - In `handle_voice_update(...)`: check `get_voice_prefs(chat_id)`. If `translator_target_lang` is active, delegate immediately to `handle_translator_voice_note`. Otherwise proceed with concierge/swarm handling and, if `voice_reply_enabled` (default `True` for incoming voice notes), synthesize a `<= 3 sentence` spoken summary and send via `client.send_voice(...)`.
   - In `telegram_service.py`: route `/translate`, `/tr`, `/voice`, `/phrasebook` and callback prefixes `voice_play:`, `tr_swap:`, `tr_off`.

## Security, Privacy & Resilience
- **Zero Disk Persistence:** Incoming Telegram voice bytes and synthesized OGG audio bytes stay strictly in RAM and are garbage-collected immediately after the HTTP response.
- **Strict Resource Guards:** Incoming voice downloads capped at `5 MB`; outgoing TTS text capped at `450 chars` and audio bytes capped at `2 MB` / `60s`.
- **HTML Injection Safety:** All transcripts, translations, and phonetic strings are escaped via `html.escape(..., quote=False)` before building Telegram `HTML` captions.
- **Offline / Render Resilience:** When `GEMINI_API_KEY` or `TELEGRAM_BOT_TOKEN` is absent, deterministic translation/phrasebook tables and simulated OGG headers ensure `pytest` and Render previews never crash.
