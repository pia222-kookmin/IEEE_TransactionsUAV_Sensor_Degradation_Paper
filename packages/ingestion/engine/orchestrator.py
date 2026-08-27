"""Data Ingestion Orchestration Engine (Phase 1).

Coordinates multi-source data discovery, raw JSON storage, SourceRecord mapping,
3-stage deduplication, and atomic checkpoint persistence according to Section 3 and 9 of
docs/PHASE_1_RESEARCH_DATA_COLLECTION_ARCHITECTURE.md.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from packages.ingestion.collectors.base import BaseCollector
from packages.ingestion.engine.dedupe import DedupeEngine
from packages.ingestion.models.source_record import (
    CanonicalPaper,
    Checkpoint,
    MergeDecision,
    MergeStatus,
    QueryProfile,
    RawItem,
    ReviewQueueItem,
    SourceName,
    SourceRecord,
    generate_ulid,
)
from packages.ingestion.storage.database import IngestionDatabase


class IngestionOrchestrator:
    """Orchestrates end-to-end multi-source data ingestion runs."""

    def __init__(
        self,
        db: Optional[IngestionDatabase] = None,
        data_root: Union[str, Path] = "./data",
    ):
        self.data_root = Path(data_root).resolve()
        self.raw_root = self.data_root / "raw"
        self.raw_root.mkdir(parents=True, exist_ok=True)
        self.db = db or IngestionDatabase(f"sqlite:///{self.data_root}/research_harness.db")
        self._collectors: Dict[SourceName, BaseCollector] = {}
        self._init_default_collectors()

    def _init_default_collectors(self) -> None:
        """Lazy load default collector implementations."""
        from packages.ingestion.collectors.arxiv import ArxivCollector
        from packages.ingestion.collectors.crossref import CrossrefCollector
        from packages.ingestion.collectors.github import GitHubCollector
        from packages.ingestion.collectors.huggingface import HuggingFaceCollector
        from packages.ingestion.collectors.openalex import OpenAlexCollector
        from packages.ingestion.collectors.pubmed import PubMedCollector
        from packages.ingestion.collectors.semantic_scholar import SemanticScholarCollector

        self._collectors = {
            SourceName.ARXIV: ArxivCollector(),
            SourceName.OPENALEX: OpenAlexCollector(),
            SourceName.CROSSREF: CrossrefCollector(),
            SourceName.SEMANTIC_SCHOLAR: SemanticScholarCollector(),
            SourceName.GITHUB: GitHubCollector(),
            SourceName.PUBMED: PubMedCollector(),
            SourceName.HUGGINGFACE: HuggingFaceCollector(),
        }

    def register_collector(self, source: SourceName, collector: BaseCollector) -> None:
        self._collectors[source] = collector

    def get_collector(self, source: SourceName) -> Optional[BaseCollector]:
        return self._collectors.get(source)

    def _store_raw_file(self, raw_item: RawItem) -> str:
        """Stores immutable raw payload to data/raw/{source}/{yyyy-mm-dd}/{sha256}.json."""
        date_folder = raw_item.fetched_at.strftime("%Y-%m-%d")
        source_dir = self.raw_root / raw_item.source.value / date_folder
        source_dir.mkdir(parents=True, exist_ok=True)

        file_path = source_dir / f"{raw_item.payload_hash}.json"
        if not file_path.exists():
            payload_str = json.dumps(raw_item.payload, indent=2, default=str)
            file_path.write_text(payload_str, encoding="utf-8")

        return str(file_path)

    def run_profile(self, profile: QueryProfile) -> Dict[str, Any]:
        """Executes full multi-source discovery, normalization, deduplication, and persistence."""
        run_id = generate_ulid("run_")
        start_time = datetime.now(timezone.utc)
        summary: Dict[str, Any] = {
            "run_id": run_id,
            "profile_id": profile.profile_id,
            "sources_processed": {},
            "total_raw_collected": 0,
            "total_papers_merged": 0,
            "total_papers_created": 0,
            "total_review_queued": 0,
            "errors": [],
        }

        # Cache existing canonical papers in memory for deduplication
        existing_papers = self.db.load_all_canonical_papers()

        for source in profile.sources:
            collector = self.get_collector(source)
            if not collector:
                summary["errors"].append(f"Collector for '{source.value}' not registered.")
                continue

            checkpoint = self.db.load_checkpoint(source, profile.profile_id)
            source_summary = {
                "raw_count": 0,
                "merged_count": 0,
                "new_count": 0,
                "queued_count": 0,
                "error": None,
            }

            try:
                raw_items = collector.discover(profile, checkpoint)
                source_summary["raw_count"] = len(raw_items)
                summary["total_raw_collected"] += len(raw_items)

                last_cursor = None
                for raw_item in raw_items:
                    # 1. Save raw response file and DB record
                    file_path = self._store_raw_file(raw_item)
                    raw_item.local_file_path = file_path
                    self.db.save_raw_item(raw_item, run_id=run_id, local_file_path=file_path)
                    if raw_item.page_cursor:
                        last_cursor = raw_item.page_cursor

                    # 2. Map to SourceRecord
                    source_record = collector.map_to_source_record(raw_item)
                    self.db.save_source_record(source_record)

                    # 3. Map to candidate CanonicalPaper
                    candidate = collector.map_to_canonical_paper(source_record)

                    # 4. Evaluate 3-stage Deduplication
                    stage, matched_paper, score, features = DedupeEngine.match_against_existing(
                        candidate, existing_papers
                    )

                    if matched_paper and (stage in ("stage_a_exact_id", "stage_b_strong_bib") or score >= DedupeEngine.SCORE_THRESHOLD_AUTO_MERGE):
                        # Merge candidate into existing canonical paper
                        merged = DedupeEngine.merge_records(matched_paper, candidate)
                        self.db.save_canonical_paper(merged)
                        source_record.canonical_paper_id = merged.paper_id
                        self.db.save_source_record(source_record)

                        decision = MergeDecision(
                            stage=stage,
                            score=score,
                            features=features,
                            action="merged",
                            canonical_paper_id=merged.paper_id,
                            source_record_id=source_record.source_record_id,
                        )
                        self.db.save_merge_decision(decision)

                        source_summary["merged_count"] += 1
                        summary["total_papers_merged"] += 1

                    elif matched_paper and score >= DedupeEngine.SCORE_THRESHOLD_REVIEW_QUEUE:
                        # Ambiguous match: place in human review queue, save as separate review_required paper
                        candidate.merge_status = MergeStatus.REVIEW_REQUIRED
                        self.db.save_canonical_paper(candidate)
                        existing_papers.append(candidate)

                        source_record.canonical_paper_id = candidate.paper_id
                        self.db.save_source_record(source_record)

                        review_item = ReviewQueueItem(
                            candidate_source_record_id=source_record.source_record_id,
                            matched_canonical_paper_id=matched_paper.paper_id,
                            score=score,
                            feature_breakdown=features,
                            candidate_title=candidate.title,
                            canonical_title=matched_paper.title,
                            status="pending",
                        )
                        self.db.add_to_review_queue(review_item)

                        decision = MergeDecision(
                            stage=stage,
                            score=score,
                            features=features,
                            action="queued_for_review",
                            canonical_paper_id=candidate.paper_id,
                            source_record_id=source_record.source_record_id,
                        )
                        self.db.save_merge_decision(decision)

                        source_summary["queued_count"] += 1
                        summary["total_review_queued"] += 1

                    else:
                        # Create brand new CanonicalPaper
                        self.db.save_canonical_paper(candidate)
                        existing_papers.append(candidate)

                        source_record.canonical_paper_id = candidate.paper_id
                        self.db.save_source_record(source_record)

                        decision = MergeDecision(
                            stage=stage,
                            score=score,
                            features=features,
                            action="created_new",
                            canonical_paper_id=candidate.paper_id,
                            source_record_id=source_record.source_record_id,
                        )
                        self.db.save_merge_decision(decision)

                        source_summary["new_count"] += 1
                        summary["total_papers_created"] += 1

                # 5. Persist Checkpoint after source commit
                new_cp = Checkpoint(
                    source=source,
                    profile_id=profile.profile_id,
                    cursor=last_cursor or (checkpoint.cursor if checkpoint else None),
                    last_success_at=datetime.now(timezone.utc),
                    items_collected_last_run=len(raw_items),
                )
                self.db.save_checkpoint(new_cp)

            except Exception as e:
                source_summary["error"] = str(e)
                summary["errors"].append(f"Source {source.value} failed: {e}")

            summary["sources_processed"][source.value] = source_summary

        summary["duration_seconds"] = (datetime.now(timezone.utc) - start_time).total_seconds()
        return summary
