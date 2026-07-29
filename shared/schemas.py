"""
AIOS Shared Schemas (v2.0)
Common Pydantic models used across all micro-services, agents, and apps.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# ────────────────────────────────────────────────────────────────
# Core Task Models
# ────────────────────────────────────────────────────────────────

class TaskInput(BaseModel):
    """Standardized task input accepted by every AI Employee / Service."""
    task_id: str
    action: str
    parameters: Dict[str, Any] = Field(default_factory=dict)
    context: Dict[str, Any] = Field(default_factory=dict)
    priority: str = "NORMAL"          # CRITICAL | HIGH | NORMAL | LOW
    requested_by: Optional[str] = None


class EmployeeKPI(BaseModel):
    """Represents a single Key Performance Indicator for an AI Employee."""
    name: str
    value: float
    target: float
    unit: str = "%"

    @property
    def on_target(self) -> bool:
        return self.value >= self.target


class ExecutionResult(BaseModel):
    """Standardized execution result returned by every AI Employee."""
    task_id: str
    employee_id: str
    employee_name: str
    status: str          # SUCCESS | FAILED | PENDING_APPROVAL
    output_data: Dict[str, Any]
    kpis: List[EmployeeKPI] = Field(default_factory=list)
    tokens_used: int = 0
    executed_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    error_message: Optional[str] = None


# ────────────────────────────────────────────────────────────────
# LLM / AI Gateway Models
# ────────────────────────────────────────────────────────────────

class LLMRequest(BaseModel):
    """Unified LLM request routed through the AI Gateway service."""
    prompt: str
    system_prompt: Optional[str] = None
    model: Optional[str] = None
    temperature: float = 0.7
    max_tokens: int = 2000
    preferred_provider: Optional[str] = None  # omni_router | openai | mock
    requester_id: Optional[str] = None


class LLMResponse(BaseModel):
    """Unified LLM response from the AI Gateway service."""
    content: str
    model: str
    provider: str
    tokens_used: Optional[int] = 0
    latency_ms: Optional[float] = None
    raw_response: Optional[Dict[str, Any]] = None


# ────────────────────────────────────────────────────────────────
# Memory Service Models
# ────────────────────────────────────────────────────────────────

class MemoryEntry(BaseModel):
    """A single memory record stored in the AIOS memory service."""
    memory_id: str
    owner_id: str               # employee_id or user_id
    memory_type: str            # "long_term" | "project" | "session"
    content: str
    embedding: Optional[List[float]] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class MemoryQuery(BaseModel):
    """Query model for semantic memory lookup."""
    owner_id: str
    query_text: str
    top_k: int = 5
    memory_type: Optional[str] = None


# ────────────────────────────────────────────────────────────────
# Workflow Service Models
# ────────────────────────────────────────────────────────────────

class WorkflowTrigger(BaseModel):
    """Model for incoming n8n or external workflow trigger events."""
    workflow_name: str
    trigger_type: str            # "cron" | "webhook" | "event" | "manual"
    payload: Dict[str, Any] = Field(default_factory=dict)
    context: Dict[str, Any] = Field(default_factory=dict)
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    requires_approval: bool = False


class ApprovalRequest(BaseModel):
    """Human-in-the-loop approval request for high-risk workflow actions."""
    approval_id: str
    workflow_name: str
    risk_level: str              # LOW | MEDIUM | HIGH | CRITICAL
    description: str
    requested_by: str
    action_payload: Dict[str, Any] = Field(default_factory=dict)
    status: str = "PENDING"      # PENDING | APPROVED | REJECTED
    created_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


# ────────────────────────────────────────────────────────────────
# Notification Service Models
# ────────────────────────────────────────────────────────────────

class Notification(BaseModel):
    """Notification payload dispatched by the notification service."""
    notification_id: str
    channel: str                 # "email" | "slack" | "discord" | "webhook"
    recipient: str
    subject: str
    body: str
    priority: str = "NORMAL"    # CRITICAL | HIGH | NORMAL | LOW
    sent_at: Optional[str] = None


# ────────────────────────────────────────────────────────────────
# Analytics Service Models
# ────────────────────────────────────────────────────────────────

class TelemetryEvent(BaseModel):
    """Single telemetry event tracked by the analytics service."""
    event_id: str
    event_type: str
    source: str                  # "ceo_ai" | "n8n" | "frontend" | "voice"
    metadata: Dict[str, Any] = Field(default_factory=dict)
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
