"""Base Research Agent Infrastructure (Phase 4).

Provides common interface, memory access, Hybrid LLM routing, tool execution,
and execution trace tracking for all specialized research agents.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from packages.intelligence.extractors.llm_provider import HybridLLMRouter
from packages.memory.memory_manager import ResearchMemoryManager

logger = logging.getLogger(__name__)


class AgentExecutionStep(BaseModel):
    step_name: str
    action: str
    input_data: Dict[str, Any] = Field(default_factory=dict)
    output_data: Dict[str, Any] = Field(default_factory=dict)
    status: str = "success"  # success, warning, error
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class AgentExecutionResult(BaseModel):
    agent_name: str
    role: str
    success: bool
    data: Dict[str, Any] = Field(default_factory=dict)
    trace: List[AgentExecutionStep] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class BaseResearchAgent(ABC):
    """Abstract Base Class for all autonomous research agents in the harness."""

    def __init__(
        self,
        name: str,
        role: str,
        llm_router: Optional[HybridLLMRouter] = None,
        memory_manager: Optional[ResearchMemoryManager] = None,
    ):
        self.name = name
        self.role = role
        self.router = llm_router or HybridLLMRouter()
        self.memory = memory_manager or ResearchMemoryManager()
        self.trace: List[AgentExecutionStep] = []
        from packages.tools.registry import default_tool_registry
        self.tools = default_tool_registry

    def call_tool(self, tool_name: str, **arguments: Any) -> Any:
        """Executes a tool from the agent tool registry and logs the execution trace."""
        from packages.tools.models import ToolCallRequest
        req = ToolCallRequest(
            tool_name=tool_name,
            arguments=arguments,
            caller_agent=self.name,
        )
        resp = self.tools.execute(req)
        self.log_step(
            step_name=f"tool_call_{tool_name}",
            action="execute_tool",
            input_data=arguments,
            output_data={"success": resp.success, "result": resp.data, "error": resp.error_message},
            status="success" if resp.success else "error",
        )
        if not resp.success:
            raise RuntimeError(f"Tool '{tool_name}' failed: {resp.error_message}")
        return resp.data

    def log_step(
        self,
        step_name: str,
        action: str,
        input_data: Optional[Dict[str, Any]] = None,
        output_data: Optional[Dict[str, Any]] = None,
        status: str = "success",
    ) -> None:
        step = AgentExecutionStep(
            step_name=step_name,
            action=action,
            input_data=input_data or {},
            output_data=output_data or {},
            status=status,
        )
        self.trace.append(step)
        logger.info(f"[{self.name}] Step '{step_name}' ({action}) -> {status}")

    @abstractmethod
    def run(self, input_context: Dict[str, Any]) -> AgentExecutionResult:
        """Executes the agent's core research mission."""
        pass
