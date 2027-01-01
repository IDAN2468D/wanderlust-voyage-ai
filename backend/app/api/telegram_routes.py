"""
FastAPI Router for Sprint 12-13 — Telegram-to-Swarm Concierge, Multimodal & HITL (Agent #33).
Mounted under `/api` in `app.main` -> `/api/telegram/*`.
"""
import asyncio
import hmac
import logging
from typing import Any, Dict, Literal, Optional, Union

from fastapi import APIRouter, Body, Header, HTTPException, status
from pydantic import BaseModel, Field, field_validator

from app.bot import telegram_bot_service
from app.core.config import settings

logger = logging.getLogger("telegram_routes")
router = APIRouter(prefix="/telegram", tags=["Telegram Vacation Bot"])
# Long handlers (e.g. /hoteltwin render) must not hold the webhook open:
# Telegram times out and RETRIES the update, spawning duplicate work.
_seen_update_ids: set[int] = set()
_background_tasks: set[asyncio.Task] = set()
telegram_router = router


class TelegramSendVacationRequest(BaseModel):
    """Request payload for sending vacation cards (and optional email) to a Telegram chat."""

    chat_id: Optional[Union[str, int]] = Field(
        default=None,
        description="Target Telegram chat ID; falls back to TELEGRAM_DEFAULT_CHAT_ID when omitted.",
    )
    package_id: Optional[str] = Field(
        default=None,
        description="Optional specific catalog package_id to dispatch.",
    )
    query: Optional[str] = Field(
        default=None,
        description="Optional Hebrew/English vacation search query when package_id is omitted.",
    )
    also_send_email: bool = Field(
        default=False,
        description="When True, also dispatches the top matched package as an RTL HTML email.",
    )
    email: Optional[str] = Field(
        default=None,
        description="Optional explicit recipient email override when also_send_email is True.",
    )

    @field_validator("chat_id", mode="before")
    @classmethod
    def _coerce_chat_id(cls, value: Any) -> Optional[str]:
        if value is None:
            return None
        coerced = str(value).strip()
        return coerced or None


class TelegramBroadcastRequest(BaseModel):
    """Optional request payload for triggering a proactive hot-deals broadcast."""

    limit: int = Field(
        default=3,
        ge=1,
        le=10,
        description="Maximum number of vacation deal cards to send per active subscriber.",
    )


class TelegramHitlPushRequest(BaseModel):
    """Request payload for pushing a HITL approval card to a Telegram chat."""

    chat_id: Union[str, int] = Field(..., description="Target Telegram chat ID.")
    action_type: Literal["acp_checkout", "replan_day", "price_guard_claim"] = Field(
        ...,
        description="Autonomous action category requiring human-in-the-loop approval.",
    )
    summary_he: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="Hebrew summary shown to the traveler on the approval card.",
    )
    payload: Dict[str, Any] = Field(
        default_factory=dict,
        description="Structured action parameters persisted with PendingActionModel.",
    )

    @field_validator("chat_id", mode="before")
    @classmethod
    def _coerce_hitl_chat_id(cls, value: Any) -> str:
        coerced = str(value).strip() if value is not None else ""
        if not coerced:
            raise ValueError("chat_id must be a non-empty Telegram chat ID")
        return coerced


@router.get("/status", status_code=status.HTTP_200_OK)
async def telegram_status_endpoint() -> Dict[str, Any]:
    """Health check, live/simulated bot connection status, and active subscriber counts."""
    status_data = await telegram_bot_service.get_status()
    return {
        **status_data,
        "swarm_bridge_ready": True,
        "multimodal_enabled": True,
    }


@router.post("/webhook", status_code=status.HTTP_200_OK)
async def telegram_webhook_endpoint(
    payload: Dict[str, Any] = Body(...),
    x_telegram_bot_api_secret_token: Optional[str] = Header(
        default=None,
        alias="X-Telegram-Bot-Api-Secret-Token",
    ),
) -> Dict[str, Any]:
    """Receive Telegram Bot API Update webhooks with optional secret-token verification."""
    expected_secret = (getattr(settings, "TELEGRAM_WEBHOOK_SECRET", "") or "").strip()
    if expected_secret:
        provided = (x_telegram_bot_api_secret_token or "").strip()
        if not provided or not hmac.compare_digest(provided, expected_secret):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid Telegram webhook secret token.",
            )
    update_id = payload.get("update_id")
    if isinstance(update_id, int):
        if update_id in _seen_update_ids:
            return {"ok": True, "duplicate": True}
        _seen_update_ids.add(update_id)
        if len(_seen_update_ids) > 500:
            _seen_update_ids.clear()
            _seen_update_ids.add(update_id)

    # Only long-running commands go to background; fast commands stay
    # synchronous so their result/side effects are immediate.
    text = str((payload.get("message") or {}).get("text") or "")
    if not text.strip().lower().startswith("/hoteltwin"):
        return await telegram_bot_service.handle_update(payload)

    async def _run() -> None:
        try:
            await telegram_bot_service.handle_update(payload)
        except Exception:  # noqa: BLE001 - background: log, never crash webhook
            logger.exception("telegram update handling failed")

    task = asyncio.create_task(_run())
    _background_tasks.add(task)
    task.add_done_callback(_background_tasks.discard)
    return {"ok": True}


@router.post("/send-vacation", status_code=status.HTTP_200_OK)
async def telegram_send_vacation_endpoint(
    payload: TelegramSendVacationRequest,
) -> Dict[str, Any]:
    """Push a specific vacation package or search results to Telegram (and optionally email)."""
    result = await telegram_bot_service.send_vacation(
        chat_id=payload.chat_id,
        package_id=payload.package_id,
        query=payload.query,
        also_send_email=payload.also_send_email,
        email=payload.email,
    )
    if result.get("status") == "error":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result.get("detail", "Failed to send vacation package."),
        )
    return result


@router.post("/broadcast-deals", status_code=status.HTTP_200_OK)
async def telegram_broadcast_deals_endpoint(
    payload: Optional[TelegramBroadcastRequest] = Body(default=None),
) -> Dict[str, Any]:
    """Trigger proactive vacation deals broadcast to all subscribers with alerts_enabled=True."""
    limit = payload.limit if payload is not None else 3
    return await telegram_bot_service.broadcast_deals(limit=limit)


@router.post("/hitl-push", status_code=status.HTTP_200_OK)
async def telegram_hitl_push_endpoint(
    payload: TelegramHitlPushRequest,
) -> Dict[str, Any]:
    """Push an interactive HITL approval card (ACP / Replan / Price Guard) to a Telegram chat."""
    try:
        return await telegram_bot_service.push_hitl_approval(
            chat_id=payload.chat_id,
            action_type=payload.action_type,
            summary_he=payload.summary_he,
            payload=payload.payload,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
