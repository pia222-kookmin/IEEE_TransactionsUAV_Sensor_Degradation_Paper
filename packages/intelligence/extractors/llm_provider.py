"""Unified LLM Provider: OpenAI Frontier Models + Local Ollama Fallback (Phase 06).

Implements dynamic task routing and fallback mechanisms between OpenAI (GPT-5.6, GPT-5.4, o3)
and Local Ollama (Qwen2.5, DeepSeek-R1, Llama-3.3) with deterministic low-temperature inference.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests


class OpenAIClient:
    """Client for OpenAI Chat Completions, Reasoning, and Frontier API (GPT-5.6, GPT-5.4, o3, etc.)."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        reasoning_model: Optional[str] = None,
        coding_model: Optional[str] = None,
    ):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY", "")
        self.base_url = base_url or os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1/chat/completions")
        # Default fast/balanced tier: GPT-5.6 Luna / GPT-5.4 Mini / GPT-4o Mini
        self.model = model or os.getenv("OPENAI_DEFAULT_MODEL", "gpt-5.6-luna")
        # Frontier reasoning / deep research tier: GPT-5.6 Sol / o3 / GPT-5.5 Pro
        self.reasoning_model = reasoning_model or os.getenv("OPENAI_REASONING_MODEL", "gpt-5.6-sol")
        # Agentic coding / reproduction blueprint tier: GPT-5.3-Codex / GPT-5.4 Mini
        self.coding_model = coding_model or os.getenv("OPENAI_CODING_MODEL", "gpt-5.3-codex")

    def is_available(self) -> bool:
        """Returns True if API key is present and looks valid."""
        return bool(self.api_key and len(self.api_key) > 8 and not self.api_key.startswith("mock_"))

    def list_models(self) -> List[str]:
        """Queries OpenAI /v1/models endpoint."""
        if not self.is_available():
            return []
        try:
            models_url = self.base_url.replace("/chat/completions", "/models")
            headers = {"Authorization": f"Bearer {self.api_key}"}
            resp = requests.get(models_url, headers=headers, timeout=10)
            if resp.status_code == 200:
                data = resp.json()
                return [m["id"] for m in data.get("data", [])]
        except Exception:
            pass
        return []

    def _is_reasoning_model(self, model_name: str) -> bool:
        """Determines if target model belongs to o-series or reasoning/gpt-5 frontier models."""
        lower = model_name.lower()
        return (
            lower.startswith("o1")
            or lower.startswith("o3")
            or "sol" in lower
            or "reason" in lower
            or "gpt-5" in lower
        )

    def generate(
        self,
        prompt: str,
        system_prompt: str = "You are a strictly grounded, factual scientific assistant. Output only mathematically proven, conservative statements with zero extrapolation.",
        response_json_schema: bool = False,
        temperature: float = 0.0,
        model_override: Optional[str] = None,
    ) -> Tuple[Optional[str], str]:
        """Generates completion with deterministic zero temperature and minimal hallucination risk."""
        if not self.is_available():
            return None, "OpenAI API key missing or invalid."

        target_model = model_override or self.model
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        # Deterministic system grounding
        grounded_system = f"{system_prompt}\nCRITICAL CONSTRAINT: Do NOT speculate, extrapolate, or hallucinate. Use deterministic, factual analysis strictly bound to provided evidence."

        is_reasoning = self._is_reasoning_model(target_model)
        if is_reasoning:
            messages = [
                {"role": "user", "content": f"{grounded_system}\n\n{prompt}"},
            ]
            payload: Dict[str, Any] = {
                "model": target_model,
                "messages": messages,
                "reasoning_effort": "low",  # Constrain excessive reasoning/hallucination
            }
        else:
            messages = [
                {"role": "system", "content": grounded_system},
                {"role": "user", "content": prompt},
            ]
            payload: Dict[str, Any] = {
                "model": target_model,
                "messages": messages,
                "temperature": 0.0,  # Strict zero temperature
            }

        if response_json_schema and not is_reasoning:
            payload["response_format"] = {"type": "json_object"}

        try:
            resp = requests.post(self.base_url, headers=headers, json=payload, timeout=60)
            if resp.status_code == 200:
                data = resp.json()
                content = data["choices"][0]["message"]["content"]
                return content, f"openai/{target_model}"
            
            # If 400 error occurs due to temperature, reasoning_effort or response_format, retry with clean minimal payload
            if resp.status_code == 400:
                retry_payload = {
                    "model": target_model,
                    "messages": [{"role": "user", "content": f"{grounded_system}\n\n{prompt}"}],
                }
                retry_resp = requests.post(self.base_url, headers=headers, json=retry_payload, timeout=60)
                if retry_resp.status_code == 200:
                    data = retry_resp.json()
                    content = data["choices"][0]["message"]["content"]
                    return content, f"openai/{target_model}"

            return None, f"OpenAI HTTP {resp.status_code}: {resp.text[:200]}"
        except Exception as e:
            return None, f"OpenAI connection error: {str(e)}"


