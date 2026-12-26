# Design: Telegram Super-Concierge Upgrade

## Context
`backend/app/bot/` is already cleanly decomposed into focused modules (`swarm_bridge.py`, `media_handler.py`, `hitl_callbacks.py`, `calendar_bridge.py`). Adding 5 new single-purpose handler modules preserves `<= 200 LOC` per file and lets `telegram_service.py` remain a thin update dispatcher.

## Goals / Non-Goals
- **Goals:**
  - Zero-disk in-memory processing for GPS coordinates and PDF attachments.
  - Full Telegram Simulation Mode support in `TelegramBotClient` (`send_poll`, `send_document`, `web_app` buttons) so every feature works deterministically in `pytest` and on Render without live bot tokens.
  - Strict HMAC-SHA256 verification for Telegram Mini App `initData` (fail-closed).
  - Strict `<= 200 LOC` per new module.
- **Non-Goals:**
  - Running a separate Celery/Redis worker solely for morning briefings (reuse the existing FastAPI cron/digest trigger pattern `POST /api/telegram/send-morning-briefings`).

## Architecture & Module Breakdown (`<= 200 LOC` per file)
1. `backend/app/bot/location_concierge_handler.py` (`<= 190 LOC`): Haversine nearest-hub matcher (TLV + top 20 global cities + generic coordinate fallback), composes kosher/transit/sentinel summary + Google Maps & Waze buttons.
2. `backend/app/bot/document_handler.py` (`<= 185 LOC`): Downloads Telegram file bytes in memory (with `<= 5 MB` & `%PDF-` magic-byte checks), invokes `reservation_importer_tools.py`, formats Hebrew RTL summary + conflicts, and sends `.ics` calendar attachment.
3. `backend/app/bot/group_poll_handler.py` (`<= 180 LOC`): `/poll` option builder + `client.send_poll()`, and `/split [room_code]` balance renderer querying `live-group-trip-room` with graceful fallback.
4. `backend/app/bot/telegram_webapp_bridge.py` (`<= 165 LOC`): Official Telegram `initData` HMAC-SHA256 verifier (`auth_date` freshness check `<= 86400s`), `build_webapp_button()` helper for inline keyboards.
5. `backend/app/api/telegram_webapp_routes.py` (`<= 130 LOC`): FastAPI router exposing `POST /api/v1/telegram/webapp/verify` and `POST /api/v1/telegram/send-morning-briefings`.
6. `backend/app/bot/sos_briefing_handler.py` (`<= 195 LOC`): `/sos [destination]` emergency card builder + `/morning on|off [destination]` toggle and daily weather/packing/itinerary digest formatter.
7. `frontend/lib/validators/telegramWebAppSchemas.ts` (`<= 95 LOC`) & `frontend/components/track-h/TelegramMiniAppShell.tsx` (`<= 160 LOC`): SSR-safe Telegram `window.Telegram?.WebApp` bridge applying Liquid Glass theme and verifying `initData` via Next.js proxy.

## Security, Localization & Resilience
- **Security:** `hmac.compare_digest` for constant-time `initData` verification; `%PDF-` header check + `5 MB` cap on uploads; transient GPS handling (never logged or saved).
- **RTL & BiDi:** Native Hebrew HTML (`<b>`, `<code>`, `<a>`) formatted for Telegram RTL rendering, `DD/MM/YYYY` dates, and `₪ / $ / €` currencies.
- **Render & Vercel:** Pure Python `hmac`, `hashlib`, `math` + existing `httpx`/`pypdf`; Vercel SSR guarded via `typeof window !== "undefined"`.
