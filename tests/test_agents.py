"""Unit and Integration tests for Multi-Agent Research Core (Phase 4)."""

import tempfile
from packages.agents.coordinator import ResearchAgentOrchestrator
from packages.agents.evidence.evidence_agent import EvidenceAgent
from packages.agents.learning.learning_agent import LearningAgent
from packages.agents.paper_analyst.paper_analyst_agent import PaperAnalystAgent
from packages.agents.research_analyst.research_analyst_agent import ResearchAnalystAgent
from packages.agents.reviewer.reviewer_agent import ReviewerAgent
from packages.agents.scout.scout_agent import ScoutAgent
from packages.memory.memory_manager import ResearchMemoryManager


def test_scout_agent_discovery():
    agent = ScoutAgent()
    result = agent.run(query="autonomous multi-agent systems", max_results=2)
    assert result.success is True
    assert result.role == "literature_and_tech_discovery"
    assert "briefing" in result.data
    assert len(result.trace) >= 2


def test_paper_analyst_agent_and_evidence_agent():
    with tempfile.TemporaryDirectory() as tmpdir:
        from packages.memory.graph.graph_store import KnowledgeGraphStore
        from packages.memory.relational.store import RelationalMemoryStore

        rel_store = RelationalMemoryStore(db_url=f"sqlite:///{tmpdir}/agent_test.db")
        kg_store = KnowledgeGraphStore(persistence_path=f"{tmpdir}/kg_agent_test.json")

        mgr = ResearchMemoryManager(relational_store=rel_store, graph_store=kg_store)

        try:
            # Seed a paper
            mgr.relational.sync_paper(
                paper_id="pap_agent_001",
                title="Tree-of-Thought Reasoning with Multi-Agent Reflection",
                abstract="We propose a tree search algorithm for LLM multi-agent systems.",
                venue="ICML 2026",
                author_names=["Alice Smith"],
            )
            mgr.evidence.register_evidence(
                paper_id="pap_agent_001",
                quote_text="Tree-of-Thought improves mathematical accuracy by 34.5% over Chain-of-Thought.",
                section_name="Results",
                page_number=7,
                claim_id="accuracy_claim",
            )

            # 1. Test Evidence Agent
            ev_agent = EvidenceAgent(memory_manager=mgr)
            ev_res = ev_agent.run(
                paper_id="pap_agent_001",
                claims=["Tree-of-Thought improves mathematical accuracy over Chain-of-Thought"],
            )
            assert ev_res.success is True
            assert len(ev_res.data["evidence_spans"]) >= 1
            assert len(ev_res.data["claim_verifications"]) == 1
            assert ev_res.data["claim_verifications"][0]["status"] == "VERIFIED"

            # 2. Test Learning Agent
            learn_agent = LearningAgent(memory_manager=mgr)
            learn_res = learn_agent.run(paper_id="pap_agent_001")
            assert learn_res.success is True
            assert "tutorial_and_blueprint" in learn_res.data

            # 3. Test Reviewer Agent
            rev_agent = ReviewerAgent(memory_manager=mgr)
            rev_res = rev_agent.run(
                paper_id="pap_agent_001",
                analysis_text="The paper claims 34.5% improvement.",
                claims_to_check=["Tree-of-Thought improves mathematical accuracy over Chain-of-Thought"],
            )
            assert rev_res.success is True
            assert rev_res.data["decision"] == "APPROVED"
            assert rev_res.data["hallucination_risk"] == "LOW"

            # 4. Test Research Analyst Agent
            res_analyst = ResearchAnalystAgent(memory_manager=mgr)
            res_report = res_analyst.run(paper_ids=["pap_agent_001"], topic="LLM Reasoning")
            assert res_report.success is True
            assert "synthesis_report" in res_report.data
        finally:
            mgr.close()


def test_research_agent_orchestrator_pipeline():
    with tempfile.TemporaryDirectory() as tmpdir:
        from packages.memory.graph.graph_store import KnowledgeGraphStore
        from packages.memory.relational.store import RelationalMemoryStore

        rel_store = RelationalMemoryStore(db_url=f"sqlite:///{tmpdir}/orch_test.db")
        kg_store = KnowledgeGraphStore(persistence_path=f"{tmpdir}/kg_orch_test.json")
        mgr = ResearchMemoryManager(relational_store=rel_store, graph_store=kg_store)

        try:
            mgr.relational.sync_paper(
                paper_id="pap_orch_001",
                title="Self-Reflective Multi-Agent Architectures",
                abstract="Analyzing autonomous agents with reflection.",
                venue="NeurIPS",
            )
            mgr.evidence.register_evidence(
                paper_id="pap_orch_001",
                quote_text="Self-reflection reduces decision latency by 20%.",
                section_name="Evaluation",
                page_number=5,
            )

            orchestrator = ResearchAgentOrchestrator(memory_manager=mgr)

            pipeline_res = orchestrator.run_deep_dive_pipeline(paper_id="pap_orch_001")
            assert pipeline_res.pipeline_name == "deep_paper_dive"
            assert pipeline_res.success is True
            assert "paper_analyst" in pipeline_res.stages
            assert "evidence" in pipeline_res.stages
            assert "learning" in pipeline_res.stages
            assert "reviewer" in pipeline_res.stages
        finally:
            mgr.close()
