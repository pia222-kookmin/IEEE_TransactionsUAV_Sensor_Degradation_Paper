"""Tests for Stateful Agent Orchestration and ResearchState (Phase 5)."""

import os
import shutil
import pytest
from packages.orchestration.state import ResearchState
from packages.orchestration.orchestrator import StatefulResearchOrchestrator


def test_research_state_initialization_and_serialization(tmp_path):
    """Verifies ResearchState creation, mutation, checkpointing, and reloading."""
    state = ResearchState(topic="agentic workflows")
    assert state.topic == "agentic workflows"
    assert state.status == "initialized"
    assert state.project_id.startswith("proj_")

    # Mutate state fields
    state.papers = [{"title": "Paper 1", "paper_id": "pap_001"}]
    state.selected_papers = [{"title": "Paper 1", "overall_score": 92.5}]
    state.research_gaps = ["Gap 1: Scalability in multi-agent routing"]
    state.research_questions = ["Q1: How to minimize routing latency?"]
    state.log_step("test_stage", "TestAgent", {"key": "val"})

    assert len(state.execution_trace) == 1
    assert state.execution_trace[0]["stage"] == "test_stage"

    # Test Checkpoint Save & Load
    test_dir = str(tmp_path / "states")
    filepath = state.save_checkpoint(base_dir=test_dir)
    assert os.path.exists(filepath)

    loaded = ResearchState.load_checkpoint(filepath)
    assert loaded.project_id == state.project_id
    assert loaded.topic == state.topic
    assert len(loaded.papers) == 1
    assert loaded.papers[0]["paper_id"] == "pap_001"
    assert len(loaded.research_gaps) == 1


def test_stateful_research_orchestrator_execution(tmp_path):
    """Verifies end-to-end multi-agent sequential pipeline with ResearchState mutations."""
    orchestrator = StatefulResearchOrchestrator()
    try:
        topic = "multi-agent reinforcement learning"
        state = orchestrator.run_research_workflow(
            topic=topic,
            max_scout_papers=2,
            include_learning_guide=True,
        )

        assert state.topic == topic
        assert state.status in ("completed", "reviewed")
        assert len(state.papers) >= 1
        assert len(state.selected_papers) >= 1
        assert len(state.evidence) >= 1
        assert len(state.research_gaps) >= 1
        assert len(state.research_questions) >= 1
        assert state.learning_material is not None
        assert state.review is not None
        assert state.review.get("decision") in ("APPROVED", "NEEDS_REVISION")
        assert len(state.execution_trace) >= 5

        # Checkpoint file exists in data/states
        expected_checkpoint = f"data/states/{state.project_id}.json"
        assert os.path.exists(expected_checkpoint)
    finally:
        orchestrator.close()
