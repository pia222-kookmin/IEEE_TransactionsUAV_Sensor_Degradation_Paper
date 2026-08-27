"""Unit tests for Research Ontology entities and validation rules."""

from datetime import date
import pytest

from packages.core.ontology.entities import (
    ArtifactType,
    Claim,
    ClaimStatus,
    CodeRepository,
    DatasetBenchmark,
    EvidenceSpan,
    ExperimentRun,
    ExperimentStatus,
    LearningAsset,
    Method,
    MetricResult,
    Paper,
    ResearchArtifact,
    ResearchHypothesis,
    TargetAudienceLevel,
)
from packages.core.ontology.relations import OntologyRelation, RelationType
from packages.core.ontology.validators import OntologyValidator


def test_research_artifact_creation():
    artifact = ResearchArtifact(
        artifact_type=ArtifactType.PAPER,
        url="https://arxiv.org/abs/2301.00001",
        arxiv_id="2301.00001",
        content_hash="abc123def45678901234567890abcdef",
        source_name="arxiv",
    )
    assert artifact.id is not None
    assert artifact.artifact_type == ArtifactType.PAPER
    assert artifact.content_hash.startswith("abc123")


def test_paper_and_method_entity():
    paper = Paper(
        title="Evidence-First Multi-Agent Research System",
        abstract="We introduce a novel architecture for grounding scientific discovery.",
        published_date=date(2026, 1, 15),
        fields_of_study=["Computer Science", "Artificial Intelligence"],
        venue="IEEE Transactions on Neural Networks and Learning Systems",
        authors=["Author One", "Author Two"],
    )
    method = Method(
        name="Grounding-Guided Synthesis",
        problem_definition="Extracting reproducible claims from unstructured scientific text",
        proposed_in_paper_id=paper.id,
    )
    assert paper.title.startswith("Evidence-First")
    assert method.proposed_in_paper_id == paper.id


def test_rule_1_evidence_first_claim():
    """Rule 1: Claim은 최소 하나 이상의 EvidenceSpan 없이는 VERIFIED가 될 수 없다."""
    evidence = EvidenceSpan(
        artifact_id="art-123",
        quote_text="The proposed method shows 15% reduction in hallucination rate.",
        page_number=4,
        section_name="Results",
    )

    # Valid verified claim
    valid_claim = Claim(
        statement="Hallucination rate is reduced by 15%.",
        status=ClaimStatus.VERIFIED,
        evidence_span_ids=[evidence.id],
    )
    issues = OntologyValidator.validate_claim(valid_claim)
    assert len(issues) == 0

    # Invalid verified claim without evidence
    unsupported_claim = Claim(
        statement="This model solves all math problems perfectly.",
        status=ClaimStatus.VERIFIED,
        evidence_span_ids=[],
    )
    issues = OntologyValidator.validate_claim(unsupported_claim)
    assert len(issues) == 1
    assert issues[0].rule_name == "RULE_1_EVIDENCE_FIRST_CLAIM"
    assert issues[0].severity == "ERROR"


def test_rule_2_metric_result_validation():
    """Rule 2: 성능 Result는 Dataset, Metric, 실행/논문 조건을 함께 가져야 비교 가능하다."""
    dataset = DatasetBenchmark(name="MMLU", task="QA", version="v1")
    
    # Valid result
    valid_result = MetricResult(
        metric_name="Accuracy",
        value=89.5,
        unit="%",
        condition={"shots": 5, "precision": "fp16"},
        dataset_id=dataset.id,
    )
    issues = OntologyValidator.validate_metric_result(valid_result)
    assert len(issues) == 0

    # Missing dataset_id
    invalid_result = MetricResult(
        metric_name="Accuracy",
        value=89.5,
        condition={},
        dataset_id=None,
    )
    issues = OntologyValidator.validate_metric_result(invalid_result)
    assert any(i.severity == "ERROR" and "dataset_id" in i.message for i in issues)


def test_rule_3_hypothesis_validation():
    """Rule 3: Hypothesis는 관련 논문/근거 및 평가 계획 연결 검증."""
    valid_hypo = ResearchHypothesis(
        scope="Agent Coordination",
        question="Can role-gated consensus reduce contradictory knowledge propagation?",
        hypothesis_statement="Role-gated agent consensus reduces contradiction propagation by > 20%.",
        novelty_rationale="Prior multi-agent debate lacks explicit ontology-grounded evidence spans.",
        verification_plan="Run benchmark evaluation on 50 contradictory claims across 5 domains.",
        motivated_by_paper_ids=["paper-1"],
    )
    issues = OntologyValidator.validate_hypothesis(valid_hypo)
    assert len(issues) == 0

    # Missing verification plan
    invalid_hypo = ResearchHypothesis(
        scope="Agent Coordination",
        question="Why do models hallucinate?",
        hypothesis_statement="Models hallucinate because of loss formulation.",
        novelty_rationale="General knowledge.",
        verification_plan="",
    )
    issues = OntologyValidator.validate_hypothesis(invalid_hypo)
    assert any(i.rule_name == "RULE_3_HYPOTHESIS_VERIFICATION_PLAN" for i in issues)


def test_rule_4_provenance_traceability():
    """Rule 4: 모든 파생 산출물은 DERIVED_FROM 체인을 통해 역추적 가능해야 한다."""
    parent_art = ResearchArtifact(
        artifact_type=ArtifactType.PAPER,
        content_hash="parent1234567890abcdef1234567890",
    )
    child_art = ResearchArtifact(
        artifact_type=ArtifactType.EXPERIMENT_OUTPUT,
        content_hash="child1234567890abcdef1234567890",
        parent_artifact_ids=[parent_art.id],
    )
    
    known_ids = {parent_art.id, child_art.id}
    issues = OntologyValidator.validate_artifact_provenance(child_art, known_ids)
    assert len(issues) == 0

    # Broken parent reference
    broken_art = ResearchArtifact(
        artifact_type=ArtifactType.EXPERIMENT_OUTPUT,
        content_hash="broken1234567890abcdef1234567890",
        parent_artifact_ids=["non-existent-id"],
    )
    issues = OntologyValidator.validate_artifact_provenance(broken_art, known_ids)
    assert len(issues) == 1
    assert issues[0].rule_name == "RULE_4_PROVENANCE_TRACEABILITY"
