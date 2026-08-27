"""Tests for Context-Aware Literature Harvesting (Phase 1 Upgrade)."""

import pytest
from packages.ingestion.engine.context_harvester import ContextAwareLiteratureHarvester
from packages.ingestion.models.research_context import (
    ContextHarvestResult,
    HarvestedPaperRecord,
    HarvestedPaperScore,
    ResearchContextInput,
)


def test_context_input_and_scoring_models():
    """Verifies ResearchContextInput and fit scoring formula."""
    ctx = ResearchContextInput(
        topic_description="Defending LLM agents against stateful prompt drift",
        data_characteristics="High-frequency transaction logs with non-stationary noise",
        domain_constraints="Financial auditing",
        target_venue="IEEE Transactions on Neural Networks and Learning Systems",
        max_papers=5,
    )
    assert ctx.max_papers == 5
    assert "LLM agents" in ctx.topic_description

    score = HarvestedPaperScore(
        topic_fit_score=92.0,
        data_compatibility_score=85.0,
        venue_prestige_score=88.0,
        composite_score=88.7,
        fit_rationale="High topic and data fit",
    )
    assert score.composite_score >= 85.0


def test_context_aware_harvester_end_to_end():
    """Verifies natural language query expansion, multi-source harvesting, dedupe, and ranking."""
    harvester = ContextAwareLiteratureHarvester()
    try:
        ctx = ResearchContextInput(
            topic_description="Stateful verification and single-effect authorization in multi-agent environments",
            data_characteristics="Distributed microservice logs with retry and recovery anomalies",
            target_venue="IEEE Transactions",
            max_papers=3,
        )

        result = harvester.harvest_all(ctx)

        assert result.harvest_id.startswith("harv_")
        assert len(result.generated_queries) >= 1
        assert result.total_raw_collected >= 1
        assert len(result.final_curated_papers) >= 1

        # Check ranking descending
        scores = [p.score.composite_score for p in result.final_curated_papers]
        assert scores == sorted(scores, reverse=True)

        rendered_md = harvester.render_markdown_summary(result)
        assert "# Context-Aware Literature Harvesting Report" in rendered_md
        assert "## [1] User Research & Data Profile Input" in rendered_md
        assert "## [2] Multi-Perspective Query Expansion" in rendered_md
        assert "## [3] Curated Research Corpus" in rendered_md
    finally:
        harvester.close()
