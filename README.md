<div align="center">

# 🌍 Wanderlust Voyage AI

![Wanderlust Voyage AI Banner](https://images.unsplash.com/photo-1507525428034-b723cf961d3e?q=80&w=1920&auto=format&fit=crop)

### **Autonomous 36-Agent Travel Intelligence, Editorial Luxury UI V6, A2A Gateway & Telegram Super-Concierge (`V15.0`)**

*Spec-First multi-agent travel platform powered by **36 Cooperating AI Agents**, **Google Gemini 3.5 (`gemini-3.5-flash-lite`)**, **Editorial Luxury UI V6 (Light Editorial + Dark Mode)**, **Elasticsearch 8 Hybrid Search (BM25 + 768d kNN RRF)**, **Telegram Super-Concierge (`@wanderlust_voyage_ai_bot`)**, **A2A Protocol Gateway**, **Menu & Receipt Vision Scanner**, **ACP/UCP Delegated Commerce**, **Next.js 15 (BiDi RTL/LTR)** & **FastAPI**.*

[![CI - Multi-Agent Travel Planner](https://github.com/IDAN2468D/wanderlust-voyage-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/IDAN2468D/wanderlust-voyage-ai/actions/workflows/ci.yml)
[![Next.js 15](https://img.shields.io/badge/Next.js-15-000000?style=for-the-badge&logo=next.js&logoColor=white)](https://nextjs.org/)
[![React 19](https://img.shields.io/badge/React-19-149ECA?style=for-the-badge&logo=react&logoColor=white)](https://react.dev/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Elasticsearch 8](https://img.shields.io/badge/Elasticsearch-8.15_Hybrid_kNN-005571?style=for-the-badge&logo=elasticsearch&logoColor=white)](https://www.elastic.co/)
[![PostgreSQL 16](https://img.shields.io/badge/PostgreSQL-16-336791?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Docker & Kubernetes](https://img.shields.io/badge/Docker_%26_Kubernetes-Ready-2496ED?style=for-the-badge&logo=kubernetes&logoColor=white)](k8s/)
[![Resend](https://img.shields.io/badge/Resend-RTL_Email-111111?style=for-the-badge&logo=resend&logoColor=white)](https://resend.com/)
[![Telegram Bot API](https://img.shields.io/badge/Telegram_Bot_API-@wanderlust__voyage__ai__bot-26A5E4?style=for-the-badge&logo=telegram&logoColor=white)](https://core.telegram.org/bots/api)

[🏗️ Architecture](#️-architecture) • [✨ Feature Highlights](#-feature-highlights) • [🎨 Editorial Luxury UI V6](#-editorial-luxury-ui-v6) • [🤖 36 Agents](#-36-agent-ecosystem) • [🚀 Quick Start](#-quick-start) • [📡 API Reference](#-api-endpoints) • [🔐 Environment Variables](#-environment-variables) • [🧪 Testing](#-testing--verification)

[🌐 Live Frontend](https://wanderlust-frontend-rvw9.onrender.com) • [⚡ Live Render API](https://wanderlust-voyage-ai.onrender.com) • [📚 Swagger Docs](https://wanderlust-voyage-ai.onrender.com/docs) • [🧭 Agent Registry (36)](.agents/agents.json)

</div>

---

## 🏗️ Architecture

```mermaid
flowchart LR
    subgraph Clients["Client Surfaces"]
        Web["Next.js 15 + React 19 (Editorial Luxury UI V6 — Light & Dark, RTL/LTR)"]
        TG["Telegram Super-Concierge (@wanderlust_voyage_ai_bot) + Mini App"]
        ExtA2A["External A2A Agents (/.well-known/agent.json)"]
    end

    subgraph Core["FastAPI Multi-Agent Backend (Python 3.12)"]
        Orch["36-Agent Orchestrator & Trip Critic Gate"]
        ElasticAgent["Agent #32: Elastic Hybrid Search"]
        TGBot["Agent #33: Telegram Super-Concierge (Multimodal + HITL)"]
        A2A["Agent #35: A2A Protocol Gateway (SSE + SSRF Guards)"]
        Vision["Agent #36: Menu & Receipt Vision Scanner"]
        MCP["FastMCP Server (16 Tools)"]
    end

    subgraph DataAI["Data, Search, Messaging & AI"]
        ES[("Elasticsearch 8.15 (BM25 + 768d kNN RRF)")]
        PG[("PostgreSQL 16 (Sessions, Rooms, Watchers, Subscribers)")]
        Resend["Resend API (Liquid Glass 5.0 RTL HTML Email)"]
        Gemini["Google Gemini 3.5 (Reasoning, Vision, Audio & Embeddings)"]
    end

    Web -->|"REST / SSE / Zod"| Orch
    TG -->|"Webhook (Render) / Polling (K8s)"| TGBot
    ExtA2A <-->|"A2A Tasks / SSE"| A2A
    TGBot --> Orch
    TGBot --> Vision
    Orch --> ElasticAgent
    Orch --> A2A
    Orch --> MCP

    ElasticAgent <-->|"Hybrid RRF + Facets + Geo"| ES
    Orch <-->|"State, Rooms & Personal RAG"| PG
    TGBot -->|"Subscribers, Polls & Digests"| PG
    TGBot -->|"RTL HTML Digests"| Resend
    Orch <-->|"LLM, Vision & Embeddings"| Gemini
```

---

## ✨ Feature Highlights

| Track / Capability | Agent(s) | Highlights |
|---|---|---|
| **36-Agent Autonomous Ecosystem** | `#1–#36` | Spec-First multi-agent swarm with real-time SSE deliberation (`AgentStreamLogs`), **Trip Critic** auto-repair gate (`#18`), Ben Gurion (`TLV`) holiday & baggage board (`#2`), Shabbat/Halacha radius (`#20`), Group Split (`#21`), ACP/UCP Delegated Checkout (`#26`), and 14/30-day Price Drop Guard in `₪` (`#29`). |
| **Editorial Luxury UI V6 (`PR #25`)** | Frontend | Complete desktop & mobile redesign with **Light Editorial default** (Airbnb / Aman inspired warm alabaster `#FAF8F5`) + seamless **Dark Editorial toggle** (`#0B0F17`), zero-FOUC theme hydration, `MobileBottomSheet`, `MobileEditorialDock`, `EditorialSearchBar`, `TripDayRail`, `EditorialPageShell`, and full parity across all 11 routes & 16 shared/Track-H modals. |
| **Menu & Receipt Vision Scanner (`PR #17–#21`)** | `#36` | In-memory foreign restaurant menu translation with allergen & kosher-risk flags, itemized receipt parsing (`DD/MM/YYYY`) into `₪ / $ / €` totals (ISO 4217 currency normalization & payload sanitization), Telegram `/menu` & `/receipt` photo support, and direct push to **Live Group Trip Room**. |
| **A2A Protocol Gateway (`PR #16`)** | `#35` | Standard `/.well-known/agent.json` Agent Card, tenant-isolated A2A task lifecycle (`/api/v1/a2a/tasks/*`) with SSE streaming (`sendSubscribe`), outbound delegation to allowlisted external agents with SSRF guardrails, and deterministic offline fallback. |
| **Visa & Entry Compliance (`V14`)** | `#34` | Evaluates 6-month / 3-month passport validity, visa / ETA / ESTA / ETIAS / UK-ETA rules, dual-passport optimization, and multi-currency fees (`USD`/`EUR`/`ILS`) with privacy-by-design schemas (`VisaComplianceCard`). |
| **Reel-to-Itinerary, Import & Group Room (`V14`)** | `#4, #9, #21` | Social reel/URL-to-itinerary extraction with KML export (`/api/v1/reel-to-itinerary/*`), automated reservation import from files/Gmail (`/api/v1/reservations/*`), and real-time collaborative **Live Group Trip Room** (`/room/[token]`) with SSE + polling fallback, voting, shared packing list, and activity feed. |
| **Telegram Super-Concierge (`PR #23–#24`)** | `#33, #28, #27, #36` | Dual-mode `@wanderlust_voyage_ai_bot` (Render Webhook + K8s Polling), Tokyo catalog, live FX, Liquid Glass 5.0 RTL email summaries via **Resend**, Telegram Mini App WebApp bridge, **HITL Approval Cards**, voice/audio transcription (`gemini-3.5-flash-lite`), photo lookbooks, document imports, group polls, location concierge, and `/sos` briefings. |
| **Elasticsearch 8 Hybrid Search (`V11`)** | `#32` | Bilingual `wanderlust_vacations_v1` index combining fuzzy **BM25 + 768d Cosine kNN** via **Reciprocal Rank Fusion (`RRF k=60`)**, `<15ms` Edge N-Gram autocomplete, live faceted aggregations (`₪` ceiling, styles, Shabbat), `geo_point` landmark proximity, and automatic zero-downtime in-memory fallback. |

### 📲 Telegram Super-Concierge Commands & Multimodal Actions (`Agent #33`)

| Command / Input / Action | Behavior |
|---|---|
| `/start`, `/help`, or natural-language help | Sends bilingual Hebrew/English onboarding guide and registers the subscriber in PostgreSQL. |
| `/plan <prompt>` or multi-day travel prompt | Routes to `orchestrator.run_trip_chat(session_id="tg:{chat_id}")` with progressive updates, Telegram-HTML formatting, and 1-tap `📧 שלח סיכום למייל` + `🔔 צור התראת מחיר` buttons. |
| `/search <query>` | Runs bilingual **Elasticsearch 8 Hybrid Search** (e.g., `/search טוקיו זוגי עד 6000`) and returns interactive vacation deal cards. |
| `/watch <prompt>` | Creates a proactive **Interests Watchdog** (`Agent #27`) alert linked to `chat_id` for price drops & Shabbat-friendly deals. |
| `/deals` | Fetches top curated TLV vacation deals (including Tokyo catalog) ranked by value and availability. |
| `/visa <destination>` | Quick **Visa & Entry Compliance** (`Agent #34`) check for Israeli / dual passports. |
| `/calendar` | Generates an RFC 5545 `.ics` calendar export bridge for the active trip. |
| `/poll <topic>` | Launches an interactive group voting poll inside Telegram chats (`group_poll_handler.py`). |
| `/sos` | Sends emergency embassy numbers, ground sentinel advisories, and rapid briefing (`sos_briefing_handler.py`). |
| `/setemail <address>` / `/alerts on \| off` | Configures Resend RTL HTML email delivery and toggles proactive deal alerts. |
| 📸 Photo Upload (`/menu`, `/receipt`, or Lookbook) | In-memory routing to **Agent #36** (menu allergen/kosher flags & itemized receipt parsing) or **Agent #28** (`decompose_travel_screenshot` `-10%` hotspots & `Fit Accuracy Score %`). |
| 🎙️ Voice / Audio Note | Transcribes Hebrew/English via `google-genai` (`gemini-3.5-flash-lite`, with deterministic offline fallback) and routes to Swarm or Hybrid Search. |
| 📄 Document Upload / Location Pin | Imports travel reservations (`document_handler.py`) or surfaces nearby curated spots (`location_concierge_handler.py`). |
| Inline `✅ אשר וביצוע` / `❌ בטל` (`hitl_ok:` / `hitl_no:`) | Resolves `PendingActionModel` HITL approval cards with `chat_id` ownership & double-tap idempotency guards. |

---

## 🎨 Editorial Luxury UI V6

The frontend (`frontend/` — **Next.js 15 App Router**, **React 19**, **TypeScript**, **Tailwind CSS 3.4**) implements the **Editorial Luxury UI V6** design system (`openspec/changes/editorial-luxury-ui-v6/`):

- **Light Editorial Default (`:root`):** Warm Alabaster canvas (`#FAF8F5`), crisp white cards (`#FFFFFF`) with hairline borders, Warm Sand inputs (`#F3EFE9`), Espresso Ink (`#1C1917`), Mediterranean Deep Teal (`#0F766E`), and Burnished Gold/Terracotta (`#B45309`).
- **Dark Editorial Mode (`.dark`):** Refined Obsidian (`#0B0F17`), Slate surfaces (`#131A26` / `#1B2433`), Luminous Mint Teal (`#2DD4BF`), and Warm Champagne (`#E5B869`), toggled seamlessly via `ThemeContext` with a **zero-FOUC inline hydration script** in `layout.tsx`.
- **Desktop & Mobile Parity:**
  - **Desktop (`>= 1024px`):** Airy `72px` translucent sticky `Navbar` with centered `⌘K` omnibar pill, segmented Airbnb-style `EditorialSearchBar`, and 2-column magazine `TripResultView` with sticky `TripDayRail`.
  - **Mobile (`360px–430px`):** Minimal `56px` top bar, thumb-friendly 5-item `MobileEditorialDock` (`>= 44×44px` touch targets, `pb-safe`), native-feeling `MobileBottomSheet` drawers (`rounded-t-3xl`, drag handle, ESC/backdrop dismiss), and horizontal `.snap-strip` carousels with zero horizontal overflow.
- **Full-App Route Coverage (11 Routes):** `/` • `/discover` • `/destinations` • `/experiences` • `/flights` • `/trips` • `/room/[token]` • `/profile` • `/blog` • `/about` • `/login`
- **New Modular V6 Primitives (all strictly `<= 200 LOC`):** `tokens-v6.css`, `ThemeContext.tsx`, `ThemeToggle.tsx`, `MobileBottomSheet.tsx`, `MobileEditorialDock.tsx`, `EditorialPageShell.tsx`, `EditorialSearchBar.tsx`, and `TripDayRail.tsx`.
- **Localization & BiDi:** Full Hebrew (`RTL`, `dir="rtl"`) ↔ English (`LTR`, `dir="ltr"`), Israeli `DD/MM/YYYY` dates, tri-currency FX (`₪`, `$`, `€`) with `tabular-nums`, and logical Tailwind utilities.

---

## 🤖 36-Agent Ecosystem

All **36 agents** are registered in [`.agents/agents.json`](.agents/agents.json) and verified by [`.agents/scripts/verify_agent_suite.py`](.agents/scripts/verify_agent_suite.py).

<details>
<summary><strong>View Full 36-Agent Roster (#1–#36)</strong></summary>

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
| 34 | 🛂 Visa & Entry Compliance Specialist | `visa-entry-compliance-specialist` | [`visa_compliance_tools.py`](backend/app/tools/visa_compliance_tools.py) |
| 35 | 🔗 A2A Protocol Gateway Specialist | `a2a-protocol-gateway-specialist` | [`a2a_gateway_tools.py`](backend/app/tools/a2a_gateway_tools.py) |
| 36 | 🧾 Receipt & Menu Vision Specialist | `receipt-menu-vision-specialist` | [`receipt_menu_vision_tools.py`](backend/app/tools/receipt_menu_vision_tools.py) |

</details>

---

## 🚀 Quick Start

### 1. Local Development (Frontend + Backend) 💻

```bash
git clone https://github.com/IDAN2468D/wanderlust-voyage-ai.git
cd wanderlust-voyage-ai

# Frontend (Next.js 15 — Editorial Luxury UI V6)
cd frontend && npm install && npm run dev

# Backend (FastAPI — Python 3.12)
cd ../backend && cp .env.example .env
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

- **Frontend Portal & Discover Hub:** `http://localhost:3000` • `http://localhost:3000/discover`
- **FastAPI Backend & Swagger:** `http://localhost:8000` • `http://localhost:8000/docs`

### 2. Docker Desktop Kubernetes (`k8s/`) ☸️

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

### 3. Docker Compose (Full Stack) 🐳

```bash
cp .env.example .env
cp backend/.env.example backend/.env
docker compose up --build
```

- **Frontend Portal:** `http://localhost:3000`
- **FastAPI Backend & Swagger:** `http://localhost:8000/docs`
- **Elasticsearch 8.15 Cluster:** `http://localhost:9200` (`wanderlust_vacations_v1`)

### 4. Render Production Deployment ☁️

Production infrastructure is defined declaratively in [`render.yaml`](render.yaml) (Python 3.12 FastAPI Web Service + managed PostgreSQL 16).

- **Live Frontend:** [https://wanderlust-frontend-rvw9.onrender.com](https://wanderlust-frontend-rvw9.onrender.com)
- **Live Backend API:** [https://wanderlust-voyage-ai.onrender.com](https://wanderlust-voyage-ai.onrender.com)
- **Swagger OpenAPI Docs:** [https://wanderlust-voyage-ai.onrender.com/docs](https://wanderlust-voyage-ai.onrender.com/docs)

**Configure Telegram Production Webhook:**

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
| `GET` | `/health` | Service health, build metadata, active Gemini model & database backend |
| `POST` | `/api/auth/register`, `/login`, `/google`, `/forgot-password`, `/reset-password` | JWT & Google OAuth 2.0 authentication + password recovery |
| `GET` | `/api/v1/trips/stream` | Real-time SSE stream of multi-agent deliberation & Track-H stages |
| `POST` | `/api/v1/trips/plan` | Synchronous itinerary generation with Trip Critic audit & `track_h_insights` |
| `POST` | `/api/v1/search/vacations` | **Elasticsearch 8 Hybrid Search** (`BM25 + 768d kNN RRF`, facets, `geo_point` radius) |
| `GET` | `/api/v1/search/vacations/autocomplete` | Sub-15ms bilingual Edge N-Gram & IATA autocomplete |
| `GET` / `POST` | `/.well-known/agent.json` & `/api/v1/a2a/tasks/*` | **A2A Protocol Gateway** (`Agent #35`): Agent Card, `send`, `sendSubscribe` SSE, status & cancel |
| `POST` | `/api/v1/vision/scan-menu-receipt` | **Menu & Receipt Vision Scanner** (`Agent #36`): kosher/allergen flags & itemized receipt parsing |
| `POST` / `GET` | `/api/v1/compliance/visa-check` & `/visa-rules/meta` | **Visa & Entry Compliance** (`Agent #34`): passport validity, ETA/ESTA/ETIAS/UK-ETA rules |
| `POST` | `/api/v1/reel-to-itinerary/extract` & `/export-kml` | Extract multi-day itineraries from social reels & export Google Maps KML |
| `POST` | `/api/v1/reservations/import-file`, `/import-gmail`, `/confirm` | Automated booking import with conflict detection |
| `POST` / `GET` / `PATCH` / `DELETE` | `/api/v1/rooms/*` | **Live Group Trip Room** (`/room/[token]`): SSE events, activity feed, voting & shared packing |
| `POST` | `/api/v1/telegram/webapp/verify` | Telegram Mini App WebApp `initData` verification |
| `GET` / `POST` | `/api/telegram/status`, `/webhook`, `/hitl-push`, `/send-vacation`, `/broadcast-deals`, `/send-morning-briefings` | Telegram Super-Concierge webhook, HITL approval cards, deal broadcasts & morning briefings |
| `GET` / `POST` | `/.well-known/agent-commerce.json` & `/api/v1/acp/*` | Signed ACP/UCP commerce manifest, `DelegatedSpendToken` (`₪`) & atomic checkout |
| `POST` | `/api/v1/vision-trip/decompose-screenshot` | Screenshot-to-Trip hotspot extraction (`-10%` bundles) & fit assessment |
| `GET` / `POST` | `/api/v1/interests` & `/api/v1/price-guard` | Proactive Travel Interest watchers & 14/30-day Price Drop Protection (`₪`) |
| `GET` | `/api/v1/ops/live-pulse` & `/api/v1/ops/metrics` | Live TLV FX rates & **36-agent** operational telemetry |

> **🔌 FastMCP Server ([`travel_mcp_server.py`](backend/app/mcp/travel_mcp_server.py)):** Exposes **16 MCP tools**: `search_flights`, `get_destination_weather`, `calculate_trip_budget`, `search_travel_knowledge`, `replan_trip_day`, `get_booking_readiness_timeline`, `get_acp_commerce_manifest`, `create_travel_interest_watcher`, `decompose_travel_screenshot`, `scan_booking_price_drops`, `search_vacations_elasticsearch`, `check_visa_and_passport_compliance`, `extract_itinerary_from_reel`, `import_travel_reservations`, `delegate_external_a2a_task`, and `scan_menu_or_receipt_image`.

---

## 🔐 Environment Variables

Configure via `.env`, Render Dashboard, or Kubernetes `wanderlust-secrets` (placeholders shown — **never commit real keys**):

| Variable | Example / Placeholder | Purpose |
|---|---|---|
| `DATABASE_URL` | `postgresql+psycopg2://user:pass@host:5432/travel_agent_db` | PostgreSQL 16 connection string (falls back to SQLite locally) |
| `ELASTICSEARCH_URL` | `http://elasticsearch:9200` | Elasticsearch 8.15 endpoint (auto-falls back to in-memory 768d hybrid) |
| `ELASTICSEARCH_INDEX` | `wanderlust_vacations_v1` | Target vacation catalog index name |
| `GEMINI_API_KEY` | `<YOUR_GEMINI_API_KEY>` | Google Gemini 3.5 (`gemini-3.5-flash-lite`) key for reasoning, vision, audio & embeddings (also accepts `GOOGLE_API_KEY`; optional offline fallback) |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Default Gemini model identifier |
| `JWT_SECRET_KEY` | `<MIN_32_CHAR_RANDOM_SECRET>` | Signing secret for session & auth JWTs |
| `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` | `<YOUR_GOOGLE_OAUTH_CREDENTIALS>` | Google OAuth 2.0 login & Workspace integration |
| `RESEND_API_KEY` | `<YOUR_RESEND_API_KEY>` | Resend API key for Liquid Glass 5.0 RTL HTML email digests |
| `RESEND_FROM_EMAIL` | `Wanderlust Voyage AI <onboarding@resend.dev>` | Verified sender address for outbound emails |
| `TELEGRAM_BOT_TOKEN` | `<YOUR_TELEGRAM_BOT_TOKEN>` | BotFather token for `@wanderlust_voyage_ai_bot` (runs in offline simulation if empty) |
| `TELEGRAM_WEBHOOK_SECRET` | `<YOUR_WEBHOOK_SECRET>` | Shared secret validated via `X-Telegram-Bot-Api-Secret-Token` on `/api/telegram/webhook` |
| `TELEGRAM_DEFAULT_CHAT_ID` | `<YOUR_CHAT_ID>` | Default Telegram chat ID for `/api/telegram/send-vacation` fallback |
| `TELEGRAM_DEFAULT_EMAIL` | `<YOUR_EMAIL>` | Fallback recipient email when a subscriber has not set `/setemail` |
| `FRONTEND_URL` | `https://wanderlust-frontend-rvw9.onrender.com` | Base frontend URL embedded in Telegram cards & email CTAs |
| `ALLOWED_ORIGINS` | `https://wanderlust-frontend-rvw9.onrender.com,http://localhost:3000` | Comma-separated CORS allowlist |

---

## 📂 OpenSpec Documentation

Feature specifications, architecture designs, and task checklists live under [`openspec/`](openspec/):

- **Canonical Specs (`openspec/specs/`):** `a2a-protocol-gateway`, `auto-reservation-import`, `live-group-trip-room`, `modern-ui-redesign-v5`, `reel-to-itinerary`, `telegram-super-concierge`, `trip-expense-menu-vision`, `visa-entry-compliance`
- **Active Changes (`openspec/changes/`):** `editorial-luxury-ui-v6` (shipped in `PR #25`), `layover-lounge-optimizer`, `live-voice-concierge`, `offline-pwa-trip-vault`

---

## 🧪 Testing & Verification

All **22 backend pytest modules** under [`backend/tests/`](backend/tests/) run deterministically with **built-in offline simulation fallback** — no live Gemini, Resend, Telegram, or Elasticsearch credentials are required.

```bash
# 1. Full Backend Pytest Suite + Syntax & Lint Checks
backend/.venv/bin/pytest backend/tests/ -v
backend/.venv/bin/python -m compileall -q backend/app
backend/.venv/bin/python -m flake8 backend/app backend/tests --select=E9,F63,F7,F82 --show-source

# 2. Spec-First Agent & Skills Registry Verification (36 Agents)
python3 .agents/scripts/verify_agent_suite.py

# 3. Frontend TypeScript Strict Check & Next.js 15 Production Build
cd frontend && npx tsc --noEmit && npm run build
```

---

<div align="center">

Distributed under the **MIT License** • See [`LICENSE`](LICENSE) for details.

**Built with ❤️ for travelers worldwide by the Wanderlust Voyage AI Team.**

</div>
