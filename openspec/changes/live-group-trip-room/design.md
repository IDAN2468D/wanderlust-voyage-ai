# Design: Zero-Signup Live Group Trip Room & Activity Feed

## Context
Wanderlust Voyage AI already includes `TripVoteModel`, `group_split_tools.py`, SQLAlchemy (PostgreSQL on Render + SQLite locally), and SSE streaming patterns. See `proposal.md` for motivation and scope.

## Goals / Non-Goals

**Goals:**
- Deliver real-time collaborative updates using lightweight FastAPI SSE (consistent with existing `AgentStreamLogs.tsx` patterns) without requiring Redis or external WebSocket brokers on Render.
- Keep guest permissions strictly scoped to a single `trip_id` via unguessable `secrets.token_urlsafe(24)` tokens and rate-limited writes.
- Maintain `<= 200 LOC` per module and full Next.js SSR compatibility on Vercel.

**Non-Goals:**
- Multi-worker distributed WebSocket pub/sub (Redis Streams) in V1 — single-instance asyncio `Queue` pub/sub + 10s client polling fallback is sufficient for Render starter tiers.
- Editing owner-locked flight/hotel reservations by guests.

## Decisions
- **In-Process `asyncio.Queue` SSE Fan-Out + Polling Fallback:** Each connected room subscriber attaches an `asyncio.Queue` keyed by `room_token`, with a heartbeat every 20s to prevent Render proxy idle timeouts. If SSE disconnects, the UI gracefully polls `GET /api/v1/rooms/{token}/feed?since=...`. *Alternative considered:* WebSockets — rejected to keep proxy/CORS and Render deployment simpler.
- **Guest Identity in `localStorage`:** Store `{ displayName, guestId }` locally in the browser so returning companions keep their vote attribution without creating accounts.
- **Modular UI Split:** Separate `RoomActivityFeed.tsx` and `SharedPackingList.tsx` (`<= 200 LOC` each) under `frontend/components/track-h/` to avoid inflating `TripResultView.tsx`.

## Risks / Trade-offs
- **Guest link leaked publicly** → Owner can revoke or rotate the room token in one click; server enforces per-IP rate limits and payload length caps.
- **Render multi-replica scaling in the future** → Isolate pub/sub behind a tiny `RoomEventBus` interface so swapping in Redis later requires changing only one class.
