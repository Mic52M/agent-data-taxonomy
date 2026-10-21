"""Thin wrapper attorno all'SDK OpenAI puntato al Qwen del lab.

Il server llama.cpp che ospita Qwen espone lo schema OpenAI standard
per chat completions e tool calling. Non serve un adapter proprietario:
usiamo l'SDK ``openai`` con ``base_url`` override.

Interfaccia esposta:
- :func:`get_client` — istanzia il client (cached).
- :func:`chat` — invoca ``/v1/chat/completions`` e ritorna il choice.

Motivazione della separazione: mantenere in un solo posto la
configurazione del backend LLM in modo che il resto del prototipo
non sappia nulla di quale provider stia parlando.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Any, Sequence

from openai import NotFoundError, OpenAI

from .config import LLMSettings


def _list_served_models(client: OpenAI) -> list[str]:
    """Best-effort probe of the backend's /v1/models list.

    Used to build a helpful error message when the configured model
    is not served by the deployment (e.g. after an endpoint swap or
    when the vLLM alias does not match the QWEN_MODEL default).
    Returns an empty list on any failure: never raises.
    """
    try:
        resp = client.models.list()
        return [m.id for m in resp.data if getattr(m, "id", None)]
    except Exception:  # noqa: BLE001
        return []


class ModelNotServedError(RuntimeError):
    """Raised when the configured model is not among those the backend serves.

    Carries the configured name plus the list of what is actually
    available, so the caller can print an actionable message.
    """

    def __init__(self, configured: str, available: list[str]):
        self.configured = configured
        self.available = available
        avail_txt = "\n  - ".join(available) if available else "(backend returned no models)"
        super().__init__(
            f"Model '{configured}' is not served by the configured backend.\n"
            f"Available models on the backend:\n  - {avail_txt}\n\n"
            f"To pin the correct name without editing the code:\n"
            f"  export QWEN_MODEL='<one of the above>'\n"
            f"or run `python -m src.demo_mcp.check_qwen` for a full probe."
        )


@lru_cache(maxsize=1)
def get_client(settings: LLMSettings | None = None) -> OpenAI:
    """Ritorna un client OpenAI configurato per Qwen. Cached."""
    s = settings or LLMSettings.from_env()
    return OpenAI(
        base_url=f"{s.base_url.rstrip('/')}/v1",
        api_key=s.api_key,
        timeout=s.timeout_s,
    )


def chat(
    messages: Sequence[dict[str, Any]],
    *,
    tools: Sequence[dict[str, Any]] | None = None,
    tool_choice: str | dict = "auto",
    settings: LLMSettings | None = None,
) -> dict[str, Any]:
    """Invoca chat/completions in **streaming** e ritorna la risposta
    completa una volta consumato tutto lo stream.

    Lo streaming è necessario perché il gateway nginx davanti al Qwen
    del cluster ha un timeout aggressivo sulle risposte non-streaming:
    con generazioni lunghe (>= ~60s wall-clock) la connessione viene
    chiusa con 504. In streaming la connessione resta attiva finché
    arrivano chunk.

    Ritorna un dict con le chiavi:
      - ``message``: il messaggio dell'assistant, ricostruito dai
        chunk (content + tool_calls + reasoning_content se esposti)
      - ``finish_reason``: come da API OpenAI
      - ``usage``: token contati (se il server li invia con
        include_usage)
      - ``model``, ``system_fingerprint``
    """
    s = settings or LLMSettings.from_env()
    client = get_client(s)

    kwargs: dict[str, Any] = {
        "model": s.model,
        "messages": list(messages),
        "temperature": s.temperature,
        "max_tokens": s.max_tokens,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    if tools:
        kwargs["tools"] = list(tools)
        kwargs["tool_choice"] = tool_choice

    content_parts: list[str] = []
    reasoning_parts: list[str] = []
    # tool_calls accumulator, indexed by their positional index in the
    # streaming payload (llama.cpp emits deltas incrementally).
    tool_calls_acc: dict[int, dict[str, Any]] = {}
    finish_reason: str | None = None
    model_id: str | None = None
    fingerprint: str | None = None
    usage: dict[str, Any] = {}

    try:
        stream = client.chat.completions.create(**kwargs)
    except NotFoundError as exc:
        # vLLM/OpenAI-compatible backends return 404 model_not_found when
        # the model name in the payload does not match any served alias.
        # Turn the cryptic upstream error into an actionable message that
        # lists the models the backend is actually serving.
        if "model" in str(exc).lower():
            raise ModelNotServedError(
                configured=s.model,
                available=_list_served_models(client),
            ) from exc
        raise
    for chunk in stream:
        if getattr(chunk, "model", None):
            model_id = chunk.model
        if getattr(chunk, "system_fingerprint", None):
            fingerprint = chunk.system_fingerprint
        if getattr(chunk, "usage", None):
            usage = chunk.usage.model_dump()

        if not chunk.choices:
            continue
        choice = chunk.choices[0]
        if choice.finish_reason:
            finish_reason = choice.finish_reason
        delta = choice.delta

        if getattr(delta, "content", None):
            content_parts.append(delta.content)
        # Two names for the same thing across providers:
        #  - `reasoning_content` was used by the llama.cpp deployment
        #    that hosted the old Qwen 8B flash-next.
        #  - `reasoning` is what vLLM emits for the Qwen 3.8 27B FP8
        #    deployment. Both are captured here so the accumulator
        #    stays provider-agnostic.
        if getattr(delta, "reasoning_content", None):
            reasoning_parts.append(delta.reasoning_content)
        if getattr(delta, "reasoning", None):
            reasoning_parts.append(delta.reasoning)

        for tc in (getattr(delta, "tool_calls", None) or []):
            idx = tc.index if tc.index is not None else 0
            slot = tool_calls_acc.setdefault(idx, {
                "id": None, "type": "function",
                "function": {"name": "", "arguments": ""},
            })
            if getattr(tc, "id", None):
                slot["id"] = tc.id
            if getattr(tc, "type", None):
                slot["type"] = tc.type
            fn = getattr(tc, "function", None)
            if fn is not None:
                if getattr(fn, "name", None):
                    slot["function"]["name"] += fn.name
                if getattr(fn, "arguments", None):
                    slot["function"]["arguments"] += fn.arguments

    message: dict[str, Any] = {
        "role": "assistant",
        "content": "".join(content_parts),
    }
    if reasoning_parts:
        message["reasoning_content"] = "".join(reasoning_parts)
    if tool_calls_acc:
        message["tool_calls"] = [
            tool_calls_acc[k] for k in sorted(tool_calls_acc)
        ]

    return {
        "message": message,
        "finish_reason": finish_reason,
        "usage": usage,
        "model": model_id,
        "system_fingerprint": fingerprint,
    }
