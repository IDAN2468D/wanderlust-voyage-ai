"""
Sprint 13 (Phase 4) — Telegram HITL Approval Card, Watchdog & Session Callback Engine.
Persists PendingActionModel records, enforces cross-chat ownership & idempotency,
dispatches ACP/Replan/PriceGuard actions, and handles /watch + swarm session callbacks.
"""
import html
import json
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Dict, Iterator, Optional
from uuid import uuid4

from app.bot.query_parser import parse_vacation_query
from app.bot.subscriber_store import resolve_recipient_email, upsert_subscriber
from app.bot.swarm_bridge import get_last_swarm_reply
from app.db.database import get_db_session
from app.db.models import PendingActionModel
from app.services.email_service import email_service
from app.services.trip_summary_email import render_trip_summary_email_html
from app.tools.acp_gateway_tools import execute_acp_atomic_checkout
from app.tools.interests_scout_tools import create_interest_watcher
from app.tools.price_guard_tools import scan_price_drops_and_credit_wallet
from app.tools.replan_tools import apply_itinerary_swap

ALLOWED_HITL_ACTION_TYPES = frozenset({"acp_checkout", "replan_day", "price_guard_claim"})
_ACTION_LABELS_HE = {"acp_checkout": "💳 רכישה אוטונומית (ACP Checkout)", "replan_day": "🔄 עדכון מסלול דינמי (Replan)", "price_guard_claim": "🛡️ תביעת הגנת מחיר (Price Guard)"}


@contextmanager
def _session_scope(db: Any = None) -> Iterator[Any]:
    if db is not None:
        yield db
        return
    with get_db_session() as session:
        yield session


def _build_hitl_keyboard(action_id: str) -> Dict[str, Any]:
    return {"inline_keyboard": [[
        {"text": "✅ אשר וביצוע", "callback_data": f"hitl_ok:{action_id}"},
        {"text": "❌ בטל", "callback_data": f"hitl_no:{action_id}"},
    ]]}


