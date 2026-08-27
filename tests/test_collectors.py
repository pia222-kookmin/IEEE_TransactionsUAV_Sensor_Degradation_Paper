"""Unit tests for Phase 1 Collectors and mapping logic."""

import pytest
from packages.ingestion.collectors.arxiv import ArxivCollector
from packages.ingestion.collectors.crossref import CrossrefCollector
from packages.ingestion.collectors.github import GitHubCollector
from packages.ingestion.collectors.openalex import OpenAlexCollector
from packages.ingestion.collectors.semantic_scholar import SemanticScholarCollector
from packages.ingestion.models.source_record import (
    QueryKeywords,
    QueryProfile,
    RawItem,
    SourceName,
)


def test_arxiv_collector_mapping():
    collector = ArxivCollector()
    raw_item = RawItem(
        source=SourceName.ARXIV,
        external_id="2301.00001v2",
        payload={
            "id": "http://arxiv.org/abs/2301.00001v2",
            "title": "Reasoning with Language Models",
            "summary": "This paper explores chain-of-thought.",
            "published": "2023-01-10T12:00:00Z",
            "authors": ["Jason Wei", "Denny Zhou"],
            "categories": ["cs.AI", "cs.CL"],
            "pdf_url": "https://arxiv.org/pdf/2301.00001.pdf",
        },
        payload_hash="hash123",
    )
    src_rec = collector.map_to_source_record(raw_item)
    assert src_rec.source == SourceName.ARXIV
    assert src_rec.external_id == "2301.00001v2"

    canonical = collector.map_to_canonical_paper(src_rec)
    assert canonical.title == "Reasoning with Language Models"
    assert canonical.identifiers.arxiv_base_id == "2301.00001"
    assert canonical.identifiers.arxiv_version == 2
    assert len(canonical.authors) == 2


def test_openalex_collector_mapping():
    collector = OpenAlexCollector()
    raw_item = RawItem(
        source=SourceName.OPENALEX,
        external_id="https://openalex.org/W12345",
        payload={
            "id": "https://openalex.org/W12345",
            "title": "Constitutional AI: Harmlessness from AI Feedback",
            "doi": "https://doi.org/10.48550/arxiv.2212.08073",
            "publication_year": 2022,
            "cited_by_count": 550,
            "primary_location": {
                "source": {"display_name": "arXiv", "type": "repository"},
                "landing_page_url": "https://doi.org/10.48550/arxiv.2212.08073",
                "pdf_url": "https://arxiv.org/pdf/2212.08073",
            },
            "authorships": [
                {"author": {"display_name": "Yuntao Bai", "orcid": "https://orcid.org/0000-0001-2345-6789"}}
            ],
        },
        payload_hash="hash456",
    )
    src_rec = collector.map_to_source_record(raw_item)
    canonical = collector.map_to_canonical_paper(src_rec)
    assert canonical.identifiers.openalex_id == "W12345"
    assert canonical.identifiers.doi == "10.48550/arxiv.2212.08073"
    assert canonical.citation_count == 550
    assert canonical.authors[0].orcid == "0000-0001-2345-6789"


def test_crossref_collector_mapping():
    collector = CrossrefCollector()
    raw_item = RawItem(
        source=SourceName.CROSSREF,
        external_id="10.1038/s41586-020-2649-2",
        payload={
            "DOI": "10.1038/s41586-020-2649-2",
            "title": ["Language Models are Few-Shot Learners"],
            "container-title": ["Nature"],
            "type": "journal-article",
            "is-referenced-by-count": 25000,
            "author": [{"given": "Tom", "family": "Brown"}],
            "published-print": {"date-parts": [[2020, 5, 28]]},
        },
        payload_hash="hash789",
    )
    src_rec = collector.map_to_source_record(raw_item)
    canonical = collector.map_to_canonical_paper(src_rec)
    assert canonical.identifiers.doi == "10.1038/s41586-020-2649-2"
    assert canonical.venue == "Nature"
    assert canonical.citation_count == 25000
