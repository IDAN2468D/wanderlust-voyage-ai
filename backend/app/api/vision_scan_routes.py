"""FastAPI router for Agent #36 — Multimodal Receipt & Menu Vision Scanner."""
import base64
import binascii
import json
import logging
from typing import Any, AsyncIterator, Dict, Optional, Tuple

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from pydantic import ValidationError

from app.api.vision_scan_schemas import (
    GroupRoomSyncResult,
    VisionScanRequest,
    VisionScanResponse,
)
from app.tools.receipt_menu_vision_tools import (
    MAX_IMAGE_BYTES,
    scan_menu_or_receipt,
    validate_image_payload,
)

logger = logging.getLogger("vision_scan_routes")
router = APIRouter(prefix="/v1/vision", tags=["Vision Scan"])


def _to_bool(val: Any) -> bool:
    return str(val or "").strip().lower() in {"1", "true", "yes", "on"}


async def _parse_scan_request(request: Request) -> Tuple[bytes, Optional[str], Dict[str, Any]]:
    """Parse multipart/form-data or JSON base64 payload strictly in memory."""
    ctype = (request.headers.get("content-type") or "").lower()
    if "multipart/form-data" in ctype:
        form = await request.form()
        upload = form.get("file")
        if upload is None or not hasattr(upload, "read"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="חסר קובץ תמונה בשדה file / Missing uploaded image file.",
            )
        raw = await upload.read(MAX_IMAGE_BYTES + 1)
        declared = getattr(upload, "content_type", None)
        meta = {
            "mode": str(form.get("mode") or "menu").strip().lower(),
            "target_currency": str(form.get("target_currency") or "ILS").strip().upper(),
            "language": str(form.get("language") or "he").strip().lower(),
            "room_code": str(form.get("room_code") or "").strip() or None,
            "paid_by": str(form.get("paid_by") or "").strip() or None,
            "stream": _to_bool(form.get("stream")),
        }
        return raw, declared, meta

    if "application/json" in ctype:
        try:
            body = VisionScanRequest.model_validate(await request.json())
        except (ValueError, ValidationError) as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"בקשת JSON לא תקינה / Invalid JSON scan request: {exc}",
            ) from exc
        b64 = body.image_base64.strip()
        if b64.startswith("data:") and "," in b64:
            b64 = b64.split(",", 1)[1]
        try:
            raw = base64.b64decode(b64, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="קידוד base64 אינו תקין / Invalid base64 image payload.",
            ) from exc
        meta = {
            "mode": body.mode,
            "target_currency": body.target_currency,
            "language": body.language,
            "room_code": body.room_code.strip() if body.room_code else None,
            "paid_by": body.paid_by.strip() if body.paid_by else None,
            "stream": body.stream,
        }
        return raw, body.mime_type, meta

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="נדרש multipart/form-data או application/json / Unsupported Content-Type.",
    )


def _sync_receipt_to_group_room(
    request: Request,
    room_code: str,
    paid_by: Optional[str],
    result: Dict[str, Any],
) -> GroupRoomSyncResult:
    """Append a scanned receipt ILS expense to live-group-trip-room without crashing."""
    ils_total = float((result.get("converted_total") or {}).get("ils") or 0.0)
    actor = (paid_by or "חבר קבוצה").strip()[:80]
    merchant = str(result.get("merchant_name") or "Receipt")
    db_gen = None
    try:
        import importlib

        get_db = importlib.import_module("app.db.database").get_db
        grs = importlib.import_module("app.services.group_room_service")

        provider = request.app.dependency_overrides.get(get_db, get_db)
        db_gen = provider()
        db = next(db_gen)
        room = grs.get_active_room(db, room_code)
        summary = f"{actor} הוסיף/ה קבלה: {merchant} (₪{ils_total:.2f})"
        ev = grs._append_event(
            db,
            room,
            "receipt_expense",
            actor,
            summary,
            payload={
                "merchant_name": merchant,
                "receipt_date": result.get("receipt_date"),
                "original_currency": result.get("original_currency"),
                "original_total": result.get("total"),
                "amount_ils": ils_total,
                "paid_by": actor,
                "items_count": len(result.get("items") or []),
            },
        )
        return GroupRoomSyncResult(
            synced=True,
            room_code=room_code,
            paid_by=actor,
            amount_ils=ils_total,
            event_id=ev.event_id,
            status="synced",
            message=f"ההוצאה נוספה לחדר הקבוצתי (₪{ils_total:.2f}).",
        )
    except HTTPException as exc:
        return GroupRoomSyncResult(
            synced=False,
            room_code=room_code,
            paid_by=actor,
            amount_ils=ils_total,
            status="room_unavailable",
            message=str(exc.detail),
        )
    except Exception as exc:
        logger.warning("Group room receipt sync skipped for room=%s: %s", room_code, exc)
        return GroupRoomSyncResult(
            synced=False,
            room_code=room_code,
            paid_by=actor,
            amount_ils=ils_total,
            status="sync_skipped",
            message="לא ניתן לסנכרן כרגע עם החדר הקבוצתי / Could not sync receipt to group room.",
        )
    finally:
        if db_gen is not None:
            try:
                db_gen.close()
            except Exception:
                pass


def _sse(payload: Dict[str, Any]) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


@router.post("/scan-menu-receipt", status_code=200)
async def scan_menu_receipt_endpoint(request: Request):
    """Scan an uploaded menu or receipt photo strictly in memory (JSON or SSE)."""
    raw, declared_mime, meta = await _parse_scan_request(request)
    ok, error_msg, detected_mime = validate_image_payload(raw, declared_mime)
    if not ok:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error_msg)

    mode = meta["mode"] if meta["mode"] in ("menu", "receipt") else "menu"
    target_currency = meta["target_currency"] if meta["target_currency"] in ("ILS", "USD", "EUR") else "ILS"
    language = meta["language"] if meta["language"] in ("he", "en") else "he"

    result = scan_menu_or_receipt(
        raw, mode=mode, target_currency=target_currency, language=language, mime_type=detected_mime
    )
    if mode == "receipt" and meta["room_code"]:
        sync = _sync_receipt_to_group_room(request, meta["room_code"], meta["paid_by"], result)
        result["group_room_sync"] = sync.model_dump()

    response_model = VisionScanResponse.model_validate(result)
    wants_sse = meta["stream"] or "text/event-stream" in (request.headers.get("accept") or "").lower()
    if not wants_sse:
        return response_model

    async def _stream() -> AsyncIterator[str]:
        yield _sse({"stage": "[STAGE: RECEIPT_MENU_VISION]", "mode": mode, "status": "processing"})
        yield _sse({"event": "result", "data": response_model.model_dump()})
        yield _sse({"event": "done", "status": "completed"})

    return StreamingResponse(
        _stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
