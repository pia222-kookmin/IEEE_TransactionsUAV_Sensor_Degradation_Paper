"""Scout Agent for Literature and Technology Discovery (Phase 4.1).

Discovers latest papers, technology trends, code repositories, and related prior art.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from packages.agents.base import AgentExecutionResult, BaseResearchAgent
from packages.ingestion.engine import IngestionOrchestrator
from packages.intelligence.extractors.llm_provider import HybridLLMRouter
from packages.memory.memory_manager import ResearchMemoryManager


class ScoutAgent(BaseResearchAgent):
    """Scout Agent specialized in literature exploration, tech scouting, and related work search."""

    def __init__(
        self,
        llm_router: Optional[HybridLLMRouter] = None,
        memory_manager: Optional[ResearchMemoryManager] = None,
        orchestrator: Optional[IngestionOrchestrator] = None,
    ):
        super().__init__(
            name="ScoutAgent",
            role="literature_and_tech_discovery",
            llm_router=llm_router,
            memory_manager=memory_manager,
        )
        self.orchestrator = orchestrator or IngestionOrchestrator()

    def run(self, query: str, max_results: int = 5, **kwargs) -> AgentExecutionResult:
        """Executes academic literature and technology scouting for a target topic."""
        self.log_step("scout_start", "initialize_search", {"query": query, "max_results": max_results})

        # 1. Search existing Research Memory
        rag_hits = self.memory.search_hybrid(query, top_k=max_results)
        self.log_step("search_memory", "query_hybrid_rag", {"hits_count": len(rag_hits.context_items)})

        # 2. Fetch new candidates via Ingestion Collectors
        new_records = []
        try:
            from packages.ingestion.collectors.arxiv import ArxivCollector
            collector = ArxivCollector()
            records = collector.fetch_incremental(query=query, limit=max_results)
            new_records = records
            self.log_step("fetch_external_sources", "query_arxiv_collector", {"fetched": len(records)})
        except Exception as e:
            self.log_step("fetch_external_sources", "error", {"error": str(e)}, status="warning")

        # 3. LLM Synthesis of Discovery Briefing
        prompt = (
            f"Topic/Query: '{query}'\n\n"
            f"Existing Memory Contexts ({len(rag_hits.context_items)} items):\n"
            + "\n".join([f"- {c.title}: {c.content[:150]}" for c in rag_hits.context_items[:3]])
            + f"\n\nNewly Discovered Papers ({len(new_records)} items):\n"
            + "\n".join([f"- {r.title} ({r.url})" for r in new_records[:3]])
            + "\n\nProvide a concise 3-point research discovery briefing on recent advances, prominent methodologies, and recommended papers to read next."
        )

        briefing_text, _ = self.router.generate(
            task_type="summary_10s",
            system_prompt="You are an expert AI Research Scout. Summarize key discoveries concisely.",
            prompt=prompt,
        )
        briefing = briefing_text or f"Discovery briefing: Identified {len(new_records)} new candidates and {len(rag_hits.context_items)} memory items for '{query}'."
        self.log_step("generate_briefing", "llm_summary", {"briefing_length": len(briefing)})

        return AgentExecutionResult(
            agent_name=self.name,
            role=self.role,
            success=True,
            data={
                "query": query,
                "briefing": briefing,
                "existing_memory_hits": [c.model_dump(mode="json") for c in rag_hits.context_items],
                "new_papers_discovered": [r.model_dump(mode="json") for r in new_records],
                "graph_discoveries": rag_hits.graph_entities_discovered,
            },
            trace=self.trace,
        )

    def harvest_by_context(
        self,
        topic_description: str,
        data_characteristics: str,
        domain_constraints: Optional[str] = None,
        target_venue: Optional[str] = "IEEE Transactions",
        max_papers: int = 10,
    ) -> AgentExecutionResult:
        """Executes multi-query exhaustive harvesting using natural language research and data profile."""
        from packages.ingestion.engine.context_harvester import ContextAwareLiteratureHarvester
        from packages.ingestion.models.research_context import ResearchContextInput

        self.log_step(
            "context_harvest_start",
            "initialize_context_harvester",
            {"topic": topic_description[:80], "data": data_characteristics[:80]},
        )

        context_input = ResearchContextInput(
            topic_description=topic_description,
            data_characteristics=data_characteristics,
            domain_constraints=domain_constraints,
            target_venue=target_venue,
            max_papers=max_papers,
        )

        harvester = ContextAwareLiteratureHarvester(
            llm_router=self.router,
            memory_manager=self.memory,
            ingestion_orchestrator=self.orchestrator,
        )
        result = harvester.harvest_all(context_input)
        rendered = harvester.render_markdown_summary(result)

        self.log_step(
            "context_harvest_completed",
            "ContextAwareLiteratureHarvester",
            {"harvested_count": len(result.final_curated_papers), "raw_total": result.total_raw_collected},
        )

        return AgentExecutionResult(
            agent_name=self.name,
            role=self.role,
            success=True,
            data={
                "harvest_id": result.harvest_id,
                "topic": topic_description,
                "data_characteristics": data_characteristics,
                "curated_papers": [p.model_dump(mode="json") for p in result.final_curated_papers],
                "summary_report": rendered,
            },
            trace=self.trace,
        )
