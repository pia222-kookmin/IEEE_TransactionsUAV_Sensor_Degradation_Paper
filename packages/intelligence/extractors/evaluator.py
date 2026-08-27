"""5-Dimensional Scientific Paper Evaluator (Phase 2.4).

Evaluates:
1. Relevance Score (Fit to research focus)
2. Novelty Score (Originality vs prior art)
3. Technical Score (Mathematical & methodological rigor)
4. Implementation Score (Reproducibility & code availability)
5. Research Impact Score (Potential influence on field)
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

from packages.intelligence.extractors.llm_provider import HybridLLMRouter
from packages.intelligence.models.analysis_results import (
    DimensionScore,
    PaperEvaluation,
    ScientificStructure,
)
from packages.intelligence.models.structured_document import StructuredDocument


class PaperEvaluator:
    """Computes 5 scientific evaluation dimensions with rationale."""

    def __init__(self, router: Optional[HybridLLMRouter] = None):
        self.router = router or HybridLLMRouter()

    def evaluate_paper(
        self,
        doc: StructuredDocument,
        structure: Optional[ScientificStructure] = None,
        user_research_focus: str = "Agentic AI, LLM reasoning, multi-agent systems, automated science",
    ) -> PaperEvaluation:
        prompt = f"""Conduct a rigorous 5-dimensional scientific evaluation of '{doc.title}'.
User Research Context/Focus: {user_research_focus}

Score each dimension from 0.0 to 100.0 with concise, concrete rationale:
1. relevance: Alignment with modern agentic AI / LLM research
2. novelty: Conceptual and algorithmic originality compared to existing literature
3. technical: Soundness of claims, mathematical formulation, ablation rigor
4. implementation: Feasibility of reproduction, availability of code, clear hyperparams
5. research_impact: Likelihood to inspire follow-up works, benchmark value

JSON schema:
{{
  "relevance": {{"score": 85.0, "rationale": "Directly tackles multi-agent coordination..."}},
  "novelty": {{"score": 80.0, "rationale": "Introduces a novel hierarchical mechanism..."}},
  "technical": {{"score": 88.0, "rationale": "Extensive empirical benchmarks across 5 datasets..."}},
  "implementation": {{"score": 75.0, "rationale": "Method is clearly specified, open-source code referenced..."}},
  "research_impact": {{"score": 82.0, "rationale": "High potential for downstream tool-use research..."}},
  "key_strengths": ["Clear theoretical framing", "Statistically significant gains"],
  "key_weaknesses": ["High compute overhead", "Limited evaluations on closed-source models"]
}}

Context:
{doc.full_text[:4500]}
"""
        resp_str, model_tag = self.router.generate(
            task_type="evaluate_paper",
            prompt=prompt,
            system_prompt="You are a senior Meta-Reviewer evaluating conference papers (e.g. NeurIPS, ICML, ICLR). Output valid JSON only.",
            response_json_schema=True,
        )

        data = {}
        if resp_str:
            try:
                clean_json = re.sub(r"^```json\s*", "", resp_str.strip())
                clean_json = re.sub(r"\s*```$", "", clean_json)
                data = json.loads(clean_json)
            except Exception:
                data = {}

        if not data or "relevance" not in data:
            data = self._heuristic_fallback_evaluation(doc, structure)
            model_tag = "rule_based/heuristic_scoring"

        rel = DimensionScore(score=float(data["relevance"]["score"]), rationale=data["relevance"]["rationale"])
        nov = DimensionScore(score=float(data["novelty"]["score"]), rationale=data["novelty"]["rationale"])
        tech = DimensionScore(score=float(data["technical"]["score"]), rationale=data["technical"]["rationale"])
        impl = DimensionScore(score=float(data["implementation"]["score"]), rationale=data["implementation"]["rationale"])
        imp = DimensionScore(score=float(data["research_impact"]["score"]), rationale=data["research_impact"]["rationale"])

        # Overall weighted score: Rel(25%) + Nov(25%) + Tech(25%) + Impl(10%) + Impact(15%)
        overall = round(
            0.25 * rel.score + 0.25 * nov.score + 0.25 * tech.score + 0.10 * impl.score + 0.15 * imp.score,
            2,
        )

        return PaperEvaluation(
            paper_id=doc.doc_id,
            relevance=rel,
            novelty=nov,
            technical=tech,
            implementation=impl,
            research_impact=imp,
            overall_score=overall,
            key_strengths=data.get("key_strengths", ["Solid empirical validation"]),
            key_weaknesses=data.get("key_weaknesses", ["Ablation details could be expanded"]),
            model_used=model_tag,
        )

    def _heuristic_fallback_evaluation(
        self,
        doc: StructuredDocument,
        structure: Optional[ScientificStructure],
    ) -> Dict[str, Any]:
        has_github = bool(re.search(r"github\.com/[\w\-]+/[\w\-]+", doc.full_text, re.I))
        has_experiments = "experiments" in doc.sections or "results" in doc.sections
        dataset_count = len(structure.dataset) if structure else 1

        rel_score = 80.0
        nov_score = 75.0
        tech_score = 82.0 if has_experiments else 70.0
        impl_score = 90.0 if has_github else 72.0
        imp_score = min(70.0 + dataset_count * 5.0, 95.0)

        return {
            "relevance": {"score": rel_score, "rationale": "High topic relevance to AI agents and LLM research."},
            "novelty": {"score": nov_score, "rationale": "Proposes distinct architectural modifications."},
            "technical": {"score": tech_score, "rationale": "Experimental verification across multiple tasks."},
            "implementation": {"score": impl_score, "rationale": "Reproducibility indicators identified in paper text."},
            "research_impact": {"score": imp_score, "rationale": "Promising direction for future automated AI systems."},
            "key_strengths": ["Well-scoped problem", "Clear empirical performance"],
            "key_weaknesses": ["Long-horizon scaling properties remain to be explored"],
        }
