# Tasks: Editorial Luxury UI V6 — Light Editorial (Airbnb / Aman) + Dark Mode

## 1. Design System V6 Tokens & Theme Engine
- [x] 1.1 Create `frontend/styles/tokens-v6.css` (`<= 160 LOC`) with Light Editorial (`:root`) and Dark Editorial (`.dark`) CSS variables, `.editorial-card`, `.editorial-glass`, `.editorial-pill`, `.editorial-btn-primary`, and `prefers-reduced-motion` guards; import in `frontend/app/globals.css`.
- [x] 1.2 Extend `frontend/tailwind.config.ts` with semantic color utilities (`canvas`, `surface`, `elevated`, `ink`, `ink-muted`, `hairline`, `brand`, `luxury`) backed by CSS variables while keeping backward compatibility for `mint`, `obsidian`, and `champagne`.
- [x] 1.3 Create `frontend/context/ThemeContext.tsx` (`<= 120 LOC`) and `frontend/components/ui-v6/ThemeToggle.tsx` (`<= 90 LOC`) with `localStorage` persistence and Light Editorial as the default theme.
- [x] 1.4 Update `frontend/app/layout.tsx` to wrap the app in `ThemeProvider`, remove hardcoded `className="dark"` and `bg-[#050811]`, add a zero-FOUC inline theme script, and update metadata description to reflect 36+ AI travel specialists.

## 2. Core Responsive Shell: Navbar, Mobile Dock & Bottom Sheets
- [x] 2.1 Create `frontend/components/ui-v6/MobileBottomSheet.tsx` (`<= 150 LOC`) — responsive bottom drawer on mobile (`< md`) and centered editorial dialog on desktop (`>= md`) with safe-area support and ESC dismiss.
- [x] 2.2 Create `frontend/components/ui-v6/MobileEditorialDock.tsx` (`<= 160 LOC`) with 5 thumb-friendly (`>= 44x44px`) RTL/LTR tabs and wire into `frontend/components/MobileBottomNav.tsx`.
- [x] 2.3 Create `frontend/components/ui-v6/EditorialPageShell.tsx` (`<= 120 LOC`) for consistent header, spacing, and mobile bottom-dock clearance across all secondary pages.
- [x] 2.4 Refactor `frontend/components/Navbar.tsx` and `frontend/components/ui-v5/CommandPaletteModal.tsx` to airy Light/Dark editorial styling, mounting `ThemeToggle` and keeping mobile top bar minimal and clean.
- [x] 2.5 Upgrade `frontend/components/Footer.tsx` to refined Light/Dark editorial styling.

## 3. Home Hero, Segmented Search Bar & Trip Form
- [x] 3.1 Create `frontend/components/ui-v6/EditorialSearchBar.tsx` (`<= 195 LOC`) featuring an Airbnb-style segmented bar on desktop and compact pill + `MobileBottomSheet` picker on mobile.
- [x] 3.2 Upgrade `frontend/components/ui-v5/HeroCommandStage.tsx`, `frontend/components/TripForm.tsx`, and `frontend/app/page.tsx` to Light Editorial photography-first hierarchy, generous whitespace, and seamless Dark Mode parity.

## 4. Magazine-Style Trip Results & Bento Overview
- [x] 4.1 Create `frontend/components/ui-v6/TripDayRail.tsx` (`<= 150 LOC`) — sticky day-navigation rail on desktop and horizontal snap-strip pills on mobile.
- [x] 4.2 Upgrade `frontend/components/ui-v5/BentoTripOverview.tsx`, `BentoBudgetRing.tsx`, `BentoSwarmPulse.tsx`, and `AgentStreamLogs.tsx` to semantic Light/Dark editorial card styling.
- [x] 4.3 Upgrade `frontend/components/TripResultView.tsx` and `frontend/components/BookingPaymentModal.tsx` to editorial magazine layout, mounting `TripDayRail` and ensuring crisp mobile readability without horizontal overflow.

## 5. Full-App Secondary Routes & Track-H Modals Harmonization
- [x] 5.1 Migrate Discovery & Inspiration routes (`/discover`, `/destinations`, `/experiences`, `/blog`, `/about`) to `EditorialPageShell` and semantic Light/Dark editorial tokens.
- [x] 5.2 Migrate Utility & Account routes (`/flights`, `/trips`, `/room/[token]`, `/profile`, `/login`) to semantic Light/Dark editorial tokens with responsive mobile cards/tables.
- [x] 5.3 Update `frontend/components/SearchModal.tsx`, `VideoModal.tsx`, and `frontend/components/track-h/*` modals & cards (`ReceiptMenuScannerModal`, `ReelToItineraryModal`, `ReservationImportModal`, `ElasticVacationSearchModal`, `ScreenshotLookbookModal`, `A2AFederationPanel`, `VisaComplianceCard`, `PriceGuardShieldCard`, `ProactiveInterestsCard`, `TelegramMiniAppShell`, `SidekickPulseStrip`, `SharedPackingList`, `RoomActivityFeed`, `AcpAgentBridgeModal`) to semantic V6 Light/Dark styling.

## 6. Verification & Visual Polish Gate
- [x] 6.1 Verify all newly created files in `frontend/components/ui-v6/`, `frontend/context/ThemeContext.tsx`, and `frontend/styles/tokens-v6.css` are strictly `<= 200 LOC`.
- [x] 6.2 Run `npx tsc --noEmit` and `npm run build` in `frontend/` with zero TypeScript, ESLint, or SSR hydration errors.
- [ ] 6.3 Audit Light Editorial & Dark Mode across both desktop (`1440px`) and mobile (`375px`) viewports in Hebrew RTL (`dir="rtl"`) and English LTR (`dir="ltr"`), verifying `DD/MM/YYYY`, `₪/$/€`, zero horizontal overflow, and `>= 44x44px` mobile touch targets. _(Static code/contrast audit passed; live 1440px/375px visual screenshot inspection pending.)_
