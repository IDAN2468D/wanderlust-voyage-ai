"""
Sprint 13 (Phase 2) — Telegram-to-Swarm Bridge (`swarm_bridge.py`).
Classifies conversational multi-day planning intents, invokes the 32-agent
Travel Orchestrator (`run_trip_chat`), and formats RTL-safe Telegram HTML
replies with inline Email and Price-Alert action buttons.
"""
import asyncio
import html
import logging
import re
from typing import Any, Dict, Optional, Tuple

from app.agents.orchestrator import run_trip_chat
from app.bot.calendar_bridge import (
    build_swarm_calendar_buttons, send_swarm_session_ics, wants_calendar_delivery,
)

logger = logging.getLogger("telegram_swarm_bridge")

TELEGRAM_MAX_HTML_CHARS = 4096
SWARM_TIMEOUT_SECONDS = 45.0
STATUS_BUBBLE_HE = "🧠 <b>צוות הסוכנים עובד על הבקשה שלך...</b>"

_NON_SWARM_COMMANDS = frozenset({
    "/start", "/help", "/setemail", "/alerts", "/deals", "/search", "/watch", "/calendar",
})

_HE_PLANNING_RE = re.compile(
    r"(?:תכנן|תכנון|מסלול|טיול\s+ל|ימים|שבוע\s+[בל]|לו[״\"']?ז|"
    r"(?:^|[\s,.:;!?()\"'\-])יום(?:$|[\s,.:;!?()\"'\-]))",
    re.IGNORECASE,
)
_EN_PLANNING_RE = re.compile(
    r"\b(?:plan|itinerary|multi[- ]?day|day[- ]by[- ]day|trip\s+to|schedule)\b",
    re.IGNORECASE,
)

_LAST_SWARM_REPLIES: Dict[str, Dict[str, Any]] = {}


def is_swarm_planning_intent(text: str) -> bool:
    """Return True when text requires multi-agent Swarm planning vs fast catalog search."""
    cleaned = (text or "").strip()
    if not cleaned:
        return False

    first_token = cleaned.split()[0].split("@")[0].lower()
    if first_token == "/plan":
        return True
    if first_token.startswith("/") and first_token in _NON_SWARM_COMMANDS:
        return False

    return bool(_HE_PLANNING_RE.search(cleaned) or _EN_PLANNING_RE.search(cleaned))


def _strip_plan_command(prompt: str) -> str:
    cleaned = (prompt or "").strip()
    parts = cleaned.split(maxsplit=1)
    if parts and parts[0].split("@")[0].lower() == "/plan":
        return parts[1].strip() if len(parts) > 1 else ""
    return cleaned


def _extract_reply_text(result: Any) -> str:
    if isinstance(result, str):
        return result.strip()
    if isinstance(result, dict):
        raw = result.get("reply") or result.get("markdown_plan") or result.get("summary") or ""
        return str(raw).strip()
    content = getattr(result, "reply", None) or getattr(result, "content", None)
    return str(content if content is not None else result).strip()


def _sanitize_url(url: str) -> str:
    raw = html.unescape(url or "").strip()
    if not raw.startswith(("http://", "https://")):
        return ""
    if any(ord(ch) > 127 or ch.isspace() for ch in raw):
        return ""
    return html.escape(raw, quote=True)


def _markdown_to_telegram_html(text: str) -> str:
    """Escape HTML, convert Markdown links/headings/**bold**/*italic*/`code`, drop `---`."""
    cleaned = re.sub(r"(?m)^\s*(?:-{3,}|\*{3,})\s*$", "", text or "")
    # Unwrap corrupted double-nested Markdown links emitted by LLMs: [lbl]([u1](u2)) -> [lbl](u1)
    cleaned = re.sub(r"\[([^\[\]]+)\]\(\[([^\]]+)\]\([^)]*\)\)", r"[\1](\2)", cleaned)
    escaped = html.escape(cleaned, quote=False)

    def _link_repl(m: re.Match) -> str:
        safe_url = _sanitize_url(m.group(2))
        return f'<a href="{safe_url}">{m.group(1)}</a>' if safe_url else m.group(1)

    escaped = re.sub(r"\[([^\[\]]+)\]\((https?://[^\s)]+)\)", _link_repl, escaped)
    escaped = re.sub(r"(?m)^#{1,6}\s+(.+?)\s*$", lambda m: f"<b>{m.group(1).replace('**', '')}</b>", escaped)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escaped)
    escaped = re.sub(r"(?<!\*)\*([^*\n]+?)\*(?!\*)", r"<i>\1</i>", escaped)
    escaped = re.sub(r"`([^`\n]+)`", r"<code>\1</code>", escaped)
    return re.sub(r"\n{3,}", "\n\n", escaped).strip()


