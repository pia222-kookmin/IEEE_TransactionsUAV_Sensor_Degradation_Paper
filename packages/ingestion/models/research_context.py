"""Data models for Context-Aware Literature Harvesting (Phase 1 Upgrade)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ResearchContextInput(BaseModel):
    """User input representing research topic and data characteristics in natural language."""
    topic_description: str = Field(..., description="Natural language description of research problem and goal")
    data_characteristics: str = Field(..., description="Modality, scale, noise, distribution, or constraints of user's data")
    domain_constraints: Optional[str] = Field(None, description="Domain specific requirements (e.g. medical, finance, IoT, robotics)")
    target_venue: Optional[str] = Field("IEEE Transactions / Top-Tier AI", description="Target journal or conference")
    max_papers: int = Field(10, ge=1, le=500, description="Total target papers to harvest")


class HarvestedPaperScore(BaseModel):
    """Scoring breakdown for harvested candidate paper."""
    topic_fit_score: float = Field(..., ge=0.0, le=100.0, description="Semantic and problem alignment (40%)")
    data_compatibility_score: float = Field(..., ge=0.0, le=100.0, description="Modality and dataset characteristic fit (30%)")
    venue_prestige_score: float = Field(..., ge=0.0, le=100.0, description="Citation momentum and top-tier venue alignment (30%)")
    composite_score: float = Field(..., ge=0.0, le=100.0, description="Weighted composite score")
    fit_rationale: str


class HarvestedPaperRecord(BaseModel):
    """Curated paper item harvested across academic channels."""
    paper_id: str
    title: str
    authors: List[str] = Field(default_factory=list)
    abstract: str = ""
    year: Optional[int] = None
    venue: Optional[str] = None
    doi: Optional[str] = None
    arxiv_id: Optional[str] = None
    pdf_url: Optional[str] = None
    source_channels: List[str] = Field(default_factory=list)
    score: HarvestedPaperScore


class ContextHarvestResult(BaseModel):
    """Overall outcome of the context-aware harvesting process."""
    harvest_id: str
    timestamp: str
    context: ResearchContextInput
    generated_queries: Dict[str, List[str]] = Field(default_factory=dict)
    total_raw_collected: int
    duplicates_merged_count: int
    final_curated_papers: List[HarvestedPaperRecord] = Field(default_factory=list)
