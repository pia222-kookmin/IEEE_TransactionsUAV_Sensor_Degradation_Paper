"""Unit tests for Verifiable Evidence Store and Claim Verification (Phase 3.4)."""

from packages.memory.evidence.evidence_store import EvidenceStore


def test_evidence_registration_and_claim_verification():
    store = EvidenceStore()

    paper_id = "pap_eval_001"
    store.register_evidence(
        paper_id=paper_id,
        quote_text="ReflexAgent demonstrates a 14.2% absolute Pass@1 improvement on SWE-bench benchmark.",
        section_name="Results",
        page_number=6,
        claim_id="result_swebench",
    )

    # 1. Verify directly supported claim
    valid_claim = "ReflexAgent improves Pass@1 by over 14% on the SWE-bench benchmark."
    report_valid = store.verify_claim(valid_claim, paper_id)

    assert report_valid.status == "VERIFIED"
    assert report_valid.entailment_score >= 0.60
    assert report_valid.matched_section == "Results"
    assert "Pass@1" in report_valid.evidence_quote

    # 2. Verify unsupported claim
    unsupported_claim = "ReflexAgent achieves zero-shot protein folding on AlphaFold dataset."
    report_invalid = store.verify_claim(unsupported_claim, paper_id)

    assert report_invalid.status in ("UNSUPPORTED", "PARTIALLY_SUPPORTED")
    assert report_invalid.entailment_score < 0.75
