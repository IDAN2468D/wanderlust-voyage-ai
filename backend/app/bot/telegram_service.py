"""
Agent #33 — TelegramVacationBotService (Sprint 12).
Handles Telegram commands, bilingual search via ElasticVacationSearchEngine,
inline email/watch callbacks, DB subscriber persistence, and proactive broadcasts.
"""
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.bot.query_parser import (
    build_package_inline_keyboard, parse_vacation_query,
    render_package_email_html, render_telegram_package_card,
)
from app.bot.subscriber_store import (
    EMAIL_RE, HELP_TEXT_HE, get_subscriber_counts, list_active_alert_subscribers,
    mark_digest_sent, resolve_recipient_email, upsert_subscriber,
)
from app.bot.telegram_client import TelegramBotClient
from app.core.config import settings
from app.services.email_service import email_service
from app.tools.elasticsearch_vacation_tools import get_elastic_search_engine


class TelegramVacationBotService:
    """Core orchestrator for Telegram-to-Email vacation search and alerts."""

    def __init__(self, client: Optional[TelegramBotClient] = None) -> None:
        self.client = client or TelegramBotClient()
        self.search_engine = get_elastic_search_engine()

    def _get_package_by_id(self, package_id: str) -> Optional[Dict[str, Any]]:
        pid = (package_id or "").strip()
        if not pid:
            return None
        doc = self.search_engine._doc_map.get(pid)
        if doc is None:
            doc = next((v for k, v in self.search_engine._doc_map.items() if k.lower() == pid.lower()), None)
        return {k: v for k, v in doc.items() if k != "embedding"} if doc else None

    async def _send_cards(self, chat_id: str, packages: List[Dict[str, Any]], header: Optional[str] = None) -> int:
        if header:
            await self.client.send_message(chat_id, header)
        base_url, sent = settings.effective_frontend_url, 0
        for pkg in packages:
            res = await self.client.send_message(
                chat_id, render_telegram_package_card(pkg), reply_markup=build_package_inline_keyboard(pkg, base_url)
            )
            sent += 1 if res.get("ok") else 0
        return sent

    async def forward_package_to_email(self, package_id: str, to_email: str) -> Dict[str, Any]:
        pkg = self._get_package_by_id(package_id)
        if not pkg:
            return {"status": "not_found", "package_id": package_id, "detail": "Package not found"}
        html_body = render_package_email_html(pkg, settings.effective_frontend_url)
        dest = pkg.get("destination_he") or pkg.get("destination_en") or package_id
        subject = f"✈️ חבילת נופש ל{dest} — Wanderlust Voyage AI"
        res = await email_service.send_email(to_email=to_email, subject=subject, html_content=html_body)
        return {**res, "package_id": pkg["package_id"]}

    async def _handle_callback(self, cb: Dict[str, Any]) -> Dict[str, Any]:
        cb_id, data = str(cb.get("id") or ""), str(cb.get("data") or "")
        from_user = cb.get("from") or {}
        chat_id = str(((cb.get("message") or {}).get("chat") or {}).get("id") or from_user.get("id") or "")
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

    async def handle_update(self, update: Dict[str, Any]) -> Dict[str, Any]:
        if isinstance(update.get("callback_query"), dict):
            return await self._handle_callback(update["callback_query"])
        msg = update.get("message") or update.get("edited_message")
        if not isinstance(msg, dict):
            return {"status": "ignored", "action": "noop"}
        chat_id = str((msg.get("chat") or {}).get("id") or "")
        text = str(msg.get("text") or "").strip()
        username = (msg.get("from") or {}).get("username")
        if not chat_id or not text:
            return {"status": "ignored", "action": "empty_message"}
        upsert_subscriber(chat_id, username=username)
        cmd = text.split()[0].split("@")[0].lower()

        if cmd in ("/start", "/help"):
            await self.client.send_message(chat_id, HELP_TEXT_HE)
            return {"status": "ok", "action": "help", "chat_id": chat_id}
        if cmd == "/setemail":
            candidate = text.split(maxsplit=1)[1].strip() if len(text.split()) > 1 else ""
            if not EMAIL_RE.match(candidate):
                await self.client.send_message(chat_id, "❌ כתובת מייל לא תקינה. דוגמה: <code>/setemail travel@example.com</code>")
                return {"status": "invalid_email", "action": "setemail", "chat_id": chat_id}
            upsert_subscriber(chat_id, username=username, email=candidate)
            await self.client.send_message(chat_id, f"✅ כתובת המייל <code>{candidate}</code> נשמרה בהצלחה!")
            return {"status": "ok", "action": "setemail", "chat_id": chat_id, "email": candidate}
        if cmd == "/alerts":
            arg = text.split(maxsplit=1)[1].strip().lower() if len(text.split()) > 1 else ""
            if arg not in ("on", "off"):
                await self.client.send_message(chat_id, "🔔 שימוש: <code>/alerts on</code> או <code>/alerts off</code>")
                return {"status": "invalid_arg", "action": "alerts", "chat_id": chat_id}
            enabled = arg == "on"
            upsert_subscriber(chat_id, username=username, alerts_enabled=enabled)
            await self.client.send_message(chat_id, f"התראות הדילים {'הופעלו 🔔' if enabled else 'כובו 🔕'}.")
            return {"status": "ok", "action": "alerts", "chat_id": chat_id, "alerts_enabled": enabled}
        if cmd == "/deals":
            pkgs = (await self.search_engine.hybrid_search(query="", limit=3, sort_by="price_asc")).get("results", [])[:3]
            sent = await self._send_cards(chat_id, pkgs, "🔥 <b>3 הדילים החמים ביותר כרגע:</b>")
            return {"status": "ok", "action": "deals", "chat_id": chat_id, "sent_count": sent, "packages": [p["package_id"] for p in pkgs]}

        raw_q = text.split(maxsplit=1)[1].strip() if cmd == "/search" and len(text.split()) > 1 else ("" if cmd == "/search" else text)
        parsed = parse_vacation_query(raw_q)
        if parsed.max_price_ils is not None or parsed.shabbat_only:
            upsert_subscriber(chat_id, max_price_ils=parsed.max_price_ils, shabbat_only=parsed.shabbat_only)
        res = await self.search_engine.hybrid_search(
            query=parsed.cleaned_query, vibe_tags=parsed.vibe_tags or None,
            max_price_ils=parsed.max_price_ils, shabbat_only=parsed.shabbat_only, limit=3,
        )
        pkgs = res.get("results", [])[:3]
        if not pkgs:
            await self.client.send_message(chat_id, "🔍 לא נמצאו חבילות תואמות. נסו להרחיב את התקציב או לכתוב יעד אחר.")
        sent = await self._send_cards(chat_id, pkgs) if pkgs else 0
        return {"status": "ok", "action": "search", "chat_id": chat_id, "parsed": parsed.to_dict(), "sent_count": sent, "packages": [p["package_id"] for p in pkgs]}

    async def get_status(self) -> Dict[str, Any]:
        me = await self.client.get_me()
        total, active = get_subscriber_counts()
        return {
            "status": "READY", "agent": "TelegramVacationRelayAgent (#33)",
            "configured": self.client.is_configured,
            "mode": "live" if self.client.is_configured else "simulated",
            "webhook_secret_configured": bool(getattr(settings, "TELEGRAM_WEBHOOK_SECRET", "")),
            "default_chat_id_configured": bool(getattr(settings, "TELEGRAM_DEFAULT_CHAT_ID", "")),
            "default_email_configured": bool(getattr(settings, "TELEGRAM_DEFAULT_EMAIL", "")),
            "bot": me.get("result"), "subscribers_total": total, "active_subscribers": active,
        }

    async def send_vacation(
        self, chat_id: Optional[str] = None, package_id: Optional[str] = None,
        query: Optional[str] = None, also_send_email: bool = False, email: Optional[str] = None,
    ) -> Dict[str, Any]:
        target_chat = str(chat_id or getattr(settings, "TELEGRAM_DEFAULT_CHAT_ID", "") or "").strip()
        if not target_chat:
            return {"status": "error", "detail": "chat_id is required when TELEGRAM_DEFAULT_CHAT_ID is unset"}
        if package_id:
            pkg = self._get_package_by_id(package_id)
            pkgs = [pkg] if pkg else []
        else:
            parsed = parse_vacation_query(query or "")
            pkgs = (await self.search_engine.hybrid_search(
                query=parsed.cleaned_query, vibe_tags=parsed.vibe_tags or None,
                max_price_ils=parsed.max_price_ils, shabbat_only=parsed.shabbat_only, limit=3,
            )).get("results", [])[:3]
        if not pkgs:
            return {"status": "not_found", "chat_id": target_chat, "sent_count": 0, "packages": []}
        sent = await self._send_cards(target_chat, pkgs)
        email_res: Optional[Dict[str, Any]] = None
        if also_send_email:
            recipient = resolve_recipient_email(target_chat, explicit_email=email)
            email_res = await self.forward_package_to_email(pkgs[0]["package_id"], recipient) if recipient else {"status": "skipped", "detail": "No valid recipient email configured"}
        return {"status": "ok", "chat_id": target_chat, "mode": "live" if self.client.is_configured else "simulated", "sent_count": sent, "packages": [p["package_id"] for p in pkgs], "email_result": email_res}

    async def broadcast_deals(self, limit: int = 3) -> Dict[str, Any]:
        top_limit = max(1, min(10, int(limit)))
        fallback = (await self.search_engine.hybrid_search(query="", limit=top_limit, sort_by="price_asc")).get("results", [])
        targets = list_active_alert_subscribers()
        total_sent, now = 0, datetime.now(timezone.utc)
        for cid, max_p, shabbat in targets:
            res = await self.search_engine.hybrid_search(query="", max_price_ils=max_p, shabbat_only=shabbat, limit=top_limit, sort_by="price_asc")
            pkgs = res.get("results", [])[:top_limit] or fallback[:top_limit]
            total_sent += await self._send_cards(cid, pkgs, "🔔 <b>עדכון דילים חמים מ-Wanderlust AI:</b>")
            mark_digest_sent(cid, now)
        return {"status": "ok", "mode": "live" if self.client.is_configured else "simulated", "subscribers_targeted": len(targets), "messages_sent": total_sent, "packages_per_subscriber": top_limit}


telegram_bot_service = TelegramVacationBotService()
