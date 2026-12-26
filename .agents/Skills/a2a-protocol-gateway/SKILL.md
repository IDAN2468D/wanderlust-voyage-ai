---
name: a2a-protocol-gateway
description: 'Exposes the A2A Agent Card (/.well-known/agent.json), handles tenant-isolated A2A task lifecycles with SSE streaming, and bridges outbound delegations to allowlisted external agents with SSRF guardrails (Agent #35).'
license: MIT
---

# A2A Protocol Gateway & External Agent Federation (Agent #35)

## Protocol Flow
1. Publish the public A2A Agent Card at `GET /.well-known/agent.json` advertising Wanderlust capabilities (`streaming: true`, `pushNotifications: false`), authentication requirements, and travel skills (`trip_planning`, `visa_compliance`, `flight_search`, `reservation_import`) without leaking secrets.
2. Accept inbound delegated tasks via `POST /api/v1/a2a/tasks/send` and SSE-streamed `POST /api/v1/a2a/tasks/sendSubscribe`, tracking lifecycle states (`submitted` → `working` → `completed` / `failed` / `canceled`).
3. Support task inspection (`GET /api/v1/a2a/tasks/{task_id}`) and cancellation (`POST /api/v1/a2a/tasks/{task_id}/cancel`) with strict bearer-token auth (`401`) and tenant scoping (`403`).
4. Execute outbound Agent Card discovery (`discover_remote_agent_card`) and task delegation (`delegate_a2a_task`) only to hosts explicitly listed in `A2A_ALLOWED_HOSTS`. Block private/loopback/link-local targets (`127.0.0.1`, `169.254.169.254`, etc.) with `status: "blocked_untrusted_host"`.
5. Fall back cleanly to deterministic simulated results (`source: "deterministic_fallback"`) when `A2A_MOCK_MODE=true` or when remote peers are unreachable on Render/offline tests.
6. Emit SSE `[STAGE: A2A_FEDERATION]` telemetry during orchestration and expose MCP tool #15 (`delegate_external_a2a_task`) in `backend/app/mcp/travel_mcp_server.py`.

## Security, Localization & UI Rules
- **Fail-Closed Auth:** Require `Authorization: Bearer <A2A_API_KEY>` (or active JWT) on all `/api/v1/a2a/tasks/*` endpoints; never return `200` on backend errors.
- **No Unapproved Financial Settlement:** Never execute paid checkouts over A2A without explicit HITL approval.
- **BiDi & RTL:** Hebrew status labels (`ממתין`, `בעיבוד`, `הושלם`, `נכשל`, `בוטל`), LTR monospace task IDs/JSON previews, `DD/MM/YYYY HH:mm` timestamps, and `ILS`/`USD`/`EUR` currency support.

## Key Modules
- `backend/app/api/a2a_schemas.py` — Pydantic v2 A2A models (`AgentCard`, `A2ATaskRequest`, `A2ATaskResponse`).
- `backend/app/services/a2a_task_store.py` — Thread-safe TTL task store with tenant isolation.
- `backend/app/tools/a2a_gateway_tools.py` — Agent #35 client bridge, SSRF allowlist, and offline fallback.
- `backend/app/api/a2a_routes.py` — FastAPI well-known and `/api/v1/a2a/tasks/*` routers.
- `frontend/components/track-h/A2AFederationPanel.tsx` — Liquid Glass 4.0 Pro RTL inspector panel.
