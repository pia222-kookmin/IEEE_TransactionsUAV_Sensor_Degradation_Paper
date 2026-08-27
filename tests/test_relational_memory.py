"""Unit tests for Relational Memory Store (PostgreSQL / SQLite) (Phase 3.1)."""

import tempfile
from packages.memory.relational.store import RelationalMemoryStore


def test_relational_paper_and_author_sync():
    with tempfile.TemporaryDirectory() as tmpdir:
        store = RelationalMemoryStore(db_url=f"sqlite:///{tmpdir}/rel_test.db")
        try:
            store.sync_paper(
                paper_id="pap_rel_01",
                title="Hierarchical Multi-Agent Systems",
                abstract="A framework for agent coordination.",
                venue="NeurIPS",
                author_names=["Alice Smith", "Bob Jones"],
                topic_names=["Multi-Agent", "LLM Reasoning"],
            )

            p_data = store.get_paper("pap_rel_01")
            assert p_data is not None
            assert p_data["title"] == "Hierarchical Multi-Agent Systems"
            assert "Alice Smith" in p_data["authors"]
            assert "Bob Jones" in p_data["authors"]
            assert "Multi-Agent" in p_data["topics"]
        finally:
            store.close()


def test_research_project_and_questions():
    with tempfile.TemporaryDirectory() as tmpdir:
        store = RelationalMemoryStore(db_url=f"sqlite:///{tmpdir}/rel_test.db")
        try:
            store.create_project(
                project_id="proj_001",
                title="Automated Science with LLMs",
                description="Investigating autonomous AI research agents.",
                tags=["AI Agents", "Automated Discovery"],
            )
            store.add_question_to_project(
                question_id="q_001",
                project_id="proj_001",
                question_text="Can multi-agent debate reduce mathematical hallucination?",
                hypothesis="Yes, by at least 25% on GSM8K.",
            )

            proj = store.get_project_summary("proj_001")
            assert proj is not None
            assert proj["title"] == "Automated Science with LLMs"
            assert len(proj["questions"]) == 1
            assert proj["questions"][0]["question_id"] == "q_001"
        finally:
            store.close()
