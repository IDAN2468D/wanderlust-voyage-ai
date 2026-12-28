"""Telegram handlers for Super-Swarm V2 (/sniper, /guide, /claim, /shabbat, /diary, /radar)."""
from __future__ import annotations

import html
import re
from typing import Any, Optional

from app.services.swarm_v2.swarm_v2_service import (
    build_claim_draft_for_chat, check_sniper_watch, compile_diary_for_chat,
    handle_claim, handle_diary_entry, handle_guide_location, handle_radar,
    handle_shabbat, handle_sniper, pause_sniper_for_chat, synthesize_radar_voice_for_chat,
)

_SESSION_MODES: dict[int | str, str] = {}
_DIARY_TITLES: dict[str, str] = {}


def _cid(chat_id: int | str) -> str: return str(chat_id).strip()
def get_session_mode(chat_id: int | str) -> Optional[str]: return _SESSION_MODES.get(_cid(chat_id))
def is_guide_mode_active(chat_id: int | str) -> bool: return _SESSION_MODES.get(_cid(chat_id)) == "guide_on"
def _slug(raw: str, fallback: str = "trip") -> str:
    return re.sub(r"[^a-zA-Z0-9_\u0590-\u05ff]+", "_", (raw or "").strip()).strip("_")[:40] or fallback


async def _deny(client: Any, cb_id: str, cid: str, action: str, msg: str) -> dict[str, Any]:
    await client.answer_callback_query(cb_id, msg, show_alert=True)
    return {"status": "forbidden", "action": action, "chat_id": cid}


async def handle_sniper_command(client: Any, chat_id: int | str, args_text: str = "") -> dict[str, Any]:
    cid = _cid(chat_id)
    if not (args_text or "").strip():
        await client.send_message(cid, "🎯 שימוש: <code>/sniper טוקיו אוקטובר 850$</code>")
        return {"status": "usage", "action": "sniper", "chat_id": cid}
    res = await handle_sniper(cid, args_text)
    await client.send_message(cid, res["card_html"], reply_markup=res["keyboard"])
    return {"status": "ok", "action": "sniper", "chat_id": cid, "watch_id": res["watch"]["id"]}


async def handle_guide_command(client: Any, chat_id: int | str, args_text: str = "") -> dict[str, Any]:
    cid, arg = _cid(chat_id), (args_text or "").strip().lower()
    if arg in ("off", "stop", "כבה", "סיום"):
        _SESSION_MODES.pop(cid, None)
        await client.send_message(cid, "🔇 מדריך האודיו החי כובה.")
        return {"status": "ok", "action": "guide_off", "chat_id": cid}
    _SESSION_MODES[cid] = "guide_on"
    kb = {"inline_keyboard": [[{"text": "⏹️ כבה מדריך", "callback_data": "gd_off"}]]}
    await client.send_message(cid, "🎧 <b>מדריך אודיו GPS פעיל!</b> שלחו מיקום חי. המיקום מעובד בזיכרון בלבד ואינו נשמר.", reply_markup=kb)
    return {"status": "ok", "action": "guide_on", "chat_id": cid}


async def _run_card_cmd(client: Any, chat_id: int | str, args_text: str, mode: str, prompt: str, fn: Any, id_field: str) -> dict[str, Any]:
    cid, raw = _cid(chat_id), (args_text or "").strip()
    if not raw or raw.lower() in ("photo", "תמונה"):
        _SESSION_MODES[cid] = f"{mode}_photo"
        await client.send_message(cid, prompt)
        return {"status": "awaiting_media", "action": f"{mode}_photo", "chat_id": cid}
    res = await fn(cid, raw)
    if res["status"] != "ok":
        await client.send_message(cid, f"❌ שגיאה: <code>{html.escape(str(res.get('error', 'invalid')))}</code>")
        return {"status": "error", "action": mode, "chat_id": cid, "error": res.get("error")}
    await client.send_message(cid, res["card_html"], reply_markup=res["keyboard"])
    return {"status": "ok", "action": mode, "chat_id": cid, id_field: getattr(res["response"], id_field)}


