"""Research Ontology Core Entities (Phase 0).

Implements the minimum core ontology schema described in Section 5 of
docs/PHASE_0_SYSTEM_ARCHITECTURE.md.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import uuid4

from pydantic import BaseModel, Field


class ArtifactType(str, Enum):
    PAPER = "paper"
    CODE_REPO = "code_repo"
    DATASET = "dataset"
    BENCHMARK = "benchmark"
    NOTEBOOK = "notebook"
    DOCUMENT = "document"
    EXPERIMENT_OUTPUT = "experiment_output"


class ClaimStatus(str, Enum):
    CANDIDATE = "candidate"
    VERIFIED = "verified"
    CONTRADICTED = "contradicted"
    REJECTED = "rejected"


class ExperimentStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TargetAudienceLevel(str, Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    RESEARCHER = "researcher"


class BaseOntologyEntity(BaseModel):
    """Base class for all ontology entities with UUID, timestamps, and metadata."""
    id: str = Field(default_factory=lambda: str(uuid4()))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    extra_metadata: Dict[str, Any] = Field(default_factory=dict)


# 1. ResearchArtifact
class ResearchArtifact(BaseOntologyEntity):
    """Core artifact record representing raw or derivative research assets."""
    artifact_type: ArtifactType
    url: Optional[str] = None
    doi: Optional[str] = None
    arxiv_id: Optional[str] = None
    version: str = "v1"
    license: Optional[str] = None
    content_hash: str = Field(description="SHA-256 content hash of the raw/derived asset")
    source_name: Optional[str] = None
    parent_artifact_ids: List[str] = Field(default_factory=list, description="IDs of upstream artifacts (DERIVED_FROM)")


# 2. Paper
class Paper(BaseOntologyEntity):
    """Scientific paper entity with citation and venue metadata."""
    artifact_id: Optional[str] = Field(None, description="Linked ResearchArtifact ID")
    title: str
    abstract: str
    published_date: Optional[date] = None
    fields_of_study: List[str] = Field(default_factory=list)
    venue: Optional[str] = None
    authors: List[str] = Field(default_factory=list)
    doi: Optional[str] = None
    arxiv_id: Optional[str] = None
    primary_category: Optional[str] = None


# 3. CodeRepository
class CodeRepository(BaseOntologyEntity):
    """Source code repository linked to research methods or papers."""
    artifact_id: Optional[str] = Field(None, description="Linked ResearchArtifact ID")
    url: str
    commit_sha: Optional[str] = None
    language: Optional[str] = None
    license: Optional[str] = None
    status: str = Field(default="active", description="active, archived, verified")
    readme_summary: Optional[str] = None


# 4. Method
class Method(BaseOntologyEntity):
    """Scientific method, architecture, or algorithmic formulation."""
    name: str
    problem_definition: str
    input_spec: Optional[str] = None
    output_spec: Optional[str] = None
    assumptions: List[str] = Field(default_factory=list)
    proposed_in_paper_id: Optional[str] = None


# 5. EvidenceSpan
class EvidenceSpan(BaseOntologyEntity):
    """Exact citation or evidence span within an artifact for grounding claims."""
    artifact_id: str = Field(description="Source ResearchArtifact ID")
    quote_text: str = Field(description="Exact verbatim or structured text span")
    page_number: Optional[int] = None
    section_name: Optional[str] = None
    start_char_idx: Optional[int] = None
    end_char_idx: Optional[int] = None
    extraction_method: str = Field(default="automated_parser", description="automated_parser, manual, llm_analyst")


# 6. Claim
class Claim(BaseOntologyEntity):
    """Scientific or technical claim made by a paper or method."""
    statement: str
    strength: float = Field(default=1.0, ge=0.0, le=1.0, description="Claim certainty score 0.0 to 1.0")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0, description="Extraction confidence score")
    status: ClaimStatus = Field(default=ClaimStatus.CANDIDATE)
    evidence_span_ids: List[str] = Field(default_factory=list, description="Linked EvidenceSpan IDs supporting this claim")
    paper_id: Optional[str] = None
    method_id: Optional[str] = None


# 7. Dataset / Benchmark
class DatasetBenchmark(BaseOntologyEntity):
    """Dataset or benchmark suite used for evaluation."""
    name: str
    task: str
    version: str = "v1"
    license: Optional[str] = None
    splits: List[str] = Field(default_factory=lambda: ["train", "val", "test"])
    artifact_id: Optional[str] = None
    description: Optional[str] = None


# 8. Metric / Result
class MetricResult(BaseOntologyEntity):
    """Quantitative evaluation result measured on a benchmark."""
    metric_name: str = Field(description="e.g. Accuracy, F1, BLEU, Pass@1, Latency")
    value: float
    unit: Optional[str] = None
    condition: Dict[str, Any] = Field(default_factory=dict, description="Hardware, batch size, temperature, precision")
    random_seed: Optional[int] = None
    dataset_id: Optional[str] = None
    paper_id: Optional[str] = None
    method_id: Optional[str] = None
    experiment_run_id: Optional[str] = None


# 9. ResearchQuestion / Hypothesis
class ResearchHypothesis(BaseOntologyEntity):
    """Formulated research question and novel hypothesis candidate."""
    scope: str = Field(description="Topic/domain scope")
    question: str
    hypothesis_statement: str
    novelty_rationale: str
    verification_plan: str
    status: str = Field(default="candidate", description="candidate, approved, testing, rejected, confirmed")
    motivated_by_paper_ids: List[str] = Field(default_factory=list)
    supporting_evidence_ids: List[str] = Field(default_factory=list)
    conflicting_evidence_ids: List[str] = Field(default_factory=list)


# 10. Experiment / Run
class ExperimentRun(BaseOntologyEntity):
    """Execution run record of an experiment testing a hypothesis or method."""
    hypothesis_id: Optional[str] = None
    method_id: Optional[str] = None
    code_commit_sha: Optional[str] = None
    environment_info: Dict[str, Any] = Field(default_factory=dict, description="OS, Python, Conda packages")
    random_seed: int = 42
    status: ExperimentStatus = Field(default=ExperimentStatus.PENDING)
    output_artifact_ids: List[str] = Field(default_factory=list)
    execution_logs: Optional[str] = None


# 11. LearningAsset
class LearningAsset(BaseOntologyEntity):
    """Educational or implementation guide derived from verified research artifacts."""
    title: str
    target_audience: TargetAudienceLevel = TargetAudienceLevel.INTERMEDIATE
    learning_objectives: List[str] = Field(default_factory=list)
    content_markdown: str
    source_artifact_ids: List[str] = Field(default_factory=list, description="Grounding source artifact IDs")
    implementation_guide: Optional[str] = None
