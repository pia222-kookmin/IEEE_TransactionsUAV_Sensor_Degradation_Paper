"""Paper Intelligence Engine Facade (Phase 2).

Orchestrates PDF processing, 12-factor scientific structure extraction,
3-tier multi-level summarization, and 5-dimensional evaluation.
"""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any, Dict, Optional, Union

import requests

from packages.ingestion.models.source_record import CanonicalPaper
from packages.ingestion.storage.database import IngestionDatabase
from packages.intelligence.extractors.evaluator import PaperEvaluator
from packages.intelligence.extractors.llm_provider import HybridLLMRouter
from packages.intelligence.extractors.structure_extractor import StructureExtractor
from packages.intelligence.extractors.summarizer import MultiTierSummarizer
from packages.intelligence.models.analysis_results import (
    MultiTierSummary,
    PaperEvaluation,
    ScientificStructure,
)
from packages.intelligence.models.structured_document import StructuredDocument
from packages.intelligence.pdf.parser import PDFParser


class PaperIntelligenceEngine:
    """End-to-end intelligence engine analyzing academic papers."""

    def __init__(
        self,
        db: Optional[IngestionDatabase] = None,
        router: Optional[HybridLLMRouter] = None,
        memory_manager: Optional[Any] = None,
    ):
        self.db = db or IngestionDatabase()
        self.router = router or HybridLLMRouter()
        if memory_manager:
            self.memory = memory_manager
        else:
            from packages.memory.memory_manager import ResearchMemoryManager
            self.memory = ResearchMemoryManager()
        self.structure_extractor = StructureExtractor(self.router)
        self.summarizer = MultiTierSummarizer(self.router)
        self.evaluator = PaperEvaluator(self.router)

    def analyze_paper(
        self,
        paper_or_id: Union[str, CanonicalPaper],
        pdf_path: Optional[Union[str, Path]] = None,
    ) -> Dict[str, Any]:
        """Runs the full intelligence pipeline on a paper and persists the results."""
        # 1. Resolve paper object
        if isinstance(paper_or_id, str):
            paper = self.db.load_canonical_paper_by_id(paper_or_id)
            if not paper:
                # Check relational memory store fallback
                rel_p = self.memory.relational.get_paper(paper_or_id)
                if rel_p:
                    from packages.ingestion.models import AuthorRecord, CanonicalPaper, PaperIdentifiers
                    paper = CanonicalPaper(
                        canonical_id=rel_p["paper_id"],
                        title=rel_p["title"],
                        title_normalized=rel_p["title"].lower().strip(),
                        source="arxiv",
                        abstract=rel_p.get("abstract", ""),
                        venue=rel_p.get("venue"),
                        identifiers=PaperIdentifiers(),
                        authors=[AuthorRecord(name=a) for a in rel_p.get("authors", [])],
                    )
                else:
                    raise ValueError(f"Paper with ID '{paper_or_id}' not found in database.")
        else:
            paper = paper_or_id

        # 2. Extract or build StructuredDocument
        doc = self._resolve_structured_document(paper, pdf_path)

        # 3. Extract 12-factor scientific structure
        structure = self.structure_extractor.extract_structure(doc)

        # 4. Generate 3-tier summaries
        summaries = self.summarizer.generate_summary(doc, structure)

        # 5. Conduct 5-dimensional evaluation
        evaluation = self.evaluator.evaluate_paper(doc, structure)

        # 6. Save results to database
        self.db.save_paper_analysis(structure)
        self.db.save_paper_summary(summaries)
        self.db.save_paper_evaluation(evaluation)

        # 7. Sync across 4-Store Research Memory (Relational, Vector, Graph, Evidence)
        try:
            self.memory.ingest_analyzed_paper(
                paper_id=paper.paper_id,
                title=paper.title,
                abstract=paper.abstract,
                venue=paper.venue,
                doi=paper.identifiers.doi if hasattr(paper, "identifiers") else None,
                arxiv_id=paper.identifiers.arxiv_id if hasattr(paper, "identifiers") else None,
                authors=[a.name for a in paper.authors] if hasattr(paper, "authors") else [],
                structure=structure,
                summary=summaries,
                evaluation=evaluation,
                sections=doc.sections,
                github_url=paper.github_url if hasattr(paper, "github_url") else None,
            )
        except Exception:
            pass

        return {
            "paper_id": paper.paper_id,
            "title": paper.title,
            "structured_document": doc,
            "structure": structure,
            "summaries": summaries,
            "evaluation": evaluation,
        }

    def _resolve_structured_document(
        self,
        paper: CanonicalPaper,
        pdf_path: Optional[Union[str, Path]],
    ) -> StructuredDocument:
        # Case A: Local PDF provided
        if pdf_path and Path(pdf_path).exists():
            return PDFParser.parse_pdf(pdf_path, doc_id=paper.paper_id)

        # Case B: Check if arXiv / OpenAlex PDF URL exists and try to fetch (with timeout)
        pdf_url = paper.pdf_url
        if not pdf_url and paper.identifiers.arxiv_id:
            pdf_url = f"https://arxiv.org/pdf/{paper.identifiers.arxiv_id}.pdf"

        if pdf_url:
            try:
                resp = requests.get(pdf_url, timeout=10, headers={"User-Agent": "Mozilla/5.0 AIResearchHarness/1.0"})
                if resp.status_code == 200 and resp.content[:4] == b"%PDF":
                    return PDFParser.parse_pdf(resp.content, doc_id=paper.paper_id)
            except Exception:
                pass  # Fallback to abstract text

        # Case C: Fallback document constructed from bibliographic metadata
        full_text = f"Title: {paper.title}\n\nAbstract:\n{paper.abstract or 'No abstract provided.'}\n\nVenue: {paper.venue or 'N/A'}"
        return StructuredDocument(
            doc_id=paper.paper_id,
            title=paper.title,
            total_pages=1,
            full_text=full_text,
            sections=PDFParser.detect_sections(full_text, [full_text]),
        )
