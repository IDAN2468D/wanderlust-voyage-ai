# Proposal: Liquid Glass 5.0 — Spatial Bento & Editorial Obsidian UI Redesign

## Why
Wanderlust Voyage AI has grown to 35+ autonomous agents and rich multi-modal workflows (A2A Federation, Menu/Receipt Vision Scanner, Visa Compliance, Reel-to-Itinerary, Live Group Room, Hybrid Search), yet the frontend still relies on a legacy linear layout (`TripResultView.tsx`, dense `Navbar.tsx`, and a traditional multi-field form). Modern 2026 AI travel leaders (Mindtrip, Layla, Apple Liquid Glass, and Spatial Bento dashboards) shift from cluttered linear pages to:
1. **Restrained Liquid Glass 5.0** (translucent frosted surfaces reserved for floating nav, command bar, and key overlays—never heavy blur everywhere).
2. **Conversational Omnibar Hero** (natural-language trip prompt + expandable quick-filter pills).
3. **Asymmetric Bento Grid Dashboard** (modular, scannable tiles for route, budget ring, live SSE swarm pulse, compliance, and quick tools).
4. **Unified `⌘K` / `Ctrl+K` Command Palette** surfacing all 35+ agent tools cleanly without overcrowding the Navbar.

## What Changes
- **Design Tokens v5 (`frontend/styles/tokens-v5.css` & `tailwind.config.ts`):** Introduce Editorial Obsidian (`#04070E` / `#090E1A`), Luminous Mint (`#2DD4BF`), Warm Champagne (`#EAB308` / `#F5D08A`), specular `1px` glass borders, kinetic serif/sans typography scale (`Frank Ruhl Libre` + `Heebo`), and GPU-only (`transform-gpu`, `opacity`) motion tokens with `prefers-reduced-motion` support.
- **Floating Glass Capsule Navbar & Command Palette (`frontend/components/ui-v5/FloatingGlassNav.tsx`, `CommandPaletteModal.tsx`, each `<= 200 LOC`):** Streamlined floating pill header with instant `⌘K` / `Ctrl+K` launcher for all AI tools (Menu/Receipt Scanner, Visa Check, Reel-to-Itinerary, Group Room, A2A Panel, TLV Flights, Hybrid Search).
- **Conversational Omnibar Hero (`frontend/components/ui-v5/HeroCommandStage.tsx`, `<= 200 LOC`):** Cinematic dark atmospheric hero with a single-bar AI trip prompt ("תכנן לי 5 ימים בטוקיו עם אוכל כשר ותקציב ₪12,000"), instant suggestion chips, and collapsible structured fields (`DD/MM/YYYY`, travelers, `₪/$/€`) wired directly into the existing SSE orchestrator flow.
- **Asymmetric Bento Trip Overview (`frontend/components/ui-v5/BentoTripOverview.tsx`, `BentoBudgetRing.tsx`, `BentoSwarmPulse.tsx`, each `<= 200 LOC`):** Modular Bento tray mounted at the top of `TripResultView.tsx` presenting KPIs, budget breakdown ring (`₪/$/€`), live SSE agent telemetry pills, visa/flight status strip, and 1-click tool dock.
- **Unified Mobile Dock (`frontend/components/ui-v5/MobileGlassDock.tsx`, `<= 160 LOC`):** Thumb-friendly floating glass bottom dock with safe-area padding (`pb-safe`) and zero horizontal overflow on 360px–430px viewports.

### Scope Boundaries
- **In Scope:** Design tokens v5, Floating Glass Navbar + `⌘K` Command Palette, Conversational Omnibar Hero, Asymmetric Bento Trip Overview tiles, Mobile Glass Dock, Hebrew RTL + English LTR BiDi parity, `DD/MM/YYYY` & `₪/$/€` formatting, and 120Hz GPU-accelerated transitions.
- **Out of Scope:** Modifying FastAPI backend endpoints or Pydantic schemas, deleting legacy routes, or introducing heavy 3D WebGL scenes that degrade mobile LCP/FPS.

## Capabilities

### New Capabilities
- `modern-ui-redesign-v5`: Liquid Glass 5.0 design tokens, Spatial Bento Trip Dashboard, Conversational Omnibar Hero, and unified `⌘K` AI Agent Command Palette.

### Modified Capabilities
- `navbar-navigation`: Upgrade header to floating glass capsule with `⌘K` launcher and clean tool access.
- `trip-result-view`: Mount modular `BentoTripOverview` header above existing detailed itinerary tabs without increasing `TripResultView.tsx` bloat.

## Impact
- **Frontend:** New modular directory `frontend/components/ui-v5/` (all files strictly `<= 200 LOC`), updated `frontend/app/globals.css` & `frontend/tailwind.config.ts`, thin mounts in `Navbar.tsx`, `app/page.tsx`, and `TripResultView.tsx`.
- **Performance & Accessibility:** Zero-reflow `transform-gpu` animations, restrained `backdrop-filter` usage for 60–120fps scrolling, WCAG AA contrast on dark obsidian surfaces, and `prefers-reduced-motion` support.
- **Deployment:** 100% Vercel SSR compatible (`typeof window !== "undefined"` guards for keyboard shortcuts & media queries).
