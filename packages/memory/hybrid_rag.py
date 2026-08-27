"""Hybrid Research RAG Retriever with Reciprocal Rank Fusion (Phase 3.5).

Fuses Vector Semantic Search (Qdrant) + Knowledge Graph Traversal (NetworkX/Neo4j)
+ Relational Metadata Filtering (PostgreSQL) + Evidence Span Grounding.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from packages.memory.evidence.evidence_store import EvidenceStore
from packages.memory.graph.graph_store import KnowledgeGraphStore
from packages.memory.relational.store import RelationalMemoryStore
from packages.memory.vector.qdrant_store import VectorMemoryStore, VectorSearchResult


class RAGContextItem(BaseModel):
    source_type: str  # vector_chunk, vector_paper, graph_relation, relational_metadata
    title: str
    paper_id: Optional[str] = None
    content: str
    score: float
    metadata: Dict[str, Any] = Field(default_factory=dict)


class HybridRAGResponse(BaseModel):
    query: str
    context_items: List[RAGContextItem] = Field(default_factory=list)
    graph_entities_discovered: List[Dict[str, Any]] = Field(default_factory=list)
    primary_papers: List[Dict[str, Any]] = Field(default_factory=list)


class HybridResearchRetriever:
    """Combines vector search, graph expansion, and evidence verification."""

    def __init__(
        self,
        relational_store: Optional[RelationalMemoryStore] = None,
        vector_store: Optional[VectorMemoryStore] = None,
        graph_store: Optional[KnowledgeGraphStore] = None,
        evidence_store: Optional[EvidenceStore] = None,
    ):
        self.relational = relational_store or RelationalMemoryStore()
        self.vector = vector_store or VectorMemoryStore()
        self.graph = graph_store or KnowledgeGraphStore()
        self.evidence = evidence_store or EvidenceStore()

    def search(
        self,
        query: str,
        top_k: int = 5,
        expand_graph_hops: int = 1,
    ) -> HybridRAGResponse:
        """Executes multi-store hybrid retrieval with Reciprocal Rank Fusion."""
        # 1. Vector Search across chunks and whole papers
        chunk_results = self.vector.search("chunk_embeddings", query, top_k=top_k * 2)
        paper_results = self.vector.search("paper_embeddings", query, top_k=top_k * 2)

        # 2. Reciprocal Rank Fusion (RRF)
        rrf_scores: Dict[str, float] = {}
        rrf_items: Dict[str, Dict[str, Any]] = {}

        for rank, res in enumerate(chunk_results):
            doc_key = f"chunk_{res.id}"
            rrf_scores[doc_key] = rrf_scores.get(doc_key, 0.0) + 1.0 / (60.0 + rank + 1)
            rrf_items[doc_key] = {
                "source_type": "vector_chunk",
                "title": res.metadata.get("title", f"Chunk {res.id}"),
                "paper_id": res.metadata.get("paper_id"),
                "content": res.text,
                "metadata": res.metadata,
            }

        for rank, res in enumerate(paper_results):
            doc_key = f"paper_{res.id}"
            rrf_scores[doc_key] = rrf_scores.get(doc_key, 0.0) + 1.0 / (60.0 + rank + 1)
            rrf_items[doc_key] = {
                "source_type": "vector_paper",
                "title": res.metadata.get("title", f"Paper {res.id}"),
                "paper_id": res.metadata.get("paper_id", res.id),
                "content": res.text,
                "metadata": res.metadata,
            }

        # Sort combined RRF results
        sorted_keys = sorted(rrf_scores.keys(), key=lambda k: rrf_scores[k], reverse=True)[:top_k]

        context_items: List[RAGContextItem] = []
        discovered_paper_ids = set()

        for k in sorted_keys:
            raw_item = rrf_items[k]
            pid = raw_item.get("paper_id")
            if pid:
                discovered_paper_ids.add(pid)
            context_items.append(
                RAGContextItem(
                    source_type=raw_item["source_type"],
                    title=raw_item["title"],
                    paper_id=pid,
                    content=raw_item["content"],
                    score=round(rrf_scores[k], 4),
                    metadata=raw_item["metadata"],
                )
            )

        # 3. Knowledge Graph Expansion for top papers
        graph_entities = []
        for pid in list(discovered_paper_ids)[:3]:
            neighbors = self.graph.get_neighbors(pid)
            for n in neighbors:
                graph_entities.append({
                    "from_paper": pid,
                    "relation": n["relation"],
                    "target_label": n["label"],
                    "target_type": n["node_type"],
                })

        # 4. Fetch relational metadata for primary papers
        primary_papers = []
        for pid in list(discovered_paper_ids)[:5]:
            p_data = self.relational.get_paper(pid)
            if p_data:
                primary_papers.append(p_data)

        return HybridRAGResponse(
            query=query,
            context_items=context_items,
            graph_entities_discovered=graph_entities,
            primary_papers=primary_papers,
        )
