# Proposal: Telegram Super-Swarm V2 (Agents #41–#46 & MCP #21–#26)

## 1. Context & Problem Statement
Wanderlust Voyage AI already provides 40 specialized agents, 20 MCP tools, a Telegram Super-Concierge (`/plan`, `/deals`, `/watch`, `/visa`, `/calendar`, `/poll`, `/split`, `/sos`, `/morning`, `/translate`, `/voice`, `/phrasebook`, `/tourvideo`), and a live Blender 5.3 RTX 5060 GPU Worker bridged to Render via Tailscale Funnel.

However, travelers still switch between external apps during three high-friction moments:
1. **Pre-trip deal hunting & pricing**: manually checking mistake fares, baggage fees, and FX markups.
2. **In-destination live assistance**: needing hands-free audio storytelling while walking, verifying Shabbat/Kosher logistics within walking distance, and avoiding taxi/exchange tourist traps on the spot.
3. **Disruptions & post-trip wrap-up**: calculating flight delay compensation under Israeli Aviation Services Law (חוק טיבי) and EU261, and turning scattered chat photos/voice notes into a cohesive trip diary and 3D memory video.

## 2. Proposed Solution
Introduce **Telegram Super-Swarm V2** — six autonomous, modular agents (`Agent #41`–`#46`) exposed simultaneously via Telegram Bot commands/callbacks, FastAPI `/api/v1/swarm-v2/*` endpoints, and 6 new MCP tools (`#21`–`#26`):

| Agent # | Command | Name | Core Capability | MCP Tool (#) |
| :--- | :--- | :--- | :--- | :--- |
| **#41** | `/sniper` | Price Drop & Mistake-Fare Sniper | Autonomous fare/budget watcher with true all-in cost (baggage + FX) and HITL lock/check alerts | `create_price_sniper_watch` (#21) |
| **#42** | `/guide` | Live GPS Audio Tour Guide | Zero-persistence Live Location POI detector sending 30s Hebrew `sendVoice` stories + local tips | `trigger_gps_audio_guide` (#22) |
| **#43** | `/claim` | Flight Delay & Crisis Compensation | Boarding-pass Vision or command parser evaluating Israeli Aviation Law (חוק טיבי) & EU261 + HITL claim letter draft | `evaluate_flight_compensation_claim` (#23) |
| **#44** | `/shabbat` | Dynamic Shabbat & Kosher Concierge | Candle-lighting/Havdalah times, walking-distance Chabad/Kosher spots (`<=1.8km`), T-2h pre-Shabbat checklist | `get_shabbat_kosher_concierge` (#24) |
| **#45** | `/diary` | Auto Travel Diary & 3D Memory Reel | Collects trip chat photos/voice notes into daily RTL summaries, PDF/HTML album export, and Blender 5.3 MP4 trigger | `compile_trip_memory_diary` (#25) |
| **#46** | `/radar` | Scam, Taxi & FX Rate Radar | Photo/text analyzer comparing exchange boards & taxi quotes vs. real mid-market/local rates + local bargaining audio | `analyze_tourist_price_radar` (#26) |

## 3. Non-Goals
- No autonomous payment execution or airline claim auto-submission (strict HITL approval required before any external email/booking action).
- No persistent storage of raw user GPS coordinates (Agent #42 uses ephemeral in-memory TTL only).
- No legal representation (Agent #43 provides structured statutory estimates with an explicit non-legal-advice disclaimer).

## 4. Success Criteria
- All 6 Telegram commands (`/sniper`, `/guide`, `/claim`, `/shabbat`, `/diary`, `/radar`) and inline callbacks (`sn_`, `gd_`, `cl_`, `sh_`, `dy_`, `rd_`) work end-to-end in live and simulation modes.
- Every new Python module adheres strictly to the `<= 200 LOC` modular cap.
- All 6 new MCP tools (`#21`–`#26`) are registered and callable in `backend/app/mcp_server.py`.
- `pytest` passes 100% (existing 171 tests + >= 18 new Swarm V2 tests) with zero external network flakiness in CI.
