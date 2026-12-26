# Master Execution Prompt: Wanderlust Voyage AI — Modern UI Redesign (Liquid Glass 5.0)

Copy and paste the prompt below directly into **Antigravity IDE** inside `wanderlust-voyage-ai-main`.

---

## Copy-Ready Prompt

```markdown
You are the Principal UI/UX Design Engineer & Next.js 15 Architect for **Wanderlust Voyage AI** (Next.js 15 App Router, React 19, Tailwind CSS, Framer Motion, Hebrew RTL + English LTR).

Read `openspec/changes/modern-ui-redesign-v5/` (`proposal.md`, `specs/modern-ui-redesign-v5/spec.md`, `design.md`, `tasks.md`) and execute the full **Apply -> Verify -> PR -> Archive** workflow for **Liquid Glass 5.0 (Spatial Bento & Editorial Obsidian)**.

### Non-Negotiable Guardrails
1. **Clean Git Hygiene:** Fetch `origin/main` and cut a fresh feature branch `feat/openspec-modern-ui-redesign-v5` (never push directly to `main`). Use Conventional Commits (`feat(ui): ...`).
2. **Strict Modularity (`<= 200 LOC`):** Every new file under `frontend/components/ui-v5/`, `frontend/lib/ui-v5/`, and `frontend/styles/tokens-v5.css` MUST be strictly `<= 200 LOC`. Keep changes to `Navbar.tsx`, `app/page.tsx`, and `TripResultView.tsx` minimal and surgical (thin imports only).
3. **Liquid Glass 5.0 Restraint & 120Hz Performance:** Use Editorial Obsidian (`#04070E` / `#0B1220`), Luminous Mint (`#2DD4BF`), Warm Champagne (`#EAB308` / `#F5D08A`), and selective `backdrop-filter` only on floating overlays (Navbar, Command Palette, Modals). Animate only `transform` and `opacity` (`transform-gpu`) and respect `prefers-reduced-motion`.
4. **Full BiDi RTL + Israeli Locale Parity:** Use logical spacing (`ms-`, `me-`, `text-start`), `dir="ltr"` isolation on `⌘K` / dates (`DD/MM/YYYY`) / currency figures (`₪/$/€`), and zero SSR hydration mismatches (`typeof window !== "undefined"` guards).
5. **Verification Gate (Windows Antigravity IDE):**
   - Audit every new file `<= 200 LOC`.
   - Run `cmd /c npx tsc --noEmit` and `cmd /c npm run build` inside `frontend/`.
   - Check off all tasks in `openspec/changes/modern-ui-redesign-v5/tasks.md`, open a PR (`gh pr create`), and archive via `openspec archive modern-ui-redesign-v5`.

Start now by inspecting `openspec/changes/modern-ui-redesign-v5/` and cutting the feature branch.
```
