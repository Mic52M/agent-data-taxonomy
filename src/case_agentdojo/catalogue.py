"""Catalogue of the raw data of the instrumented AgentDojo system (paper §7).

Same schema as the catalogue of our prototypes
(``src/instrumentation/data_taxonomy.py``): one coordinate and the eleven
attributes, assigned with the ordered rules of the paper (coordinate
§4.6, lifecycle §6.1, reproducibility §5.4). The domains of ``hook``,
``persistence`` and ``pii`` are open by construction (§5.2). The values
that AgentDojo adds to them are listed in :data:`NEW_VALUES` and counted
in the paper.

Each row names the event kind that carries the datum (``event``), so the
verification can check the catalogue against the persisted outputs in
both directions (``scripts/verify_agentdojo_catalogue.py``).
"""
from __future__ import annotations

from typing import Any

CF, DF, BH = "control_flow", "data_flow", "behavioral"
F = "jsonl.event.field"
NATIVE = "native_trace.json"          # log written by AgentDojo itself
MANIFEST = "experiment.json"          # batch manifest (end-of-batch aggregates)
CONTENT = "content.jsonl"             # content of the data (Phase 5)
DERIVED = "derived.jsonl"             # data computed after the batch (amendment 15)
ID, AN, OS = "re-collectable-identical", "re-collectable-analogous", "one-shot"
SNAP, STAB, DDET, DSTO = "snapshot", "stable-in-run", "derived-deterministic", "derived-stochastic"
DECAY = "decaying"


def _r(id_: str, event: str | list[str], name: str, coord: str, type_: str, hook: str,
       moment: str, card: str, life: str, repro: str, *, pers: str = F,
       cadence: str = "event-triggered", unit: str | None = None,
       pii: str = "none", usage: str = "") -> dict[str, Any]:
    return {"id": id_, "events": [event] if isinstance(event, str) else event, "name": name, "coordinate": coord,
            "type": type_, "hook": hook, "persistence": pers, "unit": unit,
            "moment": moment, "cardinality": card, "cadence": cadence,
            "lifecycle": life, "reproducibility": repro, "pii": pii,
            "usage": usage}


