"""Unit tests for Content Hash Storage and Artifact Store."""

import tempfile
from pathlib import Path
import pytest

from packages.core.ontology.entities import ArtifactType
from packages.core.storage.hash_store import HashStore


def test_hash_storage_roundtrip():
    with tempfile.TemporaryDirectory() as tmpdir:
        store = HashStore(base_dir=tmpdir)
        content = '{"title": "Sample Research Paper", "abstract": "Reproducible AI"}'
        
        artifact, filepath = store.store_content(
            content=content,
            artifact_type=ArtifactType.PAPER,
            extension="json",
            url="https://arxiv.org/abs/2301.99999",
            source_name="arxiv",
        )

        assert filepath.exists()
        assert artifact.content_hash == HashStore.compute_sha256(content)
        assert artifact.artifact_type == ArtifactType.PAPER

        # Read back by hash
        retrieved_content = store.read_content_by_hash(artifact.content_hash)
        assert retrieved_content == content


def test_hash_storage_idempotence():
    with tempfile.TemporaryDirectory() as tmpdir:
        store = HashStore(base_dir=tmpdir)
        content = "Identical research artifact content"

        art1, path1 = store.store_content(content, ArtifactType.DOCUMENT, extension="txt")
        art2, path2 = store.store_content(content, ArtifactType.DOCUMENT, extension="txt")

        assert art1.content_hash == art2.content_hash
        assert path1 == path2
