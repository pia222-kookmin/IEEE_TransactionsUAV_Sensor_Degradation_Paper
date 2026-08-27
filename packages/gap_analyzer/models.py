"""Data Models for Research Gap Analysis and Idea Ranking (Phase 7)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ComparisonRow(BaseModel):
    """Structured 7-factor comparative breakdown for an individual paper."""
    paper_id: str
    title: str
    problem: str
    method: str
    dataset: List[str] = Field(default_factory=list)
    architecture: str
    metric: List[str] = Field(default_factory=list)
    result: str
    limitation: str


class CrossPaperMatrix(BaseModel):
    """Multi-paper comparison matrix across 7 dimensions."""
    topic: str
    papers_count: int
    rows: List[ComparisonRow] = Field(default_factory=list)


class ResearchGapItem(BaseModel):
    """4-stage gap detection item."""
    gap_id: str
    common_approach: str
    known_limitation: str
    unexplored_combination: str
    research_gap: str
    relevant_papers: List[str] = Field(default_factory=list)


class ResearchQuestionItem(BaseModel):
    """Combinatorial research question formulated from identified gaps."""
    rq_id: str
    question: str
    rq_type: str  # 'method_improvement', 'combinatorial_fusion', 'limitation_remedy'
    hypothesis: str
    targeted_gap_id: str
    target_papers: List[str] = Field(default_factory=list)


class RankedResearchIdea(BaseModel):
    """6-dimensionally scored and ranked forward research proposal."""
    idea_id: str
    title: str
    description: str
    targeted_rq_id: str

    # 6-Dimensional Evaluation Scores (0.0 to 100.0)
    novelty_score: float = Field(..., ge=0.0, le=100.0, description="Weight: 30%")
    feasibility_score: float = Field(..., ge=0.0, le=100.0, description="Weight: 20%")
    impact_score: float = Field(..., ge=0.0, le=100.0, description="Weight: 20%")
    data_availability_score: float = Field(..., ge=0.0, le=100.0, description="Weight: 10%")
    implementation_difficulty_score: float = Field(..., ge=0.0, le=100.0, description="Weight: 10% (Penalty / Inverted)")
    expected_benefit_score: float = Field(..., ge=0.0, le=100.0, description="Weight: 10%")

    overall_score: float = Field(..., ge=0.0, le=100.0)
    rationale: str


class ResearchGapAnalysisReport(BaseModel):
    """Master research gap synthesis report."""
    report_id: str
    topic: str
    created_at: str
    matrix: CrossPaperMatrix
    gaps: List[ResearchGapItem] = Field(default_factory=list)
    questions: List[ResearchQuestionItem] = Field(default_factory=list)
    ranked_ideas: List[RankedResearchIdea] = Field(default_factory=list)
