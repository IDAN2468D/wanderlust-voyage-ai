# Proposal: Editorial Luxury UI V6 — Light Editorial (Airbnb / Aman) + Dark Mode Across Desktop & Mobile

## Why
Wanderlust Voyage AI currently defaults to a dark-only Obsidian interface (`#050811`) with dense glassmorphism cards (`ui-v5`) and large monolithic legacy pages (`app/page.tsx`, `TripResultView.tsx`, `Navbar.tsx`, `flights/page.tsx`, `profile/page.tsx`, `login/page.tsx`). While functional, the current UI feels visually heavy during daytime travel planning, lacks a light-mode experience, and suffers from mobile density and cramped modal ergonomics on 360px–430px viewports.

Modern luxury travel platforms (Airbnb, Aman Resorts, Monocle Travel) prioritize:
1. **Warm Light Editorial as the Default Experience:** Generous whitespace, warm alabaster/sand surfaces (`#FAF8F5` / `#FFFFFF` / `#F3EFE9`), high-contrast espresso ink (`#1C1917`), refined serif/sans typography (`Frank Ruhl Libre` + `Heebo`), and calm Mediterranean teal & warm terracotta accents—paired with a refined **Dark Editorial Mode** toggle for nighttime browsing.
2. **True Mobile-First + Desktop Parity:** Segmented Airbnb-style search/omnibar on desktop that collapses gracefully into a thumb-friendly stacked pill + native-feeling **Mobile Bottom Sheets** (`>= 44x44px` touch targets, `pb-safe`, zero horizontal overflow) on mobile.
3. **Full-App Visual Consistency:** Migrating every route (`/`, `/discover`, `/destinations`, `/experiences`, `/flights`, `/trips`, `/room/[token]`, `/profile`, `/blog`, `/about`, `/login`) and all Track-H AI modals off hardcoded dark colors onto semantic Light/Dark CSS custom properties.

## What Changes
- **Semantic Design System V6 (`frontend/styles/tokens-v6.css`, `frontend/tailwind.config.ts`, `frontend/app/globals.css`):** Define semantic CSS variables (`--bg-canvas`, `--bg-surface`, `--bg-elevated`, `--text-primary`, `--text-secondary`, `--border-hairline`, `--accent-primary`, `--accent-luxury`) supporting both `:root` (Light Editorial default) and `.dark` (Refined Obsidian Editorial).
- **Theme Engine (`frontend/context/ThemeContext.tsx`, `frontend/components/ui-v6/ThemeToggle.tsx`, `frontend/app/layout.tsx`):** Add persistent Light/Dark/System theme switching with zero-FOUC hydration script in `RootLayout` and `themeColor` metadata support.
- **Editorial Navigation & Mobile Sheet System (`frontend/components/ui-v6/EditorialNavbar.tsx`, `MobileEditorialDock.tsx`, `MobileBottomSheet.tsx`, `EditorialPageShell.tsx` — all `<= 200 LOC`):** Airy sticky header on desktop with centered `⌘K` omnibar pill, clean 4-item navigation, theme/currency/locale controls; thumb-friendly floating bottom tab bar and swipe-ready bottom sheets on mobile.
- **Core Screens Redesign (Desktop + Mobile):**
  - **Home & Planner (`app/page.tsx`, `HeroCommandStage.tsx`, `TripForm.tsx`):** Editorial full-bleed photography hero, segmented Airbnb-style trip omnibar, spacious curated destination cards, and calm multi-step form ergonomics.
  - **Trip Results (`TripResultView.tsx`, `BentoTripOverview.tsx`, `BentoBudgetRing.tsx`, `BentoSwarmPulse.tsx`, `BookingPaymentModal.tsx`):** Magazine-style itinerary layout with sticky day-rail on desktop, horizontal snap-strip day pills on mobile, high-contrast Bento summary cards, and mobile bottom-sheet checkout/tool drawers.
- **Full Secondary Routes & Track-H Modals Harmonization:** Update all 10 secondary routes, `Footer.tsx`, `CommandPaletteModal.tsx`, `SearchModal.tsx`, and `components/track-h/*` modals/cards to use semantic V6 tokens so Light and Dark modes look cohesive everywhere.

### Scope Boundaries
- **In Scope:** Full frontend visual system (Light Editorial default + Dark Mode toggle), responsive desktop (1280px–1440px+) & mobile (360px–430px) layouts across all 11 routes and Track-H modals, Hebrew RTL (`dir="rtl"`) & English LTR (`dir="ltr"`) parity, `DD/MM/YYYY` & `₪/$/€` formatting, and `<= 200 LOC` modularity for all new components.
- **Out of Scope:** Modifying FastAPI backend routes, Agno agent logic, database schemas, or introducing heavy 3D/WebGL dependencies that degrade mobile LCP.

## Capabilities

### New Capabilities
- `editorial-luxury-ui-v6`: Semantic Light Editorial (Airbnb/Aman) + Dark Mode design system, `ThemeContext`, `MobileBottomSheet`, `EditorialPageShell`, and responsive desktop/mobile layout architecture across all routes.

### Modified Capabilities
- `navbar-navigation`: Upgrade `Navbar.tsx` and `MobileBottomNav.tsx` to airy Light/Dark editorial styling with Theme toggle and thumb-friendly mobile navigation.
- `trip-result-view`: Upgrade `TripResultView.tsx` and `ui-v5` Bento tiles to Light/Dark editorial surfaces, sticky desktop day navigation, and mobile snap-strip + bottom-sheet ergonomics.
- `secondary-routes-ui`: Harmonize `/discover`, `/destinations`, `/experiences`, `/flights`, `/trips`, `/room/[token]`, `/profile`, `/blog`, `/about`, `/login`, and Track-H modals with semantic V6 tokens.

## Impact
- **Frontend:** New modular directory `frontend/components/ui-v6/` (every file `<= 200 LOC`), `frontend/context/ThemeContext.tsx`, `frontend/styles/tokens-v6.css`, and progressive semantic-token adoption across `frontend/app/**` and `frontend/components/**`.
- **Accessibility & Performance:** WCAG AA/AAA contrast in both Light and Dark modes, `>= 44x44px` mobile touch targets, reduced `backdrop-filter` overhead for 60–120fps mobile scrolling, and `prefers-reduced-motion` compliance.
- **Deployment:** Zero SSR hydration mismatch (`next build` + `tsc --noEmit` verified) and full Vercel/Docker compatibility.
