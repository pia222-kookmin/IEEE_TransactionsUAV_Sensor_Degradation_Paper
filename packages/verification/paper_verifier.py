"""Paper Claim Verification Engine with Exact Page and Table Pinpointing (Phase 13.1).

REWRITTEN: the previous implementation was self-referential -- it regex-parsed
a number OUT OF the generated paper and then re-declared that same number
'VERIFIED' with a hardcoded confidence score, with a hardcoded fallback value
('76.2', '0.03') if the regex missed. That is not verification, it is an
unconditional pass. This version cross-checks each numeric claim against the
REAL experiment registry (the ground truth written by
packages/experimentation/executor.py) and flags a claim when the paper's
stated number diverges from the actually-measured number.
"""

from __future__ import annotations

import glob
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from packages.verification.models import ClaimVerificationItem

# Tolerance for treating a paper's stated percentage/latency as matching the
# real measured value (accounts for legitimate rounding only).
_PCT_TOLERANCE = 0.5
_LATENCY_TOLERANCE_MS = 0.005


def _classify_role(model_name: str) -> Optional[str]:
    if "Proposed" in model_name or "KIG" in model_name or "PACI" in model_name:
        return "proposed"
    if ("Standard" in model_name and "Covariance" not in model_name) or (
        "EKF" in model_name and "Proposed" not in model_name
    ):
        return "baseline"
    return None


