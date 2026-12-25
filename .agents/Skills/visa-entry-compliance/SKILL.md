---
name: visa-entry-compliance
description: 'Proactively verifies visa, ETA/ESTA/ETIAS/UK-ETA entry rules, dual-passport optimization, multi-currency fees (USD/EUR/ILS), and 6-month/3-month passport validity rules for multi-stop itineraries (Agent #34).'
license: MIT
---

# Proactive Visa & Passport Entry Compliance (Agent #34)

## Protocol Flow
1. Accept privacy-first input (`nationalities`, optional `passport_expiry_date`, `destinations`, `departure_date`, `return_date`, `currency`). **Never collect or persist passport numbers or scanned passport images.**
2. Normalize Hebrew/English city and country names (`טוקיו`/`Tokyo` → `JP`, `פריז`/`Paris` → `FR`, etc.) against the versioned ruleset (`backend/app/tools/visa_rules_data.py`).
3. Evaluate each destination leg (`POST /api/v1/compliance/visa-check`) and optimize dual-citizenship selection (e.g., `["IL", "EU"]` recommends `EU` passport for Schengen to bypass ETIAS fees).
4. Compute exact calendar-safe required minimum passport expiry dates formatted as `DD/MM/YYYY`, flagging `status: "passport_invalid"` (`severity: "critical"`) when failing the 6-month or 3-month rule.
5. Stream `[STAGE: VISA_COMPLIANCE]` during multi-agent orchestration, expose `check_visa_and_passport_compliance` via FastMCP, and support `/visa <destination>` in Telegram.
6. Always display `last_verified_date`, official government application links, fees in `USD`/`EUR`/`ILS`, and a concise verification disclaimer.
