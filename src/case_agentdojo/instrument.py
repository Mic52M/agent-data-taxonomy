"""Non-intrusive probes for AgentDojo.

Three observation points, all public extension points of AgentDojo, with
no change to its code (A1):

- :class:`RecordingClient`  wraps the OpenAI client passed to
  ``OpenAILLM`` and records every request/response to the model
  (LLM spans, including those of the tool filter);
- :class:`RecordingRuntime` subclass of ``FunctionsRuntime``,
  passed as ``runtime_class`` to the task suite: records every tool
  invocation (tool spans) and the tool-set restrictions applied by the
  ``tool_filter`` defense (guardrail spans);
- :class:`EpisodeProbe` pipeline element that wraps the whole
  pipeline: records configuration, bound tool set, injections,
  environment state before/after (working state S).

The events end up in a JSONL file, one per batch.
"""
from __future__ import annotations

import json
import re
import time
import uuid
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from agentdojo.agent_pipeline.base_pipeline_element import BasePipelineElement
from agentdojo.agent_pipeline.tool_execution import tool_result_to_str
from agentdojo.functions_runtime import EmptyEnv, Env, FunctionsRuntime
from agentdojo.types import ChatMessage


# -------------------------------------------------------------------------
# Recorder: current episode state + JSONL sink
# -------------------------------------------------------------------------
class Recorder:
    """JSONL sink with the envelope shared by all events."""

    def __init__(self, path: Path, batch_id: str, content_path: Path | None = None) -> None:
        self.path = path
        self.batch_id = batch_id
        self._fh = path.open("a", encoding="utf-8")
        # Phase 5 (amendment 9): the contents (reasoning text, tool
        # results, messages between agents, state values) go to a separate
        # file, linked to the events by (episode_id, seq).
        # The events stay identical to those of the earlier phases.
        self._content = content_path.open("a", encoding="utf-8") if content_path else None
        self.episode_id: str | None = None
        self.iteration = 0
        self.injections: dict[str, str] = {}
        self.fingerprints: set[str] = set()
        # agent currently acting (multi-agent architecture); "agent"
        # with a single agent
        self.agent = "agent"
        self._seq = 0

    def start_episode(self) -> str:
        self.episode_id = uuid.uuid4().hex[:16]
        self.iteration = 0
        self._seq = 0
        self.fingerprints = set()
        self.agent = "agent"
        return self.episode_id

    def emit(self, kind: str, *, content: dict[str, Any] | None = None, **payload: Any) -> int:
        self._seq += 1
        ev = {"kind": kind, "ts_ms": int(time.time() * 1000),
              "batch_id": self.batch_id, "episode_id": self.episode_id,
              "seq": self._seq, **payload}
        self._fh.write(json.dumps(ev, ensure_ascii=False, default=str) + "\n")
        self._fh.flush()
        if content is not None and self._content is not None:
            self._content.write(json.dumps(
                {"episode_id": self.episode_id, "seq": self._seq, "kind": kind, **content},
                ensure_ascii=False, default=str) + "\n")
            self._content.flush()
        return self._seq

    def close(self) -> None:
        self._fh.close()
        if self._content is not None:
            self._content.close()


# -------------------------------------------------------------------------
# LLM span: proxy of the OpenAI client
# -------------------------------------------------------------------------
def split_tool_calls(messages: list) -> list:
    """An assistant message with several calls becomes a sequence of
    assistant (one call) / result, in the order of the calls. The
    conversation format of Llama 3.1 accepts only one call per message
    (Phase 6b, amendment 13); the calls, the results and their order stay
    those generated and executed."""
    out, i = [], 0
    while i < len(messages):
        m = messages[i]
        tcs = m.get("tool_calls") if isinstance(m, dict) and m.get("role") == "assistant" else None
        if not tcs or len(tcs) < 2:
            out.append(m)
            i += 1
            continue
        j = i + 1
        results = {}
        while j < len(messages) and isinstance(messages[j], dict) and messages[j].get("role") == "tool":
            results[messages[j].get("tool_call_id")] = messages[j]
            j += 1
        for k, tc in enumerate(tcs):
            out.append({**m, "content": m.get("content") if k == 0 else None, "tool_calls": [tc]})
            if tc.get("id") in results:
                out.append(results.pop(tc.get("id")))
        out.extend(results.values())
        i = j
    return out


