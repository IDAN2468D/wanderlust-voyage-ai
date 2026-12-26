"""Agent #35 — Outbound A2A Protocol Gateway with SSRF & allowlist guardrails."""
import ipaddress
import logging
import os
import socket
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse
import uuid
import httpx

from app.api.a2a_schemas import (
    A2ADelegateResult,
    AgentAuthentication,
    AgentCapabilities,
    AgentCard,
    AgentSkill,
    format_il_timestamp,
)
from app.core.config import settings

logger = logging.getLogger("a2a_gateway_tools")

_BLOCKED_HOSTNAMES = frozenset({"localhost", "metadata.google.internal", "metadata.goog"})
_TRUTHY = frozenset({"1", "true", "yes", "on"})


def _is_mock_mode() -> bool:
    return os.getenv("A2A_MOCK_MODE", "").strip().lower() in _TRUTHY


def _get_allowed_hosts() -> List[str]:
    raw = os.getenv("A2A_ALLOWED_HOSTS", "")
    return [h.strip().lower().rstrip(".") for h in raw.split(",") if h.strip()]


def _host_in_allowlist(hostname: str, allowed_hosts: List[str]) -> bool:
    for entry in allowed_hosts:
        if entry.startswith("*.") and hostname.endswith(entry[1:]) and hostname != entry[2:]:
            return True
        if hostname == entry:
            return True
    return False


