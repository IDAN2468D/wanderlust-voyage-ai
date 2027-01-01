"""Register the Telegram webhook on startup when a bot token is configured.

Render injects RENDER_EXTERNAL_URL automatically; TELEGRAM_WEBHOOK_URL may
override it (either the public base URL or the full webhook URL). Registration
is best-effort: failures are logged and never block application startup.
The bot token and webhook secret are never logged.
"""
import logging
import os
from typing import Any, Dict, Optional

from app.bot.telegram_client import TelegramBotClient
from app.core.config import settings

logger = logging.getLogger("telegram_webhook_setup")

WEBHOOK_PATH = "/api/telegram/webhook"


def resolve_webhook_url() -> Optional[str]:
    """Return the full https webhook URL from env, or None if not resolvable."""
    raw = (
        os.getenv("TELEGRAM_WEBHOOK_URL", "")
        or getattr(settings, "TELEGRAM_WEBHOOK_URL", "")
        or os.getenv("RENDER_EXTERNAL_URL", "")
    ).strip().rstrip("/")
    if not raw or not raw.startswith("https://"):
        return None
    if raw.endswith(WEBHOOK_PATH):
        return raw
    return f"{raw}{WEBHOOK_PATH}"


async def ensure_telegram_webhook(
    client: Optional[TelegramBotClient] = None,
) -> Dict[str, Any]:
    """Call setWebhook when token + public URL are present. Never raises."""
    bot = client or TelegramBotClient()
    if not bot.is_configured:
        logger.info("Telegram webhook setup skipped: TELEGRAM_BOT_TOKEN not configured.")
        return {"ok": False, "skipped": True, "reason": "token_not_configured"}
    url = resolve_webhook_url()
    if not url:
        logger.warning(
            "Telegram webhook setup skipped: no https public URL "
            "(set TELEGRAM_WEBHOOK_URL or RENDER_EXTERNAL_URL)."
        )
        return {"ok": False, "skipped": True, "reason": "public_url_missing"}
    secret = (getattr(settings, "TELEGRAM_WEBHOOK_SECRET", "") or "").strip()
    try:
        result = await bot.set_webhook(url, secret_token=secret or None)
    except Exception as exc:  # defensive: startup must not fail on Telegram
        logger.error("Telegram setWebhook raised: %s", exc)
        return {"ok": False, "skipped": False, "error": str(exc)}
    if result.get("ok"):
        logger.info("Telegram webhook registered: %s (secret=%s)", url, bool(secret))
    else:
        logger.warning("Telegram setWebhook failed for %s: %s", url, result.get("error"))
    return {**result, "url": url, "secret_configured": bool(secret)}
