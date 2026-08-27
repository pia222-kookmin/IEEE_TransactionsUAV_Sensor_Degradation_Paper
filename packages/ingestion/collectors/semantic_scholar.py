"""Semantic Scholar Academic Graph Collector (Phase 1 P1 Source).

Queries Semantic Scholar Graph API for citation graphs, external IDs,
and paper details.
"""

from __future__ import annotations

import os
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import requests

from packages.ingestion.collectors.base import BaseCollector, RetryHandler
from packages.ingestion.engine.normalizer import Normalizer
from packages.ingestion.models.source_record import (
    AuthorRecord,
    CanonicalPaper,
    Checkpoint,
    CitationObservation,
    DatePrecision,
    PaperIdentifiers,
    ProvenanceEntry,
    QueryProfile,
    RawItem,
    SourceHealth,
    SourceName,
    SourceRecord,
    VenueType,
    generate_ulid,
)


class SemanticScholarCollector(BaseCollector):
    """Collector for Semantic Scholar Academic Graph API."""

    BASE_URL = "https://api.semanticscholar.org/graph/v1"

    def __init__(self, rate_limit_rps: float = 1.0):
        self.api_key = os.getenv("SEMANTIC_SCHOLAR_API_KEY", "")
        # If API key is present, rate limit can be up to 10 RPS, else 1 RPS
        effective_rps = 5.0 if self.api_key else rate_limit_rps
        super().__init__(rate_limit_rps=effective_rps)

    @property
    def source(self) -> SourceName:
        return SourceName.SEMANTIC_SCHOLAR

    def _get_headers(self) -> Dict[str, str]:
        headers = {"User-Agent": "AI-Research-Harness/0.1.0"}
        if self.api_key:
            headers["x-api-key"] = self.api_key
        return headers

    def validate_profile(self, profile: QueryProfile) -> None:
        if not profile.keywords.include:
            raise ValueError("Semantic Scholar query requires keywords.")

    def discover(self, profile: QueryProfile, checkpoint: Optional[Checkpoint] = None) -> List[RawItem]:
        self.validate_profile(profile)
        query_str = " ".join(profile.keywords.include)
        offset = int(checkpoint.cursor) if checkpoint and checkpoint.cursor and checkpoint.cursor.isdigit() else 0
        limit = min(profile.max_items_per_source, 50)

        url = f"{self.BASE_URL}/paper/search"
        fields = "paperId,title,abstract,authors,year,publicationDate,venue,citationCount,externalIds,openAccessPdf"
        params = {
            "query": query_str,
            "offset": offset,
            "limit": limit,
            "fields": fields,
        }

        self.rate_limiter.wait()

        def make_request():
            return requests.get(url, params=params, headers=self._get_headers(), timeout=20)

        response = RetryHandler.execute_with_retry(make_request)
        if not response or response.status_code != 200:
            return []

        data = response.json()
        papers = data.get("data", [])

        raw_items = []
        for idx, item in enumerate(papers):
            paper_id = item.get("paperId") or generate_ulid()
            payload_hash = self.compute_payload_hash(item)
            raw_items.append(
                RawItem(
                    source=SourceName.SEMANTIC_SCHOLAR,
                    external_id=str(paper_id),
                    payload=item,
                    payload_hash=payload_hash,
                    http_status=response.status_code,
                    page_cursor=str(offset + idx + 1),
                )
            )

        return raw_items

    def fetch_detail(self, external_id: str) -> Optional[RawItem]:
        url = f"{self.BASE_URL}/paper/{external_id}"
        fields = "paperId,title,abstract,authors,year,publicationDate,venue,citationCount,externalIds,openAccessPdf"
        params = {"fields": fields}
        self.rate_limiter.wait()

        def make_request():
            return requests.get(url, params=params, headers=self._get_headers(), timeout=15)

        response = RetryHandler.execute_with_retry(make_request)
        if not response or response.status_code != 200:
            return None

        data = response.json()
        payload_hash = self.compute_payload_hash(data)
        return RawItem(
            source=SourceName.SEMANTIC_SCHOLAR,
            external_id=str(data.get("paperId", external_id)),
            payload=data,
            payload_hash=payload_hash,
            http_status=response.status_code,
        )

    def healthcheck(self) -> SourceHealth:
        start = time.time()
        try:
            url = f"{self.BASE_URL}/paper/search"
            resp = requests.get(url, params={"query": "AI", "limit": 1}, headers=self._get_headers(), timeout=10)
            latency = (time.time() - start) * 1000
            return SourceHealth(
                source=SourceName.SEMANTIC_SCHOLAR,
                latency_ms=latency,
                success_rate=1.0 if resp.status_code == 200 else 0.0,
                message=f"HTTP {resp.status_code}",
            )
        except Exception as e:
            return SourceHealth(source=SourceName.SEMANTIC_SCHOLAR, latency_ms=0.0, success_rate=0.0, message=str(e))

    def map_to_source_record(self, raw_item: RawItem) -> SourceRecord:
        return SourceRecord(
            source=SourceName.SEMANTIC_SCHOLAR,
            external_id=raw_item.external_id,
            raw_id=raw_item.raw_id,
            payload=raw_item.payload,
            mapper_version="1.0.0",
        )

    def map_to_canonical_paper(self, source_record: SourceRecord) -> CanonicalPaper:
        p = source_record.payload
        raw_title = p.get("title", "")
        clean_title = Normalizer.normalize_unicode_nfkc(raw_title)
        title_norm = Normalizer.normalize_title_for_matching(raw_title)

        authors = []
        for a in p.get("authors", []):
            name = a.get("name", "")
            rec = Normalizer.parse_author_name(name)
            if a.get("authorId"):
                rec.source_author_ids["semantic_scholar"] = str(a.get("authorId"))
            authors.append(rec)

        pub_date, precision = Normalizer.parse_date_with_precision(p.get("publicationDate") or p.get("year"))

        # External IDs
        ext_ids = p.get("externalIds", {}) or {}
        doi = Normalizer.normalize_doi(ext_ids.get("DOI"))
        arxiv_full, arxiv_base, arxiv_ver = Normalizer.normalize_arxiv_id(ext_ids.get("ArXiv"))
        pmid = ext_ids.get("PubMed")
        acl_id = ext_ids.get("ACL")
        s2_id = p.get("paperId")

        # OpenAccess PDF
        oa_pdf = p.get("openAccessPdf") or {}
        pdf_url = oa_pdf.get("url")

        # Citations
        citation_count = p.get("citationCount")
        citation_obs = []
        if citation_count is not None:
            citation_obs.append(
                CitationObservation(source="semantic_scholar", value=int(citation_count))
            )

        identifiers = PaperIdentifiers(
            doi=doi,
            arxiv_id=arxiv_full,
            arxiv_base_id=arxiv_base,
            arxiv_version=arxiv_ver,
            pmid=pmid,
            acl_id=acl_id,
            semantic_scholar_id=s2_id,
        )

        provenance = ProvenanceEntry(
            source=SourceName.SEMANTIC_SCHOLAR,
            external_id=source_record.external_id,
            source_record_id=source_record.source_record_id,
            fields_supplied=["title", "abstract", "authors", "published", "citation_count", "identifiers"],
        )

        return CanonicalPaper(
            title=clean_title,
            title_normalized=title_norm,
            authors=authors,
            abstract=p.get("abstract"),
            publication_date=pub_date,
            date_precision=precision,
            venue=p.get("venue"),
            venue_type=VenueType.UNKNOWN,
            pdf_url=pdf_url,
            citation_count=citation_count,
            citation_observations=citation_obs,
            identifiers=identifiers,
            source=SourceName.SEMANTIC_SCHOLAR,
            provenance=[provenance],
        )

    def fetch_incremental(self, query: str, limit: int = 10) -> List[CanonicalPaper]:
        """Convenience method to query Semantic Scholar Graph API."""
        import re
        clean_kw = [w for w in re.split(r'[\s,"\'\(\)\+\:\-]+', query) if len(w) > 2 and w.lower() not in ("and", "or", "not", "the", "for", "with")][:5]
        search_terms = "+".join(clean_kw) if clean_kw else "sensor+fusion+UAV"
        
        url = f"{self.BASE_URL}/paper/search?query={search_terms}&limit={min(limit, 30)}&fields=paperId,title,abstract,authors,year,venue,openAccessPdf,externalIds,citationCount"
        try:
            self.rate_limiter.wait()
            resp = requests.get(url, headers=self._get_headers(), timeout=15)
            if resp.status_code != 200:
                return []
            data = resp.json().get("data", [])
            papers = []
            for item in data:
                raw_item = RawItem(
                    source=SourceName.SEMANTIC_SCHOLAR,
                    external_id=item.get("paperId", "unknown"),
                    payload=item,
                    payload_hash=self.compute_payload_hash(item),
                    http_status=200,
                )
                source_rec = self.map_to_source_record(raw_item)
                canon = self.map_to_canonical_paper(source_rec)
                papers.append(canon)
            return papers
        except Exception:
            return []
