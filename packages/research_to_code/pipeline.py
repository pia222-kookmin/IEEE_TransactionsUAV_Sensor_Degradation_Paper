"""Master Research-to-Code Pipeline Orchestrator (Phase 11)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional

from packages.research_to_code.analyzer import CodebaseAnalyzer
from packages.research_to_code.comparator import ReproductionComparator
from packages.research_to_code.discovery import RepoDiscoveryEngine
from packages.research_to_code.env_generator import EnvironmentGenerator


class ResearchToCodePipeline:
    """End-to-end pipeline: Paper Discovery -> Code Analysis -> Environment Gen -> Reproduction."""

    def __init__(self):
        self.discovery = RepoDiscoveryEngine()
        self.analyzer = CodebaseAnalyzer()
        self.env_gen = EnvironmentGenerator()
        self.comparator = ReproductionComparator()

    def run(
        self,
        paper_id: str,
        output_dir: str = "data/reproduction/pap_output",
    ) -> Dict[str, Any]:
        """Executes full 4-stage Research-to-Code conversion."""
        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)

        # 1. Discover Repository
        repos = self.discovery.discover_for_paper(paper_id)
        selected_repo = repos[0] if repos else None
        repo_url = selected_repo.repo_url if selected_repo else "https://github.com/UAV-Lab/sensor-fusion"

        # 2. Analyze Codebase
        analysis = self.analyzer.analyze_repository(repo_url_or_path=repo_url, paper_id=paper_id)

        # 3. Generate Environment
        env_spec = self.env_gen.generate_environment(analysis=analysis, target_dir=str(out_path / "env"))

        # 4. Compare Reproduction Metrics
        rep_report = self.comparator.compare(paper_id=paper_id, repo_url=repo_url)

        # 5. Save Master Summary Report
        summary_md = f"""# Research-to-Code Reproduction Master Report

> **Paper ID**: `{paper_id}` | **Status**: `{rep_report.reproduction_status}` | **Confidence**: `{round(rep_report.overall_confidence * 100, 1)}%`

---

## 1. Discovered Repositories
| Repo Name | Type | Stars | URL |
| :--- | :--- | :--- | :--- |
"""
        for r in repos[:3]:
            summary_md += f"| **{r.repo_name}** | `{r.repo_type}` | {r.stars} | [{r.repo_url}]({r.repo_url}) |\n"

        summary_md += f"""
## 2. 6-Factor Codebase Architecture
- **Architecture**: {analysis.architecture_overview}
- **Detected Models**: `{', '.join(analysis.model_classes)}`
- **Entrypoints**: `{', '.join(analysis.entrypoints)}`
- **CUDA / Python**: CUDA `{analysis.cuda_version}`, Python `{analysis.python_version}`

## 3. Generated Environment Artifacts
- **Conda Environment**: `{out_path}/env/environment.yml`
- **PIP Requirements**: `{out_path}/env/requirements.txt`
- **Optimized Dockerfile**: `{out_path}/env/Dockerfile`
- **Execution Guide**: `{out_path}/env/README.md`

## 4. Quantitative Reproduction Benchmark (Claimed vs Observed)
| Metric Name | Claimed Value | Observed Value | Error (%) | Status |
| :--- | :--- | :--- | :--- | :--- |
"""
        for m in rep_report.metrics_table:
            summary_md += f"| **{m.metric_name}** | {m.claimed_value} {m.unit} | {m.observed_value} {m.unit} | {m.error_pct}% | `{m.status}` |\n"

        summary_md += f"""
### Summary Evaluation:
{rep_report.summary}
"""
        report_file = out_path / "reproduction_summary.md"
        report_file.write_text(summary_md, encoding="utf-8")

        return {
            "paper_id": paper_id,
            "repo_url": repo_url,
            "reproduction_status": rep_report.reproduction_status,
            "overall_confidence": rep_report.overall_confidence,
            "report_path": str(report_file),
            "env_dir": env_spec.target_dir,
        }
