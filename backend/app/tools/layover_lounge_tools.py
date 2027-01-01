"""Agent #38 — Smart Layover & Airport Lounge Navigator calculation engine.

Pure deterministic offline engine; card tier slugs only (zero PAN/PII).
"""
from __future__ import annotations

import html
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from app.api.layover_schemas import (
    DutyFreeTip, LayoverOptimizeRequest, LayoverOptimizeResponse,
    LayoverStep, LoungeMatch, MoneyAmount, TerminalTransferInfo,
)
from app.tools.airport_lounge_data import (
    AIRPORT_ALIASES, AIRPORT_HUBS, CARD_PROGRAM_LABELS,
    DEFAULT_FX_RATES, LAST_VERIFIED_DATE, RULESET_VERSION,
)

MIN_SAFE_LAYOVER_HOURS, MIN_NET_CITY_MINUTES, HTTPX_TIMEOUT_SEC = 4.5, 90, 5.0
_DISC_HE = "זמני ביקורת גבולות ותור ביטחון הם הערכות שמרניות בלבד; יש לעקוב אחר לוח ההמראות בשדה."
_DISC_EN = "Immigration and security queues are conservative estimates; always monitor live airport boards."
_PRIV_HE = "פרטיות תחילה: שמות דרגת כרטיס בלבד — המערכת אינה מבקשת או שומרת מספרי כרטיס."
_PRIV_EN = "Privacy-first: card program tier names only — never requests or stores card numbers or PII."


def resolve_airport_code(raw: str) -> Optional[str]:
    """Normalize IATA code or Hebrew/English city name to a supported hub code."""
    key = (raw or "").strip().upper().replace("״", '"')
    if key in AIRPORT_HUBS:
        return key
    return next((code for alias, code in AIRPORT_ALIASES.items() if alias in key), None)


def convert_guest_fee(usd: float, display_currency: str = "ILS", fx: Optional[Dict[str, float]] = None) -> MoneyAmount:
    """Convert a guest lounge fee in USD to ILS, USD, and EUR."""
    rates = fx or DEFAULT_FX_RATES
    ils, eur, u = round(usd * float(rates.get("ILS", 3.70)), 2), round(usd * float(rates.get("EUR", 0.92)), 2), round(usd, 2)
    curr = display_currency if display_currency in ("ILS", "USD", "EUR") else "ILS"
    amt, sym = (ils, "₪") if curr == "ILS" else ((eur, "€") if curr == "EUR" else (u, "$"))
    fmt = f"{sym}{amt:,.0f}" if curr == "ILS" else f"{sym}{amt:,.2f}"
    return MoneyAmount(ils=ils, usd=u, eur=eur, display_currency=curr, display_amount=amt, display_formatted=fmt)


def format_date_ddmmyyyy(raw: Optional[str]) -> str:
    """Return Israeli DD/MM/YYYY format for YYYY-MM-DD or DD/MM/YYYY input."""
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        if raw:
            try:
                return datetime.strptime(raw.strip()[:10], fmt).strftime("%d/%m/%Y")
            except ValueError:
                pass
    return datetime.now().strftime("%d/%m/%Y")


def _hhmm(dt: datetime) -> str:
    return dt.strftime("%H:%M")


def _add_step(steps: List[LayoverStep], cur: datetime, dur: int, cat: str, t_he: str, t_en: str, d_he: str, d_en: str) -> datetime:
    nxt = cur + timedelta(minutes=dur)
    steps.append(LayoverStep(
        start_time=_hhmm(cur), end_time=_hhmm(nxt), duration_minutes=dur,
        title_he=t_he, title_en=t_en, detail_he=d_he, detail_en=d_en, category=cat,
    ))
    return nxt


