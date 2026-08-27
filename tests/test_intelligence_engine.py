"""Unit and Integration tests for Paper Intelligence Engine (Phase 2)."""

import tempfile
from packages.ingestion.models.source_record import CanonicalPaper, SourceName
from packages.ingestion.storage.database import IngestionDatabase
from packages.intelligence.engine import PaperIntelligenceEngine
from packages.intelligence.extractors.evaluator import PaperEvaluator
from packages.intelligence.extractors.structure_extractor import StructureExtractor
from packages.intelligence.extractors.summarizer import MultiTierSummarizer
from packages.intelligence.models.structured_document import DocumentSection, StructuredDocument


def create_sample_structured_doc() -> StructuredDocument:
    full_text = """
Title: Scalable Multi-Agent Collaboration via Hierarchical Reflection

Abstract:
We propose ReflexAgent, a framework for coordinating autonomous LLM agents on complex coding tasks.

1. Introduction
Prior multi-agent approaches suffer from cascading hallucination and high communication overhead.

2. Method
ReflexAgent introduces a hierarchical reflection loop where a Meta-Critic validates intermediate code patches.

3. Experiments
We evaluate on SWE-bench and HumanEval, comparing against GPT-4 Baseline.

4. Results
ReflexAgent improves Pass@1 by 14.2% while reducing total token consumption by 30%.

5. Limitations
Requires strong base model reasoning; smaller 7B models exhibit degraded critique capabilities.

6. Conclusion
Hierarchical reflection significantly improves multi-agent task completion.
"""
    sections = {
        "abstract": DocumentSection(
            section_name="abstract",
            heading_text="Abstract",
            content="We propose ReflexAgent, a framework for coordinating autonomous LLM agents on complex coding tasks.",
            paragraphs=["We propose ReflexAgent, a framework for coordinating autonomous LLM agents on complex coding tasks."],
        ),
        "introduction": DocumentSection(
            section_name="introduction",
            heading_text="1. Introduction",
            content="Prior multi-agent approaches suffer from cascading hallucination and high communication overhead.",
            paragraphs=["Prior multi-agent approaches suffer from cascading hallucination and high communication overhead."],
        ),
        "method": DocumentSection(
            section_name="method",
            heading_text="2. Method",
            content="ReflexAgent introduces a hierarchical reflection loop where a Meta-Critic validates intermediate code patches.",
            paragraphs=["ReflexAgent introduces a hierarchical reflection loop where a Meta-Critic validates intermediate code patches."],
        ),
        "experiments": DocumentSection(
            section_name="experiments",
            heading_text="3. Experiments",
            content="We evaluate on SWE-bench and HumanEval, comparing against GPT-4 Baseline.",
            paragraphs=["We evaluate on SWE-bench and HumanEval, comparing against GPT-4 Baseline."],
        ),
        "results": DocumentSection(
            section_name="results",
            heading_text="4. Results",
            content="ReflexAgent improves Pass@1 by 14.2% while reducing total token consumption by 30%.",
            paragraphs=["ReflexAgent improves Pass@1 by 14.2% while reducing total token consumption by 30%."],
        ),
        "limitations": DocumentSection(
            section_name="limitations",
            heading_text="5. Limitations",
            content="Requires strong base model reasoning; smaller 7B models exhibit degraded critique capabilities.",
            paragraphs=["Requires strong base model reasoning; smaller 7B models exhibit degraded critique capabilities."],
        ),
    }
    return StructuredDocument(
        doc_id="pap_test_123",
        title="Scalable Multi-Agent Collaboration via Hierarchical Reflection",
        total_pages=5,
        full_text=full_text,
        sections=sections,
    )


def test_12_factor_structure_extraction():
    doc = create_sample_structured_doc()
    extractor = StructureExtractor()
    structure = extractor.extract_structure(doc)

    assert structure.paper_id == "pap_test_123"
    assert structure.problem is not None and len(structure.problem) > 0
    assert structure.motivation is not None
    assert structure.method is not None
    assert structure.result is not None
    assert isinstance(structure.dataset, list)
    assert isinstance(structure.metric, list)
    assert isinstance(structure.contribution, list)
    assert isinstance(structure.limitation, list)
    assert isinstance(structure.future_work, list)
    # Check evidence spans
    assert len(structure.evidence_spans) > 0


def test_3_tier_summarizer():
    doc = create_sample_structured_doc()
    summarizer = MultiTierSummarizer()
    summaries = summarizer.generate_summary(doc)

    assert summaries.paper_id == "pap_test_123"
    assert summaries.summary_10s is not None and len(summaries.summary_10s) > 0
    assert summaries.summary_5m is not None and len(summaries.summary_5m) > 0
    assert summaries.summary_30m is not None and len(summaries.summary_30m) > 0


def test_5_dimensional_evaluator():
    doc = create_sample_structured_doc()
    evaluator = PaperEvaluator()
    evaluation = evaluator.evaluate_paper(doc)

    assert evaluation.paper_id == "pap_test_123"
    assert 0.0 <= evaluation.relevance.score <= 100.0
    assert 0.0 <= evaluation.novelty.score <= 100.0
    assert 0.0 <= evaluation.technical.score <= 100.0
    assert 0.0 <= evaluation.implementation.score <= 100.0
    assert 0.0 <= evaluation.research_impact.score <= 100.0
    assert 0.0 <= evaluation.overall_score <= 100.0
    assert len(evaluation.key_strengths) > 0


def test_e2e_paper_intelligence_engine_and_db_persistence():
    with tempfile.TemporaryDirectory() as tmpdir:
        db = IngestionDatabase(f"sqlite:///{tmpdir}/test_intel.db")
        try:
            paper = CanonicalPaper(
                paper_id="pap_e2e_001",
                title="Scalable Multi-Agent Collaboration via Hierarchical Reflection",
                title_normalized="scalable multi agent collaboration via hierarchical reflection",
                abstract="We propose ReflexAgent, a framework for coordinating autonomous LLM agents on complex coding tasks.",
                source=SourceName.ARXIV,
            )
            db.save_canonical_paper(paper)

            engine = PaperIntelligenceEngine(db=db)
            result = engine.analyze_paper(paper.paper_id)

            assert result["paper_id"] == "pap_e2e_001"
            assert result["structure"] is not None
            assert result["summaries"] is not None
            assert result["evaluation"] is not None

            # Verify persisted in database
            loaded_analysis = db.load_paper_analysis("pap_e2e_001")
            assert loaded_analysis is not None
            assert loaded_analysis["paper_id"] == "pap_e2e_001"

            loaded_summary = db.load_paper_summary("pap_e2e_001")
            assert loaded_summary is not None
            assert len(loaded_summary["summary_10s"]) > 0

            loaded_eval = db.load_paper_evaluation("pap_e2e_001")
            assert loaded_eval is not None
            assert "overall_score" in loaded_eval
        finally:
            db.close()
