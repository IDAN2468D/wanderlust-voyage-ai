---
name: offline-pwa-trip-vault
description: 'Packages trips into SHA-256 checksummed, PII-free OfflineSurvivalPack bundles (<= 256 KB) with IndexedDB/PWA Service Worker storage, SOS quick-dial, currency cheat sheets, and fullscreen Local-Script Taxi Cards (spec codename: Agent #39; 38th registered agent, 24th MCP tool on branch).'
license: MIT
---

# Offline Survival Pack & PWA Trip Vault (spec codename: Agent #39)

> Registry totals on branch: **38** agents in `.agents/agents.json` (+1 over 37 on `origin/main`) and **24** `@mcp.tool()` tools in `backend/app/mcp/travel_mcp_server.py` (+1 over 23 on `origin/main`).

## Protocol Flow
1. Trigger `POST /api/v1/trips/offline-pack` (optional `?output=html` for escaped RTL printable fallback) or MCP tool `build_offline_survival_pack`.
2. Compile a deterministic `OfflineSurvivalPack` (`schema_version: "1.0"`) containing:
   - `DD/MM/YYYY` trip dates & booking confirmation references
   - Local emergency numbers (police, ambulance, fire, Israeli Embassy, Chabad, 24/7 Foreign Ministry)
   - Currency quick-conversion cheat sheet (`ILS / USD / EUR` <-> local currency)
   - Bilingual **Local-Script Taxi Cards** (`ja`, `th`, `el`, `it`, `fr`, `es`, `ar`, `en`)
3. Enforce strict PII scrubbing (zero raw passport numbers, payment card PANs, CVV/PIN, or Bearer/JWT tokens) and `<= 256 KB` payload cap.
4. Sign with canonical SHA-256 checksum (`sha256_checksum`); verify via `POST /api/v1/trips/offline-pack/verify`.
5. Persist client-side in IndexedDB (`wanderlust_survival_vault_v1`, `localStorage` fallback) with lightweight `public/sw-vault.js` shell caching.

## Key Modules
- `backend/app/api/offline_vault_schemas.py` — Pydantic v2 contracts.
- `backend/app/tools/offline_vault_data.py` — Local-script templates, emergency & FX fallback tables.
- `backend/app/tools/offline_vault_tools.py` — Compiler, SHA-256 signer, PII scrubber, HTML renderer.
- `backend/app/api/offline_vault_routes.py` — FastAPI `/api/v1/trips/offline-pack` & `/verify`.
- `frontend/lib/validators/offlineVaultSchemas.ts` — Matching Zod v4 schemas.
- `frontend/utils/offlineVaultStorage.ts` — SSR-safe IndexedDB + `localStorage` fallback + SW registrar.
- `frontend/public/manifest.json` & `frontend/public/sw-vault.js` — Minimal PWA manifest & cache-first SW.
- `frontend/components/track-h/TaxiCardModal.tsx` & `OfflineVaultDrawer.tsx` — Editorial Luxury V6 RTL UI.
