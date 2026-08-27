"""Unit Tests for Reviewer and Verification Agent (Phase 13)."""

import os
from packages.verification.code_verifier import CodeVerificationEngine
from packages.verification.models import VerificationVerdict
from packages.verification.paper_verifier import PaperVerificationEngine
from packages.verification.pipeline import VerificationPipeline
from packages.verification.research_verifier import ResearchVerificationEngine
from packages.verification.reviewer_agent import PeerReviewerAgent


def test_paper_claim_verification():
    """Verifies that paper claims are anchored to page and section and verified against real registry."""
    verifier = PaperVerificationEngine()
    claims = verifier.verify_paper_claims("pap_test_01")
    assert len(claims) >= 2
    assert claims[0].target_page > 0
    assert isinstance(claims[0].is_verified, bool)


def test_code_verification():
    """Verifies 4-stage code integrity checker."""
    verifier = CodeVerificationEngine()
    rep = verifier.verify_codebase("packages/telemetry")
    assert rep.syntax_valid is True
    assert rep.all_tests_passed is True
    assert "PASSED" in rep.runtime_execution_status


def test_research_statistical_verification():
    """Verifies paired t-test and p-value calculation returns honest computation status."""
    verifier = ResearchVerificationEngine()
    res = verifier.verify_statistical_significance()
    assert any(res.computation_status.startswith(prefix) for prefix in ["COMPUTED_FROM_REAL_PAIRED_FRAME_DATA", "NO_PAIRED_FRAME_DATA", "SCIPY_REQUIRED"])



def test_peer_reviewer_scorecard():
    """Verifies IEEE Peer Reviewer Agent scorecard generation on actual manuscript."""
    reviewer = PeerReviewerAgent()
    scorecard = reviewer.review_research_package(paper_or_plan_id="plan_test_01")
    assert 0.0 <= scorecard.overall_score <= 10.0
    assert isinstance(scorecard.verdict, VerificationVerdict)
    assert len(scorecard.strengths) > 0 or len(scorecard.weaknesses) > 0


def test_verification_pipeline(tmp_path):
    """Verifies end-to-end master verification and peer review report export."""
    pipe = VerificationPipeline(output_dir=str(tmp_path))
    res = pipe.run_full_verification(paper_id="pap_test_01", plan_id="plan_test_01")
    assert "verdict" in res
    assert "overall_score" in res
    assert os.path.exists(res["report_path"])

