# Design: Editorial Luxury UI V6 — Light Editorial (Airbnb / Aman) + Dark Mode

## Context
Wanderlust Voyage AI spans 11 Next.js App Router pages (`page.tsx`, `discover`, `destinations`, `experiences`, `flights`, `trips`, `room/[token]`, `profile`, `blog`, `about`, `login`) and 20+ interactive AI modals/components (`ui-v5/*`, `track-h/*`, `TripForm`, `TripResultView`, `BookingPaymentModal`). Currently, `layout.tsx` hardcodes `<html className="dark">` and `bg-[#050811]`, and legacy pages hardcode dark slate classes (`bg-slate-900`, `text-white`, `border-white/10`), preventing a cohesive Light Editorial experience and creating dense mobile layouts.

## Visual Direction & Semantic Design Tokens (`tokens-v6.css`)

### Light Editorial Palette (Default `:root`)
- `--bg-canvas`: `#FAF8F5` (Warm Alabaster / Linen — calm luxury backdrop)
- `--bg-surface`: `#FFFFFF` (Crisp Editorial Card surface)
- `--bg-elevated`: `#F3EFE9` (Warm Sand / Stone — pills, inputs, grouped panels)
- `--bg-glass`: `rgba(250, 248, 245, 0.86)` with `blur(16px)` (floating header & mobile dock only)
- `--text-primary`: `#1C1917` (Deep Espresso Ink — WCAG AAA on `#FAF8F5` & `#FFFFFF`)
- `--text-secondary`: `#57534E` (Warm Stone Muted)
- `--text-tertiary`: `#78716C` (Subtle Caption / Metadata)
- `--border-hairline`: `rgba(28, 25, 23, 0.09)`
- `--border-strong`: `rgba(28, 25, 23, 0.16)`
- `--accent-primary`: `#0F766E` / hover `#115E59` (Mediterranean Deep Teal)
- `--accent-primary-soft`: `rgba(15, 118, 110, 0.09)`
- `--accent-luxury`: `#B45309` / `#C2843C` (Warm Terracotta / Burnished Gold)
- `--shadow-card`: `0 1px 2px rgba(28,25,23,0.04), 0 8px 24px -12px rgba(28,25,23,0.08)`
- `--shadow-float`: `0 12px 32px -8px rgba(28,25,23,0.14), 0 2px 6px rgba(28,25,23,0.05)`

### Dark Editorial Palette (`.dark`)
- `--bg-canvas`: `#0B0F17` (Refined Editorial Obsidian — softer than pure black)
- `--bg-surface`: `#131A26` (Elevated Slate Card)
- `--bg-elevated`: `#1B2433` (Grouped inputs & pills)
- `--bg-glass`: `rgba(11, 15, 23, 0.84)` with `blur(18px)`
- `--text-primary`: `#F8FAFC`
- `--text-secondary`: `#CBD5E1`
- `--text-tertiary`: `#94A3B8`
- `--border-hairline`: `rgba(255, 255, 255, 0.09)`
- `--border-strong`: `rgba(255, 255, 255, 0.16)`
- `--accent-primary`: `#2DD4BF` / hover `#5EEAD4` (Luminous Mint Teal)
- `--accent-primary-soft`: `rgba(45, 212, 191, 0.12)`
- `--accent-luxury`: `#E5B869` (Warm Champagne)

### Typography & Spacing Scale
- **Display / Editorial Headings:** `Frank Ruhl Libre Variable` (weight 500–700, tight tracking `-0.015em` for hero & destination titles).
- **UI Body & Controls:** `Heebo Variable` (15–16px base body, `tabular-nums` for `₪ / $ / €` prices and `DD/MM/YYYY` dates).
- **Whitespace Rhythm:** Generous editorial padding (`px-4 sm:px-6 lg:px-10`, max-width `max-w-7xl mx-auto`, section vertical spacing `py-10 md:py-16`, card padding `p-5 md:p-6`, radius `rounded-2xl` / `rounded-3xl`).

## Responsive Desktop vs. Mobile Architecture

