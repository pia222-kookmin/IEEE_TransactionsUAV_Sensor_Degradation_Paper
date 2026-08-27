"""Research Gap Analysis and Idea Ranking Package (Phase 7).

Provides multi-paper comparison matrix building, 4-stage gap detection,
combinatorial research question generation, and 6-dimensional idea ranking.
"""

from packages.gap_analyzer.models import (
    ComparisonRow,
    CrossPaperMatrix,
    RankedResearchIdea,
    ResearchGapAnalysisReport,
    ResearchGapItem,
    ResearchQuestionItem,
)
from packages.gap_analyzer.analyzer import ResearchGapAgent

__all__ = [
    "ComparisonRow",
    "CrossPaperMatrix",
    "ResearchGapItem",
    "ResearchQuestionItem",
    "RankedResearchIdea",
    "ResearchGapAnalysisReport",
    "ResearchGapAgent",
]