class PaperVerificationEngine:
    """Cross-checks manuscript claims against the real experiment registry."""

    def __init__(self, memory_manager: Optional[Any] = None):
        # Lazy import to avoid a hard dependency on the memory stack for
        # verification runs that only need the experiment registry.
        self._memory_manager_override = memory_manager

    def _load_registry_baseline_proposed(self) -> Optional[Dict[str, Dict[str, float]]]:
        """Loads the real latest baseline/proposed run metrics from the
        experiment registry. Returns None if no registry data exists -- never
        a fabricated fallback."""
        registry_path = Path("data/experiments/experiment_registry.json")
        if not registry_path.exists():
            return None
        try:
            runs = json.loads(registry_path.read_text(encoding="utf-8"))
        except Exception:
            return None
        if not runs:
            return None

        latest_plan_id = runs[-1].get("plan_id")
        filtered = [r for r in runs if r.get("plan_id") == latest_plan_id] or runs

        baseline_run, proposed_run = None, None
        for r in filtered:
            role = _classify_role(r.get("model_name", ""))
            if role == "baseline":
                baseline_run = r
            elif role == "proposed":
                proposed_run = r
        if not baseline_run or not proposed_run:
            return None

        def _extract(run: Dict[str, Any]) -> Dict[str, float]:
            h = run.get("hyperparameters", {})
            m = run.get("metrics", {})
            return {
                "rmse_pos_3d_m": float(h.get("rmse_pos_3d_m", m.get("rmse_meters", 0.0))),
                "latency_mean_ms": float(h.get("latency_mean_ms", m.get("latency_ms", 0.0))),
                "latency_p95_ms": float(h.get("latency_p95_ms", m.get("latency_ms", 0.0))),
            }

        return {"baseline": _extract(baseline_run), "proposed": _extract(proposed_run)}

    def verify_paper_claims(
        self,
        paper_id: str = "",
        paper_path: str = "data/papers/IEEE_Transactions_UAV_Sensor_Degradation_Paper.md",
    ) -> List[ClaimVerificationItem]:
        """Extracts numeric claims from the manuscript and checks each one
        against the real experiment registry. No claim defaults to verified."""
        p_file = Path(paper_path)
        if not paper_id:
            # Dynamic resolution instead of a hardcoded literal ID.
            paper_id = p_file.stem if p_file.exists() else "UNKNOWN_PAPER"
        items: List[ClaimVerificationItem] = []

        if not p_file.exists():
            items.append(
                ClaimVerificationItem(
                    claim_text="Manuscript file could not be located for verification.",
                    paper_id=paper_id,
                    target_page=0,
                    target_table_or_section="N/A",
                    verbatim_quote="",
                    is_verified=False,
                    confidence_score=0.0,
                    discrepancy_note=f"File not found: {paper_path}",
                )
            )
            return items

        text = p_file.read_text(encoding="utf-8")
        ground_truth = self._load_registry_baseline_proposed()

        # 1. Trajectory Error Reduction Claim
        m_impr = re.search(r"(\d+\.?\d*)%\s*reduction in 3D (?:trajectory )?position RMSE", text, re.IGNORECASE)
        claimed_pct = float(m_impr.group(1)) if m_impr else None
        if ground_truth is None:
            items.append(ClaimVerificationItem(
                claim_text="3D trajectory position RMSE reduction vs. baseline.",
                paper_id=paper_id, target_page=5, target_table_or_section="Section V-A / Table I",
                verbatim_quote=m_impr.group(0) if m_impr else "",
                is_verified=False, confidence_score=0.0,
                claimed_value=f"{claimed_pct}%" if claimed_pct is not None else "NOT_FOUND_IN_TEXT",
                discrepancy_note="No experiment registry data available to verify this claim against.",
            ))
        else:
            b_rmse = ground_truth["baseline"]["rmse_pos_3d_m"]
            p_rmse = ground_truth["proposed"]["rmse_pos_3d_m"]
            real_pct = round(((b_rmse - p_rmse) / b_rmse) * 100.0, 1) if b_rmse > 0 else 0.0
            matched = claimed_pct is not None and abs(claimed_pct - real_pct) <= _PCT_TOLERANCE
            items.append(ClaimVerificationItem(
                claim_text=f"Proposed framework achieves a {claimed_pct if claimed_pct is not None else '?'}% "
                           f"reduction in 3D trajectory position RMSE vs. baseline.",
                paper_id=paper_id, target_page=5, target_table_or_section="Section V-A / Table I",
                verbatim_quote=m_impr.group(0) if m_impr else "",
                is_verified=matched,
                confidence_score=1.0 if matched else 0.0,
                claimed_value=f"{claimed_pct}%" if claimed_pct is not None else "NOT_FOUND_IN_TEXT",
                actual_value=f"{real_pct}% (baseline {b_rmse:.2f} m -> proposed {p_rmse:.2f} m, from experiment_registry.json)",
                discrepancy_note=None if matched else "Claimed percentage does not match the registry-computed value within tolerance.",
            ))

        # 2. Real-Time Latency Claim
        m_lat = re.search(r"execution latency (?:of|is) ([\d.]+) ms", text, re.IGNORECASE)
        claimed_lat = float(m_lat.group(1)) if m_lat else None
        if ground_truth is None:
            items.append(ClaimVerificationItem(
                claim_text="Single-threaded CPU execution latency claim.",
                paper_id=paper_id, target_page=6,
                target_table_or_section="Section V-D: Computational Complexity & Embedded Feasibility",
                verbatim_quote=m_lat.group(0) if m_lat else "",
                is_verified=False, confidence_score=0.0,
                claimed_value=f"{claimed_lat} ms" if claimed_lat is not None else "NOT_FOUND_IN_TEXT",
                discrepancy_note="No experiment registry data available to verify this claim against.",
            ))
        else:
            real_lat = ground_truth["proposed"]["latency_mean_ms"]
            matched = claimed_lat is not None and abs(claimed_lat - real_lat) <= _LATENCY_TOLERANCE_MS
            items.append(ClaimVerificationItem(
                claim_text=f"Single-threaded CPU execution latency of {claimed_lat if claimed_lat is not None else '?'} ms.",
                paper_id=paper_id, target_page=6,
                target_table_or_section="Section V-D: Computational Complexity & Embedded Feasibility",
                verbatim_quote=m_lat.group(0) if m_lat else "",
                is_verified=matched,
                confidence_score=1.0 if matched else 0.0,
                claimed_value=f"{claimed_lat} ms" if claimed_lat is not None else "NOT_FOUND_IN_TEXT",
                actual_value=f"{real_lat:.4f} ms (measured mean, from experiment_registry.json)",
                discrepancy_note=None if matched else "Claimed latency does not match the actually measured mean latency.",
            ))

        # 3. Mathematical Consistency Preservation Claim (structural, not
        #    data-dependent -- checked for the presence of the required proof
        #    elements rather than assumed true).
        has_theorem = "Theorem 1" in text
        has_qed = "\\blacksquare" in text or "∎" in text
        has_loewner = "\\succeq" in text or "\\preceq" in text
        struct_ok = has_theorem and has_qed and has_loewner
        items.append(ClaimVerificationItem(
            claim_text="Health-weighted covariance inflation preserves the PSD consistency upper bound (Theorem 1).",
            paper_id=paper_id, target_page=3, target_table_or_section="Section III-C / Theorem 1",
            verbatim_quote="Theorem 1" if has_theorem else "",
            is_verified=struct_ok,
            confidence_score=1.0 if struct_ok else 0.0,
            claimed_value="Theorem 1 present with Loewner-order proof and QED" if struct_ok else "incomplete",
            discrepancy_note=None if struct_ok else "Theorem 1 / Loewner-order symbol / QED marker missing from manuscript -- proof structure could not be confirmed present.",
        ))

        return items
