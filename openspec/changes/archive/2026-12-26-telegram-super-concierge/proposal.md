# Proposal: Telegram Super-Concierge Upgrade (Location, PDF Import, Group Polls, Mini App & SOS/Morning Brief)

## Why
Agent #33 (`TelegramVacationBotService`) already handles `/plan`, `/deals`, `/watch`, `/visa`, `/calendar`, photo Lookbook + `/menu`/`/receipt`, Reels, voice notes, and HITL cards. However, five native Telegram superpowers remain untapped:
1. **Live Location Sharing (`message.location`)** — instant nearby kosher/Chabad, metro, Ground Sentinel safety alerts, and Maps deep links from the traveler's real GPS pin.
2. **Forwarded PDF Boarding Passes & Hotel Vouchers (`message.document`)** — piping forwarded PDFs straight into `reservation_importer_tools.py` and returning conflict alerts + `.ics` calendar files.
3. **Group Trip Bot & Native Telegram Polls (`sendPoll`, `/poll`, `/split`)** — letting friend/family trip groups vote natively inside Telegram and view live multi-currency split balances (`₪/$/€`) synced with `live-group-trip-room`.
4. **Telegram Mini App (`web_app`) Integration** — launching the Wanderlust Liquid Glass 5.0 trip dashboard, scanner, and group room inside Telegram without leaving the app, secured by HMAC-SHA256 `initData` verification.
5. **Instant `/sos` Emergency Card & Proactive `/morning` Daily Briefing** — 1-tap emergency/embassy/Chabad rescue card and automated daily weather + packing + schedule digest.

## What Changes
- **Live Location Concierge (`backend/app/bot/location_concierge_handler.py`, `<= 200 LOC`):** Handles `message.location` (`latitude`, `longitude`), resolves nearest city/neighborhood (built-in geo lookup + fallback), queries kosher/Chabad (`culinary_tools`), transit (`transit_tools`), and safety alerts (`sentinel_tools`), and replies with an RTL HTML card + Google Maps / Waze inline navigation buttons.
- **PDF Document Importer (`backend/app/bot/document_handler.py`, `<= 200 LOC`):** Handles `message.document` for `.pdf` files (`<= 5 MB`, `%PDF-` magic-byte check, pure in-memory bytes), calls `reservation_importer_tools.py`, flags schedule conflicts/missing nights, and attaches a downloadable `.ics` file via `calendar_bridge.py`.
- **Group Polls & Split (`backend/app/bot/group_poll_handler.py`, `<= 200 LOC`):** Extends `telegram_client.py` with `send_poll`, adds `/poll <topic>` (generates 3–5 contextual options via native Telegram poll) and `/split [room_code]` (fetches/renders multi-currency `₪/$/€` balances from `live-group-trip-room`).
- **Telegram Mini App Bridge (`backend/app/bot/telegram_webapp_bridge.py` + `backend/app/api/telegram_webapp_routes.py`, each `<= 200 LOC`):** Verifies Telegram `initData` using HMAC-SHA256 (`WebAppData` + `TELEGRAM_BOT_TOKEN`), adds `web_app` inline buttons on trip cards, and exposes `POST /api/v1/telegram/webapp/verify`. Includes a lightweight Next.js Mini App wrapper (`frontend/components/track-h/TelegramMiniAppShell.tsx`, `<= 160 LOC`).
- **SOS & Morning Briefing (`backend/app/bot/sos_briefing_handler.py`, `<= 200 LOC`):** Adds `/sos [destination]` (local police/ambulance, Israeli embassy, nearest Chabad, local-script distress phrase, and Tibi/EU261 link) and `/morning on|off [destination]` (toggles daily morning briefing preference and renders an on-demand morning digest with weather, attire, and first stop).
- **Thin Router Wiring (`backend/app/bot/telegram_service.py` & `subscriber_store.py`):** Delegates `location`, `document`, `/poll`, `/split`, `/sos`, `/morning`, and Mini App buttons cleanly to the 5 new single-purpose modules without bloating `telegram_service.py`.

### Scope Boundaries
- **In Scope:** `message.location`, `message.document` (PDF `<= 5 MB`), `sendPoll` + `/poll` + `/split`, Telegram `web_app` buttons + HMAC-SHA256 `initData` verification + Next.js Mini App shell, `/sos` + `/morning on|off`, updated `HELP_TEXT_HE`, and full `pytest` + fallback coverage.
- **Out of Scope:** Persisting raw user GPS coordinates or raw PDF files on disk, Telegram Stars / in-app payment checkout, or background OS cron daemons outside FastAPI's existing digest trigger endpoint.

## Capabilities

### New Capabilities
- `telegram-super-concierge`: Live location concierge, PDF ticket/voucher import, native group polls & split sync, Telegram Mini App HMAC bridge, and `/sos` + `/morning` daily briefings.

### Modified Capabilities
- `telegram-swarm-bot`: Extend `TelegramBotClient` (`send_poll`, `send_document`, `web_app` button helper) and `TelegramVacationBotService` routing (`location`, `document`, `/poll`, `/split`, `/sos`, `/morning`).

## Impact
- **Backend:** 5 new focused bot handler modules + 1 FastAPI WebApp auth route (all `<= 200 LOC`), minor extensions in `telegram_client.py`, `telegram_service.py`, `subscriber_store.py`, and `main.py`.
- **Frontend:** `frontend/components/track-h/TelegramMiniAppShell.tsx` (`<= 160 LOC`) + `frontend/lib/validators/telegramWebAppSchemas.ts` (`<= 100 LOC`), 100% SSR-safe on Vercel.
- **Privacy & Resilience:** Zero disk persistence for GPS or PDFs, strict `5 MB` + `%PDF-` guard, fail-closed HMAC-SHA256 `initData` check, and deterministic offline fallbacks on Render.
