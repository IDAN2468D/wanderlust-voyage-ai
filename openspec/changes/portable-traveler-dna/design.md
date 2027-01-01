# Design: Portable Traveler DNA & Signed A2A Preference Passport (Agent #55)

## Architecture & Modularity (`<= 200 LOC` per File)
1. `backend/app/api/traveler_dna_schemas.py` (`<= 95 LOC`): Strict Pydantic v2 models (`extra="forbid"`).
2. `backend/app/tools/traveler_dna_tools.py` (`<= 200 LOC`): PII sanitizer, Hebrew persona classifier (e.g., "חוקר עירוני מאוזן", "נופש בוטיק שקט"), canonical JSON HMAC-SHA256 signer & verifier.
3. `backend/app/api/traveler_dna_routes.py` (`<= 145 LOC`): FastAPI router for `/export` and `/verify`.
4. `backend/app/bot/handlers/traveler_dna_handler.py` (`<= 140 LOC`): Telegram `/dna` command displaying taste profile bars and JSON-LD summary.
5. `frontend/components/track-h/TravelerDnaCard.tsx` (`<= 195 LOC`): Editorial V6 RTL card with interactive taste bars and 1-click JSON-LD copy/download.

## Deployment & Security
- Uses `TRAVELER_DNA_SECRET` env var with deterministic CI fallback; zero database PII exposure; zero SSR issues on Vercel.
