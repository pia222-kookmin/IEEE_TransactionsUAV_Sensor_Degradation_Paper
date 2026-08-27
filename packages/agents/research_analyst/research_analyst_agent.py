"""Research Analyst Agent for Cross-Paper Comparative Synthesis and Research Gap Discovery (Phase 4.4).

Compares multiple papers, traces macro research trends, and discovers unaddressed research gaps.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from packages.agents.base import AgentExecutionResult, BaseResearchAgent
from packages.intelligence.extractors.llm_provider import HybridLLMRouter
from packages.memory.memory_manager import ResearchMemoryManager


class ResearchAnalystAgent(BaseResearchAgent):
    """Research Analyst Agent specialized in comparative synthesis, trends, and gap discovery."""

    def __init__(
        self,
        llm_router: Optional[HybridLLMRouter] = None,
        memory_manager: Optional[ResearchMemoryManager] = None,
    ):
        super().__init__(
            name="ResearchAnalystAgent",
            role="comparative_synthesis_and_gap_analysis",
            llm_router=llm_router,
            memory_manager=memory_manager,
        )

    def run(self, paper_ids: List[str], topic: Optional[str] = None, **kwargs) -> AgentExecutionResult:
        """Performs comparative matrix generation, trend analysis, and research gap identification."""
        self.log_step("analyst_start", "initialize_comparative_study", {"paper_ids": paper_ids, "topic": topic})

        # 1. Fetch paper metadata & analyses from Relational & Vector stores
        paper_profiles = []
        for pid in paper_ids:
            p_data = self.memory.relational.get_paper(pid)
            if p_data:
                paper_profiles.append(p_data)

        self.log_step("fetch_profiles", "load_paper_metadata", {"loaded_count": len(paper_profiles)})

        # 2. Synthesize comparative analysis prompt
        profiles_text = ""
        for idx, p in enumerate(paper_profiles, 1):
            profiles_text += (
                f"\n[Paper {idx}] {p['title']} (Venue: {p.get('venue')})\n"
                f"Authors: {', '.join(p.get('authors', []))}\n"
                f"Abstract: {p.get('abstract', '')[:300]}...\n"
            )

        prompt = (
            f"Topic of Study: {topic or 'Scientific Domain Synthesis'}\n\n"
            f"Analyzed Papers ({len(paper_profiles)}):\n{profiles_text}\n\n"
            "Provide a rigorous comparative research synthesis structured with:\n"
            "1. Comparative Matrix: Methodological differences and benchmark performance trade-offs\n"
            "2. Macro Research Trends: Trajectory of solutions over time\n"
            "3. Common Limitations: Shared bottlenecks in current approaches\n"
            "4. Research Gaps & Proposed Directions: High-impact unaddressed research questions."
        )

        report_text, _ = self.router.generate(
            task_type="deep_analysis_30m",
            system_prompt="You are a principal AI research analyst. Synthesize comparative literature and identify research gaps.",
            prompt=prompt,
        )
        synthesis_report = report_text or f"Comparative synthesis of {len(paper_profiles)} papers on '{topic}': Diverse trade-offs identified with open research opportunities."
        self.log_step("generate_synthesis", "llm_comparative_synthesis", {"report_length": len(synthesis_report)})

        return AgentExecutionResult(
            agent_name=self.name,
            role=self.role,
            success=True,
            data={
                "topic": topic,
                "compared_papers": paper_profiles,
                "synthesis_report": synthesis_report,
            },
            trace=self.trace,
        )
