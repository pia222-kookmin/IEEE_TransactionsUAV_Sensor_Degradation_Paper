"""Unit tests for Phase 1 3-stage Deduplication and Merge Engine."""

from datetime import date
from packages.ingestion.engine.dedupe import DedupeEngine
from packages.ingestion.engine.normalizer import Normalizer
from packages.ingestion.models.source_record import (
    AuthorRecord,
    CanonicalPaper,
    CitationObservation,
    DatePrecision,
    PaperIdentifiers,
    ProvenanceEntry,
    SourceName,
    VenueType,
)


def create_sample_paper(
    title: str,
    doi: str = None,
    arxiv_base_id: str = None,
    venue: str = "arXiv",
    authors: list = None,
    source: SourceName = SourceName.ARXIV,
) -> CanonicalPaper:
    clean_title = Normalizer.normalize_unicode_nfkc(title)
    title_norm = Normalizer.normalize_title_for_matching(title)
    parsed_authors = [Normalizer.parse_author_name(a) for a in (authors or ["Author One", "Author Two"])]
    ids = PaperIdentifiers(doi=doi, arxiv_base_id=arxiv_base_id)
    prov = ProvenanceEntry(
        source=source,
        external_id=doi or arxiv_base_id or "ext1",
        source_record_id="src_1",
    )
    return CanonicalPaper(
        title=clean_title,
        title_normalized=title_norm,
        authors=parsed_authors,
        publication_date=date(2025, 1, 1),
        date_precision=DatePrecision.DAY,
        venue=venue,
        identifiers=ids,
        source=source,
        provenance=[prov],
    )


def test_stage_a_exact_doi_match():
    p1 = create_sample_paper("Title Variation A", doi="10.1145/123456.7890", source=SourceName.CROSSREF)
    p2 = create_sample_paper("Title Variation B", doi="10.1145/123456.7890", source=SourceName.OPENALEX)

    stage, matched, score, features = DedupeEngine.match_against_existing(p2, [p1])
    assert stage == "stage_a_exact_id"
    assert matched == p1
    assert score == 1.0


def test_stage_a_exact_arxiv_base_id_match():
    p1 = create_sample_paper("Multi-Agent Planning on arXiv v1", arxiv_base_id="2301.99999", source=SourceName.ARXIV)
    p2 = create_sample_paper("Multi-Agent Planning on arXiv v2", arxiv_base_id="2301.99999", source=SourceName.SEMANTIC_SCHOLAR)

    stage, matched, score, features = DedupeEngine.match_against_existing(p2, [p1])
    assert stage == "stage_a_exact_id"
    assert matched == p1


def test_stage_b_strong_bibliographic_match():
    title = "Attention Is All You Need For Foundation Models"
    p1 = create_sample_paper(title, authors=["Ashish Vaswani", "Noam Shazeer"])
    p2 = create_sample_paper(title, authors=["Vaswani, Ashish", "Shazeer, Noam"])

    stage, matched, score, features = DedupeEngine.match_against_existing(p2, [p1])
    assert stage in ("stage_b_strong_bib", "stage_c_scored")
    assert matched == p1
    assert score >= DedupeEngine.SCORE_THRESHOLD_AUTO_MERGE


def test_stage_c_review_queue_on_ambiguous_match():
    # Slightly different titles that score in the ambiguous range (>= 0.88)
    p1 = create_sample_paper("A Comprehensive Survey on Multi-Agent Reinforcement Learning", authors=["David Silver"])
    p2 = create_sample_paper("Comprehensive Survey on Multi-Agent Reinforcement Learning", authors=["David Silver"])

    score, breakdown = DedupeEngine.compute_composite_score(p1, p2)
    assert DedupeEngine.SCORE_THRESHOLD_REVIEW_QUEUE <= score <= 1.0


def test_field_precedence_merge():
    # Crossref has venue, arXiv has PDF, Semantic Scholar has citation observations
    base = create_sample_paper("Grounding LLMs with Multi-Agent Systems", arxiv_base_id="2301.12345", source=SourceName.ARXIV)
    base.pdf_url = "https://arxiv.org/pdf/2301.12345.pdf"

    incoming = create_sample_paper(
        "Grounding LLMs with Multi-Agent Systems",
        doi="10.1109/TNNLS.2025.123456",
        venue="IEEE TNNLS",
        source=SourceName.CROSSREF,
    )
    incoming.citation_observations = [CitationObservation(source="crossref", value=42)]
    incoming.citation_count = 42

    merged = DedupeEngine.merge_records(base, incoming)
    assert merged.identifiers.arxiv_base_id == "2301.12345"
    assert merged.identifiers.doi == "10.1109/TNNLS.2025.123456"
    assert merged.venue == "IEEE TNNLS"
    assert merged.pdf_url == "https://arxiv.org/pdf/2301.12345.pdf"
    assert merged.citation_count == 42
    assert len(merged.provenance) == 2
