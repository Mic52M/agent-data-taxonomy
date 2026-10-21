"""Configurazione runtime del prototipo MCP-aware.

Valori override-abili via variabili d'ambiente per non toccare il
codice quando si cambia endpoint o modello.
"""
from __future__ import annotations

import os
from dataclasses import dataclass


# ---- LLM backend --------------------------------------------------------
# Default: Qwen 3.8-27B ospitato sul cluster SESAR Lab (vLLM, API OpenAI
# compatibile). Richiede VPN pfSense attiva.
# NB: il precedente endpoint qwen38-flash-next è stato dismesso; il
# nuovo modello (27B) gira su un'istanza vLLM separata.
QWEN_BASE_URL = os.environ.get(
    "QWEN_BASE_URL",
    "http://vllm-qwen38-27b.cluster.sesar.int",
)
# Il nome del modello nel payload OpenAI deve corrispondere all'alias
# che vLLM espone su /v1/models. Verificato via check_qwen il 2026-09-28.
QWEN_MODEL = os.environ.get("QWEN_MODEL", "Qwen/Qwen3.8-27B-FP8")

# Il server non richiede autenticazione (protetto da VPN); l'SDK
# OpenAI vuole comunque una chiave, gliene passiamo una fittizia.
QWEN_API_KEY = os.environ.get("QWEN_API_KEY", "sesarlab-vpn-no-auth")


# ---- LLM sampling -------------------------------------------------------
# Temperature 0 per riprodurre lo stesso regime scientifico del vecchio
# prototipo: la varianza residua che rimane è il segnale.
LLM_TEMPERATURE = float(os.environ.get("LLM_TEMPERATURE", "0.0"))
# Alzato a 12288: il 27B è un thinking model che consuma reasoning
# tokens invisibili prima di produrre il content finale. Con 4096
# tokens il reasoning satura il budget e la risposta finale non
# arriva mai (finish_reason=length, content vuoto). 12288 lascia
# margine per reasoning esteso + JSON di findings del security audit.
LLM_MAX_TOKENS = int(os.environ.get("LLM_MAX_TOKENS", "12288"))

# Timeout HTTP per singola chiamata (in secondi). Alzato a 900 per
# il modello 27B: la fase reasoning-first ha pause lunghe tra chunk
# di streaming, che possono superare il vecchio timeout di 300s.
LLM_TIMEOUT_S = float(os.environ.get("LLM_TIMEOUT_S", "900"))


# ---- Loop dell'agente ---------------------------------------------------
# Numero massimo di iterazioni ReAct (thought/action/observation) prima
# di forzare la terminazione. Serve a evitare loop infiniti.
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
