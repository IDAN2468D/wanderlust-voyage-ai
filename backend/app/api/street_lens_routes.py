"""FastAPI router for Agent #49 — Street Sign, Transit Machine & Product AR Vision Lens."""
from __future__ import annotations

import base64
import binascii
import json
from typing import Any, AsyncIterator, Optional, Tuple

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from pydantic import ValidationError

from app.api.street_lens_schemas import (
    MAX_LENS_IMAGE_BYTES,
    StreetLensJsonRequest,
    StreetLensResponse,
)
from app.tools.street_vision_lens_tools import (
    analyze_street_lens_image,
    validate_lens_image,
)

router = APIRouter(prefix="/v1/vision", tags=["Street Vision Lens"])


async def _read_lens_upload(request: Request) -> Tuple[bytes, Optional[str], Optional[str], Optional[str], bool]:
    """Read multipart/form-data or JSON base64 strictly in RAM (<= 5 MB)."""
    ctype = (request.headers.get("content-type") or "").lower()
    if "multipart/form-data" in ctype:
        form = await request.form()
        upload = form.get("file")
        if upload is None or not hasattr(upload, "read"):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="חסר קובץ תמונה בשדה file / Missing image file.")
        raw = await upload.read(MAX_LENS_IMAGE_BYTES + 1)
        declared = getattr(upload, "content_type", None)
        cat_hint = str(form.get("category_hint") or "").strip() or None
        city_hint = str(form.get("city_hint") or "").strip() or None
        stream = str(form.get("stream") or "").strip().lower() in {"1", "true", "yes"}
        return raw, declared, cat_hint, city_hint, stream

    if "application/json" in ctype:
        try:
            body = StreetLensJsonRequest.model_validate(await request.json())
        except (ValueError, ValidationError) as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid JSON payload: {exc}") from exc
        b64 = body.image_base64.strip()
        if b64.startswith("data:") and "," in b64:
            b64 = b64.split(",", 1)[1]
        try:
            raw = base64.b64decode(b64, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid base64 image payload.") from exc
        return raw, body.mime_type, body.category_hint, body.city_hint, body.stream

    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Expected multipart/form-data or application/json.")


@router.post("/street-lens", response_model=StreetLensResponse, status_code=200)
async def street_vision_lens_endpoint(request: Request) -> Any:
    """Analyze a street sign, transit kiosk, supermarket, or pharmacy photo strictly in RAM."""
    raw, declared, cat_hint, city_hint, stream = await _read_lens_upload(request)
    ok, http_status, msg, _mime = validate_lens_image(raw, declared)
    if not ok:
        raise HTTPException(status_code=http_status, detail=msg)

    result = analyze_street_lens_image(raw, declared_mime=declared, category_hint=cat_hint, city_hint=city_hint)
    if not stream:
        return result

    async def _sse_gen() -> AsyncIterator[str]:
        evt = {
            "stage": "STREET_VISION_LENS",
            "category": result.category,
            "verdict": result.verdict,
            "result": result.model_dump(),
        }
        yield f"event: step\ndata: {json.dumps(evt, ensure_ascii=False)}\n\n"

    return StreamingResponse(_sse_gen(), media_type="text/event-stream")
