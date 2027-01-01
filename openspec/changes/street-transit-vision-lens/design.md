# Design: Street Sign, Transit Machine & Product AR Vision Lens (Agent #49)

## Architecture & Modularity (`<= 200 LOC` per File)
1. `backend/app/api/street_lens_schemas.py` (`<= 90 LOC`): Pydantic v2 response contract & upload metadata.
2. `backend/app/tools/street_vision_lens_tools.py` (`<= 200 LOC`): Magic-byte validator, Gemini 3.5 multimodal prompt builder (strict JSON schema output), and deterministic category fallbacks.
3. `backend/app/api/street_lens_routes.py` (`<= 140 LOC`): Multipart FastAPI endpoint `/api/v1/vision/street-lens` enforcing `5MB` cap in memory.
4. `backend/app/bot/handlers/street_lens_handler.py` (`<= 150 LOC`): Telegram `/lens` caption/command handler returning RTL HTML cards with verdict badges and numbered steps.
5. `frontend/components/track-h/StreetVisionLensModal.tsx` (`<= 195 LOC`): Editorial V6 RTL modal supporting drag-and-drop + mobile rear camera (`accept="image/*" capture="environment"`).

## Deployment & Resilience
- **Render Backend:** Zero disk I/O (safe for Render ephemeral 512MB RAM container); rejects >5MB payloads early.
- **Vercel Frontend:** Pure client-side file picker inside modal; zero SSR mismatch.
