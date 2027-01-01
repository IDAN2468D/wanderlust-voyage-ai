"""
Agent #33 — TelegramVacationBotService (Sprint 13 Thin Router).
Delegates catalog search, 32-agent Swarm chat, multimodal photo/voice pipelines,
proactive /watch alerts (Agent #27), and HITL approval cards to focused bot modules.
"""
import asyncio
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.bot.calendar_bridge import handle_calendar_callback, handle_calendar_command
from app.bot.document_handler import handle_document_update
from app.bot.group_poll_handler import handle_poll_command, handle_split_command
from app.bot.handlers.disruption_swap_handler import handle_autoswap_command, handle_swap_callback
from app.bot.handlers.circadian_handler import handle_jetlag_command
from app.bot.handlers.family_balancer_handler import handle_family_command
from app.bot.handlers.aircraft_seat_handler import handle_seats_command
from app.bot.handlers.swarm_v2_handlers import (
    get_session_mode, handle_claim_command, handle_diary_command, handle_guide_command,
    handle_radar_command, handle_shabbat_command, handle_sniper_command,
    handle_swarm_v2_callback, handle_swarm_v2_location, handle_swarm_v2_media, is_guide_mode_active,
)
from app.bot.handlers.fine_print_handler import handle_fine_print_callback, handle_fine_print_command
from app.bot.handlers.vat_tracker_handler import handle_add_vat_callback, handle_vat_command
from app.bot.handlers.bleisure_handler import handle_bleisure_command
from app.bot.handlers.vault_handler import handle_vault_command
from app.bot.handlers.traveler_dna_handler import handle_dna_command
from app.bot.hitl_callbacks import create_telegram_hitl_card, handle_session_callback, handle_watch_command, resolve_hitl_callback
from app.bot.live_translator_handler import (
    handle_phrasebook_command, handle_translate_command, handle_voice_callback, handle_voice_mode_command,
)
from app.bot.location_concierge_handler import handle_location_update
from app.bot.media_handler import contains_reel_url, handle_photo_update, handle_reel_url_update, handle_voice_update
from app.bot.sos_briefing_handler import handle_morning_command, handle_sos_command
from app.bot.handlers.multi_city_handler import handle_multicity_command
from app.bot.handlers.street_lens_handler import handle_lens_command
from app.bot.handlers.baggage_handler import handle_baggage_command
from app.bot.layover_handler import handle_lounge_command
from app.bot.tour_video_handler import handle_tourvideo_command
from app.bot.hotel_twin_handler import handle_hoteltwin_command
from app.bot.query_parser import (
    build_package_inline_keyboard, handle_visa_command, parse_vacation_query,
    render_package_email_html, render_telegram_package_card,
)
from app.bot.subscriber_store import (
    EMAIL_RE, HELP_TEXT_HE, get_subscriber_counts, get_voice_prefs, is_help_intent,
    list_active_alert_subscribers, mark_digest_sent, resolve_recipient_email, upsert_subscriber,
)
from app.bot.swarm_bridge import is_swarm_planning_intent, run_swarm_for_telegram
from app.bot.telegram_client import TelegramBotClient
from app.bot.voice_tts_engine import synthesize_speech_ogg
from app.core.config import settings
from app.services.email_service import email_service
from app.tools.elasticsearch_vacation_tools import get_elastic_search_engine


