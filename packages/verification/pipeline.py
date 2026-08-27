"""Master Verification & Peer Review Pipeline (Phase 13)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, Optional

from packages.verification.code_verifier import CodeVerificationEngine
from packages.verification.paper_verifier import PaperVerificationEngine
from packages.verification.research_verifier import ResearchVerificationEngine
from packages.verification.reviewer_agent import PeerReviewerAgent


class VerificationPipeline:
    """Orchestrates: Paper Claim Verification -> Code Rigor -> Statistical Verification -> Peer Review."""

    def __init__(self, output_dir: str = "data/verification"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.paper_verifier = PaperVerificationEngine()
        self.code_verifier = CodeVerificationEngine()
        self.research_verifier = ResearchVerificationEngine()
        self.reviewer = PeerReviewerAgent()

    def run_full_verification(
        self,
        paper_id: Optional[str] = None,
        plan_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Executes full 4-stage verification and exports peer review markdown report."""
        import glob
        from pathlib import Path
        
        # 0. Dynamic Resolution if not provided (no hardcoded literal IDs --
        # per .agents/rules/no_hardcoding_rule.md rule 1, every identifier must
        # come from a real filesystem scan / DB query / prior pipeline output).
        # The generated manuscript file itself is the ground-truth artifact for
        # this pipeline, so resolve paper_id from it rather than an arbitrary PDF.
        if not paper_id:
            manuscript = Path("data/papers/IEEE_Transactions_UAV_Sensor_Degradation_Paper.md")
            if manuscript.exists():
                paper_id = manuscript.stem
            else:
                pdf_files = sorted(f for f in glob.glob("data/raw/pdfs/*.pdf") if os.path.getsize(f) > 5000)
                paper_id = Path(pdf_files[-1]).stem if pdf_files else None

        if not plan_id:
            registry_path = Path("data/experiments/experiment_registry.json")
            if registry_path.exists():
                try:
                    import json as _json
                    runs = _json.loads(registry_path.read_text(encoding="utf-8"))
                    plan_id = runs[-1].get("plan_id") if runs else None
                except Exception:
                    plan_id = None
            if not plan_id:
                latest_plans = sorted(glob.glob("data/experiments/plan_*.json"))
                plan_id = Path(latest_plans[-1]).stem if latest_plans else None

        if not paper_id or not plan_id:
            raise FileNotFoundError(
                "검증을 실행할 실제 산출물을 찾을 수 없습니다. "
                f"(paper_id={paper_id}, plan_id={plan_id}). "
                "먼저 generate-paper / run-experiment-pipeline을 실행해 실제 데이터를 생성하세요. "
                "하드코딩된 기본값으로 대체하지 않습니다."
            )

        # 1. Paper Claims
        claims = self.paper_verifier.verify_paper_claims(paper_id)

        # 2. Code Verification
        code_rep = self.code_verifier.verify_codebase("packages/telemetry")

        # 3. Statistical Significance
        stat_res = self.research_verifier.verify_statistical_significance()

        # 4. Peer Review Scorecard
        scorecard = self.reviewer.review_research_package(paper_or_plan_id=plan_id)

        # 5. Export Master Verification Report
        report_md = f"""# Master Research Verification & IEEE Peer Review Report

> **Review ID**: `{scorecard.review_id}` | **Verdict**: `{scorecard.verdict.value}` | **Overall Score**: `{scorecard.overall_score} / 10`

---

## 1. Paper Claim & Evidence Anchor Verification
| Target Page / Section | Claim Summary | Verification Status | Confidence |
| :--- | :--- | :--- | :--- |
"""
        for c in claims:
            report_md += f"| **p.{c.target_page}** ({c.target_table_or_section}) | {c.claim_text} | `{'VERIFIED' if c.is_verified else 'FLAGGED'}` | {round(c.confidence_score*100, 1)}% |\n"

        if stat_res.computation_status == "COMPUTED_FROM_REAL_PAIRED_FRAME_DATA":
            sig_label = "Highly Significant (p < 0.01)" if stat_res.is_statistically_significant else "NOT significant at p < 0.01"
            stat_block = f"""- **Target Metric**: `{stat_res.metric_name}`
- **Sample Size (paired frames)**: `{stat_res.sample_size}`
- **Baseline Mean**: `{stat_res.baseline_mean}` -> **Proposed Mean**: `{stat_res.proposed_mean}`
- **p-value**: `{stat_res.p_value}` (**{sig_label}**)
- **t-statistic**: `{stat_res.t_statistic}`
- **Wilcoxon statistic**: `{stat_res.wilcoxon_statistic}`
- **95% Bootstrap CI**: `[{stat_res.confidence_interval_95[0]}%, {stat_res.confidence_interval_95[1]}%]` improvement"""
        else:
            stat_block = f"- **STATUS**: `{stat_res.computation_status}` -- no p-value is reported because it could not be computed from real data. This is reported honestly rather than fabricated."

        report_md += f"""
## 2. 4-Stage Code Integrity Verification
- **Syntax Valid**: `{'YES' if code_rep.syntax_valid else 'NO'}`
- **Unit Tests**: {code_rep.unit_tests_passed} Passed / {code_rep.unit_tests_failed} Failed
- **Integration Test**: `{code_rep.integration_test_status}`
- **Runtime Execution**: `{code_rep.runtime_execution_status}`

## 3. Statistical Significance & Reproducibility Analysis
{stat_block}

## 4. IEEE Transactions Official Scorecard
- **Soundness & Technical Quality**: `{scorecard.soundness_score} / 10`
- **Novelty & Originality**: `{scorecard.novelty_score} / 10`
- **Empirical Rigor**: `{scorecard.empirical_rigor_score} / 10`
- **Clarity & Reproducibility**: `{scorecard.clarity_score} / 10`
- **Impact on Field**: `{scorecard.impact_score} / 10`

### Key Strengths:
"""
        for s in scorecard.strengths:
            report_md += f"- {s}\n"

        report_md += f"""
### Detailed Comments & Editorial Recommendation:
{scorecard.detailed_comments}
"""
        report_file = self.output_dir / f"peer_review_{scorecard.review_id}.md"
        report_file.write_text(report_md, encoding="utf-8")

        return {
            "review_id": scorecard.review_id,
            "verdict": scorecard.verdict.value,
            "overall_score": scorecard.overall_score,
            "p_value": stat_res.p_value,
            "all_claims_verified": all(c.is_verified for c in claims),
            "code_tests_passed": code_rep.all_tests_passed,
            "report_path": str(report_file),
        }
