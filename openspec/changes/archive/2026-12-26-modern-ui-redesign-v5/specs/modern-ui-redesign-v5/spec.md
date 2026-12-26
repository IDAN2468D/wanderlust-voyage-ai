# modern-ui-redesign-v5 Specification

## Purpose
Upgrade Wanderlust Voyage AI's frontend to **Liquid Glass 5.0 (Spatial Bento & Editorial Obsidian)**—delivering a luxury, scannable, RTL-native AI travel experience with a Conversational Omnibar Hero, Asymmetric Bento Trip Overview, and unified `⌘K` Agent Command Palette while keeping every new component strictly `<= 200 LOC`.

## ADDED Requirements

### Requirement: Liquid Glass 5.0 Design Tokens & Restrained Surface Hierarchy
The system SHALL define semantic CSS custom properties (`--surface-obsidian`, `--surface-bento`, `--glass-specular`, `--accent-mint`, `--accent-champagne`) in `frontend/styles/tokens-v5.css` (imported by `globals.css`) and extend `tailwind.config.ts`, applying `backdrop-filter` selectively on floating overlays (Navbar, Command Palette, Modals) and solid-gradient obsidian surfaces on dense Bento cards for smooth 60–120fps performance.

#### Scenario: High-contrast readability and reduced-motion compliance
- **WHEN** the application renders in Hebrew (`dir="rtl"`) or English (`dir="ltr"`)
- **THEN** all primary text and badges meet WCAG AA contrast against obsidian surfaces, interactive hover/focus states animate only `transform` and `opacity` (`transform-gpu`), and animations gracefully disable when `prefers-reduced-motion: reduce` is active.

### Requirement: Unified `⌘K` / `Ctrl+K` AI Agent Command Palette
The system SHALL provide a keyboard-accessible Command Palette (`CommandPaletteModal.tsx`, triggered by `Cmd+K`, `Ctrl+K`, or the Navbar search pill) listing quick actions for core AI agents (Trip Planner, Menu/Receipt Vision Scanner, Visa Compliance, Reel-to-Itinerary, Live Group Room, TLV Flight Board, Hybrid Vacation Search, A2A Federation) with instant Hebrew & English fuzzy filtering.

#### Scenario: User presses Ctrl+K and searches "קבלה" or "visa"
- **WHEN** a user presses `Ctrl+K` (or clicks the Navbar command pill) and types `"קבלה"` or `"scanner"`
- **THEN** the Command Palette filters matching agent actions in real time, supports `ArrowUp`/`ArrowDown`/`Enter`/`Escape` keyboard navigation, and opens the corresponding modal or route cleanly.

### Requirement: Conversational Omnibar Hero with Expandable Structured Filters
The system SHALL render `HeroCommandStage.tsx` featuring a natural-language trip prompt bar, curated 1-click prompt chips (e.g., Tokyo Kosher, Amalfi Luxury, Swiss Alps Family), and expandable structured controls (dates in `DD/MM/YYYY`, traveler count, currency `ILS/USD/EUR`) that submit seamlessly to the existing SSE trip planning pipeline.

#### Scenario: Traveler submits a natural-language trip prompt from the Omnibar
- **WHEN** a user enters a Hebrew or English trip request into `HeroCommandStage` and submits
- **THEN** the UI transitions immediately into live SSE agent deliberation (`BentoSwarmPulse` / `AgentStreamLogs`) with zero static loading spinner.

### Requirement: Asymmetric Bento Grid Trip Overview
The system SHALL render `BentoTripOverview.tsx` at the top of generated trip results as a responsive asymmetric Bento Grid (`1 col` mobile, `2 cols` tablet, `12-col` desktop Bento layout) containing: Destination Hero & Route Summary tile, Multi-Currency Budget Ring (`₪/$/€`), Live AI Swarm Status tile, Compliance/Flight Quick-Status strip, and 1-Click Action Dock (Menu/Receipt Scanner, Export `.ics`, Share Group Room).

#### Scenario: Responsive Bento layout across desktop and mobile RTL
- **WHEN** a generated trip renders on desktop (`1440px`) and mobile (`375px`) in Hebrew RTL
- **THEN** the desktop view displays an asymmetric multi-tile Bento tray without clutter, and the mobile view stacks cleanly with zero horizontal page overflow (`overflow-x: hidden`).
