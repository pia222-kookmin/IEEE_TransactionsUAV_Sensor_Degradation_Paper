"""Data models for Large-Scale Multi-Paper Batch Pipeline (Phase 8)."""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class PaperProcessingTier(str, Enum):
    """Processing depth tier for batch ingestion."""
    TIER_1_CORE = "tier_1_core"  # Full 12-factor breakdown, equation extraction, claim-evidence grounding
    TIER_2_BACKGROUND = "tier_2_background"  # Fast abstract/section summary, citation graph indexing


class BatchPaperItem(BaseModel):
    """Individual paper status within a large-scale batch execution."""
    paper_id: str
    title: str
    pdf_url: Optional[str] = None
    local_pdf_path: Optional[str] = None
    tier: PaperProcessingTier = PaperProcessingTier.TIER_2_BACKGROUND
    
    # Execution Flags
    download_status: str = "pending"  # 'pending', 'downloaded', 'cached', 'failed'
    parse_status: str = "pending"     # 'pending', 'parsed', 'failed'
    index_status: str = "pending"     # 'pending', 'indexed', 'failed'
    
    overall_score: Optional[float] = None
    error_message: Optional[str] = None
    structured_data: Optional[Dict[str, Any]] = None


class BatchRunConfig(BaseModel):
    """Configuration for batch harvesting and deep reading execution."""
    topic_description: str
    data_characteristics: str
    target_count: int = Field(10, ge=1, le=500)
    tier1_ratio: float = Field(0.3, ge=0.1, le=1.0, description="Ratio of papers designated for Tier 1 deep reading")
    max_concurrency: int = Field(5, ge=1, le=20, description="Max concurrent async downloads")
    use_local_llm: bool = Field(True, description="Utilize local Ollama for zero-cost batch processing")


class BatchRunState(BaseModel):
    """Stateful checkpoint tracking multi-paper batch progress."""
    run_id: str
    created_at: str
    updated_at: str
    status: str = "initialized"  # 'harvesting', 'downloading', 'processing', 'indexing', 'completed', 'failed'
    config: BatchRunConfig
    papers: List[BatchPaperItem] = Field(default_factory=list)
    total_downloaded: int = 0
    total_parsed: int = 0
    total_indexed: int = 0


class BatchProcessingSummary(BaseModel):
    """Final summary of the batch reading and analysis run."""
    run_id: str
    topic: str
    total_targeted: int
    tier1_core_count: int
    tier2_background_count: int
    successful_downloads: int
    successful_indexed: int
    comparison_matrix_rows: int
    report_markdown: str
