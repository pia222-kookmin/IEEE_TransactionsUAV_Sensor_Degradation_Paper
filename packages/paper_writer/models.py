"""Data Models for IEEE Paper Generation Engine (Phase 14)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class PaperSection(BaseModel):
    section_number: str
    section_title: str
    content_markdown: str


class PaperDraft(BaseModel):
    paper_id: str
    title_en: str
    title_ko: str
    target_journal: str = "IEEE Transactions on Aerospace and Electronic Systems (T-AES)"
    authors: List[str] = Field(default_factory=lambda: ["Autonomous AI Research Harness Group", "Principal Investigator"])
    abstract_en: str
    keywords_en: List[str] = Field(default_factory=list)
    sections: List[PaperSection] = Field(default_factory=list)
    bibtex_references: str
    generated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
