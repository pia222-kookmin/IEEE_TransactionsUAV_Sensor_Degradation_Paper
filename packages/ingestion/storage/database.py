"""SQLite and SQLAlchemy Database Storage Layer for Phase 1 Ingestion.

Implements tables and persistence methods according to Section 6 of
docs/PHASE_1_RESEARCH_DATA_COLLECTION_ARCHITECTURE.md.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from sqlalchemy import (
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    create_engine,
    select,
    update,
)
from sqlalchemy.orm import declarative_base, sessionmaker

from packages.ingestion.models.source_record import (
    CanonicalPaper,
    Checkpoint,
    MergeDecision,
    RawItem,
    ReviewQueueItem,
    SourceHealth,
    SourceName,
    SourceRecord,
)

Base = declarative_base()


class CollectionRunModel(Base):
    __tablename__ = "collection_runs"

    run_id = Column(String(64), primary_key=True)
    profile_id = Column(String(64), nullable=False)
    source = Column(String(32), nullable=False)
    start_time = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    end_time = Column(DateTime, nullable=True)
    status = Column(String(32), default="running")
    items_count = Column(Integer, default=0)
    error_message = Column(Text, nullable=True)


class RawResponseModel(Base):
    __tablename__ = "raw_responses"

    raw_id = Column(String(64), primary_key=True)
    run_id = Column(String(64), nullable=True)
    source = Column(String(32), nullable=False)
    external_id = Column(String(255), nullable=False)
    payload_hash = Column(String(64), nullable=False)
    file_path = Column(Text, nullable=True)
    http_status = Column(Integer, default=200)
    fetched_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class SourceRecordModel(Base):
    __tablename__ = "source_records"

    source_record_id = Column(String(64), primary_key=True)
    raw_id = Column(String(64), ForeignKey("raw_responses.raw_id"), nullable=False)
    source = Column(String(32), nullable=False)
    external_id = Column(String(255), nullable=False)
    canonical_paper_id = Column(String(64), nullable=True)
    payload_json = Column(Text, nullable=False)
    mapper_version = Column(String(32), default="1.0.0")
    retrieved_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class CanonicalPaperModel(Base):
    __tablename__ = "canonical_papers"

    paper_id = Column(String(64), primary_key=True)
    title = Column(Text, nullable=False)
    title_normalized = Column(Text, nullable=False, index=True)
    abstract = Column(Text, nullable=True)
    publication_date = Column(String(32), nullable=True)
    venue = Column(Text, nullable=True)
    venue_type = Column(String(32), default="unknown")
    url = Column(Text, nullable=True)
    pdf_url = Column(Text, nullable=True)
    github_url = Column(Text, nullable=True)
    citation_count = Column(Integer, nullable=True)
    source = Column(String(32), nullable=False)
    merge_status = Column(String(32), default="auto_merged")
    data_json = Column(Text, nullable=False)  # Complete CanonicalPaper serialized JSON
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class PaperIdentifierModel(Base):
    __tablename__ = "paper_identifiers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    paper_id = Column(String(64), ForeignKey("canonical_papers.paper_id"), nullable=False, index=True)
    identifier_type = Column(String(32), nullable=False, index=True)  # doi, arxiv_base_id, pmid, acl_id
    identifier_value = Column(String(255), nullable=False, index=True)


class MergeDecisionModel(Base):
    __tablename__ = "merge_decisions"

    decision_id = Column(String(64), primary_key=True)
    algorithm_version = Column(String(32), default="1.0.0")
    score = Column(Float, default=1.0)
    stage = Column(String(64), nullable=False)
    features_json = Column(Text, default="{}")
    decided_by = Column(String(32), default="auto")
    action = Column(String(32), nullable=False)
    canonical_paper_id = Column(String(64), nullable=True)
    source_record_id = Column(String(64), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class ReviewQueueModel(Base):
    __tablename__ = "review_queue"

    queue_id = Column(String(64), primary_key=True)
    candidate_source_record_id = Column(String(64), nullable=False)
    matched_canonical_paper_id = Column(String(64), nullable=False)
    score = Column(Float, nullable=False)
    candidate_title = Column(Text, nullable=False)
    canonical_title = Column(Text, nullable=False)
    status = Column(String(32), default="pending")
    data_json = Column(Text, default="{}")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class CheckpointModel(Base):
    __tablename__ = "checkpoints"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source = Column(String(32), nullable=False)
    profile_id = Column(String(64), nullable=False)
    cursor = Column(String(255), nullable=True)
    watermark_date = Column(String(64), nullable=True)
    last_success_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    items_collected_last_run = Column(Integer, default=0)


class SourceHealthModel(Base):
    __tablename__ = "source_health"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source = Column(String(32), nullable=False)
    latency_ms = Column(Float, default=0.0)
    success_rate = Column(Float, default=1.0)
    consecutive_failures = Column(Integer, default=0)
    rate_limit_remaining = Column(Integer, nullable=True)
    status = Column(String(32), default="healthy")
    checked_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class PaperAnalysisModel(Base):
    __tablename__ = "paper_analyses"

    paper_id = Column(String(64), primary_key=True)
    data_json = Column(Text, nullable=False)
    model_used = Column(String(64), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class PaperSummaryModel(Base):
    __tablename__ = "paper_summaries"

    paper_id = Column(String(64), primary_key=True)
    summary_10s = Column(Text, nullable=False)
    summary_5m = Column(Text, nullable=False)
    summary_30m = Column(Text, nullable=False)
    model_used = Column(String(64), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class PaperEvaluationModel(Base):
    __tablename__ = "paper_evaluations"

    paper_id = Column(String(64), primary_key=True)
    overall_score = Column(Float, nullable=False)
    data_json = Column(Text, nullable=False)
    model_used = Column(String(64), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))



class IngestionDatabase:
    """Manages SQLite database connections, tables, and CRUD operations."""

    def __init__(self, db_url: str = "sqlite:///./data/research_harness.db"):
        # Ensure parent directory exists for SQLite
        if db_url.startswith("sqlite:///"):
            raw_path = db_url.replace("sqlite:///", "")
            Path(raw_path).parent.mkdir(parents=True, exist_ok=True)

        self.engine = create_engine(db_url, echo=False)
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)

    def save_raw_item(self, item: RawItem, run_id: Optional[str] = None, local_file_path: Optional[str] = None) -> None:
        with self.Session() as session:
            record = RawResponseModel(
                raw_id=item.raw_id,
                run_id=run_id,
                source=item.source.value,
                external_id=item.external_id,
                payload_hash=item.payload_hash,
                file_path=local_file_path or item.local_file_path,
                http_status=item.http_status,
                fetched_at=item.fetched_at,
            )
            session.merge(record)
            session.commit()

    def save_source_record(self, record: SourceRecord) -> None:
        with self.Session() as session:
            db_record = SourceRecordModel(
                source_record_id=record.source_record_id,
                raw_id=record.raw_id,
                source=record.source.value,
                external_id=record.external_id,
                canonical_paper_id=record.canonical_paper_id,
                payload_json=json.dumps(record.payload, default=str),
                mapper_version=record.mapper_version,
                retrieved_at=record.retrieved_at,
            )
            session.merge(db_record)
            session.commit()

    def save_canonical_paper(self, paper: CanonicalPaper) -> None:
        with self.Session() as session:
            paper_dict = paper.model_dump(mode="json")
            db_paper = CanonicalPaperModel(
                paper_id=paper.paper_id,
                title=paper.title,
                title_normalized=paper.title_normalized,
                abstract=paper.abstract,
                publication_date=str(paper.publication_date) if paper.publication_date else None,
                venue=paper.venue,
                venue_type=paper.venue_type.value,
                url=paper.url,
                pdf_url=paper.pdf_url,
                github_url=paper.github_url,
                citation_count=paper.citation_count,
                source=paper.source.value,
                merge_status=paper.merge_status.value,
                data_json=json.dumps(paper_dict, default=str),
                created_at=paper.created_at,
                updated_at=paper.updated_at,
            )
            session.merge(db_paper)

            # Store paper identifiers
            ids = paper.identifiers
            id_tuples = [
                ("doi", ids.doi),
                ("arxiv_id", ids.arxiv_id),
                ("arxiv_base_id", ids.arxiv_base_id),
                ("pmid", ids.pmid),
                ("acl_id", ids.acl_id),
                ("semantic_scholar_id", ids.semantic_scholar_id),
                ("openalex_id", ids.openalex_id),
            ]
            for id_type, id_val in id_tuples:
                if id_val:
                    # Check if already exists
                    exists = session.query(PaperIdentifierModel).filter_by(
                        paper_id=paper.paper_id, identifier_type=id_type, identifier_value=id_val
                    ).first()
                    if not exists:
                        session.add(
                            PaperIdentifierModel(
                                paper_id=paper.paper_id,
                                identifier_type=id_type,
                                identifier_value=id_val,
                            )
                        )
            session.commit()

    def close(self) -> None:
        """Disposes the underlying SQLAlchemy engine and releases file locks."""
        if hasattr(self, "engine") and self.engine:
            self.engine.dispose()


    def load_all_canonical_papers(self) -> List[CanonicalPaper]:
        with self.Session() as session:
            records = session.query(CanonicalPaperModel).all()
            papers = []
            for r in records:
                data = json.loads(r.data_json)
                papers.append(CanonicalPaper.model_validate(data))
            return papers

    def load_canonical_paper_by_id(self, paper_id: str) -> Optional[CanonicalPaper]:
        with self.Session() as session:
            # 1. Try exact match
            record = session.query(CanonicalPaperModel).filter_by(paper_id=paper_id).first()
            # 2. Try prefix or substring match if exact not found
            if not record:
                record = session.query(CanonicalPaperModel).filter(
                    CanonicalPaperModel.paper_id.like(f"%{paper_id}%")
                ).first()

            if record:
                data = json.loads(record.data_json)
                return CanonicalPaper.model_validate(data)
            return None

    def save_merge_decision(self, decision: MergeDecision) -> None:
        with self.Session() as session:
            db_dec = MergeDecisionModel(
                decision_id=decision.decision_id,
                algorithm_version=decision.algorithm_version,
                score=decision.score,
                stage=decision.stage,
                features_json=json.dumps(decision.features, default=str),
                decided_by=decision.decided_by,
                action=decision.action,
                canonical_paper_id=decision.canonical_paper_id,
                source_record_id=decision.source_record_id,
                created_at=decision.created_at,
            )
            session.merge(db_dec)
            session.commit()

    def add_to_review_queue(self, item: ReviewQueueItem) -> None:
        with self.Session() as session:
            db_item = ReviewQueueModel(
                queue_id=item.queue_id,
                candidate_source_record_id=item.candidate_source_record_id,
                matched_canonical_paper_id=item.matched_canonical_paper_id,
                score=item.score,
                candidate_title=item.candidate_title,
                canonical_title=item.canonical_title,
                status=item.status,
                data_json=json.dumps(item.feature_breakdown, default=str),
                created_at=item.created_at,
            )
            session.merge(db_item)
            session.commit()

    def get_pending_review_items(self) -> List[ReviewQueueItem]:
        with self.Session() as session:
            records = session.query(ReviewQueueModel).filter_by(status="pending").all()
            items = []
            for r in records:
                items.append(
                    ReviewQueueItem(
                        queue_id=r.queue_id,
                        candidate_source_record_id=r.candidate_source_record_id,
                        matched_canonical_paper_id=r.matched_canonical_paper_id,
                        score=r.score,
                        candidate_title=r.candidate_title,
                        canonical_title=r.canonical_title,
                        status=r.status,
                        feature_breakdown=json.loads(r.data_json) if r.data_json else {},
                        created_at=r.created_at,
                    )
                )
            return items

    def load_checkpoint(self, source: SourceName, profile_id: str) -> Optional[Checkpoint]:
        with self.Session() as session:
            rec = (
                session.query(CheckpointModel)
                .filter_by(source=source.value, profile_id=profile_id)
                .order_by(CheckpointModel.id.desc())
                .first()
            )
            if rec:
                return Checkpoint(
                    source=source,
                    profile_id=profile_id,
                    cursor=rec.cursor,
                    watermark_date=rec.watermark_date,
                    last_success_at=rec.last_success_at,
                    items_collected_last_run=rec.items_collected_last_run,
                )
            return None

    def save_checkpoint(self, cp: Checkpoint) -> None:
        with self.Session() as session:
            existing = (
                session.query(CheckpointModel)
                .filter_by(source=cp.source.value, profile_id=cp.profile_id)
                .first()
            )
            if existing:
                existing.cursor = cp.cursor
                existing.watermark_date = cp.watermark_date
                existing.last_success_at = cp.last_success_at
                existing.items_collected_last_run = cp.items_collected_last_run
            else:
                session.add(
                    CheckpointModel(
                        source=cp.source.value,
                        profile_id=cp.profile_id,
                        cursor=cp.cursor,
                        watermark_date=cp.watermark_date,
                        last_success_at=cp.last_success_at,
                        items_collected_last_run=cp.items_collected_last_run,
                    )
                )
            session.commit()

    def save_paper_analysis(self, structure: Any) -> None:
        with self.Session() as session:
            data = structure.model_dump(mode="json")
            rec = PaperAnalysisModel(
                paper_id=structure.paper_id,
                data_json=json.dumps(data, default=str),
                model_used=structure.model_used,
            )
            session.merge(rec)
            session.commit()

    def load_paper_analysis(self, paper_id: str) -> Optional[Dict[str, Any]]:
        with self.Session() as session:
            rec = session.query(PaperAnalysisModel).filter_by(paper_id=paper_id).first()
            if rec:
                return json.loads(rec.data_json)
            return None

    def save_paper_summary(self, summary: Any) -> None:
        with self.Session() as session:
            rec = PaperSummaryModel(
                paper_id=summary.paper_id,
                summary_10s=summary.summary_10s,
                summary_5m=summary.summary_5m,
                summary_30m=summary.summary_30m,
                model_used=summary.model_used,
            )
            session.merge(rec)
            session.commit()

    def load_paper_summary(self, paper_id: str) -> Optional[Dict[str, Any]]:
        with self.Session() as session:
            rec = session.query(PaperSummaryModel).filter_by(paper_id=paper_id).first()
            if rec:
                return {
                    "paper_id": rec.paper_id,
                    "summary_10s": rec.summary_10s,
                    "summary_5m": rec.summary_5m,
                    "summary_30m": rec.summary_30m,
                    "model_used": rec.model_used,
                }
            return None

    def save_paper_evaluation(self, evaluation: Any) -> None:
        with self.Session() as session:
            data = evaluation.model_dump(mode="json")
            rec = PaperEvaluationModel(
                paper_id=evaluation.paper_id,
                overall_score=evaluation.overall_score,
                data_json=json.dumps(data, default=str),
                model_used=evaluation.model_used,
            )
            session.merge(rec)
            session.commit()

    def load_paper_evaluation(self, paper_id: str) -> Optional[Dict[str, Any]]:
        with self.Session() as session:
            rec = session.query(PaperEvaluationModel).filter_by(paper_id=paper_id).first()
            if rec:
                return json.loads(rec.data_json)
            return None