async def handle_claim_command(client: Any, chat_id: int | str, args_text: str = "") -> dict[str, Any]:
    return await _run_card_cmd(client, chat_id, args_text, "claim", "⚖️ שלחו צילום כרטיס עלייה למטוס (עד 5MB) או <code>/claim LY315 9 3300</code>", handle_claim, "claim_id")
async def handle_radar_command(client: Any, chat_id: int | str, args_text: str = "") -> dict[str, Any]:
    return await _run_card_cmd(client, chat_id, args_text, "radar", "🛰 שלחו צילום שער חליפין / תפריט (עד 5MB) או <code>/radar bangkok taxi airport 1200 THB</code>", handle_radar, "radar_id")


async def handle_shabbat_command(client: Any, chat_id: int | str, args_text: str = "") -> dict[str, Any]:
    cid, tokens = _cid(chat_id), (args_text or "").strip().split()
    remind = bool(tokens and tokens[0].lower() in ("remind", "תזכורת"))
    tokens = tokens[1:] if remind else tokens
    if not tokens:
        await client.send_message(cid, "🕯 שימוש: <code>/shabbat רומא [YYYY-MM-DD]</code> או <code>/shabbat remind פריז</code>")
        return {"status": "usage", "action": "shabbat", "chat_id": cid}
    tdate = tokens[-1] if len(tokens) > 1 and re.match(r"^\d{4}-\d{2}-\d{2}$", tokens[-1]) else None
    res = await handle_shabbat(cid, " ".join(tokens[:-1] if tdate else tokens), target_date=tdate, remind=remind)
    await client.send_message(cid, res["card_html"], reply_markup=res["keyboard"])
    return {"status": "ok", "action": "shabbat", "chat_id": cid, "reminder_registered": res["response"].reminder_registered}


async def handle_diary_command(client: Any, chat_id: int | str, args_text: str = "") -> dict[str, Any]:
    cid, raw = _cid(chat_id), (args_text or "").strip()
    parts = raw.split(maxsplit=1)
    sub, rest = (parts[0].lower() if parts else "summary"), (parts[1].strip() if len(parts) > 1 else "")
    active = _SESSION_MODES.get(cid, "")
    active_tid = active.split(":", 1)[1] if active.startswith("diary:") else "default_trip"
    if sub == "start":
        title = rest or "הטיול שלי"
        tid = _slug(title, "trip")
        _SESSION_MODES[cid], _DIARY_TITLES[cid] = f"diary:{tid}", title
        await client.send_message(cid, f"📖 יומן מסע <b>{html.escape(title)}</b> (<code>{html.escape(tid)}</code>) נפתח! שלחו תמונות, הקלטות או הערות.")
        return {"status": "ok", "action": "diary_start", "chat_id": cid, "trip_id": tid}
    if sub in ("stop", "end"):
        _SESSION_MODES.pop(cid, None)
        await client.send_message(cid, "📕 מצב יומן המסע נסגר.")
        return {"status": "ok", "action": "diary_stop", "chat_id": cid}
    if sub in ("summary", "export"):
        tid = _slug(rest, active_tid) if rest else active_tid
        res = await compile_diary_for_chat(cid, tid, with_blender=(sub == "export"))
        if sub == "export" and hasattr(client, "send_document"):
            await client.send_document(cid, f"diary_{tid}.html", res["html_album"].encode("utf-8"), caption="📄 אלבום מסע HTML")
        await client.send_message(cid, res["card_html"], reply_markup=res["keyboard"])
        return {"status": "ok", "action": f"diary_{sub}", "chat_id": cid, "trip_id": tid, "entry_count": res["response"].entry_count}
    await handle_diary_entry(cid, active_tid, "note", rest if sub == "note" else raw, trip_title=_DIARY_TITLES.get(cid, "My Trip"))
    await client.send_message(cid, f"📝 נשמר ביומן <code>{html.escape(active_tid)}</code>.")
    return {"status": "ok", "action": "diary_note", "chat_id": cid, "trip_id": active_tid}