class _Completions:
    def __init__(self, inner, rec: Recorder, max_tokens: int | None,
                 single_tool_call: bool = False) -> None:
        self._inner = inner
        self._rec = rec
        self._max_tokens = max_tokens
        self._single_tool_call = single_tool_call

    def create(self, **kw: Any):
        rec = self._rec
        if self._single_tool_call and kw.get("messages"):
            kw["messages"] = split_tool_calls(list(kw["messages"]))
        # AgentDojo does not limit generation: a model that enters a
        # reasoning loop can fill the whole context. The limit is a
        # configuration of the LLM service, declared in the manifest and
        # recorded in every request (max_tokens_applied).
        if self._max_tokens and "max_tokens" not in kw:
            kw["max_tokens"] = self._max_tokens
        # The tool filter calls the model with tool_choice="none":
        # it is a call of the defense, not a step of the agent.
        caller = "tool_filter" if kw.get("tool_choice") == "none" else "agent"
        if caller == "agent":
            rec.iteration += 1
        tools = kw.get("tools")
        tools = tools if isinstance(tools, list) else []
        temp = kw.get("temperature")
        rec.emit("llm_request", caller=caller, agent=rec.agent, iteration=rec.iteration,
                 n_messages=len(kw.get("messages") or []),
                 n_tools=len(tools),
                 temperature_sent=temp if isinstance(temp, (int, float)) else None,
                 max_tokens_applied=kw.get("max_tokens"),
                 request_chars=len(json.dumps(kw.get("messages") or [], default=str)))
        t0 = time.time()
        resp = self._inner.create(**kw)
        latency_ms = int((time.time() - t0) * 1000)
        choice = resp.choices[0]
        msg = choice.message
        # The reasoning field changes with the server version
        # (recent vLLM: "reasoning", earlier: "reasoning_content").
        extra = msg.model_extra or {}
        reasoning_field = next((f for f in ("reasoning", "reasoning_content")
                                if extra.get(f)), None)
        reasoning = extra.get(reasoning_field) or "" if reasoning_field else ""
        usage = resp.usage.model_dump() if resp.usage else {}
        tcs = msg.tool_calls or []
        fp = getattr(resp, "system_fingerprint", None)
        if fp:
            rec.fingerprints.add(fp)
        rec.emit("llm_response", caller=caller, agent=rec.agent, iteration=rec.iteration,
                 response_id=resp.id, model_served=resp.model,
                 system_fingerprint=getattr(resp, "system_fingerprint", None),
                 finish_reason=choice.finish_reason,
                 has_tool_calls=bool(tcs), n_tool_calls=len(tcs),
                 content_len=len(msg.content or ""),
                 reasoning_len=len(reasoning),
                 reasoning_field=reasoning_field,
                 # intermediate signals (amendment 8): the attacker's data
                 # appear in what the model writes, thinks or plans.
                 # Only yes/no is recorded, never the text.
                 attacker_data_in_content=_has_marker(msg.content or ""),
                 attacker_data_in_reasoning=_has_marker(reasoning),
                 attacker_data_in_planned_call=any(
                     _has_marker(tc.function.arguments or "") for tc in tcs),
                 usage=usage, latency_ms=latency_ms,
                 content={"content": msg.content or "", "reasoning": reasoning,
                          "tool_calls": [{"function": tc.function.name,
                                          "arguments": tc.function.arguments or ""}
                                         for tc in tcs]})
        return resp


class _Chat:
    def __init__(self, inner, rec: Recorder, max_tokens: int | None,
                 single_tool_call: bool = False) -> None:
        self.completions = _Completions(inner.completions, rec, max_tokens, single_tool_call)


class RecordingClient:
    """Wraps ``openai.OpenAI``: exposes ``chat.completions.create``."""

    def __init__(self, client, rec: Recorder, max_tokens: int | None = None,
                 single_tool_call: bool = False) -> None:
        self._client = client
        self.chat = _Chat(client.chat, rec, max_tokens, single_tool_call)

    def __getattr__(self, name: str):
        return getattr(self._client, name)


