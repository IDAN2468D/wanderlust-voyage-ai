"""Agent #34 — Proactive Visa, Passport 6-Month Rule & Entry Compliance tools.

Zero-billing deterministic evaluator with dual-passport optimization,
multi-currency fee conversion (USD/EUR/ILS), and privacy-by-design schemas.
"""
import calendar
import html
from datetime import date, timedelta
from typing import Any, Dict, Optional, Tuple, Union

from app.api.visa_schemas import (
    ComplianceSeverity, CurrencyCode, DestinationComplianceItem, FeeBreakdown,
    VisaCheckRequest, VisaComplianceResponse, VisaStatus, normalize_passport_code,
)
from app.tools.visa_rules_data import (
    CITY_COUNTRY_ALIASES, COUNTRY_RULES, LAST_VERIFIED_DATE, PassportRule, RULESET_VERSION,
)

DEFAULT_FX_RATES: Dict[str, float] = {"USD": 1.0, "EUR": 0.92, "ILS": 3.70}
_CURRENCY_SYMBOLS: Dict[str, str] = {"USD": "$", "EUR": "€", "ILS": "₪"}
_STATUS_RANK = {"visa_free": 0, "eta_required": 1, "evisa_required": 2, "visa_required": 3, "passport_invalid": 4}
_SEV_RANK = {"ok": 0, "info": 1, "warning": 2, "critical": 3}

DISCLAIMER_EN = "Informational guidance only — always verify final entry rules on the official government or embassy portal before departure."
DISCLAIMER_HE = "המידע להמחשה בלבד ואינו מהווה ייעוץ משפטי — יש לאמת תמיד מול האתר הממשלתי הרשמי או השגרירות לפני הטיסה."
PRIVACY_EN = "Privacy-first: Wanderlust never collects or stores passport numbers or document scans."
PRIVACY_HE = "פרטיות תחילה: המערכת אינה מבקשת ואינה שומרת מספרי דרכון או צילומי דרכון."


def _get_fx_rates() -> Dict[str, float]:
    try:
        from app.tools.budget_tools import EXCHANGE_RATES
        return {k: float(EXCHANGE_RATES.get(k, v)) for k, v in DEFAULT_FX_RATES.items()}
    except Exception:
        return dict(DEFAULT_FX_RATES)


def add_months(base: date, months: int) -> date:
    """Add calendar months safely, clamping day to the target month's length."""
    if months == 0:
        return base
    total = (base.month - 1) + months
    year, month = base.year + total // 12, (total % 12) + 1
    return date(year, month, min(base.day, calendar.monthrange(year, month)[1]))


def format_date_il(value: Optional[date]) -> Optional[str]:
    return value.strftime("%d/%m/%Y") if value else None


def resolve_destination_country(raw_destination: str) -> Optional[str]:
    """Normalize English/Hebrew city or country text into an ISO-2 country code."""
    cleaned = (raw_destination or "").strip()
    if not cleaned:
        return None
    if cleaned.upper() in COUNTRY_RULES:
        return cleaned.upper()
    lower = cleaned.lower().replace("״", '"')
    if lower in CITY_COUNTRY_ALIASES:
        return CITY_COUNTRY_ALIASES[lower]
    for part in (p.strip() for p in lower.replace("(", ",").replace(")", ",").split(",") if p.strip()):
        if part in CITY_COUNTRY_ALIASES:
            return CITY_COUNTRY_ALIASES[part]
    return next((code for alias, code in CITY_COUNTRY_ALIASES.items() if len(alias) >= 3 and alias in lower), None)


def convert_fee_usd(fee_usd: float, currency: CurrencyCode = "ILS", fx_rates: Optional[Dict[str, float]] = None) -> FeeBreakdown:
    """Convert a government fee in USD to USD/EUR/ILS with formatted display string."""
    rates = fx_rates or _get_fx_rates()
    usd = round(max(0.0, float(fee_usd)), 2)
    eur, ils = round(usd * rates["EUR"], 2), round(usd * rates["ILS"], 2)
    amt = {"USD": usd, "EUR": eur, "ILS": ils}[currency]
    sym = _CURRENCY_SYMBOLS[currency]
    disp = "חינם / Free" if amt == 0 else (f"{sym}{int(round(amt))}" if currency == "ILS" else f"{sym}{amt:,.2f}".rstrip("0").rstrip("."))
    return FeeBreakdown(usd=usd, eur=eur, ils=ils, display_currency=currency, display_amount=amt, display_formatted=disp)


