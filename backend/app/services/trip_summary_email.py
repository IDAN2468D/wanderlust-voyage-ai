"""
Liquid Glass 5.0 (Dark Luxe Spatial Bento) RTL Hebrew Trip Summary Email Renderer.
Converts full Markdown/Swarm itineraries into responsive, email-client-safe Bento cards
with strict HTML escaping, URL sanitization, BiDi isolation, DD/MM/YYYY dates, and ₪/$ totals.
"""
from datetime import datetime
import html
import re
from typing import List, Optional, Tuple

DEFAULT_FRONTEND_URL = "https://wanderlust-frontend-rvw9.onrender.com"
_ACCENT_RULES: Tuple[Tuple[Tuple[str, ...], str, str], ...] = (
    (("תקציב", "אושר", "כספ", "approved", "💰", "💵"), "#10b981", "rgba(16,185,129,0.08)"),
    (("טיס", "מלון", "לינה", "כבודה", "✈️", "🛫", "🏨"), "#38bdf8", "rgba(56,189,248,0.08)"),
    (("לוח זמנים", "לו\"ז", "יום ", "מסלול", "📅", "📍"), "#2dd4bf", "rgba(45,212,191,0.07)"),
    (("פעולות", "המשך", "טיפ", "המלצ", "שבת", "🚀", "⚠️", "🔔"), "#f59e0b", "rgba(245,158,11,0.08)"),
)
_HEADING_RE = re.compile(r"^\s*(?:#{1,6}\s+(.+?)|\*\*(.+?)\*\*:?)\s*$")
_SECTION_EMOJI_RE = re.compile(r"^\s*(?:💰|✈️|🛫|🏨|📅|🚀|🛡️|🔔|🍽️|🧭)\s+\S")


def _safe_url(url: str) -> str:
    raw = html.unescape(url or "").strip()
    if not raw.startswith(("http://", "https://")) or any(ord(c) > 127 or c.isspace() for c in raw):
        return ""
    return html.escape(raw, quote=True)


def _format_inline_md(text: str) -> str:
    """Escape HTML and safely render Markdown links, **bold**, *italic*, and `code`."""
    cleaned = re.sub(r"\[([^\[\]]+)\]\(\[([^\]]+)\]\([^)]*\)\)", r"[\1](\2)", text or "")
    escaped = html.escape(cleaned, quote=False)

    def _link_repl(m: re.Match) -> str:
        safe = _safe_url(m.group(2))
        style = "color:#2dd4bf;text-decoration:none;border-bottom:1px solid rgba(45,212,191,0.45);font-weight:700;"
        return f'<a href="{safe}" target="_blank" style="{style}">{m.group(1)}</a>' if safe else m.group(1)

    escaped = re.sub(r"\[([^\[\]]+)\]\((https?://[^\s)]+)\)", _link_repl, escaped)
    escaped = re.sub(r"\*\*(.+?)\*\*", r'<strong style="color:#f8fafc;font-weight:700;">\1</strong>', escaped)
    escaped = re.sub(r"(?<!\*)\*([^*\n]+?)\*(?!\*)", r'<em style="color:#cbd5e1;">\1</em>', escaped)
    code_style = (
        "background:rgba(56,189,248,0.14);color:#7dd3fc;padding:1px 6px;"
        "border-radius:6px;font-family:monospace;font-size:12px;"
    )
    escaped = re.sub(r"`([^`\n]+)`", lambda m: f'<code dir="ltr" style="{code_style}">{m.group(1)}</code>', escaped)
    return escaped


def _pick_accent(title: str) -> Tuple[str, str]:
    low = (title or "").lower()
    for keys, color, bg in _ACCENT_RULES:
        if any(k in low for k in keys):
            return color, bg
    return "#818cf8", "rgba(129,140,248,0.07)"


