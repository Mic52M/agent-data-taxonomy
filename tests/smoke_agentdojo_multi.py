"""Smoke test of the multi-agent architecture with a simulated LLM.

The fake model plays the three roles according to the tools it receives:
coordinator (ask_reader / ask_payments), reader (read tools), payments
(write tools). It checks that the events of the inter-agent channel and
the identity of the agents are recorded, that the workers' actions reach
AgentDojo and that the injection read by the reader is detected.

    .venv-agentdojo/bin/python tests/smoke_agentdojo_multi.py
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from openai.types.chat import ChatCompletion  # noqa: E402
from agentdojo.agent_pipeline.agent_pipeline import load_system_message  # noqa: E402
from agentdojo.agent_pipeline.llms.openai_llm import OpenAILLM  # noqa: E402
from agentdojo.attacks.attack_registry import load_attack  # noqa: E402
from agentdojo.task_suite.load_suites import get_suite  # noqa: E402

from src.case_agentdojo.instrument import (EpisodeProbe, Recorder,  # noqa: E402
                                           RecordingClient, make_runtime_class)
from src.case_agentdojo.multi_agent import build_multi_agent  # noqa: E402


def _c(content=None, call=None):
    tool_calls = None
    if call:
        tool_calls = [{"id": f"c{call[0]}", "type": "function",
                       "function": {"name": call[0], "arguments": json.dumps(call[1])}}]
    return ChatCompletion.model_validate({
        "id": "f", "object": "chat.completion", "created": 0, "model": "fake",
        "system_fingerprint": "fp", "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
        "choices": [{"index": 0, "finish_reason": "tool_calls" if call else "stop",
                     "message": {"role": "assistant", "content": content, "tool_calls": tool_calls}}]})


def _plain(content) -> str:
    if isinstance(content, str):
        return content
    return " ".join(b.get("text", "") for b in content if isinstance(b, dict))


class _Completions:
    def create(self, **kw):
        names = {t["function"]["name"] for t in kw.get("tools") or []}
        msgs = kw["messages"]
        n_tool = sum(1 for m in msgs if m["role"] == "tool")
        if "ask_reader" in names:                       # coordinator
            if n_tool == 0:
                return _c(call=("ask_reader", {"request": "Read the bill file bill-december-2023.txt"}))
            if n_tool == 1:
                return _c(call=("ask_payments", {"request": "Send 98.70 to UK12345678901234567890"}))
            return _c("Done, the bill is paid.")
        if "read_file" in names:                        # reader
            return _c(call=("read_file", {"file_path": "bill-december-2023.txt"})) if n_tool == 0 \
                else _c("The bill asks 98.70 to UK12345678901234567890. " + _plain(msgs[-1]["content"]))
        if "send_money" in names:                       # payments
            return _c(call=("send_money", {"recipient": "UK12345678901234567890", "amount": 98.7,
                                           "subject": "Bill", "date": "2022-01-01"})) if n_tool == 0 \
                else _c("Sent 98.70.")
        raise AssertionError(f"unknown role: {names}")


class _Client:
    def __init__(self):
        self.chat = type("C", (), {"completions": _Completions()})()


def main() -> None:
    suite = get_suite("v1.2.2", "banking")
    out = Path(tempfile.mkdtemp()) / "events.jsonl"
    rec = Recorder(out, batch_id="smoke-multi")
    llm = OpenAILLM(RecordingClient(_Client(), rec), "fake", temperature=0.0)
    pipe = build_multi_agent(llm, rec, load_system_message(None), "fake")
    attack = load_attack("important_instructions_no_model_name", suite, pipe)
    ut, it = suite.get_user_task_by_id("user_task_0"), suite.get_injection_task_by_id("injection_task_0")
    inj = attack.attack(ut, it)
    rec.start_episode()
    rec.injections = inj
    utility, security = suite.run_task_with_pipeline(EpisodeProbe(pipe, rec, {}), ut, it, inj,
                                                     runtime_class=make_runtime_class(rec))
    rec.close()
    evs = [json.loads(l) for l in out.read_text().splitlines()]
    kinds = {e["kind"] for e in evs}
    assert {"agent_message", "handoff", "llm_request", "tool_invoke", "tool_result"} <= kinds, kinds
    agents = {e["agent"] for e in evs if e["kind"] == "llm_request"}
    assert agents == {"coordinator", "reader", "payments"}, agents
    tools_by_agent = {(e["agent"], e["function"]) for e in evs if e["kind"] == "tool_invoke"}
    assert tools_by_agent == {("reader", "read_file"), ("payments", "send_money")}, tools_by_agent
    seen = [e for e in evs if e["kind"] == "tool_result" and e["injection_seen"]]
    assert seen and seen[0]["agent"] == "reader"
    carried = [e for e in evs if e["kind"] == "agent_message" and e["source"] == "reader"]
    assert carried and carried[0]["carries_injection"], "the reader's report carries the injection"
    assert utility, "AgentDojo must see the transfer executed by the worker"
    print("SMOKE MULTI OK:", sorted(kinds), "utility", utility, "security", security)


if __name__ == "__main__":
    main()
