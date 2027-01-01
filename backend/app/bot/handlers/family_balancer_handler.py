"""Telegram /family <city> [ages] handler for Agent #56."""

from __future__ import annotations

import html
import re
from typing import Any

from app.api.family_balancer_schemas import AgeGroup, FamilyBalanceRequest
from app.tools.family_accessibility_tools import balance_family_accessibility

_AGE_TOKEN_MAP: dict[str, AgeGroup] = {
    "toddler": "toddler_0_3", "baby": "toddler_0_3", "פעוט": "toddler_0_3", "תינוק": "toddler_0_3",
    "kid": "kid_4_11", "child": "kid_4_11", "kids": "kid_4_11", "ילד": "kid_4_11", "ילדים": "kid_4_11",
    "teen": "teen_12_17", "נער": "teen_12_17",
    "adult": "adult", "מבוגר": "adult", "מבוגרים": "adult",
    "senior": "senior_65_plus", "elder": "senior_65_plus", "grandparent": "senior_65_plus",
    "סבא": "senior_65_plus", "סבתא": "senior_65_plus",
}
_STEP_FREE_TOKENS = {"stroller", "wheelchair", "stepfree", "step-free", "עגלה", "נגיש"}
_FRICTION_ICON = {"EASY": "🟢", "MODERATE": "🟡", "HIGH_FRICTION": "🔴"}
_DEFAULT_CITY_ACTIVITIES: dict[str, list[str]] = {
    "athens": ["Acropolis Hill", "Acropolis Museum", "Plaka Market"],
    "אתונה": ["Acropolis Hill", "Acropolis Museum", "Plaka Market"],
    "paris": ["Montmartre Hill", "Louvre Museum", "Seine River Cruise"],
    "פריז": ["Montmartre Hill", "Louvre Museum", "Seine River Cruise"],
    "rome": ["Colosseum Ruins", "Vatican Museum", "Villa Borghese Park"],
    "רומא": ["Colosseum Ruins", "Vatican Museum", "Villa Borghese Park"],
}


def parse_family_args(args_text: str) -> tuple[str, list[AgeGroup], bool] | None:
    """Parse '/family <city> [ages...] [stroller]' safely."""
    raw = (args_text or "").strip()
    if not raw:
        return None
    ages: list[AgeGroup] = []
    step_free = False
    city_parts: list[str] = []
    for tok in re.split(r"[\s,]+", raw):
        low = tok.lower().strip()
        if not low:
            continue
        if low in _STEP_FREE_TOKENS:
            step_free = True
        elif low in _AGE_TOKEN_MAP:
            grp = _AGE_TOKEN_MAP[low]
            if grp not in ages:
                ages.append(grp)
        else:
            city_parts.append(tok)
    city = " ".join(city_parts).strip()
    if len(city) < 2:
        return None
    if not ages:
        ages, step_free = ["toddler_0_3", "adult", "senior_65_plus"], True
    return city[:80], ages, step_free


def format_family_card_he(city: str, ages: list[AgeGroup], step_free: bool) -> tuple[str, dict[str, Any]]:
    """Build RTL Hebrew Telegram summary card for /family command."""
    activities = _DEFAULT_CITY_ACTIVITIES.get(
        city.lower(), [f"{city} Museum", f"{city} Old Town Hill", f"{city} Central Park"]
    )
    resp = balance_family_accessibility(
        FamilyBalanceRequest(
            city=city, age_groups=ages,
            needs_stroller_or_step_free=step_free, planned_activities=activities,
        )
    )
    flag_lines = [
        f"{_FRICTION_ICON.get(f.friction_level, '🟡')} <b>{html.escape(f.activity)}</b> — {html.escape(f.note_he)}"
        + (f"\n  ↳ {html.escape(f.step_free_alternative_he)}" if f.step_free_alternative_he else "")
        for f in resp.activity_flags
    ]
    checklist = "\n".join(f"• {html.escape(c)}" for c in resp.family_checklist_he[:4])
    card = (
        f"👨‍👩‍👧‍👦 <b>איזון משפחה ונגישות — {html.escape(resp.city)}</b>\n"
        f"🚶 תקרת הליכה יומית: <code>{resp.recommended_max_walk_km:.1f} km</code> | "
        f"😴 מנוחה: <code>{resp.mandatory_rest_window}</code> | "
        f"⚡ ציון קצב: <b>{resp.pacing_score}/100</b>\n\n"
        + "\n".join(flag_lines)
        + f"\n\n<b>רשימת היערכות:</b>\n{checklist}\n\n"
        + f"<i>{html.escape(resp.disclaimer_he)}</i>"
    )
    return card, resp.model_dump()


async def handle_family_command(client: Any, chat_id: str | int, args_text: str = "") -> dict[str, Any]:
    """Handle Telegram /family <city> [ages] [stroller] command."""
    cid = str(chat_id).strip()
    parsed = parse_family_args(args_text)
    if parsed is None:
        await client.send_message(
            cid,
            "👨‍👩‍👧‍👦 שימוש: <code>/family Athens toddler senior stroller</code>\n"
            "או בעברית: <code>/family אתונה פעוט סבא עגלה</code>",
        )
        return {"status": "usage", "action": "family", "chat_id": cid}
    city, ages, step_free = parsed
    card_html, payload = format_family_card_he(city, ages, step_free)
    await client.send_message(cid, card_html)
    return {
        "status": "ok", "action": "family", "chat_id": cid, "city": payload["city"],
        "recommended_max_walk_km": payload["recommended_max_walk_km"], "pacing_score": payload["pacing_score"],
    }
