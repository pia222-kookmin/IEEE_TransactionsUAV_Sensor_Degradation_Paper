"""Long-term Research Memory and Hybrid RAG Tools (Phase 9)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from packages.memory.memory_manager import ResearchMemoryManager


def search_memory(query: str, top_k: int = 5) -> Dict[str, Any]:
    """Queries Qdrant vector store, SQLite metadata, and knowledge graph."""
    mem = ResearchMemoryManager()
    try:
        rag_res = mem.search_hybrid(query=query, top_k=top_k)
        return {
            "query": query,
            "hits_count": len(rag_res.context_items),
            "context_items": [c.model_dump(mode="json") for c in rag_res.context_items],
            "graph_entities": rag_res.graph_entities_discovered,
        }
    finally:
        mem.close()


def save_memory(paper_id: str, content: str, metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Indexes research claim, evidence, or summary into long-term vector & relational memory."""
    mem = ResearchMemoryManager()
    try:
        meta = metadata or {}
        # 1. Relational
        mem.relational.sync_paper(
            paper_id=paper_id,
            title=meta.get("title", f"Paper {paper_id}"),
            abstract=content[:300],
            venue=meta.get("venue", "IEEE Transactions"),
        )


        # 2. Vector Store
        mem.vector.insert_record(
            collection_name="paper_embeddings",
            text=content,
            metadata=meta,
            record_id=f"paper_{paper_id}",
        )

        # 3. Knowledge Graph
        mem.graph.add_node(
            node_id=paper_id,
            node_type="paper",
            label=meta.get("title", f"Paper {paper_id}"),
        )


        return {
            "success": True,
            "paper_id": paper_id,
            "memory_layers_updated": ["Relational_SQLite", "Qdrant_Vector", "KnowledgeGraph"],
        }
    finally:
        mem.close()
