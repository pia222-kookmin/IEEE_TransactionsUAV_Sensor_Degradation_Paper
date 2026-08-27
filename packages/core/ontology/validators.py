"""Ontology Validation Rules and Invariant Checking Engine (Phase 0).

Implements the essential validation rules defined in Section 5 of
docs/PHASE_0_SYSTEM_ARCHITECTURE.md.
"""

from __future__ import annotations

from typing import List, Optional, Set
from pydantic import BaseModel, Field

from packages.core.ontology.entities import (
    Claim,
    ClaimStatus,
    MetricResult,
    ResearchArtifact,
    ResearchHypothesis,
)


class ValidationIssue(BaseModel):
    rule_name: str
    entity_id: str
    entity_type: str
    severity: str = Field(default="ERROR", description="ERROR, WARNING, INFO")
    message: str


class OntologyValidationResult(BaseModel):
    is_valid: bool
    issues: List[ValidationIssue] = Field(default_factory=list)

    def add_issue(self, rule_name: str, entity_id: str, entity_type: str, message: str, severity: str = "ERROR") -> None:
        self.issues.append(
            ValidationIssue(
                rule_name=rule_name,
                entity_id=entity_id,
                entity_type=entity_type,
                severity=severity,
                message=message,
            )
        )
        if severity == "ERROR":
            self.is_valid = False


class OntologyValidator:
    """Validator enforcing scientific ontology constraints and evidence-first rules."""

    @classmethod
    def validate_claim(cls, claim: Claim) -> List[ValidationIssue]:
        """Rule 1: Claim은 최소 하나 이상의 EvidenceSpan 없이는 'VERIFIED' 상태가 될 수 없다."""
        issues = []
        if claim.status == ClaimStatus.VERIFIED and not claim.evidence_span_ids:
            issues.append(
                ValidationIssue(
                    rule_name="RULE_1_EVIDENCE_FIRST_CLAIM",
                    entity_id=claim.id,
                    entity_type="Claim",
                    severity="ERROR",
                    message=f"Claim '{claim.id}' is marked as VERIFIED but lacks any supporting EvidenceSpan.",
                )
            )
        return issues

    @classmethod
    def validate_metric_result(cls, result: MetricResult) -> List[ValidationIssue]:
        """Rule 2: 성능 Result는 Dataset, Metric, 실행/논문 조건을 함께 가져야 비교 가능하다."""
        issues = []
        if not result.metric_name or not result.metric_name.strip():
            issues.append(
                ValidationIssue(
                    rule_name="RULE_2_RESULT_SPECIFICATION",
                    entity_id=result.id,
                    entity_type="MetricResult",
                    severity="ERROR",
                    message=f"MetricResult '{result.id}' is missing a valid metric_name.",
                )
            )
        if not result.dataset_id:
            issues.append(
                ValidationIssue(
                    rule_name="RULE_2_RESULT_SPECIFICATION",
                    entity_id=result.id,
                    entity_type="MetricResult",
                    severity="ERROR",
                    message=f"MetricResult '{result.id}' must be tied to a specific dataset_id for comparability.",
                )
            )
        if not result.condition:
            issues.append(
                ValidationIssue(
                    rule_name="RULE_2_RESULT_SPECIFICATION",
                    entity_id=result.id,
                    entity_type="MetricResult",
                    severity="WARNING",
                    message=f"MetricResult '{result.id}' condition dictionary is empty. Evaluation conditions are recommended for reproducibility.",
                )
            )
        return issues

    @classmethod
    def validate_hypothesis(cls, hypothesis: ResearchHypothesis) -> List[ValidationIssue]:
        """Rule 3: Hypothesis는 관련 논문·상충/지지 증거·평가 계획을 연결해야 유효하다."""
        issues = []
        if not hypothesis.verification_plan or not hypothesis.verification_plan.strip():
            issues.append(
                ValidationIssue(
                    rule_name="RULE_3_HYPOTHESIS_VERIFICATION_PLAN",
                    entity_id=hypothesis.id,
                    entity_type="ResearchHypothesis",
                    severity="ERROR",
                    message=f"Hypothesis '{hypothesis.id}' must provide a concrete verification_plan before entering review queue.",
                )
            )
        if not hypothesis.motivated_by_paper_ids and not hypothesis.supporting_evidence_ids:
            issues.append(
                ValidationIssue(
                    rule_name="RULE_3_HYPOTHESIS_GROUNDING",
                    entity_id=hypothesis.id,
                    entity_type="ResearchHypothesis",
                    severity="WARNING",
                    message=f"Hypothesis '{hypothesis.id}' has no linked motivated_by_paper_ids or supporting_evidence_ids.",
                )
            )
        return issues

    @classmethod
    def validate_artifact_provenance(
        cls, artifact: ResearchArtifact, known_artifact_ids: Optional[Set[str]] = None
    ) -> List[ValidationIssue]:
        """Rule 4: 모든 파생 산출물은 DERIVED_FROM 체인을 통해 원천 artifact까지 역추적 가능해야 한다."""
        issues = []
        if not artifact.content_hash or len(artifact.content_hash) < 16:
            issues.append(
                ValidationIssue(
                    rule_name="RULE_4_ARTIFACT_CONTENT_HASH",
                    entity_id=artifact.id,
                    entity_type="ResearchArtifact",
                    severity="ERROR",
                    message=f"Artifact '{artifact.id}' must contain a valid content_hash.",
                )
            )
        if known_artifact_ids is not None:
            for parent_id in artifact.parent_artifact_ids:
                if parent_id not in known_artifact_ids:
                    issues.append(
                        ValidationIssue(
                            rule_name="RULE_4_PROVENANCE_TRACEABILITY",
                            entity_id=artifact.id,
                            entity_type="ResearchArtifact",
                            severity="ERROR",
                            message=f"Artifact '{artifact.id}' references non-existent parent artifact '{parent_id}'.",
                        )
                    )
        return issues
