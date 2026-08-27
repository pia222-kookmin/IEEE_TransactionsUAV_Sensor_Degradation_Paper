"""Data models for Agent Tools and MCP Protocol (Phase 9)."""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional
from pydantic import BaseModel, Field


class ToolParameterProperty(BaseModel):
    """Schema for individual parameter."""
    type: str
    description: str
    enum: Optional[List[str]] = None


class ToolParameterSchema(BaseModel):
    """OpenAI/MCP Function Calling parameters schema."""
    type: str = "object"
    properties: Dict[str, ToolParameterProperty]
    required: List[str] = Field(default_factory=list)


class ToolDefinition(BaseModel):
    """Declarative definition of an agent tool."""
    name: str
    description: str
    parameters: ToolParameterSchema
    category: str = "general"  # 'paper', 'github', 'memory', 'execution', 'system'


class ToolCallRequest(BaseModel):
    """Agent tool execution invocation request."""
    tool_name: str
    arguments: Dict[str, Any] = Field(default_factory=dict)
    caller_agent: Optional[str] = None


class ToolCallResponse(BaseModel):
    """Structured tool execution outcome."""
    tool_name: str
    success: bool
    data: Any
    execution_time_sec: float
    error_message: Optional[str] = None
