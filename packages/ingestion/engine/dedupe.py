"""3-Stage Deduplication and Canonical Paper Merge Engine (Phase 1).

Implements the 3-stage matching decision rules and field precedence defined in
Section 8 of docs/PHASE_1_RESEARCH_DATA_COLLECTION_ARCHITECTURE.md.
"""

from __future__ import annotations

import difflib
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

from packages.ingestion.engine.normalizer import Normalizer
from packages.ingestion.models.source_record import (
    CanonicalPaper,
    CitationObservation,
    MergeDecision,
    MergeStatus,
    PaperIdentifiers,
    ProvenanceEntry,
    ReviewQueueItem,
    SourceName,
    SourceRecord,
    generate_ulid,
)


class DedupeEngine:
    """Evaluates incoming SourceRecords against existing CanonicalPapers and performs field-precedence merging."""

    SCORE_THRESHOLD_AUTO_MERGE = 0.97
    SCORE_THRESHOLD_REVIEW_QUEUE = 0.88

    @classmethod
    def calculate_title_similarity(cls, title1_norm: str, title2_norm: str) -> float:
        """Calculates token and sequence similarity between two normalized titles."""
        if not title1_norm or not title2_norm:
            return 0.0
        if title1_norm == title2_norm:
            return 1.0

        # Sequence matcher ratio
        seq_ratio = difflib.SequenceMatcher(None, title1_norm, title2_norm).ratio()

        # Jaccard word set similarity
        words1 = set(title1_norm.split())
        words2 = set(title2_norm.split())
        if not words1 or not words2:
            return seq_ratio
        jaccard = len(words1 & words2) / len(words1 | words2)

        return 0.6 * seq_ratio + 0.4 * jaccard

    @classmethod
    def calculate_author_overlap(cls, authors1: list, authors2: list) -> float:
        """Calculates overlap ratio of author family names."""
        if not authors1 or not authors2:
            return 0.0

        fam1 = {a.family_name for a in authors1 if getattr(a, "family_name", None)}
        fam2 = {a.family_name for a in authors2 if getattr(a, "family_name", None)}

        if not fam1 or not fam2:
            return 0.0

        intersection = fam1 & fam2
        union = fam1 | fam2
        return len(intersection) / len(union) if union else 0.0

    @classmethod
    def calculate_date_agreement(cls, date1, date2) -> float:
        """Calculates date proximity score (1.0 for same year, 0.7 for 1 year diff, 0.0 for >2 years)."""
        if not date1 or not date2:
            return 0.5  # Neutral if one is missing

        y1 = date1.year if hasattr(date1, "year") else None
        y2 = date2.year if hasattr(date2, "year") else None

        if y1 is None or y2 is None:
            return 0.5

        diff = abs(y1 - y2)
        if diff == 0:
            return 1.0
        elif diff == 1:
            return 0.7
        elif diff == 2:
            return 0.3
        else:
            return 0.0

    @classmethod
    def calculate_venue_agreement(cls, venue1: Optional[str], venue2: Optional[str]) -> float:
        """Calculates venue string similarity score."""
        if not venue1 or not venue2:
            return 0.5
        v1 = Normalizer.normalize_title_for_matching(venue1)
        v2 = Normalizer.normalize_title_for_matching(venue2)
        if v1 == v2:
            return 1.0
        return difflib.SequenceMatcher(None, v1, v2).ratio()

    @classmethod
    def compute_composite_score(
        cls, candidate: CanonicalPaper, target: CanonicalPaper
    ) -> Tuple[float, Dict[str, float]]:
        """Computes Section 8.2 weighted composite matching score."""
        title_sim = cls.calculate_title_similarity(candidate.title_normalized, target.title_normalized)
        author_sim = cls.calculate_author_overlap(candidate.authors, target.authors)
        date_sim = cls.calculate_date_agreement(candidate.publication_date, target.publication_date)
        venue_sim = cls.calculate_venue_agreement(candidate.venue, target.venue)

        score = (
            0.70 * title_sim
            + 0.15 * author_sim
            + 0.10 * date_sim
            + 0.05 * venue_sim
        )
        breakdown = {
            "title_similarity": round(title_sim, 4),
            "author_overlap": round(author_sim, 4),
            "date_agreement": round(date_sim, 4),
            "venue_agreement": round(venue_sim, 4),
            "composite_score": round(score, 4),
        }
        return score, breakdown

    @classmethod
    def match_against_existing(
        cls, candidate: CanonicalPaper, existing_papers: List[CanonicalPaper]
    ) -> Tuple[str, Optional[CanonicalPaper], float, Dict[str, any]]:
        """Evaluates candidate against existing canonical papers across the 3 stages.
        
        Returns:
            (stage_name, matched_paper, score, features)
        """
        # Stage A: Exact ID Match
        cand_ids = candidate.identifiers
        for paper in existing_papers:
            exist_ids = paper.identifiers
            # Check DOI
            if cand_ids.doi and exist_ids.doi and cand_ids.doi == exist_ids.doi:
                return "stage_a_exact_id", paper, 1.0, {"match_key": "doi", "value": cand_ids.doi}
            # Check arXiv Base ID
            if cand_ids.arxiv_base_id and exist_ids.arxiv_base_id and cand_ids.arxiv_base_id == exist_ids.arxiv_base_id:
                return "stage_a_exact_id", paper, 1.0, {"match_key": "arxiv_base_id", "value": cand_ids.arxiv_base_id}
            # Check PMID
            if cand_ids.pmid and exist_ids.pmid and cand_ids.pmid == exist_ids.pmid:
                return "stage_a_exact_id", paper, 1.0, {"match_key": "pmid", "value": cand_ids.pmid}
            # Check ACL ID
            if cand_ids.acl_id and exist_ids.acl_id and cand_ids.acl_id == exist_ids.acl_id:
                return "stage_a_exact_id", paper, 1.0, {"match_key": "acl_id", "value": cand_ids.acl_id}
            # Check OpenAlex ID
            if cand_ids.openalex_id and exist_ids.openalex_id and cand_ids.openalex_id == exist_ids.openalex_id:
                return "stage_a_exact_id", paper, 1.0, {"match_key": "openalex_id", "value": cand_ids.openalex_id}

        # Stage B: Strong Bibliographic Match (Exact normalized title + First Author + Year agreement)
        cand_title = candidate.title_normalized
        if cand_title and len(cand_title) >= 15:
            cand_first_author = candidate.authors[0].family_name if candidate.authors else None
            for paper in existing_papers:
                if paper.title_normalized == cand_title:
                    exist_first_author = paper.authors[0].family_name if paper.authors else None
                    year_agr = cls.calculate_date_agreement(candidate.publication_date, paper.publication_date)
                    if (cand_first_author and exist_first_author and cand_first_author == exist_first_author) or year_agr >= 0.7:
                        return "stage_b_strong_bib", paper, 0.99, {
                            "title_exact": True,
                            "first_author_match": cand_first_author == exist_first_author,
                            "date_agreement": year_agr,
                        }

        # Stage C: Scored Candidate Matching
        best_paper = None
        best_score = 0.0
        best_breakdown = {}

        for paper in existing_papers:
            score, breakdown = cls.compute_composite_score(candidate, paper)
            if score > best_score:
                best_score = score
                best_paper = paper
                best_breakdown = breakdown

        if best_paper and best_score >= cls.SCORE_THRESHOLD_REVIEW_QUEUE:
            return "stage_c_scored", best_paper, best_score, best_breakdown

        return "no_match", None, 0.0, {}

    @classmethod
    def merge_records(cls, base: CanonicalPaper, incoming: CanonicalPaper) -> CanonicalPaper:
        """Merges incoming paper metadata into base paper following Section 8.3 precedence rules."""
        # 1. Identifiers Precedence
        base_ids = base.identifiers
        inc_ids = incoming.identifiers

        if not base_ids.doi and inc_ids.doi:
            base_ids.doi = inc_ids.doi
        if not base_ids.arxiv_id and inc_ids.arxiv_id:
            base_ids.arxiv_id = inc_ids.arxiv_id
            base_ids.arxiv_base_id = inc_ids.arxiv_base_id
            base_ids.arxiv_version = inc_ids.arxiv_version
        if not base_ids.pmid and inc_ids.pmid:
            base_ids.pmid = inc_ids.pmid
        if not base_ids.acl_id and inc_ids.acl_id:
            base_ids.acl_id = inc_ids.acl_id
        if not base_ids.semantic_scholar_id and inc_ids.semantic_scholar_id:
            base_ids.semantic_scholar_id = inc_ids.semantic_scholar_id
        if not base_ids.openalex_id and inc_ids.openalex_id:
            base_ids.openalex_id = inc_ids.openalex_id

        # 2. DOI / Venue precedence: Crossref > OpenAlex > Other
        if incoming.source in (SourceName.CROSSREF, SourceName.OPENALEX) and incoming.venue:
            base.venue = incoming.venue
            base.venue_type = incoming.venue_type
        elif not base.venue and incoming.venue:
            base.venue = incoming.venue
            base.venue_type = incoming.venue_type

        # 3. PDF URL precedence: arXiv > OpenAlex > Other
        if incoming.source == SourceName.ARXIV and incoming.pdf_url:
            base.pdf_url = incoming.pdf_url
        elif not base.pdf_url and incoming.pdf_url:
            base.pdf_url = incoming.pdf_url

        # 4. Abstract precedence: Longer and richer abstract
        if incoming.abstract and (not base.abstract or len(incoming.abstract) > len(base.abstract)):
            base.abstract = incoming.abstract

        # 5. Citation observations (Preserve time-series without averaging)
        for obs in incoming.citation_observations:
            base.citation_observations.append(obs)
        if incoming.citation_count is not None:
            # Update current citation count from newest observation
            base.citation_count = incoming.citation_count

        # 6. GitHub URL
        if incoming.github_url and not base.github_url:
            base.github_url = incoming.github_url

        # 7. Categories union
        combined_cats = list(set(base.categories + incoming.categories))
        base.categories = combined_cats

        # 8. Authors: use richer author list if available
        if len(incoming.authors) > len(base.authors):
            base.authors = incoming.authors

        # 9. Append Provenance
        for prov in incoming.provenance:
            base.provenance.append(prov)

        base.updated_at = datetime.now(timezone.utc)
        return base
