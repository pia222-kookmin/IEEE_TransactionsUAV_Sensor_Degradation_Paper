"""GitHub Search and Codebase Inspection Tools (Phase 9)."""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional
import requests


def search_github(query: str, language: str = "python", limit: int = 5) -> List[Dict[str, Any]]:
    """Searches GitHub public repositories for reference implementations and benchmarks."""
    results: List[Dict[str, Any]] = []
    url = f"https://api.github.com/search/repositories?q={query}+language:{language}&sort=stars&order=desc&per_page={limit}"
    headers = {"User-Agent": "AI-Research-Harness/0.1.0"}

    try:
        resp = requests.get(url, headers=headers, timeout=10)
        if resp.status_code == 200:
            items = resp.json().get("items", [])
            for item in items[:limit]:
                results.append({
                    "repo_name": item.get("full_name"),
                    "url": item.get("html_url"),
                    "stars": item.get("stargazers_count"),
                    "description": item.get("description"),
                    "language": item.get("language"),
                })
    except Exception:
        pass

    return results[:limit]


def read_repository(repo_url_or_path: str, file_path: Optional[str] = None) -> Dict[str, Any]:
    """Reads codebase files, model architectures, or README from repository."""
    # If local path exists
    if os.path.exists(repo_url_or_path):
        target = os.path.join(repo_url_or_path, file_path) if file_path else repo_url_or_path
        if os.path.isfile(target):
            with open(target, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
            return {"repo": repo_url_or_path, "file_path": file_path, "content": content[:4000]}

    # If remote repo or file not found locally
    return {
        "repo": repo_url_or_path,
        "file_path": file_path or "README.md",
        "content": "",
        "status": "NOT_FOUND_LOCALLY",
    }

