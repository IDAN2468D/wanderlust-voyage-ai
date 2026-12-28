# Antigravity Master Implementation Prompt — Telegram Super-Swarm V2 (Agents #41–#46)

You are implementing the OpenSpec change **`openspec/changes/telegram-super-swarm-v2/`** inside `wanderlust-voyage-ai`.

## 1. Mandatory Spec & Context Reading
Before writing any code, read all four OpenSpec files:
1. `openspec/changes/telegram-super-swarm-v2/proposal.md`
2. `openspec/changes/telegram-super-swarm-v2/design.md`
3. `openspec/changes/telegram-super-swarm-v2/specs/telegram-super-swarm-v2/spec.md`
4. `openspec/changes/telegram-super-swarm-v2/tasks.md`

Also inspect existing patterns in:
- `backend/app/bot/telegram_service.py`
- `backend/app/bot/telegram_client.py`
- `backend/app/mcp_server.py`
- `backend/app/tools/blender_tour_tools.py`

## 2. Engineering Rules (Strictly Enforced)
- **Git Branch Hygiene**: Cut a fresh branch `feat/telegram-super-swarm-v2` from `origin/main` before committing. Never push directly to `main` and never commit onto an already-merged PR branch.
- **Modular 200-LOC Cap**: Keep every new Python module strictly `<= 200 LOC` with single responsibility.
- **Privacy & Security**:
  - Agent #42 (`/guide`): NEVER persist raw GPS `lat`/`lon` to SQLite/PostgreSQL or logs (RAM-only ephemeral cooldown).
  - Agent #43 (`/claim`) & #46 (`/radar`): Enforce magic-byte MIME validation (`JPEG`/`PNG`/`WEBP`), `5MB` max size, and PNR/passport PII redaction before logging.
  - Agent #41 (`/sniper`) & #43 (`/claim`): Strict HITL inline confirmation bound to `chat_id`; never auto-send emails or auto-book.
  - Agent #43 (`/claim`): Always include the Hebrew/English non-legal-advice disclaimer.
- **Deterministic Offline Fallbacks**: Every Gemini/FX/OSM/Voice call must degrade cleanly to deterministic local data so `pytest` passes 100% offline in GitHub Actions CI.

## 3. Execution Order
Execute `tasks.md` Phases 1 -> 2 -> 3 -> 4 in order:
1. Build `backend/app/tools/swarm_v2/` (`schemas.py` + 6 focused agent tool modules).
2. Build `backend/app/services/swarm_v2/` (`swarm_v2_store.py` + `swarm_v2_service.py`).
3. Build `backend/app/bot/handlers/swarm_v2_handlers.py`, wire minimal routing in `telegram_service.py`, add `/api/v1/swarm-v2` router in `main.py`, and register MCP tools `#21`–`#26` in `mcp_server.py`.
4. Write `backend/tests/test_telegram_super_swarm_v2.py` (>= 18 tests) and run `cd backend && pytest`.
5. Confirm `0 failed`, stage only relevant files (never `JULES_REPORT.md`, `.env`, or temp artifacts), and open a clean PR using Conventional Commits.
