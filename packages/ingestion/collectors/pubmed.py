"""NCBI PubMed E-Utilities Collector (Phase 1 P2 Biomedical Source).

Queries NCBI Entrez E-utilities for biomedical and healthcare AI literature metadata.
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


class PubMedCollector(BaseCollector):
    """Collector for PubMed medical and bio-AI papers via E-Utilities."""

    ESEARCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
    ESUMMARY_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"

    def __init__(self, rate_limit_rps: float = 3.0):
        self.api_key = os.getenv("PUBMED_API_KEY", "")
        # With API key NCBI permits up to 10 RPS; without it 3 RPS
        effective_rps = 8.0 if self.api_key else rate_limit_rps
        super().__init__(rate_limit_rps=effective_rps)

    @property
    def source(self) -> SourceName:
        return SourceName.PUBMED

    def _get_base_params(self) -> Dict[str, str]:
        params = {"retmode": "json"}
        if self.api_key:
            params["api_key"] = self.api_key
        return params

    def validate_profile(self, profile: QueryProfile) -> None:
        if not profile.keywords.include:
            raise ValueError("PubMed search requires keywords.")

    def discover(self, profile: QueryProfile, checkpoint: Optional[Checkpoint] = None) -> List[RawItem]:
        self.validate_profile(profile)
        query_str = " AND ".join(profile.keywords.include)
        retstart = int(checkpoint.cursor) if checkpoint and checkpoint.cursor and checkpoint.cursor.isdigit() else 0
        retmax = min(profile.max_items_per_source, 30)

        # 1. ESearch step to get PMIDs
        search_params = {
            **self._get_base_params(),
            "db": "pubmed",
            "term": query_str,
            "retstart": retstart,
            "retmax": retmax,
            "sort": "pub_date",
        }

        self.rate_limiter.wait()

        def make_search_request():
            return requests.get(self.ESEARCH_URL, params=search_params, timeout=20)

        search_resp = RetryHandler.execute_with_retry(make_search_request)
        if not search_resp or search_resp.status_code != 200:
            return []

        search_data = search_resp.json().get("esearchresult", {})
        id_list = search_data.get("idlist", [])
        if not id_list:
            return []

        # 2. ESummary step to get article summaries
        summary_params = {
            **self._get_base_params(),
            "db": "pubmed",
            "id": ",".join(id_list),
        }

        self.rate_limiter.wait()

        def make_summary_request():
            return requests.get(self.ESUMMARY_URL, params=summary_params, timeout=20)

        summary_resp = RetryHandler.execute_with_retry(make_summary_request)
        if not summary_resp or summary_resp.status_code != 200:
            return []

        summary_data = summary_resp.json().get("result", {})

        raw_items = []
        for idx, pmid in enumerate(id_list):
            doc = summary_data.get(pmid, {})
            if not doc:
                continue
            payload_hash = self.compute_payload_hash(doc)
            raw_items.append(
                RawItem(
                    source=SourceName.PUBMED,
                    external_id=str(pmid),
                    payload=doc,
                    payload_hash=payload_hash,
                    http_status=summary_resp.status_code,
                    page_cursor=str(retstart + idx + 1),
                )
            )

        return raw_items

    def fetch_detail(self, external_id: str) -> Optional[RawItem]:
        summary_params = {
            **self._get_base_params(),
            "db": "pubmed",
            "id": external_id,
        }
        self.rate_limiter.wait()

        def make_request():
            return requests.get(self.ESUMMARY_URL, params=summary_params, timeout=15)

        response = RetryHandler.execute_with_retry(make_request)
        if not response or response.status_code != 200:
            return None

        result_dict = response.json().get("result", {})
        doc = result_dict.get(external_id, {})
        if not doc:
            return None

        payload_hash = self.compute_payload_hash(doc)
        return RawItem(
            source=SourceName.PUBMED,
            external_id=str(external_id),
            payload=doc,
            payload_hash=payload_hash,
            http_status=response.status_code,
        )

    def healthcheck(self) -> SourceHealth:
        start = time.time()
        try:
            params = {**self._get_base_params(), "db": "pubmed", "term": "AI", "retmax": 1}
            resp = requests.get(self.ESEARCH_URL, params=params, timeout=10)
            latency = (time.time() - start) * 1000
            return SourceHealth(
                source=SourceName.PUBMED,
                latency_ms=latency,
                success_rate=1.0 if resp.status_code == 200 else 0.0,
                message=f"HTTP {resp.status_code}",
            )
        except Exception as e:
            return SourceHealth(source=SourceName.PUBMED, latency_ms=0.0, success_rate=0.0, message=str(e))

    def map_to_source_record(self, raw_item: RawItem) -> SourceRecord:
        return SourceRecord(
            source=SourceName.PUBMED,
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
            authors.append(Normalizer.parse_author_name(name))

        pub_date, precision = Normalizer.parse_date_with_precision(p.get("pubdate") or p.get("sortpubdate"))
        pmid = str(p.get("uid") or source_record.external_id)

        # Extract article IDs (doi, pmc, etc.)
        doi = None
        for aid in p.get("articleids", []):
            if aid.get("idtype") == "doi":
                doi = Normalizer.normalize_doi(aid.get("value"))

        venue = p.get("source") or p.get("fulljournalname")

        identifiers = PaperIdentifiers(doi=doi, pmid=pmid)
        provenance = ProvenanceEntry(
            source=SourceName.PUBMED,
            external_id=source_record.external_id,
            source_record_id=source_record.source_record_id,
            fields_supplied=["title", "authors", "published", "venue", "identifiers"],
        )

        return CanonicalPaper(
            title=clean_title,
            title_normalized=title_norm,
            authors=authors,
            publication_date=pub_date,
            date_precision=precision,
            venue=venue,
            venue_type=VenueType.JOURNAL,
            url=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
            identifiers=identifiers,
            source=SourceName.PUBMED,
            provenance=[provenance],
        )
