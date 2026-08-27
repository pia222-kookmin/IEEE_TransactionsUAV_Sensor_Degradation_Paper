"""Acceptance Tests for Phase 1 Research Data Collection Architecture.

Validates the 5 essential acceptance criteria defined in Section 12 of
docs/PHASE_1_RESEARCH_DATA_COLLECTION_ARCHITECTURE.md.
"""

import tempfile
from pathlib import Path
from datetime import date
import pytest

from packages.ingestion.collectors.base import BaseCollector
from packages.ingestion.engine.dedupe import DedupeEngine
from packages.ingestion.engine.normalizer import Normalizer
from packages.ingestion.engine.orchestrator import IngestionOrchestrator
from packages.ingestion.models.source_record import (
    CanonicalPaper,
    Checkpoint,
    DatePrecision,
    MergeStatus,
    PaperIdentifiers,
    ProvenanceEntry,
    QueryKeywords,
    QueryProfile,
    RawItem,
    SourceName,
    SourceRecord,
)
from packages.ingestion.storage.database import IngestionDatabase


class MockMultiSourceCollector(BaseCollector):
    """Mock collector returning pre-configured test items for multi-source acceptance tests."""

    def __init__(self, source_name: SourceName, items: list):
        super().__init__(rate_limit_rps=100.0)
        self._source = source_name
        self._items = items

    @property
    def source(self) -> SourceName:
        return self._source

    def validate_profile(self, profile: QueryProfile) -> None:
        pass

    def discover(self, profile: QueryProfile, checkpoint: Checkpoint = None) -> list:
        start_idx = int(checkpoint.cursor) if checkpoint and checkpoint.cursor and checkpoint.cursor.isdigit() else 0
        return self._items[start_idx:]

    def fetch_detail(self, external_id: str):
        return None

    def healthcheck(self):
        pass

    def map_to_source_record(self, raw_item: RawItem) -> SourceRecord:
        return SourceRecord(
            source=self._source,
            external_id=raw_item.external_id,
            raw_id=raw_item.raw_id,
            payload=raw_item.payload,
        )

    def map_to_canonical_paper(self, source_record: SourceRecord) -> CanonicalPaper:
        p = source_record.payload
        ids = PaperIdentifiers(
            doi=p.get("doi"),
            arxiv_base_id=p.get("arxiv_base_id"),
            arxiv_id=p.get("arxiv_id"),
        )
        prov = ProvenanceEntry(
            source=self._source,
            external_id=source_record.external_id,
            source_record_id=source_record.source_record_id,
            fields_supplied=list(p.keys()),
        )
        authors = [Normalizer.parse_author_name(a) for a in p.get("authors", ["Author One"])]
        pub_date, prec = Normalizer.parse_date_with_precision(p.get("published", "2025-01-01"))
        return CanonicalPaper(
            title=p.get("title", ""),
            title_normalized=Normalizer.normalize_title_for_matching(p.get("title", "")),
            authors=authors,
            publication_date=pub_date,
            date_precision=prec,
            venue=p.get("venue"),
            identifiers=ids,
            source=self._source,
            provenance=[prov],
        )


def test_acceptance_1_multi_source_single_canonical_paper():
    """Criteria 1: 동일 논문이 arXiv/OpenAlex/Crossref에 존재할 때 하나의 paper_id와 세 SourceRecord로 표현된다."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db = IngestionDatabase(f"sqlite:///{tmpdir}/test.db")
        try:
            orch = IngestionOrchestrator(db=db, data_root=tmpdir)

            # Same paper from arXiv, OpenAlex, and Crossref
            arxiv_item = RawItem(
                source=SourceName.ARXIV,
                external_id="2301.12345v1",
                payload={"title": "Mastering Emergent Abilities", "arxiv_base_id": "2301.12345", "arxiv_id": "2301.12345v1"},
                payload_hash="hash_arxiv",
            )
            openalex_item = RawItem(
                source=SourceName.OPENALEX,
                external_id="W9999",
                payload={"title": "Mastering Emergent Abilities", "doi": "10.1145/123456.7890", "arxiv_base_id": "2301.12345"},
                payload_hash="hash_openalex",
            )
            crossref_item = RawItem(
                source=SourceName.CROSSREF,
                external_id="10.1145/123456.7890",
                payload={"title": "Mastering Emergent Abilities", "doi": "10.1145/123456.7890", "venue": "ACM TOIS"},
                payload_hash="hash_crossref",
            )

            orch.register_collector(SourceName.ARXIV, MockMultiSourceCollector(SourceName.ARXIV, [arxiv_item]))
            orch.register_collector(SourceName.OPENALEX, MockMultiSourceCollector(SourceName.OPENALEX, [openalex_item]))
            orch.register_collector(SourceName.CROSSREF, MockMultiSourceCollector(SourceName.CROSSREF, [crossref_item]))

            profile = QueryProfile(
                profile_id="test_prof",
                keywords=QueryKeywords(include=["emergent"]),
                sources=[SourceName.ARXIV, SourceName.OPENALEX, SourceName.CROSSREF],
            )

            summary = orch.run_profile(profile)
            papers = db.load_all_canonical_papers()

            # Should result in exactly 1 CanonicalPaper with 3 Provenance entries
            assert len(papers) == 1
            paper = papers[0]
            assert len(paper.provenance) == 3
            assert paper.identifiers.arxiv_base_id == "2301.12345"
            assert paper.identifiers.doi == "10.1145/123456.7890"
            assert paper.venue == "ACM TOIS"
        finally:
            db.close()


def test_acceptance_2_arxiv_no_doi_idempotent_dedup():
    """Criteria 2: DOI가 없는 arXiv 논문은 arXiv base ID로 재실행해도 중복 생성되지 않는다."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db = IngestionDatabase(f"sqlite:///{tmpdir}/test.db")
        try:
            orch = IngestionOrchestrator(db=db, data_root=tmpdir)

            # Version 1 run
            v1_item = RawItem(
                source=SourceName.ARXIV,
                external_id="2401.00001v1",
                payload={"title": "Novel Reasoning", "arxiv_base_id": "2401.00001", "arxiv_id": "2401.00001v1"},
                payload_hash="hash_v1",
            )
            orch.register_collector(SourceName.ARXIV, MockMultiSourceCollector(SourceName.ARXIV, [v1_item]))

            profile = QueryProfile(
                profile_id="arxiv_prof",
                keywords=QueryKeywords(include=["reasoning"]),
                sources=[SourceName.ARXIV],
            )
            orch.run_profile(profile)
            assert len(db.load_all_canonical_papers()) == 1

            # Version 2 re-run of same paper without DOI
            v2_item = RawItem(
                source=SourceName.ARXIV,
                external_id="2401.00001v2",
                payload={"title": "Novel Reasoning", "arxiv_base_id": "2401.00001", "arxiv_id": "2401.00001v2"},
                payload_hash="hash_v2",
            )
            orch.register_collector(SourceName.ARXIV, MockMultiSourceCollector(SourceName.ARXIV, [v2_item]))
            orch.run_profile(profile)

            # Still exactly 1 CanonicalPaper
            papers = db.load_all_canonical_papers()
            assert len(papers) == 1
            assert papers[0].identifiers.arxiv_base_id == "2401.00001"
        finally:
            db.close()


