"""Unit tests for Scientific PDF Parser and Section Detection (Phase 2.1)."""

import io
from pathlib import Path
from packages.intelligence.pdf.parser import PDFParser


def test_pdf_section_detection():
    sample_text = """
Title: Advanced Multi-Agent Planning with Large Language Models

ABSTRACT
This paper investigates multi-agent collaborative planning in complex environments.
We propose AgentPlan, a hierarchical framework.

1. INTRODUCTION
Recent advancements in large language models have enabled autonomous reasoning.
However, coordination among heterogeneous agents remains challenging.

2. METHOD
Our proposed framework consists of two core modules: a Central Planner and Local Executors.
The central planner decomposes tasks into directed acyclic graphs.

3. EXPERIMENTS
We evaluate AgentPlan on benchmark datasets including GSM8K and HumanEval.
We compare against GPT-4 and baseline multi-agent systems.

4. RESULTS
AgentPlan achieves an Accuracy of 88.5% and F1 Score of 0.86, outperforming baselines.

Table 1: Performance comparison on benchmarks.
| Model | Accuracy |
| AgentPlan | 88.5% |

Figure 1: Architecture of the Central Planner.

5. LIMITATIONS
Our method requires multiple round-trip LLM calls, increasing token latency.

6. CONCLUSION
We demonstrated effective hierarchical multi-agent coordination. Future work will optimize latency.
"""
    sections = PDFParser.detect_sections(sample_text, [sample_text])

    assert "abstract" in sections
    assert "introduction" in sections
    assert "method" in sections
    assert "experiments" in sections
    assert "results" in sections
    assert "limitations" in sections
    assert "conclusion" in sections

    assert "AgentPlan" in sections["abstract"].content
    assert "Central Planner" in sections["method"].content


def test_table_and_figure_caption_detection():
    sample_text = """
Some text before.

Table 1: Main benchmark evaluation results on MMLU.
Figure 2: Pipeline overview of the proposed framework.
Fig. 3: Latency comparison across different batch sizes.
"""
    tables, figures = PDFParser._detect_captions_from_text(sample_text)
    assert len(tables) == 1
    assert tables[0].table_id == "table_1"
    assert "Main benchmark evaluation" in tables[0].caption

    assert len(figures) == 2
    assert figures[0].figure_id == "fig_2"
    assert figures[1].figure_id == "fig_3"
