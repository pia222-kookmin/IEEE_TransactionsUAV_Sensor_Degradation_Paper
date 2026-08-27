"""Academic Paper Search and Reading Tools (Phase 9)."""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

from packages.ingestion.collectors.arxiv import ArxivCollector
from packages.intelligence.engine import PaperIntelligenceEngine
from packages.memory.memory_manager import ResearchMemoryManager


def search_paper(query: str, limit: int = 10, source: str = "all") -> List[Dict[str, Any]]:
    """Searches academic repositories (arXiv, memory) for research papers."""
    results: List[Dict[str, Any]] = []

    # 1. Query ArXiv Collector
    try:
        col = ArxivCollector()
        papers = col.fetch_incremental(query=query, limit=limit)
        for p in papers:
            results.append({
                "paper_id": f"pap_arxiv_{p.identifiers.arxiv_id or 'unknown'}",
                "title": p.title,
                "authors": [getattr(a, "name", str(a)) for a in p.authors],
                "abstract": p.abstract or "",
                "venue": p.venue or "arXiv",
                "year": p.publication_date.year if p.publication_date else 2024,
                "pdf_url": p.pdf_url,
                "source": "arXiv",
            })
    except Exception:
        pass

    # 2. Query Research Memory if empty
    if not results:
        mem = ResearchMemoryManager()
        try:
            rag_res = mem.search_hybrid(query=query, top_k=limit)
            for item in rag_res.context_items:
                results.append({
                    "paper_id": getattr(item, "paper_id", "mem_paper"),
                    "title": item.title,
                    "abstract": item.content,
                    "source": "ResearchMemory",
                })
        finally:
            mem.close()

    return results[:limit]


def read_paper(paper_id: str, section: Optional[str] = None) -> Dict[str, Any]:
    """Reads structured text, 12-factor analysis, and equations from a specific paper."""
    mem = ResearchMemoryManager()
    try:
        # Check relational DB
        p_data = mem.relational.get_paper(paper_id)
        title = p_data.get("title", paper_id) if p_data else paper_id
        abstract = p_data.get("abstract", "") if p_data else ""

        # Check local PDF
        local_pdf = f"data/raw/pdfs/{paper_id}.pdf"
        structured = None
        if os.path.exists(local_pdf):
            intel = PaperIntelligenceEngine()
            try:
                analysis = intel.analyze_paper(paper_id=paper_id, pdf_path=local_pdf)
                structured = analysis.model_dump(mode="json")
            finally:
                intel.close()

        return {
            "paper_id": paper_id,
            "title": title,
            "abstract": abstract,
            "section_requested": section or "ALL",
            "structured_12_factors": structured or {},
        }
    finally:
        mem.close()

