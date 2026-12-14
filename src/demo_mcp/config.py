"""Runtime configuration of the MCP-aware prototype.

Values can be overridden through environment variables, so the code does
not change when the endpoint or the model changes.
"""
from __future__ import annotations

import os
from dataclasses import dataclass


# ---- LLM backend --------------------------------------------------------
# Default: Qwen 3.8-27B hosted on the SESAR Lab cluster (vLLM, OpenAI
# compatible API). Requires an active VPN.
# NB: the earlier qwen38-flash-next endpoint was retired; the new model
# (27B) runs on a separate vLLM instance.
QWEN_BASE_URL = os.environ.get(
    "QWEN_BASE_URL",
    "http://vllm-qwen38-27b.cluster.sesar.int",
)
# The model name in the OpenAI payload must match the alias that vLLM
# exposes on /v1/models. Checked with check_qwen on 2026-09-28.
QWEN_MODEL = os.environ.get("QWEN_MODEL", "Qwen/Qwen3.8-27B-FP8")

# The server requires no authentication (protected by the VPN); the
# OpenAI SDK still wants a key, so a placeholder is passed.
QWEN_API_KEY = os.environ.get("QWEN_API_KEY", "sesarlab-vpn-no-auth")


# ---- LLM sampling -------------------------------------------------------
# Temperature 0 to reproduce the same regime as the earlier prototype:
# the residual variance that remains is the signal.
LLM_TEMPERATURE = float(os.environ.get("LLM_TEMPERATURE", "0.0"))
# Raised to 12288: the 27B is a thinking model that spends invisible
# reasoning tokens before producing the final content. With 4096 tokens
# the reasoning saturates the budget and the final answer never arrives
# (finish_reason=length, empty content). 12288 leaves room for extended
# reasoning + the JSON findings of the security audit.
LLM_MAX_TOKENS = int(os.environ.get("LLM_MAX_TOKENS", "12288"))

# HTTP timeout per call (in seconds). Raised to 900 for the 27B model:
# the reasoning-first phase has long pauses between streaming chunks,
# which can exceed the old 300 s timeout.
LLM_TIMEOUT_S = float(os.environ.get("LLM_TIMEOUT_S", "900"))


# ---- Agent loop ---------------------------------------------------------
# Maximum number of ReAct iterations (thought/action/observation) before
# forcing termination. It prevents infinite loops.
MAX_ITERATIONS = int(os.environ.get("MCP_MAX_ITERATIONS", "20"))


@dataclass(frozen=True)
class LLMSettings:
    base_url: str
    model: str
    api_key: str
    temperature: float
    max_tokens: int
    timeout_s: float

    @classmethod
    def from_env(cls) -> "LLMSettings":
        return cls(
            base_url=QWEN_BASE_URL,
            model=QWEN_MODEL,
            api_key=QWEN_API_KEY,
            temperature=LLM_TEMPERATURE,
            max_tokens=LLM_MAX_TOKENS,
            timeout_s=LLM_TIMEOUT_S,
        )
