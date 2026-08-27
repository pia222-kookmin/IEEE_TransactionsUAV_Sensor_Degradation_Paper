"""Structured Document and Section Models for Academic Papers (Phase 2).

Implements models representing extracted text, sections, tables, and figures.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ExtractedTable(BaseModel):
    """Structured table representation extracted from a scientific PDF."""
    table_id: str
    caption: Optional[str] = None
    page_number: int = 1
    headers: List[str] = Field(default_factory=list)
    rows: List[List[str]] = Field(default_factory=list)
    markdown_content: Optional[str] = None


class ExtractedFigure(BaseModel):
    """Figure or diagram metadata and caption extracted from a PDF."""
    figure_id: str
    caption: Optional[str] = None
    page_number: int = 1
    bounding_box: Optional[List[float]] = None
    image_path: Optional[str] = None


class DocumentSection(BaseModel):
    """Detected logical section of a scientific paper."""
    section_name: str = Field(description="e.g. abstract, introduction, method, experiments, results, limitations, conclusion")
    heading_text: str
    page_number: int = 1
    content: str
    paragraphs: List[str] = Field(default_factory=list)
    start_char_idx: int = 0
    end_char_idx: int = 0


class StructuredDocument(BaseModel):
    """Full structured document object parsed from PDF or text source."""
    doc_id: str
    title: str
    total_pages: int = 1
    full_text: str
    sections: Dict[str, DocumentSection] = Field(default_factory=dict, description="Keyed by canonical section_name")
    tables: List[ExtractedTable] = Field(default_factory=list)
    figures: List[ExtractedFigure] = Field(default_factory=list)
    raw_metadata: Dict[str, Any] = Field(default_factory=dict)