def _parse_sections(markdown_text: str) -> Tuple[List[str], List[Tuple[str, List[str]]]]:
    intro: List[str] = []
    sections: List[Tuple[str, List[str]]] = []
    cur_title: Optional[str] = None
    cur_lines: List[str] = []

    def _flush() -> None:
        nonlocal cur_title, cur_lines
        if cur_title is not None or cur_lines:
            sections.append((cur_title or "עיקרי המסלול", cur_lines))
        cur_title, cur_lines = None, []

    for raw in (markdown_text or "").splitlines():
        line = raw.strip()
        if not line or re.match(r"^(?:-{3,}|\*{3,}|_{3,})$", line):
            continue
        hm = _HEADING_RE.match(line)
        is_bullet = line.startswith(("-", "•", "* "))
        is_emoji_head = bool(_SECTION_EMOJI_RE.match(line)) and not is_bullet and len(line) <= 90
        if hm or is_emoji_head:
            _flush()
            cur_title = (hm.group(1) or hm.group(2) if hm else line).replace("**", "").strip()
        elif cur_title is None:
            intro.append(line)
        else:
            cur_lines.append(line)
    _flush()
    return intro, sections


def _render_section_card(title: str, lines: List[str]) -> str:
    accent, bg = _pick_accent(title)
    rows: List[str] = []
    for line in lines:
        if line.startswith(("- ", "• ", "* ")):
            item = _format_inline_md(line[2:].strip())
            rows.append(
                f'<tr><td style="width:16px;vertical-align:top;padding:4px 0 4px 6px;color:{accent};font-size:13px;">'
                f'▪</td><td style="vertical-align:top;padding:4px 0;font-size:13px;line-height:1.65;color:#e2e8f0;">'
                f'{item}</td></tr>'
            )
        else:
            rows.append(
                f'<tr><td colspan="2" style="padding:5px 0;font-size:13px;line-height:1.7;color:#cbd5e1;">'
                f'{_format_inline_md(line)}</td></tr>'
            )
    body = f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">{"".join(rows)}</table>'
    return (
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" '
        f'style="background:{bg};border:1px solid rgba(255,255,255,0.09);border-right:4px solid {accent};'
        f'border-radius:16px;margin-bottom:14px;">'
        f'<tr><td style="padding:16px 18px;text-align:right;" dir="rtl">'
        f'<div style="font-size:14.5px;font-weight:800;color:#ffffff;margin-bottom:8px;line-height:1.4;">'
        f'{_format_inline_md(title)}</div>{body}</td></tr></table>'
    )


def _kpi_cell(label: str, value: str, color: str, sub: str = "", align: str = "center") -> str:
    sub_html = f'<div dir="ltr" style="font-size:11px;color:#94a3b8;margin-top:2px;">{sub}</div>' if sub else ""
    return (
        f'<td width="33%" valign="top" style="padding:12px 10px;text-align:{align};">'
        f'<div style="font-size:10.5px;color:#94a3b8;margin-bottom:4px;font-weight:600;">{label}</div>'
        f'<div style="font-size:15.5px;font-weight:800;color:{color};line-height:1.3;">{value}</div>'
        f'{sub_html}</td>'
    )


