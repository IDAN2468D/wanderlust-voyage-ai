# Proposal: Portable Traveler DNA & Signed A2A Preference Passport (Agent #55)

## Why
A major 2027 shift in agentic travel is **portable traveler context** — letting travelers carry a structured, privacy-safe preference profile across AI agents instead of repeating dietary rules, pacing, hotel style, and noise tolerance on every search. Wanderlust Voyage AI already has `travel-memory-specialist` (`#19`) and `a2a-protocol-gateway` (`#35`), but preferences are trapped internally and cannot be exported or verified as a standardized, zero-PII **Portable Traveler DNA** document. Agent #55 (`traveler_dna_agent`) synthesizes a traveler's non-PII taste vectors (pace, kosher/dietary level, hotel tier, walking tolerance, noise sensitivity, preferred airlines/alliances) into a **HMAC-SHA256 signed JSON-LD Passport** usable both inside Wanderlust and across external A2A agents.

## What Changes
- Implement Agent #55 (`backend/app/tools/traveler_dna_tools.py`, `<= 200 LOC`) generating, merging, and verifying a strict zero-PII `TravelerDnaPassport` JSON-LD payload (`@context`, taste scores `0..100`, dietary/Shabbat flags, mobility/noise constraints, SHA-256 signature & expiry).
- Enforce strict **Zero-PII Sanitizer**: explicitly rejects/strips full legal names, passport numbers, emails, phone numbers, and payment card digits before signing or exporting.
- Expose `POST /api/v1/profile/traveler-dna/export` and `POST /api/v1/profile/traveler-dna/verify` in `backend/app/api/traveler_dna_routes.py` (`<= 150 LOC`) with SSE stage `[STAGE: TRAVELER_DNA]`.
- Register Agent #55 in `.agents/agents.json`, `backend/app/mcp/travel_mcp_server.py` (`export_portable_traveler_dna`, MCP Tool #35), and Telegram `/dna` command (`backend/app/bot/handlers/traveler_dna_handler.py`, `<= 140 LOC`) showing visual taste bars + downloadable `.jsonld` passport.
- Build `frontend/components/track-h/TravelerDnaCard.tsx` (`<= 195 LOC`) in Editorial Luxury UI V6 (Light/Dark, Hebrew RTL, taste radar/sliders, 1-click "ייצא דרכון A2A (ללא PII)" copy/download).

### Scope Boundaries
- **In Scope:** Non-PII taste vector schema, JSON-LD export + HMAC-SHA256 integrity verification, A2A header/context compatibility, MCP Tool #35, Telegram `/dna`, Editorial V6 profile card, and deterministic offline signing.
- **Out of Scope:** Storing government IDs, passport numbers, or medical diagnoses in the DNA passport, or publishing profiles to public blockchains.

## Capabilities
### New Capabilities
- `portable-traveler-dna`: Zero-PII, HMAC-signed JSON-LD traveler preference passport for internal RAG and external A2A handshakes.
### Modified Capabilities
- `a2a-protocol-gateway`: Accept optional verified `traveler_dna` context block on outbound/inbound A2A tasks.
- `travel-mcp-server`: Register `export_portable_traveler_dna` (MCP Tool #35).

## Impact
- **Backend:** New `traveler_dna_schemas.py`, `traveler_dna_tools.py`, `traveler_dna_routes.py`, `traveler_dna_handler.py` (all `<= 200 LOC`).
- **Frontend:** `travelerDnaSchemas.ts`, Next.js proxy route, and `TravelerDnaCard.tsx` (`<= 195 LOC`, Editorial V6 RTL).
- **Security:** Strict PII blocklist + HMAC-SHA256 verification; zero secrets committed; deterministic fallback signing key in offline CI.
