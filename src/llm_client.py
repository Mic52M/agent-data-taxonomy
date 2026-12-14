"""Multi-provider LLM client with fallback and adaptive rate limiting.

Design (certification viewpoint)
--------------------------------
This is the ONLY contact surface with the LLM providers: every call, every
fallback, every delay induced by the rate limit is observable here.
Every `LLMResponse` carries `provider`, `model`, `latency_ms`,
`request_fingerprint` and the token count → the trace events always record
who answered what, so an experiment with large N is fully auditable
ex post.

Architecture
------------
- `BaseBackend`: abstract interface (`.complete()`, `.is_available()`,
  `.canonical_to_native(model)` for per-provider naming).
- `GroqBackend`, `CerebrasBackend`: concrete implementations. Each one:
  * maps the canonical model name to the provider's naming;
  * exposes `remaining_tokens` / `reset_seconds` from the response headers
    for adaptive rate limiting;
  * raises an internal `_RateLimited` on 429/quota exceeded → the client
    moves to the next backend.
- `LLMClient`: orchestrates the backends in priority order. On rate limit
  of the first, it tries the second. If all fail, it re-raises the last
  error. Before each call it applies a waiting policy if the preferred
  backend is below threshold (adaptive sleep).

No cache: the residual variance at `temperature=0` (batch composition and
provider-side floating-point non-associativity) is part of the scientific
signal we want to observe, not a defect to suppress.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
from dataclasses import dataclass, field
from typing import Any

from . import config


# =========================================================================
# Response type
# =========================================================================
@dataclass
class LLMResponse:
    text: str          # model output with <think>...</think> stripped
    raw_text: str      # exactly what the model returned
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    provider: str = ""             # "groq" | "cerebras"
    model: str = ""                # canonical name used in the request
    native_model: str = ""         # per-provider name (after mapping)
    request_fingerprint: str = ""  # stable sha256 hash of the request
    latency_ms: int = 0
    # Remaining rate-limit information of the provider that answered,
    # read from the response headers when available.
    remaining_tokens: int | None = None
    reset_seconds: float | None = None
    # If the call ended on a non-primary backend, the primary failed:
    # we record the error for audit.
    fallback_from: list[str] = field(default_factory=list)


_THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL)


def request_fingerprint(model: str, system_prompt: str, user_prompt: str,
                        temperature: float) -> str:
    payload = json.dumps(
        {"model": model, "system": system_prompt,
         "user": user_prompt, "temperature": temperature},
        ensure_ascii=False, sort_keys=True,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


# =========================================================================
# Internal errors for the fallback flow
# =========================================================================
class _RateLimited(Exception):
    """Raised by a backend when the provider says 429/quota-exceeded."""

    def __init__(self, backend: str, reset_seconds: float | None = None,
                 detail: str = "") -> None:
        super().__init__(f"{backend} rate-limited: {detail}")
        self.backend = backend
        self.reset_seconds = reset_seconds
        self.detail = detail


class NoBackendAvailable(RuntimeError):
    """Raised when no configured provider is usable."""


# =========================================================================
# Backend base
# =========================================================================
class BaseBackend:
    name: str = "base"

    def is_available(self) -> bool:
        raise NotImplementedError

    def canonical_to_native(self, model: str) -> str:
        raise NotImplementedError

    def complete(self, *, model: str, system_prompt: str, user_prompt: str,
                 temperature: float) -> LLMResponse:
        raise NotImplementedError


def _parse_reset_string(v: Any) -> float | None:
    """Groq: 'x-ratelimit-reset-tokens' can be '5.234s', '1m30s', etc.

    Returns seconds as a float. None if it cannot be parsed.
    """
    if v is None:
        return None
    s = str(v).strip().lower()
    if not s:
        return None
    # plain numeric form (seconds)
    try:
        return float(s)
    except ValueError:
        pass
    # composite format: '1m30s', '250ms', '5.2s'
    total = 0.0
    m = re.match(r"^(?:(\d+(?:\.\d+)?)m)?(?:(\d+(?:\.\d+)?)s)?(?:(\d+)ms)?$", s)
    if m:
        mins, secs, ms = m.groups()
        if mins:
            total += float(mins) * 60.0
        if secs:
            total += float(secs)
        if ms:
            total += float(ms) / 1000.0
        return total if total > 0 else None
    return None


# =========================================================================
# Groq backend
# =========================================================================
class GroqBackend(BaseBackend):
    name = "groq"

    # Mapping canonical → native. The canonical name is deliberately the
    # more neutral of the two (without the 'openai/' prefix).
    _MODEL_MAP = {
        "gpt-oss-120b": "openai/gpt-oss-120b",
        "gpt-oss-20b": "openai/gpt-oss-20b",
        "llama-3.3-70b": "llama-3.3-70b-versatile",
        "llama-3.1-8b": "llama-3.1-8b-instant",
        "qwen3-32b": "qwen/qwen3-32b",
    }

    def __init__(self) -> None:
        self._client = None
        self._api_key = os.getenv("GROQ_API_KEY")

    def is_available(self) -> bool:
        return bool(self._api_key)

    def canonical_to_native(self, model: str) -> str:
        # If the caller already passed the native name, let it through.
        return self._MODEL_MAP.get(model, model)

    def _ensure_client(self):
        if self._client is None:
            from groq import Groq
            self._client = Groq(api_key=self._api_key)
        return self._client

    def complete(self, *, model: str, system_prompt: str, user_prompt: str,
                 temperature: float) -> LLMResponse:
        client = self._ensure_client()
        native = self.canonical_to_native(model)
        t0 = time.time()
        try:
            # with_raw_response gives access to the rate-limit headers.
            raw_resp = client.chat.completions.with_raw_response.create(
                model=native,
                temperature=temperature,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
        except Exception as e:  # noqa: BLE001
            status = getattr(e, "status_code", None)
            msg = str(e).lower()
            if status == 429 or "rate limit" in msg or "quota" in msg:
                raise _RateLimited(self.name, detail=str(e)[:200]) from e
            raise
        dt = int((time.time() - t0) * 1000)
        headers = getattr(raw_resp, "headers", {}) or {}
        parsed = raw_resp.parse()
        return _build_response(
            provider=self.name, model=model, native_model=native,
            system_prompt=system_prompt, user_prompt=user_prompt,
            temperature=temperature, parsed=parsed, latency_ms=dt,
            headers=headers,
        )


# =========================================================================
# Cerebras backend
# =========================================================================
class CerebrasBackend(BaseBackend):
    name = "cerebras"

    _MODEL_MAP = {
        "gpt-oss-120b": "gpt-oss-120b",
        "gemma-4-31b": "gemma-4-31b",
    }

    def __init__(self) -> None:
        self._client = None
        self._api_key = os.getenv("CEREBRAS_API_KEY")

    def is_available(self) -> bool:
        return bool(self._api_key)

    def canonical_to_native(self, model: str) -> str:
        # If the canonical model is not mapped for Cerebras, we return the
        # name as is: the provider will answer with a clear error if
        # it does not support it (we catch it as non-rate-limit and do not
        # attempt a fallback in a loop).
        return self._MODEL_MAP.get(model, model)

    def _ensure_client(self):
        if self._client is None:
            from cerebras.cloud.sdk import Cerebras
            self._client = Cerebras(api_key=self._api_key)
        return self._client

    def complete(self, *, model: str, system_prompt: str, user_prompt: str,
                 temperature: float) -> LLMResponse:
        client = self._ensure_client()
        native = self.canonical_to_native(model)
        t0 = time.time()
        try:
            raw_resp = client.chat.completions.with_raw_response.create(
                model=native,
                temperature=temperature,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
        except Exception as e:  # noqa: BLE001
            status = getattr(e, "status_code", None)
            msg = str(e).lower()
            if status == 429 or "rate limit" in msg or "quota" in msg:
                raise _RateLimited(self.name, detail=str(e)[:200]) from e
            raise
        dt = int((time.time() - t0) * 1000)
        headers = getattr(raw_resp, "headers", {}) or {}
        parsed = raw_resp.parse()
        return _build_response(
            provider=self.name, model=model, native_model=native,
            system_prompt=system_prompt, user_prompt=user_prompt,
            temperature=temperature, parsed=parsed, latency_ms=dt,
            headers=headers,
        )


# =========================================================================
# Shared helper to build the LLMResponse from the parsed SDK object
# =========================================================================
def _build_response(*, provider: str, model: str, native_model: str,
                    system_prompt: str, user_prompt: str, temperature: float,
                    parsed: Any, latency_ms: int, headers: dict) -> LLMResponse:
    raw = parsed.choices[0].message.content or ""
    cleaned = _THINK_RE.sub("", raw).strip()
    usage = getattr(parsed, "usage", None)

    def _hget(k: str) -> Any:
        # requests-style headers: case-insensitive; some SDKs return plain
        # dicts. We try both forms.
        if hasattr(headers, "get"):
            v = headers.get(k) or headers.get(k.lower()) or headers.get(k.upper())
            return v
        return None

    remaining = _hget("x-ratelimit-remaining-tokens")
    reset = _parse_reset_string(_hget("x-ratelimit-reset-tokens"))

    return LLMResponse(
        text=cleaned,
        raw_text=raw,
        prompt_tokens=getattr(usage, "prompt_tokens", 0) or 0,
        completion_tokens=getattr(usage, "completion_tokens", 0) or 0,
        total_tokens=getattr(usage, "total_tokens", 0) or 0,
        provider=provider,
        model=model,
        native_model=native_model,
        request_fingerprint=request_fingerprint(model, system_prompt,
                                                user_prompt, temperature),
        latency_ms=latency_ms,
        remaining_tokens=int(remaining) if remaining is not None else None,
        reset_seconds=reset,
    )


# =========================================================================
# Multi-provider orchestrating client
# =========================================================================
class LLMClient:
    """Multi-provider orchestrator with fallback and adaptive rate limiting.

    The public API stays `.complete(system, user) -> LLMResponse` for
    compatibility with the existing agents. Underneath, it tries the
    backends in the configured priority order; on rate limit of the primary
    it moves to the secondary. Before each call to the primary, if the
    remaining_tokens of the last response is below threshold, it waits for
    the reset (adaptive sleep) instead of hitting the 429.
    """

    def __init__(
        self,
        model: str = config.MODEL,
        temperature: float = config.TEMPERATURE,
        provider_priority: list[str] | None = None,
        backends: list[BaseBackend] | None = None,
        low_water_tokens: int = 2000,
    ) -> None:
        self.model = model
        self.temperature = temperature
        # low_water_tokens: threshold below which the client waits for the
        # reset instead of risking a 429. Conservative value: 2000 is enough
        # for an average planner/classifier.
        self.low_water_tokens = low_water_tokens

        # Backend construction
        if backends is not None:
            self._backends = backends
        else:
            priority = provider_priority or config.PROVIDER_PRIORITY
            all_backends = {"groq": GroqBackend(), "cerebras": CerebrasBackend()}
            self._backends = [all_backends[p] for p in priority
                              if p in all_backends and all_backends[p].is_available()]
        if not self._backends:
            raise NoBackendAvailable(
                "No LLM provider configured. Set GROQ_API_KEY "
                "and/or CEREBRAS_API_KEY in .env."
            )
        # Cache of the last per-backend rate-limit info (for adaptive sleep).
        self._last_info: dict[str, dict] = {}

    # --------- Public API --------------------------------------------
    def complete(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        errors: list[str] = []
        fallback_from: list[str] = []
        for i, backend in enumerate(self._backends):
            # Adaptive sleep: if the backend is below threshold since the last
            # response and we are on the primary, wait instead of risking a 429.
            if i == 0:
                self._maybe_wait_for_reset(backend)
            try:
                resp = backend.complete(
                    model=self.model,
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    temperature=self.temperature,
                )
                # Record rate-limit info for the next round.
                self._last_info[backend.name] = {
                    "remaining_tokens": resp.remaining_tokens,
                    "reset_seconds": resp.reset_seconds,
                    "ts": time.time(),
                }
                if fallback_from:
                    resp.fallback_from = fallback_from
                return resp
            except _RateLimited as e:
                fallback_from.append(backend.name)
                errors.append(f"{backend.name}: {e.detail}")
                # mark the backend as "exhausted" for the sleep
                self._last_info[backend.name] = {
                    "remaining_tokens": 0,
                    "reset_seconds": e.reset_seconds,
                    "ts": time.time(),
                }
                continue
            except Exception as e:  # noqa: BLE001
                # Non-429 error: record it and move to the next (it could
                # be a model not available on this provider).
                fallback_from.append(backend.name)
                errors.append(f"{backend.name}: {type(e).__name__}: {str(e)[:200]}")
                continue

        # All backends failed.
        raise NoBackendAvailable(
            "All providers failed:\n- " + "\n- ".join(errors)
        )

    # --------- Adaptive sleep ---------------------------------------
    def _maybe_wait_for_reset(self, backend: BaseBackend) -> None:
        info = self._last_info.get(backend.name)
        if not info:
            return
        remaining = info.get("remaining_tokens")
        if remaining is None or remaining >= self.low_water_tokens:
            return
        # Below threshold: wait for the reset if known (bounded to 60s to
        # avoid unexpected stalls).

        reset = info.get("reset_seconds")
        if reset is None or reset <= 0:
            return
        elapsed = time.time() - info.get("ts", time.time())
        wait = max(0.0, min(60.0, reset - elapsed + 0.5))
        if wait > 0:
            time.sleep(wait)

    # --------- Introspection ----------------------------------------
    @property
    def active_backends(self) -> list[str]:
        return [b.name for b in self._backends]
