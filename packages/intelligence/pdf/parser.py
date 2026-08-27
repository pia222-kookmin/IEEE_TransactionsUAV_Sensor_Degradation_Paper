"""Scientific PDF Document Parser and Section Extraction Pipeline (Phase 2.1).

Implements: PDF -> Text Extraction -> Section Detection -> Table Extraction -> Figure Metadata -> Structured Document.
"""

from __future__ import annotations

import io
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

try:
    import pymupdf as fitz  # PyMuPDF
    has_pymupdf = True
except ImportError:
    try:
        import fitz
        has_pymupdf = True
    except ImportError:
        has_pymupdf = False

try:
    import pypdf
    has_pypdf = True
except ImportError:
    has_pypdf = False

from packages.intelligence.models.structured_document import (
    DocumentSection,
    ExtractedFigure,
    ExtractedTable,
    StructuredDocument,
)


class PDFParser:
    """Extracts text, detects scientific sections, tables, and figures from academic PDFs."""

    SECTION_PATTERNS = {
        "abstract": re.compile(r"^(?:abstract|summary)\b", re.IGNORECASE),
        "introduction": re.compile(r"^(?:\d+\.?\s*)?introduction\b", re.IGNORECASE),
        "related_work": re.compile(r"^(?:\d+\.?\s*)?(?:related\s+work|background|prior\s+work)\b", re.IGNORECASE),
        "method": re.compile(r"^(?:\d+\.?\s*)?(?:method|methodology|proposed\s+method|architecture|model|framework|approach)\b", re.IGNORECASE),
        "experiments": re.compile(r"^(?:\d+\.?\s*)?(?:experiments|experimental\s+setup|evaluation|empirical\s+evaluation)\b", re.IGNORECASE),
        "results": re.compile(r"^(?:\d+\.?\s*)?(?:results|findings|experimental\s+results|analysis)\b", re.IGNORECASE),
        "limitations": re.compile(r"^(?:\d+\.?\s*)?(?:limitations|limitations\s+and\s+broader\s+impact|assumptions)\b", re.IGNORECASE),
        "discussion": re.compile(r"^(?:\d+\.?\s*)?(?:discussion|broader\s+impact)\b", re.IGNORECASE),
        "conclusion": re.compile(r"^(?:\d+\.?\s*)?(?:conclusion|concluding\s+remarks|conclusions)\b", re.IGNORECASE),
        "future_work": re.compile(r"^(?:\d+\.?\s*)?(?:future\s+work|future\s+directions)\b", re.IGNORECASE),
        "references": re.compile(r"^(?:\d+\.?\s*)?(?:references|bibliography)\b", re.IGNORECASE),
    }

    TABLE_CAPTION_PATTERN = re.compile(r"(?:Table\s+(\d+)[:.]\s*([^\n]+))", re.IGNORECASE)
    FIGURE_CAPTION_PATTERN = re.compile(r"(?:(?:Figure|Fig\.)\s+(\d+)[:.]\s*([^\n]+))", re.IGNORECASE)

    @classmethod
    def parse_pdf(cls, pdf_source: Union[str, Path, bytes], doc_id: str = "doc_1") -> StructuredDocument:
        """Parses PDF bytes or file path into a StructuredDocument."""
        if isinstance(pdf_source, (str, Path)):
            path = Path(pdf_source)
            if not path.exists():
                raise FileNotFoundError(f"PDF file not found: {path}")
            pdf_bytes = path.read_bytes()
            title = path.stem
        else:
            pdf_bytes = pdf_source
            title = f"Document_{doc_id}"

        # 1. Extract text and page blocks
        if has_pymupdf:
            full_text, pages_text, tables, figures = cls._extract_with_pymupdf(pdf_bytes)
        elif has_pypdf:
            full_text, pages_text, tables, figures = cls._extract_with_pypdf(pdf_bytes)
        else:
            # Plain string fallback if raw text was passed
            text_str = pdf_bytes.decode("utf-8", errors="replace")
            full_text = text_str
            pages_text = [text_str]
            tables, figures = [], []

        # 2. Section Detection
        sections = cls.detect_sections(full_text, pages_text)

        # 3. Extract table and figure captions if not already populated
        if not tables or not figures:
            t_extra, f_extra = cls._detect_captions_from_text(full_text)
            if not tables:
                tables = t_extra
            if not figures:
                figures = f_extra

        return StructuredDocument(
            doc_id=doc_id,
            title=title,
            total_pages=len(pages_text),
            full_text=full_text,
            sections=sections,
            tables=tables,
            figures=figures,
            raw_metadata={"parser": "pymupdf" if has_pymupdf else "pypdf"},
        )

    @classmethod
    def _extract_with_pymupdf(cls, pdf_bytes: bytes) -> Tuple[str, List[str], List[ExtractedTable], List[ExtractedFigure]]:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        pages_text = []
        tables = []
        figures = []

        for page_idx, page in enumerate(doc):
            # Sort text blocks to handle 2-column layout correctly
            blocks = page.get_text("blocks")
            # blocks format: (x0, y0, x1, y1, text, block_no, block_type)
            # Sort primarily by y0 / x0
            blocks_sorted = sorted(blocks, key=lambda b: (b[1], b[0]))
            page_str = "\n\n".join(b[4].strip() for b in blocks_sorted if b[4].strip())
            pages_text.append(page_str)

            # Detect images/figures
            for img_idx, img in enumerate(page.get_images()):
                figures.append(
                    ExtractedFigure(
                        figure_id=f"fig_p{page_idx+1}_{img_idx+1}",
                        page_number=page_idx + 1,
                    )
                )

        full_text = "\n\n".join(pages_text)
        return full_text, pages_text, tables, figures

    @classmethod
    def _extract_with_pypdf(cls, pdf_bytes: bytes) -> Tuple[str, List[str], List[ExtractedTable], List[ExtractedFigure]]:
        reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
        pages_text = []
        for page in reader.pages:
            t = page.extract_text() or ""
            pages_text.append(t.strip())
        full_text = "\n\n".join(pages_text)
        return full_text, pages_text, [], []

    @classmethod
    def detect_sections(cls, full_text: str, pages_text: List[str]) -> Dict[str, DocumentSection]:
        """Splits full text into logical academic paper sections."""
        sections: Dict[str, DocumentSection] = {}
        lines = full_text.split("\n")

        current_section_name: Optional[str] = None
        current_heading: str = "Introduction"
        current_lines: List[str] = []
        current_start_char = 0

        char_offset = 0

        for line in lines:
            line_stripped = line.strip()
            # Check if this line matches any section heading
            matched_sec = None
            if len(line_stripped) < 80:  # Heading length heuristic
                for sec_name, pat in cls.SECTION_PATTERNS.items():
                    if pat.match(line_stripped):
                        matched_sec = sec_name
                        break

            if matched_sec:
                # Save previous section if exists
                if current_section_name and current_lines:
                    sec_content = "\n".join(current_lines).strip()
                    sections[current_section_name] = DocumentSection(
                        section_name=current_section_name,
                        heading_text=current_heading,
                        content=sec_content,
                        paragraphs=[p.strip() for p in sec_content.split("\n\n") if p.strip()],
                        start_char_idx=current_start_char,
                        end_char_idx=char_offset,
                    )
                current_section_name = matched_sec
                current_heading = line_stripped
                current_lines = []
                current_start_char = char_offset
            else:
                current_lines.append(line)

            char_offset += len(line) + 1

        # Save final section
        if current_section_name and current_lines:
            sec_content = "\n".join(current_lines).strip()
            sections[current_section_name] = DocumentSection(
                section_name=current_section_name,
                heading_text=current_heading,
                content=sec_content,
                paragraphs=[p.strip() for p in sec_content.split("\n\n") if p.strip()],
                start_char_idx=current_start_char,
                end_char_idx=char_offset,
            )

        # If no sections were identified, create a default 'body' section
        if not sections and full_text.strip():
            sections["body"] = DocumentSection(
                section_name="body",
                heading_text="Document Body",
                content=full_text,
                paragraphs=[p.strip() for p in full_text.split("\n\n") if p.strip()],
                start_char_idx=0,
                end_char_idx=len(full_text),
            )

        return sections

    @classmethod
    def _detect_captions_from_text(cls, text: str) -> Tuple[List[ExtractedTable], List[ExtractedFigure]]:
        tables = []
        figures = []

        for m in cls.TABLE_CAPTION_PATTERN.finditer(text):
            tables.append(
                ExtractedTable(
                    table_id=f"table_{m.group(1)}",
                    caption=f"Table {m.group(1)}: {m.group(2).strip()}",
                )
            )

        for m in cls.FIGURE_CAPTION_PATTERN.finditer(text):
            figures.append(
                ExtractedFigure(
                    figure_id=f"fig_{m.group(1)}",
                    caption=f"Figure {m.group(1)}: {m.group(2).strip()}",
                )
            )

        return tables, figures
