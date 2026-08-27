"""Crossref Works REST Collector (Phase 1 P0 Source).

Queries Crossref API to resolve official DOIs, publication venues,
container titles, and publisher bibliographic metadata.
"""

from __future__ import annotations

import os
import time
from datetime import date, datetime, timezone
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


class CrossrefCollector(BaseCollector):
    """Collector for DOI and publisher metadata using Crossref REST API."""

    BASE_URL = "https://api.crossref.org/works"

    def __init__(self, rate_limit_rps: float = 3.0):
        super().__init__(rate_limit_rps=rate_limit_rps)
        self.email = os.getenv("CROSSREF_EMAIL", "")
        self.plus_token = os.getenv("CROSSREF_PLUS_API_TOKEN", "")

    @property
    def source(self) -> SourceName:
        return SourceName.CROSSREF

    def _get_headers(self) -> Dict[str, str]:
        headers = {"User-Agent": f"AI-Research-Harness/0.1.0 (mailto:{self.email or 'academic@research.org'})"}
        if self.plus_token:
            headers["Crossref-Plus-API-Token"] = f"Bearer {self.plus_token}"
        return headers

    def validate_profile(self, profile: QueryProfile) -> None:
        if not profile.keywords.include:
            raise ValueError("Crossref query profile requires include keywords.")

    def discover(self, profile: QueryProfile, checkpoint: Optional[Checkpoint] = None) -> List[RawItem]:
        self.validate_profile(profile)
        query_str = " ".join(profile.keywords.include)
        offset = int(checkpoint.cursor) if checkpoint and checkpoint.cursor and checkpoint.cursor.isdigit() else 0
        rows = min(profile.max_items_per_source, 50)

        params = {
            "query.bibliographic": query_str,
            "rows": rows,
            "offset": offset,
            "sort": "published",
            "order": "desc",
        }

        self.rate_limiter.wait()

        def make_request():
            return requests.get(self.BASE_URL, params=params, headers=self._get_headers(), timeout=20)

        response = RetryHandler.execute_with_retry(make_request)
        if not response or response.status_code != 200:
            return []

        data = response.json().get("message", {})
        items = data.get("items", [])

        raw_items = []
        for idx, item in enumerate(items):
            doi = item.get("DOI") or generate_ulid()
            payload_hash = self.compute_payload_hash(item)
            raw_items.append(
                RawItem(
                    source=SourceName.CROSSREF,
                    external_id=str(doi),
                    payload=item,
                    payload_hash=payload_hash,
                    http_status=response.status_code,
                    page_cursor=str(offset + idx + 1),
                )
            )

        return raw_items

    def fetch_detail(self, external_id: str) -> Optional[RawItem]:
        clean_doi = Normalizer.normalize_doi(external_id)
        if not clean_doi:
            return None
        url = f"{self.BASE_URL}/{clean_doi}"
        self.rate_limiter.wait()

        def make_request():
            return requests.get(url, headers=self._get_headers(), timeout=15)

        response = RetryHandler.execute_with_retry(make_request)
        if not response or response.status_code != 200:
            return None

        item = response.json().get("message", {})
        payload_hash = self.compute_payload_hash(item)
        return RawItem(
            source=SourceName.CROSSREF,
            external_id=clean_doi,
            payload=item,
            payload_hash=payload_hash,
            http_status=response.status_code,
        )

    def healthcheck(self) -> SourceHealth:
        start = time.time()
        try:
            resp = requests.get(self.BASE_URL, params={"rows": 1}, headers=self._get_headers(), timeout=10)
            latency = (time.time() - start) * 1000
            return SourceHealth(
                source=SourceName.CROSSREF,
                latency_ms=latency,
                success_rate=1.0 if resp.status_code == 200 else 0.0,
                message=f"HTTP {resp.status_code}",
            )
        except Exception as e:
            return SourceHealth(source=SourceName.CROSSREF, latency_ms=0.0, success_rate=0.0, message=str(e))

    def map_to_source_record(self, raw_item: RawItem) -> SourceRecord:
        return SourceRecord(
            source=SourceName.CROSSREF,
            external_id=raw_item.external_id,
            raw_id=raw_item.raw_id,
            payload=raw_item.payload,
            mapper_version="1.0.0",
        )

    def map_to_canonical_paper(self, source_record: SourceRecord) -> CanonicalPaper:
        p = source_record.payload
        titles = p.get("title", [])
        raw_title = titles[0] if titles else ""
        clean_title = Normalizer.normalize_unicode_nfkc(raw_title)
        title_norm = Normalizer.normalize_title_for_matching(raw_title)

        authors = []
        for a in p.get("author", []):
            given = a.get("given", "")
            family = a.get("family", "")
            full_name = f"{given} {family}".strip() or family or given
            rec = Normalizer.parse_author_name(full_name)
            if a.get("ORCID"):
                rec.orcid = a.get("ORCID").replace("http://orcid.org/", "").replace("https://orcid.org/", "")
            authors.append(rec)

        # Parse date from date-parts [[YYYY, MM, DD]]
        pub_date = None
        precision = DatePrecision.UNKNOWN
        date_parts = (
            p.get("published-print", {}).get("date-parts")
            or p.get("published-online", {}).get("date-parts")
            or p.get("created", {}).get("date-parts")
            or []
        )
        if date_parts and date_parts[0]:
            parts = date_parts[0]
            if len(parts) >= 3:
                try:
                    pub_date = date(int(parts[0]), int(parts[1]), int(parts[2]))
                    precision = DatePrecision.DAY
                except ValueError:
                    pass
            elif len(parts) == 2:
                try:
                    pub_date = date(int(parts[0]), int(parts[1]), 1)
                    precision = DatePrecision.MONTH
                except ValueError:
                    pass
            elif len(parts) == 1:
                try:
                    pub_date = date(int(parts[0]), 1, 1)
                    precision = DatePrecision.YEAR
                except ValueError:
                    pass

        # Venue
        containers = p.get("container-title", [])
        venue = containers[0] if containers else p.get("publisher")
        doc_type = p.get("type", "").lower()
        if "journal" in doc_type:
            v_type = VenueType.JOURNAL
        elif "proceedings" in doc_type or "conference" in doc_type:
            v_type = VenueType.CONFERENCE
        elif "posted-content" in doc_type or "preprint" in doc_type:
            v_type = VenueType.PREPRINT
        else:
            v_type = VenueType.UNKNOWN

        doi = Normalizer.normalize_doi(p.get("DOI"))
        citation_count = p.get("is-referenced-by-count")
        citation_obs = []
        if citation_count is not None:
            citation_obs.append(
                CitationObservation(source="crossref", value=int(citation_count))
            )

        identifiers = PaperIdentifiers(doi=doi)
        provenance = ProvenanceEntry(
            source=SourceName.CROSSREF,
            external_id=source_record.external_id,
            source_record_id=source_record.source_record_id,
            fields_supplied=["title", "authors", "published", "venue", "citation_count", "identifiers"],
        )

        return CanonicalPaper(
            title=clean_title,
            title_normalized=title_norm,
            authors=authors,
            publication_date=pub_date,
            date_precision=precision,
            venue=venue,
            venue_type=v_type,
            url=f"https://doi.org/{doi}" if doi else None,
            citation_count=citation_count,
            citation_observations=citation_obs,
            identifiers=identifiers,
            source=SourceName.CROSSREF,
            provenance=[provenance],
        )
