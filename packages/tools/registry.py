"""Central Tool Registry and Function Calling Dispatcher (Phase 9)."""

from __future__ import annotations

import inspect
import time
from typing import Any, Callable, Dict, List, Optional

from packages.core.logger import research_logger
from packages.tools.execution_tools import run_experiment, run_python
from packages.tools.github_tools import read_repository, search_github
from packages.tools.memory_tools import save_memory, search_memory
from packages.tools.models import (
    ToolCallRequest,
    ToolCallResponse,
    ToolDefinition,
    ToolParameterProperty,
    ToolParameterSchema,
)
from packages.tools.paper_tools import read_paper, search_paper


class ToolRegistry:
    """Manages agent tool definitions, JSON Schema generation, and safe execution dispatching."""

    def __init__(self):
        self._tools: Dict[str, Callable] = {}
        self._definitions: Dict[str, ToolDefinition] = {}
        self._register_default_tools()

    def register(
        self,
        name: str,
        func: Callable,
        description: str,
        parameters: ToolParameterSchema,
        category: str = "general",
    ) -> None:
        """Registers a Python function as an agent tool with OpenAPI/MCP schema."""
        self._tools[name] = func
        self._definitions[name] = ToolDefinition(
            name=name,
            description=description,
            parameters=parameters,
            category=category,
        )

    def _register_default_tools(self) -> None:
        """Registers the 8 standard research tools."""
        # 1. search_paper
        self.register(
            name="search_paper",
            func=search_paper,
            description="Search academic papers from arXiv, Semantic Scholar, and indexed corpus.",
            parameters=ToolParameterSchema(
                properties={
                    "query": ToolParameterProperty(type="string", description="Research search query terms"),
                    "limit": ToolParameterProperty(type="integer", description="Max number of papers to retrieve"),
                },
                required=["query"],
            ),
            category="paper",
        )

        # 2. read_paper
        self.register(
            name="read_paper",
            func=read_paper,
            description="Read structured full-text, 12-factors, and equations from a specific paper.",
            parameters=ToolParameterSchema(
                properties={
                    "paper_id": ToolParameterProperty(type="string", description="Canonical paper ID"),
                    "section": ToolParameterProperty(type="string", description="Optional specific section name"),
                },
                required=["paper_id"],
            ),
            category="paper",
        )

        # 3. search_github
        self.register(
            name="search_github",
            func=search_github,
            description="Search GitHub for open-source reference implementations, codebases, and benchmarks.",
            parameters=ToolParameterSchema(
                properties={
                    "query": ToolParameterProperty(type="string", description="Keywords for repository search"),
                    "language": ToolParameterProperty(type="string", description="Programming language filter"),
                    "limit": ToolParameterProperty(type="integer", description="Max repos to retrieve"),
                },
                required=["query"],
            ),
            category="github",
        )

        # 4. read_repository
        self.register(
            name="read_repository",
            func=read_repository,
            description="Read source code files, model architectures, or configs from a repository.",
            parameters=ToolParameterSchema(
                properties={
                    "repo_url_or_path": ToolParameterProperty(type="string", description="GitHub URL or local repo path"),
                    "file_path": ToolParameterProperty(type="string", description="Relative file path inside repository"),
                },
                required=["repo_url_or_path"],
            ),
            category="github",
        )

        # 5. search_memory
        self.register(
            name="search_memory",
            func=search_memory,
            description="Query long-term Qdrant vector memory, SQLite metadata, and knowledge graph.",
            parameters=ToolParameterSchema(
                properties={
                    "query": ToolParameterProperty(type="string", description="Natural language semantic search query"),
                    "top_k": ToolParameterProperty(type="integer", description="Number of context items to return"),
                },
                required=["query"],
            ),
            category="memory",
        )

        # 6. save_memory
        self.register(
            name="save_memory",
            func=save_memory,
            description="Save a new claim, paper finding, or evidence record into long-term memory.",
            parameters=ToolParameterSchema(
                properties={
                    "paper_id": ToolParameterProperty(type="string", description="Target paper ID"),
                    "content": ToolParameterProperty(type="string", description="Claim, finding, or text chunk to index"),
                },
                required=["paper_id", "content"],
            ),
            category="memory",
        )

        # 7. run_python
        self.register(
            name="run_python",
            func=run_python,
            description="Execute Python code in isolated environment and capture output/return code.",
            parameters=ToolParameterSchema(
                properties={
                    "code": ToolParameterProperty(type="string", description="Complete executable Python code snippet"),
                    "timeout_sec": ToolParameterProperty(type="integer", description="Timeout in seconds"),
                },
                required=["code"],
            ),
            category="execution",
        )

        # 8. run_experiment
        self.register(
            name="run_experiment",
            func=run_experiment,
            description="Run reproducible experiment or benchmark training and return metrics.",
            parameters=ToolParameterSchema(
                properties={
                    "config_path": ToolParameterProperty(type="string", description="Path to config yaml/json"),
                    "code_path": ToolParameterProperty(type="string", description="Path to model training script"),
                },
                required=["config_path", "code_path"],
            ),
            category="execution",
        )

    def list_tools(self) -> List[ToolDefinition]:
        """Returns list of all registered tool definitions."""
        return list(self._definitions.values())

    def get_openai_tools_schema(self) -> List[Dict[str, Any]]:
        """Exports tool definitions in OpenAI Function Calling standard JSON format."""
        schemas = []
        for defn in self._definitions.values():
            schemas.append({
                "type": "function",
                "function": {
                    "name": defn.name,
                    "description": defn.description,
                    "parameters": defn.parameters.model_dump(mode="json"),
                },
            })
        return schemas

    def execute(self, request: ToolCallRequest) -> ToolCallResponse:
        """Executes a tool with timing, error capture, and audit logging."""
        func = self._tools.get(request.tool_name)
        if not func:
            return ToolCallResponse(
                tool_name=request.tool_name,
                success=False,
                data=None,
                execution_time_sec=0.0,
                error_message=f"Tool '{request.tool_name}' not found in registry.",
            )

        start_time = time.time()
        try:
            res = func(**request.arguments)
            elapsed = time.time() - start_time
            
            research_logger.log_pipeline_step(
                phase="AGENT_TOOL",
                action=f"execute_{request.tool_name}",
                details=f"Caller: {request.caller_agent or 'Agent'} | Duration: {elapsed:.2f}s | Success: True",
            )
            return ToolCallResponse(
                tool_name=request.tool_name,
                success=True,
                data=res,
                execution_time_sec=round(elapsed, 2),
            )
        except Exception as e:
            elapsed = time.time() - start_time
            research_logger.log_pipeline_step(
                phase="AGENT_TOOL",
                action=f"execute_{request.tool_name}",
                details=f"Failed with error: {str(e)}",
                status="ERROR",
            )
            return ToolCallResponse(
                tool_name=request.tool_name,
                success=False,
                data=None,
                execution_time_sec=round(elapsed, 2),
                error_message=str(e),
            )


# Default global tool registry instance
default_tool_registry = ToolRegistry()
