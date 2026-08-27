"""Python Code and Experiment Execution Tools (Phase 9)."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
from typing import Any, Dict, Optional


def run_python(code: str, timeout_sec: int = 30) -> Dict[str, Any]:
    """Executes Python code in the current isolated virtual environment and captures stdout/stderr."""
    start_time = time.time()

    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tf:
        tf.write(code)
        temp_file = tf.name

    try:
        # Run using active python executable
        proc = subprocess.run(
            [sys.executable, temp_file],
            capture_output=True,
            text=True,
            timeout=timeout_sec,
        )
        elapsed = time.time() - start_time
        return {
            "exit_code": proc.returncode,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
            "execution_time_sec": round(elapsed, 2),
            "success": proc.returncode == 0,
        }
    except subprocess.TimeoutExpired:
        return {
            "exit_code": -1,
            "stdout": "",
            "stderr": f"Execution timed out after {timeout_sec} seconds.",
            "execution_time_sec": float(timeout_sec),
            "success": False,
        }
    except Exception as e:
        return {
            "exit_code": -1,
            "stdout": "",
            "stderr": str(e),
            "execution_time_sec": round(time.time() - start_time, 2),
            "success": False,
        }
    finally:
        if os.path.exists(temp_file):
            try:
                os.remove(temp_file)
            except Exception:
                pass


def run_experiment(config_path: str = "", code_path: str = "", dataset_name: str = "holybro_pixhawk_flight_01_degraded_benchmark", environment: str = "local") -> Dict[str, Any]:
    """Runs reproducible benchmark training and evaluates performance metrics using the real ExperimentAgentPipeline."""
    try:
        from packages.experimentation.pipeline import ExperimentAgentPipeline
        pipeline = ExperimentAgentPipeline()
        result = pipeline.run_benchmark_experiment(dataset_name=dataset_name)
        return {
            "status": "completed",
            "environment": environment,
            "config_path": config_path,
            "code_path": code_path,
            "plan_id": result.get("plan_id"),
            "dataset": result.get("dataset"),
            "runs": [
                {
                    "model_name": r.model_name,
                    "rmse_pos_3d": r.hyperparameters.get("rmse_pos_3d_m", r.metrics.rmse_meters),
                    "f1_score": r.metrics.f1_score,
                    "latency_ms": r.hyperparameters.get("latency_mean_ms", r.metrics.latency_ms),
                }
                for r in result.get("runs", [])
            ],
            "report_path": result.get("report_path"),
        }
    except Exception as exc:
        return {
            "status": "failed",
            "environment": environment,
            "config_path": config_path,
            "code_path": code_path,
            "error": str(exc),
        }
