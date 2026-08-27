"""Unit tests for Vector Memory Store across 4 Collections (Phase 3.2)."""

from packages.memory.vector.embeddings import EmbeddingGenerator
from packages.memory.vector.qdrant_store import VectorMemoryStore


def test_embedding_generator_deterministic():
    embedder = EmbeddingGenerator(dimension=64)
    v1 = embedder.embed_text("Autonomous AI agents for scientific exploration")
    v2 = embedder.embed_text("Autonomous AI agents for scientific exploration")
    v3 = embedder.embed_text("Completely unrelated cooking recipe")

    assert len(v1) == 64
    assert v1 == v2  # Deterministic
    sim_same = embedder.cosine_similarity(v1, v2)
    sim_diff = embedder.cosine_similarity(v1, v3)

    assert abs(sim_same - 1.0) < 1e-4
    assert sim_diff < sim_same


def test_vector_store_collections():
    store = VectorMemoryStore()

    # 1. paper_embeddings
    store.insert_record(
        collection_name="paper_embeddings",
        text="Scalable Multi-Agent Collaboration via Hierarchical Reflection",
        metadata={"paper_id": "pap_01", "venue": "ICLR"},
        record_id="p_1",
    )

    # 2. chunk_embeddings
    store.insert_record(
        collection_name="chunk_embeddings",
        text="Section 2: The Meta-Critic loop monitors execution trace.",
        metadata={"paper_id": "pap_01", "section": "method"},
        record_id="c_1",
    )

    # 3. research_notes
    store.insert_record(
        collection_name="research_notes",
        text="Idea: Combine ReflexAgent with Tree-of-Thought search.",
        metadata={"author": "researcher"},
        record_id="n_1",
    )

    # 4. experiment_results
    store.insert_record(
        collection_name="experiment_results",
        text="ReflexAgent achieved 88.5% Pass@1 on HumanEval.",
        metadata={"dataset": "HumanEval", "metric": "Pass@1"},
        record_id="e_1",
    )

    # Perform search
    res_papers = store.search("paper_embeddings", "multi-agent collaboration", top_k=1)
    assert len(res_papers) == 1
    assert res_papers[0].metadata["paper_id"] == "pap_01"

    res_chunks = store.search("chunk_embeddings", "meta critic reflection", top_k=1)
    assert len(res_chunks) == 1
    assert res_chunks[0].metadata["section"] == "method"
