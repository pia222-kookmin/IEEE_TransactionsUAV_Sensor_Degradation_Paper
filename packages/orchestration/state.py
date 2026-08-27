"""ResearchState Data Model and Checkpoint Persistence (Phase 5).

Maintains the complete state of a research lifecycle across agents:
- papers: Candidate papers discovered by ScoutAgent
- selected_papers: Deeply analyzed papers by PaperAnalystAgent
- evidence: Claims anchored to paper sections by EvidenceAgent
- research_gaps: Gaps and unmet challenges identified by ResearchAnalystAgent
- research_questions: Formulated hypothesis and forward research questions
- learning_material: Reproduction blueprints and code tutorials
- experiment_plan: Benchmark execution and validation plan
- experiment_result: Metrics and validation results
- review: Quality gate critique and audit verdict by ReviewerAgent
"""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ResearchState(BaseModel):
    """Central state object passed and mutated across research agents."""

    project_id: str = Field(default_factory=lambda: f"proj_{uuid.uuid4().hex[:12]}")
    topic: str
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    status: str = "initialized"  # initialized, scouting, analyzing, grounding, synthesizing, reviewed, completed, failed

    # 1. Scout Agent Output
    papers: List[Dict[str, Any]] = Field(default_factory=list)

    # 2. Paper Analyst Agent Output
    selected_papers: List[Dict[str, Any]] = Field(default_factory=list)

    # 3. Evidence Agent Output
    evidence: List[Dict[str, Any]] = Field(default_factory=list)

    # 4. Research Analyst Agent Output
    research_gaps: List[str] = Field(default_factory=list)
    research_questions: List[str] = Field(default_factory=list)

    # 5. Learning Agent Output (Optional / Extended)
    learning_material: Optional[Dict[str, Any]] = None

    # 6. Experiment Tracking (Optional / Extended)
    experiment_plan: Optional[Dict[str, Any]] = None
    experiment_result: Optional[Dict[str, Any]] = None

    # 7. Reviewer Agent Output
    review: Optional[Dict[str, Any]] = None

    # Execution Trace and Metadata
    execution_trace: List[Dict[str, Any]] = Field(default_factory=list)

    def log_step(self, stage: str, agent_name: str, details: Dict[str, Any]) -> None:
        """Appends an audit entry to the execution trace."""
        self.updated_at = datetime.now(timezone.utc).isoformat()
        self.execution_trace.append({
            "stage": stage,
            "agent": agent_name,
            "timestamp": self.updated_at,
            "details": details,
        })

    def save_checkpoint(self, base_dir: str = "data/states") -> str:
        """Persists the current state to a JSON checkpoint file."""
        os.makedirs(base_dir, exist_ok=True)
        self.updated_at = datetime.now(timezone.utc).isoformat()
        filepath = os.path.join(base_dir, f"{self.project_id}.json")
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(self.model_dump_json(indent=2))
        return filepath

    @classmethod
    def load_checkpoint(cls, filepath: str) -> ResearchState:
        """Loads a ResearchState instance from a JSON checkpoint file."""
        path = Path(filepath)
        if not path.exists():
            raise FileNotFoundError(f"State checkpoint not found at: {filepath}")
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return cls.model_validate(data)