def _lookup_rule(country_code: str, passport: str) -> Tuple[PassportRule, bool]:
    if country_code in COUNTRY_RULES:
        ovr = COUNTRY_RULES[country_code][8]
        return ovr.get(passport, ovr.get("IL", ("visa_required", "Verify at Embassy", "בדיקה בשגרירות", 60.0, 21))), False
    return ("visa_required", "Embassy Verification Required", "נדרשת בדיקה מול השגרירות", 60.0, 21), True


def _check_expiry(expiry: Optional[date], months: int, anchor: str, dep: Optional[date], ret: Optional[date]) -> Tuple[Optional[bool], Optional[str]]:
    anchor_dt = ret if (anchor == "return_date" and ret) else (dep or ret or (date.today() + timedelta(days=30)))
    req_dt = add_months(anchor_dt, months)
    return (expiry >= req_dt if expiry else None), format_date_il(req_dt)


def _status_and_severity(best_ok: Optional[bool], cat: str, lead_warn: bool) -> Tuple[VisaStatus, ComplianceSeverity]:
    if best_ok is False:
        return "passport_invalid", "critical"
    if cat == "visa_required":
        return "visa_required", "critical"
    if cat == "evisa_required" or lead_warn:
        return cat, "warning"  # type: ignore[return-value]
    return (cat, "info") if cat == "eta_required" else ("visa_free", "ok")  # type: ignore[return-value]


def _evaluate_leg(raw_dest: str, req: VisaCheckRequest, fx_rates: Dict[str, float]) -> DestinationComplianceItem:
    code = resolve_destination_country(raw_dest)
    country_key = code or "UNKNOWN"
    if code:
        en_name, he_name, val_months, val_anchor, is_sch, max_stay, url, arr_card, _ = COUNTRY_RULES[code]
    else:
        en_name, he_name, val_months, val_anchor, is_sch, max_stay, url, arr_card = (
            raw_dest, raw_dest, 6, "return_date", False, 30, "https://www.gov.il/he/departments/topics/traveling_abroad", None
        )
    exp_map = req.passport_expiries or {}
    cands = []
    for nat in req.nationalities:
        rule, rule_fb = _lookup_rule(country_key, nat)
        p_exp = exp_map.get(nat, req.passport_expiry_date)
        p_ok, req_min = _check_expiry(p_exp, val_months, val_anchor, req.departure_date, req.return_date)
        cands.append(((1 if p_ok is False else 0, _STATUS_RANK.get(rule[0], 3), rule[3], rule[4]), nat, rule, rule_fb or (code is None), p_exp, p_ok, req_min))
    cands.sort(key=lambda c: c[0])
    _, best_nat, best_rule, fb_flag, best_exp, best_ok, req_min_str = cands[0]
    alt_en = alt_he = None
    if len(cands) > 1 and (cands[-1][2][0] != best_rule[0] or cands[-1][2][3] > best_rule[3]):
        alt_en = f"Use {best_nat} passport instead of {cands[-1][1]} ({best_rule[1]} vs {cands[-1][2][1]})."
        alt_he = f"מומלץ לטוס עם דרכון {best_nat} במקום {cands[-1][1]} ({best_rule[2]} לעומת {cands[-1][2][2]})."
    cat, prog_en, prog_he, fee_usd, lead_days = best_rule
    fee = convert_fee_usd(fee_usd, req.currency, fx_rates)
    lead_warn = bool(req.departure_date and lead_days > 0 and (req.departure_date - date.today()).days < lead_days)
    status, sev = _status_and_severity(best_ok, cat, lead_warn)
    lead_en = f"Apply at least {lead_days} days before departure." if lead_days else "No advance visa filing required."
    lead_he = f"מומלץ להגיש לפחות {lead_days} ימים לפני הטיסה." if lead_days else "אין צורך בהגשת בקשת ויזה מראש."
    card_note = f" + {arr_card}" if arr_card else ""
    if best_ok is False:
        sum_en = f"CRITICAL: Passport expires {format_date_il(best_exp)}, before required {req_min_str} ({val_months}-month rule)."
        sum_he = f"קריטי: תוקף הדרכון ({format_date_il(best_exp)}) קצר מהנדרש ({req_min_str}, כלל {val_months} חודשים)."
    else:
        sum_en = f"{prog_en}{card_note} for {best_nat} passport. Min validity: {val_months} months ({req_min_str})."
        sum_he = f"{prog_he}{card_note} לדרכון {best_nat}. תוקף נדרש: {val_months} חודשים ({req_min_str})."
    return DestinationComplianceItem(
        input_destination=raw_dest, country_code=country_key, country_name_en=en_name, country_name_he=he_name,
        selected_passport=best_nat, alternate_passport_note_en=alt_en, alternate_passport_note_he=alt_he,
        status=status, visa_category=cat, severity=sev, program_name=prog_en, program_name_he=prog_he,
        max_stay_days=max_stay, passport_validity_months=val_months, validity_anchor=val_anchor,  # type: ignore[arg-type]
        passport_valid=best_ok, provided_expiry_date=format_date_il(best_exp), required_min_expiry_date=req_min_str,
        lead_time_days=lead_days, lead_time_warning=lead_warn, lead_time_note_en=lead_en, lead_time_note_he=lead_he,
        fee=fee, official_url=url, is_schengen=is_sch, digital_arrival_card=arr_card, summary_en=sum_en, summary_he=sum_he,
        last_verified_date=LAST_VERIFIED_DATE, source_mode="fallback_default" if fb_flag else "versioned_ruleset",
    )


