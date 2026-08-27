"""Embedding Generator supporting Ollama, OpenAI, and Deterministic Local Fallback (Phase 3.2)."""

from __future__ import annotations

import hashlib
import math
import os
import re
from typing import List, Optional
import requests


class EmbeddingGenerator:
    """Generates normalized vector embeddings across Cloud OpenAI and Local Ollama."""

    def __init__(
        self,
        dimension: int = 384,
        ollama_model: str = "nomic-embed-text",
        openai_model: str = "text-embedding-3-small",
    ):
        self.dimension = dimension
        self.ollama_model = os.getenv("OLLAMA_EMBED_MODEL", ollama_model)
        self.openai_model = openai_model
        self.ollama_base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
        self.openai_api_key = os.getenv("OPENAI_API_KEY", "")

    def embed_text(self, text: str) -> List[float]:
        """Generates embedding vector for a given text snippet."""
        clean_text = text.strip()
        if not clean_text:
            return [0.0] * self.dimension

        # 1. Try Local Ollama Embedding
        if self._is_ollama_available():
            vec = self._embed_with_ollama(clean_text)
            if vec:
                return self._normalize(vec)

        # 2. Try OpenAI Embedding if key present
        if self.openai_api_key and self.openai_api_key.startswith("sk-"):
            vec = self._embed_with_openai(clean_text)
            if vec:
                return self._normalize(vec)

        # 3. Deterministic Bag-of-Words / Hash Vector Fallback
        return self._embed_deterministic_fallback(clean_text)

    def _is_ollama_available(self) -> bool:
        try:
            r = requests.get(f"{self.ollama_base_url}/api/tags", timeout=1)
            return r.status_code == 200
        except Exception:
            return False

    def _embed_with_ollama(self, text: str) -> Optional[List[float]]:
        try:
            resp = requests.post(
                f"{self.ollama_base_url}/api/embeddings",
                json={"model": self.ollama_model, "prompt": text},
                timeout=5,
            )
            if resp.status_code == 200:
                data = resp.json()
                return data.get("embedding")
        except Exception:
            pass
        return None

    def _embed_with_openai(self, text: str) -> Optional[List[float]]:
        try:
            resp = requests.post(
                "https://api.openai.com/v1/embeddings",
                headers={
                    "Authorization": f"Bearer {self.openai_api_key}",
                    "Content-Type": "application/json",
                },
                json={"model": self.openai_model, "input": text[:8000]},
                timeout=5,
            )
            if resp.status_code == 200:
                data = resp.json()
                return data["data"][0]["embedding"]
        except Exception:
            pass
        return None

    def _embed_deterministic_fallback(self, text: str) -> List[float]:
        """Generates a stable, high-entropy pseudo-semantic vector from token hashes."""
        vec = [0.0] * self.dimension
        tokens = re.findall(r"\w+", text.lower())
        if not tokens:
            return vec

        for idx, token in enumerate(tokens):
            h = int(hashlib.sha256(token.encode("utf-8")).hexdigest(), 16)
            pos = h % self.dimension
            sign = 1.0 if (h // self.dimension) % 2 == 0 else -1.0
            vec[pos] += sign * (1.0 / (1.0 + math.log(1.0 + idx)))

        return self._normalize(vec)

    @staticmethod
    def _normalize(vec: List[float]) -> List[float]:
        norm = math.sqrt(sum(x * x for x in vec))
        if norm == 0.0:
            return vec
        return [x / norm for x in vec]

    @staticmethod
    def cosine_similarity(v1: List[float], v2: List[float]) -> float:
        """Calculates cosine similarity between two normalized vectors."""
        if len(v1) != len(v2) or not v1:
            return 0.0
        return sum(a * b for a, b in zip(v1, v2))