class TelegramVacationBotService:
    """Thin orchestrator routing Telegram updates across Swarm, Vision/Voice, Search & HITL."""

    def __init__(self, client: Optional[TelegramBotClient] = None) -> None:
        self.client = client or TelegramBotClient()
        self.search_engine = get_elastic_search_engine()

    def _get_package_by_id(self, package_id: str) -> Optional[Dict[str, Any]]:
        pid = (package_id or "").strip()
        if not pid:
            return None
        doc = self.search_engine._doc_map.get(pid) or next((v for k, v in self.search_engine._doc_map.items() if k.lower() == pid.lower()), None)
        return {k: v for k, v in doc.items() if k != "embedding"} if doc else None

    async def _send_cards(self, chat_id: str, packages: List[Dict[str, Any]], header: Optional[str] = None) -> int:
        if header:
            await self.client.send_message(chat_id, header)
        base_url, sent = settings.effective_frontend_url, 0
        include_webapp = base_url.startswith("https://") or not self.client.is_configured
        for pkg in packages:
            kb = build_package_inline_keyboard(pkg, base_url)
            if include_webapp:
                rows = list(kb.get("inline_keyboard") or [])
                url = f"{base_url.rstrip('/')}/discover?package={pkg.get('package_id', '')}"
                rows.append([self.client.build_webapp_inline_button("🚀 פתח ב-Mini App", url)])
                kb = {**kb, "inline_keyboard": rows}
            res = await self.client.send_message(chat_id, render_telegram_package_card(pkg), reply_markup=kb)
            sent += 1 if res.get("ok") else 0
        return sent

    async def forward_package_to_email(self, package_id: str, to_email: str) -> Dict[str, Any]:
        pkg = self._get_package_by_id(package_id)
        if not pkg:
            return {"status": "not_found", "package_id": package_id, "detail": "Package not found"}
        dest = pkg.get("destination_he") or pkg.get("destination_en") or package_id
        res = await email_service.send_email(to_email=to_email, subject=f"✈️ חבילת נופש ל{dest} — Wanderlust Voyage AI", html_content=render_package_email_html(pkg, settings.effective_frontend_url))
        return {**res, "package_id": pkg["package_id"]}

    async def push_hitl_approval(self, chat_id: int | str, action_type: str, summary_he: str, payload: Optional[Dict[str, Any]] = None, db: Any = None) -> Dict[str, Any]:
        return await create_telegram_hitl_card(self.client, chat_id, action_type, summary_he, payload or {}, db=db)

    async def _handle_callback(self, cb: Dict[str, Any]) -> Dict[str, Any]:
        cb_id, data = str(cb.get("id") or ""), str(cb.get("data") or "")
        from_user = cb.get("from") or {}
        chat_id = str(((cb.get("message") or {}).get("chat") or {}).get("id") or from_user.get("id") or "")
        if data.startswith(("hitl_ok:", "hitl_no:")):
            return await resolve_hitl_callback(self.client, cb)
        if data.startswith(("swarm_email:", "watch_session:")):
            return await handle_session_callback(self.client, cb_id, chat_id, data, username=from_user.get("username"))
        if data.startswith(("cal:", "swarm_cal:")):
            return await handle_calendar_callback(self.client, cb_id, chat_id, data, self._get_package_by_id)
        if data.startswith(("voice_play:", "tr_swap:", "tr_off")):
            return await handle_voice_callback(self.client, cb_id, chat_id, data)
        if data.startswith(("sw_ok:", "sw_no:")):
            return await handle_swap_callback(self.client, cb_id, chat_id, data)
        if data.startswith(("sn_", "gd_", "cl_", "sh_", "dy_", "rd_")):
            return await handle_swarm_v2_callback(self.client, cb_id, chat_id, data)
        if data.startswith("add_vat:"):
            return await handle_add_vat_callback(self.client, cb_id, chat_id, data)
        if data.startswith("fp_rem:"):
            return await handle_fine_print_callback(self.client, cb_id, chat_id, data)
        if data.startswith("email:"):
            pid = data.split(":", 1)[1].strip()
            pkg = self._get_package_by_id(pid)
            if not pkg:
                await self.client.answer_callback_query(cb_id, "החבילה לא נמצאה בקטלוג.")
                return {"status": "not_found", "action": "email", "package_id": pid}
            target_email = resolve_recipient_email(chat_id)
            if not target_email:
                await self.client.answer_callback_query(cb_id, "נא להגדיר כתובת מייל תחילה.")
                await self.client.send_message(chat_id, "📧 שלחו <code>/setemail name@example.com</code> ונסו שוב.")
                return {"status": "missing_email", "action": "email", "package_id": pid, "chat_id": chat_id}
            email_res = await self.forward_package_to_email(pid, target_email)
            await self.client.answer_callback_query(cb_id, "החבילה נשלחה למייל בהצלחה! 📧")
            await self.client.send_message(chat_id, f"📧 החבילה <b>{pkg['destination_he']}</b> ({pid}) נשלחה ל-<code>{target_email}</code>.")
            return {"status": "ok", "action": "email", "package_id": pid, "email": target_email, "email_result": email_res}
        if data.startswith("watch:"):
            pid = data.split(":", 1)[1].strip()
            upsert_subscriber(chat_id, username=from_user.get("username"), alerts_enabled=True)
            await self.client.answer_callback_query(cb_id, "מעקב דילים הופעל! 🔔")
            await self.client.send_message(chat_id, f"🔔 הפעלנו מעקב דילים עבור החבילה <code>{pid}</code>.")
            return {"status": "ok", "action": "watch", "package_id": pid, "chat_id": chat_id, "alerts_enabled": True}
        await self.client.answer_callback_query(cb_id, "פעולה לא מוכרת.")
        return {"status": "ignored", "action": "unknown_callback", "data": data}

    async def _route_text_query(
        self, chat_id: str, text: str, username: Optional[str] = None, chat_type: str = "private"
    ) -> Dict[str, Any]:
        parts = text.split(maxsplit=1)
        cmd, arg = parts[0].split("@")[0].lower(), (parts[1].strip() if len(parts) > 1 else "")
        if cmd in ("/start", "/help") or is_help_intent(text):
            await self.client.send_message(chat_id, HELP_TEXT_HE)
            return {"status": "ok", "action": "help", "chat_id": chat_id}
        if cmd == "/setemail":
            if not EMAIL_RE.match(arg):
                await self.client.send_message(chat_id, "❌ כתובת מייל לא תקינה. דוגמה: <code>/setemail travel@example.com</code>")
                return {"status": "invalid_email", "action": "setemail", "chat_id": chat_id}
            upsert_subscriber(chat_id, username=username, email=arg)
            await self.client.send_message(chat_id, f"✅ כתובת המייל <code>{arg}</code> נשמרה בהצלחה!")
            return {"status": "ok", "action": "setemail", "chat_id": chat_id, "email": arg}
        if cmd == "/alerts":
            if arg.lower() not in ("on", "off"):
                await self.client.send_message(chat_id, "🔔 שימוש: <code>/alerts on</code> או <code>/alerts off</code>")
                return {"status": "invalid_arg", "action": "alerts", "chat_id": chat_id}
            enabled = arg.lower() == "on"
            upsert_subscriber(chat_id, username=username, alerts_enabled=enabled)
            await self.client.send_message(chat_id, f"התראות הדילים {'הופעלו 🔔' if enabled else 'כובו 🔕'}.")
            return {"status": "ok", "action": "alerts", "chat_id": chat_id, "alerts_enabled": enabled}
        if cmd == "/deals":
            pkgs = (await self.search_engine.hybrid_search(query="", limit=3, sort_by="price_asc")).get("results", [])[:3]
            sent = await self._send_cards(chat_id, pkgs, "🔥 <b>3 הדילים החמים ביותר כרגע:</b>")
            return {"status": "ok", "action": "deals", "chat_id": chat_id, "sent_count": sent, "packages": [p["package_id"] for p in pkgs]}
        if cmd == "/watch":
            return await handle_watch_command(self.client, chat_id, arg, username=username)
        if cmd == "/visa":
            return await handle_visa_command(self.client, chat_id, arg)
        if cmd == "/calendar":
            return await handle_calendar_command(self.client, chat_id, arg)
        if cmd == "/poll":
            return await handle_poll_command(self.client, chat_id, arg, chat_type=chat_type)
        if cmd == "/split":
            return await handle_split_command(self.client, chat_id, arg)
        if cmd == "/sos":
            return await handle_sos_command(self.client, chat_id, arg)
        if cmd == "/morning":
            return await handle_morning_command(self.client, chat_id, arg)
        if cmd in ("/translate", "/tr"):
            return await handle_translate_command(self.client, chat_id, arg)
        if cmd == "/voice":
            return await handle_voice_mode_command(self.client, chat_id, arg)
        if cmd == "/phrasebook":
            return await handle_phrasebook_command(self.client, chat_id, arg)
        if cmd in ("/sniper", "/guide", "/claim", "/shabbat", "/diary", "/radar"):
            dispatch = {
                "/sniper": handle_sniper_command, "/guide": handle_guide_command,
                "/claim": handle_claim_command, "/shabbat": handle_shabbat_command,
                "/diary": handle_diary_command, "/radar": handle_radar_command,
            }
            return await dispatch[cmd](self.client, chat_id, arg)
        if cmd == "/autoswap":
            return await handle_autoswap_command(self.client, chat_id, arg)
        if cmd == "/lens":
            return await handle_lens_command(self.client, chat_id, arg)
        if cmd == "/baggage":
            return await handle_baggage_command(self.client, chat_id, arg)
        if cmd == "/lounge":
            return await handle_lounge_command(self.client, chat_id, arg)
        if cmd == "/tourvideo":
            return await handle_tourvideo_command(self.client, chat_id, arg)
        if cmd == "/hoteltwin":
            return await handle_hoteltwin_command(self.client, chat_id, arg)
        if cmd == "/jetlag":
            return await handle_jetlag_command(self.client, chat_id, arg)
        if cmd == "/family":
            return await handle_family_command(self.client, chat_id, arg)
        if cmd == "/seats":
            return await handle_seats_command(self.client, chat_id, arg)
        if cmd == "/multicity":
            return await handle_multicity_command(self.client, chat_id, arg)
        if cmd == "/vat":
            return await handle_vat_command(self.client, chat_id, arg)
        if cmd == "/fineprint":
            return await handle_fine_print_command(self.client, chat_id, arg)
        if cmd == "/bleisure":
            return await handle_bleisure_command(self.client, chat_id, arg)
        if cmd == "/vault":
            return await handle_vault_command(self.client, chat_id, arg)
        if cmd == "/dna":
            return await handle_dna_command(self.client, chat_id, arg)
        if cmd == "/plan" or is_swarm_planning_intent(text):
            return await run_swarm_for_telegram(self.client, chat_id, text)

        parsed = parse_vacation_query(arg if cmd == "/search" else text)
        if parsed.max_price_ils is not None or parsed.shabbat_only:
            upsert_subscriber(chat_id, max_price_ils=parsed.max_price_ils, shabbat_only=parsed.shabbat_only)
        pkgs = (await self.search_engine.hybrid_search(query=parsed.cleaned_query, vibe_tags=parsed.vibe_tags or None, max_price_ils=parsed.max_price_ils, shabbat_only=parsed.shabbat_only, limit=3)).get("results", [])[:3]
        if not pkgs:
            await self.client.send_message(chat_id, "🔍 לא נמצאו חבילות תואמות. נסו להרחיב את התקציב או לכתוב יעד אחר.")
        sent = await self._send_cards(chat_id, pkgs) if pkgs else 0
        return {"status": "ok", "action": "search", "chat_id": chat_id, "parsed": parsed.to_dict(), "sent_count": sent, "packages": [p["package_id"] for p in pkgs]}

    async def handle_update(self, update: Dict[str, Any]) -> Dict[str, Any]:
        if isinstance(update.get("callback_query"), dict):
            return await self._handle_callback(update["callback_query"])
        msg = update.get("message") or update.get("edited_message")
        if not isinstance(msg, dict):
            return {"status": "ignored", "action": "noop"}
        chat_obj = msg.get("chat") or {}
        chat_id, chat_type = str(chat_obj.get("id") or ""), str(chat_obj.get("type") or "private")
        username = (msg.get("from") or {}).get("username")
        if not chat_id:
            return {"status": "ignored", "action": "empty_message"}
        if msg.get("location"):
            upsert_subscriber(chat_id, username=username)
            loc = msg["location"]
            if is_guide_mode_active(chat_id) and isinstance(loc, dict) and loc.get("latitude") is not None and loc.get("longitude") is not None:
                return await handle_swarm_v2_location(self.client, chat_id, float(loc["latitude"]), float(loc["longitude"]))
            return await handle_location_update(self.client, msg)
        if msg.get("document"):
            upsert_subscriber(chat_id, username=username)
            return await handle_document_update(self.client, msg)
        if msg.get("photo"):
            upsert_subscriber(chat_id, username=username)
            mode = get_session_mode(chat_id) or ""
            if mode in ("claim_photo", "radar_photo") or mode.startswith("diary:"):
                return await handle_swarm_v2_media(self.client, chat_id, str(msg.get("caption") or ""), "photo")
            return await handle_photo_update(self.client, msg, search_engine=self.search_engine)
        if msg.get("voice") or msg.get("audio"):
            upsert_subscriber(chat_id, username=username)
            return await handle_voice_update(self.client, msg, self._route_text_query)
        text = str(msg.get("text") or "").strip()
        if not text:
            return {"status": "ignored", "action": "empty_message"}
        upsert_subscriber(chat_id, username=username)
        if contains_reel_url(text):
            return await handle_reel_url_update(self.client, msg)
        start_len = len(self.client.simulated_messages)
        result = await self._route_text_query(chat_id, text, username=username, chat_type=chat_type)
        prefs = get_voice_prefs(chat_id)
        cmd = text.split(maxsplit=1)[0].split("@")[0].lower()
        if (
            prefs.get("voice_text_enabled")
            and cmd not in ("/translate", "/tr", "/voice", "/phrasebook")
            and len(self.client.simulated_messages) > start_len
        ):
            summary = next((str(m["text"]) for m in reversed(self.client.simulated_messages[start_len:]) if str(m.get("chat_id")) == chat_id and m.get("text")), "")
            if summary:
                await self.client.send_chat_action(chat_id, "record_voice")
                tts = await asyncio.to_thread(synthesize_speech_ogg, summary, "he-IL")
                await self.client.send_voice(chat_id, tts["audio_bytes"], filename=tts["filename"], duration=tts["duration_sec"])
        return result

    async def get_status(self) -> Dict[str, Any]:
        me, (total, active) = await self.client.get_me(), get_subscriber_counts()
        return {
            "status": "READY", "agent": "TelegramVacationRelayAgent (#33)", "configured": self.client.is_configured,
            "mode": "live" if self.client.is_configured else "simulated", "swarm_bridge_ready": True,
            "multimodal_enabled": True, "webhook_secret_configured": bool(getattr(settings, "TELEGRAM_WEBHOOK_SECRET", "")),
            "default_chat_id_configured": bool(getattr(settings, "TELEGRAM_DEFAULT_CHAT_ID", "")),
            "default_email_configured": bool(getattr(settings, "TELEGRAM_DEFAULT_EMAIL", "")),
            "bot": me.get("result"), "subscribers_total": total, "active_subscribers": active,
        }

    async def send_vacation(self, chat_id: Optional[str] = None, package_id: Optional[str] = None, query: Optional[str] = None, also_send_email: bool = False, email: Optional[str] = None) -> Dict[str, Any]:
        target_chat = str(chat_id or getattr(settings, "TELEGRAM_DEFAULT_CHAT_ID", "") or "").strip()
        if not target_chat:
            return {"status": "error", "detail": "chat_id is required when TELEGRAM_DEFAULT_CHAT_ID is unset"}
        pkgs = ([p] if (p := self._get_package_by_id(package_id)) else []) if package_id else (
            await self.search_engine.hybrid_search(query=(q := parse_vacation_query(query or "")).cleaned_query, vibe_tags=q.vibe_tags or None, max_price_ils=q.max_price_ils, shabbat_only=q.shabbat_only, limit=3)
        ).get("results", [])[:3]
        if not pkgs:
            return {"status": "not_found", "chat_id": target_chat, "sent_count": 0, "packages": []}
        sent, email_res = await self._send_cards(target_chat, pkgs), None
        if also_send_email:
            recipient = resolve_recipient_email(target_chat, explicit_email=email)
            email_res = await self.forward_package_to_email(pkgs[0]["package_id"], recipient) if recipient else {"status": "skipped", "detail": "No valid recipient email configured"}
        return {"status": "ok", "chat_id": target_chat, "mode": "live" if self.client.is_configured else "simulated", "sent_count": sent, "packages": [p["package_id"] for p in pkgs], "email_result": email_res}

    async def broadcast_deals(self, limit: int = 3) -> Dict[str, Any]:
        top_limit = max(1, min(10, int(limit)))
        fallback = (await self.search_engine.hybrid_search(query="", limit=top_limit, sort_by="price_asc")).get("results", [])
        targets, total_sent, now = list_active_alert_subscribers(), 0, datetime.now(timezone.utc)
        for cid, max_p, shabbat in targets:
            pkgs = (await self.search_engine.hybrid_search(query="", max_price_ils=max_p, shabbat_only=shabbat, limit=top_limit, sort_by="price_asc")).get("results", [])[:top_limit] or fallback[:top_limit]
            total_sent += await self._send_cards(cid, pkgs, "🔔 <b>עדכון דילים חמים מ-Wanderlust AI:</b>")
            mark_digest_sent(cid, now)
        return {"status": "ok", "mode": "live" if self.client.is_configured else "simulated", "subscribers_targeted": len(targets), "messages_sent": total_sent, "packages_per_subscriber": top_limit}


telegram_bot_service = TelegramVacationBotService()
