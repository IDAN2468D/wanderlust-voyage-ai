"""FastAPI routes for Live Voice Concierge & Spatial Audio Phrasebook (Agent #37)."""

from __future__ import annotations

import json
import logging
from typing import AsyncGenerator

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import StreamingResponse

from app.api.voice_schemas import (
    PhrasebookRequest,
    PhrasebookResponse,
    VoiceConciergeReply,
    VoiceQueryRequest,
)
from app.tools.voice_concierge_tools import (
    answer_voice_query,
    build_phrasebook_response,
    classify_voice_intent,
    validate_ram_audio_bytes,
)

logger = logging.getLogger("voice_routes")
router = APIRouter(prefix="/v1/voice", tags=["Live Voice Concierge"])


def _sse(event: str, payload: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"


@router.post("/phrasebook", response_model=PhrasebookResponse, status_code=200)
async def generate_phrasebook(request: PhrasebookRequest) -> PhrasebookResponse:
    """Return destination-aware phrasebook cards with Hebrew phonetics and BCP-47 TTS locales."""
    result = build_phrasebook_response(
        destination=request.destination,
        categories=request.categories,
        language=request.language,
    )
    return PhrasebookResponse.model_validate(result)


@router.post("/concierge-stream", status_code=200)
async def concierge_stream(request: VoiceQueryRequest) -> StreamingResponse:
    """Stream [STAGE: VOICE_CONCIERGE] SSE updates and speech-optimized reply (RAM-only <= 2MB)."""
    try:
        ram_bytes = validate_ram_audio_bytes(request.audio_base64)
    except OverflowError as exc:
        raise HTTPException(
            status_code=413,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid audio payload",
        ) from exc

    async def event_generator() -> AsyncGenerator[str, None]:
        intent = classify_voice_intent(request.query)
        stage_title = (
            "[STAGE: VOICE_CONCIERGE] מעבד שאילתה קולית ומכין תשובה קצרה..."
            if request.language == "he"
            else "[STAGE: VOICE_CONCIERGE] Processing voice query for spoken playback..."
        )
        yield _sse(
            "stage",
            {
                "agent": "voice_concierge_agent",
                "stage": "VOICE_CONCIERGE",
                "status": "running",
                "title": stage_title,
                "intent": intent,
                "ram_only_audio_bytes": ram_bytes,
            },
        )
        reply_dict = await answer_voice_query(
            query=request.query,
            destination=request.destination,
            language=request.language,
            currency=request.currency,
            audio_base64=request.audio_base64,
        )
        validated = VoiceConciergeReply.model_validate(reply_dict)
        yield _sse("speech", validated.model_dump())
        yield _sse(
            "done",
            {
                "stage": "COMPLETE",
                "intent": validated.intent,
                "fallback_used": validated.fallback_used,
                "date_formatted": validated.date_formatted,
                "ram_only_audio_bytes": validated.ram_only_audio_bytes,
            },
        )

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream; charset=utf-8",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
