"""OpenAlex Works Collector (Phase 1 P0 Source).

Queries OpenAlex REST API for open academic metadata, citation graphs,
and open-access landing/PDF URLs.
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


class OpenAlexCollector(BaseCollector):
    """Collector for scientific literature using OpenAlex API."""

    BASE_URL = "https://api.openalex.org/works"

    def __init__(self, rate_limit_rps: float = 5.0):
        super().__init__(rate_limit_rps=rate_limit_rps)
        self.email = os.getenv("OPENALEX_EMAIL", "")

    @property
    def source(self) -> SourceName:
        return SourceName.OPENALEX

    def _get_headers(self) -> Dict[str, str]:
        ua = "AI-Research-Harness/0.1.0"
        if self.email:
            ua += f" (mailto:{self.email})"
        return {"User-Agent": ua}

    def validate_profile(self, profile: QueryProfile) -> None:
        if not profile.keywords.include:
            raise ValueError("OpenAlex query profile requires at least one include keyword.")

    def discover(self, profile: QueryProfile, checkpoint: Optional[Checkpoint] = None) -> List[RawItem]:
        self.validate_profile(profile)
        search_phrase = " ".join(profile.keywords.include)
        cursor = checkpoint.cursor if checkpoint and checkpoint.cursor else "*"
        per_page = min(profile.max_items_per_source, 50)

        params = {
            "search": search_phrase,
            "per-page": per_page,
            "cursor": cursor,
            "sort": "publication_date:desc",
        }

        self.rate_limiter.wait()

        def make_request():
            return requests.get(self.BASE_URL, params=params, headers=self._get_headers(), timeout=20)

        response = RetryHandler.execute_with_retry(make_request)
        if not response or response.status_code != 200:
            return []

        data = response.json()
        results = data.get("results", [])
        next_cursor = data.get("meta", {}).get("next_cursor")

        raw_items = []
        for item in results:
            ext_id = item.get("id") or item.get("doi") or generate_ulid()
            payload_hash = self.compute_payload_hash(item)
            raw_items.append(
                RawItem(
                    source=SourceName.OPENALEX,
                    external_id=str(ext_id),
                    payload=item,
                    payload_hash=payload_hash,
                    http_status=response.status_code,
                    page_cursor=next_cursor,
                )
            )

        return raw_items

    def fetch_detail(self, external_id: str) -> Optional[RawItem]:
        # external_id can be openalex ID (W...) or DOI
        clean_id = external_id.replace("https://openalex.org/", "")
        url = f"{self.BASE_URL}/{clean_id}"
        self.rate_limiter.wait()

        def make_request():
            return requests.get(url, headers=self._get_headers(), timeout=15)

        response = RetryHandler.execute_with_retry(make_request)
        if not response or response.status_code != 200:
            return None

        data = response.json()
        payload_hash = self.compute_payload_hash(data)
        return RawItem(
            source=SourceName.OPENALEX,
            external_id=str(data.get("id", external_id)),
            payload=data,
            payload_hash=payload_hash,
            http_status=response.status_code,
        )

    def healthcheck(self) -> SourceHealth:
        start = time.time()
        try:
            resp = requests.get(self.BASE_URL, params={"search": "AI", "per-page": 1}, headers=self._get_headers(), timeout=10)
            latency = (time.time() - start) * 1000
            return SourceHealth(
                source=SourceName.OPENALEX,
                latency_ms=latency,
                success_rate=1.0 if resp.status_code == 200 else 0.0,
                message=f"HTTP {resp.status_code}",
            )
        except Exception as e:
            return SourceHealth(source=SourceName.OPENALEX, latency_ms=0.0, success_rate=0.0, message=str(e))

    def map_to_source_record(self, raw_item: RawItem) -> SourceRecord:
        return SourceRecord(
            source=SourceName.OPENALEX,
            external_id=raw_item.external_id,
            raw_id=raw_item.raw_id,
            payload=raw_item.payload,
            mapper_version="1.0.0",
        )

    def map_to_canonical_paper(self, source_record: SourceRecord) -> CanonicalPaper:
        p = source_record.payload
        raw_title = p.get("title") or p.get("display_name") or ""
        clean_title = Normalizer.normalize_unicode_nfkc(raw_title)
        title_norm = Normalizer.normalize_title_for_matching(raw_title)

        authors = []
        for authorship in p.get("authorships", []):
            author_obj = authorship.get("author", {})
            name = author_obj.get("display_name", "")
            orcid = author_obj.get("orcid")
            author_id = author_obj.get("id")
            rec = Normalizer.parse_author_name(name)
            if orcid:
                rec.orcid = orcid.replace("https://orcid.org/", "").replace("http://orcid.org/", "").strip()
            if author_id:
                rec.source_author_ids["openalex"] = str(author_id)
            authors.append(rec)

        pub_date, precision = Normalizer.parse_date_with_precision(p.get("publication_date") or p.get("publication_year"))

        doi = Normalizer.normalize_doi(p.get("doi"))
        openalex_id = p.get("id", "").replace("https://openalex.org/", "")
        ids_map = p.get("ids", {})
        pmid = ids_map.get("pmid", "").replace("https://pubmed.ncbi.nlm.nih.gov/", "") or None
        pmcid = ids_map.get("pmcid", "").replace("https://www.ncbi.nlm.nih.gov/pmc/articles/", "") or None

        # Primary location venue & pdf
        primary_loc = p.get("primary_location") or {}
        source_loc = primary_loc.get("source") or {}
        venue = source_loc.get("display_name")
        venue_type_str = source_loc.get("type", "").lower()
        if "journal" in venue_type_str:
            v_type = VenueType.JOURNAL
        elif "conference" in venue_type_str:
            v_type = VenueType.CONFERENCE
        elif "repository" in venue_type_str:
            v_type = VenueType.PREPRINT
        else:
            v_type = VenueType.UNKNOWN

        pdf_url = primary_loc.get("pdf_url")
        landing_url = primary_loc.get("landing_page_url") or p.get("doi")

        # Concepts/Categories
        categories = [c.get("display_name") for c in p.get("concepts", []) if c.get("display_name")]

        # Citation count
        citation_count = p.get("cited_by_count")
        citation_obs = []
        if citation_count is not None:
            citation_obs.append(
                CitationObservation(
                    source="openalex",
                    value=int(citation_count),
                )
            )

        identifiers = PaperIdentifiers(
            doi=doi,
            openalex_id=openalex_id or None,
            pmid=pmid,
            pmcid=pmcid,
        )

        provenance = ProvenanceEntry(
            source=SourceName.OPENALEX,
            external_id=source_record.external_id,
            source_record_id=source_record.source_record_id,
            fields_supplied=["title", "authors", "published", "venue", "citation_count", "categories", "identifiers"],
        )

        return CanonicalPaper(
            title=clean_title,
            title_normalized=title_norm,
            authors=authors,
            publication_date=pub_date,
            date_precision=precision,
            venue=venue,
            venue_type=v_type,
            categories=categories,
            url=landing_url,
            pdf_url=pdf_url,
            citation_count=citation_count,
            citation_observations=citation_obs,
            identifiers=identifiers,
            source=SourceName.OPENALEX,
            provenance=[provenance],
        )
