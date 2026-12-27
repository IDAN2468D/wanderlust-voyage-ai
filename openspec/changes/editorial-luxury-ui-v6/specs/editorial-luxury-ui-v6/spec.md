# editorial-luxury-ui-v6 Specification

## Purpose
Redesign Wanderlust Voyage AI's entire frontend (desktop and mobile) into **Editorial Luxury V6**—a warm, airy Light Editorial design system (inspired by Airbnb & Aman) with seamless Dark Mode support, responsive mobile bottom-sheet ergonomics, and full-app visual consistency across all 11 routes and Track-H AI modals while enforcing `<= 200 LOC` for all new modules.

## ADDED Requirements

### Requirement: Semantic Light Editorial & Dark Mode Design System
The system SHALL define semantic CSS custom properties in `frontend/styles/tokens-v6.css` (imported by `globals.css`) and mapped in `tailwind.config.ts` for both Light Editorial (`:root`, default: warm alabaster `#FAF8F5`, crisp white `#FFFFFF`, warm sand `#F3EFE9`, espresso ink `#1C1917`, deep teal `#0F766E`, warm terracotta `#B45309`) and Dark Editorial (`.dark`: refined obsidian `#0B0F17`, slate surface `#131A26`, luminous mint `#2DD4BF`, champagne `#E5B869`).

#### Scenario: First-time visitor loads the app in Light Editorial mode without FOUC
- **WHEN** a user opens Wanderlust Voyage AI without a saved theme preference
- **THEN** the page renders immediately in Light Editorial mode (`#FAF8F5` canvas, `#1C1917` primary text) with zero dark-flash before hydration and meets WCAG AA contrast across all text and interactive controls.

#### Scenario: User switches between Light and Dark mode
- **WHEN** a user clicks `ThemeToggle` in the desktop Navbar or mobile header/settings
- **THEN** `ThemeContext` toggles the `.dark` class on `<html>`, persists the preference in `localStorage`, and all pages, cards, Bento tiles, and modals update smoothly without page reload.

### Requirement: Responsive Desktop Editorial Header & Mobile Bottom Dock + Bottom Sheets
The system SHALL render a clean, airy sticky header (`Navbar.tsx`) on desktop (`>= 1024px`) with a centered `⌘K` search pill, concise navigation links, and theme/currency/locale controls; on mobile (`< 768px`), the system SHALL render a minimal top bar, a thumb-friendly 5-item `MobileEditorialDock` (`>= 44x44px` touch targets, `pb-safe`), and `MobileBottomSheet` drawers for filters and tool pickers.

#### Scenario: Mobile user navigates and opens filters on a 375px viewport
- **WHEN** a user views the app at `375px` width in Hebrew RTL (`dir="rtl"`)
- **THEN** there is zero horizontal overflow (`document.documentElement.scrollWidth <= window.innerWidth`), all bottom dock buttons are reachable with one thumb above the iOS/Android safe area, and filter/tool controls open in a bottom-anchored `MobileBottomSheet`.

### Requirement: Editorial Home Hero, Segmented Search Bar & Magazine Trip Results
The system SHALL upgrade `app/page.tsx`, `HeroCommandStage.tsx`, `TripForm.tsx`, and `TripResultView.tsx` to an airy Editorial Luxury layout: a segmented Airbnb-style desktop search bar (collapsing cleanly on mobile), spacious destination lookbook cards, high-contrast Light/Dark `BentoTripOverview` + `BentoBudgetRing`, and a sticky desktop `TripDayRail` (horizontal snap-strip on mobile) for effortless day-by-day itinerary browsing.

#### Scenario: Traveler browses a generated multi-day itinerary on desktop and mobile
- **WHEN** a multi-day trip is rendered in `TripResultView.tsx`
- **THEN** desktop displays a sticky day-navigation rail alongside spacious magazine-style day cards and a crisp Bento overview, while mobile displays a horizontal snap-strip of day pills with zero cramped tables or clipped text.

### Requirement: Full-App Secondary Routes & Track-H Modals Visual Parity
The system SHALL migrate all 10 secondary routes (`/discover`, `/destinations`, `/experiences`, `/flights`, `/trips`, `/room/[token]`, `/profile`, `/blog`, `/about`, `/login`), `Footer.tsx`, `CommandPaletteModal.tsx`, and `components/track-h/*` modals/cards to semantic V6 surface/text/border tokens using `EditorialPageShell` where applicable.

#### Scenario: User navigates across secondary routes in Light and Dark mode
- **WHEN** a user visits `/flights`, `/destinations`, `/trips`, `/profile`, or opens a Track-H modal (e.g., Menu/Receipt Scanner, Reel-to-Itinerary, Visa Compliance) in Light mode
- **THEN** no legacy dark-only `#050811` / `bg-slate-900` / unreadable white-on-white blocks appear, and every page maintains consistent editorial spacing, typography, and RTL/LTR alignment.
