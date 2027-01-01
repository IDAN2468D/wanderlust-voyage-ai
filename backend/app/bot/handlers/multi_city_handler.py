"""Telegram /multicity command handler for Agent #47 (Open-Jaw & Rail-vs-Flight)."""

from datetime import datetime, timedelta
import html
import re
from typing import Any, Dict, List

from app.tools.multi_city_route_tools import optimize_multi_city_open_jaw_route

_STRATEGY_HE = {
    "open_jaw_rail": "Open-Jaw + רכבת מהירה ✅",
    "open_jaw_mixed": "Open-Jaw משולב (רכבת + טיסה)",
    "round_trip_hub": "הלוך-חזור מיעד מרכזי",
}


def parse_multicity_arg(arg: str) -> List[str]:
    """Split user city list by comma, arrow, or slash (e.g. 'רומא, פירנצה, ונציה')."""
    if not arg:
        return []
    parts = re.split(r"[,;|]|->|→", arg)
    return [p.strip() for p in parts if p.strip()][:5]


def format_multicity_reply_he(result: Dict[str, Any]) -> str:
    """Render an HTML-escaped Hebrew RTL Telegram summary for a multi-city plan."""
    ordered = " → ".join(html.escape(c) for c in result.get("ordered_cities", []))
    inbound = html.escape(str(result.get("open_jaw_inbound_iata", "")))
    outbound = html.escape(str(result.get("open_jaw_outbound_iata", "")))
    savings = float(result.get("savings_ils", 0.0))
    oj_total = float(result.get("open_jaw_total_ils", 0.0))
    rt_total = float(result.get("round_trip_plus_backtrack_ils", 0.0))
    strategy = _STRATEGY_HE.get(str(result.get("recommended_strategy", "")), "מסלול מותאם")

    lines = [
        "🚄 <b>אופטימיזציית מסלול רב-יעדי (Agent #47)</b>",
        f"• <b>סדר מומלץ:</b> <span dir=\"ltr\">{ordered}</span>",
        f"• <b>טיסת Open-Jaw:</b> <code>TLV→{inbound}</code> / <code>{outbound}→TLV</code>",
        f"• <b>אסטרטגיה:</b> {html.escape(strategy)}",
        f"• <b>עלות משוערת:</b> ₪{oj_total:,.0f} (לעומת הלוך-חזור ₪{rt_total:,.0f})",
        f"• <b>חיסכון משוער:</b> <b>₪{savings:,.0f}</b> | CO₂ נחסך: {result.get('total_co2_saved_kg', 0):.1f} ק״ג",
        "",
        "<b>מקטעים מומלצים (דלת-לדלת):</b>",
    ]
    for leg in result.get("legs", []):
        if not leg.get("recommended"):
            continue
        icon = "🚄" if leg.get("mode") == "high_speed_rail" else "✈️"
        frm = html.escape(str(leg.get("from_city", "")))
        to = html.escape(str(leg.get("to_city", "")))
        op = html.escape(str(leg.get("operator", "")))
        d2d = int(leg.get("door_to_door_minutes", 0))
        price = float(leg.get("total_price_ils", 0.0))
        lines.append(f"{icon} <b>{frm}→{to}</b> ({op}): {d2d} דק׳ | ₪{price:,.0f}")
    lines.append("\n<i>הערכה אינפורמטיבית בלבד — המחירים משתנים בזמן אמת (ללא שמירת PII).</i>")
    return "\n".join(lines)


async def handle_multicity_command(client: Any, chat_id: str, arg: str) -> Dict[str, Any]:
    """Handle Telegram `/multicity <city1, city2, ...>` command."""
    cities = parse_multicity_arg(arg)
    if len(cities) < 2:
        msg = (
            "🚄 <b>שימוש:</b> <code>/multicity רומא, פירנצה, ונציה</code>\n"
            "שלחו 2 עד 5 ערים מופרדות בפסיק להשוואת Open-Jaw ורכבת מהירה מול טיסה פנימית."
        )
        await client.send_message(chat_id, msg)
        return {"status": "invalid_arg", "action": "multicity", "chat_id": chat_id}

    default_start = (datetime.now() + timedelta(days=30)).strftime("%d/%m/%Y")
    resp = optimize_multi_city_open_jaw_route({
        "origin_iata": "TLV",
        "cities": cities,
        "start_date": default_start,
        "total_days": max(4, len(cities) * 3),
        "travelers": 2,
        "checked_bags": 1,
        "currency": "ILS",
        "prefer_rail": True,
    })
    dumped = resp.model_dump()
    await client.send_message(chat_id, format_multicity_reply_he(dumped))
    return {"status": "ok", "action": "multicity", "chat_id": chat_id, "result": dumped}
