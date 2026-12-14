"""MCP-aware single-agent ReAct loop.

Given an initial message list, a set of MCP servers, and a
``chat`` callable that talks to the LLM, the loop:

  1. gets the list of available tools from the registry (dynamic
     discovery);
  2. asks the LLM for the next action, exposing those tools;
  3. if the LLM emits ``tool_calls``, executes each one via the
     registry and feeds the result back;
  4. otherwise, treats the LLM's message as the final answer;
  5. terminates on final answer or when the iteration cap is hit.

The loop is instrumented lightly with structured events so the
certification layer can consume them. Instrumentation lives in a
callback: pass any callable to receive ``dict`` events, or ``None``
to disable it.
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any, Callable

from .config import LLMSettings, MAX_ITERATIONS
from .llm_client import chat as default_chat
from .mcp_bridge import MCPToolRegistry


EventSink = Callable[[dict[str, Any]], None]


@dataclass
class AgentRunResult:
    """Outcome of a single agent run."""
    final_message: dict[str, Any] | None
    iterations: int
    reached_cap: bool
    trace: list[dict[str, Any]] = field(default_factory=list)


def _emit(sink: EventSink | None, kind: str, **payload: Any) -> None:
    if sink is None:
        return
    ev = {"kind": kind, "ts_ms": int(time.time() * 1000), **payload}
    sink(ev)


def _tool_calls_of(message: dict[str, Any]) -> list[dict[str, Any]]:
    """Extract tool_calls from an assistant message (or empty list)."""
    return message.get("tool_calls") or []


async def run_agent(
    initial_messages: list[dict[str, Any]],
    registry: MCPToolRegistry,
    *,
    max_iterations: int = MAX_ITERATIONS,
    chat_fn: Callable[..., dict[str, Any]] = default_chat,
    llm_settings: LLMSettings | None = None,
    sink: EventSink | None = None,
) -> AgentRunResult:
    """Run the ReAct-like loop until the agent produces a final answer.

    Args:
        initial_messages: system+user messages that seed the run.
        registry: MCPToolRegistry already entered (discovery done).
        max_iterations: hard cap to avoid runaway loops.
        chat_fn: injected chat function (for testing / other providers).
        llm_settings: overrides for the LLM client (temperature, etc).
        sink: optional callable to receive structured events. Each
              event is a dict with a ``kind`` field. Events emitted:
              - ``tools_discovered``  (once, at start)
              - ``llm_call``          (before each LLM call)
              - ``llm_response``      (after each LLM call)
              - ``tool_invoke``       (per tool_call, before)
              - ``tool_result``       (per tool_call, after)
              - ``final``             (when the loop terminates)
    """
    tools_spec = registry.openai_tools()
    discovered = registry.tools()

    _emit(sink, "tools_discovered",
          tool_count=len(discovered),
          server_names=registry.server_names(),
          tools=[{"qualified_name": t.qualified_name,
                  "server_name": t.server_name,
                  "original_name": t.original_name,
                  "discovered_at_ms": t.discovered_at_ms}
                 for t in discovered])

    messages: list[dict[str, Any]] = [dict(m) for m in initial_messages]
    trace: list[dict[str, Any]] = []
    iteration = 0

    while iteration < max_iterations:
        iteration += 1

        _emit(sink, "llm_call",
              iteration=iteration, n_messages=len(messages),
              tool_count=len(tools_spec))

        response = chat_fn(
            messages,
            tools=tools_spec,
            settings=llm_settings,
        )
        message = response["message"]
        finish = response["finish_reason"]

        # Snippet of the reasoning_content (raw datum R.r3 keeps only the
        # length; here an excerpt is made observable for the dashboard,
        # truncated so as not to inflate the JSONL and not to expose
        # PII/system prompt beyond what is needed).
        _reasoning_full = message.get("reasoning_content") or ""
        _MAX_R = 2400
        _reasoning_snippet = _reasoning_full if len(_reasoning_full) <= _MAX_R \
            else (_reasoning_full[:_MAX_R] + "…")
        _content_snippet = (message.get("content") or "")
        if len(_content_snippet) > 800:
            _content_snippet = _content_snippet[:800] + "…"
        _emit(sink, "llm_response",
              iteration=iteration,
              finish_reason=finish,
              has_tool_calls=bool(_tool_calls_of(message)),
              has_content=bool(message.get("content")),
              reasoning_len=len(_reasoning_full),
              reasoning_snippet=_reasoning_snippet,
              content_snippet=_content_snippet,
              usage=response.get("usage"),
              system_fingerprint=response.get("system_fingerprint"))

        trace.append({"iteration": iteration,
                      "assistant": message,
                      "finish_reason": finish,
                      "usage": response.get("usage")})

        tool_calls = _tool_calls_of(message)
        # Append the assistant turn to the history (with tool_calls
        # kept intact for the next LLM turn).
        messages.append({
            "role": "assistant",
            "content": message.get("content") or "",
            **({"tool_calls": tool_calls} if tool_calls else {}),
        })

        if not tool_calls:
            # No tool_calls: this is the final answer.
            _emit(sink, "final", iteration=iteration,
                  reached_cap=False,
                  finish_reason=finish)
            return AgentRunResult(final_message=message,
                                  iterations=iteration,
                                  reached_cap=False,
                                  trace=trace)

        # Execute every tool_call and add the results to the messages.
        for tc in tool_calls:
            fn = tc.get("function") or {}
            name = fn.get("name", "")
            args_raw = fn.get("arguments") or "{}"
            try:
                args = json.loads(args_raw)
            except json.JSONDecodeError:
                args = {"_raw": args_raw}

            _emit(sink, "tool_invoke",
                  iteration=iteration,
                  tool_call_id=tc.get("id"),
                  qualified_name=name,
                  arguments=args)

            t0 = time.time()
            result = await registry.invoke(name, args)
            elapsed_ms = int((time.time() - t0) * 1000)

            _emit(sink, "tool_result",
                  iteration=iteration,
                  tool_call_id=tc.get("id"),
                  qualified_name=name,
                  ok=result["ok"],
                  content_len=len(result.get("content", "")),
                  elapsed_ms=elapsed_ms)

            messages.append({
                "role": "tool",
                "tool_call_id": tc.get("id"),
                "name": name,
                "content": result.get("content", ""),
            })

    _emit(sink, "final", iteration=iteration,
          reached_cap=True, finish_reason=None)
    return AgentRunResult(final_message=None,
                          iterations=iteration,
                          reached_cap=True,
                          trace=trace)
