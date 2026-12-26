"""Thread-safe in-memory TTL task registry for A2A tasks with tenant isolation."""
from dataclasses import dataclass, field
import threading
import time
from typing import Any, Dict, List, Optional
import uuid

from app.api.a2a_schemas import (
    A2AArtifact,
    A2AMessage,
    A2APart,
    A2ATaskResponse,
    A2ATaskState,
    A2ATaskStatus,
    utc_now_iso,
)

TERMINAL_STATES = frozenset({"completed", "failed", "canceled"})
ALLOWED_TRANSITIONS: Dict[A2ATaskState, frozenset[A2ATaskState]] = {
    "submitted": frozenset({"working", "completed", "failed", "canceled"}),
    "working": frozenset({"working", "completed", "failed", "canceled"}),
    "completed": frozenset(),
    "failed": frozenset(),
    "canceled": frozenset(),
}


class TaskNotFoundError(KeyError):
    """Raised when a task ID does not exist or has expired."""


class TaskAccessDeniedError(PermissionError):
    """Raised when a tenant attempts to access another tenant's task."""


class InvalidTaskTransitionError(ValueError):
    """Raised on illegal task lifecycle state transitions."""


@dataclass
class _TaskRecord:
    task_id: str
    session_id: Optional[str]
    tenant_id: str
    state: A2ATaskState
    status_message: Optional[A2AMessage]
    history: List[A2AMessage]
    artifacts: List[A2AArtifact] = field(default_factory=list)
    events: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    canceled: bool = False
    created_at: str = field(default_factory=utc_now_iso)
    updated_at: str = field(default_factory=utc_now_iso)
    expires_at: float = 0.0

    def to_response(self) -> A2ATaskResponse:
        return A2ATaskResponse(
            id=self.task_id,
            sessionId=self.session_id,
            status=A2ATaskStatus(
                state=self.state,
                message=self.status_message,
                timestamp=self.updated_at,
            ),
            artifacts=list(self.artifacts),
            history=list(self.history),
            metadata=dict(self.metadata),
        )


class A2ATaskStore:
    """In-memory TTL registry enforcing thread safety and tenant scoping."""

    def __init__(self, ttl_seconds: int = 3600, max_tasks: int = 500) -> None:
        self._lock = threading.RLock()
        self._ttl_seconds = ttl_seconds
        self._max_tasks = max_tasks
        self._tasks: Dict[str, _TaskRecord] = {}

    def _evict_expired_locked(self, now: float) -> None:
        expired = [tid for tid, rec in self._tasks.items() if rec.expires_at <= now]
        for tid in expired:
            del self._tasks[tid]
        if len(self._tasks) >= self._max_tasks:
            oldest = sorted(self._tasks.items(), key=lambda kv: kv[1].expires_at)
            for tid, _ in oldest[: max(1, len(self._tasks) - self._max_tasks + 1)]:
                del self._tasks[tid]

    def _get_owned_locked(self, task_id: str, tenant_id: str) -> _TaskRecord:
        self._evict_expired_locked(time.monotonic())
        record = self._tasks.get(task_id)
        if record is None:
            raise TaskNotFoundError(f"Task '{task_id}' not found.")
        if record.tenant_id != tenant_id:
            raise TaskAccessDeniedError("Access denied for this task tenant.")
        return record

    def create_task(
        self,
        tenant_id: str,
        message: A2AMessage,
        task_id: Optional[str] = None,
        session_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> A2ATaskResponse:
        with self._lock:
            now = time.monotonic()
            self._evict_expired_locked(now)
            tid = task_id or f"a2a-{uuid.uuid4().hex[:12]}"
            existing = self._tasks.get(tid)
            if existing is not None and existing.tenant_id != tenant_id:
                raise TaskAccessDeniedError("Task ID belongs to another tenant.")
            now_iso = utc_now_iso()
            record = _TaskRecord(
                task_id=tid,
                session_id=session_id or f"sess-{uuid.uuid4().hex[:8]}",
                tenant_id=tenant_id,
                state="submitted",
                status_message=message,
                history=[message],
                events=[{"state": "submitted", "timestamp": now_iso}],
                metadata=dict(metadata or {}),
                created_at=now_iso,
                updated_at=now_iso,
                expires_at=now + self._ttl_seconds,
            )
            self._tasks[tid] = record
            return record.to_response()

    def get_task(self, task_id: str, tenant_id: str) -> A2ATaskResponse:
        with self._lock:
            return self._get_owned_locked(task_id, tenant_id).to_response()

    def update_status(
        self,
        task_id: str,
        tenant_id: str,
        state: A2ATaskState,
        message: Optional[A2AMessage] = None,
        event: Optional[Dict[str, Any]] = None,
    ) -> A2ATaskResponse:
        with self._lock:
            record = self._get_owned_locked(task_id, tenant_id)
            if state != record.state and state not in ALLOWED_TRANSITIONS[record.state]:
                raise InvalidTaskTransitionError(f"Cannot transition from {record.state} to {state}.")
            record.state = state
            record.updated_at = utc_now_iso()
            if message is not None:
                record.status_message = message
                record.history.append(message)
            record.events.append(event or {"state": state, "timestamp": record.updated_at})
            return record.to_response()

    def append_artifact(self, task_id: str, tenant_id: str, artifact: A2AArtifact) -> A2ATaskResponse:
        with self._lock:
            record = self._get_owned_locked(task_id, tenant_id)
            record.artifacts.append(artifact)
            record.updated_at = utc_now_iso()
            record.events.append({"artifact": artifact.name, "timestamp": record.updated_at})
            return record.to_response()

    def cancel_task(self, task_id: str, tenant_id: str, reason: Optional[str] = None) -> A2ATaskResponse:
        with self._lock:
            record = self._get_owned_locked(task_id, tenant_id)
            if record.state == "canceled":
                return record.to_response()
            if record.state in TERMINAL_STATES:
                raise InvalidTaskTransitionError(f"Cannot cancel task in terminal state '{record.state}'.")
            record.state = "canceled"
            record.canceled = True
            record.updated_at = utc_now_iso()
            cancel_msg = A2AMessage(role="agent", parts=[A2APart(type="text", text=reason or "Task canceled by caller.")])
            record.status_message = cancel_msg
            record.history.append(cancel_msg)
            record.events.append({"state": "canceled", "reason": reason, "timestamp": record.updated_at})
            return record.to_response()

    def is_canceled(self, task_id: str, tenant_id: str) -> bool:
        with self._lock:
            return self._get_owned_locked(task_id, tenant_id).canceled

    def get_events(self, task_id: str, tenant_id: str) -> List[Dict[str, Any]]:
        with self._lock:
            return list(self._get_owned_locked(task_id, tenant_id).events)

    def clear(self) -> None:
        with self._lock:
            self._tasks.clear()


a2a_task_store = A2ATaskStore()
