"""Autonomous Experiment Agent Data Models (Phase 12)."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ExperimentStatus(str, Enum):
    PLANNED = "planned"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class ModelSpec(BaseModel):
    model_name: str
    model_type: str  # baseline, proposed_sota
    architecture: str
    entrypoint: str
    parameters_count: Optional[int] = None


class ExperimentPlan(BaseModel):
    plan_id: str
    research_question: str
    core_hypothesis: str
    target_dataset: str
    models_to_evaluate: List[ModelSpec] = Field(default_factory=list)
    hyperparameters: Dict[str, Any] = Field(default_factory=dict)
    target_metrics: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ExperimentMetrics(BaseModel):
    train_loss: float = 0.0
    val_loss: float = 0.0
    rmse_meters: float = 0.0
    f1_score: float = 0.0
    latency_ms: float = 0.0
    observability_rate_pct: float = 0.0


class ExperimentRunRecord(BaseModel):
    experiment_id: str
    plan_id: str
    model_name: str
    dataset_name: str
    status: ExperimentStatus = ExperimentStatus.COMPLETED
    hyperparameters: Dict[str, Any] = Field(default_factory=dict)
    metrics: ExperimentMetrics
    runtime_sec: float = 0.0
    # NOTE: No plausible-looking fake hardware/commit string. Must be filled by
    # the executor with real, dynamically-detected values (see executor.py).
    gpu_info: str = "UNKNOWN"
    checkpoint_path: Optional[str] = None
    git_commit: str = "unknown"
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None
