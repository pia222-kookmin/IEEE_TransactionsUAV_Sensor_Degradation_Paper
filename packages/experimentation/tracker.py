"""Experiment Tracker and Artifact Logger (MLflow Compatible) (Phase 12.3)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from packages.experimentation.models import ExperimentRunRecord


class ExperimentTracker:
    """Logs and indexes all experiment runs, hyperparameters, metrics, and hardware traces."""

    def __init__(self, storage_dir: str = "data/experiments"):
        self.storage_dir = Path(storage_dir)
        self.runs_dir = self.storage_dir / "runs"
        self.runs_dir.mkdir(parents=True, exist_ok=True)
        self.registry_file = self.storage_dir / "experiment_registry.json"

    def log_run(self, record: ExperimentRunRecord) -> str:
        """Logs an experiment run to individual JSON and master registry."""
        run_file = self.runs_dir / f"{record.experiment_id}.json"
        data = record.model_dump(mode="json")
        run_file.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

        # Update Master Registry
        all_runs = self.list_runs()
        # Replace or append
        all_runs = [r for r in all_runs if r.get("experiment_id") != record.experiment_id]
        all_runs.append(data)
        self.registry_file.write_text(json.dumps(all_runs, indent=2, ensure_ascii=False), encoding="utf-8")

        return str(run_file)

    def list_runs(self) -> List[Dict[str, Any]]:
        """Returns all logged experiment records."""
        if not self.registry_file.exists():
            return []
        try:
            return json.loads(self.registry_file.read_text(encoding="utf-8"))
        except Exception:
            return []

    def get_best_run(self, metric_name: str = "rmse_meters", mode: str = "min") -> Optional[Dict[str, Any]]:
        """Finds the top-performing experiment run for a specific metric."""
        runs = self.list_runs()
        if not runs:
            return None

        def extract_val(r):
            return r.get("metrics", {}).get(metric_name, float("inf") if mode == "min" else float("-inf"))

        if mode == "min":
            return min(runs, key=extract_val)
        else:
            return max(runs, key=extract_val)
