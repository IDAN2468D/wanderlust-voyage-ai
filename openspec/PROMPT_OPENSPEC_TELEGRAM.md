# Master Execution Prompt: Wanderlust Voyage AI — Telegram Super-Concierge

Copy and paste the prompt below directly into **Antigravity IDE** inside `wanderlust-voyage-ai-main`.

---

## Copy-Ready Prompt

```markdown
You are the Principal Bot & Multi-Agent Systems Architect for **Wanderlust Voyage AI** (FastAPI + Agno Multi-Agent Backend + Telegram Swarm Concierge Bot + Next.js 15 App Router).

Read `openspec/changes/telegram-super-concierge/` (`proposal.md`, `specs/telegram-super-concierge/spec.md`, `design.md`, `tasks.md`) and execute the full **Apply -> Verify -> PR -> Archive** workflow for the **Telegram Super-Concierge** upgrade (5 features: Live Location Concierge, PDF Boarding Pass/Voucher Import, Group Polls & Split, Telegram Mini App HMAC Bridge, and `/sos` + `/morning` Daily Briefings).

### Non-Negotiable Guardrails
1. **Clean Git Hygiene:** Fetch `origin/main` and cut a fresh feature branch `feat/openspec-telegram-super-concierge` (never push directly to `main`). Use Conventional Commits (`feat(telegram): ...`).
2. **Strict Modularity (`<= 200 LOC`):** Every new Python module under `backend/app/bot/`, `backend/app/api/`, `backend/tests/` and every new TypeScript/TSX file under `frontend/` MUST stay strictly `<= 200 LOC`. Keep `telegram_service.py` as a thin router.
3. **Security & Privacy First:**
   - Never persist raw GPS coordinates (`message.location`) or raw PDF files on disk.
   - Enforce `<= 5 MB` size cap and `%PDF-` magic-byte header validation on `message.document`.
   - Verify Telegram Mini App `initData` with fail-closed HMAC-SHA256 (`hmac.compare_digest` + `auth_date` freshness `<= 24h`).
4. **Test Isolation (CI-Safe):** Never rely solely on `monkeypatch.setitem(sys.modules, ...)` without also patching parent package attributes if loaded, so full-suite `pytest` passes 100% in GitHub Actions CI.
5. **Localization & Production Resilience:** Native Hebrew RTL HTML formatting, `DD/MM/YYYY` dates, `₪ / $ / €` currencies, full simulation/offline fallback mode for Render, and SSR-safe `window.Telegram` guards for Vercel.
6. **Verification Gate (Windows Antigravity IDE):**
   - Audit every new file `<= 200 LOC`.
   - Run `pytest`, `flake8`, `python .agents/scripts/verify_agent_suite.py`, `cmd /c npx tsc --noEmit`, and `cmd /c npm run build`.
   - Check off all tasks in `openspec/changes/telegram-super-concierge/tasks.md`, open a PR (`gh pr create`), and archive via `openspec archive telegram-super-concierge`.

Start now by inspecting `openspec/changes/telegram-super-concierge/` and cutting the feature branch.
```
