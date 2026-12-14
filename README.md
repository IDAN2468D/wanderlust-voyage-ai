<div align="center">

# 🌍 Wanderlust Voyage AI

![Wanderlust Voyage AI Banner](https://images.unsplash.com/photo-1507525428034-b723cf961d3e?q=80&w=1920&auto=format&fit=crop)

### **Autonomous 33-Agent Travel, Hybrid Search, Agentic Commerce & Telegram-to-Swarm Platform (`V13.0`)**

*Spec-First multi-agent travel intelligence powered by **33 Cooperating AI Agents**, **Google Gemini 3.5**, **Elasticsearch 8 Hybrid Search (BM25 + 768d kNN RRF)**, **Telegram-to-Swarm Multimodal & HITL Concierge (`@wanderlust_voyage_ai_bot`)**, **ACP/UCP Delegated Commerce**, **Vision Lookbook Matching**, **Next.js 15 (BiDi RTL/LTR)** & **FastAPI**.*

[![CI - Multi-Agent Travel Planner](https://github.com/IDAN2468D/wanderlust-voyage-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/IDAN2468D/wanderlust-voyage-ai/actions/workflows/ci.yml)
[![Next.js 15](https://img.shields.io/badge/Next.js-15-000000?style=for-the-badge&logo=next.js&logoColor=white)](https://nextjs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Elasticsearch 8](https://img.shields.io/badge/Elasticsearch-8.15_Hybrid_kNN-005571?style=for-the-badge&logo=elasticsearch&logoColor=white)](https://www.elastic.co/)
[![PostgreSQL 16](https://img.shields.io/badge/PostgreSQL-16-336791?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Docker & Kubernetes](https://img.shields.io/badge/Docker_%26_Kubernetes-Ready-2496ED?style=for-the-badge&logo=kubernetes&logoColor=white)](k8s/)
[![Resend](https://img.shields.io/badge/Resend-RTL_Email-111111?style=for-the-badge&logo=resend&logoColor=white)](https://resend.com/)
[![Telegram Bot API](https://img.shields.io/badge/Telegram_Bot_API-@wanderlust__voyage__ai__bot-26A5E4?style=for-the-badge&logo=telegram&logoColor=white)](https://core.telegram.org/bots/api)
[![Pytest 103/103](https://img.shields.io/badge/Pytest-103%2F103_Passing-2EA44F?style=for-the-badge&logo=pytest&logoColor=white)](#-testing--verification)

[🏗️ Architecture](#️-architecture) • [✨ Feature Highlights](#-feature-highlights) • [🤖 33 Agents](#-33-agent-ecosystem) • [🚀 Quick Start](#-quick-start) • [📡 API Reference](#-api-endpoints) • [🔐 Environment Variables](#-environment-variables) • [🧪 Testing](#-testing--verification)

[🌐 Live Frontend](https://wanderlust-frontend-rvw9.onrender.com) • [⚡ Live Render API](https://wanderlust-voyage-ai.onrender.com) • [📚 Swagger Docs](https://wanderlust-voyage-ai.onrender.com/docs) • [🧭 Agent Registry (33)](.agents/agents.json)

</div>

---

## 🏗️ Architecture

```mermaid
flowchart LR
    subgraph Clients["Client Surfaces"]
        Web["Next.js 15 Frontend (Render / Local RTL & LTR)"]
        TG["Telegram Bot (@wanderlust_voyage_ai_bot) — Dual-Mode Webhook & Polling"]
    end

    subgraph Core["FastAPI Multi-Agent Backend (Python 3.12)"]
        Orch["33-Agent Orchestrator & Critic Gate"]
        ElasticAgent["Agent #32: Elastic Hybrid Search"]
        TGBot["Agent #33: Telegram-to-Swarm Concierge (Multimodal + HITL)"]
        MCP["FastMCP Server (11 Tools)"]
    end

    subgraph DataAI["Data, Search, Messaging & AI"]
        ES[("Elasticsearch 8.15 (BM25 + 768d kNN RRF)")]
        PG[("PostgreSQL 16 (Sessions, Watchers, Subscribers)")]
        Resend["Resend API (Curated RTL HTML Email)"]
        Gemini["Google Gemini 3.5 (Reasoning, Audio & 768d Embeddings)"]
    end

    Web -->|"REST / SSE / Zod"| Orch
    TG -->|"Webhook (Render) / Polling (K8s)"| TGBot
    TGBot --> Orch
    Orch --> ElasticAgent
    Orch --> MCP

    ElasticAgent <-->|"Hybrid RRF + Facets + Geo"| ES
    Orch <-->|"State & Personal RAG"| PG
    TGBot -->|"Subscribers & Digests"| PG
    TGBot -->|"Send Deal Cards"| Resend
    Orch <-->|"LLM & Embeddings"| Gemini
```

---

## ✨ Feature Highlights

| Track / Capability | Agent(s) | Highlights |
|---|---|---|
| **33-Agent Autonomous Ecosystem** | `#1–#33` | Spec-First multi-agent swarm with real-time SSE deliberation (`AgentStreamLogs`), **Trip Critic** auto-repair gate (`#18`), Ben Gurion (`TLV`) holiday & baggage board (`#2`), Shabbat/Halacha radius (`#20`), Group Split (`#21`), Vision Lookbook (`#28`), ACP/UCP Delegated Checkout (`#26`), and 14/30-day Price Drop Guard in `₪` (`#29`). |
| **Sprint 11 — Elasticsearch 8 Hybrid Search** | `#32` | Bilingual `wanderlust_vacations_v1` index combining fuzzy **BM25 + 768d Cosine kNN** via **Reciprocal Rank Fusion (`RRF k=60`)**, `<15ms` Edge N-Gram autocomplete, live faceted aggregations (`₪` ceiling, styles, Shabbat), `geo_point` landmark proximity, and automatic zero-downtime in-memory fallback. |
| **Sprint 12 — Telegram-to-Email Vacation Bot** | `#33` | Live `@wanderlust_voyage_ai_bot` supporting **Dual-Mode** execution (Production Webhook on Render + Local Polling Worker on Docker K8s). Commands: `/start`, `/search`, `/deals`, `/setemail`, `/alerts`. Interactive inline buttons: **`📧 שלח למייל`** (instant Resend RTL HTML deal digest) and **`🔔 עקוב אחר דילים`** (PostgreSQL-backed alert subscriptions). |
| **Sprint 13 — Telegram-to-Swarm Concierge, Multimodal & HITL** | `#33, #28, #27, #26, #17, #29` | Deep Swarm integration via `/plan` & natural-language routing to `run_trip_chat` (`tg:{chat_id}`) with progressive status updates & Markdown-to-Telegram-HTML rendering; **Multimodal** Photo Lookbook (`Agent #28` `decompose_travel_screenshot`) & Voice/Audio transcription (`google-genai` `gemini-3.5-flash-lite` + deterministic offline fallback); **HITL Approval Cards** (`PendingActionModel`, `hitl_ok:`/`hitl_no:` with chat ownership & double-tap idempotency guards); `/watch` watchdog (`Agent #27`) & Hebrew/English `is_help_intent`; strictly `<= 200 LOC` modular architecture under [`backend/app/bot/`](backend/app/bot/). |
| **Liquid Glass 4.0 Pro & BiDi UX** | Frontend | Next.js 15 App Router + React 19 + Framer Motion with instant Hebrew (`RTL`) ↔ English (`LTR`) switching, Israeli `DD/MM/YYYY` formatting, tri-currency FX (`₪`, `$`, `€`), IndexedDB offline pass vault, and `.ics` / Google Workspace exports. |

### 📲 Telegram Bot Commands, Multimodal & HITL Actions (`Agent #33`)

| Command / Input / Action | Behavior |
|---|---|
| `/start`, `/help`, or natural-language help (`is_help_intent`) | Sends Hebrew/English onboarding guide (also triggered by phrases like *"מה אתה יודע לעשות?"* / *"what can you do"*) and registers the subscriber in PostgreSQL. |
| `/plan <prompt>` or multi-day travel prompt | Routes to `orchestrator.run_trip_chat(session_id="tg:{chat_id}")` with progressive typing/status updates, Markdown-to-Telegram-HTML formatting, and inline `📧 שלח סיכום למייל` (`swarm_email:`) + `🔔 צור התראת מחיר` (`watch_session:`) buttons. |
| `/search <query>` | Runs bilingual **Elasticsearch 8 Hybrid Search** (e.g., `/search פראג זוגי עד 4000`) and returns interactive vacation deal cards. |
| `/watch <prompt>` | Creates a proactive **Interests Watchdog** (`Agent #27`) alert linked to `chat_id` for price drops & Shabbat-friendly deals. |
| `/deals` | Fetches top curated TLV vacation deals ranked by value and availability. |
| `/setemail <address>` | Saves the user's preferred email address for 1-tap RTL HTML package forwarding. |
| `/alerts on \| off` | Toggles proactive deal broadcast alerts for the chat. |
| 📸 Photo Upload (Screenshot Lookbook) | Downloads the image, runs `Agent #28` (`decompose_travel_screenshot`), and replies with detected destination, `Fit Accuracy Score %`, `-10%` Lookbook hotspots, and matching catalog deals. |
| 🎙️ Voice / Audio Note | Downloads OGG/MP3, transcribes Hebrew/English via `google-genai` (`gemini-3.5-flash-lite`, with deterministic offline fallback), echoes the transcript, and routes to Swarm or Hybrid Search. |
| Inline `✅ אשר וביצוע` / `❌ בטל` (`hitl_ok:` / `hitl_no:`) | Resolves `PendingActionModel` HITL approval cards (ACP Checkout, Disruption Replan, Price Guard Claim) with `chat_id` ownership & double-tap idempotency guards, editing the card in-place with the final receipt. |
| Inline `📧 שלח למייל` / `🔔 עקוב אחר דילים` | Dispatches a styled RTL HTML vacation dossier via **Resend** or enables deal-watch tracking for that package. |

---

## 🤖 33-Agent Ecosystem

All **33 agents** are registered in [`.agents/agents.json`](.agents/agents.json) and verified by [`.agents/scripts/verify_agent_suite.py`](.agents/scripts/verify_agent_suite.py).

<details>
<summary><strong>View Full 33-Agent Roster (#1–#33)</strong></summary>

| # | Agent | Codename | Module |
|---:|---|---|---|
| 1 | 🧭 Master Orchestrator | `wanderlust-orchestrator` | [`orchestrator.py`](backend/app/agents/orchestrator.py) |
| 2 | 🛫 TLV Holiday Flight Specialist | `tlv-holiday-flight-specialist` | [`tlv_flight_board_tools.py`](backend/app/tools/tlv_flight_board_tools.py) |
| 3 | ✈️ Flight Specialist | `flight-specialist` | [`flight_tools.py`](backend/app/tools/flight_tools.py) |
| 4 | 🏨 Places & Hotel Specialist | `places-specialist` | [`places_tools.py`](backend/app/tools/places_tools.py) |
| 5 | ⛅ Weather & Packing Specialist | `weather-packing-specialist` | [`weather_tools.py`](backend/app/tools/weather_tools.py) |
| 6 | 🛡️ Safety Advisory Specialist | `safety-advisory-specialist` | [`safety_tools.py`](backend/app/tools/safety_tools.py) |
| 7 | 🎭 Culture & Events Specialist | `culture-events-specialist` | [`events_tools.py`](backend/app/tools/events_tools.py) |
| 8 | 💰 Budget Optimizer | `budget-optimizer` | [`budget_tools.py`](backend/app/tools/budget_tools.py) |
| 9 | 🚇 Transit Navigator | `transit-navigator` | [`transit_tools.py`](backend/app/tools/transit_tools.py) |
| 10 | 🍽️ Culinary & Kosher Specialist | `culinary-kosher-specialist` | [`culinary_tools.py`](backend/app/tools/culinary_tools.py) |
| 11 | 🛍️ Shopping & Tax-Free Specialist | `shopping-taxfree-specialist` | [`shopping_tools.py`](backend/app/tools/shopping_tools.py) |
| 12 | 📅 Calendar & Workspace Syncer | `calendar-workspace-syncer` | [`calendar_tools.py`](backend/app/tools/calendar_tools.py) |
| 13 | 🚨 Ground Sentinel | `ground-sentinel` | [`sentinel_tools.py`](backend/app/tools/sentinel_tools.py) |
| 14 | 📱 WhatsApp Concierge Butler | `whatsapp-concierge-butler` | [`briefing_tools.py`](backend/app/tools/briefing_tools.py) |
| 15 | 🧠 Knowledge RAG Specialist | `knowledge-rag-specialist` | [`retriever.py`](backend/app/rag/retriever.py) |
| 16 | 🧩 Reasoning Audit Specialist | `reasoning-audit-specialist` | [`reasoning.py`](backend/app/agents/reasoning.py) |
| 17 | 🔄 Trip Disruption Re-Plan Specialist | `trip-disruption-replan-specialist` | [`replan_tools.py`](backend/app/tools/replan_tools.py) |
| 18 | ✅ Trip Critic Meta-Agent | `trip-critic-meta-agent` | [`critic.py`](backend/app/agents/critic.py) |
| 19 | 🪪 Travel Memory Specialist | `travel-memory-specialist` | [`memory_tools.py`](backend/app/tools/memory_tools.py) |
| 20 | 🕯️ Shabbat & Halacha Strategist | `shabbat-halacha-specialist` | [`shabbat_halacha_tools.py`](backend/app/tools/shabbat_halacha_tools.py) |
| 21 | 👥 Group Split Specialist | `group-split-specialist` | [`group_split_tools.py`](backend/app/tools/group_split_tools.py) |
| 22 | 📶 Connectivity & Mobility Specialist | `connectivity-mobility-specialist` | [`connectivity_mobility_tools.py`](backend/app/tools/connectivity_mobility_tools.py) |
| 23 | ⚖️ Protection & Rerouting Specialist | `protection-rerouting-specialist` | [`protection_rerouting_tools.py`](backend/app/tools/protection_rerouting_tools.py) |
| 24 | 💎 Loyalty & Vault Specialist | `loyalty-vault-specialist` | [`loyalty_vault_tools.py`](backend/app/tools/loyalty_vault_tools.py) |
| 25 | 🛎️ Post-Booking Concierge Watchdog | `post-booking-concierge-watchdog` | [`concierge_tools.py`](backend/app/tools/concierge_tools.py) |
| 26 | 🌐 External Agent Handshake (ACP/UCP) | `external-agent-handshake-specialist` | [`acp_gateway_tools.py`](backend/app/tools/acp_gateway_tools.py) |
| 27 | 🛰️ Interests Watchdog Scout | `interests-watchdog-specialist` | [`interests_scout_tools.py`](backend/app/tools/interests_scout_tools.py) |
| 28 | 📸 Vision Lookbook Matcher | `vision-lookbook-specialist` | [`vision_trip_tools.py`](backend/app/tools/vision_trip_tools.py) |
| 29 | 🛡️ Post-Booking Price Drop Guard | `post-booking-price-guard-specialist` | [`price_guard_tools.py`](backend/app/tools/price_guard_tools.py) |
| 30 | ⚡ Travel Pulse Autopilot | `travel-pulse-autopilot-specialist` | [`pulse_negotiator_tools.py`](backend/app/tools/pulse_negotiator_tools.py) |
| 31 | 🤝 Bundle Deal Negotiator | `bundle-deal-negotiator-specialist` | [`pulse_negotiator_tools.py`](backend/app/tools/pulse_negotiator_tools.py) |
| 32 | 🔍 Elastic Vacation Search Specialist | `elastic-vacation-search-specialist` | [`elasticsearch_vacation_tools.py`](backend/app/tools/elasticsearch_vacation_tools.py) |
| 33 | 📲 Telegram Vacation Relay Specialist | `telegram-vacation-relay-specialist` | [`telegram_service.py`](backend/app/bot/telegram_service.py) |

</details>

---

## 🚀 Quick Start

### 1. Docker Desktop Kubernetes (`k8s/`) — Recommended Local Cluster ☸️

Deploys **PostgreSQL 16**, **Elasticsearch 8.15**, **FastAPI Backend** (`localhost:8001`), and the dedicated **Telegram Polling Worker** (`app.bot.polling_runner`) into the `wanderlust` namespace.

```powershell
# 1. Build local backend image & apply all manifests in k8s/
.\k8s\deploy-docker-k8s.ps1

# 2. (Optional) Patch live API keys into Kubernetes Secret (never commit real secrets)
kubectl -n wanderlust patch secret wanderlust-secrets -p '{
  "stringData": {
    "GEMINI_API_KEY": "<YOUR_GEMINI_API_KEY>",
    "RESEND_API_KEY": "<YOUR_RESEND_API_KEY>",
    "TELEGRAM_BOT_TOKEN": "<YOUR_TELEGRAM_BOT_TOKEN>",
    "TELEGRAM_WEBHOOK_SECRET": "<YOUR_WEBHOOK_SECRET>",
    "TELEGRAM_DEFAULT_CHAT_ID": "<YOUR_CHAT_ID>",
    "TELEGRAM_DEFAULT_EMAIL": "<YOUR_EMAIL>"
  }
}'

# 3. Restart backend & bot pods to pick up patched secrets
kubectl -n wanderlust rollout restart deployment/wanderlust-backend deployment/wanderlust-telegram-bot
```

**Verify Local K8s Deployment:**
- Backend Health: `http://localhost:8001/health`
- Telegram Bot & Subscriber Status: `http://localhost:8001/api/telegram/status`

---

### 2. Docker Compose (Full Stack) 🐳

```bash
git clone https://github.com/IDAN2468D/wanderlust-voyage-ai.git
cd wanderlust-voyage-ai

cp .env.example .env
cp backend/.env.example backend/.env

docker compose up --build
```

- **Frontend Portal & Discover Hub:** `http://localhost:3000` • `http://localhost:3000/discover`
- **FastAPI Backend & Swagger:** `http://localhost:8000` • `http://localhost:8000/docs`
- **Elasticsearch 8.15 Cluster:** `http://localhost:9200` (`wanderlust_vacations_v1`)

---

### 3. Render Production Deployment ☁️

Production infrastructure is defined declaratively in [`render.yaml`](render.yaml) (Python 3.12 FastAPI Web Service + managed PostgreSQL 16 database).

- **Live Frontend:** [https://wanderlust-frontend-rvw9.onrender.com](https://wanderlust-frontend-rvw9.onrender.com)
- **Live Backend API:** [https://wanderlust-voyage-ai.onrender.com](https://wanderlust-voyage-ai.onrender.com)
- **Swagger OpenAPI Docs:** [https://wanderlust-voyage-ai.onrender.com/docs](https://wanderlust-voyage-ai.onrender.com/docs)

**Configure Telegram Production Webhook:**
Set `TELEGRAM_BOT_TOKEN` and `TELEGRAM_WEBHOOK_SECRET` in the Render Dashboard, then register the webhook with Telegram (verified via `X-Telegram-Bot-Api-Secret-Token`):

```bash
curl -X POST "https://api.telegram.org/bot<YOUR_TELEGRAM_BOT_TOKEN>/setWebhook" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://wanderlust-voyage-ai.onrender.com/api/telegram/webhook",
    "secret_token": "<YOUR_WEBHOOK_SECRET>"
  }'
```

---

## 📡 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Service health, build metadata, and active Gemini model posture |
| `GET` | `/api/v1/trips/stream` | Real-time SSE stream of multi-agent deliberation & Track H stages |
| `POST` | `/api/v1/trips/plan` | Synchronous itinerary generation with Trip Critic audit & `track_h_insights` |
| `POST` | `/api/v1/search/vacations` | **Elasticsearch 8 Hybrid Search** (`BM25 + 768d kNN RRF`, facets, `geo_point` radius) |
| `GET` | `/api/v1/search/vacations/autocomplete` | Sub-15ms bilingual Edge N-Gram & IATA autocomplete |
| `GET` / `POST` | `/api/v1/search/vacations/status` & `/reindex` | Cluster/hybrid engine telemetry & bulk index seeding |
| `GET` | `/api/telegram/status` | Telegram bot live/simulated mode, `swarm_bridge_ready`, `multimodal_enabled`, connection health & subscriber counts |
| `POST` | `/api/telegram/webhook` | Telegram Bot API webhook receiver (`photo`, `voice`, `audio`, `/plan`, `/watch`, `hitl_ok:`, `hitl_no:`; enforces `X-Telegram-Bot-Api-Secret-Token`) |
| `POST` | `/api/telegram/hitl-push` | Push a `PendingActionModel` HITL approval card to a Telegram `chat_id` (`acp_checkout`, `replan_day`, `price_guard_claim`) |
| `POST` | `/api/telegram/send-vacation` | Push a catalog package or search query to Telegram (with optional RTL email) |
| `POST` | `/api/telegram/broadcast-deals` | Trigger proactive hot-deals broadcast to all subscribers with alerts enabled |
| `GET` / `POST` | `/.well-known/agent-commerce.json` & `/api/v1/acp/*` | Signed ACP/UCP commerce manifest, `DelegatedSpendToken` (`₪`) & atomic checkout |
| `POST` | `/api/v1/vision-trip/decompose-screenshot` | Screenshot-to-Trip hotspot extraction (`-10%` bundles) & fit assessment |
| `GET` / `POST` | `/api/v1/interests` & `/api/v1/price-guard` | Proactive Travel Interest watchers & 14/30-day Price Drop Protection (`₪`) |
| `POST` | `/api/v1/trips/{session_id}/replan` & `/group-split` | Stateful day/slot replanner & multi-traveler settlement ledger |
| `GET` | `/api/v1/ops/live-pulse` & `/api/v1/ops/metrics` | Live TLV FX rates & **33-agent** operational telemetry |

> **🔌 FastMCP Server ([`travel_mcp_server.py`](backend/app/mcp/travel_mcp_server.py)):** Exposes **11 MCP tools** including `search_flights`, `get_destination_weather`, `calculate_trip_budget`, `search_travel_knowledge`, `replan_trip_day`, `get_booking_readiness_timeline`, `get_acp_commerce_manifest`, `create_travel_interest_watcher`, `decompose_travel_screenshot`, `scan_booking_price_drops`, and `search_vacations_elasticsearch`.

---

## 🔐 Environment Variables

Configure via `.env`, Render Dashboard, or Kubernetes `wanderlust-secrets` (placeholders shown — **never commit real keys**):

| Variable | Example / Placeholder | Purpose |
|---|---|---|
| `DATABASE_URL` | `postgresql+psycopg2://user:pass@host:5432/travel_agent_db` | PostgreSQL 16 connection string (falls back to SQLite locally) |
| `ELASTICSEARCH_URL` | `http://elasticsearch:9200` | Elasticsearch 8.15 endpoint (auto-falls back to in-memory 768d hybrid) |
| `ELASTICSEARCH_INDEX` | `wanderlust_vacations_v1` | Target vacation catalog index name |
| `GEMINI_API_KEY` | `<YOUR_GEMINI_API_KEY>` | Google Gemini 3.5 (`gemini-3.5-flash` / `gemini-3.5-flash-lite`) key for reasoning, audio transcription & 768d embeddings (optional offline fallback) |
| `JWT_SECRET_KEY` | `<MIN_32_CHAR_RANDOM_SECRET>` | Signing secret for session & auth JWTs |
| `RESEND_API_KEY` | `<YOUR_RESEND_API_KEY>` | Resend API key for RTL HTML vacation email digests |
| `RESEND_FROM_EMAIL` | `Wanderlust Voyage AI <onboarding@resend.dev>` | Verified sender address for outbound emails |
| `TELEGRAM_BOT_TOKEN` | `<YOUR_TELEGRAM_BOT_TOKEN>` | BotFather token for `@wanderlust_voyage_ai_bot` (runs in offline simulation if empty) |
| `TELEGRAM_WEBHOOK_SECRET` | `<YOUR_WEBHOOK_SECRET>` | Shared secret validated via `X-Telegram-Bot-Api-Secret-Token` on `/api/telegram/webhook` |
| `TELEGRAM_DEFAULT_CHAT_ID` | `<YOUR_CHAT_ID>` | Default Telegram chat ID for `/api/telegram/send-vacation` fallback |
| `TELEGRAM_DEFAULT_EMAIL` | `<YOUR_EMAIL>` | Fallback recipient email when a subscriber has not set `/setemail` |
| `FRONTEND_URL` | `https://wanderlust-frontend-rvw9.onrender.com` | Base frontend URL embedded in Telegram cards & email CTAs |
| `ALLOWED_ORIGINS` | `https://wanderlust-frontend-rvw9.onrender.com,http://localhost:3000` | Comma-separated CORS allowlist |

---

## 🧪 Testing & Verification

All **103 backend tests** run deterministically with **built-in offline simulation fallback** — no live Gemini, Resend, Telegram, or Elasticsearch credentials are required. All modules under `backend/app/bot/*.py` adhere to a strict `<= 200 LOC` ceiling.

```bash
# 1. Full Backend Pytest Suite (103/103 Passing) + Syntax & Lint Checks
backend/.venv/bin/pytest backend/tests/ -v
backend/.venv/bin/python -m compileall -q backend/app
backend/.venv/bin/python -m flake8 backend/app backend/tests --select=E9,F63,F7,F82 --show-source

# 2. Spec-First Agent & Skills Registry Verification (33 Agents)
python3 .agents/scripts/verify_agent_suite.py

# 3. Frontend TypeScript Strict Check & Next.js 15 Production Build
cd frontend && npx tsc --noEmit && npm run build
```

---

<div align="center">

Distributed under the **MIT License** • See [`LICENSE`](LICENSE) for details.

**Built with ❤️ for travelers worldwide by the Wanderlust Voyage AI Team.**

</div>
