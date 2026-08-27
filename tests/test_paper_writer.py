"""Unit Tests for IEEE Paper Generation Engine (Phase 14)."""

import os
from packages.paper_writer.generator import IEEEPaperGenerator


def test_ieee_paper_generator(tmp_path):
    """Verifies that IEEEPaperGenerator creates complete full-text manuscript and BibTeX."""
    generator = IEEEPaperGenerator(output_dir=str(tmp_path))
    draft = generator.generate_full_paper(target_journal="IEEE Transactions on Aerospace and Electronic Systems (T-AES)")

    assert len(draft.sections) == 6
    assert "Tangent-Space" in draft.abstract_en or "ESKF" in draft.abstract_en
    assert os.path.exists(tmp_path / "IEEE_Transactions_UAV_Sensor_Degradation_Paper.md")
    assert os.path.exists(tmp_path / "references.bib")

