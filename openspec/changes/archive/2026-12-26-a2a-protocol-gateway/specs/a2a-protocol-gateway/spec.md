# a2a-protocol-gateway Specification

## Purpose
Enable standardized horizontal Agent-to-Agent (A2A) discovery, task delegation, live SSE status streaming, and cancellation between Wanderlust Voyage AI and trusted external agent systems.

## ADDED Requirements

### Requirement: Public A2A Agent Card Discovery
The system SHALL expose `GET /.well-known/agent.json` returning a valid A2A Agent Card JSON payload describing Wanderlust Voyage AI's name, version, endpoint URL, capabilities (`streaming: true`, `pushNotifications: false`), authentication requirements, and advertised travel skills.

#### Scenario: External orchestrator discovers Wanderlust capabilities
- **WHEN** an external A2A client sends `GET /.well-known/agent.json`
- **THEN** FastAPI responds with HTTP `200`, `Content-Type: application/json`, schema-validated `AgentCard`, and lists core travel skills (`trip_planning`, `visa_compliance`, `flight_search`, `reservation_import`) without exposing internal credentials.

### Requirement: Inbound A2A Task Lifecycle & SSE Streaming
The system SHALL support `POST /api/v1/a2a/tasks/send`, `POST /api/v1/a2a/tasks/sendSubscribe` (SSE), `GET /api/v1/a2a/tasks/{task_id}`, and `POST /api/v1/a2a/tasks/{task_id}/cancel` with strict Pydantic validation and bearer-token authorization.

#### Scenario: External agent delegates a trip query over A2A SSE
- **WHEN** an authorized external client sends a valid `A2ATaskSendRequest` to `POST /api/v1/a2a/tasks/sendSubscribe` with destination and dates (`DD/MM/YYYY`)
- **THEN** the server creates a tracked task (`status: "submitted"` -> `"working"` -> `"completed"`), streams `[STAGE: A2A_FEDERATION]` and orchestrator SSE events, and returns structured artifacts with currency values in `ILS/USD/EUR`.

#### Scenario: Unauthorized caller attempts to inspect or cancel a task
- **WHEN** an unauthenticated or wrong-tenant request hits `GET /api/v1/a2a/tasks/{task_id}` or `/cancel`
- **THEN** the API returns HTTP `401` or `403` and does not leak task state or artifacts.

### Requirement: Outbound A2A Client Bridge with Trust-Boundary Guardrails
The system SHALL provide Agent #35 (`a2a_gateway_tools.py`) to fetch remote Agent Cards and delegate tasks only to explicitly allowlisted A2A hosts, falling back to deterministic mock responses when offline or in Render environments without remote peers.

#### Scenario: SSRF or unverified host blocked on outbound delegation
- **WHEN** `delegate_a2a_task` is invoked with a private IP (`127.0.0.1`, `169.254.169.254`) or non-allowlisted domain
- **THEN** the tool rejects the request immediately with `status: "blocked_untrusted_host"` and logs an audit entry.

#### Scenario: Offline / Render fallback for remote A2A peer
- **WHEN** the target allowlisted peer is unreachable or `A2A_MOCK_MODE=true`
- **THEN** `a2a_gateway_tools.py` returns a deterministic simulated A2A `TaskResult` with `source: "deterministic_fallback"` so tests and Render deployments remain resilient.