### Desktop (`>= 1024px`)
- **Airy Sticky Header:** 72px height, brand wordmark on `start`, centered Airbnb-style interactive search/omnibar pill (`יעד · תאריכים · תקציב · ⌘K`), clean primary links (`גלה`, `טיסות`, `הטיולים שלי`, `חוויות`), compact utility cluster (Theme Toggle, Currency/Locale pill, User Menu).
- **Home Hero:** Editorial magazine split/framed photography hero with floating segmented search bar (Destination | Dates `DD/MM/YYYY` | Travelers & Budget | Primary CTA) + natural-language AI prompt toggle.
- **Trip Results (`TripResultView`):** 2-column layout on desktop (`lg:grid-cols-[260px_1fr]`) with a sticky Day & Section Navigation Rail on the `start` side and spacious Bento overview + timeline day cards on the main column.

### Mobile (`360px–767px`)
- **Minimal Top Bar:** 56px height, Brand logo + compact `⌘K` search icon + Theme toggle + Profile avatar (zero wrapped links or horizontal clutter).
- **Floating Bottom Tab Bar (`MobileEditorialDock`):** 5 thumb-friendly items (`בית`, `גלה`, `תכנן`, `הטיולים`, `פרופיל`) with `min-h-[44px] min-w-[44px]` hit areas, clear active pill state, and `pb-safe` (`env(safe-area-inset-bottom)`).
- **Native-Style Bottom Sheets (`MobileBottomSheet`):** Filters, Currency/Language selector, Vision Scanner options, and Quick Actions open as bottom-anchored sheets (`rounded-t-3xl`, drag handle, backdrop dismiss, `max-h-[85dvh]` scroll) on mobile and centered dialogs on desktop.
- **Horizontal Snap Strips:** Day selectors, vibe filters, and destination carousels use `.snap-strip` with clear touch padding and zero document-level horizontal overflow.

## Architecture & Module Breakdown (`<= 200 LOC` per new file)
1. `frontend/styles/tokens-v6.css` (`<= 160 LOC`): Complete Light (`:root`) & Dark (`.dark`) CSS variables, editorial card/surface utilities (`.editorial-card`, `.editorial-pill`, `.editorial-glass`, `.editorial-btn-primary`), and `prefers-reduced-motion` rules.
2. `frontend/context/ThemeContext.tsx` (`<= 120 LOC`): React context managing `"light" | "dark" | "system"`, syncing `document.documentElement.classList` and `localStorage("wanderlust-theme")`, defaulting to `"light"`.
3. `frontend/components/ui-v6/ThemeToggle.tsx` (`<= 90 LOC`): Accessible Light/Dark pill button with Lucide `Sun`/`Moon` icons and Hebrew/English `aria-label`.
4. `frontend/components/ui-v6/MobileBottomSheet.tsx` (`<= 150 LOC`): Responsive Sheet (bottom drawer on `< md`, centered editorial modal on `>= md`) with ESC dismiss, focus containment, and safe-area padding.
5. `frontend/components/ui-v6/EditorialPageShell.tsx` (`<= 120 LOC`): Shared layout wrapper for all secondary pages providing consistent `bg-canvas`, editorial header banner, breadcrumb/back affordance, `Navbar`, `Footer`, and `MobileEditorialDock` spacing (`pb-24 md:pb-0`).
6. `frontend/components/ui-v6/MobileEditorialDock.tsx` (`<= 160 LOC`): Upgraded Light/Dark mobile floating bottom navigation wired into `MobileBottomNav.tsx`.
7. `frontend/components/ui-v6/EditorialSearchBar.tsx` (`<= 195 LOC`): Segmented Airbnb-style desktop search bar + compact mobile trigger opening `MobileBottomSheet` filters, connected directly to the existing SSE trip planner pipeline.
8. `frontend/components/ui-v6/TripDayRail.tsx` (`<= 150 LOC`): Sticky desktop day-navigation rail + mobile horizontal snap-strip pill selector mounted cleanly inside `TripResultView.tsx`.

## Integration & Resilience
- **Zero-FOUC Theme Initialization:** Inline blocking `<script>` in `frontend/app/layout.tsx` reads `localStorage("wanderlust-theme")` before React hydration (defaulting to Light Editorial if unset), preventing dark-to-light flash.
- **Backward Compatibility:** Keep `.wanderlust-glass`, `.bento-tile`, and existing `mint`/`obsidian`/`champagne` Tailwind utilities mapped to V6 CSS variables so untouched sub-components automatically adapt cleanly to Light & Dark modes.
- **RTL & BiDi Hygiene:** Use logical Tailwind utilities (`ms-`, `me-`, `ps-`, `pe-`, `start-`, `end-`, `text-start`) and `dir="ltr"` on prices, phone numbers, dates (`DD/MM/YYYY`), and shortcuts (`⌘K`).
