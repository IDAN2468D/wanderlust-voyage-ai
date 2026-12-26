# telegram-super-concierge Specification

## Purpose
Elevate the Wanderlust Voyage AI Telegram Bot into a full on-the-ground Super-Concierge supporting live GPS location pins, forwarded PDF reservation vouchers, native group trip polls & split balances, Telegram Mini App (`web_app`) deep-launching with HMAC verification, and instant `/sos` + `/morning` briefings.

## ADDED Requirements

### Requirement: Live Location Concierge (`message.location`)
The system SHALL accept Telegram `message.location` updates (`latitude`, `longitude`) without persisting raw coordinates to disk/DB, resolve the closest supported destination or coordinate zone, and reply with an RTL Hebrew HTML card containing nearby kosher/Chabad info, transit guidance, Ground Sentinel alerts, and direct Google Maps navigation inline buttons.

#### Scenario: Traveler shares live GPS location in central Tokyo or Rome
- **WHEN** a Telegram update arrives with `message.location = { "latitude": 35.6895, "longitude": 139.6917 }`
- **THEN** `location_concierge_handler.py` replies with Tokyo-localized kosher/Chabad tips, metro transit guidance, safety notes, and a Google Maps URL button targeting those exact coordinates.

### Requirement: Forwarded PDF Boarding Pass & Voucher Import (`message.document`)
The system SHALL process Telegram `message.document` uploads with `.pdf` extension or `application/pdf` MIME type strictly in memory, enforcing a `<= 5 MB` cap and `%PDF-` magic-byte check, invoking `reservation_importer_tools.py` to extract flight/hotel records (`DD/MM/YYYY`), flagging conflicts/missing nights, and sending back a calendar `.ics` summary or file.

#### Scenario: Oversized or non-PDF document rejected safely
- **WHEN** a user sends a `> 5 MB` file or a spoofed `.exe`/non-PDF document renamed to `.pdf`
- **THEN** `document_handler.py` rejects it with a clear Hebrew/English size/format error without calling the parser or writing to disk.

### Requirement: Group Trip Native Polls (`/poll`) & Expense Split (`/split`)
The system SHALL expose `send_poll` on `TelegramBotClient`, handle `/poll <topic>` by sending a native Telegram poll (3–5 options, non-anonymous by default in groups), and handle `/split [room_code]` by displaying multi-currency group balances (`ILS ₪`, `USD $`, `EUR €`) linked to `live-group-trip-room`.

#### Scenario: Group chat runs `/poll ארוחת ערב בטוקיו`
- **WHEN** a user sends `/poll ארוחת ערב בטוקיו` in a group or DM
- **THEN** the bot calls `send_poll` with 4 contextual dining options and returns `status: "ok", action: "poll"`.

### Requirement: Telegram Mini App (`web_app`) & HMAC-SHA256 `initData` Verification
The system SHALL provide `POST /api/v1/telegram/webapp/verify` validating Telegram WebApp `initData` signatures per Telegram's official HMAC-SHA256 algorithm (`secret_key = HMAC_SHA256("WebAppData", bot_token)`), rejecting tampered or expired (`> 24h`) payloads with HTTP `401`, and rendering `web_app` inline keyboard buttons on trip cards.

#### Scenario: Tampered or missing `initData` signature rejected
- **WHEN** a client sends an altered `initData` string to `POST /api/v1/telegram/webapp/verify`
- **THEN** the endpoint returns HTTP `401` and does not issue a verified session payload.

### Requirement: Instant `/sos` Emergency Card & `/morning` Daily Briefing
The system SHALL handle `/sos [destination]` with an immediate RTL emergency card (police, ambulance, Israeli embassy, Chabad, local emergency phrase, Tibi/EU261 guidance) and `/morning on|off [destination]` to manage daily morning briefing subscriptions and trigger an instant preview digest.

#### Scenario: User sends `/sos Rome` during a trip
- **WHEN** a Telegram user sends `/sos Rome` (or `/sos רומא`)
- **THEN** the bot replies immediately with Italy emergency numbers (`112`, `118`), Israeli Embassy in Rome details, Chabad Rome note, and Italian distress phrase with Hebrew phonetics.