def _build_steps(base_dt: datetime, layover_min: int, hub: Dict[str, Any], verdict: str) -> tuple[List[LayoverStep], str]:
    imm, rt, sec = int(hub["imm"]), int(hub["transit_rt"]), int(hub["sec"])
    half_tr = rt // 2
    cutoff_dt = base_dt + timedelta(minutes=max(0, layover_min - sec - half_tr))
    steps: List[LayoverStep] = []
    if verdict == "safe_city_excursion":
        cur = _add_step(steps, base_dt, imm, "immigration", "ביקורת דרכונים ויציאה", "Immigration & Exit", "הערכת זמן שמרנית ליציאה", "Conservative exit buffer")
        cur = _add_step(steps, cur, 15, "luggage", "שמירת חפצים", "Luggage Storage", hub["lug_he"], hub["lug_en"])
        cur = _add_step(steps, cur, half_tr, "transit", "נסיעה למרכז העיר", "Express Transit to City", "תחבורה מהירה מהשדה", "Direct airport express")
        rem = max(30, int((cutoff_dt - cur).total_seconds() // 60))
        per_stop = max(25, rem // max(1, len(hub["stops"])))
        for s_he, s_en, sd_he, sd_en, _pref in hub["stops"]:
            if cur >= cutoff_dt:
                break
            dur = max(15, int((min(cutoff_dt, cur + timedelta(minutes=per_stop)) - cur).total_seconds() // 60))
            cur = _add_step(steps, cur, dur, "city", s_he, s_en, sd_he, sd_en)
        back = _add_step(steps, cutoff_dt, half_tr, "transit", "חזרה לשדה (זמן גג!)", "Return Cutoff", "יציאה מחייבת חזרה לשדה", "Mandatory return to airport")
        _add_step(steps, back, sec, "security", "בידוק ביטחוני ושער", "Security & Gate Buffer", "מרווח ביטחון של שעתיים לפני המראה", "2h pre-departure safety buffer")
    else:
        lounge_dur = max(30, layover_min - 45)
        cur = _add_step(steps, base_dt, lounge_dur, "lounge", "מנוחה בטרקלין ואזורי שקט", "Airside Lounge & Rest", "הישארו בצד האווירי — אל תצאו מהבידוק", "Stay airside — do not exit security")
        _add_step(steps, cur, max(15, layover_min - lounge_dur), "gate", "מעבר לשער העלייה", "Walk to Boarding Gate", hub["xfer_he"], hub["xfer_en"])
    return steps, _hhmm(cutoff_dt)


def _fallback_hub(code: str) -> Dict[str, Any]:
    up = (code.strip().upper() or "XXX")[:5]
    return {
        "code": up, "name_he": f"שדה תעופה {up}", "name_en": f"Airport {up}", "city_he": up, "city_en": up,
        "imm": 45, "transit_rt": 70, "sec": 120, "xfer_min": 15,
        "xfer_he": "בדקו שילוט מעבר טרמינלים בשדה", "xfer_en": "Follow live terminal transfer signage",
        "lug_he": "בדקו שמירת חפצים באולם ההגעות", "lug_en": "Check Arrivals hall left-luggage desk",
        "good_he": "בשמים ומוצרי פארם מקומיים", "good_en": "Fragrance & local specialties",
        "skip_he": "אלקטרוניקה בסיסית ומזון בשער", "skip_en": "Basic electronics & gate snacks",
        "stops": [("סיור קצר במרכז העיר", "Short City Center Walk", "בדיקת תחבורה מקומית ביציאה", "Confirm local transit at exit", 60)],
        "lounges": [{"id": f"{up.lower()}-default", "name": f"{up} Contract / Priority Pass Lounge", "terminal": "Main",
                     "cards": ["priority_pass", "dragonpass", "amex_platinum"], "fee_usd": 45.0,
                     "shower": False, "pods": False, "kosher": False, "k_he": "", "k_en": "", "hrs": "06:00-22:00", "walk": 7}],
    }


def optimize_layover_and_lounges(payload: LayoverOptimizeRequest | Dict[str, Any]) -> LayoverOptimizeResponse:
    """Evaluate card lounge entitlements and GO/STAY layover safety deterministically."""
    req = payload if isinstance(payload, LayoverOptimizeRequest) else LayoverOptimizeRequest(**payload)
    resolved = resolve_airport_code(req.airport_code)
    fallback_used = resolved is None
    hub = AIRPORT_HUBS[resolved] if resolved else _fallback_hub(req.airport_code)
    user_cards, layover_min = set(req.card_programs), int(round(req.layover_hours * 60))
    net_city_min = layover_min - int(hub["imm"]) - int(hub["transit_rt"]) - int(hub["sec"])
    verdict = "safe_city_excursion" if (req.layover_hours >= MIN_SAFE_LAYOVER_HOURS and net_city_min >= MIN_NET_CITY_MINUTES) else "stay_in_airport"

    lounges: List[LoungeMatch] = []
    for raw_l in hub["lounges"]:
        matched = [c for c in raw_l["cards"] if c in user_cards]
        eligible = bool(matched)
        shown = matched or raw_l["cards"][:3]
        n_he = ", ".join(CARD_PROGRAM_LABELS.get(c, (c, c))[0] for c in shown)
        n_en = ", ".join(CARD_PROGRAM_LABELS.get(c, (c, c))[1] for c in shown)
        lounges.append(LoungeMatch(
            id=raw_l["id"], name=raw_l["name"], terminal=raw_l["terminal"], eligible=eligible,
            matched_cards=matched, accepted_cards=list(raw_l["cards"]),
            entry_rule_he=f"כניסה זכאית דרך: {n_he}" if eligible else f"כרטיסים מתקבלים: {n_he}",
            entry_rule_en=f"Eligible via: {n_en}" if eligible else f"Accepted cards: {n_en}",
            guest_fee=convert_guest_fee(raw_l["fee_usd"], req.currency),
            has_showers=raw_l["shower"], has_sleep_pods=raw_l["pods"], kosher_friendly=raw_l["kosher"],
            kosher_note_he=raw_l["k_he"], kosher_note_en=raw_l["k_en"],
            opening_hours=raw_l["hrs"], walk_minutes_from_gate=raw_l["walk"],
        ))
    lounges.sort(key=lambda x: (not x.eligible, x.guest_fee.usd))

    steps, cutoff_hhmm = _build_steps(datetime.strptime(req.arrival_time_hhmm, "%H:%M"), layover_min, hub, verdict)
    transfer = TerminalTransferInfo(
        from_terminal=req.from_terminal or hub["lounges"][0]["terminal"],
        to_terminal=req.to_terminal or hub["lounges"][-1]["terminal"],
        estimated_minutes=int(hub["xfer_min"]), mode_he=hub["xfer_he"], mode_en=hub["xfer_en"],
        tip_he=f"מומלץ לצאת לשער כ-{int(hub['xfer_min']) + 10} דק׳ לפני תחילת העלייה למטוס.",
        tip_en=f"Leave for your gate ~{int(hub['xfer_min']) + 10} min before boarding starts.",
    )
    duty_tips = [
        DutyFreeTip(category_he="כדאי בדיוטי פרי", category_en="Worthwhile Picks", verdict="worthwhile", note_he=hub["good_he"], note_en=hub["good_en"]),
        DutyFreeTip(category_he="מומלץ לדלג / יקר", category_en="Overpriced / Skip", verdict="overpriced", note_he=hub["skip_he"], note_en=hub["skip_en"]),
    ]
    return LayoverOptimizeResponse(
        airport_code=hub["code"], airport_name_he=hub["name_he"], airport_name_en=hub["name_en"],
        city_he=hub["city_he"], city_en=hub["city_en"], layover_hours=req.layover_hours, layover_minutes=layover_min,
        verdict=verdict,
        verdict_label_he="GO — בטוח לצאת לעיר" if verdict == "safe_city_excursion" else "STAY — מומלץ להישאר בשדה",
        verdict_label_en="GO — Safe City Excursion" if verdict == "safe_city_excursion" else "STAY — Stay in Airport",
        net_city_minutes=max(0, net_city_min), net_city_hours=round(max(0, net_city_min) / 60.0, 1),
        immigration_buffer_minutes=int(hub["imm"]), transit_roundtrip_minutes=int(hub["transit_rt"]),
        security_reentry_buffer_minutes=int(hub["sec"]),
        luggage_storage_he=hub["lug_he"], luggage_storage_en=hub["lug_en"],
        return_cutoff_hhmm=cutoff_hhmm, date_formatted=format_date_ddmmyyyy(req.travel_date),
        lounges=lounges, eligible_lounges_count=sum(1 for l in lounges if l.eligible),
        micro_itinerary=steps, terminal_transfer=transfer, duty_free_tips=duty_tips,
        disclaimer_he=_DISC_HE, disclaimer_en=_DISC_EN, privacy_notice_he=_PRIV_HE, privacy_notice_en=_PRIV_EN,
        fallback_used=fallback_used, source_mode="fallback_default" if fallback_used else "versioned_ruleset",
        ruleset_version=RULESET_VERSION, last_verified_date=LAST_VERIFIED_DATE, fx_rates=dict(DEFAULT_FX_RATES),
    )


def get_layover_summary_for_orchestrator(
    airport_code: str, layover_hours: float = 3.0, card_programs: Optional[List[str]] = None, currency: str = "ILS",
) -> Dict[str, Any]:
    """Compact Agent #38 summary used by orchestrator SSE telemetry."""
    return optimize_layover_and_lounges(LayoverOptimizeRequest(
        airport_code=airport_code, layover_hours=layover_hours,
        card_programs=card_programs or ["amex_platinum", "priority_pass"], currency=currency,
    )).model_dump()


def format_lounge_telegram_message(resp: LayoverOptimizeResponse) -> str:
    """Render Hebrew RTL HTML card for Telegram /lounge <IATA> command."""
    badge = "🟢 GO — בטוח לצאת לעיר" if resp.verdict == "safe_city_excursion" else "🟠 STAY — מומלץ להישאר בשדה"
    lines = [
        f"🛋️ <b>טרקלינים וקונקשן — {html.escape(resp.airport_name_he)} ({html.escape(resp.airport_code)})</b>",
        f"📅 {resp.date_formatted} | ⏱️ המתנה: <b>{resp.layover_hours:.1f} שעות</b> | {badge}",
    ]
    if resp.verdict == "safe_city_excursion":
        lines.append(f"🌆 זמן נטו בעיר: <b>{resp.net_city_hours:.1f} שעות</b> (חזרה עד <code>{resp.return_cutoff_hhmm}</code>)")
    lines.append("\n<b>טרקלינים מומלצים לפי טרמינל:</b>")
    for l in resp.lounges[:4]:
        flags = ("🚿" if l.has_showers else "") + ("🛏️" if l.has_sleep_pods else "") + ("✡️" if l.kosher_friendly else "")
        mark = "✅" if l.eligible else "💳"
        lines.append(f"{mark} <b>{html.escape(l.name)}</b> ({html.escape(l.terminal)}) {flags}\n   {html.escape(l.entry_rule_he)} | אורח: {l.guest_fee.display_formatted} (${l.guest_fee.usd:.0f} / €{l.guest_fee.eur:.0f})")
    lines.append(f"\n🚶 <b>מעבר טרמינלים:</b> ~{resp.terminal_transfer.estimated_minutes} דק׳ — {html.escape(resp.terminal_transfer.mode_he)}")
    lines.append(f"<i>🔒 {html.escape(resp.privacy_notice_he)}</i>")
    return "\n".join(lines)
