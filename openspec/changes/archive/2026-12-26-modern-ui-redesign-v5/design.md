# Design: Liquid Glass 5.0 — Spatial Bento & Editorial Obsidian UI Redesign

## Context
Benchmarking 2026 AI travel leaders (Mindtrip, Layla, Apple Liquid Glass, and Spatial Bento SaaS interfaces) highlights three key upgrades for Wanderlust Voyage AI:
1. **Replace form fatigue with a Conversational Omnibar** backed by instant structured pill filters.
2. **Replace long linear result walls with an Asymmetric Bento Grid** where users grasp destination, budget (`₪/$/€`), flight/visa readiness, and AI agent actions in under 3 seconds.
3. **Declutter the top Navbar** by moving 35+ agent entry points into a sleek `⌘K` / `Ctrl+K` Command Palette + floating glass capsule header.

## Visual Direction & Design Tokens
- **Palette:**
  - Canvas Obsidian: `#04070E` (deep night backdrop)
  - Elevated Bento Surface: `#0B1220` -> `#0F172A` with subtle `1px solid rgba(255,255,255,0.10)` border and `inset 0 1px 0 rgba(255,255,255,0.08)` top sheen
  - Primary Accent (Luminous Mint): `#2DD4BF` / `#5EEAD4` (primary CTAs, active tabs, SSE live pulse)
  - Luxury Secondary Accent (Warm Champagne): `#EAB308` / `#F5D08A` (VIP/lounge/luxury highlights, star ratings)
  - Semantic Alerts: Emerald `#10B981` (OK/Kosher/Synced), Amber `#F59E0B` (Warning), Rose `#F43F5E` (Critical)
- **Typography:**
  - Editorial Display Headlines: `Frank Ruhl Libre` (serif) paired with crisp `Heebo` (sans-serif) for Hebrew/English UI body & tabular numerals (`tabular-nums`) for prices (`₪`, `$`, `€`) and dates (`DD/MM/YYYY`).
- **Motion:**
  - 120Hz GPU-only transitions (`transform-gpu`, `opacity`, `cubic-bezier(0.16, 1, 0.3, 1)`), respecting `prefers-reduced-motion`.

## Architecture & Module Breakdown (`<= 200 LOC` per file)
1. `frontend/styles/tokens-v5.css` (`<= 140 LOC`): CSS custom properties, `.bento-tile`, `.glass-capsule`, `.btn-champagne`, `.ambient-aurora`, and reduced-motion guards.
2. `frontend/lib/ui-v5/commandActions.ts` (`<= 120 LOC`): Typed registry of bilingual (`he`/`en`) Command Palette actions (navigation + modal triggers) with keywords.
3. `frontend/components/ui-v5/CommandPaletteModal.tsx` (`<= 195 LOC`): Floating Liquid Glass `⌘K`/`Ctrl+K` launcher with fuzzy search and full keyboard navigation.
4. `frontend/components/ui-v5/HeroCommandStage.tsx` (`<= 195 LOC`): Editorial atmospheric hero with Conversational Omnibar, 1-click vibe/destination chips, and expandable quick-filter bar.
5. `frontend/components/ui-v5/BentoBudgetRing.tsx` (`<= 150 LOC`): Pure SVG animated circular budget breakdown ring with `tabular-nums` in `₪ / $ / €`.
6. `frontend/components/ui-v5/BentoSwarmPulse.tsx` (`<= 150 LOC`): Compact live SSE multi-agent status pill bar replacing verbose log walls during idle/completed states.
7. `frontend/components/ui-v5/BentoTripOverview.tsx` (`<= 195 LOC`): Responsive 12-column asymmetric Bento Grid assembling destination summary, `BentoBudgetRing`, `BentoSwarmPulse`, compliance strip, and Quick Actions Dock.
8. `frontend/components/ui-v5/MobileGlassDock.tsx` (`<= 145 LOC`): Refined floating glass bottom dock with safe-area insets and quick Command/Scanner triggers.

## Integration & Resilience
- **Non-Breaking Mounting:** Mount `CommandPaletteModal` in `Navbar.tsx` (with compact `⌘K` pill), `HeroCommandStage` in `app/page.tsx` (bridging directly to existing `TripForm` submit handler), and `BentoTripOverview` at the top of `TripResultView.tsx`.
- **SSR & Type Safety:** All `window` / `document` keyboard listeners live strictly inside `useEffect`; zero hydration mismatches on Vercel `next build`.
- **RTL & BiDi:** Logical Tailwind spacing (`ms-`, `me-`, `ps-`, `pe-`, `text-start`) and `dir="ltr"` isolation on currency/keyboard shortcuts (`⌘K`, `DD/MM/YYYY`).
