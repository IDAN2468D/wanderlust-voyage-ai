"""FastAPI router for Agent #39 — Offline Survival Pack & PWA Trip Vault."""

import json
from typing import Any, Dict, Literal, Union

from fastapi import APIRouter, Query
from fastapi.responses import HTMLResponse

from app.api.offline_vault_schemas import (
    OfflinePackRequest,
    OfflinePackVerifyResponse,
    OfflineSurvivalPack,
)
from app.tools.offline_vault_tools import (
    MAX_PACK_BYTES,
    build_offline_survival_pack,
    has_pii_leak,
    render_offline_pack_html,
    verify_pack_checksum,
)

router = APIRouter(prefix="/v1/trips", tags=["Offline PWA Trip Vault"])


@router.post(
    "/offline-pack",
    response_model=OfflineSurvivalPack,
    status_code=200,
    responses={200: {"content": {"text/html": {}}}},
)
async def create_offline_pack_endpoint(
    payload: OfflinePackRequest,
    output: Literal["json", "html"] = Query(default="json"),
) -> Union[OfflineSurvivalPack, HTMLResponse]:
    """Compile a SHA-256 checksummed, PII-free OfflineSurvivalPack (JSON or HTML)."""
    pack = build_offline_survival_pack(payload)
    if output == "html":
        return HTMLResponse(content=render_offline_pack_html(pack), status_code=200)
    return pack


@router.post(
    "/offline-pack/verify",
    response_model=OfflinePackVerifyResponse,
    status_code=200,
)
async def verify_offline_pack_endpoint(
    pack_payload: Dict[str, Any],
) -> OfflinePackVerifyResponse:
    """Verify SHA-256 checksum, schema version, <= 256 KB size cap, and PII hygiene."""
    raw = json.dumps(pack_payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    size_bytes = len(raw.encode("utf-8"))
    schema_version = str(pack_payload.get("schema_version", ""))
    checksum_ok = verify_pack_checksum(pack_payload)
    size_ok = 0 < size_bytes <= MAX_PACK_BYTES
    pii_clean = not has_pii_leak(raw)
    valid = checksum_ok and size_ok and pii_clean and schema_version == "1.0"
    return OfflinePackVerifyResponse(
        valid=valid,
        schema_version=schema_version,
        checksum_match=checksum_ok,
        size_ok=size_ok,
        pii_clean=pii_clean,
        payload_bytes=size_bytes,
    )
