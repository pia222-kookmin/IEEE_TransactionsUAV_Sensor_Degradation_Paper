"""Unit and Integration tests for Multi-Store Hybrid RAG and ResearchMemoryManager (Phase 3.5)."""

import tempfile
from packages.memory.memory_manager import ResearchMemoryManager


def test_e2e_hybrid_rag_ingestion_and_search():
    with tempfile.TemporaryDirectory() as tmpdir:
        from packages.memory.graph.graph_store import KnowledgeGraphStore
        from packages.memory.relational.store import RelationalMemoryStore

        rel_store = RelationalMemoryStore(db_url=f"sqlite:///{tmpdir}/rag_test.db")
        kg_store = KnowledgeGraphStore(persistence_path=f"{tmpdir}/kg_test.json")

        mgr = ResearchMemoryManager(
            relational_store=rel_store,
            graph_store=kg_store,
        )

        try:
            # Mock structure and summary
            class MockStructure:
                dataset = ["GSM8K", "HumanEval"]
                method = "AgentPlan Hierarchical Framework"
                baseline = ["Standard ReAct"]
                evidence_spans = {
                    "method": ["AgentPlan decomposes reasoning into directed acyclic graphs."]
                }

            class MockSummary:
                summary_10s = "AgentPlan achieves state-of-the-art multi-agent planning on complex reasoning."

            mgr.ingest_analyzed_paper(
                paper_id="pap_agentplan_01",
                title="AgentPlan: Hierarchical Multi-Agent Planning with LLMs",
                abstract="We propose AgentPlan for coordinating autonomous agents.",
                venue="NeurIPS 2026",
                authors=["Dr. John Doe"],
                structure=MockStructure(),
                summary=MockSummary(),
                sections={
                    "method": "Section 2: AgentPlan decomposes reasoning into directed acyclic graphs."
                },
                github_url="https://github.com/org/agentplan",
            )

            # 1. Search via Hybrid RAG
            rag_response = mgr.search_hybrid("hierarchical multi-agent planning", top_k=3)

            assert len(rag_response.context_items) > 0
            assert "AgentPlan" in rag_response.context_items[0].content or "AgentPlan" in rag_response.context_items[0].title
            assert rag_response.context_items[0].score > 0.0

            # 2. Verify Knowledge Graph linkages
            neighbors = mgr.graph.get_neighbors("pap_agentplan_01")
            neighbor_labels = [n["label"] for n in neighbors]
            assert "Dr. John Doe" in neighbor_labels
            assert "GSM8K" in neighbor_labels

            # 3. Verify Claim via Evidence Store
            ver_report = mgr.verify_claim(
                "AgentPlan decomposes reasoning into directed acyclic graphs",
                "pap_agentplan_01",
            )
            assert ver_report.status == "VERIFIED"
            assert "directed acyclic graphs" in ver_report.evidence_quote

            # 4. Check memory stats
            stats = mgr.get_memory_stats()
            assert stats["knowledge_graph"]["total_nodes"] > 0
            assert stats["evidence_store"]["total_evidence_spans"] > 0
        finally:
            mgr.close()