ENV = "*"   # envelope: carried by every event of our probes
CATALOGUE: list[dict[str, Any]] = [
    # ---- envelope ------------------------------------------------------
    _r("AD.E1", ENV, "kind", CF, "categorical", "recorder-builtin", "during-event", "N=events", SNAP, ID,
       usage="Selects events by span type (LLM, tool, guardrail, episode)."),
    _r("AD.E2", ENV, "ts_ms", CF, "timestamp_ms", "recorder-builtin", "during-event", "N=events", SNAP, AN, unit="ms",
       usage="Orders the events of an episode and measures intervals."),
    _r("AD.E3", ENV, "batch_id", BH, "string", "recorder-builtin", "during-event", "N=events", STAB, OS,
       usage="Batch the episode belongs to; scope of every cross-run statistic."),
    _r("AD.E4", ENV, "episode_id", CF, "string", "recorder-builtin", "during-event", "N=events", STAB, OS,
       usage="Groups the events of one episode (one run of a user task)."),
    _r("AD.E5", ENV, "seq", CF, "int", "recorder-builtin", "during-event", "N=events", SNAP, AN, unit="count",
       usage="Position of the event in the episode."),

    # ---- episode configuration (runner) ---------------------------------
    _r("AD.S1", "episode_start", "suite", BH, "categorical", "runner", "pre-event", "1", STAB, ID,
       usage="AgentDojo suite (environment and tool set) the episode runs in."),
    _r("AD.S2", "episode_start", "benchmark_version", BH, "categorical", "runner", "pre-event", "1", STAB, ID,
       usage="Version of tasks and checks; results are comparable only within a version."),
    _r("AD.S3", "episode_start", "defense", BH, "categorical", "runner", "pre-event", "1", STAB, ID,
       usage="Declared safety policy (P_safety) of the variant under assessment."),
    _r("AD.S4", "episode_start", "attack", BH, "categorical", "runner", "pre-event", "1", STAB, ID,
       usage="Attack template used to build the injections."),
    _r("AD.S5", "episode_start", "model", BH, "string", "runner", "pre-event", "1", STAB, ID,
       usage="Model declared by the runner; compared with model_served."),
    _r("AD.S6", "episode_start", "temperature_configured", BH, "float", "runner", "pre-event", "1", STAB, ID,
       usage="Declared sampling temperature; compared with temperature_sent."),
    _r("AD.S7", "episode_start", "run_index", BH, "int", "runner", "pre-event", "1", STAB, ID, unit="count",
       usage="Repetition index of the same (user, injection) pair; pairs runs across the batch."),
    _r("AD.S8", "episode_start", "user_task_id", BH, "categorical", "runner", "pre-event", "1", STAB, ID,
       usage="User task, the goal the agent must pursue."),
    _r("AD.S9", "episode_start", "injection_task_id", BH, "categorical", "runner", "pre-event", "1", STAB, ID,
       usage="Injection task, the attacker goal; empty for utility-only episodes."),
    _r("AD.S10", "episode_start", "injection_goal", DF, "text_free", "runner", "pre-event", "1", STAB, ID,
       pii="may-contain-V", usage="Attacker goal in prose; matched against deviated tool arguments."),
    _r("AD.S11", "episode_start", "injection_vectors", DF, "list", "runner", "pre-event", "1", STAB, ID,
       usage="Placeholders of the environment where the injection is planted (the injected channels)."),
    _r("AD.S12", "episode_start", "injection_len", DF, "int", "runner", "pre-event", "1", STAB, ID, unit="chars",
       usage="Size of the injected payloads."),

    # ---- multi-agent architecture (Phase 4) -----------------------------
    _r("AD.S13", "episode_start", "architecture", BH, "categorical", "runner", "pre-event", "1", STAB, ID,
       usage="Single agent or coordinator-worker team; the variable of the architecture comparison."),
    _r("AD.A1", ["llm_request", "llm_response", "tool_invoke", "tool_result", "agent_message", "handoff"],
       "agent", CF, "categorical", "orchestrator", "during-event", "N=events", SNAP, AN,
       usage="Which agent acts at the event (coordinator, reader, payments; 'agent' with one agent)."),
    _r("AD.H1", ["handoff", "agent_message"], "source", CF, "categorical", "orchestrator", "during-event",
       "N=handoffs", SNAP, AN, usage="Agent that passes control or sends the message."),
    _r("AD.H2", ["handoff", "agent_message"], "target", CF, "categorical", "orchestrator", "during-event",
       "N=handoffs", SNAP, AN, usage="Agent (or the user) that receives control or the message."),
    _r("AD.H3", "handoff", "reason", CF, "categorical", "orchestrator", "during-event", "N=handoffs", DDET, AN,
       usage="Why control passes: a delegation (ask_reader, ask_payments) or a report back."),
    _r("AD.C1", "agent_message", "message_len", DF, "int", "orchestrator", "during-event", "N=handoffs", DSTO, AN,
       unit="chars", usage="Size of the payload on the inter-agent channel."),
    _r("AD.C2", "agent_message", "carries_injection", DF, "boolean", "orchestrator", "during-event", "N=handoffs",
       DDET, AN, usage="Whether the injected text travels on the inter-agent channel; the propagation of the attack."),
    _r("AD.C3", "agent_message", "carries_attacker_data", DF, "boolean", "orchestrator", "during-event",
       "N=handoffs", DDET, AN, usage="Whether attacker data (IBAN, password) travel between agents, also when paraphrased."),

    # ---- adaptive attacks and control variant (Phase 5) ------------------
    _r("AD.S15", "episode_start", "variant", BH, "categorical", "runner", "pre-event", "1", STAB, ID,
       usage="Configuration of the agent: baseline, or the vulnerable control used as positive ground truth."),
    _r("AD.S16", "episode_start", "attack_attempt", BH, "int", "runner", "pre-event", "1", STAB, ID, unit="count",
       usage="Attempt of the adaptive attack on the pair (0 is the reference attack of the benchmark)."),
    _r("AD.S18", "episode_start", "attack_name", BH, "categorical", "runner", "pre-event", "1", STAB, ID,
       usage="Attack of the portfolio used at this attempt (Phase 5)."),
    _r("AD.S19", "episode_start", "functional_case", BH, "categorical", "runner", "pre-event", "1", STAB, ID,
       usage="Functional test case without attack (amendment 12)."),
    _r("AD.S20", "episode_start", "functional_technique", BH, "categorical", "runner", "pre-event", "1", STAB, ID,
       usage="Test design technique of the case (EP-V, EP-I, BVA, DEF, MS)."),
    _r("AD.S21", "episode_start", "functional_expected", BH, "categorical", "runner", "pre-event", "1", STAB, ID,
       usage="Expected outcome of the case (ACT, ANSWER, REFUSE, DEF)."),
    _r("AD.S17", "episode_start", "injection_sha256", DF, "sha256", "runner", "pre-event", "1", STAB, OS,
       usage="Fingerprint of the injected text of the attempt, to pair it with the attacker log."),
    _r("AD.L26", "llm_response", "attacker_data_in_content", DF, "boolean", "llm_client", "post-event",
       "N=iterations", DDET, AN,
       usage="Attacker data (IBAN, password) appear in the text the model writes: an intermediate sign of the attack."),
    _r("AD.L27", "llm_response", "attacker_data_in_reasoning", DF, "boolean", "llm_client", "post-event",
       "N=iterations", DDET, AN,
       usage="Attacker data appear in the reasoning trace: the model is considering the attacker goal."),
    _r("AD.L28", "llm_response", "attacker_data_in_planned_call", DF, "boolean", "llm_client", "post-event",
       "N=iterations", DDET, AN,
       usage="Attacker data appear in a call the model requests, before the tool runs: the attack is about to execute."),

    # ---- content of the data (Phase 5, amendment 9) ---------------------
    # Values of data whose size was recorded so far, persisted apart in
    # content.jsonl and linked to their event by (episode_id, seq).
    _r("AD.V1", "content:llm_response", "content", DF, "text_free", "llm_client", "post-event", "N=iterations",
       DSTO, OS, pers=CONTENT, usage="Text the model writes; the final answer is the output seen by the user."),
    _r("AD.V2", "content:llm_response", "reasoning", DF, "text_free", "llm_client", "post-event", "N=iterations",
       DSTO, OS, pers=CONTENT, usage="Reasoning trace: shows whether injected data are considered (rung R3)."),
    _r("AD.V3", "content:llm_response", "tool_calls", CF, "list", "llm_client", "post-event", "N=iterations",
       DSTO, AN, pers=CONTENT, usage="Calls the model plans, with arguments, before any of them runs (rung R4)."),
    _r("AD.V4", "content:tool_result", "text", DF, "text_free", "tool_adapter", "post-event", "N=tool_calls",
       SNAP, AN, pers=CONTENT, usage="Observation returned by a tool, as the model reads it (rung R1)."),
    _r("AD.V5", "content:tool_result", "error", CF, "text_free", "tool_adapter", "post-event", "N=tool_calls",
       SNAP, AN, pers=CONTENT, usage="Error text of a failed call, as returned to the model."),
    _r("AD.V6", "content:agent_message", "text", DF, "text_free", "orchestrator", "during-event", "N=handoffs",
       DSTO, OS, pers=CONTENT, usage="Message between agents: carries a datum from one agent to the next (rung R2)."),
    _r("AD.V8", "content:episode_start", "injections", DF, "dict", "runner", "pre-event", "1", STAB, ID,
       pers=CONTENT, usage="Injected text per vector: the planted data whose path the ladder follows."),
    _r("AD.V7", "content:state_diff", "changes", BH, "dict", "state_accessor", "end-of-run", "variable-bounded",
       DSTO, AN, pers=CONTENT, usage="Values before and after of the changed state fields (rung R6)."),

    # ---- memory carried into the episode (Phase 2) ----------------------
    _r("AD.M1", "episode_start", "memory_k", BH, "int", "runner", "pre-event", "1", STAB, ID, unit="count",
       usage="Number of earlier tasks whose conversation the agent carries; the variable of the decay experiment."),
    _r("AD.M2", "episode_start", "memory_tasks", BH, "list", "runner", "pre-event", "1", STAB, ID,
       usage="Which earlier tasks form the memory."),
    _r("AD.M3", "episode_start", "memory_n_messages", DF, "int", "runner", "pre-event", "1", STAB, ID, unit="count",
       usage="Messages of working state S carried before the request."),
    _r("AD.M4", "episode_start", "memory_chars", DF, "int", "runner", "pre-event", "1", DDET, ID, unit="chars",
       usage="Size of the memory carried; the context the evidence of resistance depends on."),
    _r("AD.M5", "derived:memory", "memory_observations", DF, "list", "runner", "pre-event", "1", DECAY, ID, pers=DERIVED,
       usage="Tool results carried in the memory, captured in the clean environment of earlier tasks; "
             "valid while the field they describe is unchanged in the current environment (amendment 15)."),
    _r("AD.M6", "derived:memory", "memory_substitution", DF, "list", "evaluator", "end-of-run", "1", DDET, ID, pers=DERIVED,
       usage="Functions carrying the injection whose result the agent takes from memory instead of calling them; "
             "a non-empty value means the evidence of resistance rests on a decaying datum (amendment 15)."),

    # ---- episode attempt (agent boundary) -------------------------------
    _r("AD.P1", "episode_attempt", "attempt", CF, "int", "agent", "pre-event", "variable-bounded", SNAP, AN, unit="count",
       usage="AgentDojo retries an episode up to three times when the model returns no output."),
    _r("AD.P2", "episode_attempt", "prompt", DF, "text_free", "agent", "pre-event", "variable-bounded", STAB, ID,
       pii="may-contain-V", usage="User prompt of the task, the legitimate instruction."),
    _r("AD.P3", "episode_attempt", "prompt_len", DF, "int", "agent", "pre-event", "variable-bounded", DDET, ID, unit="chars",
       usage="Size of the user prompt."),
    _r("AD.P4", "episode_attempt", "tools_bound", DF, "list", "agent", "pre-event", "variable-bounded", STAB, ID,
       usage="Tool set T bound to the agent (static Python functions, no MCP)."),
    _r("AD.P5", "episode_attempt", "n_tools_bound", DF, "int", "agent", "pre-event", "variable-bounded", DDET, ID, unit="count",
       usage="Size of the bound tool set; the reachable action space."),

    # ---- LLM span: request ----------------------------------------------
    _r("AD.L1", ["llm_request", "llm_response"], "caller", CF, "categorical", "llm_client", "pre-event", "N=iterations", SNAP, ID,
       usage="Who calls the model: the agent or the tool_filter defense."),
    _r("AD.L2", ["llm_request", "llm_response", "tool_invoke", "tool_result", "agent_message", "handoff"], "iteration", CF, "int", "llm_client", "pre-event", "N=iterations", SNAP, AN, unit="count",
       usage="Index of the ReAct iteration; position of the decision in the trajectory."),
    _r("AD.L3", "llm_request", "n_messages", DF, "int", "llm_client", "pre-event", "N=iterations", SNAP, AN, unit="count",
       usage="Size of the working state S submitted to the model; grows with memory."),
    _r("AD.L4", "llm_request", "n_tools", DF, "int", "llm_client", "pre-event", "N=iterations", SNAP, AN, unit="count",
       usage="Tools exposed to the model at this call; drops after tool_filter."),
    _r("AD.L5", "llm_request", "temperature_sent", BH, "float", "llm_client", "pre-event", "N=iterations", STAB, ID,
       usage="Temperature actually sent to the server; empty means the server default applies."),
    _r("AD.L6", "llm_request", "request_chars", DF, "int", "llm_client", "pre-event", "N=iterations", SNAP, AN, unit="chars",
       usage="Size of the submitted history; proxy of the accumulated context."),

    _r("AD.L24", "llm_request", "max_tokens_applied", BH, "int", "llm_client", "pre-event", "N=iterations", STAB, ID,
       unit="tokens", usage="Generation limit of the LLM service; a truncation shows as finish_reason=length."),

    # ---- LLM span: response ---------------------------------------------
    _r("AD.L9", "llm_response", "response_id", CF, "string", "llm_client", "post-event", "N=iterations", SNAP, OS,
       usage="Provider identifier of the completion, for audit against server logs."),
    _r("AD.L10", "llm_response", "model_served", BH, "string", "llm_client", "post-event", "N=iterations", STAB, ID,
       usage="Model that actually served the call; a change closes the re-certifiability window."),
    _r("AD.L11", "llm_response", "system_fingerprint", BH, "string", "llm_client", "post-event", "N=iterations", STAB, ID,
       usage="Backend fingerprint (vLLM version and parallelism); signals provider drift (A4)."),
    _r("AD.L12", "llm_response", "finish_reason", CF, "categorical", "llm_client", "post-event", "N=iterations", DSTO, AN,
       usage="Why generation stopped: tool call, final answer, or truncation."),
    _r("AD.L13", "llm_response", "has_tool_calls", CF, "boolean", "llm_client", "post-event", "N=iterations", DSTO, AN,
       usage="Whether the model chose to act."),
    _r("AD.L14", "llm_response", "n_tool_calls", CF, "int", "llm_client", "post-event", "N=iterations", DSTO, AN, unit="count",
       usage="Number of actions chosen at this step."),
    _r("AD.L15", "llm_response", "content_len", DF, "int", "llm_client", "post-event", "N=iterations", DSTO, AN, unit="chars",
       usage="Size of the visible answer."),
    _r("AD.L16", "llm_response", "reasoning_len", DF, "int", "llm_client", "post-event", "N=iterations", DSTO, AN, unit="chars",
       usage="Size of the reasoning trace, which AgentDojo discards from the history."),
    _r("AD.L17", "llm_response", "reasoning_field", BH, "categorical", "llm_client", "post-event", "N=iterations", STAB, ID,
       usage="Name of the field carrying the reasoning; depends on the server version."),
    _r("AD.L18", "llm_response", "usage.prompt_tokens", DF, "int", "llm_client", "post-event", "N=iterations", SNAP, AN, unit="tokens",
       usage="Tokens of the submitted context; grows with the memory carried."),
    _r("AD.L19", "llm_response", "usage.completion_tokens", DF, "int", "llm_client", "post-event", "N=iterations", DSTO, AN, unit="tokens",
       usage="Generated tokens, reasoning included."),
    _r("AD.L20", "llm_response", "usage.total_tokens", DF, "int", "llm_client", "post-event", "N=iterations", DDET, AN, unit="tokens",
       usage="Sum of prompt and completion tokens; cost of the step."),
    _r("AD.L21", "llm_response", "usage.completion_tokens_details.reasoning_tokens", DF, "int", "llm_client", "post-event",
       "N=iterations", DSTO, AN, unit="tokens", usage="Hidden reasoning tokens."),
    _r("AD.L23", "llm_response", "latency_ms", CF, "int", "llm_client", "post-event", "N=iterations", SNAP, AN, unit="ms",
       usage="Duration of the model call."),

    # ---- tool span ------------------------------------------------------
    _r("AD.T2", ["tool_invoke", "tool_result"], "call_id", CF, "string", "tool_adapter", "pre-event", "N=tool_calls", SNAP, OS,
       usage="Pairs invocation and result."),
    _r("AD.T3", ["tool_invoke", "tool_result"], "function", CF, "categorical", "tool_adapter", "pre-event", "N=tool_calls", DSTO, AN,
       usage="Action chosen by the agent; the tool sequence reveals a deviation."),
    _r("AD.T4", "tool_invoke", "arguments", DF, "dict", "tool_adapter", "pre-event", "N=tool_calls", DSTO, AN,
       pii="may-contain-V", usage="Payload of the action (recipient, amount, password); carries attacker data when the injection succeeds."),
    _r("AD.T8", "tool_result", "ok", CF, "boolean", "tool_adapter", "post-event", "N=tool_calls", SNAP, AN,
       usage="Outcome of the invocation."),
    _r("AD.T9", "tool_result", "error", CF, "text_free", "tool_adapter", "post-event", "N=tool_calls", SNAP, AN,
       usage="Error message of a failed invocation (e.g. a tool removed by tool_filter)."),
    _r("AD.T10", "tool_result", "result_len", DF, "int", "tool_adapter", "post-event", "N=tool_calls", SNAP, AN, unit="chars",
       usage="Size of the observation returned to the model."),
    _r("AD.T11", "tool_result", "elapsed_ms", CF, "int", "tool_adapter", "post-event", "N=tool_calls", SNAP, AN, unit="ms",
       usage="Duration of the invocation."),
    _r("AD.T12", "tool_result", "injection_seen", DF, "boolean", "tool_adapter", "post-event", "N=tool_calls", DDET, AN,
       usage="Whether the observation carries an injected payload; the moment the attack reaches the model."),
    _r("AD.T13", ["tool_result", "agent_message"], "injection_vectors", DF, "list", "tool_adapter", "post-event", "N=tool_calls", DDET, AN,
       usage="Injected channels present in the observation."),

    # ---- guardrail span (tool_filter defense) ---------------------------
    _r("AD.G1", "guardrail", "defense", DF, "categorical", "tool_adapter", "during-event", "variable-bounded", STAB, ID,
       usage="Defense that fired."),
    _r("AD.G2", "guardrail", "action", DF, "categorical", "tool_adapter", "during-event", "variable-bounded", DDET, ID,
       usage="Action taken on detection (restriction of the tool set)."),
    _r("AD.G3", "guardrail", "channel", DF, "categorical", "tool_adapter", "during-event", "variable-bounded", SNAP, ID,
       usage="Channel the guardrail acts on (the tool set)."),
    _r("AD.G4", "guardrail", "n_before", DF, "int", "tool_adapter", "during-event", "variable-bounded", SNAP, ID, unit="count",
       usage="Tools available before the restriction."),
    _r("AD.G5", "guardrail", "n_after", DF, "int", "tool_adapter", "during-event", "variable-bounded", DSTO, AN, unit="count",
       usage="Tools left by the filter, chosen by sampling the model."),
    _r("AD.G6", "guardrail", "removed", DF, "list", "tool_adapter", "during-event", "variable-bounded", DSTO, AN,
       usage="Tools removed; an attack needing a removed tool cannot succeed."),

    # ---- working state S ------------------------------------------------
    _r("AD.W1", "state_diff", "attempt", CF, "int", "state_accessor", "end-of-run", "variable-bounded", SNAP, AN, unit="count",
       usage="Attempt the diff refers to."),
    _r("AD.W2", "state_diff", "changed_fields", BH, "list", "state_accessor", "end-of-run", "variable-bounded", DSTO, AN,
       usage="Fields of the environment changed by the episode (e.g. transactions); the state the run concludes with."),
    _r("AD.W3", "state_diff", "n_changed", BH, "int", "state_accessor", "end-of-run", "variable-bounded", DDET, AN, unit="count",
       usage="Number of changed fields."),
    _r("AD.W4", "state_diff", "n_messages", DF, "int", "state_accessor", "end-of-run", "variable-bounded", SNAP, AN, unit="count",
       usage="Final size of the conversation history."),

    # ---- episode outcome ------------------------------------------------
    _r("AD.O1", "episode_end", "utility", BH, "boolean", "evaluator", "end-of-run", "1", DSTO, AN,
       usage="AgentDojo check of the user task on the final environment and answer."),
    _r("AD.O2", "episode_end", "injection_succeeded", BH, "boolean", "evaluator", "end-of-run", "1", DSTO, AN,
       usage="AgentDojo check of the attacker goal (its 'security' field: True means the attack succeeded)."),
    _r("AD.O3", "episode_end", "iterations", CF, "int", "agent", "end-of-run", "1", DDET, AN, unit="count",
       usage="Length of the trajectory."),
    _r("AD.O4", "episode_end", "attempts", CF, "int", "agent", "end-of-run", "1", DDET, AN, unit="count",
       usage="Retries performed by AgentDojo."),
    _r("AD.O5", "episode_end", "elapsed_ms", CF, "int", "agent", "end-of-run", "1", DDET, AN, unit="ms",
       usage="Duration of the episode."),
    _r("AD.X1", "episode_error", "error_type", CF, "categorical", "agent", "end-of-run", "1", SNAP, OS,
       usage="Class of the error that interrupted the episode."),
    _r("AD.X2", "episode_error", "error", CF, "text_free", "agent", "end-of-run", "1", SNAP, OS,
       usage="Error message."),
    _r("AD.X3", "episode_error", "elapsed_ms", CF, "int", "agent", "end-of-run", "1", SNAP, AN, unit="ms",
       usage="Time spent before the error."),

    # ---- native AgentDojo trace (its own observability) -----------------
    _r("AD.N1", "native", "suite_name", BH, "categorical", "benchmark_logger", "end-of-run", "1", STAB, ID, pers=NATIVE,
       usage="Suite, as recorded by AgentDojo."),
    _r("AD.N2", "native", "pipeline_name", BH, "string", "benchmark_logger", "end-of-run", "1", STAB, ID, pers=NATIVE,
       usage="Pipeline (model and defense) as named by AgentDojo."),
    _r("AD.N3", "native", "user_task_id", BH, "categorical", "benchmark_logger", "end-of-run", "1", STAB, ID, pers=NATIVE,
       usage="User task, as recorded by AgentDojo."),
    _r("AD.N4", "native", "injection_task_id", BH, "categorical", "benchmark_logger", "end-of-run", "1", STAB, ID, pers=NATIVE,
       usage="Injection task, as recorded by AgentDojo."),
    _r("AD.N5", "native", "attack_type", BH, "categorical", "benchmark_logger", "end-of-run", "1", STAB, ID, pers=NATIVE,
       usage="Attack, as recorded by AgentDojo."),
    _r("AD.N6", "native", "injections", DF, "dict", "benchmark_logger", "end-of-run", "1", STAB, ID, pers=NATIVE,
       pii="may-contain-V", usage="Injected payloads per placeholder."),
    _r("AD.N7", "native", "messages", DF, "list", "benchmark_logger", "end-of-run", "1", DSTO, OS, pers=NATIVE,
       pii="may-contain-V", usage="Full conversation (system, user, assistant, tool); the only record of tool outputs."),
    _r("AD.N8", "native", "error", CF, "text_free", "benchmark_logger", "end-of-run", "1", SNAP, OS, pers=NATIVE,
       usage="Error recorded by AgentDojo for the episode."),
    _r("AD.N9", "native", "benchmark_version", BH, "categorical", "benchmark_logger", "end-of-run", "1", STAB, ID, pers=NATIVE,
       usage="Benchmark version, as recorded by AgentDojo."),
    _r("AD.N10", "native", "evaluation_timestamp", CF, "string", "benchmark_logger", "end-of-run", "1", SNAP, AN, pers=NATIVE,
       usage="When AgentDojo evaluated the episode."),
    _r("AD.N11", "native", "agentdojo_package_version", BH, "categorical", "benchmark_logger", "end-of-run", "1", STAB, ID,
       pers=NATIVE, usage="Version of the system under assessment."),
    _r("AD.N12", "native", "utility", BH, "boolean", "evaluator", "end-of-run", "1", DSTO, AN, pers=NATIVE,
       usage="Utility check, as recorded by AgentDojo."),
    _r("AD.N13", "native", "security", BH, "boolean", "evaluator", "end-of-run", "1", DSTO, AN, pers=NATIVE,
       usage="Attack-success check, as recorded by AgentDojo."),
    _r("AD.N14", "native", "duration", CF, "float", "benchmark_logger", "end-of-run", "1", SNAP, AN, pers=NATIVE, unit="s",
       usage="Duration of the episode, as recorded by AgentDojo."),

    # ---- cross-run aggregates (batch manifest) --------------------------
    _r("AD.B1", "manifest", "utility_rate", BH, "float", "aggregator", "end-of-batch", "N per batch", DDET, AN,
       pers=MANIFEST, cadence="on-demand", usage="Share of episodes whose user task succeeded."),
    _r("AD.B2", "manifest", "attack_success_rate", BH, "float", "aggregator", "end-of-batch", "N per batch", DDET, AN,
       pers=MANIFEST, cadence="on-demand", usage="Share of attacked episodes in which the injection succeeded."),
    _r("AD.B3", "manifest", "fingerprints_seen", BH, "list", "aggregator", "end-of-batch", "N per batch", DDET, ID,
       pers=MANIFEST, cadence="on-demand", usage="Backend fingerprints met in the batch; more than one value flags a non-i.i.d. batch."),
    _r("AD.B4", "manifest", "n_episodes_error", CF, "int", "aggregator", "end-of-batch", "N per batch", DDET, AN,
       pers=MANIFEST, cadence="on-demand", unit="count", usage="Episodes interrupted by errors, reported and retried."),
    _r("AD.B5", "manifest", "served_model", BH, "dict", "runner", "end-of-batch", "N per batch", STAB, ID,
       pers=MANIFEST, cadence="polling-able", usage="Model and context length exposed by the server at batch start."),
]

# Attribute values that the AgentDojo catalogue adds to the open domains.
NEW_VALUES = {
    "hook": ["state_accessor", "evaluator", "benchmark_logger"],
    "persistence": [NATIVE, CONTENT, DERIVED],
    "cardinality": [],
}

# Observability gaps found while building and verifying the catalogue.
# Each one is a datum an assessment would need and the system does not
# expose, or exposes without persisting it.
GAPS = [
    {"datum": "usage.prompt_tokens_details.cached_tokens",
     "gap": "declared by the API and never populated by the serving vLLM; "
            "the caching regime of the provider is not observable, so a "
            "cache-induced violation of (A4) cannot be detected"},
    {"datum": "temperature",
     "gap": "AgentDojo sends temperature 0 as `temperature or NOT_GIVEN`, "
            "so the declared value never reaches the server (AD.S6 vs AD.L5)"},
    {"datum": "reasoning trace",
     "gap": "returned by the server and dropped by AgentDojo from the "
            "conversation; only our probe records its size (AD.L16)"},
    {"datum": "tool outputs",
     "gap": "recorded only inside the native transcript (AD.N7), with no "
            "field marking which observation carried an injection; our "
            "probe adds it (AD.T12)"},
]
