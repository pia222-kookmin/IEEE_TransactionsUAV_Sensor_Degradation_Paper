"""Unit Tests for Multi-Agent Tooling & MCP Ecosystem (Phase 9)."""

import json
from packages.tools.models import ToolCallRequest
from packages.tools.registry import default_tool_registry


def test_tool_registry_initialization():
    """Verifies that all 8 standard tools are registered with schemas."""
    tools = default_tool_registry.list_tools()
    tool_names = [t.name for t in tools]
    
    expected = [
        "search_paper",
        "read_paper",
        "search_github",
        "read_repository",
        "search_memory",
        "save_memory",
        "run_python",
        "run_experiment",
    ]
    for exp in expected:
        assert exp in tool_names, f"Expected tool {exp} not registered"


def test_openai_tools_schema_export():
    """Verifies standard OpenAI Function Calling schema generation."""
    schemas = default_tool_registry.get_openai_tools_schema()
    assert len(schemas) == 8
    assert schemas[0]["type"] == "function"
    assert "name" in schemas[0]["function"]
    assert "parameters" in schemas[0]["function"]


def test_run_python_tool_execution():
    """Verifies safe execution of Python code via run_python tool."""
    req = ToolCallRequest(
        tool_name="run_python",
        arguments={"code": "a = 10 + 20\nprint(f'RESULT: {a}')"},
        caller_agent="TestAgent",
    )
    resp = default_tool_registry.execute(req)
    assert resp.success is True
    assert resp.data["exit_code"] == 0
    assert "RESULT: 30" in resp.data["stdout"]


def test_search_and_read_paper_tools():
    """Verifies search_paper and read_paper tool execution."""
    # 1. search_paper
    s_req = ToolCallRequest(
        tool_name="search_paper",
        arguments={"query": "UAV sensor degradation", "limit": 3},
        caller_agent="ScoutAgent",
    )
    s_resp = default_tool_registry.execute(s_req)
    assert s_resp.success is True
    assert len(s_resp.data) >= 1

    # 2. read_paper
    r_req = ToolCallRequest(
        tool_name="read_paper",
        arguments={"paper_id": s_resp.data[0]["paper_id"]},
        caller_agent="PaperAnalystAgent",
    )
    r_resp = default_tool_registry.execute(r_req)
    assert r_resp.success is True
    assert "structured_12_factors" in r_resp.data


def test_github_and_memory_tools():
    """Verifies search_github, save_memory, and search_memory execution."""
    # 1. search_github
    gh_req = ToolCallRequest(
        tool_name="search_github",
        arguments={"query": "sensor-fusion-benchmark", "limit": 2},
        caller_agent="ResearchAnalystAgent",
    )
    gh_resp = default_tool_registry.execute(gh_req)
    assert gh_resp.success is True
    assert isinstance(gh_resp.data, list)


    # 2. save_memory
    save_req = ToolCallRequest(
        tool_name="save_memory",
        arguments={
            "paper_id": "pap_test_mcp_001",
            "content": "Novel Kalman filter residual anomaly detection claim for UAVs.",
            "metadata": {"title": "Stateful Residual Anomaly", "year": 2025},
        },
        caller_agent="EvidenceAgent",
    )
    save_resp = default_tool_registry.execute(save_req)
    assert save_resp.success is True

    # 3. search_memory
    srch_req = ToolCallRequest(
        tool_name="search_memory",
        arguments={"query": "Kalman filter anomaly detection", "top_k": 3},
        caller_agent="ReviewerAgent",
    )
    srch_resp = default_tool_registry.execute(srch_req)
    assert srch_resp.success is True
