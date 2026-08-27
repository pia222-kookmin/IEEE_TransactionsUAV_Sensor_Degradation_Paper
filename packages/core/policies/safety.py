"""Safety, Approval, and Execution Policies Engine (Phase 0).

Implements governance rules specified in Section 8 of
docs/PHASE_0_SYSTEM_ARCHITECTURE.md.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from packages.core.contracts.task_contracts import AgentRole


class ActionRiskLevel(str, Enum):
    LOW = "low"            # Public API read, parsing, internal draft generation
    MEDIUM = "medium"      # External API with cost, isolated download
    HIGH = "high"          # Code execution, untrusted dataset download, external dispatch, manuscript claim


class ApprovalSubject(str, Enum):
    SYSTEM = "system"
    USER = "user"
    PRINCIPAL_INVESTIGATOR = "principal_investigator"


class SafetyCheckDecision(BaseModel):
    is_permitted: bool
    risk_level: ActionRiskLevel
    required_approver: ApprovalSubject
    reason: str
    requires_sandbox: bool = False


class PolicyEngine:
    """Evaluates task execution against security, financial, and academic safety gates."""

    AUTO_ALLOWED_ROLES = {
        AgentRole.SCOUT,
        AgentRole.CURATOR,
        AgentRole.ANALYST,
        AgentRole.SYNTHESIZER,
        AgentRole.GAP_AGENT,
        AgentRole.LEARNING_AGENT,
        AgentRole.REVIEWER,
    }

    RESTRICTED_ACTIONS = {
        "external_email_dispatch": (ActionRiskLevel.HIGH, ApprovalSubject.USER),
        "code_execution": (ActionRiskLevel.HIGH, ApprovalSubject.USER),
        "dataset_download_untrusted": (ActionRiskLevel.HIGH, ApprovalSubject.USER),
        "manuscript_submission": (ActionRiskLevel.HIGH, ApprovalSubject.PRINCIPAL_INVESTIGATOR),
        "paid_api_call": (ActionRiskLevel.MEDIUM, ApprovalSubject.SYSTEM),
    }

    def __init__(self, daily_budget_usd: float = 10.0):
        self.daily_budget_usd = daily_budget_usd
        self.current_daily_spend_usd: float = 0.0

    def evaluate_role_permission(self, role: AgentRole, action_name: str) -> SafetyCheckDecision:
        """Determines if an agent role can execute an action automatically or requires human approval."""
        if action_name in self.RESTRICTED_ACTIONS:
            risk, approver = self.RESTRICTED_ACTIONS[action_name]
            requires_sandbox = "code_execution" in action_name or "download" in action_name
            return SafetyCheckDecision(
                is_permitted=False,
                risk_level=risk,
                required_approver=approver,
                reason=f"Action '{action_name}' requires human approval from '{approver.value}' by safety policy.",
                requires_sandbox=requires_sandbox,
            )

        if role in self.AUTO_ALLOWED_ROLES:
            return SafetyCheckDecision(
                is_permitted=True,
                risk_level=ActionRiskLevel.LOW,
                required_approver=ApprovalSubject.SYSTEM,
                reason=f"Role '{role.value}' is authorized for internal analytical execution.",
                requires_sandbox=False,
            )

        if role == AgentRole.CODE_AGENT:
            return SafetyCheckDecision(
                is_permitted=False,
                risk_level=ActionRiskLevel.HIGH,
                required_approver=ApprovalSubject.USER,
                reason="Code Agent modifications require isolated workspace and user approval.",
                requires_sandbox=True,
            )

        if role == AgentRole.EXPERIMENT_AGENT:
            return SafetyCheckDecision(
                is_permitted=False,
                risk_level=ActionRiskLevel.HIGH,
                required_approver=ApprovalSubject.USER,
                reason="Experiment execution requires explicit user authorization and conda sandbox.",
                requires_sandbox=True,
            )

        if role == AgentRole.REPORTER and action_name == "dispatch_external":
            return SafetyCheckDecision(
                is_permitted=False,
                risk_level=ActionRiskLevel.HIGH,
                required_approver=ApprovalSubject.USER,
                reason="Sending external notifications/emails requires explicit user sign-off.",
                requires_sandbox=False,
            )

        return SafetyCheckDecision(
            is_permitted=True,
            risk_level=ActionRiskLevel.LOW,
            required_approver=ApprovalSubject.SYSTEM,
            reason="Standard read/internal action approved.",
            requires_sandbox=False,
        )

    def record_cost(self, cost_usd: float) -> bool:
        """Records API cost and enforces budget gate."""
        if self.current_daily_spend_usd + cost_usd > self.daily_budget_usd:
            return False
        self.current_daily_spend_usd += cost_usd
        return True
