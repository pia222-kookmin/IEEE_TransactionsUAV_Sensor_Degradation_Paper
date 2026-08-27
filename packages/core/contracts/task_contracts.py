"""Multi-Agent Task Contracts and Audit Schema (Phase 0).

Implements role definitions, standard task request/response contracts,
and audit logs defined in Section 7 of docs/PHASE_0_SYSTEM_ARCHITECTURE.md.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import uuid4

from pydantic import BaseModel, Field


class AgentRole(str, Enum):
    SCOUT = "scout"
    CURATOR = "curator"
    ANALYST = "analyst"
    SYNTHESIZER = "synthesizer"
    GAP_AGENT = "gap_agent"
    LEARNING_AGENT = "learning_agent"
    CODE_AGENT = "code_agent"
    EXPERIMENT_AGENT = "experiment_agent"
    REVIEWER = "reviewer"
    REPORTER = "reporter"


class TaskStatus(str, Enum):
    SUBMITTED = "submitted"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    REJECTED = "rejected"


class TaskRequest(BaseModel):
    """Standardized task dispatch request for any agent worker."""
    task_id: str = Field(default_factory=lambda: str(uuid4()))
    role: AgentRole
    input_artifact_ids: List[str] = Field(default_factory=list)
    parameters: Dict[str, Any] = Field(default_factory=dict)
    prompt_template_id: Optional[str] = None
    prompt_version: str = "1.0.0"
    model_name: Optional[str] = None
    policy_profile: str = "default_safe"
    require_human_gate: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class TaskResult(BaseModel):
    """Standardized result returned by an agent worker upon completion."""
    task_id: str
    role: AgentRole
    status: TaskStatus = TaskStatus.COMPLETED
    output_artifact_ids: List[str] = Field(default_factory=list)
    output_entities: Dict[str, List[Dict[str, Any]]] = Field(
        default_factory=dict,
        description="Structured entities generated (e.g. claims, papers, summaries)"
    )
    grounding_evidence_ids: List[str] = Field(
        default_factory=list,
        description="EvidenceSpan IDs proving outputs are grounded"
    )
    execution_time_seconds: float = 0.0
    error_message: Optional[str] = None
    completed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class TaskAuditLog(BaseModel):
    """Immutable audit record for reproducibility and accountability."""
    audit_id: str = Field(default_factory=lambda: str(uuid4()))
    task_id: str
    role: AgentRole
    model_name: Optional[str] = None
    prompt_version: str
    input_artifact_ids: List[str] = Field(default_factory=list)
    output_artifact_ids: List[str] = Field(default_factory=list)
    grounding_evidence_ids: List[str] = Field(default_factory=list)
    status: TaskStatus
    approval_granted_by: Optional[str] = None
    approval_timestamp: Optional[datetime] = None
    cost_usd: float = 0.0
    token_usage: Dict[str, int] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
