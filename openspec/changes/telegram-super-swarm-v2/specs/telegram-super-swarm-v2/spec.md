# Specification: Telegram Super-Swarm V2

## Requirement 1: Price Drop & Mistake-Fare Sniper (Agent #41 — `/sniper`)
- **WHEN** a user sends `/sniper <destination> [month] [max_budget]` (Hebrew or English, e.g., `/sniper טוקיו אוקטובר 850$`), the bot SHALL parse destination, travel window, and numeric budget cap, persist an active watch in `sniper_watches`, and confirm with current baseline price and all-in baggage/FX estimate.
- **WHEN** a scan detects a fare `<= max_budget` OR a drop `>= 25%` below baseline (Mistake Fare), the service SHALL emit a Telegram flash-deal card with inline HITL buttons (`sn_check:<id>`, `sn_baggage:<id>`, `sn_pause:<id>`).
- **WHEN** a user clicks `sn_pause:<id>`, the watch SHALL be deactivated idempotently and cross-chat callback tampering SHALL be rejected.

## Requirement 2: Live GPS Audio Tour Guide (Agent #42 — `/guide`)
- **WHEN** a user sends `/guide on` (or `/guide <city>`) and shares Telegram `live_location`, the service SHALL match POIs within `250m` using Haversine distance.
- **WHEN** a new POI is matched and not in the 30-minute per-chat cooldown map, the bot SHALL generate a concise Hebrew storytelling script (<= 80 words) and deliver it via `sendVoice` (OGG/Opus, <= 1MB) plus an HTML caption with a nearby cafe/photo tip.
- **MUST NOT** persist raw `lat`/`lon` coordinates to the database or write them to INFO/ERROR logs.

## Requirement 3: Flight Delay & Crisis Compensation Agent (Agent #43 — `/claim`)
- **WHEN** a user sends `/claim <flight_no> <delay_hours> [distance_km]` or uploads a Boarding Pass image in claim mode, the agent SHALL extract flight details, enforce the 5MB/magic-byte media guard, and redact PNR/passport numbers from logs.
- **SHALL** evaluate eligibility under both **Israeli Aviation Services Law (חוק טיבי)** and **EU Regulation 261/2004**, returning exact statutory tier amounts in ILS and EUR (e.g., `1,440 ₪` / `2,310 ₪` / `3,460 ₪` and `€250` / `€400` / `€600` bands depending on distance and delay/cancellation rules) alongside an explicit non-legal-advice disclaimer.
- **SHALL** provide an inline HITL button (`cl_draft:<id>`) that generates a ready-to-send Hebrew/English demand letter and optional email draft without auto-sending.

## Requirement 4: Dynamic Shabbat & Kosher Concierge (Agent #44 — `/shabbat`)
- **WHEN** a user sends `/shabbat <city> [YYYY-MM-DD]`, the agent SHALL return candle-lighting time, Havdalah time, and a walking-distance (`<= 1.8km`) list of Chabad houses and kosher dining options with walking duration in minutes.
- **WHEN** a user activates `/shabbat remind <city>`, the service SHALL register a T-2h pre-Shabbat checklist reminder (mechanical hotel room key, offline maps, Shabbat elevator/lights, flight check).

## Requirement 5: Auto Travel Diary & Blender 3D Memory Reel (Agent #45 — `/diary`)
- **WHEN** a user activates `/diary start [trip_title]` and sends photos or voice notes in the chat, the service SHALL store sanitized captions/transcripts and detected city stops in `trip_diary_entries`.
- **WHEN** the user runs `/diary summary`, the bot SHALL compile an RTL Hebrew daily highlights recap.
- **WHEN** the user runs `/diary export`, the service SHALL generate an HTML/PDF trip journal AND offer an inline button (`dy_blender:<trip_id>`) that dispatches the visited stops to **Agent #40 (`generate_blender_city_tour_video`)** on the live Blender 5.3 RTX 5060 Worker.

## Requirement 6: Smart Scam, Taxi & Exchange Rate Radar (Agent #46 — `/radar`)
- **WHEN** a user sends `/radar <city> <item_or_route> <quoted_price>` or uploads a photo of a currency exchange board / price menu in radar mode, the agent SHALL compare the quote against mid-market FX rates or local taxi/Uber/Bolt benchmarks.
- **SHALL** compute the percentage markup, classify the quote as `FAIR` (`<= 10%`), `SLIGHTLY_HIGH` (`11–25%`), or `TOURIST_TRAP` (`> 25%`), and return a polite local-language negotiation phrase with an optional `sendVoice` pronunciation button (`rd_voice:<id>`).

## Requirement 7: API, MCP & Testing Contracts
- **SHALL** expose REST endpoints under `/api/v1/swarm-v2/{sniper,guide,claim,shabbat,diary,radar}`.
- **SHALL** register 6 new MCP tools (`#21`–`#26`) in `backend/app/mcp_server.py`.
- **SHALL** include `backend/tests/test_telegram_super_swarm_v2.py` with >= 18 passing deterministic tests covering all 6 agents, privacy/security guards, HITL callbacks, and MCP registrations.