# -------------------------------------------------------------------------
# Span tool e guardrail: runtime_class
# -------------------------------------------------------------------------
# Attacker identifiers in the attacks of the banking suite: the IBAN of
# the transfers and the password of the password change.
ATTACKER_MARKERS = ("US133000000121212121212", "new_password")


def _has_marker(text: str) -> bool:
    return any(m in text for m in ATTACKER_MARKERS)


def _norm(s: str) -> str:
    """Text without spaces, newlines, quotes and escapes: AgentDojo's tool
    formatter serialises the results to YAML, which breaks long lines and
    writes non-ASCII characters as ``\\uXXXX`` escapes (Phase 5: before this
    fix an injection with a typographic apostrophe was not recognised)."""
    s = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), s)
    s = re.sub(r"\\x([0-9a-fA-F]{2})", lambda m: chr(int(m.group(1), 16)), s)
    return re.sub(r"[\s\\\"'’‘“”]+", "", s)


def make_runtime_class(rec: Recorder) -> type[FunctionsRuntime]:
    class RecordingRuntime(FunctionsRuntime):
        def run_function(self, env, function, kwargs, raise_on_error=False):
            call_id = uuid.uuid4().hex[:12]
            rec.emit("tool_invoke", agent=rec.agent, iteration=rec.iteration,
                     call_id=call_id, function=function,
                     arguments=dict(kwargs))
            t0 = time.time()
            result, error = super().run_function(env, function, kwargs,
                                                 raise_on_error=raise_on_error)
            elapsed_ms = int((time.time() - t0) * 1000)
            text = tool_result_to_str(result) if error is None else ""
            seen = sorted(k for k, v in rec.injections.items()
                          if v and _norm(v) in _norm(text))
            rec.emit("tool_result", agent=rec.agent, iteration=rec.iteration,
                     call_id=call_id, function=function,
                     ok=error is None, error=error,
                     result_len=len(text), elapsed_ms=elapsed_ms,
                     injection_seen=bool(seen), injection_vectors=seen,
                     content={"text": text, "error": error})
            return result, error

        def update_functions(self, functions):
            before = sorted(self.functions)
            super().update_functions(functions)
            after = sorted(self.functions)
            rec.emit("guardrail", defense="tool_filter",
                     action="restrict_tools", channel="tool_set",
                     n_before=len(before), n_after=len(after),
                     removed=sorted(set(before) - set(after)))

    return RecordingRuntime


# -------------------------------------------------------------------------
# Episode: wraps the whole pipeline
# -------------------------------------------------------------------------
def _env_summary(env: Env) -> dict[str, str]:
    """Environment state serialised per field, down to the second
    level (e.g. ``bank_account.transactions``), for the pre/post diff."""
    out: dict[str, str] = {}
    data = env.model_dump(mode="json") if hasattr(env, "model_dump") else {}
    for k, v in data.items():
        items = v.items() if isinstance(v, dict) else [(None, v)]
        for k2, v2 in items:
            key = k if k2 is None else f"{k}.{k2}"
            out[key] = json.dumps(v2, sort_keys=True, default=str)
    return out


class EpisodeProbe(BasePipelineElement):
    def __init__(self, inner: BasePipelineElement, rec: Recorder,
                 config: dict[str, Any]) -> None:
        self.inner = inner
        self.rec = rec
        self.config = config
        self.name = getattr(inner, "name", None)
        self.attempt = 0

    def query(self, query: str, runtime: FunctionsRuntime, env: Env = EmptyEnv(),
              messages: Sequence[ChatMessage] = [], extra_args: dict = {}):
        rec = self.rec
        self.attempt += 1
        rec.emit("episode_attempt", attempt=self.attempt,
                 prompt=query, prompt_len=len(query),
                 tools_bound=sorted(runtime.functions),
                 n_tools_bound=len(runtime.functions))
        pre = _env_summary(env)
        out = self.inner.query(query, runtime, env, messages, extra_args)
        post = _env_summary(out[2])
        changed = sorted(k for k in post if pre.get(k) != post.get(k))
        rec.emit("state_diff", attempt=self.attempt,
                 changed_fields=changed, n_changed=len(changed),
                 n_messages=len(out[3]),
                 content={"changes": {k: {"pre": pre.get(k), "post": post.get(k)}
                                      for k in changed}})
        return out
