"""Phase 1 Data Ingestion and Canonical Paper Schemas.

Implements storage models and schemas defined in Section 6 of
docs/PHASE_1_RESEARCH_DATA_COLLECTION_ARCHITECTURE.md.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional, Union
from uuid import uuid4
import time

from pydantic import BaseModel, Field


def generate_ulid(prefix: str = "") -> str:
    """Generates a timestamp-ordered unique identifier with optional prefix."""
    # Fast hex-based timestamp + random suffix formatted like a ULID
    timestamp_ms = int(time.time() * 1000)
    rand_part = uuid4().hex[:12]
    return f"{prefix}{timestamp_ms:012x}_{rand_part}"


class SourceName(str, Enum):
    ARXIV = "arxiv"
    OPENALEX = "openalex"
    CROSSREF = "crossref"
    SEMANTIC_SCHOLAR = "semantic_scholar"
    GITHUB = "github"
    PUBMED = "pubmed"
    HUGGINGFACE = "huggingface"
    ACL_ANTHOLOGY = "acl_anthology"
    IEEE_XPLORE = "ieee_xplore"


class MergeStatus(str, Enum):
    AUTO_MERGED = "auto_merged"
    HUMAN_VERIFIED = "human_verified"
    REVIEW_REQUIRED = "review_required"


class DatePrecision(str, Enum):
    DAY = "day"
    MONTH = "month"
    YEAR = "year"
    UNKNOWN = "unknown"


class VenueType(str, Enum):
    JOURNAL = "journal"
    CONFERENCE = "conference"
    PREPRINT = "preprint"
    REPOSITORY = "repository"
    UNKNOWN = "unknown"


class RawItem(BaseModel):
    """Immutable raw network discovery item."""
    raw_id: str = Field(default_factory=lambda: generate_ulid("raw_"))
    source: SourceName
    external_id: str
    payload: Dict[str, Any]
    payload_hash: str
    http_status: int = 200
    headers: Dict[str, str] = Field(default_factory=dict)
    page_cursor: Optional[str] = None
    fetched_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    local_file_path: Optional[str] = None


class AuthorRecord(BaseModel):
    name: str
    family_name: Optional[str] = None
    initials: Optional[str] = None
    orcid: Optional[str] = None
    source_author_ids: Dict[str, str] = Field(default_factory=dict)


class CitationObservation(BaseModel):
    source: str
    value: int
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class PaperIdentifiers(BaseModel):
    doi: Optional[str] = None
    arxiv_id: Optional[str] = None
    arxiv_base_id: Optional[str] = None
    arxiv_version: Optional[int] = None
    pmid: Optional[str] = None
    pmcid: Optional[str] = None
    acl_id: Optional[str] = None
    semantic_scholar_id: Optional[str] = None
    openalex_id: Optional[str] = None
    ieee_document_id: Optional[str] = None


class ProvenanceEntry(BaseModel):
    source: SourceName
    external_id: str
    source_record_id: str
    fields_supplied: List[str] = Field(default_factory=list)
    retrieved_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SourceRecord(BaseModel):
    """Normalized source-specific record before canonical deduplication."""
    source_record_id: str = Field(default_factory=lambda: generate_ulid("src_"))
    source: SourceName
    external_id: str
    raw_id: str
    canonical_paper_id: Optional[str] = None
    payload: Dict[str, Any] = Field(default_factory=dict)
    mapper_version: str = "1.0.0"
    retrieved_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class CanonicalPaper(BaseModel):
    """Canonical research paper entity synthesized across multiple sources."""
    paper_id: str = Field(default_factory=lambda: generate_ulid("pap_"))
    title: str
    title_normalized: str
    authors: List[AuthorRecord] = Field(default_factory=list)
    abstract: Optional[str] = None
    publication_date: Optional[date] = None
    date_precision: DatePrecision = DatePrecision.UNKNOWN
    venue: Optional[str] = None
    venue_type: VenueType = VenueType.UNKNOWN
    categories: List[str] = Field(default_factory=list)
    url: Optional[str] = None
    pdf_url: Optional[str] = None
    citation_count: Optional[int] = None
    citation_observations: List[CitationObservation] = Field(default_factory=list)
    github_url: Optional[str] = None
    identifiers: PaperIdentifiers = Field(default_factory=PaperIdentifiers)
    source: SourceName
    provenance: List[ProvenanceEntry] = Field(default_factory=list)
    merge_status: MergeStatus = MergeStatus.AUTO_MERGED
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ArtifactLink(BaseModel):
    """Associated code, model, dataset, or slides linked to a paper."""
    link_id: str = Field(default_factory=lambda: generate_ulid("lnk_"))
    paper_id: str
    artifact_type: str = Field(description="github_repo, hf_model, hf_dataset, code_demo, slides, blog")
    url: str
    confidence: float = 1.0
    relation: str = Field(default="implements", description="implements, accompanies, mentions, benchmarked_by")
    evidence_source_record_id: Optional[str] = None
    status: str = "auto"


class QueryKeywords(BaseModel):
    include: List[str] = Field(default_factory=list)
    exclude: List[str] = Field(default_factory=list)


class QueryProfile(BaseModel):
    """Configuration profile for incremental batch/scheduled collection."""
    profile_id: str
    keywords: QueryKeywords
    categories: List[str] = Field(default_factory=list)
    date_window: str = "rolling_7d"
    sources: List[SourceName] = Field(
        default_factory=lambda: [SourceName.ARXIV, SourceName.OPENALEX, SourceName.CROSSREF]
    )
    max_items_per_source: int = 50
    schedule: Optional[str] = None


class Checkpoint(BaseModel):
    """Watermark and cursor for idempotent incremental runs."""
    source: SourceName
    profile_id: str
    cursor: Optional[str] = None
    watermark_date: Optional[str] = None
    last_success_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    items_collected_last_run: int = 0


class MergeDecision(BaseModel):
    """Audit log for automated or manual deduplication decisions."""
    decision_id: str = Field(default_factory=lambda: generate_ulid("dec_"))
    algorithm_version: str = "1.0.0"
    score: float = 1.0
    stage: str = Field(description="stage_a_exact_id, stage_b_strong_bib, stage_c_scored")
    features: Dict[str, Any] = Field(default_factory=dict)
    decided_by: str = "auto"
    action: str = Field(description="merged, created_new, queued_for_review")
    canonical_paper_id: Optional[str] = None
    source_record_id: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ReviewQueueItem(BaseModel):
    """Item placed in review queue when merge candidate score is ambiguous (0.88 <= score < 0.97)."""
    queue_id: str = Field(default_factory=lambda: generate_ulid("rev_"))
    candidate_source_record_id: str
    matched_canonical_paper_id: str
    score: float
    feature_breakdown: Dict[str, float] = Field(default_factory=dict)
    candidate_title: str
    canonical_title: str
    status: str = Field(default="pending", description="pending, approved, rejected")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SourceHealth(BaseModel):
    """Time-series health observation for an API source."""
    source: SourceName
    latency_ms: float = 0.0
    success_rate: float = 1.0
    rate_limit_hit: bool = False
    schema_errors: int = 0
    message: Optional[str] = None
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
