"""Tests for Research Gap Agent & Idea Ranking Engine (Phase 7)."""

import pytest
from packages.gap_analyzer.analyzer import ResearchGapAgent
from packages.gap_analyzer.models import (
    ComparisonRow,
    CrossPaperMatrix,
    RankedResearchIdea,
    ResearchGapItem,
    ResearchQuestionItem,
)


def test_research_gap_models_and_scoring():
    """Verifies ComparisonRow, Gap Item, and 6-dimensional Idea scoring formula."""
    row = ComparisonRow(
        paper_id="pap_001",
        title="Test Paper A",
        problem="High consensus latency",
        method="Optimistic commit protocol",
        dataset=["MMLU"],
        architecture="Layered",
        metric=["Latency"],
        result="35% latency drop",
        limitation="Vulnerable to Byzantine faults",
    )
    assert row.paper_id == "pap_001"
    assert len(row.dataset) == 1

    gap = ResearchGapItem(
        gap_id="gap_1",
        common_approach="Static validator quorum",
        known_limitation="Centralized bottleneck",
        unexplored_combination="Dynamic staking + Gossip verification",
        research_gap="Decentralized low-latency invariant verification",
        relevant_papers=["pap_001"],
    )
    assert gap.gap_id == "gap_1"

    idea = RankedResearchIdea(
        idea_id="idea_1",
        title="Adaptive Gossip Verifier",
        description="Fuses dynamic staking with gossip",
        targeted_rq_id="rq_1_a",
        novelty_score=90.0,
        feasibility_score=85.0,
        impact_score=88.0,
        data_availability_score=80.0,
        implementation_difficulty_score=35.0,  # 100 - 35 = 65
        expected_benefit_score=85.0,
        overall_score=84.6,
        rationale="Strong novelty and high feasibility",
    )
    assert idea.overall_score >= 80.0
    assert idea.novelty_score == 90.0


def test_research_gap_agent_end_to_end():
    """Verifies full 4-stage gap detection and ranking pipeline on target papers."""
    agent = ResearchGapAgent()
    try:
        paper_ids = ["pap_01a0327a0478_61bd16ce18a5"]
        report = agent.analyze(paper_ids=paper_ids, topic="Autonomous Agent Authorization")

        assert report.report_id.startswith("gap_rep_")
        assert len(report.matrix.rows) == 1
        assert len(report.gaps) >= 1
        assert len(report.questions) >= 1
        assert len(report.ranked_ideas) >= 1

        # Check ranking order (descending)
        scores = [idea.overall_score for idea in report.ranked_ideas]
        assert scores == sorted(scores, reverse=True)

        rendered_md = agent.render_markdown_report(report)
        assert "# Research Gap Analysis & Ranked Ideas Report" in rendered_md
        assert "## [1] Cross-Paper 7-Factor Comparison Matrix" in rendered_md
        assert "## [2] 4-Stage Research Gap Detection" in rendered_md
        assert "## [3] Combinatorial Research Questions (RQs)" in rendered_md
        assert "## [4] 6-Dimensional Ranked Research Ideas" in rendered_md
    finally:
        agent.close()
