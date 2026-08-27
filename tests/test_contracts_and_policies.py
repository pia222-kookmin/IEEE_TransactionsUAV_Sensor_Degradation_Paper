"""Unit tests for Multi-Agent Task Contracts and Safety Policies."""

import pytest

from packages.core.contracts.task_contracts import (
    AgentRole,
    TaskAuditLog,
    TaskRequest,
    TaskResult,
    TaskStatus,
)
from packages.core.policies.safety import (
    ActionRiskLevel,
    ApprovalSubject,
    PolicyEngine,
)


def test_task_request_and_result_contract():
    req = TaskRequest(
        role=AgentRole.SCOUT,
        parameters={"query": "agentic AI", "limit": 10},
        prompt_version="1.0.0",
    )
    assert req.task_id is not None
    assert req.role == AgentRole.SCOUT

    res = TaskResult(
        task_id=req.task_id,
        role=AgentRole.SCOUT,
        status=TaskStatus.COMPLETED,
        output_artifact_ids=["art-1", "art-2"],
        execution_time_seconds=1.23,
    )
    assert res.task_id == req.task_id
    assert len(res.output_artifact_ids) == 2


def test_safety_policy_decisions():
    policy = PolicyEngine(daily_budget_usd=10.0)

    # 1. Analyst running internal summarization -> Auto allowed
    decision_analyst = policy.evaluate_role_permission(AgentRole.ANALYST, "summarize_paper")
    assert decision_analyst.is_permitted is True
    assert decision_analyst.risk_level == ActionRiskLevel.LOW
    assert decision_analyst.required_approver == ApprovalSubject.SYSTEM

    # 2. Experiment Agent running code -> Requires user approval & sandbox
    decision_exp = policy.evaluate_role_permission(AgentRole.EXPERIMENT_AGENT, "run_experiment")
    assert decision_exp.is_permitted is False
    assert decision_exp.risk_level == ActionRiskLevel.HIGH
    assert decision_exp.required_approver == ApprovalSubject.USER
    assert decision_exp.requires_sandbox is True

    # 3. External Email Dispatch -> Requires user approval
    decision_email = policy.evaluate_role_permission(AgentRole.REPORTER, "external_email_dispatch")
    assert decision_email.is_permitted is False
    assert decision_email.required_approver == ApprovalSubject.USER

    # 4. Manuscript Submission -> Requires Principal Investigator approval
    decision_paper = policy.evaluate_role_permission(AgentRole.REVIEWER, "manuscript_submission")
    assert decision_paper.is_permitted is False
    assert decision_paper.required_approver == ApprovalSubject.PRINCIPAL_INVESTIGATOR


def test_financial_budget_limit():
    policy = PolicyEngine(daily_budget_usd=5.0)
    assert policy.record_cost(3.0) is True
    assert policy.record_cost(1.5) is True
    # Exceeding budget limit (3.0 + 1.5 + 1.0 = 5.5 > 5.0)
    assert policy.record_cost(1.0) is False
