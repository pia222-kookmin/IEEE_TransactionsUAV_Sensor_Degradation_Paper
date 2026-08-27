"""arXiv Paper Collector (Phase 1 P0 Source).

Queries arXiv official Export API, parses Atom/XML responses, and extracts
base arXiv IDs, versions, categories, and PDF links.
"""

from __future__ import annotations

import os
import time
import urllib.parse
import xml.etree.ElementTree as ET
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

ATOM_NS = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}


class ArxivCollector(BaseCollector):
    """Collector for arXiv preprints via official Atom query API."""

    BASE_URL = "http://export.arxiv.org/api/query"

    def __init__(self, rate_limit_rps: float = 0.5):
        # arXiv requires gentle rate limiting (max 1 req every 3 seconds recommended)
        super().__init__(rate_limit_rps=rate_limit_rps)

    @property
    def source(self) -> SourceName:
        return SourceName.ARXIV

    def validate_profile(self, profile: QueryProfile) -> None:
        if not profile.keywords.include and not profile.categories:
            raise ValueError("arXiv query profile must specify at least one keyword or category.")

    def _build_search_query(self, profile: QueryProfile) -> str:
        parts = []
        if profile.keywords.include:
            kw_terms = [f'all:"{kw}"' for kw in profile.keywords.include]
            parts.append(f"({' OR '.join(kw_terms)})")
        if profile.categories:
            cat_terms = [f"cat:{cat}" for cat in profile.categories]
            parts.append(f"({' OR '.join(cat_terms)})")
        if profile.keywords.exclude:
            for ex in profile.keywords.exclude:
                parts.append(f'ANDNOT all:"{ex}"')
        return " AND ".join(parts) if parts else "all:AI"

    def discover(self, profile: QueryProfile, checkpoint: Optional[Checkpoint] = None) -> List[RawItem]:
        self.validate_profile(profile)
        search_query = self._build_search_query(profile)
        start_offset = int(checkpoint.cursor) if checkpoint and checkpoint.cursor and checkpoint.cursor.isdigit() else 0
        max_results = min(profile.max_items_per_source, 100)

        params = {
            "search_query": search_query,
            "start": start_offset,
            "max_results": max_results,
            "sortBy": "submittedDate",
            "sortOrder": "descending",
        }

        self.rate_limiter.wait()
        
        def make_request():
            headers = {"User-Agent": "AI-Research-Harness/0.1.0 (academic-research-bot)"}
            return requests.get(self.BASE_URL, params=params, headers=headers, timeout=20)

        response = RetryHandler.execute_with_retry(make_request)
        if not response or response.status_code != 200:
            return []

        raw_items = []
        try:
            root = ET.fromstring(response.content)
            entries = root.findall("atom:entry", ATOM_NS)
            
            for idx, entry in enumerate(entries):
                entry_dict = self._parse_xml_entry(entry)
                ext_id = entry_dict.get("arxiv_id") or entry_dict.get("id") or str(idx)
                payload_hash = self.compute_payload_hash(entry_dict)
                
                raw_item = RawItem(
                    source=SourceName.ARXIV,
                    external_id=ext_id,
                    payload=entry_dict,
                    payload_hash=payload_hash,
                    http_status=response.status_code,
                    page_cursor=str(start_offset + idx + 1),
                )
                raw_items.append(raw_item)
        except Exception:
            return []

        return raw_items

    def fetch_detail(self, external_id: str) -> Optional[RawItem]:
        clean_id, _, _ = Normalizer.normalize_arxiv_id(external_id)
        if not clean_id:
            return None
        params = {"id_list": clean_id}
        self.rate_limiter.wait()

        def make_request():
            return requests.get(self.BASE_URL, params=params, timeout=15)

        response = RetryHandler.execute_with_retry(make_request)
        if not response or response.status_code != 200:
            return None

        try:
            root = ET.fromstring(response.content)
            entry = root.find("atom:entry", ATOM_NS)
            if entry is None:
                return None
            entry_dict = self._parse_xml_entry(entry)
            payload_hash = self.compute_payload_hash(entry_dict)
            return RawItem(
                source=SourceName.ARXIV,
                external_id=clean_id,
                payload=entry_dict,
                payload_hash=payload_hash,
                http_status=response.status_code,
            )
        except Exception:
            return None

    def healthcheck(self) -> SourceHealth:
        start = time.time()
        try:
            resp = requests.get(self.BASE_URL, params={"search_query": "all:ai", "max_results": 1}, timeout=10)
            latency = (time.time() - start) * 1000
            return SourceHealth(
                source=SourceName.ARXIV,
                latency_ms=latency,
                success_rate=1.0 if resp.status_code == 200 else 0.0,
                message=f"HTTP {resp.status_code}",
            )
        except Exception as e:
            return SourceHealth(source=SourceName.ARXIV, latency_ms=0.0, success_rate=0.0, message=str(e))

    def _parse_xml_entry(self, entry: ET.Element) -> Dict[str, Any]:
        id_elem = entry.find("atom:id", ATOM_NS)
        title_elem = entry.find("atom:title", ATOM_NS)
        summary_elem = entry.find("atom:summary", ATOM_NS)
        published_elem = entry.find("atom:published", ATOM_NS)
        updated_elem = entry.find("atom:updated", ATOM_NS)
        doi_elem = entry.find("arxiv:doi", ATOM_NS)

        id_url = id_elem.text.strip() if id_elem is not None and id_elem.text else ""
        _, base_id, version = Normalizer.normalize_arxiv_id(id_url)

        authors = []
        for author in entry.findall("atom:author", ATOM_NS):
            name_el = author.find("atom:name", ATOM_NS)
            if name_el is not None and name_el.text:
                authors.append(name_el.text.strip())

        categories = []
        for cat in entry.findall("atom:category", ATOM_NS):
            term = cat.attrib.get("term")
            if term:
                categories.append(term)

        pdf_url = None
        for link in entry.findall("atom:link", ATOM_NS):
            if link.attrib.get("title") == "pdf" or link.attrib.get("type") == "application/pdf":
                pdf_url = link.attrib.get("href")

        return {
            "id": id_url,
            "arxiv_id": f"{base_id}v{version}" if version else base_id,
            "arxiv_base_id": base_id,
            "arxiv_version": version,
            "title": title_elem.text.strip() if title_elem is not None and title_elem.text else "",
            "summary": summary_elem.text.strip() if summary_elem is not None and summary_elem.text else "",
            "published": published_elem.text.strip() if published_elem is not None and published_elem.text else "",
            "updated": updated_elem.text.strip() if updated_elem is not None and updated_elem.text else "",
            "doi": doi_elem.text.strip() if doi_elem is not None and doi_elem.text else None,
            "authors": authors,
            "categories": categories,
            "pdf_url": pdf_url or (f"https://arxiv.org/pdf/{base_id}.pdf" if base_id else None),
        }

    def map_to_source_record(self, raw_item: RawItem) -> SourceRecord:
        return SourceRecord(
            source=SourceName.ARXIV,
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

        authors = Normalizer.parse_authors_list(p.get("authors", []))
        pub_date, precision = Normalizer.parse_date_with_precision(p.get("published"))

        full_id, base_id, version = Normalizer.normalize_arxiv_id(p.get("arxiv_id") or p.get("id"))
        doi = Normalizer.normalize_doi(p.get("doi"))

        identifiers = PaperIdentifiers(
            doi=doi,
            arxiv_id=full_id,
            arxiv_base_id=base_id,
            arxiv_version=version,
        )

        provenance = ProvenanceEntry(
            source=SourceName.ARXIV,
            external_id=source_record.external_id,
            source_record_id=source_record.source_record_id,
            fields_supplied=["title", "abstract", "authors", "published", "categories", "pdf_url", "identifiers"],
        )

        return CanonicalPaper(
            title=clean_title,
            title_normalized=title_norm,
            authors=authors,
            abstract=p.get("summary"),
            publication_date=pub_date,
            date_precision=precision,
            venue="arXiv",
            venue_type=VenueType.PREPRINT,
            categories=p.get("categories", []),
            url=f"https://arxiv.org/abs/{base_id}" if base_id else None,
            pdf_url=p.get("pdf_url"),
            identifiers=identifiers,
            source=SourceName.ARXIV,
            provenance=[provenance],
        )

    def fetch_incremental(self, query: str, limit: int = 10) -> List[CanonicalPaper]:
        """Convenience method to query arXiv and return list of CanonicalPaper objects."""
        import re
        clean_kw = [w for w in re.split(r'[\s,"\'\(\)\+\:\-]+', query) if len(w) > 2 and w.lower() not in ("and", "or", "not", "the", "for", "with")][:5]
        search_terms = "+".join(clean_kw) if clean_kw else "drone+UAV"
        
        url = f"{self.BASE_URL}?search_query=all:{search_terms}&start=0&max_results={min(limit, 50)}&sortBy=submittedDate&sortOrder=descending"
        try:
            self.rate_limiter.wait()
            resp = requests.get(url, headers={"User-Agent": "AI-Research-Harness/0.1.0"}, timeout=15)
            if resp.status_code != 200:
                return []
            root = ET.fromstring(resp.content)
            entries = root.findall("atom:entry", ATOM_NS)
            papers = []
            for entry in entries:
                entry_dict = self._parse_xml_entry(entry)
                raw_item = RawItem(
                    source=SourceName.ARXIV,
                    external_id=entry_dict.get("arxiv_id", "unknown"),
                    payload=entry_dict,
                    payload_hash=self.compute_payload_hash(entry_dict),
                    http_status=200,
                )
                source_rec = self.map_to_source_record(raw_item)
                canon = self.map_to_canonical_paper(source_rec)
                papers.append(canon)
            return papers
        except Exception:
            return []
