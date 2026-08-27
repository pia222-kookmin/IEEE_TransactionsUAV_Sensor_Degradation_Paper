"""Unified Research Memory Manager Facade (Phase 3).

Coordinates 4-store synchronization:
1. Relational Store (PostgreSQL / SQLite)
2. Vector Semantic Store (Qdrant)
3. Academic Knowledge Graph (NetworkX / Neo4j)
4. Verifiable Evidence Store (Claim-to-Span)
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Union

from packages.memory.evidence.evidence_store import EvidenceStore, VerificationReport
from packages.memory.graph.graph_store import KnowledgeGraphStore
from packages.memory.hybrid_rag import HybridRAGResponse, HybridResearchRetriever
from packages.memory.relational.store import RelationalMemoryStore
from packages.memory.vector.qdrant_store import VectorMemoryStore


class ResearchMemoryManager:
    """Master facade for all research memory operations."""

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
        self.retriever = HybridResearchRetriever(
            relational_store=self.relational,
            vector_store=self.vector,
            graph_store=self.graph,
            evidence_store=self.evidence,
        )

    def close(self) -> None:
        self.relational.close()
        self.graph.save_to_disk()

    # --- Ingestion & Synchronization across all 4 stores ---
    def ingest_analyzed_paper(
        self,
        paper_id: str,
        title: str,
        abstract: Optional[str] = None,
        venue: Optional[str] = None,
        doi: Optional[str] = None,
        arxiv_id: Optional[str] = None,
        authors: Optional[List[str]] = None,
        structure: Optional[Any] = None,
        summary: Optional[Any] = None,
        evaluation: Optional[Any] = None,
        sections: Optional[Dict[str, Any]] = None,
        github_url: Optional[str] = None,
    ) -> None:
        """Simultaneously populates and links entities across all 4 memory layers."""
        # 1. Relational Store
        topic_list = []
        if structure and hasattr(structure, "dataset"):
            topic_list.extend(structure.dataset)
        self.relational.sync_paper(
            paper_id=paper_id,
            title=title,
            abstract=abstract,
            venue=venue,
            doi=doi,
            arxiv_id=arxiv_id,
            github_url=github_url,
            author_names=authors,
            topic_names=topic_list,
        )

        # 2. Vector Store (Whole-paper + Chunk-level)
        summary_text = f"{title}\n\n{abstract or ''}"
        if summary and hasattr(summary, "summary_10s"):
            summary_text += f"\n\nTL;DR: {summary.summary_10s}"
        self.vector.insert_record(
            collection_name="paper_embeddings",
            text=summary_text,
            metadata={"paper_id": paper_id, "title": title, "venue": venue, "doi": doi},
            record_id=f"paper_{paper_id}",
        )

        if sections:
            for s_name, sec_obj in sections.items():
                content = sec_obj.content if hasattr(sec_obj, "content") else str(sec_obj)
                if content.strip():
                    self.vector.insert_record(
                        collection_name="chunk_embeddings",
                        text=content[:2000],
                        metadata={"paper_id": paper_id, "title": title, "section": s_name},
                        record_id=f"chunk_{paper_id}_{s_name}",
                    )

        # 3. Knowledge Graph Store
        self.graph.add_node(paper_id, node_type="paper", label=title, venue=venue, doi=doi)
        if authors:
            for a_name in authors:
                a_id = f"author_{a_name.lower().replace(' ', '_')}"
                self.graph.add_node(a_id, node_type="author", label=a_name)
                self.graph.add_edge(paper_id, a_id, relation="authored_by")

        if github_url:
            self.graph.link_repository(paper_id, github_url)

        if structure:
            if hasattr(structure, "dataset") and structure.dataset:
                for ds in structure.dataset:
                    self.graph.link_dataset_usage(paper_id, ds)
            if hasattr(structure, "method") and structure.method:
                m_id = f"method_{structure.method[:30].lower().replace(' ', '_')}"
                self.graph.add_node(m_id, node_type="method", label=structure.method[:50])
                if hasattr(structure, "baseline") and structure.baseline:
                    for b in structure.baseline:
                        self.graph.link_method_improvement(structure.method[:50], b)

        # 4. Evidence Store
        if structure and hasattr(structure, "evidence_spans"):
            for claim_cat, quotes in structure.evidence_spans.items():
                for q in quotes:
                    if isinstance(q, str):
                        quote_txt = q
                        sec_name = claim_cat
                        p_num = 1
                    else:
                        quote_txt = q.quote_text if hasattr(q, "quote_text") else str(q)
                        sec_name = q.section_name if hasattr(q, "section_name") else claim_cat
                        p_num = q.page_number if hasattr(q, "page_number") else 1
                    self.evidence.register_evidence(
                        paper_id=paper_id,
                        quote_text=quote_txt,
                        section_name=sec_name,
                        page_number=p_num,
                        claim_id=claim_cat,
                    )

        self.graph.save_to_disk()

    # --- Query Interfaces ---
    def search_hybrid(self, query: str, top_k: int = 5) -> HybridRAGResponse:
        return self.retriever.search(query, top_k=top_k)

    def verify_claim(self, claim_text: str, paper_id: str) -> VerificationReport:
        return self.evidence.verify_claim(claim_text, paper_id)

    def get_method_lineage(self, method_name: str) -> List[Dict[str, Any]]:
        return self.graph.get_method_lineage(method_name)

    def get_memory_stats(self) -> Dict[str, Any]:
        return {
            "vector_store": self.vector.get_stats(),
            "knowledge_graph": self.graph.get_stats(),
            "evidence_store": self.evidence.get_stats(),
        }
