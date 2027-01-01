"""FastAPI routers for Agent #35 — A2A Protocol Server & Agent Card discovery."""
import asyncio
import hmac
import json
import os
from typing import Any, AsyncIterator, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials

from app.api.a2a_schemas import (
    A2AArtifact,
    A2AMessage,
    A2APart,
    A2ATaskRequest,
    A2ATaskResponse,
    AgentCard,
    format_il_timestamp,
    utc_now_iso,
)
from app.core.security import decode_access_token, security_bearer
from app.services.a2a_task_store import (
    InvalidTaskTransitionError,
    TaskAccessDeniedError,
    TaskNotFoundError,
    a2a_task_store,
)
from app.tools.a2a_gateway_tools import build_wanderlust_agent_card

well_known_router = APIRouter(tags=["A2A"])
router = APIRouter(prefix="/v1/a2a", tags=["A2A"])

_FX_TO_USD = {"USD": 1.0, "EUR": 0.92, "ILS": 3.70}


def _authenticate_a2a(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_bearer),
) -> str:
    """Fail-closed auth guard returning the resolved tenant_id."""
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing A2A Bearer authorization token.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = credentials.credentials.strip()
    configured_key = os.getenv("A2A_API_KEY", "").strip()
    if configured_key and hmac.compare_digest(token, configured_key):
        return request.headers.get("X-A2A-Tenant", "").strip() or "a2a-api-client"
    payload = decode_access_token(token)
    if payload:
        tenant = payload.get("user_id") or payload.get("email") or payload.get("sub")
        if tenant:
            return str(tenant)
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid A2A Bearer token.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def _build_plan_artifact(payload: A2ATaskRequest, task_id: str) -> A2AArtifact:
    """Build a deterministic structured travel summary artifact in ILS/USD/EUR."""
    dest = payload.destination or "Unspecified destination"
    base_usd = 1200.0
    budget = {
        "ILS": round(base_usd * _FX_TO_USD["ILS"], 2),
        "USD": round(base_usd, 2),
        "EUR": round(base_usd * _FX_TO_USD["EUR"], 2),
        "selected_currency": payload.currency,
    }
    data: Dict[str, Any] = {
        "task_id": task_id,
        "destination": dest,
        "start_date": payload.start_date,
        "end_date": payload.end_date,
        "query": payload.message.first_text(),
        "budget_summary": budget,
        "stage": "A2A_FEDERATION",
        "generated_at": format_il_timestamp(),
    }
    summary_text = (
        f"A2A trip plan prepared for {dest} "
        f"(₪{budget['ILS']:.0f} / ${budget['USD']:.0f} / €{budget['EUR']:.0f})."
    )
    return A2AArtifact(
        name="wanderlust_trip_plan",
        description="Structured A2A federation travel summary with multi-currency budget.",
        parts=[A2APart(type="text", text=summary_text), A2APart(type="data", data=data)],
        metadata={"currency": payload.currency, "source": "wanderlust_a2a_gateway"},
    )


def _sse_event(payload: Dict[str, Any]) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


@well_known_router.get("/.well-known/agent.json", response_model=AgentCard, status_code=200)
async def get_agent_card() -> AgentCard:
    """Public A2A Agent Card discovery endpoint (zero credentials exposed)."""
    return build_wanderlust_agent_card()


def _create_or_403(payload: A2ATaskRequest, tenant_id: str) -> A2ATaskResponse:
    if payload.traveler_dna is not None:
        from pydantic import ValidationError

        from app.api.traveler_dna_schemas import TravelerDnaPassport
        from app.tools.traveler_dna_tools import verify_traveler_dna_passport

        try:
            passport = TravelerDnaPassport.model_validate(payload.traveler_dna)
        except ValidationError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Malformed traveler_dna passport: {exc.error_count()} validation error(s).",
            ) from exc
        check = verify_traveler_dna_passport(passport)
        if not check.valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid traveler_dna passport: {check.reason}",
            )
    try:
        extra_meta = {**payload.metadata, "destination": payload.destination, "currency": payload.currency}
        if payload.traveler_dna is not None:
            extra_meta["traveler_dna_persona"] = payload.traveler_dna.get("persona_label_he")
        return a2a_task_store.create_task(
            tenant_id=tenant_id, message=payload.message, task_id=payload.id, session_id=payload.sessionId,
            metadata=extra_meta,
        )
    except TaskAccessDeniedError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc


