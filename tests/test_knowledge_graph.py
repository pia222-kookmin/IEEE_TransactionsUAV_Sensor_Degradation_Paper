"""Unit tests for Academic Knowledge Graph with Multi-Hop Traversal (Phase 3.3)."""

import tempfile
from packages.memory.graph.graph_store import KnowledgeGraphStore


def test_knowledge_graph_relations_and_multihop():
    with tempfile.TemporaryDirectory() as tmpdir:
        kg = KnowledgeGraphStore(persistence_path=f"{tmpdir}/kg.json")

        # Papers
        kg.add_node("pap_A", node_type="paper", label="Paper A (ReflexAgent)")
        kg.add_node("pap_B", node_type="paper", label="Paper B (ReAct)")
        kg.add_node("pap_C", node_type="paper", label="Paper C (CoT)")

        # Citations: A cites B, B cites C
        kg.link_citation("pap_A", "pap_B")
        kg.link_citation("pap_B", "pap_C")

        # Method lineage: ReflexAgent improves ReAct, ReAct improves Chain-of-Thought
        kg.link_method_improvement("ReflexAgent", "ReAct")
        kg.link_method_improvement("ReAct", "Chain-of-Thought")

        # Dataset & Repository
        kg.link_dataset_usage("pap_A", "HumanEval")
        kg.link_repository("pap_A", "https://github.com/org/reflexagent")

        # 1. Verify Citation Subgraph (2-hop)
        subgraph = kg.get_citation_subgraph("pap_A", depth=2)
        node_ids = [n["node_id"] for n in subgraph["nodes"]]
        assert "pap_A" in node_ids
        assert "pap_B" in node_ids
        assert "pap_C" in node_ids
        assert len(subgraph["edges"]) == 2

        # 2. Verify Method Evolution Lineage
        lineage = kg.get_method_lineage("ReflexAgent")
        assert len(lineage) == 2
        assert lineage[0]["improver"] == "ReflexAgent"
        assert lineage[0]["baseline"] == "ReAct"
        assert lineage[1]["improver"] == "ReAct"
        assert lineage[1]["baseline"] == "Chain-of-Thought"

        # 3. Test persistence
        kg.save_to_disk()
        kg_reloaded = KnowledgeGraphStore(persistence_path=f"{tmpdir}/kg.json")
        assert kg_reloaded.graph.number_of_nodes() == kg.graph.number_of_nodes()