def format_swarm_reply_html(result: Any, session_id: str, prompt: str = "") -> Tuple[str, Dict[str, Any]]:
    """Escape HTML entities, convert Markdown to Telegram HTML, cap <= 4096 chars, attach buttons."""
    body_raw = _extract_reply_text(result) or "צוות הסוכנים השלים את הניתוח עבור הבקשה שלך."
    formatted_body = _markdown_to_telegram_html(body_raw)

    meta_line = ""
    if isinstance(result, dict) and isinstance(result.get("updated_plan"), dict):
        plan = result["updated_plan"]
        dest = html.escape(str(plan.get("destination") or ""), quote=False)
        est = plan.get("total_estimated")
        if dest and est is not None:
            meta_line = f"\n📍 <b>יעד:</b> {dest} | 💰 <b>עלות משוערת:</b> ${float(est):,.0f}\n"

    header = f"🧠 <b>תשובת צוות הסוכנים (Wanderlust Swarm)</b>{meta_line}\n"
    full_html = f"{header}{formatted_body}"

    if len(full_html) > TELEGRAM_MAX_HTML_CHARS:
        suffix = "\n…"
        max_body = max(0, TELEGRAM_MAX_HTML_CHARS - len(header) - len(suffix) - 16)
        truncated = formatted_body[:max_body]
        for ch, end_ch in (("<", ">"), ("&", ";")):
            pos = truncated.rfind(ch)
            if pos != -1 and end_ch not in truncated[pos:]:
                truncated = truncated[:pos]
        closers = "".join(
            f"</{tag}>" for tag in ("code", "i", "b") if truncated.count(f"<{tag}>") > truncated.count(f"</{tag}>")
        )
        full_html = f"{header}{truncated.rstrip()}{closers}{suffix}"

    sid = str(session_id or "tg:unknown").strip()
    cal_row = build_swarm_calendar_buttons(sid, prompt, result if isinstance(result, dict) else {})
    reply_markup: Dict[str, Any] = {
        "inline_keyboard": [
            [
                {"text": "📧 שלח סיכום למייל", "callback_data": f"swarm_email:{sid}"},
                {"text": "🔔 צור התראת מחיר", "callback_data": f"watch_session:{sid}"},
            ],
            cal_row,
        ]
    }
    return full_html, reply_markup


def get_last_swarm_reply(session_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve the most recent cached Swarm reply for a Telegram session."""
    return _LAST_SWARM_REPLIES.get(str(session_id))


def _offline_fallback_result(session_id: str, prompt: str) -> Dict[str, Any]:
    return {
        "session_id": session_id,
        "reply": (
            f'קיבלתי את בקשת התכנון שלך: "{prompt}".\n'
            "צוות הסוכנים פועל כרגע במצב גיבוי מהיר (Offline Fallback). "
            "ניתן לשלוח את הסיכום למייל או ליצור התראת מחיר באמצעות הכפתורים למטה."
        ),
        "updated_plan": None,
        "fallback": True,
    }


async def run_swarm_for_telegram(
    client: Any,
    chat_id: int | str,
    prompt: str,
) -> Dict[str, Any]:
    """Run the Travel Swarm for a Telegram chat with typing indicator and in-place status edit."""
    session_id = f"tg:{chat_id}"
    clean_prompt = _strip_plan_command(prompt)
    if not clean_prompt:
        usage = "🧭 שימוש: <code>/plan שבוע ברומא באוקטובר לזוג שומר שבת עד ₪7,500</code>"
        await client.send_message(chat_id, usage)
        return {"status": "empty_prompt", "action": "swarm_plan", "chat_id": str(chat_id), "session_id": session_id}

    if hasattr(client, "send_chat_action"):
        await client.send_chat_action(chat_id, "typing")

    status_res = await client.send_message(chat_id, STATUS_BUBBLE_HE)
    status_msg_id = (status_res.get("result") or {}).get("message_id") if isinstance(status_res, dict) else None

    fallback_used = False
    try:
        result = await asyncio.wait_for(
            run_trip_chat(session_id=session_id, message=clean_prompt),
            timeout=SWARM_TIMEOUT_SECONDS,
        )
        if not isinstance(result, dict):
            result = {"session_id": session_id, "reply": str(result), "updated_plan": None}
    except (asyncio.TimeoutError, Exception) as exc:
        logger.warning("Swarm execution fallback for %s: %s", session_id, exc)
        result = _offline_fallback_result(session_id, clean_prompt)
        fallback_used = True

    html_text, reply_markup = format_swarm_reply_html(result, session_id, prompt=clean_prompt)
    raw_plan = result.get("updated_plan") if isinstance(result, dict) else None
    plan_meta = raw_plan if isinstance(raw_plan, dict) else {}
    _LAST_SWARM_REPLIES[session_id] = {
        "session_id": session_id,
        "prompt": clean_prompt,
        "reply": _extract_reply_text(result),
        "html": html_text,
        "destination": plan_meta.get("destination") or "",
        "total_estimated": plan_meta.get("total_estimated"),
        "duration_days": plan_meta.get("duration_days"),
    }

    if status_msg_id is not None and hasattr(client, "edit_message_text"):
        delivery = await client.edit_message_text(chat_id, status_msg_id, html_text, reply_markup=reply_markup)
    else:
        delivery = await client.send_message(chat_id, html_text, reply_markup=reply_markup)
    if wants_calendar_delivery(clean_prompt):
        await send_swarm_session_ics(client, chat_id, session_id)

    return {
        "status": "ok",
        "action": "swarm_plan",
        "chat_id": str(chat_id),
        "session_id": session_id,
        "message_id": status_msg_id,
        "reply": _extract_reply_text(result),
        "fallback": fallback_used,
        "delivery": delivery,
    }
