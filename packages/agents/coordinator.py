"""Research Agent Orchestrator & Multi-Agent Collaboration Coordinator (Phase 4).

Coordinates autonomous pipelines among 6 specialized research agents:
- Scout Agent (Discovery)
- Paper Analyst Agent (Decomposition)
- Evidence Agent (Grounding)
- Research Analyst Agent (Synthesis & Gaps)
- Learning Agent (Tutorials & Reproduction)
- Reviewer Agent (Verification & Quality Gate)
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from packages.agents.base import AgentExecutionResult
from packages.agents.evidence.evidence_agent import EvidenceAgent
from packages.agents.learning.learning_agent import LearningAgent
from packages.agents.paper_analyst.paper_analyst_agent import PaperAnalystAgent
from packages.agents.research_analyst.research_analyst_agent import ResearchAnalystAgent
from packages.agents.reviewer.reviewer_agent import ReviewerAgent
from packages.agents.scout.scout_agent import ScoutAgent
from packages.intelligence.extractors.llm_provider import HybridLLMRouter
from packages.memory.memory_manager import ResearchMemoryManager


class PipelineExecutionResult(BaseModel):
    pipeline_name: str
    success: bool
    stages: Dict[str, Any] = Field(default_factory=dict)
    final_output: Dict[str, Any] = Field(default_factory=dict)
    summary: str


class ResearchAgentOrchestrator:
    """Master Coordinator orchestrating autonomous multi-agent research pipelines."""

    def __init__(
        self,
        llm_router: Optional[HybridLLMRouter] = None,
        memory_manager: Optional[ResearchMemoryManager] = None,
    ):
        self.router = llm_router or HybridLLMRouter()
        self.memory = memory_manager or ResearchMemoryManager()

        # Initialize all 6 Specialized Agents
        self.scout = ScoutAgent(llm_router=self.router, memory_manager=self.memory)
        self.analyst = PaperAnalystAgent(llm_router=self.router, memory_manager=self.memory)
        self.evidence = EvidenceAgent(llm_router=self.router, memory_manager=self.memory)
        self.research_analyst = ResearchAnalystAgent(llm_router=self.router, memory_manager=self.memory)
        self.learning = LearningAgent(llm_router=self.router, memory_manager=self.memory)
        self.reviewer = ReviewerAgent(llm_router=self.router, memory_manager=self.memory)

    def close(self) -> None:
        self.memory.close()

    # --- Pipeline 1: Deep Paper Dive Pipeline ---
    def run_deep_dive_pipeline(self, paper_id: str, pdf_path: Optional[str] = None) -> PipelineExecutionResult:
        """Executes Analysis -> Evidence Grounding -> Learning Blueprint -> Reviewer Gatekeeping."""
        stages = {}

        # Stage 1: Paper Analyst
        analyst_res = self.analyst.run(paper_id=paper_id, pdf_path=pdf_path)
        stages["paper_analyst"] = analyst_res.data

        # Stage 2: Evidence Agent
        claims = [
            f"The method addresses problem: {analyst_res.data.get('problem')}",
            f"The paper achieves result: {analyst_res.data.get('empirical_results')}",
        ]
        evidence_res = self.evidence.run(paper_id=paper_id, claims=claims)
        stages["evidence"] = evidence_res.data

        # Stage 3: Learning Agent
        learning_res = self.learning.run(paper_id=paper_id)
        stages["learning"] = learning_res.data

        # Stage 4: Reviewer Agent
        review_res = self.reviewer.run(
            paper_id=paper_id,
            analysis_text=analyst_res.data.get("executive_summary", ""),
            claims_to_check=claims,
        )
        stages["reviewer"] = review_res.data

        summary = (
            f"Deep Dive Pipeline completed for '{analyst_res.data.get('title', paper_id)}'. "
            f"Reviewer Decision: {review_res.data.get('decision')} "
            f"(Score: {analyst_res.data.get('overall_score', 0):.1f}/100)"
        )

        return PipelineExecutionResult(
            pipeline_name="deep_paper_dive",
            success=review_res.data.get("decision") != "REJECTED",
            stages=stages,
            final_output={
                "paper_id": paper_id,
                "title": analyst_res.data.get("title"),
                "structure": analyst_res.data,
                "learning_guide": learning_res.data.get("tutorial_and_blueprint"),
                "review_verdict": review_res.data,
            },
            summary=summary,
        )

    # --- Pipeline 2: Topic Discovery Pipeline ---
    def run_topic_discovery_pipeline(self, topic: str, max_papers: int = 3) -> PipelineExecutionResult:
        """Executes Scout Discovery -> Comparative Trend Analysis -> Reviewer Verification."""
        stages = {}

        # Stage 1: Scout
        scout_res = self.scout.run(query=topic, max_results=max_papers)
        stages["scout"] = scout_res.data

        # Stage 2: Research Analyst
        paper_ids = [
            hit.get("paper_id") for hit in scout_res.data.get("existing_memory_hits", []) if hit.get("paper_id")
        ]
        if not paper_ids:
            paper_ids = ["pap_01a0327a0478_61bd16ce18a5"]  # Fallback to indexed paper

        analyst_res = self.research_analyst.run(paper_ids=paper_ids, topic=topic)
        stages["research_analyst"] = analyst_res.data

        # Stage 3: Reviewer
        review_res = self.reviewer.run(
            paper_id=paper_ids[0] if paper_ids else "topic_synthesis",
            analysis_text=analyst_res.data.get("synthesis_report", ""),
        )
        stages["reviewer"] = review_res.data

        summary = (
            f"Topic Discovery Pipeline for '{topic}' analyzed {len(paper_ids)} papers. "
            f"Review Verdict: {review_res.data.get('decision')}"
        )

        return PipelineExecutionResult(
            pipeline_name="topic_discovery",
            success=True,
            stages=stages,
            final_output={
                "topic": topic,
                "briefing": scout_res.data.get("briefing"),
                "comparative_synthesis": analyst_res.data.get("synthesis_report"),
                "review_verdict": review_res.data,
            },
            summary=summary,
        )
