"""Unit tests for Phase 1 Normalizer."""

from datetime import date
from packages.ingestion.engine.normalizer import Normalizer
from packages.ingestion.models.source_record import DatePrecision


def test_unicode_and_title_normalization():
    raw_title = "  A Survey on \uFB01-Score & LLM Reasoning in Multi-Agent Systems!  "
    norm = Normalizer.normalize_title_for_matching(raw_title)
    assert norm == "a survey on fi score llm reasoning in multi agent systems"


def test_doi_normalization():
    assert Normalizer.normalize_doi("https://doi.org/10.1145/3372297.3417888") == "10.1145/3372297.3417888"
    assert Normalizer.normalize_doi("http://dx.doi.org/10.1038/s41586-020-2649-2") == "10.1038/s41586-020-2649-2"
    assert Normalizer.normalize_doi("doi: 10.48550/arXiv.2301.00001 ") == "10.48550/arxiv.2301.00001"
    assert Normalizer.normalize_doi("invalid_doi_string") is None


def test_arxiv_id_normalization():
    full_id, base_id, ver = Normalizer.normalize_arxiv_id("arXiv:2301.00001v2")
    assert full_id == "2301.00001v2"
    assert base_id == "2301.00001"
    assert ver == 2

    full_id2, base_id2, ver2 = Normalizer.normalize_arxiv_id("https://arxiv.org/abs/2301.00001")
    assert full_id2 == "2301.00001"
    assert base_id2 == "2301.00001"
    assert ver2 is None


def test_date_precision_parsing():
    d1, p1 = Normalizer.parse_date_with_precision("2026-05-14T08:30:00Z")
    assert d1 == date(2026, 5, 14)
    assert p1 == DatePrecision.DAY

    d2, p2 = Normalizer.parse_date_with_precision("2025-11")
    assert d2 == date(2025, 11, 1)
    assert p2 == DatePrecision.MONTH

    d3, p3 = Normalizer.parse_date_with_precision("2024")
    assert d3 == date(2024, 1, 1)
    assert p3 == DatePrecision.YEAR


def test_author_parsing():
    author1 = Normalizer.parse_author_name("John Doe")
    assert author1.family_name == "doe"
    assert author1.initials == "J"

    author2 = Normalizer.parse_author_name("Vaswani, Ashish")
    assert author2.family_name == "vaswani"
    assert author2.initials == "A"
