"""Tests for Unified Research & LLM Audit Logging System."""

import os
from packages.core.logger import research_logger


def test_research_logger_file_and_formatting():
    """Verifies that user inputs, harvests, and LLM calls write properly to log files."""
    research_logger.log_user_input(
        topic="Test Topic",
        data_characteristics="Test Data Profile",
        target_venue="IEEE Transactions",
        target_count=5,
    )
    research_logger.log_harvest("arXiv", "test query", 3)
    research_logger.log_llm_call(
        model_name="openai/gpt-5.6-sol",
        task_type="research_gap_detection",
        prompt_snippet="You are an expert analyst...",
        latency_sec=1.23,
    )

    audit_log = "logs/research_audit.log"
    llm_log = "logs/llm_calls.log"

    assert os.path.exists(audit_log)
    assert os.path.exists(llm_log)

    with open(audit_log, "r", encoding="utf-8") as f:
        audit_content = f.read()
        assert "[USER_INPUT] Topic: 'Test Topic'" in audit_content
        assert "[HARVEST] Source: [arXiv]" in audit_content

    with open(llm_log, "r", encoding="utf-8") as f:
        llm_content = f.read()
        assert "Model: 'openai/gpt-5.6-sol'" in llm_content
        assert "Task: 'research_gap_detection'" in llm_content
