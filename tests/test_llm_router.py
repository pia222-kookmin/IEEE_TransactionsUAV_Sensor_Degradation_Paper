"""Unit tests for Hybrid LLM Router and Client Adapters (Phase 2)."""

from packages.intelligence.extractors.llm_provider import HybridLLMRouter, OllamaClient, OpenAIClient


def test_router_status():
    router = HybridLLMRouter()
    status = router.get_status()
    assert "strategy" in status
    assert "openai" in status
    assert "ollama" in status
    assert "available" in status["openai"]
    assert "available" in status["ollama"]


def test_router_fallback_on_unreachable():
    # Provide dummy router with nonexistent endpoints to verify safe fallback
    router = HybridLLMRouter()
    router.openai.api_key = "invalid-key"
    router.ollama.base_url = "http://127.0.0.1:9999"

    out, tag = router.generate(
        task_type="summary_10s",
        prompt="Summarize this text",
    )
    # Router must return fallback/rule_based instead of crashing
    assert out is None or isinstance(out, str)
    assert tag is not None
