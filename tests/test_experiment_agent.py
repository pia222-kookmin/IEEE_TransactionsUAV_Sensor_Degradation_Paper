"""Unit Tests for Autonomous Experiment Agent (Phase 12)."""

import os
from packages.experimentation.executor import ExperimentExecutor
from packages.experimentation.models import ExperimentPlan, ExperimentStatus, ModelSpec
from packages.experimentation.planner import ExperimentPlanner
from packages.experimentation.pipeline import ExperimentAgentPipeline
from packages.experimentation.tracker import ExperimentTracker


def test_experiment_planner():
    """Verifies that ExperimentPlanner formulates complete multi-model plans."""
    planner = ExperimentPlanner()
    plan = planner.plan_from_hypothesis()
    assert plan.plan_id.startswith("plan_")
    assert len(plan.models_to_evaluate) == 3
    assert any(m.model_type == "proposed_sota" for m in plan.models_to_evaluate)
    assert len(plan.target_metrics) >= 3


def test_experiment_executor(tmp_path):
    """Verifies execution loop and metric generation."""
    planner = ExperimentPlanner()
    plan = planner.plan_from_hypothesis()
    executor = ExperimentExecutor(checkpoints_dir=str(tmp_path))

    model_spec = plan.models_to_evaluate[0]
    record = executor.execute_model_run(plan, model_spec)

    assert record.status == ExperimentStatus.COMPLETED
    assert record.metrics.rmse_meters > 0
    assert record.metrics.latency_ms > 0
    assert os.path.exists(record.checkpoint_path)


def test_experiment_tracker(tmp_path):
    """Verifies run logging and registry queries."""
    planner = ExperimentPlanner()
    plan = planner.plan_from_hypothesis()
    executor = ExperimentExecutor(checkpoints_dir=str(tmp_path))
    tracker = ExperimentTracker(storage_dir=str(tmp_path))

    record = executor.execute_model_run(plan, plan.models_to_evaluate[-1])
    tracker.log_run(record)

    runs = tracker.list_runs()
    assert len(runs) == 1
    assert runs[0]["experiment_id"] == record.experiment_id

    best = tracker.get_best_run(metric_name="rmse_meters", mode="min")
    assert best is not None
    assert best["experiment_id"] == record.experiment_id


def test_experiment_pipeline(tmp_path):
    """Verifies end-to-end multi-model benchmark pipeline execution."""
    pipeline = ExperimentAgentPipeline(storage_dir=str(tmp_path))
    res = pipeline.run_benchmark_experiment(dataset_name="test_flight_degraded_benchmark")

    assert res["total_models"] == 3
    assert res["rmse_improvement_pct"] > 0
    assert os.path.exists(res["report_path"])
