"""Intelligence Package for AI Research Agent Harness (Phase 2)."""

from packages.intelligence.engine import PaperIntelligenceEngine
from packages.intelligence.extractors.evaluator import PaperEvaluator
from packages.intelligence.extractors.llm_provider import HybridLLMRouter, OllamaClient, OpenAIClient
from packages.intelligence.extractors.structure_extractor import StructureExtractor
from packages.intelligence.extractors.summarizer import MultiTierSummarizer
from packages.intelligence.models.analysis_results import (
    DimensionScore,
    EvidenceQuote,
    MultiTierSummary,
    PaperEvaluation,
    ScientificStructure,
)
from packages.intelligence.models.structured_document import (
    DocumentSection,
    ExtractedFigure,
    ExtractedTable,
    StructuredDocument,
)
from packages.intelligence.pdf.parser import PDFParser

__all__ = [
    "PaperIntelligenceEngine",
    "HybridLLMRouter",
    "OpenAIClient",
    "OllamaClient",
    "PDFParser",
    "StructureExtractor",
    "MultiTierSummarizer",
    "PaperEvaluator",
    "DimensionScore",
    "EvidenceQuote",
    "MultiTierSummary",
    "PaperEvaluation",
    "ScientificStructure",
    "DocumentSection",
    "ExtractedFigure",
    "ExtractedTable",
    "StructuredDocument",
]
