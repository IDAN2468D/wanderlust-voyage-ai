# Proposal: A2A Protocol Gateway & External Agent Federation (Agent #35)

## Why
Wanderlust Voyage AI already exposes 14 vertical MCP tools (`travel_mcp_server.py`), enabling AI clients to invoke individual travel tools. In 2026, multi-agent ecosystems pair MCP (vertical: agent-to-tool) with the **Agent2Agent (A2A) Protocol** (horizontal: agent-to-agent federation). Adding Agent #35 (`a2a_gateway_agent`) turns Wanderlust into both a discoverable A2A Server (`/.well-known/agent.json`) and an A2A Client Bridge—allowing external agent crews (such as DevWorkspace Ops Crew or partner airline/calendar agents) to delegate full trip-planning tasks, stream SSE task lifecycles, and cancel or audit handoffs securely.

## What Changes
- Expose a standard A2A Agent Card at `GET /.well-known/agent.json` advertising Wanderlust Voyage AI's 35-agent travel capabilities, authentication scheme, supported skills, and SSE streaming capability.
- Implement A2A Server endpoints in FastAPI (`backend/app/api/a2a_routes.py`, `<= 200 LOC`): `POST /api/v1/a2a/tasks/send`, `POST /api/v1/a2a/tasks/sendSubscribe` (SSE), `GET /api/v1/a2a/tasks/{task_id}`, and `POST /api/v1/a2a/tasks/{task_id}/cancel`.
- Implement Agent #35 (`backend/app/tools/a2a_gateway_tools.py`, `<= 200 LOC`) with an outbound A2A Client Bridge (`discover_remote_agent_card`, `delegate_a2a_task`) and deterministic offline mock fallback for Render stability.
- Register Agent #35 in `backend/app/agents/orchestrator.py` (emitting SSE `[STAGE: A2A_FEDERATION]`), `backend/app/mcp/travel_mcp_server.py` (`delegate_external_a2a_task`), `.agents/agents.json` (total: 35 agents), and `.agents/Skills/a2a-protocol-gateway/SKILL.md`.
- Build a Liquid Glass 4.0 Pro `A2AFederationPanel.tsx` (`<= 200 LOC`) in Next.js 15 showing the live Agent Card inspector, delegated external tasks, distributed trace timeline, and Hebrew RTL status badges.

### Scope Boundaries
- **In Scope:** A2A Agent Card discovery (`/.well-known/agent.json`), A2A task lifecycle (`submitted`, `working`, `completed`, `failed`, `canceled`), SSE streaming task updates, bearer-token/HMAC authentication for inbound A2A calls, outbound A2A Client Bridge with allowlisted remote agent URLs, MCP wrapper tool, and Liquid Glass inspector panel.
- **Out of Scope:** Unrestricted delegation to unverified public third-party agents (SSRF/trust-boundary risk), financial settlement over A2A without HITL approval, or replacing existing MCP tools.

## Capabilities

### New Capabilities
- `a2a-protocol-gateway`: Standardized Agent2Agent (A2A) server & client federation with Agent Card discovery, task state tracking, SSE handoff streaming, and strict trust-boundary validation.

### Modified Capabilities
- `travel-orchestrator`: Register Agent #35 (`a2a_gateway_agent`) with `[STAGE: A2A_FEDERATION]` SSE telemetry and structured handoff audit logging.
- `travel-mcp-server`: Add `delegate_external_a2a_task` (MCP tool #15).

## Impact
- **Backend:** New `a2a_schemas.py`, `a2a_gateway_tools.py`, `a2a_task_store.py`, and `a2a_routes.py` (all `<= 200 LOC`), wired into `main.py`, `orchestrator.py`, and `travel_mcp_server.py`.
- **Frontend:** Zod schemas (`a2aSchemas.ts`), Next.js proxy route (`frontend/app/api/a2a/route.ts`), and `A2AFederationPanel.tsx` (`<= 200 LOC`, Hebrew RTL + English LTR).
- **Security & Deployment:** Allowlist enforcement for outbound A2A URLs (SSRF protection), bearer-token guard on inbound A2A tasks, and zero external dependency failures on Render/Vercel.