def test_acceptance_3_ambiguous_title_moves_to_review_queue():
    """Criteria 3: 제목이 유사하지만 다른 논문은 자동 병합되지 않고 검토 큐로 이동한다."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db = IngestionDatabase(f"sqlite:///{tmpdir}/test.db")
        try:
            orch = IngestionOrchestrator(db=db, data_root=tmpdir)

            item1 = RawItem(
                source=SourceName.ARXIV,
                external_id="art1",
                payload={"title": "A Comprehensive Survey on Multi-Agent Reinforcement Learning for Control", "arxiv_base_id": "2101.11111"},
                payload_hash="h1",
            )
            # Similar but distinct title that lands in the ambiguous review range (0.88 <= score < 0.97)
            item2 = RawItem(
                source=SourceName.OPENALEX,
                external_id="art2",
                payload={"title": "Comprehensive Survey on Multi-Agent Reinforcement Learning for Control Systems"},
                payload_hash="h2",
            )

            orch.register_collector(SourceName.ARXIV, MockMultiSourceCollector(SourceName.ARXIV, [item1]))
            orch.register_collector(SourceName.OPENALEX, MockMultiSourceCollector(SourceName.OPENALEX, [item2]))

            profile = QueryProfile(
                profile_id="review_prof",
                keywords=QueryKeywords(include=["robot"]),
                sources=[SourceName.ARXIV, SourceName.OPENALEX],
            )
            orch.run_profile(profile)

            queue_items = db.get_pending_review_items()
            assert len(queue_items) == 1
            assert queue_items[0].status == "pending"
        finally:
            db.close()


def test_acceptance_4_checkpoint_incremental_cursor():
    """Criteria 4: 강제 중단 뒤 재실행해도 마지막 커밋된 checkpoint 이후만 수집한다."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db = IngestionDatabase(f"sqlite:///{tmpdir}/test.db")
        try:
            orch = IngestionOrchestrator(db=db, data_root=tmpdir)

            item1 = RawItem(source=SourceName.ARXIV, external_id="e1", payload={"title": "P1", "arxiv_base_id": "1"}, payload_hash="h1", page_cursor="1")
            item2 = RawItem(source=SourceName.ARXIV, external_id="e2", payload={"title": "P2", "arxiv_base_id": "2"}, payload_hash="h2", page_cursor="2")

            orch.register_collector(SourceName.ARXIV, MockMultiSourceCollector(SourceName.ARXIV, [item1, item2]))
            profile = QueryProfile(profile_id="cp_prof", keywords=QueryKeywords(include=["p"]), sources=[SourceName.ARXIV])

            orch.run_profile(profile)
            cp = db.load_checkpoint(SourceName.ARXIV, "cp_prof")
            assert cp is not None
            assert cp.cursor == "2"
        finally:
            db.close()


def test_acceptance_5_provenance_completeness():
    """Criteria 5: 어떤 canonical 필드도 provenance 없이 생성되지 않는다."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db = IngestionDatabase(f"sqlite:///{tmpdir}/test.db")
        try:
            orch = IngestionOrchestrator(db=db, data_root=tmpdir)

            item = RawItem(
                source=SourceName.ARXIV,
                external_id="2501.99999v1",
                payload={"title": "Verifiable Provenance", "arxiv_base_id": "2501.99999", "arxiv_id": "2501.99999v1"},
                payload_hash="h_prov",
            )
            orch.register_collector(SourceName.ARXIV, MockMultiSourceCollector(SourceName.ARXIV, [item]))
            profile = QueryProfile(profile_id="prov_prof", keywords=QueryKeywords(include=["provenance"]), sources=[SourceName.ARXIV])

            orch.run_profile(profile)
            papers = db.load_all_canonical_papers()
            assert len(papers) == 1
            assert len(papers[0].provenance) >= 1
            assert papers[0].provenance[0].source == SourceName.ARXIV
            assert papers[0].provenance[0].external_id == "2501.99999v1"
        finally:
            db.close()
