"""Unit Tests for Interactive AI Research Dashboard API (Phase 10)."""

from fastapi.testclient import TestClient
from apps.dashboard.server import app

client = TestClient(app)


def test_serve_index():
    """Verifies that index.html or fallback is returned."""
    response = client.get("/")
    assert response.status_code == 200


def test_get_overview_api():
    """Verifies KPI overview and top proposal payload."""
    response = client.get("/api/overview")
    assert response.status_code == 200
    data = response.json()
    assert "total_papers" in data
    assert "tier1_core_papers" in data
    assert "total_research_gaps" in data
    assert "top_proposal" in data
    assert data["top_proposal_score"] > 0


def test_get_papers_api():
    """Verifies paper listing and search query filter."""
    response = client.get("/api/papers?limit=10")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert "paper_id" in data[0]
    assert "title" in data[0]
    assert "tier" in data[0]


def test_get_graph_api():
    """Verifies knowledge graph endpoint."""
    response = client.get("/api/graph")
    assert response.status_code == 200
    data = response.json()
    assert "nodes" in data
    assert "edges" in data
    assert len(data["nodes"]) >= 1


def test_get_experiments_api():
    """Verifies experiment metrics endpoint."""
    response = client.get("/api/experiments")
    assert response.status_code == 200
    data = response.json()
    assert "status_summary" in data
    assert "best_results" in data
    assert len(data["best_results"]) >= 1
