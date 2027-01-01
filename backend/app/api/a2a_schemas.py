"""Pydantic v2 schemas for Agent #35 — A2A Protocol Gateway & Federation."""
from datetime import datetime, timezone
import re
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, field_validator, model_validator

A2ATaskState = Literal["submitted", "working", "completed", "failed", "canceled"]
CurrencyCode = Literal["ILS", "USD", "EUR"]
_DATE_RE = re.compile(r"^\d{2}/\d{2}/\d{4}$")


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).isoformat()


def format_il_timestamp(dt: Optional[datetime] = None) -> str:
    """Format a datetime as DD/MM/YYYY HH:mm for Israeli locale views."""
    target = dt or datetime.now(timezone.utc)
    return target.strftime("%d/%m/%Y %H:%M")


def parse_il_date(value: str) -> datetime:
    """Strictly parse a DD/MM/YYYY date string."""
    if not _DATE_RE.match(value):
        raise ValueError("Date must use DD/MM/YYYY format.")
    return datetime.strptime(value, "%d/%m/%Y")


class AgentSkill(BaseModel):
    """Advertised capability skill in an A2A Agent Card."""

    id: str = Field(..., min_length=1, max_length=64)
    name: str = Field(..., min_length=1, max_length=120)
    description: str = Field(..., min_length=1, max_length=400)
    tags: List[str] = Field(default_factory=list)
    examples: List[str] = Field(default_factory=list)
    inputModes: List[str] = Field(default_factory=lambda: ["text/plain", "application/json"])
    outputModes: List[str] = Field(default_factory=lambda: ["application/json", "text/plain"])


class AgentCapabilities(BaseModel):
    """Protocol capabilities exposed by an A2A agent."""

    streaming: bool = True
    pushNotifications: bool = False
    stateTransitionHistory: bool = True


class AgentAuthentication(BaseModel):
    """Public authentication metadata (never contains secret credentials)."""

    schemes: List[str] = Field(default_factory=lambda: ["bearer"])
    credentials: Optional[str] = None

    @field_validator("credentials")
    @classmethod
    def _strip_credentials(cls, value: Optional[str]) -> Optional[str]:
        if value is not None:
            raise ValueError("AgentCard authentication metadata must never contain credentials.")
        return None


class AgentCard(BaseModel):
    """A2A v0.2+ compatible Agent Card served at /.well-known/agent.json."""

    name: str
    description: str
    url: str
    version: str = "1.0.0"
    provider: Dict[str, str] = Field(default_factory=dict)
    capabilities: AgentCapabilities = Field(default_factory=AgentCapabilities)
    authentication: AgentAuthentication = Field(default_factory=AgentAuthentication)
    defaultInputModes: List[str] = Field(default_factory=lambda: ["text/plain", "application/json"])
    defaultOutputModes: List[str] = Field(default_factory=lambda: ["application/json", "text/plain"])
    skills: List[AgentSkill] = Field(default_factory=list)


class A2APart(BaseModel):
    """Single message or artifact content part."""

    type: Literal["text", "data"] = "text"
    text: Optional[str] = None
    data: Optional[Dict[str, Any]] = None

    @model_validator(mode="after")
    def _require_payload(self) -> "A2APart":
        if self.type == "text" and self.text is None:
            raise ValueError("Text part must include 'text'.")
        if self.type == "data" and self.data is None:
            raise ValueError("Data part must include 'data'.")
        return self


class A2AMessage(BaseModel):
    """Structured A2A conversational turn."""

    role: Literal["user", "agent"]
    parts: List[A2APart] = Field(..., min_length=1)

    def first_text(self) -> str:
        """Return the first text content found in parts."""
        for part in self.parts:
            if part.text:
                return part.text
        return ""


class A2AArtifact(BaseModel):
    """Output artifact produced by an A2A task."""

    name: str = Field(..., min_length=1, max_length=120)
    description: Optional[str] = None
    parts: List[A2APart] = Field(..., min_length=1)
    index: int = Field(default=0, ge=0)
    lastChunk: bool = True
    metadata: Dict[str, Any] = Field(default_factory=dict)


class A2ATaskStatus(BaseModel):
    """Lifecycle status snapshot for an A2A task."""

    state: A2ATaskState
    message: Optional[A2AMessage] = None
    timestamp: str = Field(default_factory=utc_now_iso)


class A2ATaskRequest(BaseModel):
    """Inbound payload for /tasks/send and /tasks/sendSubscribe."""

    id: Optional[str] = Field(default=None, min_length=3, max_length=120)
    sessionId: Optional[str] = Field(default=None, max_length=120)
    message: A2AMessage
    destination: Optional[str] = Field(default=None, max_length=120)
    start_date: Optional[str] = Field(default=None, description="Trip start date (DD/MM/YYYY).")
    end_date: Optional[str] = Field(default=None, description="Trip end date (DD/MM/YYYY).")
    currency: CurrencyCode = Field(default="ILS")
    traveler_dna: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Optional verified zero-PII Portable Traveler DNA passport context.",
    )
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @field_validator("start_date", "end_date")
    @classmethod
    def _validate_il_date(cls, value: Optional[str]) -> Optional[str]:
        if value is not None:
            parse_il_date(value)
        return value

    @model_validator(mode="after")
    def _validate_date_order(self) -> "A2ATaskRequest":
        if self.start_date and self.end_date:
            if parse_il_date(self.end_date) < parse_il_date(self.start_date):
                raise ValueError("end_date cannot be earlier than start_date.")
        return self


A2ATaskSendRequest = A2ATaskRequest


class A2ATaskResponse(BaseModel):
    """Standardized A2A task state response."""

    id: str
    sessionId: Optional[str] = None
    status: A2ATaskStatus
    artifacts: List[A2AArtifact] = Field(default_factory=list)
    history: List[A2AMessage] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class A2ADelegateResult(BaseModel):
    """Outbound delegation result returned by Agent #35."""

    status: Literal["completed", "submitted", "working", "failed", "canceled", "blocked_untrusted_host"]
    target_url: str
    task_id: Optional[str] = None
    source: Literal["remote_peer", "deterministic_fallback", "security_guard"]
    reason: Optional[str] = None
    summary: Optional[str] = None
    artifacts: List[Dict[str, Any]] = Field(default_factory=list)
    timestamp: str = Field(default_factory=format_il_timestamp)
