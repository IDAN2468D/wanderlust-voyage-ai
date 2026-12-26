# Tasks: Liquid Glass 5.0 — Spatial Bento & Editorial Obsidian UI Redesign

## 1. Design System Tokens & Tailwind Extension
- [x] 1.1 Create `frontend/styles/tokens-v5.css` (`<= 200 LOC`) with Obsidian/Mint/Champagne custom properties, `.bento-tile`, `.glass-capsule`, specular border utilities, `transform-gpu` transitions, and `prefers-reduced-motion` rules; import in `frontend/app/globals.css`.
- [x] 1.2 Extend `frontend/tailwind.config.ts` with `champagne` and `obsidian` color scales and `display` font utility without breaking existing `mint` tokens.

## 2. Unified `⌘K` Command Palette & Floating Glass Navbar
- [x] 2.1 Create `frontend/lib/ui-v5/commandActions.ts` (`<= 200 LOC`) defining bilingual (`he`/`en`) agent actions (Trip Planner, Vision Menu/Receipt Scanner, Visa Check, Reel-to-Itinerary, Group Room, TLV Flights, Hybrid Search).
- [x] 2.2 Build `frontend/components/ui-v5/CommandPaletteModal.tsx` (`<= 200 LOC`) with `Cmd+K`/`Ctrl+K` shortcut, live Hebrew/English filtering, keyboard arrow navigation, and RTL Liquid Glass styling.
- [x] 2.3 Upgrade `frontend/components/Navbar.tsx` to floating glass capsule styling and mount the `⌘K` Command Palette trigger pill cleanly alongside the Vision Scanner button.

## 3. Conversational Omnibar Hero
- [x] 3.1 Build `frontend/components/ui-v5/HeroCommandStage.tsx` (`<= 200 LOC`) with editorial serif/sans headline, natural-language AI trip omnibar, 1-click Israeli & global prompt chips, and expandable quick-filter pills (`DD/MM/YYYY`, travelers, `₪/$/€`).
- [x] 3.2 Wire `HeroCommandStage` into `frontend/app/page.tsx` so natural-language submissions populate and trigger the live SSE trip planning pipeline seamlessly.

## 4. Asymmetric Bento Grid Trip Overview & Mobile Glass Dock
- [x] 4.1 Build `frontend/components/ui-v5/BentoBudgetRing.tsx` (`<= 200 LOC`) — pure SVG circular budget visualization with `tabular-nums` in `₪ / $ / €`.
- [x] 4.2 Build `frontend/components/ui-v5/BentoSwarmPulse.tsx` (`<= 200 LOC`) — compact live SSE multi-agent status telemetry tile.
- [x] 4.3 Build `frontend/components/ui-v5/BentoTripOverview.tsx` (`<= 200 LOC`) combining Destination Hero, `BentoBudgetRing`, `BentoSwarmPulse`, compliance/flight strip, and Quick Actions Dock; mount cleanly at the top of `TripResultView.tsx`.
- [x] 4.4 Build `frontend/components/ui-v5/MobileGlassDock.tsx` (`<= 200 LOC`) with safe-area bottom insets and wire into `MobileBottomNav.tsx`.

## 5. Verification & Visual Polish Gate
- [x] 5.1 Verify all newly created files in `frontend/components/ui-v5/`, `frontend/lib/ui-v5/`, and `frontend/styles/tokens-v5.css` are strictly `<= 200 LOC`.
- [x] 5.2 Run `cmd /c npx tsc --noEmit` and `cmd /c npm run build` in `frontend/` with zero TypeScript or SSR errors.
- [x] 5.3 Verify Hebrew RTL (`dir="rtl"`) & English LTR (`dir="ltr"`) toggle, `⌘K` keyboard shortcut, responsive 375px mobile + 1440px desktop Bento grids, and `DD/MM/YYYY` + `₪/$/€` formatting.
