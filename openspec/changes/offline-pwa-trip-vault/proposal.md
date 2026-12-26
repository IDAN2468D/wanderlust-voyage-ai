# Proposal: Offline Survival Pack & PWA Trip Vault (Agent #39)

## Why
Wanderlust Voyage AI currently relies on live FastAPI + SSE connectivity. When a traveler lands in a foreign airport before their eSIM activates, rides an underground metro in Tokyo/London/Paris, or loses cellular coverage in alpine/rural areas, they lose instant access to their hotel address, booking confirmation codes, embassy/SOS numbers, and day-by-day itinerary. Agent #39 (`offline_vault_agent`) packages an entire trip into a compact, signed Offline Survival Pack synced to browser IndexedDB/PWA storage—complete with giant high-contrast **Local-Script Taxi Cards** (e.g., Japanese, Thai, Greek, Arabic, Italian + Hebrew) ready to show a driver with zero internet.

## What Changes
- Implement Agent #39 (`backend/app/tools/offline_vault_tools.py`, `<= 200 LOC`) compiling a trip's essential survival bundle: day-by-day schedule (`DD/MM/YYYY`), confirmation codes, embassy & local emergency numbers (police/ambulance/fire/Chabad), currency quick-conversion cheat sheet (`ILS <-> local`), and bilingual **Hotel & Airport Taxi Cards** in local script + Hebrew.
- Expose `POST /api/v1/trips/offline-pack` (`backend/app/api/offline_vault_routes.py`, `<= 200 LOC`) returning a SHA-256 checksummed, schema-versioned `OfflineSurvivalPack` JSON payload (and optional printable/self-contained HTML fallback).
- Register Agent #39 in `orchestrator.py` (SSE `[STAGE: OFFLINE_VAULT]`), `.agents/agents.json` (total: 39 agents), `.agents/Skills/offline-pwa-trip-vault/SKILL.md`, and `travel_mcp_server.py` (`build_offline_survival_pack`, MCP tool #19).
- Add client-side offline storage (`frontend/utils/offlineVaultStorage.ts`, `<= 160 LOC`) using IndexedDB (with `localStorage` fallback), `public/manifest.json` + lightweight Service Worker (`public/sw-vault.js`, `<= 120 LOC`) for offline app-shell caching.
- Build `frontend/components/track-h/OfflineVaultDrawer.tsx` (`<= 195 LOC`) in Liquid Glass 4.0 Pro RTL showing offline sync status badge ("זמין ללא אינטרנט"), 1-click "הורד כספת Offline", Emergency SOS quick-dial strip, and fullscreen "כרטיס לנהג מונית" modal.

### Scope Boundaries
- **In Scope:** Versioned SHA-256 checksummed Offline Survival Pack JSON, Local-Script Taxi Cards, emergency & embassy quick-sheet, currency conversion lookup table (`₪/$/€` <-> local), IndexedDB sync + lightweight PWA manifest/Service Worker, MCP tool, and deterministic offline generation.
- **Out of Scope:** Downloading multi-gigabyte offline vector map tiles, storing sensitive raw credit-card/passport numbers in IndexedDB, or background push-sync while the browser is closed.

## Capabilities

### New Capabilities
- `offline-pwa-trip-vault`: Signed offline trip survival bundle, IndexedDB/PWA vault sync, emergency SOS card, and fullscreen local-script Taxi Cards.

### Modified Capabilities
- `travel-orchestrator`: Add Agent #39 (`offline_vault_agent`) emitting `[STAGE: OFFLINE_VAULT]` SSE telemetry.
- `travel-mcp-server`: Add `build_offline_survival_pack` (MCP tool #19).

## Impact
- **Backend:** New `offline_vault_schemas.py`, `offline_vault_tools.py`, and `offline_vault_routes.py` (all `<= 200 LOC`), plus MCP registration.
- **Frontend:** `offlineVaultSchemas.ts`, `offlineVaultStorage.ts`, `public/manifest.json`, `public/sw-vault.js`, Next.js proxy route, and `OfflineVaultDrawer.tsx` (`<= 200 LOC`, Hebrew RTL + fullscreen LTR/local-script Taxi Card).
- **Security & Deployment:** Excludes PII/credentials from browser cache; SHA-256 integrity hash verified on load; zero Vercel SSR issues (all IndexedDB/SW calls strictly client-gated).
