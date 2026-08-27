"""Verifiable Evidence Store for Grounding and Claim Verification (Phase 3.4).

Hierarchy: Claim -> Evidence -> Paper -> Page / Section / Table / Figure
Verifies: "이 주장의 근거가 무엇인가?"
"""

from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from packages.memory.vector.embeddings import EmbeddingGenerator


class EvidenceRecord(BaseModel):
    evidence_id: str
    claim_id: str
    paper_id: str
    quote_text: str
    section_name: str
    page_number: Optional[int] = 1
    table_id: Optional[str] = None
    figure_id: Optional[str] = None
    context_snippet: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class VerificationReport(BaseModel):
    claim_text: str
    paper_id: str
    status: str  # VERIFIED, PARTIALLY_SUPPORTED, UNSUPPORTED
    entailment_score: float  # 0.0 ~ 1.0
    matched_section: Optional[str] = None
    evidence_quote: Optional[str] = None
    rationale: str


from pathlib import Path


class EvidenceStore:
    """Stores granular evidence spans and verifies claims against primary paper sources."""

    def __init__(
        self,
        embedder: Optional[EmbeddingGenerator] = None,
        persistence_path: Optional[str] = "data/evidence_store.json",
    ):
        self.embedder = embedder or EmbeddingGenerator()
        self.persistence_path = Path(persistence_path) if persistence_path else None
        # In-memory index: {paper_id: list of EvidenceRecords}
        self._evidence_by_paper: Dict[str, List[EvidenceRecord]] = {}
        self._load_from_disk()

    def _load_from_disk(self) -> None:
        if self.persistence_path and self.persistence_path.exists():
            try:
                data = json.loads(self.persistence_path.read_text(encoding="utf-8"))
                for pid, items in data.items():
                    self._evidence_by_paper[pid] = [EvidenceRecord(**it) for it in items]
            except Exception:
                pass

    def _save_to_disk(self) -> None:
        if not self.persistence_path:
            return
        try:
            self.persistence_path.parent.mkdir(parents=True, exist_ok=True)
            data = {
                pid: [it.model_dump(mode="json") for it in items]
                for pid, items in self._evidence_by_paper.items()
            }
            self.persistence_path.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")
        except Exception:
            pass

    def register_evidence(
        self,
        paper_id: str,
        quote_text: str,
        section_name: str,
        claim_id: Optional[str] = None,
        page_number: Optional[int] = 1,
        table_id: Optional[str] = None,
        figure_id: Optional[str] = None,
        context_snippet: Optional[str] = None,
    ) -> str:
        """Registers a verified evidence span linked to a scientific paper."""
        ev_id = f"ev_{uuid.uuid4().hex[:12]}"
        c_id = claim_id or f"claim_{uuid.uuid4().hex[:8]}"

        record = EvidenceRecord(
            evidence_id=ev_id,
            claim_id=c_id,
            paper_id=paper_id,
            quote_text=quote_text.strip(),
            section_name=section_name,
            page_number=page_number,
            table_id=table_id,
            figure_id=figure_id,
            context_snippet=context_snippet,
        )

        if paper_id not in self._evidence_by_paper:
            self._evidence_by_paper[paper_id] = []
        self._evidence_by_paper[paper_id].append(record)
        self._save_to_disk()

        return ev_id

    def get_evidence_for_paper(self, paper_id: str) -> List[EvidenceRecord]:
        if paper_id in self._evidence_by_paper:
            return self._evidence_by_paper[paper_id]
        # Substring / prefix fallback
        for pid, records in self._evidence_by_paper.items():
            if paper_id in pid:
                return records
        return []

    def verify_claim(self, claim_text: str, paper_id: str) -> VerificationReport:
        """Verifies a hypothesis or claim against registered evidence spans for a paper."""
        evidence_list = self.get_evidence_for_paper(paper_id)
        if not evidence_list:
            return VerificationReport(
                claim_text=claim_text,
                paper_id=paper_id,
                status="UNSUPPORTED",
                entailment_score=0.0,
                rationale=f"No grounded evidence spans registered for paper '{paper_id}'.",
            )

        claim_vec = self.embedder.embed_text(claim_text)
        claim_tokens = set(re.findall(r"\w+", claim_text.lower()))

        best_score = 0.0
        best_ev: Optional[EvidenceRecord] = None

        for ev in evidence_list:
            ev_vec = self.embedder.embed_text(ev.quote_text)
            semantic_sim = self.embedder.cosine_similarity(claim_vec, ev_vec)

            # Lexical overlap (Jaccard)
            ev_tokens = set(re.findall(r"\w+", ev.quote_text.lower()))
            lexical_sim = len(claim_tokens & ev_tokens) / max(len(claim_tokens | ev_tokens), 1)

            # Composite alignment score: 70% semantic + 30% lexical
            alignment = 0.70 * semantic_sim + 0.30 * lexical_sim
            if alignment > best_score:
                best_score = alignment
                best_ev = ev

        if best_score >= 0.60 and best_ev:
            status = "VERIFIED"
            rationale = (
                f"Directly verified by section '{best_ev.section_name}' "
                f"(Page {best_ev.page_number}) with high alignment score {best_score:.2f}."
            )
        elif best_score >= 0.40 and best_ev:
            status = "PARTIALLY_SUPPORTED"
            rationale = (
                f"Partially supported in section '{best_ev.section_name}' "
                f"with moderate alignment score {best_score:.2f}."
            )
        else:
            status = "UNSUPPORTED"
            rationale = f"Insufficient textual evidence found in paper (best match score {best_score:.2f})."

        return VerificationReport(
            claim_text=claim_text,
            paper_id=paper_id,
            status=status,
            entailment_score=round(best_score, 3),
            matched_section=best_ev.section_name if best_ev else None,
            evidence_quote=best_ev.quote_text if best_ev else None,
            rationale=rationale,
        )

    def get_stats(self) -> Dict[str, Any]:
        total_spans = sum(len(spans) for spans in self._evidence_by_paper.values())
        return {
            "total_papers_indexed": len(self._evidence_by_paper),
            "total_evidence_spans": total_spans,
        }
