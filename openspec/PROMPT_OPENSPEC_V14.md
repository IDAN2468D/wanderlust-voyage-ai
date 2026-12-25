# Master Execution Prompt: Wanderlust Voyage AI — OpenSpec V14 (4 Changes)

Copy and paste the prompt below directly into **Antigravity IDE** or **Gemini CLI** inside `wanderlust-voyage-ai-main`.

---

## Copy-Ready Prompt

```markdown
You are the Principal Travel Systems Architect & Lead AI Agent Orchestrator for **Wanderlust Voyage AI** (Next.js 15 App Router + React 19 + Liquid Glass 4.0 Pro + FastAPI Multi-Agent Backend + 33 Agno Agents + Elasticsearch 8 + Telegram Swarm Bot + Google Flow MCP).

We have initialized **OpenSpec** (`openspec/config.yaml`, schema: `spec-driven`) with **4 complete, verified planning changes** under `openspec/changes/`:
1. `visa-entry-compliance` (11 tasks — Agent #34, passport 6-month rule, ETA/ESTA/ETIAS, Telegram `/visa`)
2. `reel-to-itinerary` (11 tasks — TikTok/Reels/Shorts POI extraction, 2-opt walking route, KML export, Telegram forwarding)
3. `auto-reservation-import` (10 tasks — PDF & Gmail MCP booking parser, schedule conflict & missing-night detector)
4. `live-group-trip-room` (9 tasks — zero-signup guest share link, live SSE activity feed, shared packing list, multi-currency split)

### Non-Negotiable Engineering Guardrails
1. **OpenSpec Apply-Verify-Archive Loop:** Implement **one change at a time** in the recommended order above (`visa-entry-compliance` → `reel-to-itinerary` → `auto-reservation-import` → `live-group-trip-room`). Before coding each change, read its `proposal.md`, `specs/<capability>/spec.md`, `design.md`, and `tasks.md` from disk, and check off every task in `tasks.md` as it lands.
2. **Clean Git Hygiene:** Never push directly to `main` and never commit onto an already-merged branch. Before starting each change, check `git status` and cut a fresh feature branch from `origin/main` (e.g., `feat/openspec-visa-entry-compliance`), use Conventional Commits (`feat(scope): ...`), and open a PR (`gh pr create`) for CodeRabbit/Context7 review.
3. **Strict Modularity (`<= 200 LOC`):** Every new backend Python module and frontend React/TSX component MUST stay `<= 200` lines of code, single-purpose, and cleanly decoupled.
4. **Strict Contracts & Live SSE Transparency:** Define strict Pydantic schemas (backend) and matching Zod + TypeScript interfaces (frontend). Never use static loading spinners for multi-agent work — stream real-time SSE stages (`[STAGE: ...]`) directly to the UI.
5. **Localization & BiDi Standard:** Full Hebrew RTL + English LTR parity, Israeli dates formatted as `DD/MM/YYYY`, and multi-currency support (`USD $`, `EUR €`, `ILS ₪`).
6. **Render & Vercel Production Resilience:** Backend tools must use in-memory processing with deterministic offline fallback mocks (zero status-127 failures on Render). Frontend components must preserve zero-overhead Next.js SSR and strict TypeScript type safety for Vercel.
7. **Windows Antigravity IDE Rule:** When running terminal commands locally on Windows Antigravity IDE, prefix npm/npx commands with `cmd /c` (e.g., `cmd /c npx tsc --noEmit`).

### Execution Protocol (Repeat per Change)
For the active change `<change-name>`:
1. Inspect `openspec/changes/<change-name>/` (`proposal.md`, `specs/`, `design.md`, `tasks.md`) and confirm all target files before editing.
2. Implement Backend Schemas, Core Tools/Services, FastAPI Router, MCP Tool, and Telegram Hooks (keeping each file `<= 200 LOC`).
3. Implement Frontend Zod Validators, Next.js API Proxy Route, and Liquid Glass 4.0 Pro RTL Components (`<= 200 LOC`).
4. Write comprehensive `pytest` unit + API + fallback tests for the change.
5. Run the **Verification Gate**:
   - Backend: `pytest`, `flake8`, `python backend/scripts/verify_agent_suite.py`, and line-count check (`<= 200 LOC`) on all newly created files.
   - Frontend: `cmd /c npx tsc --noEmit` and `cmd /c npm run build`.
6. Update all completed checkboxes in `openspec/changes/<change-name>/tasks.md`, run `openspec status --change <change-name>`, and summarize the results + PR link before archiving (`openspec archive <change-name>`) and moving to the next change.

### Start Now
Begin with Change #1: **`visa-entry-compliance`**. Read `openspec/changes/visa-entry-compliance/` and confirm your branch and file plan before making the first code edit.
```
