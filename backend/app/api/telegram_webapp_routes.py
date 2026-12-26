"""
FastAPI Router for Telegram Mini App (`web_app`) Auth & Morning Briefings.
Mounted under `/api` in `app.main` -> `/api/v1/telegram/*`.
"""
import hmac
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Union

from fastapi import APIRouter, Body, Header, HTTPException, status
from pydantic import AliasChoices, BaseModel, Field

from app.bot import telegram_bot_service
from app.bot.telegram_webapp_bridge import verify_telegram_webapp_init_data
from app.core.config import settings

router = APIRouter(prefix="/v1/telegram", tags=["Telegram WebApp"])
telegram_webapp_router = router


class TelegramWebAppVerifyRequest(BaseModel):
    """Request payload carrying raw Telegram WebApp `initData`."""

    init_data: str = Field(
        default="",
        validation_alias=AliasChoices("init_data", "initData"),
        description="Raw URL-encoded initData string provided by window.Telegram.WebApp.initData.",
    )


class TelegramMorningBriefingsRequest(BaseModel):
    """Optional parameters for triggering the morning briefing broadcast."""

    destination: Optional[str] = Field(
        default=None,
        description="Optional fallback destination override when subscriber has none set.",
    )
    chat_ids: Optional[List[Union[str, int]]] = Field(
        default=None,
        description="Optional explicit subset of Telegram chat IDs to target.",
    )


def _format_ddmmyyyy(epoch_seconds: int) -> str:
    """Format a UTC Unix timestamp using the Israeli DD/MM/YYYY convention."""
    return datetime.fromtimestamp(epoch_seconds, tz=timezone.utc).strftime("%d/%m/%Y")


def _verify_cron_secret(provided_header: Optional[str]) -> None:
    """Enforce X-Telegram-Bot-Api-Secret-Token when TELEGRAM_WEBHOOK_SECRET is configured."""
    expected_secret = (getattr(settings, "TELEGRAM_WEBHOOK_SECRET", "") or "").strip()
    if not expected_secret:
        return
    provided = (provided_header or "").strip()
    if not provided or not hmac.compare_digest(provided, expected_secret):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid Telegram webhook secret token.",
        )


@router.post("/webapp/verify", status_code=status.HTTP_200_OK)
async def verify_webapp_init_data_endpoint(
    payload: TelegramWebAppVerifyRequest = Body(default_factory=TelegramWebAppVerifyRequest),
) -> Dict[str, Any]:
    """Verify Telegram Mini App `initData` via fail-closed HMAC-SHA256 signature validation."""
    result = verify_telegram_webapp_init_data(payload.init_data)
    if not result.get("ok"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=result.get("detail") or "Invalid Telegram WebApp initData.",
        )
    user = result.get("user") or {}
    auth_date = int(result["auth_date"])
    return {
        "status": "ok",
        "verified": True,
        "auth_date": auth_date,
        "auth_date_formatted": _format_ddmmyyyy(auth_date),
        "auth_date_iso": result.get("auth_date_iso"),
        "user": result.get("user"),
        "query_id": result.get("query_id"),
        "chat_type": result.get("chat_type"),
        "start_param": result.get("start_param"),
        "session": {
            "user_id": user.get("id"),
            "username": user.get("username"),
            "first_name": user.get("first_name"),
            "language_code": user.get("language_code"),
            "query_id": result.get("query_id"),
            "chat_type": result.get("chat_type"),
            "chat_instance": result.get("chat_instance"),
            "start_param": result.get("start_param"),
        },
    }


@router.post("/send-morning-briefings", status_code=status.HTTP_200_OK)
async def send_morning_briefings_endpoint(
    payload: Optional[TelegramMorningBriefingsRequest] = Body(default=None),
    x_telegram_bot_api_secret_token: Optional[str] = Header(
        default=None,
        alias="X-Telegram-Bot-Api-Secret-Token",
    ),
) -> Dict[str, Any]:
    """Trigger proactive daily morning briefing broadcast to subscribed Telegram chats."""
    _verify_cron_secret(x_telegram_bot_api_secret_token)
    from app.bot.sos_briefing_handler import send_morning_briefings

    target_chat_ids = [str(cid) for cid in payload.chat_ids] if payload and payload.chat_ids else None
    default_destination = (payload.destination if payload and payload.destination else "רומא")
    return await send_morning_briefings(
        telegram_bot_service.client,
        chat_ids=target_chat_ids,
        default_destination=default_destination,
    )
