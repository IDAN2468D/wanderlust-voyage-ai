# Design: Offline Survival Pack & PWA Trip Vault (Agent #39)

## Context
Even the smartest cloud multi-agent platform fails the moment a traveler steps off the plane with no roaming signal. Agent #39 bridges cloud intelligence and zero-signal reliability with a lightweight, privacy-safe PWA vault and high-contrast Local-Script Taxi Cards.

## Goals / Non-Goals
- **Goals:**
  - Compact (`<= 256 KB`), SHA-256 integrity-verified JSON pack generated in memory on FastAPI.
  - High-contrast fullscreen Taxi Card (local script + Hebrew explanation) designed for instant readability by local drivers.
  - Zero-dependency IndexedDB helper (`offlineVaultStorage.ts`, `<= 160 LOC`) + minimal Service Worker (`public/sw-vault.js`).
  - Strict `<= 200 LOC` per file and 100% SSR safety on Vercel.
- **Non-Goals:**
  - Heavy Workbox build-pipeline overrides that could break Next.js 15 standalone builds.
  - Offline map tile caching.

## Architecture & Module Breakdown (`<= 200 LOC` per file)
1. `backend/app/api/offline_vault_schemas.py` (`<= 145 LOC`): Pydantic models (`TaxiCard`, `EmergencyContacts`, `CurrencyQuickRow`, `OfflinePackRequest`, `OfflineSurvivalPack`).
2. `backend/app/tools/offline_vault_tools.py` (`<= 195 LOC`): Agent #39 pack compiler, local-script taxi card templates (Japanese, Thai, Greek, Italian, French, Spanish, Arabic, English), emergency/embassy lookup, currency table, and SHA-256 checksum generator.
3. `backend/app/api/offline_vault_routes.py` (`<= 125 LOC`): FastAPI router for `POST /api/v1/trips/offline-pack`.
4. `frontend/lib/validators/offlineVaultSchemas.ts` (`<= 120 LOC`): Matching Zod schemas & TypeScript interfaces.
5. `frontend/utils/offlineVaultStorage.ts` (`<= 155 LOC`): SSR-safe IndexedDB + `localStorage` fallback wrapper (`saveOfflinePack`, `loadOfflinePack`, `listOfflinePacks`, `deleteOfflinePack`).
6. `frontend/public/manifest.json` & `frontend/public/sw-vault.js` (`<= 120 LOC`): Minimal PWA manifest and cache-first shell Service Worker.
7. `frontend/app/api/offline-vault/route.ts` (`<= 80 LOC`): Next.js proxy route.
8. `frontend/components/track-h/OfflineVaultDrawer.tsx` (`<= 195 LOC`): Liquid Glass 4.0 Pro RTL drawer with offline status badge, SOS quick-dial, currency table, and fullscreen Taxi Card mode.

## Security, Localization & Deployment
- **Security:** Zero auth tokens, passport numbers, or card PANs stored in IndexedDB; SHA-256 digest verifies payload integrity.
- **RTL & BiDi:** Hebrew RTL interface with `dir="ltr"` / `lang="<bcp47>"` isolation on local-script Taxi Cards and phone numbers (`tel:` links); dates strictly `DD/MM/YYYY`.
- **Render & Vercel:** Pure Python standard library (`hashlib`, `json`) on backend; Next.js `manifest.json` + standalone SW registered only inside client `useEffect`.