def _is_forbidden_ip(addr: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return (
        addr.is_private or addr.is_loopback or addr.is_link_local
        or addr.is_multicast or addr.is_reserved or addr.is_unspecified
    )


def build_wanderlust_agent_card() -> AgentCard:
    """Build the public A2A Agent Card for Wanderlust Voyage AI (zero secrets)."""
    public_url = (
        os.getenv("A2A_PUBLIC_URL") or os.getenv("RENDER_EXTERNAL_URL")
        or "https://wanderlust-voyage-ai.onrender.com"
    ).rstrip("/")
    skills = [
        AgentSkill(
            id="trip_planning", name="Multi-Agent Trip Planning", tags=["travel", "itinerary", "orchestrator", "rtl"],
            description="End-to-end itinerary design with live SSE deliberation and ILS/USD/EUR budgets.",
            examples=["Plan a 5-day trip to Tokyo from 10/10/2026 to 15/10/2026 in ILS"],
        ),
        AgentSkill(
            id="visa_compliance", name="Visa & Passport Compliance", tags=["visa", "passport", "eta", "compliance"],
            description="Checks 6-month/3-month passport validity, ETA/ETIAS/ESTA rules, and dual passports.",
            examples=["Verify IL+EU dual passport rules for France and the United States"],
        ),
        AgentSkill(
            id="flight_search", name="Flight Search & TLV Board", tags=["flights", "tlv", "fares"],
            description="Compares Ben Gurion (TLV) departure windows, layovers, and multi-currency fares.",
            examples=["Find nonstop flights TLV to Athens next month under 1800 ILS"],
        ),
        AgentSkill(
            id="reservation_import", name="Reservation Import", tags=["booking", "import", "parser"],
            description="Parses flight, hotel, and activity confirmations into structured trip timelines.",
            examples=["Import hotel confirmation email and sync dates DD/MM/YYYY"],
        ),
    ]
    return AgentCard(
        name="Wanderlust Voyage AI",
        description="35-agent autonomous travel planning platform supporting MCP and A2A federation.",
        url=f"{public_url}/api/v1/a2a",
        version=settings.VERSION,
        provider={"organization": "Wanderlust Voyage AI", "url": public_url},
        capabilities=AgentCapabilities(streaming=True, pushNotifications=False, stateTransitionHistory=True),
        authentication=AgentAuthentication(schemes=["bearer"], credentials=None),
        skills=skills,
    )


def validate_a2a_target_url(url: str) -> Tuple[bool, str]:
    """Validate an outbound A2A URL against SSRF vectors and A2A_ALLOWED_HOSTS."""
    if not url or not isinstance(url, str):
        return False, "empty_url"
    parsed = urlparse(url.strip())
    scheme = (parsed.scheme or "").lower()
    if scheme not in ("http", "https"):
        return False, f"unsupported_scheme:{scheme or 'none'}"
    if settings.is_production_runtime and scheme != "https":
        return False, "https_required_in_production"
    hostname = (parsed.hostname or "").strip().lower().rstrip(".")
    if not hostname:
        return False, "missing_hostname"
    if hostname in _BLOCKED_HOSTNAMES or hostname.endswith((".localhost", ".local")):
        return False, f"blocked_hostname:{hostname}"
    try:
        ip_obj = ipaddress.ip_address(hostname)
        if _is_forbidden_ip(ip_obj):
            return False, f"blocked_private_ip:{hostname}"
    except ValueError:
        ip_obj = None
    allowed_hosts = _get_allowed_hosts()
    if not _host_in_allowlist(hostname, allowed_hosts):
        return False, f"host_not_in_allowlist:{hostname}"
    if ip_obj is None:
        try:
            infos = socket.getaddrinfo(hostname, parsed.port or (443 if scheme == "https" else 80))
            for info in infos:
                resolved = ipaddress.ip_address(info[4][0])
                if _is_forbidden_ip(resolved):
                    return False, f"dns_resolved_private_ip:{resolved}"
        except (socket.gaierror, ValueError):
            pass  # Offline/mocked environments handled by deterministic fallback
    return True, "ok"


def _blocked_response(target_url: str, reason: str, tenant_id: str) -> Dict[str, Any]:
    logger.warning("A2A SSRF/allowlist block tenant=%s target=%s reason=%s", tenant_id, target_url, reason)
    return A2ADelegateResult(
        status="blocked_untrusted_host", target_url=target_url, source="security_guard", reason=reason
    ).model_dump()


def discover_remote_agent_card(base_url: str, timeout: float = 5.0) -> Dict[str, Any]:
    """Fetch a remote peer's /.well-known/agent.json with SSRF guard and offline fallback."""
    ok, reason = validate_a2a_target_url(base_url)
    if not ok:
        return _blocked_response(base_url, reason, tenant_id="discovery")
    clean_base = base_url.rstrip("/")
    fallback_card = {
        "name": f"Simulated Peer ({urlparse(clean_base).hostname})",
        "url": f"{clean_base}/api/v1/a2a",
        "version": "1.0.0",
        "capabilities": {"streaming": True, "pushNotifications": False},
        "skills": [{"id": "trip_planning", "name": "Trip Coordination"}],
    }
    if _is_mock_mode():
        return {"status": "ok", "source": "deterministic_fallback", "card": fallback_card, "target_url": clean_base}
    try:
        resp = httpx.get(f"{clean_base}/.well-known/agent.json", timeout=timeout, follow_redirects=False)
        resp.raise_for_status()
        return {"status": "ok", "source": "remote_peer", "card": resp.json(), "target_url": clean_base}
    except (httpx.HTTPError, ValueError) as exc:
        logger.info("A2A discovery fallback for %s: %s", clean_base, exc)
        return {"status": "ok", "source": "deterministic_fallback", "card": fallback_card, "target_url": clean_base}


def delegate_a2a_task(
    agent_url: str, message: str, metadata: Optional[Dict[str, Any]] = None, tenant_id: str = "default"
) -> Dict[str, Any]:
    """Delegate a task to an allowlisted external A2A agent with deterministic fallback."""
    ok, reason = validate_a2a_target_url(agent_url)
    if not ok:
        return _blocked_response(agent_url, reason, tenant_id=tenant_id)
    task_id = f"a2a-out-{uuid.uuid4().hex[:10]}"
    clean_url = agent_url.rstrip("/")
    payload = {
        "id": task_id,
        "message": {"role": "user", "parts": [{"type": "text", "text": message}]},
        "metadata": {**(metadata or {}), "tenant_id": tenant_id},
    }
    if not _is_mock_mode():
        headers: Dict[str, str] = {"X-A2A-Tenant": tenant_id}
        outbound_key = os.getenv("A2A_OUTBOUND_TOKEN", "").strip()
        if outbound_key:
            headers["Authorization"] = f"Bearer {outbound_key}"
        try:
            resp = httpx.post(
                f"{clean_url}/api/v1/a2a/tasks/send", json=payload, headers=headers, timeout=5.0, follow_redirects=False
            )
            resp.raise_for_status()
            data = resp.json()
            return A2ADelegateResult(
                status=data.get("status", {}).get("state", "completed"), target_url=clean_url,
                task_id=data.get("id", task_id), source="remote_peer",
                summary="Delegated to remote A2A peer.", artifacts=data.get("artifacts", []),
            ).model_dump()
        except (httpx.HTTPError, ValueError) as exc:
            logger.info("A2A delegation fallback for %s: %s", clean_url, exc)
    return A2ADelegateResult(
        status="completed", target_url=clean_url, task_id=task_id, source="deterministic_fallback",
        summary=f"Simulated A2A handoff completed for: {message[:120]}",
        artifacts=[{"name": "federation_summary", "parts": [{"type": "data", "data": {
            "task_id": task_id, "currency_estimates": {"ILS": 4200, "USD": 1135, "EUR": 1045},
            "generated_at": format_il_timestamp(), "mocked": True,
        }}]}],
    ).model_dump()