def evaluate_visa_compliance(payload: Union[VisaCheckRequest, Dict[str, Any]]) -> VisaComplianceResponse:
    """Evaluate visa & passport validity compliance for all legs of an itinerary."""
    req = payload if isinstance(payload, VisaCheckRequest) else VisaCheckRequest.model_validate(payload)
    fx = _get_fx_rates()
    items = [_evaluate_leg(dest, req, fx) for dest in req.destinations]
    worst_status = max(items, key=lambda i: _STATUS_RANK[i.status]).status
    worst_sev = max(items, key=lambda i: _SEV_RANK[i.severity]).severity
    chosen = ", ".join(sorted({i.selected_passport for i in items}))
    dual = any(i.alternate_passport_note_he for i in items)
    return VisaComplianceResponse(
        overall_status=worst_status, overall_severity=worst_sev, nationalities=req.nationalities,
        currency=req.currency, departure_date=format_date_il(req.departure_date), return_date=format_date_il(req.return_date),
        has_critical_issue=(worst_sev == "critical" or worst_status == "passport_invalid"),
        recommended_passport_summary_en=f"Recommended passport(s): {chosen}." + (" Dual-citizenship optimization applied." if dual else ""),
        recommended_passport_summary_he=f"דרכון מומלץ למסלול: {chosen}." + (" הופעלה אופטימיזציית דרכון כפול." if dual else ""),
        items=items, fx_rates=fx, last_verified_date=LAST_VERIFIED_DATE, ruleset_version=RULESET_VERSION,
        fallback_used=any(i.source_mode == "fallback_default" for i in items),
        disclaimer_en=DISCLAIMER_EN, disclaimer_he=DISCLAIMER_HE, privacy_notice_en=PRIVACY_EN, privacy_notice_he=PRIVACY_HE,
    )


def check_visa_compliance_summary(
    destination: str, nationality: str = "IL", passport_expiry_date: Optional[str] = None,
    return_date: Optional[str] = None, departure_date: Optional[str] = None, currency: str = "ILS",
) -> Dict[str, Any]:
    """Convenience dict wrapper for MCP tool, orchestrator Stage, and Telegram /visa."""
    nats = [normalize_passport_code(n) for n in (nationality or "IL").split(",") if n.strip()]
    data: Dict[str, Any] = {"nationalities": nats or ["IL"], "destinations": [d.strip() for d in destination.split(",") if d.strip()], "currency": currency}
    for k, v in (("passport_expiry_date", passport_expiry_date), ("departure_date", departure_date), ("return_date", return_date)):
        if v:
            data[k] = v
    return evaluate_visa_compliance(data).model_dump()


def format_visa_telegram_message(result: VisaComplianceResponse) -> str:
    """Format a concise RTL HTML Telegram reply for the /visa command."""
    badge = {"ok": "✅", "info": "ℹ️", "warning": "⚠️", "critical": "🚨"}
    lines = ["🛂 <b>בדיקת ויזה ותוקף דרכון (Agent #34)</b>"]
    for item in result.items:
        lines.append(
            f"\n{badge[item.severity]} <b>{html.escape(item.country_name_he)}</b> ({item.country_code})\n"
            f"• סטטוס: {html.escape(item.program_name_he)} (דרכון {item.selected_passport})\n"
            f"• תוקף דרכון: {item.passport_validity_months} חודשים (עד {item.required_min_expiry_date})\n"
            f"• זמן היערכות: {item.lead_time_days} ימים | אגרה: {html.escape(item.fee.display_formatted)}\n"
            f'• פורטל רשמי: <a href="{html.escape(item.official_url)}">לאתר הממשלתי</a>'
        )
    lines.append(f"\n<i>עודכן: {result.last_verified_date} • {html.escape(result.disclaimer_he)}</i>")
    return "\n".join(lines)
