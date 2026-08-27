"""Unified Research & LLM Audit Logging System.

Logs user input, academic search queries, literature harvesting stats,
and real-time LLM model invocations to both console and rotating log files.
"""

from __future__ import annotations

import logging
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional


class ResearchLogger:
    """Central structured logger for research pipeline and LLM invocations."""

    _instance: Optional[ResearchLogger] = None
    _logger: Optional[logging.Logger] = None

    def __new__(cls) -> ResearchLogger:
        if cls._instance is None:
            cls._instance = super(ResearchLogger, cls).__new__(cls)
            cls._instance._setup_logger()
        return cls._instance

    def _setup_logger(self) -> None:
        """Initializes console and file log handlers."""
        log_dir = Path("logs")
        log_dir.mkdir(parents=True, exist_ok=True)

        logger_name = "AIResearchHarness"
        self._logger = logging.getLogger(logger_name)
        self._logger.setLevel(logging.INFO)
        self._logger.propagate = False

        if not self._logger.handlers:
            # 1. Console Handler (Clean, Human-Readable)
            c_handler = logging.StreamHandler(sys.stdout)
            c_handler.setLevel(logging.INFO)
            c_formatter = logging.Formatter(
                "[%(asctime)s] %(message)s",
                datefmt="%H:%M:%S",
            )
            c_handler.setFormatter(c_formatter)
            self._logger.addHandler(c_handler)

            # 2. Main Audit Log File Handler
            main_log_file = log_dir / "research_audit.log"
            f_handler = logging.FileHandler(main_log_file, encoding="utf-8")
            f_handler.setLevel(logging.INFO)
            f_formatter = logging.Formatter(
                "[%(asctime)s] [%(levelname)s] %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
            f_handler.setFormatter(f_formatter)
            self._logger.addHandler(f_handler)

            # 3. Dedicated LLM Calls Log File
            llm_log_file = log_dir / "llm_calls.log"
            self._llm_file_handler = logging.FileHandler(llm_log_file, encoding="utf-8")
            self._llm_file_handler.setLevel(logging.INFO)
            self._llm_file_handler.setFormatter(f_formatter)

    def log_user_input(
        self,
        topic: str,
        data_characteristics: str,
        target_venue: Optional[str] = None,
        target_count: Optional[int] = None,
    ) -> None:
        """Logs user research goal and data profile input."""
        msg = (
            f"[USER_INPUT] Topic: '{topic}' | "
            f"Data Profile: '{data_characteristics}' | "
            f"Venue: '{target_venue or 'IEEE Transactions'}' | "
            f"Target Papers: {target_count or 'N/A'}"
        )
        if self._logger:
            self._logger.info(msg)

    def log_harvest(
        self,
        source: str,
        query: str,
        results_count: int,
        status: str = "SUCCESS",
    ) -> None:
        """Logs academic source search and harvest action."""
        msg = f"[HARVEST] Source: [{source}] | Query: '{query}' | Fetched: {results_count} records | Status: {status}"
        if self._logger:
            self._logger.info(msg)

    def log_llm_call(
        self,
        model_name: str,
        task_type: str,
        prompt_snippet: str,
        latency_sec: float,
        status: str = "SUCCESS",
        details: Optional[str] = None,
    ) -> None:
        """Logs detailed LLM model invocation with task, model name, and execution duration."""
        clean_snippet = prompt_snippet.replace("\n", " ")[:80]
        msg = (
            f"[LLM_CALL] Model: '{model_name}' | Task: '{task_type}' | "
            f"Latency: {latency_sec:.2f}s | Status: {status} | Snippet: \"{clean_snippet}...\""
        )
        if details:
            msg += f" | Details: {details}"

        if self._logger:
            self._logger.info(msg)

        # Also append to dedicated llm_calls.log
        record = logging.LogRecord(
            name="LLMAudit",
            level=logging.INFO,
            pathname=__file__,
            lineno=0,
            msg=msg,
            args=(),
            exc_info=None,
        )
        self._llm_file_handler.emit(record)

    def log_pipeline_step(
        self,
        phase: str,
        action: str,
        details: str,
        status: str = "INFO",
    ) -> None:
        """Logs research pipeline transition step."""
        msg = f"[{phase.upper()}] Action: {action} | Details: {details}"
        if self._logger:
            self._logger.info(msg)


# Global singleton logger instance
research_logger = ResearchLogger()