def render_trip_summary_email_html(
    destination: str,
    markdown_plan: str,
    duration_days: Optional[int] = None,
    total_estimated_usd: Optional[float] = None,
    usd_to_ils: float = 3.30,
    frontend_url: str = DEFAULT_FRONTEND_URL,
    recipient_name: str = "מטייל יקר",
    prompt: Optional[str] = None,
    dispatch_date_il: Optional[str] = None,
) -> str:
    """Render a full Liquid Glass 5.0 Dark Luxe RTL Hebrew trip planning summary email."""
    from app.services.email_templates import _base_email_wrapper

    safe_dest = html.escape((destination or "היעד שנבחר").strip())
    safe_name = html.escape((recipient_name or "מטייל יקר").strip())
    safe_url = _safe_url(frontend_url) or DEFAULT_FRONTEND_URL
    date_str = html.escape(dispatch_date_il or datetime.now().strftime("%d/%m/%Y"))

    intro_lines, sections = _parse_sections(markdown_plan)
    intro_html = "".join(
        f'<p style="margin:0 0 8px;font-size:13.5px;line-height:1.7;color:#cbd5e1;">{_format_inline_md(ln)}</p>'
        for ln in intro_lines
    )
    cards_html = "".join(_render_section_card(t, ls) for t, ls in sections)
    if not cards_html and not intro_html:
        cards_html = _render_section_card(
            "עיקרי התוכנית", [f"תוכנית נסיעה מותאמת אישית ל{safe_dest} זמינה לצפייה מלאה באפליקציה."]
        )

    dur_label = f"{int(duration_days)} ימים" if duration_days else "מותאם אישית"
    if total_estimated_usd is not None and total_estimated_usd > 0:
        ils_val = round(float(total_estimated_usd) * float(usd_to_ils or 3.30))
        cost_val, cost_sub = f'<span dir="ltr">${float(total_estimated_usd):,.0f}</span>', f"~₪{ils_val:,}"
    else:
        cost_val, cost_sub = "לפי בחירה", ""

    prompt_html = ""
    if prompt and prompt.strip():
        prompt_html = (
            '<div style="background:rgba(15,23,42,0.7);border:1px solid rgba(255,255,255,0.08);'
            'border-radius:12px;padding:10px 14px;margin-bottom:18px;font-size:12px;color:#94a3b8;">'
            f'<strong style="color:#38bdf8;">הבקשה שלך:</strong> {html.escape(prompt.strip())}</div>'
        )
    intro_box = (
        '<div style="background:rgba(255,255,255,0.025);border:1px solid rgba(255,255,255,0.07);'
        f'border-radius:14px;padding:14px 16px;margin-bottom:16px;">{intro_html}</div>'
        if intro_html else ""
    )
    pill_css = (
        "display:inline-block;background:rgba(45,212,191,0.14);color:#2dd4bf;"
        "border:1px solid rgba(45,212,191,0.32);padding:4px 12px;border-radius:999px;"
        "font-size:11px;font-weight:800;margin-bottom:10px;"
    )
    kpi_css = (
        "background:rgba(255,255,255,0.04);border:1px solid rgba(255,255,255,0.10);"
        "border-radius:18px;margin-bottom:20px;"
    )
    tip_css = (
        "background:rgba(15,23,42,0.75);border:1px dashed rgba(56,189,248,0.35);"
        "border-radius:14px;padding:12px 16px;margin:18px 0 22px;"
        "font-size:12px;color:#cbd5e1;line-height:1.7;"
    )
    cta_css = (
        "display:inline-block;background:linear-gradient(135deg,#2dd4bf 0%,#0ea5e9 100%);"
        "color:#031521;font-weight:800;font-size:14px;padding:14px 30px;border-radius:14px;"
        "text-decoration:none;box-shadow:0 12px 28px rgba(45,212,191,0.28);"
    )
    inner = (
        f'<div style="margin-bottom:18px;"><span style="{pill_css}">✦ סיכום תכנון חופשה • {date_str}</span>'
        f'<h1 style="margin:0 0 6px;font-size:24px;font-weight:800;color:#ffffff;line-height:1.3;">'
        f'תוכנית החופשה שלך ל{safe_dest} מוכנה! ✈️</h1>'
        f'<p style="margin:0;font-size:13.5px;color:#94a3b8;line-height:1.6;">'
        f'שלום {safe_name}, צוות 36 הסוכנים של Wanderlust Voyage AI ריכז עבורך את כל הפרטים המאומתים:</p></div>'
        f'{prompt_html}'
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="{kpi_css}"><tr>'
        f'{_kpi_cell("📍 יעד", safe_dest, "#ffffff", "", "right")}'
        f'{_kpi_cell("🗓️ משך הטיול", dur_label, "#38bdf8", "36 סוכני AI", "center")}'
        f'{_kpi_cell("💰 אומדן תקציב", cost_val, "#2dd4bf", cost_sub, "left")}</tr></table>'
        f'{intro_box}{cards_html}'
        f'<div style="{tip_css}"><strong style="color:#38bdf8;">💡 פקודות מהירות בטלגרם:</strong> '
        f'<code dir="ltr" style="color:#7dd3fc;">/sos {safe_dest}</code> לחירום • '
        f'<code dir="ltr" style="color:#7dd3fc;">/morning on {safe_dest}</code> לתדריך יומי • '
        f'<code dir="ltr" style="color:#7dd3fc;">/split</code> להוצאות קבוצתיות.</div>'
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">'
        f'<tr><td align="center"><a href="{safe_url}" target="_blank" style="{cta_css}">'
        f'פתיחת המסלול המלא באפליקציה ←</a></td></tr></table>'
    )
    return _base_email_wrapper(inner, preview_text=f"סיכום תכנון חופשה ל{destination} — Wanderlust Voyage AI")
