"""Hugging Face Hub Collector (Phase 1 P2 Technical Source).

Queries Hugging Face Hub API for AI models, datasets, and card metadata.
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


class HuggingFaceCollector(BaseCollector):
    """Collector for Hugging Face models and datasets."""

    MODELS_URL = "https://huggingface.co/api/models"
    DATASETS_URL = "https://huggingface.co/api/datasets"

    def __init__(self, rate_limit_rps: float = 3.0):
        super().__init__(rate_limit_rps=rate_limit_rps)
        self.token = os.getenv("HUGGINGFACE_TOKEN", "")

    @property
    def source(self) -> SourceName:
        return SourceName.HUGGINGFACE

    def _get_headers(self) -> Dict[str, str]:
        headers = {"User-Agent": "AI-Research-Harness/0.1.0"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def validate_profile(self, profile: QueryProfile) -> None:
        if not profile.keywords.include:
            raise ValueError("Hugging Face query requires keywords.")

    def discover(self, profile: QueryProfile, checkpoint: Optional[Checkpoint] = None) -> List[RawItem]:
        self.validate_profile(profile)
        query_str = " ".join(profile.keywords.include)
        limit = min(profile.max_items_per_source, 30)

        params = {
            "search": query_str,
            "limit": limit,
            "full": "false",
        }

        self.rate_limiter.wait()

        def make_request():
            return requests.get(self.MODELS_URL, params=params, headers=self._get_headers(), timeout=20)

        response = RetryHandler.execute_with_retry(make_request)
        if not response or response.status_code != 200:
            return []

        models_list = response.json()
        raw_items = []
        for idx, item in enumerate(models_list):
            model_id = item.get("id") or item.get("_id") or generate_ulid()
            payload_hash = self.compute_payload_hash(item)
            raw_items.append(
                RawItem(
                    source=SourceName.HUGGINGFACE,
                    external_id=str(model_id),
                    payload=item,
                    payload_hash=payload_hash,
                    http_status=response.status_code,
                    page_cursor=str(idx + 1),
                )
            )

        return raw_items

    def fetch_detail(self, external_id: str) -> Optional[RawItem]:
        url = f"{self.MODELS_URL}/{external_id}"
        self.rate_limiter.wait()

        def make_request():
            return requests.get(url, headers=self._get_headers(), timeout=15)

        response = RetryHandler.execute_with_retry(make_request)
        if not response or response.status_code != 200:
            return None

        data = response.json()
        payload_hash = self.compute_payload_hash(data)
        return RawItem(
            source=SourceName.HUGGINGFACE,
            external_id=str(data.get("id", external_id)),
            payload=data,
            payload_hash=payload_hash,
            http_status=response.status_code,
        )

    def healthcheck(self) -> SourceHealth:
        start = time.time()
        try:
            resp = requests.get(self.MODELS_URL, params={"search": "gpt", "limit": 1}, headers=self._get_headers(), timeout=10)
            latency = (time.time() - start) * 1000
            return SourceHealth(
                source=SourceName.HUGGINGFACE,
                latency_ms=latency,
                success_rate=1.0 if resp.status_code == 200 else 0.0,
                message=f"HTTP {resp.status_code}",
            )
        except Exception as e:
            return SourceHealth(source=SourceName.HUGGINGFACE, latency_ms=0.0, success_rate=0.0, message=str(e))

    def map_to_source_record(self, raw_item: RawItem) -> SourceRecord:
        return SourceRecord(
            source=SourceName.HUGGINGFACE,
            external_id=raw_item.external_id,
            raw_id=raw_item.raw_id,
            payload=raw_item.payload,
            mapper_version="1.0.0",
        )

    def map_to_canonical_paper(self, source_record: SourceRecord) -> CanonicalPaper:
        p = source_record.payload
        model_id = p.get("id") or p.get("modelId") or source_record.external_id
        downloads = p.get("downloads", 0)
        likes = p.get("likes", 0)
        tags = p.get("tags", [])
        pipeline_tag = p.get("pipeline_tag")
        if pipeline_tag:
            tags.append(pipeline_tag)

        pub_date, precision = Normalizer.parse_date_with_precision(p.get("lastModified") or p.get("createdAt"))
        url = f"https://huggingface.co/{model_id}"

        provenance = ProvenanceEntry(
            source=SourceName.HUGGINGFACE,
            external_id=source_record.external_id,
            source_record_id=source_record.source_record_id,
            fields_supplied=["title", "url", "downloads", "tags"],
        )

        return CanonicalPaper(
            title=f"HF Model: {model_id}",
            title_normalized=Normalizer.normalize_title_for_matching(model_id),
            abstract=f"Hugging Face model {model_id} (Downloads: {downloads}, Likes: {likes}, Pipeline: {pipeline_tag})",
            publication_date=pub_date,
            date_precision=precision,
            venue="Hugging Face",
            url=url,
            categories=tags,
            source=SourceName.HUGGINGFACE,
            provenance=[provenance],
        )
