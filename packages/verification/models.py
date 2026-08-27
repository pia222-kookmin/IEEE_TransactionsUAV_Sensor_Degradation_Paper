"""Reviewer and Verification Agent Data Models (Phase 13)."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional  # noqa: F401 (Optional used across models below)
from pydantic import BaseModel, Field


class VerificationVerdict(str, Enum):
    STRONG_ACCEPT = "STRONG_ACCEPT"
    ACCEPT = "ACCEPT"
    WEAK_ACCEPT = "WEAK_ACCEPT"
    BORDERLINE = "BORDERLINE"
    REJECT = "REJECT"
    STRONG_REJECT = "STRONG_REJECT"


class ClaimVerificationItem(BaseModel):
    claim_text: str
    paper_id: str
    target_page: int = 1
    target_table_or_section: str = "Table 1 / Section IV"
    verbatim_quote: str
    # NOTE: No success-biased default. A claim is UNVERIFIED until an engine
    # explicitly proves it against real registry/evidence data.
    is_verified: bool = False
    confidence_score: float = 0.0
    claimed_value: Optional[str] = None
    actual_value: Optional[str] = None
    discrepancy_note: Optional[str] = None


class CodeVerificationReport(BaseModel):
    target_code_path: str
    syntax_valid: bool = False
    unit_tests_passed: int = 0
    unit_tests_failed: int = 0
    integration_test_status: str = "NOT_RUN"
    runtime_execution_status: str = "NOT_RUN"
    all_tests_passed: bool = False
    detail_log: str = ""


class StatisticalAnalysisResult(BaseModel):
    metric_name: str
    baseline_mean: float
    proposed_mean: float
    sample_size: int = 0
    # NOTE: p_value=1.0 / is_statistically_significant=False are the "not yet
    # proven" defaults. A real engine must overwrite these with a computed value.
    p_value: Optional[float] = None
    t_statistic: Optional[float] = None
    wilcoxon_statistic: Optional[float] = None
    confidence_interval_95: List[float] = Field(default_factory=list)
    is_statistically_significant: bool = False
    computation_status: str = "NOT_COMPUTED"


class PeerReviewScorecard(BaseModel):
    review_id: str
    paper_or_plan_id: str
    soundness_score: float = 0.0
    novelty_score: float = 0.0
    empirical_rigor_score: float = 0.0
    clarity_score: float = 0.0
    impact_score: float = 0.0
    overall_score: float = 0.0
    verdict: VerificationVerdict = VerificationVerdict.STRONG_REJECT
    strengths: List[str] = Field(default_factory=list)
    weaknesses: List[str] = Field(default_factory=list)
    detailed_comments: str
    reviewed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
