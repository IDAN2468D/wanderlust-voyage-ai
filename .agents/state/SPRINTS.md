# 🏃 Sprints History & Backlog

## Sprint 1: Prototype Foundation (Completed)
- Initial Next.js 15 UI with destination gallery (Bali, Maldives, Santorini, Swiss Alps).
- FastAPI backend with basic trip planner and test suite.

## Sprint 2: Agent Orchestration & Streaming (Current)
- Integration of `AgentStreamLogs.tsx` and SSE streaming response.
- Comprehensive `.agents` architecture package.

## Sprint 3-9: Production, Persistence, RAG, Reasoning & 25-Agent Swarm (Completed)
- Full PostgreSQL/SQLite persistence, VectorStore RAG, Chain-of-Thought Reasoning, Critic Gate, Shabbat/Halacha, Group Split, Connectivity, Protection, Loyalty, and BiDi UI.

## Sprint 10: V10.0 Track H — Autonomous Agentic Travel Commerce & 31-Agent Swarm (Completed)
- ACP/UCP Delegated Checkout Gateway, Proactive Interests Radar, Screenshot-to-Trip Vision Match, Post-Booking Price Drop Guard, Sidekick Pulse & Bundle Negotiator.

## Sprint 11: V11.0 — Elasticsearch 8 Hybrid Vacation Search & 32-Agent Swarm (Completed)
- Elasticsearch 8.15 `wanderlust_vacations_v1` index (`BM25 + 768d dense_vector kNN + RRF`), `<15ms` Edge N-Gram autocomplete, live faceted aggregations, `geo_point` radius ranking, Agent #32 (`ElasticVacationSearchAgent`), MCP tool, and Next.js 15 Liquid Glass modal.

## Sprint 12: V12.0 — Agent #33 Telegram-to-Email Vacation Relay Bot (Completed)
- Bidirectional Telegram Bot (`backend/app/bot/`) backed by `ElasticVacationSearchEngine.hybrid_search()`, regex `parse_vacation_query()`, Resend email forwarding, and `TelegramSubscriberModel`.

## Sprint 13: V13.0 — Telegram-to-Swarm Concierge, Multimodal & HITL (In Progress)
- Deep Swarm integration for Agent #33: `telegram_client.py` streaming/media extensions, `swarm_bridge.py` (`/plan` -> `orchestrator.run_trip_chat`), `media_handler.py` (photo Lookbook Agent #28 + voice transcription), `hitl_callbacks.py` (`PendingActionModel` `hitl_ok:`/`hitl_no:` + `POST /api/telegram/hitl-push`), and `/watch` watchdog alerts (`<= 200 LOC` per bot module).

## Sprint 16 (Wave 1): `offline-pwa-trip-vault` — Agent #39 (Completed on Branch)
- SHA-256 checksummed, PII-free `OfflineSurvivalPack` (`<= 256 KB`), 8+ local-script Taxi Card templates (`ja`, `th`, `el`, `it`, `fr`, `es`, `ar`, `en`), Israeli Embassy/Chabad/SOS quick-dial, `ILS/USD/EUR` cheat sheet, `POST /api/v1/trips/offline-pack` (`json` & escaped `html`) + `/verify`, MCP tool #24 (`build_offline_survival_pack`), IndexedDB + `localStorage` fallback, `manifest.json` + `sw-vault.js`, and Editorial Luxury V6 RTL `OfflineVaultDrawer` + fullscreen `TaxiCardModal`. (38 registered agents in `.agents/agents.json`, 24 MCP tools on branch.)
