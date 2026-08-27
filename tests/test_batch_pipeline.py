"""Tests for Large-Scale Multi-Paper Batch Ingestion Pipeline (Phase 8)."""

import pytest
from packages.batch.models import (
    BatchPaperItem,
    BatchRunConfig,
    PaperProcessingTier,
)
from packages.batch.orchestrator import BatchResearchPipeline
from packages.batch.processor import BatchDocumentProcessor


def test_batch_models_and_tier_assignment():
    """Verifies Batch models and 2-stage tier categorization."""
    papers = [
        BatchPaperItem(paper_id=f"pap_{i}", title=f"Paper {i}", overall_score=float(i * 10))
        for i in range(10)
    ]
    processor = BatchDocumentProcessor()
    tiered_papers = processor.assign_tiers(papers, tier1_ratio=0.3)

    t1_count = sum(1 for p in tiered_papers if p.tier == PaperProcessingTier.TIER_1_CORE)
    t2_count = sum(1 for p in tiered_papers if p.tier == PaperProcessingTier.TIER_2_BACKGROUND)

    assert t1_count == 3
    assert t2_count == 7
    # Top scored papers should be Tier 1
    assert tiered_papers[0].paper_id == "pap_9"
    assert tiered_papers[0].tier == PaperProcessingTier.TIER_1_CORE


def test_batch_pipeline_end_to_end():
    """Verifies full batch pipeline execution on multi-paper research context."""
    pipeline = BatchResearchPipeline()
    try:
        config = BatchRunConfig(
            topic_description="AI drone motor fault prediction and RUL estimation",
            data_characteristics="High frequency vibration and temperature telemetry",
            target_count=3,
            tier1_ratio=0.34,
            max_concurrency=2,
        )

        summary = pipeline.run_pipeline(config)

        assert summary.run_id.startswith("batch_")
        assert summary.total_targeted >= 1
        assert summary.successful_downloads >= 1
        assert summary.successful_indexed >= 1
        assert summary.comparison_matrix_rows >= 1
        assert "# Large-Scale Batch Research Ingestion Report" in summary.report_markdown
        assert "## [1] Batch Ingestion Statistics" in summary.report_markdown
        assert "## [2] Processed Papers Roster" in summary.report_markdown
    finally:
        pipeline.close()
