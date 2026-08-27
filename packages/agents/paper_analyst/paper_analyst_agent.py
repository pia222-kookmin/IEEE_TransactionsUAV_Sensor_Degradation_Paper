"""Paper Analyst Agent for In-Depth Reading and Structural Decomposition (Phase 4.2).

Extracts scientific structure, decomposes methods/experiments, and synthesizes pros/cons.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from packages.agents.base import AgentExecutionResult, BaseResearchAgent
from packages.intelligence.engine import PaperIntelligenceEngine
from packages.intelligence.extractors.llm_provider import HybridLLMRouter
from packages.memory.memory_manager import ResearchMemoryManager


class PaperAnalystAgent(BaseResearchAgent):
    """Paper Analyst Agent specialized in comprehensive scientific reading and method decomposition."""

    def __init__(
        self,
        llm_router: Optional[HybridLLMRouter] = None,
        memory_manager: Optional[ResearchMemoryManager] = None,
        intelligence_engine: Optional[PaperIntelligenceEngine] = None,
    ):
        super().__init__(
            name="PaperAnalystAgent",
            role="paper_analysis_and_decomposition",
            llm_router=llm_router,
            memory_manager=memory_manager,
        )
        self.engine = intelligence_engine or PaperIntelligenceEngine(memory_manager=self.memory)

    def run(self, paper_id: str, pdf_path: Optional[str] = None, **kwargs) -> AgentExecutionResult:
        """Executes end-to-end scientific analysis of a target paper."""
        self.log_step("analyst_start", "initialize_analysis", {"paper_id": paper_id, "pdf_path": pdf_path})

        # 1. Execute Paper Intelligence Engine
        analysis_result = self.engine.analyze_paper(paper_id, pdf_path=pdf_path)
        self.log_step("extract_intelligence", "run_paper_intelligence_engine", {"title": analysis_result["title"]})

        structure = analysis_result["structure"]
        summaries = analysis_result["summaries"]
        evaluation = analysis_result["evaluation"]

        # 2. Detailed Method & Experiment Decomposition Dossier
        method_dossier = {
            "paper_id": paper_id,
            "title": analysis_result["title"],
            "problem": structure.problem,
            "motivation": structure.motivation,
            "proposed_method": structure.method,
            "architecture": structure.architecture,
            "datasets": structure.dataset,
            "baselines": structure.baseline,
            "metrics": structure.metric,
            "empirical_results": structure.result,
            "contributions": structure.contribution,
            "limitations": structure.limitation,
            "future_work": structure.future_work,
            "overall_score": evaluation.overall_score,
            "tl_dr": summaries.summary_10s,
            "executive_summary": summaries.summary_5m,
            "deep_analysis": summaries.summary_30m,
        }

        self.log_step("compile_dossier", "format_scientific_dossier", {"overall_score": evaluation.overall_score})

        return AgentExecutionResult(
            agent_name=self.name,
            role=self.role,
            success=True,
            data=method_dossier,
            trace=self.trace,
        )
