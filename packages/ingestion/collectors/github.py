"""GitHub Repository Collector (Phase 1 P1 Technical Source).

Queries GitHub REST API for code implementations, repository metadata,
stars, licenses, and topics.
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
    ArtifactLink,
    CanonicalPaper,
    Checkpoint,
    ProvenanceEntry,
    QueryProfile,
    RawItem,
    SourceHealth,
    SourceName,
    SourceRecord,
    generate_ulid,
)


class GitHubCollector(BaseCollector):
    """Collector for research code repositories via GitHub REST API."""

    BASE_URL = "https://api.github.com"

    def __init__(self, rate_limit_rps: float = 1.0):
        self.token = os.getenv("GITHUB_TOKEN", "")
        # GitHub allows 5000 req/hr with token (~1.4 rps), 60 req/hr without token
        effective_rps = 1.2 if self.token else 0.015
        super().__init__(rate_limit_rps=effective_rps)

    @property
    def source(self) -> SourceName:
        return SourceName.GITHUB

    def _get_headers(self) -> Dict[str, str]:
        headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "AI-Research-Harness/0.1.0",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def validate_profile(self, profile: QueryProfile) -> None:
        if not profile.keywords.include:
            raise ValueError("GitHub search profile requires keywords.")

    def discover(self, profile: QueryProfile, checkpoint: Optional[Checkpoint] = None) -> List[RawItem]:
        self.validate_profile(profile)
        query_str = " ".join(profile.keywords.include)
        page = int(checkpoint.cursor) if checkpoint and checkpoint.cursor and checkpoint.cursor.isdigit() else 1
        per_page = min(profile.max_items_per_source, 30)

        url = f"{self.BASE_URL}/search/repositories"
        params = {
            "q": query_str,
            "sort": "stars",
            "order": "desc",
            "page": page,
            "per_page": per_page,
        }

        self.rate_limiter.wait()

        def make_request():
            return requests.get(url, params=params, headers=self._get_headers(), timeout=20)

        response = RetryHandler.execute_with_retry(make_request)
        if not response or response.status_code != 200:
            return []

        data = response.json()
        items = data.get("items", [])

        raw_items = []
        for idx, item in enumerate(items):
            repo_id = item.get("id") or item.get("full_name") or generate_ulid()
            payload_hash = self.compute_payload_hash(item)
            raw_items.append(
                RawItem(
                    source=SourceName.GITHUB,
                    external_id=str(repo_id),
                    payload=item,
                    payload_hash=payload_hash,
                    http_status=response.status_code,
                    page_cursor=str(page + 1),
                )
            )

        return raw_items

    def fetch_detail(self, external_id: str) -> Optional[RawItem]:
        # external_id is 'owner/repo' or numeric ID
        if "/" in external_id:
            url = f"{self.BASE_URL}/repos/{external_id}"
        else:
            url = f"{self.BASE_URL}/repositories/{external_id}"

        self.rate_limiter.wait()

        def make_request():
            return requests.get(url, headers=self._get_headers(), timeout=15)

        response = RetryHandler.execute_with_retry(make_request)
        if not response or response.status_code != 200:
            return None

        data = response.json()
        payload_hash = self.compute_payload_hash(data)
        return RawItem(
            source=SourceName.GITHUB,
            external_id=str(data.get("id", external_id)),
            payload=data,
            payload_hash=payload_hash,
            http_status=response.status_code,
        )

    def healthcheck(self) -> SourceHealth:
        start = time.time()
        try:
            resp = requests.get(f"{self.BASE_URL}/rate_limit", headers=self._get_headers(), timeout=10)
            latency = (time.time() - start) * 1000
            return SourceHealth(
                source=SourceName.GITHUB,
                latency_ms=latency,
                success_rate=1.0 if resp.status_code == 200 else 0.0,
                message=f"HTTP {resp.status_code}",
            )
        except Exception as e:
            return SourceHealth(source=SourceName.GITHUB, latency_ms=0.0, success_rate=0.0, message=str(e))

    def map_to_source_record(self, raw_item: RawItem) -> SourceRecord:
        return SourceRecord(
            source=SourceName.GITHUB,
            external_id=raw_item.external_id,
            raw_id=raw_item.raw_id,
            payload=raw_item.payload,
            mapper_version="1.0.0",
        )

    def map_to_canonical_paper(self, source_record: SourceRecord) -> CanonicalPaper:
        """Constructs a Canonical record representing the codebase repository."""
        p = source_record.payload
        full_name = p.get("full_name") or p.get("name") or "GitHub Repo"
        description = p.get("description") or ""
        html_url = p.get("html_url")
        topics = p.get("topics", [])
        stars = p.get("stargazers_count", 0)

        pub_date, precision = Normalizer.parse_date_with_precision(p.get("created_at"))

        provenance = ProvenanceEntry(
            source=SourceName.GITHUB,
            external_id=source_record.external_id,
            source_record_id=source_record.source_record_id,
            fields_supplied=["title", "description", "github_url", "stars", "topics"],
        )

        return CanonicalPaper(
            title=full_name,
            title_normalized=Normalizer.normalize_title_for_matching(full_name),
            abstract=f"{description} (Stars: {stars}, Topics: {', '.join(topics)})",
            publication_date=pub_date,
            date_precision=precision,
            venue="GitHub",
            github_url=html_url,
            url=html_url,
            categories=topics,
            source=SourceName.GITHUB,
            provenance=[provenance],
        )
