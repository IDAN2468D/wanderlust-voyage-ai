"""
Async Telegram Bot API Client built directly on httpx.AsyncClient.
Automatically runs in offline Simulation Mode when TELEGRAM_BOT_TOKEN is unset
or a placeholder, so CI/pytest and local dev succeed without external network calls.
"""
import json
import logging
import re
import uuid
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import settings

logger = logging.getLogger("telegram_client")
logging.getLogger("httpx").setLevel(logging.WARNING)
TELEGRAM_API_BASE = "https://api.telegram.org"

_PLACEHOLDER_MARKERS = ("your_bot_token", "your-telegram-token", "changeme", "placeholder", "example")


_TAG_TOKEN_RE = re.compile(r"(<[^>]+>|&[a-zA-Z0-9#]+;)")


def _truncate_html_caption(caption: Optional[str], max_len: int = 1024) -> Optional[str]:
    """Truncate Telegram HTML captions strictly <= max_len without breaking tags or entities."""
    if not caption or len(caption) <= max_len:
        return caption

    def _safe_cut(limit: int) -> str:
        cut = caption[: max(0, limit)]
        last_lt, last_gt = cut.rfind("<"), cut.rfind(">")
        if last_lt > last_gt:
            cut = cut[:last_lt]
        last_amp, last_semi = cut.rfind("&"), cut.rfind(";")
        if last_amp > last_semi and len(cut) - last_amp <= 10:
            cut = cut[:last_amp]
        return cut

    def _closing_for(snippet: str) -> str:
        open_tags: List[str] = []
        for tok in _TAG_TOKEN_RE.findall(snippet):
            if tok.startswith("</"):
                name = tok[2:-1].strip().split()[0].lower() if len(tok) > 3 else ""
                for idx in range(len(open_tags) - 1, -1, -1):
                    if open_tags[idx] == name:
                        open_tags.pop(idx)
                        break
            elif tok.startswith("<") and not tok.endswith("/>"):
                name = tok[1:-1].strip().split()[0].lower() if len(tok) > 2 else ""
                if name in ("b", "i", "u", "s", "code", "pre", "blockquote", "tg-spoiler"):
                    open_tags.append(name)
        return "".join(f"</{tag}>" for tag in reversed(open_tags))

    budget = max_len
    for _ in range(8):
        cut = _safe_cut(budget)
        closing = _closing_for(cut)
        if len(cut) + len(closing) <= max_len:
            return cut + closing
        budget -= len(closing)
    return _safe_cut(max_len // 2)


class TelegramBotClient:
    """Lightweight async Telegram Bot API wrapper with deterministic simulation mode."""

    def __init__(self, token: Optional[str] = None, timeout: float = 15.0) -> None:
        self._token_override = token
        self._timeout = timeout
        self.simulated_messages: List[Dict[str, Any]] = []
        self.simulated_callbacks: List[Dict[str, Any]] = []
        self.simulated_actions: List[Dict[str, Any]] = []
        self.simulated_voices: List[Dict[str, Any]] = []

    @property
    def token(self) -> str:
        raw = self._token_override if self._token_override is not None else getattr(settings, "TELEGRAM_BOT_TOKEN", "")
        return (raw or "").strip()

    @property
    def is_configured(self) -> bool:
        tok = self.token
        if not tok or ":" not in tok:
            return False
        low = tok.lower()
        return not any(marker in low for marker in _PLACEHOLDER_MARKERS)

    def _endpoint(self, method: str) -> str:
        return f"{TELEGRAM_API_BASE}/bot{self.token}/{method}"

    async def _post(self, method: str, payload: Dict[str, Any], timeout: Optional[float] = None) -> Dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=timeout or self._timeout) as client:
                resp = await client.post(self._endpoint(method), json=payload)
                data = resp.json() if resp.content else {}
                if resp.status_code == 200 and data.get("ok"):
                    return {"ok": True, "mode": "live", "result": data.get("result")}
                logger.warning("Telegram API %s failed (%s): %s", method, resp.status_code, data)
                return {"ok": False, "mode": "live", "status_code": resp.status_code,
                        "error": data.get("description") or resp.text}
        except Exception as exc:
            logger.error("Telegram API %s exception: %s", method, exc)
            return {"ok": False, "mode": "live", "error": str(exc)}

    async def get_me(self) -> Dict[str, Any]:
        if not self.is_configured:
            return {"ok": True, "mode": "simulated", "result": {
                "id": 999000111, "is_bot": True,
                "first_name": "Wanderlust Voyage AI Bot", "username": "wanderlust_voyage_sim_bot",
            }}
        return await self._post("getMe", {})

    async def set_webhook(
        self, url: str, secret_token: Optional[str] = None
    ) -> Dict[str, Any]:
        """Register the Bot API webhook (drops pending updates from polling)."""
        payload: Dict[str, Any] = {"url": url, "drop_pending_updates": True}
        if secret_token:
            payload["secret_token"] = secret_token
        if not self.is_configured:
            record = {"url": url, "secret_configured": bool(secret_token)}
            self.simulated_actions.append({"method": "setWebhook", **record})
            return {"ok": True, "mode": "simulated", "result": True}
        return await self._post("setWebhook", payload)

    async def send_message(
        self, chat_id: str | int, text: str, reply_markup: Optional[Dict[str, Any]] = None, parse_mode: str = "HTML"
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "chat_id": str(chat_id), "text": text, "parse_mode": parse_mode, "disable_web_page_preview": True,
        }
        if reply_markup:
            payload["reply_markup"] = reply_markup
        if not self.is_configured:
            record = {
                "message_id": int(uuid.uuid4().int % 10_000_000), "chat_id": str(chat_id),
                "text": text, "parse_mode": parse_mode, "reply_markup": reply_markup,
            }
            self.simulated_messages.append(record)
            logger.info("[SIMULATED TELEGRAM] sendMessage chat_id=%s len=%d", chat_id, len(text))
            return {"ok": True, "mode": "simulated", "result": record}
        return await self._post("sendMessage", payload)

    async def answer_callback_query(
        self, callback_query_id: str, text: Optional[str] = None, show_alert: bool = False
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"callback_query_id": callback_query_id, "show_alert": show_alert}
        if text:
            payload["text"] = text[:200]
        if not self.is_configured:
            record = {"callback_query_id": callback_query_id, "text": text, "show_alert": show_alert}
            self.simulated_callbacks.append(record)
            logger.info("[SIMULATED TELEGRAM] answerCallbackQuery id=%s", callback_query_id)
            return {"ok": True, "mode": "simulated", "result": record}
        return await self._post("answerCallbackQuery", payload)

    async def get_updates(self, offset: Optional[int] = None, timeout: int = 25) -> List[Dict[str, Any]]:
        if not self.is_configured:
            return []
        payload: Dict[str, Any] = {"timeout": max(0, int(timeout)), "allowed_updates": ["message", "callback_query"]}
        if offset is not None:
            payload["offset"] = int(offset)
        res = await self._post("getUpdates", payload, timeout=float(timeout) + 10.0)
        return res["result"] if res.get("ok") and isinstance(res.get("result"), list) else []

    async def send_chat_action(self, chat_id: str | int, action: str = "typing") -> Dict[str, Any]:
        payload = {"chat_id": str(chat_id), "action": action}
        if not self.is_configured:
            self.simulated_actions.append(payload)
            logger.info("[SIMULATED TELEGRAM] sendChatAction chat_id=%s action=%s", chat_id, action)
            return {"ok": True, "mode": "simulated", "result": payload}
        return await self._post("sendChatAction", payload)

    async def edit_message_text(
        self,
        chat_id: str | int,
        message_id: int,
        text: str,
        reply_markup: Optional[Dict[str, Any]] = None,
        parse_mode: str = "HTML",
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "chat_id": str(chat_id), "message_id": int(message_id),
            "text": text, "parse_mode": parse_mode, "disable_web_page_preview": True,
        }
        if reply_markup is not None:
            payload["reply_markup"] = reply_markup
        if not self.is_configured:
            record = {
                "message_id": int(message_id), "chat_id": str(chat_id),
                "text": text, "parse_mode": parse_mode, "reply_markup": reply_markup,
            }
            for idx, msg in enumerate(self.simulated_messages):
                if msg.get("chat_id") == str(chat_id) and msg.get("message_id") == int(message_id):
                    self.simulated_messages[idx] = record
                    break
            else:
                self.simulated_messages.append(record)
            logger.info("[SIMULATED TELEGRAM] editMessageText chat_id=%s msg_id=%s", chat_id, message_id)
            return {"ok": True, "mode": "simulated", "result": record}
        return await self._post("editMessageText", payload)

    async def send_message_draft(
        self, chat_id: str | int, draft_id: int, text: str, parse_mode: str = "HTML"
    ) -> Dict[str, Any]:
        payload = {"chat_id": str(chat_id), "draft_id": int(draft_id), "text": text, "parse_mode": parse_mode}
        if not self.is_configured:
            self.simulated_actions.append({"action": "sendMessageDraft", **payload})
            logger.info("[SIMULATED TELEGRAM] sendMessageDraft chat_id=%s draft_id=%s", chat_id, draft_id)
            return {"ok": True, "mode": "simulated", "result": payload}
        res = await self._post("sendMessageDraft", payload)
        if not res.get("ok"):
            return await self.edit_message_text(chat_id, int(draft_id), text, parse_mode=parse_mode)
        return res

    async def get_file(self, file_id: str) -> Dict[str, Any]:
        if not self.is_configured:
            return {"ok": True, "mode": "simulated", "result": {"file_id": file_id, "file_path": f"sim/{file_id}.bin"}}
        return await self._post("getFile", {"file_id": file_id})

    async def download_file_bytes(self, file_path: str) -> bytes:
        if not self.is_configured:
            return b"SIMULATED_MEDIA_BYTES"
        url = f"{TELEGRAM_API_BASE}/file/bot{self.token}/{file_path.lstrip('/')}"
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                resp = await client.get(url)
                return resp.content if resp.status_code == 200 else b""
        except Exception as exc:
            logger.error("Telegram file download exception: %s", exc)
            return b""

    async def send_document(
        self, chat_id: str | int, filename: str, content: bytes, caption: Optional[str] = None, parse_mode: str = "HTML"
    ) -> Dict[str, Any]:
        if not self.is_configured:
            rec = {
                "message_id": int(uuid.uuid4().int % 10_000_000), "chat_id": str(chat_id), "document": True,
                "filename": filename, "size": len(content), "content": content, "caption": caption, "parse_mode": parse_mode,
            }
            self.simulated_messages.append(rec)
            logger.info("[SIMULATED TELEGRAM] sendDocument chat_id=%s file=%s size=%d", chat_id, filename, len(content))
            return {"ok": True, "mode": "simulated", "result": rec}
        data: Dict[str, Any] = {"chat_id": str(chat_id), "parse_mode": parse_mode}
        if caption:
            data["caption"] = caption
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                resp = await client.post(self._endpoint("sendDocument"), data=data, files={"document": (filename, content, "text/calendar")})
                body = resp.json() if resp.content else {}
                if resp.status_code == 200 and body.get("ok"):
                    return {"ok": True, "mode": "live", "result": body.get("result")}
                return {"ok": False, "mode": "live", "status_code": resp.status_code, "error": body.get("description") or resp.text}
        except Exception as exc:
            logger.error("Telegram API sendDocument exception: %s", exc)
            return {"ok": False, "mode": "live", "error": str(exc)}

    async def send_poll(
        self,
        chat_id: str | int,
        question: str,
        options: List[str],
        is_anonymous: bool = False,
        allows_multiple_answers: bool = False,
    ) -> Dict[str, Any]:
        """Send a native Telegram poll (non-anonymous by default for group voting)."""
        clean_options = [str(opt).strip()[:100] for opt in options if str(opt).strip()][:10]
        if len(clean_options) < 2:
            return {
                "ok": False,
                "mode": "live" if self.is_configured else "simulated",
                "error": "Telegram poll requires at least 2 options",
            }
        payload: Dict[str, Any] = {
            "chat_id": str(chat_id),
            "question": str(question).strip()[:300],
            "options": clean_options,
            "is_anonymous": bool(is_anonymous),
            "allows_multiple_answers": bool(allows_multiple_answers),
        }
        if not self.is_configured:
            record = {
                "message_id": int(uuid.uuid4().int % 10_000_000),
                "poll_id": f"sim_poll_{uuid.uuid4().hex[:10]}",
                "poll": True,
                **payload,
            }
            self.simulated_messages.append(record)
            logger.info("[SIMULATED TELEGRAM] sendPoll chat_id=%s opts=%d", chat_id, len(clean_options))
            return {"ok": True, "mode": "simulated", "result": record}
        return await self._post("sendPoll", payload)

    async def send_voice(
        self,
        chat_id: str | int,
        voice_bytes: bytes,
        filename: str = "voice.ogg",
        caption: Optional[str] = None,
        duration: Optional[int] = None,
        reply_markup: Optional[Dict[str, Any]] = None,
        parse_mode: str = "HTML",
    ) -> Dict[str, Any]:
        """Send a native Telegram voice bubble (OGG/Opus) via multipart POST /sendVoice."""
        mode = "live" if self.is_configured else "simulated"
        if not voice_bytes or len(voice_bytes) > 2 * 1024 * 1024:
            return {"ok": False, "mode": mode, "error": "Voice payload must be between 1 byte and 2 MB"}
        safe_caption = _truncate_html_caption(caption, 1024) if parse_mode == "HTML" else (caption[:1024] if caption else None)
        safe_duration = max(1, min(60, int(duration))) if duration is not None else None
        if not self.is_configured:
            record = {
                "message_id": int(uuid.uuid4().int % 10_000_000),
                "chat_id": str(chat_id),
                "voice": True,
                "filename": filename,
                "size_bytes": len(voice_bytes),
                "caption": safe_caption,
                "duration": safe_duration,
                "parse_mode": parse_mode,
                "reply_markup": reply_markup,
            }
            self.simulated_voices.append(record)
            logger.info("[SIMULATED TELEGRAM] sendVoice chat_id=%s size=%d dur=%s", chat_id, len(voice_bytes), safe_duration)
            return {"ok": True, "mode": "simulated", "result": record}
        data: Dict[str, Any] = {"chat_id": str(chat_id), "parse_mode": parse_mode}
        if safe_caption:
            data["caption"] = safe_caption
        if safe_duration is not None:
            data["duration"] = str(safe_duration)
        if reply_markup:
            data["reply_markup"] = json.dumps(reply_markup, ensure_ascii=False)
        is_mp3 = filename.lower().endswith(".mp3") or voice_bytes.startswith((b"ID3", b"\xff\xf3", b"\xff\xfb", b"\xff\xf2"))
        endpoint = "sendAudio" if is_mp3 else "sendVoice"
        field = "audio" if is_mp3 else "voice"
        mime = "audio/mpeg" if is_mp3 else "audio/ogg"
        if is_mp3:
            data["title"] = "Wanderlust Voice"
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                resp = await client.post(
                    self._endpoint(endpoint),
                    data=data,
                    files={field: (filename, voice_bytes, mime)},
                )
                body = resp.json() if resp.content else {}
                if resp.status_code == 200 and body.get("ok"):
                    return {"ok": True, "mode": "live", "result": body.get("result")}
                return {"ok": False, "mode": "live", "status_code": resp.status_code, "error": body.get("description") or resp.text}
        except Exception as exc:
            logger.error("Telegram API %s exception: %s", endpoint, exc)
            return {"ok": False, "mode": "live", "error": str(exc)}

    async def send_video(
        self,
        chat_id: str | int,
        video_bytes: bytes,
        filename: str = "city_tour.mp4",
        caption: Optional[str] = None,
        duration: Optional[int] = None,
        supports_streaming: bool = True,
        parse_mode: str = "HTML",
    ) -> Dict[str, Any]:
        """Send an MP4 video (<= 50 MB) via multipart POST /sendVideo."""
        mode = "live" if self.is_configured else "simulated"
        if not video_bytes or len(video_bytes) > 50 * 1024 * 1024:
            return {"ok": False, "mode": mode, "error": "Video payload must be between 1 byte and 50 MB"}
        safe_caption = caption[:1024] if caption else None
        safe_duration = max(1, int(duration)) if duration is not None else None
        if not self.is_configured:
            record = {
                "message_id": int(uuid.uuid4().int % 10_000_000),
                "chat_id": str(chat_id),
                "video": True,
                "filename": filename,
                "size_bytes": len(video_bytes),
                "caption": safe_caption,
                "duration": safe_duration,
                "supports_streaming": bool(supports_streaming),
                "parse_mode": parse_mode,
            }
            self.simulated_messages.append(record)
            logger.info("[SIMULATED TELEGRAM] sendVideo chat_id=%s file=%s size=%d", chat_id, filename, len(video_bytes))
            return {"ok": True, "mode": "simulated", "result": record}
        data: Dict[str, Any] = {
            "chat_id": str(chat_id),
            "parse_mode": parse_mode,
            "supports_streaming": "true" if supports_streaming else "false",
        }
        if safe_caption:
            data["caption"] = safe_caption
        if safe_duration is not None:
            data["duration"] = str(safe_duration)
        try:
            async with httpx.AsyncClient(timeout=max(self._timeout, 60.0)) as client:
                resp = await client.post(
                    self._endpoint("sendVideo"),
                    data=data,
                    files={"video": (filename, video_bytes, "video/mp4")},
                )
                body = resp.json() if resp.content else {}
                if resp.status_code == 200 and body.get("ok"):
                    return {"ok": True, "mode": "live", "result": body.get("result")}
                return {"ok": False, "mode": "live", "status_code": resp.status_code, "error": body.get("description") or resp.text}
        except Exception as exc:
            logger.error("Telegram API sendVideo exception: %s", exc)
            return {"ok": False, "mode": "live", "error": str(exc)}

    @staticmethod
    def build_webapp_inline_button(text: str, url: str) -> Dict[str, Any]:
        """Build a Telegram inline keyboard button that opens a Mini App (web_app)."""
        return {"text": str(text), "web_app": {"url": str(url).strip()}}
