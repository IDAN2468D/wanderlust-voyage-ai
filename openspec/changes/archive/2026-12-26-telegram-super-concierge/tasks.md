# Tasks: Telegram Super-Concierge Upgrade

## 1. Telegram Client Extensions & Location/PDF Handlers
- [x] 1.1 Extend `backend/app/bot/telegram_client.py` with `send_poll(...)` and `build_webapp_inline_button(...)` (both supporting live Bot API and deterministic simulation mode).
- [x] 1.2 Create `backend/app/bot/location_concierge_handler.py` (`<= 200 LOC`) handling `message.location` with Haversine nearest-city resolution, kosher/transit/sentinel cards, and Google Maps/Waze links (zero GPS persistence).
- [x] 1.3 Create `backend/app/bot/document_handler.py` (`<= 200 LOC`) handling `message.document` PDFs (`<= 5 MB`, `%PDF-` magic-byte validation, in-memory parsing via `reservation_importer_tools.py`, conflict warnings, and `.ics` calendar output).

## 2. Group Polls, Split, SOS & Morning Briefings
- [x] 2.1 Create `backend/app/bot/group_poll_handler.py` (`<= 200 LOC`) implementing `/poll <topic>` (native Telegram poll) and `/split [room_code]` (`ILS/USD/EUR` summary synced with `live-group-trip-room`).
- [x] 2.2 Create `backend/app/bot/sos_briefing_handler.py` (`<= 200 LOC`) implementing `/sos [destination]` (emergency numbers, Israeli embassy, Chabad, local distress phrase) and `/morning on|off [destination]`.
- [x] 2.3 Wire `location`, `document`, `/poll`, `/split`, `/sos`, and `/morning` into `backend/app/bot/telegram_service.py` and update `HELP_TEXT_HE` in `subscriber_store.py`.

## 3. Telegram Mini App (`web_app`) Backend & Frontend Bridge
- [x] 3.1 Create `backend/app/bot/telegram_webapp_bridge.py` (`<= 200 LOC`) with fail-closed HMAC-SHA256 `initData` verification (`hmac.compare_digest` + `auth_date` freshness check).
- [x] 3.2 Create `backend/app/api/telegram_webapp_routes.py` (`<= 200 LOC`) exposing `POST /api/v1/telegram/webapp/verify` and `POST /api/v1/telegram/send-morning-briefings`; mount in `backend/app/main.py`.
- [x] 3.3 Create `frontend/lib/validators/telegramWebAppSchemas.ts` (`<= 200 LOC`) and `frontend/components/track-h/TelegramMiniAppShell.tsx` (`<= 200 LOC`, SSR-safe, Hebrew RTL Liquid Glass).

## 4. Verification & Hygiene
- [x] 4.1 Add `backend/tests/test_telegram_super_concierge.py` (`<= 200 LOC`) covering live location, PDF magic-byte/size guards + import, `/poll` + `/split`, HMAC `initData` valid vs. tampered/expired rejection, and `/sos` + `/morning`.
- [x] 4.2 Run `pytest`, `flake8`, `python .agents/scripts/verify_agent_suite.py`, `<= 200 LOC` line-count audit on all new files, `cmd /c npx tsc --noEmit`, and `cmd /c npm run build`.