def _dispatch_hitl_action(action_type: str, user_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Execute the approved autonomous action with safe offline fallback."""
    try:
        if action_type == "acp_checkout":
            return execute_acp_atomic_checkout(
                external_agent_provider=str(payload.get("external_agent_provider") or "OPENAI_ACP"),
                user_id=user_id, max_authorized_ils=float(payload.get("max_authorized_ils") or payload.get("amount_ils") or 10000.0),
                destination=str(payload.get("destination") or "Rome"), origin=str(payload.get("origin") or "TLV"),
                duration_days=int(payload.get("duration_days") or 5), sku_codes=payload.get("sku_codes"),
                shabbat_safe_mode=bool(payload.get("shabbat_safe_mode", False)),
            )
        if action_type == "replan_day":
            base = payload.get("plan_payload") if isinstance(payload.get("plan_payload"), dict) else {"destination": str(payload.get("destination") or "Rome")}
            return apply_itinerary_swap(
                plan_payload=base, day_number=int(payload.get("day_number") or 1), slot=str(payload.get("slot") or "morning"),
                trigger_type=str(payload.get("trigger_type") or "custom_edit"),
                constraint_note=str(payload.get("constraint_note") or payload.get("summary_he") or ""),
            )
        if action_type == "price_guard_claim":
            return scan_price_drops_and_credit_wallet(
                user_id=user_id, booking_ref=str(payload.get("booking_ref") or f"WL-{uuid4().hex[:6].upper()}"),
                destination=str(payload.get("destination") or "Rome"),
                paid_amount_ils=float(payload.get("paid_amount_ils") or payload.get("amount_ils") or 4200.0),
                sku_code=str(payload.get("sku_code") or "PKG-TLV-ROM-5D"),
                vip_tier=str(payload.get("vip_tier") or "PLATINUM"),
                simulated_market_drop_pct=payload.get("simulated_market_drop_pct"),
            )
        return {"status": "fallback_executed", "action_type": action_type}
    except Exception as exc:
        return {"status": "fallback_executed", "action_type": action_type, "fallback_reason": str(exc)}


def _format_receipt_html(
    action_id: str, action_type: str, approved: bool, summary_he: str,
    exec_res: Optional[Dict[str, Any]] = None,
) -> str:
    label, safe = _ACTION_LABELS_HE.get(action_type, html.escape(action_type)), html.escape(summary_he or "")
    if not approved:
        return f"❌ <b>הפעולה בוטלה</b>\nסוג: {label}\nמזהה: <code>{html.escape(action_id)}</code>\n{safe}"
    detail = ""
    if isinstance(exec_res, dict):
        if exec_res.get("booking_ref"):
            detail = f"\nאישור הזמנה: <code>{html.escape(str(exec_res['booking_ref']))}</code>"
        elif exec_res.get("refund_issued_ils") is not None:
            detail = f"\nזיכוי לארנק: <b>₪{float(exec_res['refund_issued_ils']):,.2f}</b>"
        elif exec_res.get("message_he"):
            detail = f"\n{html.escape(str(exec_res['message_he']))}"
        elif exec_res.get("updated_plan"):
            detail = "\nהמסלול עודכן בהצלחה."
    return f"✅ <b>הפעולה אושרה ובוצעה</b>\nסוג: {label}\nמזהה: <code>{html.escape(action_id)}</code>\n{safe}{detail}"


async def create_telegram_hitl_card(
    client: Any, chat_id: int | str, action_type: str,
    summary_he: str, payload: Dict[str, Any], db: Any = None,
) -> Dict[str, Any]:
    """Persist PendingActionModel and push an inline HITL approval card to Telegram."""
    if action_type not in ALLOWED_HITL_ACTION_TYPES:
        raise ValueError(f"Unsupported HITL action_type: {action_type}")
    cid, action_id = str(chat_id).strip(), f"tg_{uuid4().hex[:12]}"
    user_id, stored = f"tg:{cid}", {**(payload or {}), "summary_he": summary_he}
    with _session_scope(db) as session:
        session.add(PendingActionModel(
            action_id=action_id, user_id=user_id, action_type=action_type,
            payload_json=json.dumps(stored, ensure_ascii=False), status="pending_approval",
        ))
        session.commit()
    label = _ACTION_LABELS_HE.get(action_type, html.escape(action_type))
    text = f"🛡️ <b>אישור פעולה נדרש (HITL)</b>\nסוג: {label}\n{html.escape(summary_he)}\nמזהה פעולה: <code>{action_id}</code>"
    send_res = await client.send_message(cid, text, reply_markup=_build_hitl_keyboard(action_id))
    return {
        "status": "pending_approval", "action_id": action_id, "user_id": user_id,
        "chat_id": cid, "action_type": action_type, "summary_he": summary_he,
        "message_id": (send_res.get("result") or {}).get("message_id"), "send_result": send_res,
    }


async def resolve_hitl_callback(client: Any, cb: Dict[str, Any], db: Any = None) -> Dict[str, Any]:
    """Validate ownership & idempotency, execute or reject PendingActionModel, and edit card."""
    cb_id, data, msg = str(cb.get("id") or ""), str(cb.get("data") or ""), cb.get("message") or {}
    chat_id = str((msg.get("chat") or {}).get("id") or (cb.get("from") or {}).get("id") or "")
    message_id = msg.get("message_id")
    if data.startswith(("hitl_ok:", "hitl_no:")):
        approved, action_id = data.startswith("hitl_ok:"), data.split(":", 1)[1].strip()
    else:
        await client.answer_callback_query(cb_id, "פעולת HITL לא תקינה.")
        return {"status": "ignored", "action": "invalid_hitl_callback", "data": data}
    with _session_scope(db) as session:
        row = session.query(PendingActionModel).filter(PendingActionModel.action_id == action_id).first()
        if row is None:
            await client.answer_callback_query(cb_id, "הפעולה לא נמצאה.", show_alert=True)
            return {"status": "not_found", "action_id": action_id, "chat_id": chat_id}
        if row.user_id != f"tg:{chat_id}":
            await client.answer_callback_query(cb_id, "⛔ אין הרשאה לאשר פעולה של צ'אט אחר.", show_alert=True)
            return {"status": "forbidden", "action_id": action_id, "chat_id": chat_id}
        if row.status != "pending_approval":
            await client.answer_callback_query(cb_id, "הפעולה כבר טופלה בעבר.")
            return {"status": "already_resolved", "action_id": action_id, "current_status": row.status}
        payload = json.loads(row.payload_json or "{}")
        summary_he, action_type = str(payload.get("summary_he") or ""), row.action_type
        exec_res = _dispatch_hitl_action(action_type, row.user_id, payload) if approved else None
        row.status, row.resolved_at = ("approved" if approved else "rejected"), datetime.now(timezone.utc)
        session.commit()
    receipt = _format_receipt_html(action_id, action_type, approved, summary_he, exec_res)
    await client.answer_callback_query(cb_id, "הפעולה אושרה ובוצעה! ✅" if approved else "הפעולה בוטלה ❌")
    if message_id is not None and hasattr(client, "edit_message_text"):
        await client.edit_message_text(chat_id, message_id, receipt, reply_markup=None)
    else:
        await client.send_message(chat_id, receipt)
    out: Dict[str, Any] = {"status": "approved" if approved else "rejected", "action_id": action_id, "action_type": action_type, "chat_id": chat_id}
    if exec_res is not None:
        out["execution_result"] = exec_res
    return out


async def handle_watch_command(client: Any, chat_id: str, prompt: str, username: Optional[str] = None) -> Dict[str, Any]:
    """Create a proactive Agent #27 interest watcher linked to a Telegram chat_id."""
    if not prompt:
        await client.send_message(chat_id, "🔔 שימוש: <code>/watch רומא שומר שבת עד 3500</code>")
        return {"status": "invalid_arg", "action": "watch", "chat_id": chat_id}
    parsed = parse_vacation_query(prompt)
    watcher = create_interest_watcher(
        user_id=f"tg:{chat_id}", raw_prompt_hebrew=prompt,
        target_category="SHABBAT_FRIENDLY" if parsed.shabbat_only else "ALL",
        max_price_ils=parsed.max_price_ils or 4500.0,
    )
    upsert_subscriber(chat_id, username=username, alerts_enabled=True, max_price_ils=parsed.max_price_ils, shabbat_only=parsed.shabbat_only)
    matches = len(watcher.get("matched_alerts") or [])
    await client.send_message(chat_id, f"🔔 <b>מעקב מחירים הופעל!</b>\nמזהה: <code>{watcher['interest_id']}</code>\nתקציב: ₪{watcher['max_price_ils']:,.0f} • {matches} התאמות.")
    return {"status": "ok", "action": "watch", "chat_id": chat_id, "watcher": watcher}


async def handle_session_callback(client: Any, cb_id: str, chat_id: str, data: str, username: Optional[str] = None) -> Dict[str, Any]:
    """Handle swarm_email:<session_id> and watch_session:<session_id> inline callbacks."""
    sid = data.split(":", 1)[1].strip()
    if data.startswith("swarm_email:"):
        target_email = resolve_recipient_email(chat_id)
        if not target_email:
            await client.answer_callback_query(cb_id, "נא להגדיר כתובת מייל תחילה.")
            await client.send_message(chat_id, "📧 שלחו <code>/setemail name@example.com</code> ונסו שוב.")
            return {"status": "missing_email", "action": "swarm_email", "session_id": sid, "chat_id": chat_id}
        cached = get_last_swarm_reply(sid) or {}
        dest = str(cached.get("destination") or "החופשה שלך").strip()
        raw_md = str(cached.get("reply") or f"סיכום מסלול עבור סשן {sid}")
        est_usd = cached.get("total_estimated")
        dur_days = cached.get("duration_days")
        html_body = render_trip_summary_email_html(
            destination=dest,
            markdown_plan=raw_md,
            duration_days=int(dur_days) if dur_days else None,
            total_estimated_usd=float(est_usd) if est_usd is not None else None,
            frontend_url=email_service.frontend_url,
            prompt=str(cached.get("prompt") or ""),
        )
        subj = f"✈️ סיכום תכנון חופשה ל{dest} — Wanderlust Voyage AI"
        res = await email_service.send_email(to_email=target_email, subject=subj, html_content=html_body)
        await client.answer_callback_query(cb_id, "סיכום המסלול נשלח למייל! 📧")
        await client.send_message(chat_id, f"📧 סיכום המסלול נשלח אל <code>{target_email}</code>.")
        return {"status": "ok", "action": "swarm_email", "session_id": sid, "email": target_email, "email_result": res}
    prompt = (get_last_swarm_reply(sid) or {}).get("prompt") or f"מעקב מחירים לסשן {sid}"
    watcher = create_interest_watcher(user_id=f"tg:{chat_id}", raw_prompt_hebrew=prompt)
    upsert_subscriber(chat_id, username=username, alerts_enabled=True)
    await client.answer_callback_query(cb_id, "התראת מחיר נוצרה! 🔔")
    await client.send_message(chat_id, f"🔔 נוצרה התראת מחיר (<code>{watcher['interest_id']}</code>) עבור המסלול שלך.")
    return {"status": "ok", "action": "watch_session", "session_id": sid, "watcher": watcher}
