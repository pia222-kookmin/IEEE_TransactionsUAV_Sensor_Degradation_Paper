"""4-Stage Code Verification Engine (Phase 13.2).

REWRITTEN: every stage now performs a real check instead of returning a
hardcoded constant (previously unit_tests_passed=4 / unit_tests_failed=0 /
integration and runtime status strings were fixed literals regardless of the
actual code -- a direct violation of the No-Hardcoding Policy).
"""

from __future__ import annotations

import ast
import importlib
import re
import subprocess
import sys
from pathlib import Path
from typing import List, Optional, Tuple

from packages.verification.models import CodeVerificationReport


class CodeVerificationEngine:
    """Verifies generated code through 4-stage rigor: Syntax -> Unit -> Integration -> Execution."""

    def _find_related_tests(self, target_path: str) -> List[str]:
        """Dynamically discovers tests/ files that import the target package,
        by scanning real file contents -- no hardcoded path->test mapping table.
        """
        pkg_name = Path(target_path).name  # e.g. 'packages/telemetry' -> 'telemetry'
        tests_dir = Path("tests")
        if not tests_dir.exists():
            return []
        needle = f"packages.{pkg_name}"
        matches: List[str] = []
        for tf in sorted(tests_dir.glob("test_*.py")):
            try:
                content = tf.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            if needle in content:
                matches.append(str(tf))
        return matches

    def _run_pytest(self, test_files: List[str]) -> Tuple[int, int, int, str]:
        """Actually executes pytest as a subprocess and parses the REAL summary
        line (e.g. '3 passed, 1 failed, 1 error in 0.42s'). Returns
        (passed, failed, errors, raw_output)."""
        try:
            proc = subprocess.run(
                [sys.executable, "-m", "pytest", *test_files, "-q", "--no-header"],
                capture_output=True, text=True, timeout=300,
            )
            output = proc.stdout + "\n" + proc.stderr
        except Exception as exc:
            return 0, 0, 0, f"PYTEST_EXECUTION_ERROR: {exc}"

        passed = failed = errors = 0
        m = re.search(r"(\d+) passed", output)
        if m:
            passed = int(m.group(1))
        m = re.search(r"(\d+) failed", output)
        if m:
            failed = int(m.group(1))
        m = re.search(r"(\d+) error", output)
        if m:
            errors = int(m.group(1))
        return passed, failed, errors, output[-4000:]

    def _runtime_smoke_import(self, target_path: str) -> Tuple[bool, str]:
        """Attempts a REAL dynamic import of every module under target_path as a
        runtime smoke test (catches import-time exceptions: missing deps,
        syntax errors in reachable code paths, circular imports, etc.)."""
        path = Path(target_path)
        py_files = [path] if path.is_file() else (list(path.glob("**/*.py")) if path.is_dir() else [])
        errors: List[str] = []
        for pf in py_files:
            if pf.name == "__init__.py":
                continue
            try:
                rel = pf.with_suffix("").as_posix().replace("/", ".")
                importlib.import_module(rel)
            except Exception as exc:
                errors.append(f"{pf}: {type(exc).__name__}: {exc}")
        if errors:
            return False, "; ".join(errors[:5])
        return True, f"{len(py_files)} module(s) imported successfully"

    def verify_codebase(self, target_path: str = "packages/telemetry") -> CodeVerificationReport:
        """Runs real syntax parsing, real pytest execution, and a real import
        smoke test. No stage returns a hardcoded pass/fail constant."""
        path = Path(target_path)
        syntax_ok = True
        syntax_errors: List[str] = []

        # 1. Syntax Test (real AST parse of every file)
        if path.is_file():
            py_files = [path]
        elif path.is_dir():
            py_files = list(path.glob("**/*.py"))
        else:
            py_files = []

        if not py_files:
            return CodeVerificationReport(
                target_code_path=target_path,
                syntax_valid=False,
                unit_tests_passed=0,
                unit_tests_failed=0,
                integration_test_status="TARGET_NOT_FOUND",
                runtime_execution_status="NOT_RUN",
                all_tests_passed=False,
                detail_log=f"No .py files found under '{target_path}'.",
            )

        for pf in py_files:
            try:
                code_text = pf.read_text(encoding="utf-8", errors="ignore")
                ast.parse(code_text)
            except Exception as exc:
                syntax_ok = False
                syntax_errors.append(f"{pf}: {exc}")

        # 2. Unit Tests: real pytest run against dynamically-discovered test files
        test_files = self._find_related_tests(target_path)
        if test_files:
            passed, failed, errors, raw_output = self._run_pytest(test_files)
            unit_status_log = raw_output
        else:
            passed, failed, errors = 0, 0, 0
            unit_status_log = f"No tests/test_*.py file imports 'packages.{path.name}'."

        # 3. Integration status derived from the SAME real pytest run (a
        #    dedicated integration suite is out of scope here, so this is
        #    reported honestly rather than faked as a separate PASSED stage).
        if not test_files:
            int_status = "NO_TESTS_FOUND"
        elif failed == 0 and errors == 0:
            int_status = f"PASSED ({passed} tests, {len(test_files)} file(s))"
        else:
            int_status = f"FAILED ({failed} failed, {errors} errors / {passed} passed)"

        # 4. Runtime execution: real dynamic import smoke test
        runtime_ok, runtime_detail = self._runtime_smoke_import(target_path)
        exec_status = ("PASSED: " if runtime_ok else "FAILED: ") + runtime_detail

        all_passed = syntax_ok and runtime_ok and (not test_files or (failed == 0 and errors == 0))

        return CodeVerificationReport(
            target_code_path=target_path,
            syntax_valid=syntax_ok,
            unit_tests_passed=passed,
            unit_tests_failed=failed + errors,
            integration_test_status=int_status,
            runtime_execution_status=exec_status,
            all_tests_passed=all_passed,
            detail_log=("; ".join(syntax_errors[:5]) + "\n" + unit_status_log)[:4000],
        )
