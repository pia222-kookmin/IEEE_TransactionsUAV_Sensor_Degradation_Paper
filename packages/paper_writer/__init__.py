"""Academic Paper Generation Package (Phase 14)."""

from packages.paper_writer.generator import IEEEPaperGenerator
from packages.paper_writer.models import PaperDraft, PaperSection

__all__ = [
    "PaperSection",
    "PaperDraft",
    "IEEEPaperGenerator",
]
