# Tasks: A2A Protocol Gateway & External Agent Federation (Agent #35)

## 1. Backend Schemas, Task Store & Agent #35
- [x] 1.1 Create `backend/app/api/a2a_schemas.py` (`<= 200 LOC`) with Pydantic v2 models (`AgentCard`, `A2ATaskRequest`, `A2ATaskStatus`, `A2ATaskResponse`).
- [x] 1.2 Create `backend/app/services/a2a_task_store.py` (`<= 200 LOC`) implementing thread-safe task lifecycle tracking (`submitted`, `working`, `completed`, `failed`, `canceled`) and tenant isolation.
- [x] 1.3 Implement `backend/app/tools/a2a_gateway_tools.py` (`<= 200 LOC`) with outbound Agent Card discovery, SSRF/allowlist guardrails, and deterministic offline fallback.

## 2. FastAPI Router, Orchestrator & MCP Wiring
- [x] 2.1 Implement `backend/app/api/a2a_routes.py` (`<= 200 LOC`) exposing `GET /.well-known/agent.json`, `POST /api/v1/a2a/tasks/send`, `POST /api/v1/a2a/tasks/sendSubscribe` (SSE), `GET /api/v1/a2a/tasks/{task_id}`, and `POST /api/v1/a2a/tasks/{task_id}/cancel`; mount in `backend/app/main.py`.
- [x] 2.2 Register Agent #35 (`a2a_gateway_agent`) in `backend/app/agents/orchestrator.py` (SSE `[STAGE: A2A_FEDERATION]`), `.agents/agents.json`, and `.agents/Skills/a2a-protocol-gateway/SKILL.md`.
- [x] 2.3 Register MCP tool #15 (`delegate_external_a2a_task`) in `backend/app/mcp/travel_mcp_server.py`.

## 3. Frontend Liquid Glass Inspector (RTL)
- [x] 3.1 Create Zod validators and TypeScript types in `frontend/lib/validators/a2aSchemas.ts` (`<= 200 LOC`).
- [x] 3.2 Add Next.js proxy route `frontend/app/api/a2a/route.ts` (`<= 200 LOC`).
- [x] 3.3 Build `frontend/components/track-h/A2AFederationPanel.tsx` (`<= 200 LOC`) with Liquid Glass 4.0 Pro RTL styling, Agent Card viewer, and live SSE task trace cards.

## 4. Verification & Hygiene
- [x] 4.1 Add `backend/tests/test_a2a_gateway.py` covering `/.well-known/agent.json`, task lifecycle (`send`/`get`/`cancel`), auth rejection, SSRF block, and deterministic fallback.
- [x] 4.2 Run `pytest`, `flake8`, `python backend/scripts/verify_agent_suite.py` (35 agents), `<= 200 LOC` line-count check, `cmd /c npx tsc --noEmit`, and `cmd /c npm run build`.
