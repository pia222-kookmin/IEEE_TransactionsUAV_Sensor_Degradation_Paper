"""Evidence Agent for Claim-Evidence Grounding and Citation Lineage (Phase 4.3).

Extracts scientific claims, grounds them to exact primary evidence spans, and links Knowledge Graph relations.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from packages.agents.base import AgentExecutionResult, BaseResearchAgent
from packages.intelligence.extractors.llm_provider import HybridLLMRouter
from packages.memory.memory_manager import ResearchMemoryManager


class EvidenceAgent(BaseResearchAgent):
    """Evidence Agent specialized in verifiable grounding and academic relational linking."""

    def __init__(
        self,
        llm_router: Optional[HybridLLMRouter] = None,
        memory_manager: Optional[ResearchMemoryManager] = None,
    ):
        super().__init__(
            name="EvidenceAgent",
            role="claim_evidence_grounding",
            llm_router=llm_router,
            memory_manager=memory_manager,
        )

    def run(self, paper_id: str, claims: Optional[List[str]] = None, **kwargs) -> AgentExecutionResult:
        """Grounds claims to registered evidence spans and builds citation links."""
        self.log_step("evidence_start", "initialize_grounding", {"paper_id": paper_id, "claims": claims})

        # 1. Fetch registered evidence spans from Evidence Store
        evidence_records = self.memory.evidence.get_evidence_for_paper(paper_id)
        self.log_step("fetch_evidence_spans", "query_evidence_store", {"spans_found": len(evidence_records)})

        # 2. If claims provided, verify each claim
        verification_reports = []
        if claims:
            for claim_text in claims:
                report = self.memory.verify_claim(claim_text, paper_id)
                verification_reports.append(report.model_dump(mode="json"))

        # 3. Retrieve Knowledge Graph neighbors (citations, datasets, method lineage)
        kg_neighbors = self.memory.graph.get_neighbors(paper_id)
        self.log_step("query_knowledge_graph", "get_neighbors", {"neighbor_count": len(kg_neighbors)})

        return AgentExecutionResult(
            agent_name=self.name,
            role=self.role,
            success=True,
            data={
                "paper_id": paper_id,
                "evidence_spans": [e.model_dump(mode="json") for e in evidence_records],
                "claim_verifications": verification_reports,
                "knowledge_graph_links": kg_neighbors,
            },
            trace=self.trace,
        )
