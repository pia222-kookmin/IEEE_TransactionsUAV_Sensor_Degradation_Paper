"""Content Hash Storage and Research Artifact Manager (Phase 0).

Provides deterministic content-addressable storage (SHA-256) for raw, derived,
and artifact data in compliance with Section 4 and 6 of docs/PHASE_0_SYSTEM_ARCHITECTURE.md.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, Optional, Tuple, Union

from packages.core.ontology.entities import ArtifactType, ResearchArtifact


class HashStore:
    """Manages content-addressed storage for research artifacts."""

    def __init__(self, base_dir: Union[str, Path] = "./data"):
        self.base_dir = Path(base_dir).resolve()
        self.raw_dir = self.base_dir / "raw"
        self.derived_dir = self.base_dir / "derived"
        self.artifacts_dir = self.base_dir / "artifacts"
        self._ensure_directories()

    def _ensure_directories(self) -> None:
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.derived_dir.mkdir(parents=True, exist_ok=True)
        self.artifacts_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def compute_sha256(content: Union[str, bytes]) -> str:
        """Computes SHA-256 hash string for raw string or bytes."""
        if isinstance(content, str):
            content_bytes = content.encode("utf-8")
        else:
            content_bytes = content
        return hashlib.sha256(content_bytes).hexdigest()

    def store_content(
        self,
        content: Union[str, bytes],
        artifact_type: ArtifactType,
        extension: str = "json",
        url: Optional[str] = None,
        doi: Optional[str] = None,
        arxiv_id: Optional[str] = None,
        source_name: Optional[str] = None,
        parent_artifact_ids: Optional[list] = None,
    ) -> Tuple[ResearchArtifact, Path]:
        """Stores content addressed by its SHA-256 hash and creates a ResearchArtifact entity."""
        content_hash = self.compute_sha256(content)
        
        # Decide directory bucket
        if artifact_type in (ArtifactType.PAPER, ArtifactType.DOCUMENT) and not parent_artifact_ids:
            target_dir = self.raw_dir
        elif parent_artifact_ids:
            target_dir = self.derived_dir
        else:
            target_dir = self.artifacts_dir

        file_ext = extension.lstrip(".")
        filename = f"{content_hash}.{file_ext}"
        filepath = target_dir / filename

        # Write file if not already exists (idempotent / deduplicated by hash)
        if not filepath.exists():
            if isinstance(content, str):
                filepath.write_text(content, encoding="utf-8")
            else:
                filepath.write_bytes(content)

        artifact = ResearchArtifact(
            artifact_type=artifact_type,
            url=url,
            doi=doi,
            arxiv_id=arxiv_id,
            content_hash=content_hash,
            source_name=source_name,
            parent_artifact_ids=parent_artifact_ids or [],
            extra_metadata={
                "local_file_path": str(filepath),
                "file_size_bytes": len(content.encode("utf-8") if isinstance(content, str) else content),
            },
        )
        return artifact, filepath

    def read_content_by_hash(self, content_hash: str) -> Optional[str]:
        """Looks up and reads text content across raw, derived, and artifacts directories."""
        for directory in (self.raw_dir, self.derived_dir, self.artifacts_dir):
            for file_path in directory.glob(f"{content_hash}.*"):
                if file_path.is_file():
                    return file_path.read_text(encoding="utf-8", errors="replace")
        return None
