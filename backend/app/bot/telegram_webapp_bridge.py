"""
Telegram Mini App (`web_app`) Bridge & HMAC-SHA256 `initData` Verifier.
Implements Telegram's official WebApp authentication algorithm strictly fail-closed:
  secret_key = HMAC_SHA256(key=b"WebAppData", msg=bot_token.encode("utf-8"))
  computed   = HMAC_SHA256(key=secret_key, msg=data_check_string.encode("utf-8")).hexdigest()
"""
import hashlib
import hmac
import json
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qsl

from app.core.config import settings

DEFAULT_MAX_AUTH_AGE_SECONDS = 86400  # 24 hours
DEFAULT_MAX_FUTURE_SKEW_SECONDS = 300  # 5 minutes
_HEX_CHARS = frozenset("0123456789abcdef")
_SAFE_USER_FIELDS = (
    "id",
    "first_name",
    "last_name",
    "username",
    "language_code",
    "is_premium",
    "photo_url",
)


def _fail(code: str, detail: str) -> Dict[str, Any]:
    """Return a standardized fail-closed verification error payload."""
    return {
        "ok": False,
        "error": code,
        "detail": detail,
        "auth_date": None,
        "user": None,
    }


def _resolve_bot_token(bot_token: Optional[str]) -> str:
    """Resolve explicit bot token or fall back to runtime settings.TELEGRAM_BOT_TOKEN."""
    raw = bot_token if bot_token is not None else getattr(settings, "TELEGRAM_BOT_TOKEN", "")
    return (raw or "").strip()


def _parse_init_data_pairs(raw_init_data: str) -> Optional[Dict[str, str]]:
    """Parse URL-encoded initData into a unique key->value dict; return None on duplicate keys."""
    pairs: List[tuple[str, str]] = parse_qsl(raw_init_data, keep_blank_values=True, strict_parsing=False)
    if not pairs:
        return None
    parsed: Dict[str, str] = {}
    for key, value in pairs:
        if not key or key in parsed:
            return None
        parsed[key] = value
    return parsed


def _parse_user_json(raw_user: Optional[str]) -> tuple[bool, Optional[Dict[str, Any]]]:
    """Safely parse optional Telegram WebApp `user` JSON payload."""
    if raw_user is None or raw_user == "":
        return True, None
    try:
        decoded = json.loads(raw_user)
    except (TypeError, ValueError):
        return False, None
    if not isinstance(decoded, dict):
        return False, None
    summary = {k: decoded[k] for k in _SAFE_USER_FIELDS if k in decoded}
    return True, summary


def compute_webapp_data_hash(data_check_string: str, bot_token: str) -> str:
    """Compute Telegram's official WebAppData HMAC-SHA256 hex digest."""
    secret_key = hmac.new(b"WebAppData", bot_token.encode("utf-8"), hashlib.sha256).digest()
    return hmac.new(secret_key, data_check_string.encode("utf-8"), hashlib.sha256).hexdigest()


def verify_telegram_webapp_init_data(
    init_data: Optional[str],
    bot_token: Optional[str] = None,
    max_age_seconds: int = DEFAULT_MAX_AUTH_AGE_SECONDS,
    now_ts: Optional[int] = None,
    max_future_skew_seconds: int = DEFAULT_MAX_FUTURE_SKEW_SECONDS,
) -> Dict[str, Any]:
    """
    Validate raw Telegram WebApp `initData` using fail-closed HMAC-SHA256 verification.

    Rejects missing bot token, empty initData, duplicate keys, missing/malformed hash,
    missing/invalid/expired/future-skewed auth_date, invalid user JSON, or signature mismatch.
    """
    token = _resolve_bot_token(bot_token)
    if not token:
        return _fail("missing_bot_token", "Telegram bot token is not configured.")

    raw = (init_data or "").strip()
    if not raw:
        return _fail("empty_init_data", "Missing Telegram WebApp initData.")

    params = _parse_init_data_pairs(raw)
    if not params:
        return _fail("malformed_init_data", "Malformed or duplicate keys in initData.")

    provided_hash = (params.pop("hash", "") or "").strip().lower()
    if len(provided_hash) != 64 or not all(ch in _HEX_CHARS for ch in provided_hash):
        return _fail("missing_or_invalid_hash", "Missing or malformed HMAC hash in initData.")

    data_check_string = "\n".join(f"{k}={params[k]}" for k in sorted(params.keys()))
    expected_hash = compute_webapp_data_hash(data_check_string, token)
    if not hmac.compare_digest(expected_hash, provided_hash):
        return _fail("invalid_signature", "Telegram WebApp initData signature verification failed.")

    raw_auth_date = (params.get("auth_date") or "").strip()
    if not raw_auth_date:
        return _fail("missing_auth_date", "Missing auth_date in initData.")
    try:
        auth_date = int(raw_auth_date)
    except ValueError:
        return _fail("invalid_auth_date", "Invalid auth_date timestamp in initData.")
    if auth_date <= 0:
        return _fail("invalid_auth_date", "Non-positive auth_date timestamp in initData.")

    current_ts = int(now_ts if now_ts is not None else time.time())
    age = current_ts - auth_date
    if age > max(0, int(max_age_seconds)):
        return _fail("expired_auth_date", "Telegram WebApp initData has expired.")
    if age < -max(0, int(max_future_skew_seconds)):
        return _fail("future_auth_date", "Telegram WebApp initData auth_date is in the future.")

    user_ok, user_summary = _parse_user_json(params.get("user"))
    if not user_ok:
        return _fail("invalid_user_json", "Invalid user JSON payload in initData.")

    return {
        "ok": True,
        "error": None,
        "detail": "ok",
        "auth_date": auth_date,
        "auth_date_iso": datetime.fromtimestamp(auth_date, tz=timezone.utc).isoformat(),
        "user": user_summary,
        "query_id": params.get("query_id"),
        "chat_type": params.get("chat_type"),
        "chat_instance": params.get("chat_instance"),
        "start_param": params.get("start_param"),
    }


def build_webapp_button(text: str, url: str) -> Dict[str, Any]:
    """Build a Telegram InlineKeyboardButton launching a Mini App (`web_app`)."""
    clean_text = (text or "").strip()
    clean_url = (url or "").strip()
    if not clean_text:
        raise ValueError("WebApp button text must be non-empty.")
    if not clean_url.startswith(("https://", "http://")):
        raise ValueError("WebApp button URL must start with https:// or http://.")
    return {"text": clean_text, "web_app": {"url": clean_url}}


def build_webapp_keyboard(text: str, url: str) -> Dict[str, Any]:
    """Wrap a single Mini App button inside a Telegram inline_keyboard reply_markup."""
    return {"inline_keyboard": [[build_webapp_button(text, url)]]}
