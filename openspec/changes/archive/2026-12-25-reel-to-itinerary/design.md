# Design: Reel-to-Itinerary & Walking Route Optimizer

## Context
Wanderlust Voyage AI already has Agent #28 (`vision_trip_tools.py`) for screenshot-to-trip extraction, OSM Nominatim geocoding via `httpx.AsyncClient` (5s timeout + fallback), SSE streaming in `orchestrator.py`, and a Telegram bot (`backend/app/bot/media_handler.py`). See `proposal.md` for motivation and scope.

## Goals / Non-Goals

**Goals:**
- Provide a fast, hermetic extraction pipeline that works reliably on Render without heavy video-processing binaries (e.g., no mandatory `ffmpeg` crash risk).
- Enforce strict Pydantic + Zod + TypeScript contracts across backend, Next.js proxy, and UI.
- Keep every new backend and frontend file strictly `<= 200 LOC`.
- Render the extracted route in Liquid Glass 4.0 Pro with native Hebrew RTL support.

**Non-Goals:**
- Bypassing private/login-walled Instagram or TikTok endpoints.
- Storing raw video files on disk or in PostgreSQL.

## Decisions
- **oEmbed + Metadata/Caption Extraction First, Fallback Mock Second:** Use lightweight HTTP metadata/oEmbed + `google-genai` structured JSON extraction rather than spawning `yt-dlp`/`ffmpeg` subprocesses on Render (which risk exit status 127 or rate-limit blocks). *Alternative considered:* `yt-dlp` audio download — rejected for Render hermeticity and latency.
- **Pure-Python Haversine + 2-Opt Route Optimizer (`route_optimizer_tools.py`):** Zero external GIS dependencies, deterministic sub-millisecond execution for up to 25 stops per day. *Alternative considered:* Google Directions API — rejected to keep zero-billing architecture.
- **Separate Modal Component (`ReelToItineraryModal.tsx`):** Isolated from `TripResultView.tsx` to preserve the `<= 200 LOC` cap and zero-overhead Next.js SSR on Vercel (`"use client"` only inside the modal).

## Risks / Trade-offs
- **Social platform HTML/oEmbed rate limits** → Graceful fallback dataset with clear `fallback_used` badge in UI so demos and Render deployments never fail.
- **Ambiguous place names in captions** → Disambiguate using detected city context before querying Nominatim and allow one-click stop removal in the UI.
