"""3-Tier Multi-Level Paper Summarizer (Phase 2.3).

Generates:
1. 10-second TL;DR (Quick takeaway)
2. 5-minute Executive Summary (Key findings, contributions, and trade-offs)
3. 30-minute Deep Analysis (Mathematical/algorithmic breakdown, baseline table, critical analysis)
"""

from __future__ import annotations

import json
import re
from typing import Optional

from packages.intelligence.extractors.llm_provider import HybridLLMRouter
from packages.intelligence.models.analysis_results import MultiTierSummary, ScientificStructure
from packages.intelligence.models.structured_document import StructuredDocument


class MultiTierSummarizer:
    """Generates 10-second, 5-minute, and 30-minute multi-level summaries."""

    def __init__(self, router: Optional[HybridLLMRouter] = None):
        self.router = router or HybridLLMRouter()

    def generate_summary(
        self,
        doc: StructuredDocument,
        structure: Optional[ScientificStructure] = None,
    ) -> MultiTierSummary:
        """Generates all 3 summary tiers with appropriate LLM routing."""
        # 1. Generate 10s TL;DR (fast local route)
        summary_10s = self._generate_10s_summary(doc, structure)

        # 2. Generate 5m Executive Summary (balanced route)
        summary_5m = self._generate_5m_summary(doc, structure)

        # 3. Generate 30m Deep Analysis (deep reasoning route)
        summary_30m, model_tag = self._generate_30m_analysis(doc, structure)

        return MultiTierSummary(
            paper_id=doc.doc_id,
            summary_10s=summary_10s,
            summary_5m=summary_5m,
            summary_30m=summary_30m,
            model_used=model_tag,
        )

    def _generate_10s_summary(self, doc: StructuredDocument, structure: Optional[ScientificStructure]) -> str:
        prompt = f"""Generate an ultra-concise 10-second TL;DR summary (1-2 sentences) for the paper '{doc.title}'.
Focus on the single biggest novelty and main performance outcome.

Paper Abstract/Intro:
{doc.sections.get('abstract', {}).content if 'abstract' in doc.sections else doc.full_text[:1500]}
"""
        out, _ = self.router.generate(
            task_type="summary_10s",
            prompt=prompt,
            system_prompt="You are an expert researcher writing clear, punchy 1-sentence TL;DR summaries.",
        )
        if out:
            return out.strip()

        # Fallback
        if structure and structure.problem and structure.method:
            return f"This paper addresses {structure.problem[:120]} by proposing {structure.method[:120]}, achieving {structure.result[:120]}."
        return f"{doc.title}: A study proposing algorithmic enhancements with empirical validation."

    def _generate_5m_summary(self, doc: StructuredDocument, structure: Optional[ScientificStructure]) -> str:
        prompt = f"""Write a comprehensive 5-minute Executive Summary for '{doc.title}'.

Structure the summary into 4 clear sections:
1. Research Context & Problem Statement
2. Proposed Method & Technical Innovation
3. Key Experimental Results & Benchmarks
4. Limitations and Practical Implications

Context:
{doc.full_text[:3000]}
"""
        out, _ = self.router.generate(
            task_type="summary_5m",
            prompt=prompt,
            system_prompt="You are a principal research scientist summarizing academic papers for engineering leaders.",
        )
        if out:
            return out.strip()

        # Fallback
        p = structure.problem if structure else doc.title
        m = structure.method if structure else "Proposed methodology"
        r = structure.result if structure else "Empirical validation"
        l = ", ".join(structure.limitation) if structure and structure.limitation else "Standard resource limits"
        return f"""### 1. Research Context & Problem
{p}

### 2. Proposed Method
{m}

### 3. Key Experimental Results
{r}

### 4. Limitations
{l}"""

    def _generate_30m_analysis(self, doc: StructuredDocument, structure: Optional[ScientificStructure]) -> tuple[str, str]:
        prompt = f"""Produce an exhaustive, technical 30-minute Deep Analysis of '{doc.title}'.

Please provide an in-depth breakdown covering:
1. Formal Problem Formulation and Theoretical Assumptions
2. Algorithmic Architecture and Mathematical Mechanics
3. Experimental Setup, Baselines, and Benchmark Datasets
4. Comparative Performance Table & Metric Analysis
5. Ablation Studies and Sensitivity Analysis
6. Critical Assessment: Strengths, Subtle Failure Modes, and Reproducibility

Context:
{doc.full_text[:6000]}
"""
        out, tag = self.router.generate(
            task_type="deep_analysis_30m",
            prompt=prompt,
            system_prompt="You are a world-class peer reviewer conducting an exhaustive, rigorous peer analysis of an AI paper.",
        )
        if out:
            return out.strip(), tag

        # Fallback
        return f"""# Deep Scientific Analysis: {doc.title}

## 1. Problem Formulation & Theoretical Assumptions
{structure.problem if structure else doc.title}
Motivation: {structure.motivation if structure else 'N/A'}

## 2. Algorithmic Architecture
{structure.method if structure else 'Computational method'}
Architecture Details: {structure.architecture if structure else 'Pipeline'}

## 3. Experimental Setup & Benchmarks
Datasets: {', '.join(structure.dataset) if structure and structure.dataset else 'Public benchmarks'}
Baselines: {', '.join(structure.baseline) if structure and structure.baseline else 'Standard baselines'}
Metrics: {', '.join(structure.metric) if structure and structure.metric else 'Standard accuracy metrics'}

## 4. Performance & Empirical Analysis
{structure.result if structure else 'Results validated on benchmarks'}

## 5. Critical Assessment & Limitations
Limitations: {', '.join(structure.limitation) if structure and structure.limitation else 'Noted constraints'}
Future Work: {', '.join(structure.future_work) if structure and structure.future_work else 'Future research scaling'}
""", tag