async def handle_swarm_v2_location(client: Any, chat_id: int | str, lat: float, lon: float) -> dict[str, Any]:
    """Handle live GPS update when /guide is active. NEVER logs lat/lon."""
    cid = _cid(chat_id)
    res = await handle_guide_location(cid, lat, lon)
    resp = res["response"]
    if resp.matched and not resp.cooldown_skipped and res.get("voice_bytes"):
        await client.send_voice(cid, res["voice_bytes"], filename=res["filename"], caption=resp.caption_html)
    else:
        await client.send_message(cid, resp.caption_html)
    return {"status": "ok", "action": "guide_location", "chat_id": cid, "matched": resp.matched, "cooldown_skipped": resp.cooldown_skipped}


async def handle_swarm_v2_media(client: Any, chat_id: int | str, caption: str, entry_type: str = "photo", image_bytes: Optional[bytes] = None) -> Optional[dict[str, Any]]:
    cid, mode = _cid(chat_id), _SESSION_MODES.get(_cid(chat_id), "")
    if mode in ("claim_photo", "radar_photo"):
        _SESSION_MODES.pop(cid, None)
        res = await (handle_claim if mode == "claim_photo" else handle_radar)(cid, caption or "", image_bytes=image_bytes)
        msg = res["card_html"] if res["status"] == "ok" else f"❌ קובץ לא תקין: <code>{html.escape(str(res.get('error')))}</code>"
        await client.send_message(cid, msg, reply_markup=res.get("keyboard"))
        return {"status": res["status"], "action": f"{mode.split('_')[0]}_media", "chat_id": cid}
    if mode.startswith("diary:"):
        tid = mode.split(":", 1)[1]
        await handle_diary_entry(cid, tid, entry_type, caption or f"[{entry_type}]", trip_title=_DIARY_TITLES.get(cid, "My Trip"))
        await client.send_message(cid, f"📖 הרגע נשמר ביומן <code>{html.escape(tid)}</code>.")
        return {"status": "ok", "action": "diary_media", "chat_id": cid, "trip_id": tid}
    return None


async def _handle_sniper_cb(client: Any, cb_id: str, cid: str, payload: str) -> dict[str, Any]:
    action, raw_id = payload.split(":", 1)
    if not raw_id.isdigit(): return await _deny(client, cb_id, cid, action, "מזהה מעקב לא תקין.")
    wid = int(raw_id)
    if action == "sn_pause":
        if not await pause_sniper_for_chat(wid, cid): return await _deny(client, cb_id, cid, action, "אין הרשאה למעקב זה.")
        await client.answer_callback_query(cb_id, "המעקב הושהה ⏸")
        await client.send_message(cid, f"⏸ מעקב <code>{wid}</code> הושהה בהצלחה.")
        return {"status": "ok", "action": action, "chat_id": cid, "watch_id": wid}
    res = await check_sniper_watch(wid, cid)
    if not res: return await _deny(client, cb_id, cid, action, "אין הרשאה למעקב זה.")
    await client.answer_callback_query(cb_id, "המחיר עודכן!")
    bd = res["result"]["breakdown"]
    txt = f"🧳 <b>פירוט All-In #{wid}:</b> בסיס ${bd.base_fare_usd:,.2f} | כבודה ${bd.baggage_fee_usd:,.2f} | FX ${bd.fx_spread_usd:,.2f} | <b>סה\"כ ${bd.all_in_total_usd:,.2f}</b>" if action == "sn_baggage" else res["card_html"]
    await client.send_message(cid, txt, reply_markup=None if action == "sn_baggage" else res["keyboard"])
    return {"status": "ok", "action": action, "chat_id": cid, "watch_id": wid}

