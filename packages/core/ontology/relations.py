"""Ontology Relations and Graph Link Definitions (Phase 0).

Defines explicit relationship types connecting ontology entities as specified in
Section 5 of docs/PHASE_0_SYSTEM_ARCHITECTURE.md.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Optional
from uuid import uuid4

from pydantic import BaseModel, Field


class RelationType(str, Enum):
    # Artifact relations
    HAS_VERSION = "HAS_VERSION"
    CITES = "CITES"
    IMPLEMENTS = "IMPLEMENTS"
    REPRODUCES = "REPRODUCES"
    DERIVED_FROM = "DERIVED_FROM"

    # Paper & Method relations
    PROPOSES = "PROPOSES"
    IMPROVES = "IMPROVES"
    COMPARED_WITH = "COMPARED_WITH"

    # Evidence & Claim relations
    EVIDENCE_FOR = "EVIDENCE_FOR"
    SUPPORTED_BY = "SUPPORTED_BY"
    CONTRADICTED_BY = "CONTRADICTED_BY"

    # Evaluation relations
    EVALUATES_ON = "EVALUATES_ON"
    USES_DATASET = "USES_DATASET"
    REPORTS_METRIC = "REPORTS_METRIC"
    MEASURED_BY = "MEASURED_BY"
    UNDER_CONDITION = "UNDER_CONDITION"

    # Hypothesis & Experiment relations
    MOTIVATED_BY = "MOTIVATED_BY"
    TESTED_BY = "TESTED_BY"
    TESTS = "TESTS"
    GENERATES = "GENERATES"


class OntologyRelation(BaseModel):
    """Explicit directed relation link between two ontology entities with provenance."""
    id: str = Field(default_factory=lambda: str(uuid4()))
    source_entity_id: str = Field(description="Originating entity ID")
    source_entity_type: str = Field(description="e.g. Paper, Method, Claim, Artifact")
    relation_type: RelationType
    target_entity_id: str = Field(description="Target entity ID")
    target_entity_type: str = Field(description="e.g. Dataset, Metric, EvidenceSpan")
    weight: float = Field(default=1.0, ge=0.0, le=1.0)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    provenance_task_id: Optional[str] = None
    extra_metadata: Dict[str, Any] = Field(default_factory=dict)
