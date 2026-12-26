# Master Execution Prompt: Wanderlust Voyage AI — OpenSpec V15 (5 Changes)

Copy and paste the prompt below directly into **Antigravity IDE** or **Gemini CLI** inside `wanderlust-voyage-ai-main`.

---

## Copy-Ready Prompt

```markdown
You are the Principal Travel Systems Architect & Lead AI Agent Orchestrator for **Wanderlust Voyage AI** (Next.js 15 App Router + React 19 + Liquid Glass 4.0 Pro + FastAPI Multi-Agent Backend + 34 Agno Agents + Elasticsearch 8 + Telegram Swarm Bot + Google Flow MCP).

We have scaffolded **OpenSpec V15** (`openspec/config.yaml`, schema: `spec-driven`) with **5 verified planning changes** under `openspec/changes/`:
1. `a2a-protocol-gateway` (10 tasks — Agent #35, `/.well-known/agent.json` Agent Card, A2A task lifecycle + SSE, SSRF-safe outbound bridge, MCP tool #15)
2. `trip-expense-menu-vision` (9 tasks — Agent #36, Gemini Vision foreign menu translation + kosher/allergen flags, itemized receipt OCR -> `live-group-trip-room` split, Telegram `/menu` & `/receipt`, MCP tool #16)
3. `live-voice-concierge` (9 tasks — Agent #37, browser Web Speech STT/TTS Voice Orb, Web Audio API `PannerNode`/`BiquadFilterNode` spatial cues, Hebrew phonetic phrasebook cards, MCP tool #17)
4. `layover-lounge-optimizer` (9 tasks — Agent #38, TLV + top 20 hub lounge directory, Israeli credit-card eligibility matcher, safe leave-airport GO/STAY calculator & micro-itinerary, Telegram `/lounge`, MCP tool #18)
5. `offline-pwa-trip-vault` (10 tasks — Agent #39, SHA-256 signed Offline Survival Pack, IndexedDB/PWA vault, emergency SOS strip, fullscreen Local-Script Taxi Cards, MCP tool #19, + V15 state docs sync)

### Non-Negotiable Engineering Guardrails
1. **OpenSpec Apply-Verify-Archive Loop:** Implement **one change at a time** in the exact order above (`a2a-protocol-gateway` -> `trip-expense-menu-vision` -> `live-voice-concierge` -> `layover-lounge-optimizer` -> `offline-pwa-trip-vault`). Before coding each change, read its `proposal.md`, `specs/<capability>/spec.md`, `design.md`, and `tasks.md` from disk, and check off every task in `tasks.md` as it lands.
2. **Clean Git Hygiene:** Never push directly to `main` and never commit onto an already-merged branch. Before starting each change, check `git status` and cut a fresh feature branch from `origin/main` (e.g., `feat/openspec-a2a-protocol-gateway`), use Conventional Commits (`feat(scope): ...`), and open a PR (`gh pr create`) for CodeRabbit/Context7 review.
3. **Strict Modularity (`<= 200 LOC`):** Every new backend Python module and frontend React/TSX component MUST stay `<= 200` lines of code, single-purpose, and cleanly decoupled. Do NOT bloat `orchestrator.py` or `TripResultView.tsx`—import thin hooks/components.
4. **Strict Contracts & Live SSE Transparency:** Define strict Pydantic v2 schemas (backend) and matching Zod + TypeScript interfaces (frontend). Never use static loading spinners for multi-agent work—stream real-time SSE stages (`[STAGE: ...]`) directly to the UI.
5. **Localization & BiDi Standard:** Full Hebrew RTL + English LTR parity, Israeli dates formatted as `DD/MM/YYYY`, and multi-currency support (`USD $`, `EUR €`, `ILS ₪`).
6. **Render & Vercel Production Resilience:** Backend tools must use in-memory processing with deterministic offline fallback mocks (zero status-127 failures on Render). Frontend components must preserve zero-overhead Next.js SSR (`typeof window !== "undefined"` guards for Web Audio/Speech/IndexedDB) and strict TypeScript type safety for Vercel.
7. **Windows Antigravity IDE Rule:** When running terminal commands locally on Windows Antigravity IDE, prefix npm/npx commands with `cmd /c` (e.g., `cmd /c npx tsc --noEmit`).

### Execution Protocol (Repeat per Change)
For the active change `<change-name>`:
1. Inspect `openspec/changes/<change-name>/` (`proposal.md`, `specs/`, `design.md`, `tasks.md`) and confirm all target files before editing.
2. Implement Backend Schemas, Core Tools/Services, FastAPI Router, MCP Tool, and Telegram Hooks (keeping each file `<= 200 LOC`).
3. Implement Frontend Zod Validators, Next.js API Proxy Route, and Liquid Glass 4.0 Pro RTL Components (`<= 200 LOC`).
4. Write comprehensive `pytest` unit + API + security + fallback tests for the change.
5. Run the **Verification Gate**:
   - Backend: `pytest`, `flake8`, `python backend/scripts/verify_agent_suite.py`, and line-count check (`<= 200 LOC`) on all newly created files.
   - Frontend: `cmd /c npx tsc --noEmit` and `cmd /c npm run build`.
6. Update all completed checkboxes in `openspec/changes/<change-name>/tasks.md`, run `openspec status --change <change-name>`, and summarize results + PR link before archiving (`openspec archive <change-name>`) and moving to the next change.

### Start Now
Begin with Change #1: **`a2a-protocol-gateway`**. Read `openspec/changes/a2a-protocol-gateway/` and confirm your branch and file plan before making the first code edit.
```
