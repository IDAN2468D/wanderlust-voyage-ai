# Design: A2A Protocol Gateway & External Agent Federation (Agent #35)

## Context
Wanderlust Voyage AI currently has 34 autonomous agents and 14 MCP tools. To interoperate cleanly with external multi-agent ecosystems (e.g., DevWorkspace Ops Crew, corporate expense/calendar agents, or partner booking agents), we introduce a thin, decoupled A2A protocol layer that reuses the existing orchestrator without bloating `orchestrator.py`.

## Goals / Non-Goals
- **Goals:**
  - Full A2A v0.2+ compatible Agent Card (`/.well-known/agent.json`) and task lifecycle (`send`, `sendSubscribe`, `get`, `cancel`).
  - Strict `<= 200 LOC` per new Python and TypeScript/TSX file.
  - Zero-reflow Liquid Glass 4.0 Pro RTL inspector card showing live A2A task traces.
  - Strict security: bearer token verification, tenant-scoped task IDs, and outbound host allowlist (anti-SSRF).
- **Non-Goals:**
  - Persisting long-term binary attachments over A2A.
  - Executing paid checkouts over A2A without explicit HITL confirmation.

## Architecture & Module Breakdown (`<= 200 LOC` per file)
1. `backend/app/api/a2a_schemas.py` (`<= 160 LOC`): Pydantic v2 models (`AgentCard`, `AgentSkill`, `A2AMessage`, `A2ATaskRequest`, `A2ATaskStatus`, `A2ATaskResponse`).
2. `backend/app/services/a2a_task_store.py` (`<= 140 LOC`): In-memory TTL task registry (with optional DB hook) enforcing tenant isolation and cancellation flags.
3. `backend/app/tools/a2a_gateway_tools.py` (`<= 180 LOC`): Agent #35 outbound A2A client (`discover_remote_agent_card`, `delegate_a2a_task`) with SSRF/allowlist validator and deterministic fallback.
4. `backend/app/api/a2a_routes.py` (`<= 190 LOC`): FastAPI router exposing `GET /.well-known/agent.json` and `/api/v1/a2a/tasks/*` with SSE generator for `sendSubscribe`.
5. `frontend/lib/validators/a2aSchemas.ts` (`<= 120 LOC`): Matching Zod validators and TypeScript interfaces.
6. `frontend/app/api/a2a/route.ts` (`<= 90 LOC`): Next.js App Router proxy to backend A2A endpoints.
7. `frontend/components/track-h/A2AFederationPanel.tsx` (`<= 190 LOC`): Liquid Glass 4.0 Pro RTL panel displaying the Agent Card JSON summary, active A2A handoffs, and live SSE status pills.

## Security, Localization & Deployment Considerations
- **Security:** Inbound A2A routes verify `Authorization: Bearer <A2A_API_KEY>` (or active JWT). Outbound calls validate URL scheme (`https` only in prod) and host membership in `A2A_ALLOWED_HOSTS`.
- **RTL & BiDi:** Hebrew RTL badges (`ממתין`, `בעיבוד`, `הושלם`, `בוטל`) with LTR monospace blocks for task IDs and JSON previews; timestamps formatted `DD/MM/YYYY HH:mm`.
- **Render & Vercel:** Pure `httpx` + Pydantic (already in `requirements.txt`), zero new native OS binaries; Vercel SSR safe via client-side fetch inside `A2AFederationPanel.tsx`.
