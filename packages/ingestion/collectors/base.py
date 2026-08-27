"""Base Collector Protocol, RateLimiter, and Retry Handler (Phase 1).

Implements common contracts and network resiliency specified in
Section 4 and 9 of docs/PHASE_1_RESEARCH_DATA_COLLECTION_ARCHITECTURE.md.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import random
import time
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple, Protocol, runtime_checkable

import aiohttp
import requests

from packages.ingestion.models.source_record import (
    CanonicalPaper,
    Checkpoint,
    QueryProfile,
    RawItem,
    SourceHealth,
    SourceName,
    SourceRecord,
    generate_ulid,
)


class RateLimiter:
    """Token bucket / delay rate limiter with 429 backoff support."""

    def __init__(self, requests_per_second: float = 2.0):
        self.min_interval = 1.0 / max(0.1, requests_per_second)
        self.last_request_time = 0.0

    def wait(self) -> None:
        """Blocks synchronously until rate limit interval has passed."""
        now = time.time()
        elapsed = now - self.last_request_time
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)
        self.last_request_time = time.time()

    async def async_wait(self) -> None:
        """Asynchronously waits until rate limit interval has passed."""
        now = time.time()
        elapsed = now - self.last_request_time
        if elapsed < self.min_interval:
            await asyncio.sleep(self.min_interval - elapsed)
        self.last_request_time = time.time()


class RetryHandler:
    """Executes HTTP calls with exponential backoff, jitter, and 429 Retry-After parsing."""

    @staticmethod
    def execute_with_retry(
        func, max_retries: int = 3, initial_delay: float = 1.0, backoff_factor: float = 2.0
    ):
        delay = initial_delay
        for attempt in range(max_retries + 1):
            try:
                response = func()
                if hasattr(response, "status_code"):
                    if response.status_code == 429:
                        # Parse Retry-After header if present
                        retry_after = response.headers.get("Retry-After")
                        wait_time = float(retry_after) if retry_after and retry_after.isdigit() else delay
                        jitter = random.uniform(0.1, 0.5) * wait_time
                        time.sleep(wait_time + jitter)
                        delay *= backoff_factor
                        continue
                    elif response.status_code >= 500:
                        if attempt < max_retries:
                            jitter = random.uniform(0.1, 0.5) * delay
                            time.sleep(delay + jitter)
                            delay *= backoff_factor
                            continue
                return response
            except (requests.RequestException, Exception) as err:
                if attempt < max_retries:
                    jitter = random.uniform(0.1, 0.5) * delay
                    time.sleep(delay + jitter)
                    delay *= backoff_factor
                else:
                    raise err
        return None


@runtime_checkable
class CollectorProtocol(Protocol):
    source: SourceName

    def validate_profile(self, profile: QueryProfile) -> None: ...
    def discover(self, profile: QueryProfile, checkpoint: Optional[Checkpoint] = None) -> List[RawItem]: ...
    def fetch_detail(self, external_id: str) -> Optional[RawItem]: ...
    def healthcheck(self) -> SourceHealth: ...
    def map_to_source_record(self, raw_item: RawItem) -> SourceRecord: ...
    def map_to_canonical_paper(self, source_record: SourceRecord) -> CanonicalPaper: ...


class BaseCollector(ABC):
    """Abstract Base Class implementing standard collector workflows."""

    def __init__(self, rate_limit_rps: float = 2.0):
        self.rate_limiter = RateLimiter(requests_per_second=rate_limit_rps)

    @property
    @abstractmethod
    def source(self) -> SourceName:
        pass

    @abstractmethod
    def validate_profile(self, profile: QueryProfile) -> None:
        pass

    @abstractmethod
    def discover(self, profile: QueryProfile, checkpoint: Optional[Checkpoint] = None) -> List[RawItem]:
        pass

    @abstractmethod
    def fetch_detail(self, external_id: str) -> Optional[RawItem]:
        pass

    @abstractmethod
    def healthcheck(self) -> SourceHealth:
        pass

    @abstractmethod
    def map_to_source_record(self, raw_item: RawItem) -> SourceRecord:
        pass

    @abstractmethod
    def map_to_canonical_paper(self, source_record: SourceRecord) -> CanonicalPaper:
        pass

    @staticmethod
    def compute_payload_hash(payload: Any) -> str:
        """Computes deterministic SHA-256 string for arbitrary payload."""
        if isinstance(payload, (dict, list)):
            dumped = json.dumps(payload, sort_keys=True, default=str)
        else:
            dumped = str(payload)
        return hashlib.sha256(dumped.encode("utf-8")).hexdigest()
