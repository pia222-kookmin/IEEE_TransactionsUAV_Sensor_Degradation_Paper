"""Research-to-Code Pipeline Data Models (Phase 11)."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class RepoType(str, Enum):
    OFFICIAL = "official"
    COMMUNITY_IMPLEMENTATION = "community_implementation"
    BENCHMARK_SUITE = "benchmark_suite"


class DiscoveredRepo(BaseModel):
    repo_url: str
    repo_name: str
    owner: str
    description: str = ""
    stars: int = 0
    forks: int = 0
    last_commit_date: Optional[str] = None
    repo_type: RepoType = RepoType.OFFICIAL
    primary_language: str = "Python"
    frameworks: List[str] = Field(default_factory=list)  # PyTorch, JAX, TensorFlow
    confidence_score: float = 0.95


class CodeAnalysisReport(BaseModel):
    paper_id: str
    repo_url: str
    architecture_overview: str
    entrypoints: List[str] = Field(default_factory=list)  # train.py, eval.py
    model_classes: List[str] = Field(default_factory=list)  # CausalFactorFusionNet, EKF
    dataset_loaders: List[str] = Field(default_factory=list)
    training_pipeline: Dict[str, Any] = Field(default_factory=dict)
    evaluation_metrics: List[str] = Field(default_factory=list)  # RMSE, F1, Latency
    dependencies: List[str] = Field(default_factory=list)
    cuda_version: str = "12.1"
    python_version: str = "3.10"


class GeneratedEnvSpec(BaseModel):
    target_dir: str
    has_environment_yml: bool = True
    has_requirements_txt: bool = True
    has_dockerfile: bool = True
    has_readme_md: bool = True
    created_files: List[str] = Field(default_factory=list)


class MetricComparison(BaseModel):
    metric_name: str  # RMSE, F1, Latency
    claimed_value: float
    observed_value: float
    unit: str = ""
    error_pct: float
    status: str  # MATCHED (<=5%), ACCEPTABLE (<=10%), MISMATCHED


class ReproductionReport(BaseModel):
    paper_id: str
    repo_url: str
    reproduction_status: str  # REPRODUCED_SUCCESS, PARTIAL, FAILED
    overall_confidence: float = 0.92
    metrics_table: List[MetricComparison] = Field(default_factory=list)
    summary: str
    generated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