@router.post("/tasks/send", response_model=A2ATaskResponse, status_code=200)
async def send_a2a_task(
    payload: A2ATaskRequest,
    tenant_id: str = Depends(_authenticate_a2a),
) -> A2ATaskResponse:
    """Create and execute an inbound A2A task synchronously."""
    task = _create_or_403(payload, tenant_id)
    a2a_task_store.update_status(
        task.id, tenant_id, "working",
        message=A2AMessage(role="agent", parts=[A2APart(type="text", text="[STAGE: A2A_FEDERATION] Processing task.")]),
    )
    a2a_task_store.append_artifact(task.id, tenant_id, _build_plan_artifact(payload, task.id))
    return a2a_task_store.update_status(
        task.id, tenant_id, "completed",
        message=A2AMessage(role="agent", parts=[A2APart(type="text", text="A2A task completed.")]),
    )


@router.post("/tasks/sendSubscribe", status_code=200)
async def send_subscribe_a2a_task(
    payload: A2ATaskRequest,
    tenant_id: str = Depends(_authenticate_a2a),
) -> StreamingResponse:
    """Create an inbound A2A task and stream lifecycle updates over SSE."""
    task = _create_or_403(payload, tenant_id)

    async def _event_stream() -> AsyncIterator[str]:
        yield _sse_event({"id": task.id, "state": "submitted", "timestamp": utc_now_iso()})
        yield _sse_event({"id": task.id, "stage": "[STAGE: A2A_FEDERATION]", "message": "Routing to Agent #35."})
        if a2a_task_store.is_canceled(task.id, tenant_id):
            yield _sse_event({"id": task.id, "state": "canceled", "timestamp": utc_now_iso()})
            return
        a2a_task_store.update_status(task.id, tenant_id, "working")
        yield _sse_event({"id": task.id, "state": "working", "timestamp": utc_now_iso()})
        await asyncio.sleep(0)
        if a2a_task_store.is_canceled(task.id, tenant_id):
            yield _sse_event({"id": task.id, "state": "canceled", "timestamp": utc_now_iso()})
            return
        artifact = _build_plan_artifact(payload, task.id)
        a2a_task_store.append_artifact(task.id, tenant_id, artifact)
        yield _sse_event({"id": task.id, "artifact": artifact.model_dump()})
        if a2a_task_store.is_canceled(task.id, tenant_id):
            yield _sse_event({"id": task.id, "state": "canceled", "timestamp": utc_now_iso()})
            return
        done = a2a_task_store.update_status(task.id, tenant_id, "completed")
        yield _sse_event({"id": task.id, "state": done.status.state, "timestamp": done.status.timestamp})

    return StreamingResponse(
        _event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/tasks/{task_id}", response_model=A2ATaskResponse, status_code=200)
async def get_a2a_task(task_id: str, tenant_id: str = Depends(_authenticate_a2a)) -> A2ATaskResponse:
    """Inspect a tenant-owned A2A task."""
    try:
        return a2a_task_store.get_task(task_id, tenant_id)
    except TaskNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except TaskAccessDeniedError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc


@router.post("/tasks/{task_id}/cancel", response_model=A2ATaskResponse, status_code=200)
async def cancel_a2a_task(task_id: str, tenant_id: str = Depends(_authenticate_a2a)) -> A2ATaskResponse:
    """Cancel a tenant-owned A2A task when not yet finalized."""
    try:
        return a2a_task_store.cancel_task(task_id, tenant_id)
    except TaskNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except TaskAccessDeniedError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except InvalidTaskTransitionError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
