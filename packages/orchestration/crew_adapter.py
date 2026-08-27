"""CrewAI-Compatible Adapter & Agent Step Wrappers (Phase 5).

Provides bridges to CrewAI Agent/Task abstractions while preserving
first-class integration with HybridLLMRouter and ResearchMemoryManager.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional
from packages.agents.base import BaseResearchAgent
from packages.orchestration.state import ResearchState


class ResearchAgentStepWrapper:
    """Wraps an agent execution step to read from and mutate ResearchState."""

    def __init__(
        self,
        name: str,
        role: str,
        goal: str,
        backstory: str,
        agent_instance: BaseResearchAgent,
        step_func: Callable[[ResearchState, BaseResearchAgent], ResearchState],
    ):
        self.name = name
        self.role = role
        self.goal = goal
        self.backstory = backstory
        self.agent = agent_instance
        self.step_func = step_func

    def execute(self, state: ResearchState) -> ResearchState:
        """Executes the step function with the state and underlying agent."""
        return self.step_func(state, self.agent)
