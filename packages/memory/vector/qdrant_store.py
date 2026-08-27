"""Vector Memory Store for Semantic Search across 4 Collections (Phase 3.2).

Collections:
1. paper_embeddings: Whole-paper summary embeddings
2. chunk_embeddings: Section and paragraph chunk embeddings
3. research_notes: Agent observations and analytical notes
4. experiment_results: Empirical benchmark data and metrics
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import uuid
from typing import Any, Dict, List, Optional

import requests
from pydantic import BaseModel, Field

from packages.memory.vector.embeddings import EmbeddingGenerator


class VectorSearchResult(BaseModel):
    id: str
    collection_name: str
    score: float
    text: str
    metadata: Dict[str, Any] = Field(default_factory=dict)


class VectorMemoryStore:
    """Manages vector collections with Qdrant and local memory fallback."""

    COLLECTIONS = [
        "paper_embeddings",
        "chunk_embeddings",
        "research_notes",
        "experiment_results",
    ]

    def __init__(
        self,
        qdrant_url: Optional[str] = None,
        embedder: Optional[EmbeddingGenerator] = None,
        persistence_path: Optional[str] = "data/vector_store.json",
    ):
        self.qdrant_url = (qdrant_url or os.getenv("QDRANT_URL", "http://localhost:6333")).rstrip("/")
        self.embedder = embedder or EmbeddingGenerator()
        self.persistence_path = Path(persistence_path) if persistence_path else None
        # In-memory / local fallback storage: {collection_name: list of records}
        self._local_storage: Dict[str, List[Dict[str, Any]]] = {c: [] for c in self.COLLECTIONS}
        self._load_from_disk()

    def _load_from_disk(self) -> None:
        if self.persistence_path and self.persistence_path.exists():
            try:
                data = json.loads(self.persistence_path.read_text(encoding="utf-8"))
                for c in self.COLLECTIONS:
                    if c in data:
                        self._local_storage[c] = data[c]
            except Exception:
                pass

    def _save_to_disk(self) -> None:
        if not self.persistence_path:
            return
        try:
            self.persistence_path.parent.mkdir(parents=True, exist_ok=True)
            self.persistence_path.write_text(json.dumps(self._local_storage, indent=2), encoding="utf-8")
        except Exception:
            pass

    def is_qdrant_available(self) -> bool:
        """Checks if Qdrant daemon is reachable."""
        try:
            r = requests.get(f"{self.qdrant_url}/collections", timeout=1)
            return r.status_code == 200
        except Exception:
            return False

    def insert_record(
        self,
        collection_name: str,
        text: str,
        metadata: Optional[Dict[str, Any]] = None,
        record_id: Optional[str] = None,
    ) -> str:
        """Embeds and indexes a text record into the specified collection."""
        if collection_name not in self.COLLECTIONS:
            raise ValueError(f"Unknown collection '{collection_name}'. Allowed: {self.COLLECTIONS}")

        rec_id = record_id or str(uuid.uuid4())
        vector = self.embedder.embed_text(text)
        meta = metadata or {}

        # 1. Store in Qdrant if available
        if self.is_qdrant_available():
            try:
                # Ensure collection exists
                self._ensure_qdrant_collection(collection_name, len(vector))
                payload = {
                    "points": [
                        {
                            "id": rec_id,
                            "vector": vector,
                            "payload": {"text": text, **meta},
                        }
                    ]
                }
                requests.put(f"{self.qdrant_url}/collections/{collection_name}/points", json=payload, timeout=3)
            except Exception:
                pass

        # 2. Always maintain in local storage for instant fallback & testing
        # Check if record_id exists and update
        existing = next((r for r in self._local_storage[collection_name] if r["id"] == rec_id), None)
        if existing:
            existing["text"] = text
            existing["vector"] = vector
            existing["metadata"] = meta
        else:
            self._local_storage[collection_name].append(
                {"id": rec_id, "text": text, "vector": vector, "metadata": meta}
            )

        self._save_to_disk()
        return rec_id

    def search(
        self,
        collection_name: str,
        query: str,
        top_k: int = 5,
        metadata_filter: Optional[Dict[str, Any]] = None,
    ) -> List[VectorSearchResult]:
        """Performs semantic similarity search over the target collection."""
        if collection_name not in self.COLLECTIONS:
            raise ValueError(f"Unknown collection '{collection_name}'. Allowed: {self.COLLECTIONS}")

        query_vec = self.embedder.embed_text(query)

        # 1. Try Qdrant search
        if self.is_qdrant_available():
            try:
                payload = {
                    "vector": query_vec,
                    "limit": top_k,
                    "with_payload": True,
                }
                resp = requests.post(f"{self.qdrant_url}/collections/{collection_name}/points/search", json=payload, timeout=3)
                if resp.status_code == 200:
                    data = resp.json()
                    results = []
                    for item in data.get("result", []):
                        payload_data = item.get("payload", {})
                        text = payload_data.pop("text", "")
                        results.append(
                            VectorSearchResult(
                                id=str(item["id"]),
                                collection_name=collection_name,
                                score=float(item.get("score", 0.0)),
                                text=text,
                                metadata=payload_data,
                            )
                        )
                    if results:
                        return results
            except Exception:
                pass

        # 2. Local Cosine Similarity Search
        scored_records = []
        for rec in self._local_storage[collection_name]:
            # Apply metadata filter if given
            if metadata_filter:
                match = True
                for k, v in metadata_filter.items():
                    if rec["metadata"].get(k) != v:
                        match = False
                        break
                if not match:
                    continue

            score = self.embedder.cosine_similarity(query_vec, rec["vector"])
            scored_records.append((score, rec))

        scored_records.sort(key=lambda x: x[0], reverse=True)
        top_records = scored_records[:top_k]

        return [
            VectorSearchResult(
                id=r["id"],
                collection_name=collection_name,
                score=score,
                text=r["text"],
                metadata=r["metadata"],
            )
            for score, r in top_records
        ]

    def _ensure_qdrant_collection(self, collection_name: str, dim: int) -> None:
        try:
            r = requests.get(f"{self.qdrant_url}/collections/{collection_name}", timeout=1)
            if r.status_code != 200:
                requests.put(
                    f"{self.qdrant_url}/collections/{collection_name}",
                    json={"vectors": {"size": dim, "distance": "Cosine"}},
                    timeout=2,
                )
        except Exception:
            pass

    def get_stats(self) -> Dict[str, Any]:
        """Returns item counts across all 4 collections."""
        return {
            "qdrant_available": self.is_qdrant_available(),
            "collections": {
                name: len(self._local_storage[name]) for name in self.COLLECTIONS
            },
        }