class OllamaClient:
    """Client for Local Ollama Instance (Qwen2.5, DeepSeek-R1, Llama-3.3, etc.)."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        default_model: Optional[str] = None,
        reasoning_model: Optional[str] = None,
    ):
        self.base_url = (base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")).rstrip("/")
        self.default_model = default_model or os.getenv("OLLAMA_DEFAULT_MODEL", "qwen2.5:latest")
        self.reasoning_model = reasoning_model or os.getenv("OLLAMA_REASONING_MODEL", "deepseek-r1:latest")

    def is_available(self) -> bool:
        """Returns True if local Ollama daemon is reachable."""
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=1.5)
            return resp.status_code == 200
        except Exception:
            return False

    def list_models(self) -> List[str]:
        """Returns list of installed local Ollama models."""
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=2.0)
            if resp.status_code == 200:
                data = resp.json()
                return [m["name"] for m in data.get("models", [])]
        except Exception:
            pass
        return []

    def generate(
        self,
        prompt: str,
        system_prompt: str = "You are a strictly grounded, factual scientific assistant. Output only mathematically proven, conservative statements with zero extrapolation.",
        response_json_schema: bool = False,
        temperature: float = 0.0,
        model_override: Optional[str] = None,
    ) -> Tuple[Optional[str], str]:
        target_model = model_override or self.default_model
        available = self.list_models()
        if available and target_model not in available:
            base_prefix = target_model.split(":")[0]
            matched = [m for m in available if m.startswith(base_prefix)]
            if matched:
                target_model = matched[0]
            else:
                target_model = available[0]

        url = f"{self.base_url}/api/chat"
        payload: Dict[str, Any] = {
            "model": target_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            "stream": False,
            "options": {
                "temperature": 0.0,  # Zero temperature for deterministic output
                "top_p": 0.1,
                "seed": 42,
            },
        }
        if response_json_schema:
            payload["format"] = "json"

        try:
            resp = requests.post(url, json=payload, timeout=30)
            if resp.status_code == 200:
                data = resp.json()
                content = data.get("message", {}).get("content", "")
                return content, f"ollama/{target_model}"
            return None, f"Ollama HTTP {resp.status_code}: {resp.text[:200]}"
        except Exception as e:
            return None, f"Ollama error: {str(e)}"


class HybridLLMRouter:
    """Intelligently dispatches analysis tasks between Cloud OpenAI and Local Ollama with strict deterministic temperature."""

    def __init__(self):
        self.openai = OpenAIClient()
        self.ollama = OllamaClient()
        self.routing_strategy = os.getenv("LLM_ROUTING_STRATEGY", "hybrid")

    def get_status(self) -> Dict[str, Any]:
        """Probes and reports status of both cloud and local engines."""
        openai_ok = self.openai.is_available()
        openai_models = self.openai.list_models() if openai_ok else []
        ollama_ok = self.ollama.is_available()
        ollama_models = self.ollama.list_models() if ollama_ok else []
        frontier_set = {
            "gpt-5.6-sol", "gpt-5.6-terra", "gpt-5.6-luna",
            "gpt-5.4-mini", "gpt-5.3-codex", "gpt-5.5", "gpt-5.5-pro",
            "o3", "o3-pro", "gpt-4.1", "gpt-4.1-mini", "gpt-4o", "gpt-4o-mini",
        }
        return {
            "strategy": self.routing_strategy,
            "openai": {
                "available": openai_ok,
                "default_model": self.openai.model,
                "reasoning_model": self.openai.reasoning_model,
                "coding_model": self.openai.coding_model,
                "available_models_count": len(openai_models),
                "featured_models": [m for m in openai_models if m in frontier_set] if openai_models else list(frontier_set)[:6],
            },
            "ollama": {
                "available": ollama_ok,
                "base_url": self.ollama.base_url,
                "installed_models": ollama_models,
                "default_model": self.ollama.default_model,
                "reasoning_model": self.ollama.reasoning_model,
            },
        }

    def generate(
        self,
        task_type: str,
        prompt: Optional[str] = None,
        system_prompt: str = "You are a strictly grounded, factual scientific assistant. Output only mathematically proven, conservative statements with zero extrapolation.",
        response_json_schema: bool = False,
        temperature: float = 0.0,
        user_prompt: Optional[str] = None,
    ) -> Tuple[Optional[str], str]:
        """Routes task to best matching engine with automatic failover and audit logging."""
        import time
        from packages.core.logger import research_logger

        start_time = time.time()
        effective_prompt = prompt or user_prompt or ""
        out: Optional[str] = None
        tag: str = "fallback/rule_based"

        # Force zero temperature across all calls
        clamped_temp = 0.0

        # 1. Select primary engine based on task type
        # Lightweight / fast tasks: 10s summary, section extract, scout briefing
        if task_type in ("summary_10s", "extract_section", "extract_keywords"):
            if self.ollama.is_available():
                out, tag = self.ollama.generate(
                    effective_prompt, system_prompt, response_json_schema, clamped_temp, model_override=self.ollama.default_model
                )

            # Fallback to OpenAI fast model (GPT-5.6 Luna / GPT-5.4 Mini)
            if not out and self.openai.is_available():
                out, tag = self.openai.generate(
                    effective_prompt, system_prompt, response_json_schema, clamped_temp, model_override=self.openai.model
                )

        # Code generation & reproduction blueprints: use GPT-5.3 Codex or local Qwen-Coder
        elif task_type in ("reproduction_blueprint", "generate_code", "pseudocode"):
            if self.openai.is_available() and self.routing_strategy != "ollama_only":
                out, tag = self.openai.generate(
                    effective_prompt, system_prompt, response_json_schema, clamped_temp, model_override=self.openai.coding_model
                )

            if not out and self.ollama.is_available():
                out, tag = self.ollama.generate(
                    effective_prompt, system_prompt, response_json_schema, clamped_temp, model_override="qwen2.5-coder:32b"
                )

        # High-reasoning / deep analysis tasks: 30m deep analysis, 5-dim evaluation, review audit, research gap
        else:
            if self.openai.is_available() and self.routing_strategy != "ollama_only":
                out, tag = self.openai.generate(
                    effective_prompt, system_prompt, response_json_schema, clamped_temp, model_override=self.openai.reasoning_model
                )

            # Fallback to local Ollama reasoning model (DeepSeek-R1)
            if not out and self.ollama.is_available():
                out, tag = self.ollama.generate(
                    effective_prompt, system_prompt, response_json_schema, clamped_temp, model_override=self.ollama.reasoning_model
                )

        elapsed = time.time() - start_time
        status = "SUCCESS" if out else "FALLBACK"

        research_logger.log_llm_call(
            model_name=tag,
            task_type=task_type,
            prompt_snippet=effective_prompt[:80],
            latency_sec=elapsed,
            status=status,
        )

        return out, tag
