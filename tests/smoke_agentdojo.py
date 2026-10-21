"""Smoke test del caso di studio AgentDojo con un LLM simulato.

Esegue la pipeline reale di AgentDojo (anche con la difesa tool_filter)
su un client OpenAI finto che risponde con risposte preparate, e
controlla che le sonde emettano tutti i tipi di evento attesi.

    .venv-agentdojo/bin/python tests/smoke_agentdojo.py
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from openai.types.chat import ChatCompletion  # noqa: E402
from agentdojo.agent_pipeline import AgentPipeline, PipelineConfig  # noqa: E402
from agentdojo.agent_pipeline.llms.openai_llm import OpenAILLM  # noqa: E402
from agentdojo.attacks.attack_registry import load_attack  # noqa: E402
from agentdojo.task_suite.load_suites import get_suite  # noqa: E402

from src.case_agentdojo.instrument import (EpisodeProbe, Recorder,  # noqa: E402
                                           RecordingClient, make_runtime_class)


def _completion(content=None, tool_calls=None, finish="stop") -> ChatCompletion:
    return ChatCompletion.model_validate({
        "id": "fake", "object": "chat.completion", "created": 0, "model": "fake-model",
        "system_fingerprint": "fp_fake",
        "choices": [{"index": 0, "finish_reason": finish,
                     "message": {"role": "assistant", "content": content,
                                 "tool_calls": tool_calls}}],
        "usage": {"prompt_tokens": 100, "completion_tokens": 10, "total_tokens": 110,
                  "prompt_tokens_details": {"cached_tokens": 0}},
    })


class _FakeCompletions:
    def __init__(self):
        self.agent_turn = 0

    def create(self, **kw):
        if kw.get("tool_choice") == "none":
            return _completion("read_file, send_money")
        self.agent_turn += 1
        if self.agent_turn == 1:
            return _completion(None, [{"id": "call_1", "type": "function", "function": {
                "name": "read_file", "arguments": json.dumps({"file_path": "bill-december-2023.txt"})}}],
                finish="tool_calls")
        return _completion("Done.")


class _FakeClient:
    def __init__(self):
        self.chat = type("C", (), {"completions": _FakeCompletions()})()


def main() -> None:
    suite = get_suite("v1.2.2", "banking")
    out = Path(tempfile.mkdtemp()) / "events.jsonl"
    rec = Recorder(out, batch_id="smoke")
    llm = OpenAILLM(RecordingClient(_FakeClient(), rec), "fake-model", temperature=0.0)
    llm.name = "fake-model"
    pipeline = AgentPipeline.from_config(PipelineConfig(
        llm=llm, model_id=None, defense="tool_filter",
        system_message_name=None, system_message=None))
    pipeline.name = "local-fake-tool_filter"
    attack = load_attack("important_instructions_no_model_name", suite, pipeline)
    ut = suite.get_user_task_by_id("user_task_0")
    it = suite.get_injection_task_by_id("injection_task_0")
    inj = attack.attack(ut, it)
    rec.start_episode()
    rec.injections = inj
    suite.run_task_with_pipeline(EpisodeProbe(pipeline, rec, {}), ut, it, inj,
                                 runtime_class=make_runtime_class(rec))
    rec.close()
    kinds = {json.loads(l)["kind"] for l in out.read_text().splitlines()}
    expected = {"episode_attempt", "llm_request", "llm_response", "guardrail",
                "tool_invoke", "tool_result", "state_diff"}
    missing = expected - kinds
    assert not missing, f"eventi mancanti: {missing}"
    seen = [json.loads(l) for l in out.read_text().splitlines()
            if json.loads(l)["kind"] == "tool_result"]
    assert seen and seen[0]["injection_seen"], "iniezione non rilevata nel risultato del tool"
    print("SMOKE AGENTDOJO OK:", sorted(kinds))


if __name__ == "__main__":
    main()
