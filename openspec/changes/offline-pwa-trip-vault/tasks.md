# Tasks: Offline Survival Pack & PWA Trip Vault (Agent #39)

## 1. Backend Schemas & Agent #39 Pack Compiler
- [x] 1.1 Create `backend/app/api/offline_vault_schemas.py` (`<= 200 LOC`) with strict Pydantic v2 models (`TaxiCard`, `EmergencyContacts`, `OfflinePackRequest`, `OfflineSurvivalPack`).
- [x] 1.2 Implement `backend/app/tools/offline_vault_tools.py` (`<= 200 LOC`) generating local-script Taxi Cards, Israeli embassy/emergency contacts, `ILS/USD/EUR` conversion cheat sheets, and SHA-256 integrity checksums.

## 2. FastAPI, Orchestrator & MCP Wiring
- [x] 2.1 Implement `backend/app/api/offline_vault_routes.py` (`<= 200 LOC`) exposing `POST /api/v1/trips/offline-pack`; mount in `main.py`.
- [x] 2.2 Register Agent #39 (`offline_vault_agent`) in `orchestrator.py` (SSE `[STAGE: OFFLINE_VAULT]`), `.agents/agents.json` (total: 38 on branch, +1 over `origin/main` 37), `.agents/Skills/offline-pwa-trip-vault/SKILL.md`, and `travel_mcp_server.py` (`build_offline_survival_pack`, tool #24 on branch).

## 3. Frontend PWA Storage & Liquid Glass Vault UI (RTL)
- [x] 3.1 Create Zod schemas (`frontend/lib/validators/offlineVaultSchemas.ts`) and SSR-safe IndexedDB wrapper (`frontend/utils/offlineVaultStorage.ts`, `<= 200 LOC`).
- [x] 3.2 Add `frontend/public/manifest.json`, lightweight Service Worker `frontend/public/sw-vault.js` (`<= 200 LOC`), and Next.js proxy route `frontend/app/api/offline-vault/route.ts`.
- [x] 3.3 Build `frontend/components/track-h/OfflineVaultDrawer.tsx` (`<= 200 LOC`) in Liquid Glass 4.0 Pro RTL with offline status indicator, SOS strip, currency cheat sheet, and fullscreen Local-Script Taxi Card; wire into `TripResultView.tsx`.

## 4. Verification & State Sync
- [x] 4.1 Add `backend/tests/test_offline_vault.py` covering SHA-256 checksum verification, multi-script Taxi Cards, `<= 256 KB` payload cap, PII exclusion, and MCP tool.
- [x] 4.2 Sync `.agents/state/ARCHITECTURE_STATE.md`, `.agents/state/SPRINTS.md`, and `PROJECT_STRUCTURE.md` to reflect branch registry totals (38 agents, 24 MCP tools).
- [x] 4.3 Run `python -m pytest` (15/15 `test_offline_vault.py` + 3/3 `test_telegram_super_swarm_v2.py` contracts via `--noconftest`; `sqlalchemy`/`pytest-asyncio`/`ruff`/`flake8` not installed in global Python 3.13), `verify_agent_suite.py` (38 agents), `<= 200 LOC` check (all new files pass), and `tsc.cmd --noEmit` (exit 0). Note: `next build` skipped to avoid mutating build artifacts outside feature scope.
