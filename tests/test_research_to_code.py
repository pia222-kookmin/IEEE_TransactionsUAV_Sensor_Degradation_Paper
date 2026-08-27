"""Unit Tests for Research-to-Code Pipeline (Phase 11)."""

import os
from packages.research_to_code.analyzer import CodebaseAnalyzer
from packages.research_to_code.comparator import ReproductionComparator
from packages.research_to_code.discovery import RepoDiscoveryEngine
from packages.research_to_code.env_generator import EnvironmentGenerator
from packages.research_to_code.pipeline import ResearchToCodePipeline


def test_repo_discovery():
    """Verifies repository discovery engine."""
    disc = RepoDiscoveryEngine()
    repos = disc.discover_for_paper("pap_test_01", topic="UAV multimodal sensor fusion")
    assert len(repos) >= 1
    assert repos[0].repo_url.startswith("http")


def test_codebase_analyzer():
    """Verifies 6-factor codebase analyzer."""
    analyzer = CodebaseAnalyzer()
    report = analyzer.analyze_repository("https://github.com/test/repo", paper_id="pap_test_01")
    assert len(report.model_classes) >= 1
    assert len(report.entrypoints) >= 1
    assert len(report.dependencies) >= 1
    assert report.cuda_version == "12.1"


def test_environment_generator(tmp_path):
    """Verifies Conda, PIP, Dockerfile, and README generation."""
    analyzer = CodebaseAnalyzer()
    report = analyzer.analyze_repository("https://github.com/test/repo", paper_id="pap_test_01")
    env_gen = EnvironmentGenerator()
    spec = env_gen.generate_environment(report, target_dir=str(tmp_path))

    assert len(spec.created_files) == 4
    assert os.path.exists(tmp_path / "requirements.txt")
    assert os.path.exists(tmp_path / "environment.yml")
    assert os.path.exists(tmp_path / "Dockerfile")
    assert os.path.exists(tmp_path / "README.md")


def test_reproduction_comparator():
    """Verifies quantitative metric comparison."""
    comp = ReproductionComparator()
    report = comp.compare(
        paper_id="pap_test_01",
        repo_url="https://github.com/test/repo",
        claimed_metrics={"RMSE": 8.5, "F1": 0.95},
        observed_metrics={"RMSE": 8.4, "F1": 0.96},
    )
    assert report.reproduction_status == "REPRODUCED_SUCCESS"
    assert report.overall_confidence > 0.9
    assert len(report.metrics_table) == 2


def test_research_to_code_pipeline(tmp_path):
    """Verifies end-to-end Research-to-Code pipeline."""
    pipe = ResearchToCodePipeline()
    res = pipe.run(paper_id="pap_s2_073236e43aa0f404b1f2431a41600c947bc32e1f", output_dir=str(tmp_path))
    assert res["reproduction_status"] in ["REPRODUCED_SUCCESS", "PARTIAL_REPRODUCTION"]
    assert os.path.exists(res["report_path"])