async def handle_swarm_v2_callback(client: Any, cb_id: str, chat_id: int | str, data: str) -> dict[str, Any]:
    """Dispatch sn_/gd_/cl_/sh_/dy_/rd_ inline callbacks with strict chat_id ownership checks."""
    cid, payload = _cid(chat_id), (data or "")
    if payload == "gd_off":
        _SESSION_MODES.pop(cid, None); await client.answer_callback_query(cb_id, "המדריך כובה")
        return {"status": "ok", "action": "gd_off", "chat_id": cid}
    if payload.startswith(("sn_check:", "sn_baggage:", "sn_pause:")): return await _handle_sniper_cb(client, cb_id, cid, payload)
    if payload.startswith("cl_draft:"):
        draft = await build_claim_draft_for_chat(payload.split(":", 1)[1].strip(), cid)
        if not draft:
            return await _deny(client, cb_id, cid, "cl_draft", "התביעה לא נמצאה או שייכת למשתמש אחר.")
        await client.answer_callback_query(cb_id, "הטיוטה מוכנה (ללא שליחה אוטומטית)")
        await client.send_message(cid, f"✉️ <b>טיוטת מכתב תביעה (HITL)</b>\n\n{html.escape(draft['body_he'])}\n\n---\n{html.escape(draft['body_en'])}")
        return {"status": "ok", "action": "cl_draft", "chat_id": cid, "auto_sent": False}
    if payload.startswith("sh_remind:"):
        parts = payload.split(":", 2)
        res = await handle_shabbat(cid, (parts[1] if len(parts) > 1 else "Jerusalem").replace("_", " "), target_date=parts[2] if len(parts) > 2 else None, remind=True)
        await client.answer_callback_query(cb_id, "תזכורת T-2h נרשמה! 🔔")
        await client.send_message(cid, f"🔔 נרשמה תזכורת שבת (T-2h) עבור <b>{html.escape(res['response'].city)}</b>.")
        return {"status": "ok", "action": "sh_remind", "chat_id": cid, "reminder_id": res["response"].reminder_id}
    if payload.startswith(("dy_blender:", "dy_export:")):
        action, tid = payload.split(":", 1)
        res = await compile_diary_for_chat(cid, tid, with_blender=(action == "dy_blender"))
        if action == "dy_export" and hasattr(client, "send_document"):
            await client.send_document(cid, f"diary_{_slug(tid)}.html", res["html_album"].encode("utf-8"), caption="📄 אלבום מסע HTML")
            await client.answer_callback_query(cb_id, "האלבום יוצא!")
        else:
            stops = (res["blender_payload"] or {}).get("stops") or []
            await client.answer_callback_query(cb_id, "בקשת Blender 3D הועברה לתור!")
            await client.send_message(cid, f"🎬 <b>Agent #40 Blender 3D</b>: הועברו {len(stops)} תחנות ({html.escape(', '.join(stops) or 'ללא תחנות')}).")
        return {"status": "ok", "action": action, "chat_id": cid, "trip_id": tid}
    if payload.startswith("rd_voice:"):
        qid = payload.split(":", 1)[1].strip()
        tts = await synthesize_radar_voice_for_chat(qid, cid)
        if not tts:
            return await _deny(client, cb_id, cid, "rd_voice", "ההצעה לא נמצאה או שייכת למשתמש אחר.")
        await client.answer_callback_query(cb_id, "מייצר הגיית מיקוח... 🔊")
        await client.send_voice(cid, tts["audio_bytes"], filename=tts["filename"], caption=f"🗣 <i>{html.escape(tts['phonetic'])}</i>", duration=tts["duration_sec"])
        return {"status": "ok", "action": "rd_voice", "chat_id": cid, "quote_id": qid}
    await client.answer_callback_query(cb_id, "פעולה לא מוכרת.")
    return {"status": "ignored", "action": "unknown_swarm_v2_callback", "chat_id": cid}
