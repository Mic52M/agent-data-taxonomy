"""Taxonomy of the elementary raw data collected by the framework.

Single source of truth for the taxonomic matrix of the paper. Each entry is
a RAW DATUM (an elementary field of the payload of an event), NOT an
aggregated metric.

The attributes follow the schema of the paper:
  name · type · hook · moment · cardinality · lifecycle · reproducibility
  · cadence · persistence · pii · unit

Closed domains of the attributes (documented for dashboard inspection):
"""

from __future__ import annotations

from typing import Any

# =========================================================================
# Closed domains of the attributes (exposed to the dashboard for filters).
# =========================================================================
DOMAINS: dict[str, list[str]] = {
    "macro": ["common", "control_flow", "data_flow", "behavioral", "guardrail",
              "mcp_discovery", "mcp_invocation", "reasoning_trace"],
    "coordinate": ["control_flow", "data_flow", "behavioral"],
    "type": [
        "string", "int", "float", "timestamp_ms", "boolean",
        "list", "dict", "categorical", "text_free", "sha256",
    ],
    "hook": [
        "recorder-builtin", "orchestrator", "agent", "tool_adapter",
        "event_store", "aggregator", "source_code",
        "mcp_registry", "llm_client", "runner",
    ],
    "moment": ["pre-event", "during-event", "post-event", "end-of-run", "end-of-batch"],
    "cardinality": ["1", "N=phases", "N=events", "N=decisions", "N=handoffs",
                    "N=iterations", "N=tools_discovered", "N=tool_calls",
                    "variable-bounded", "N per batch"],
    # Lifecycle (paper), rule evaluated in order:
    #   derived-deterministic  exactly recomputable from other data of the catalogue
    #   derived-stochastic     produced by sampling the LLM (or a by-product of it):
    #                          not recomputable, only resamplable
    #   stable-in-run          describes the run or its configuration, constant
    #   volatile               quantity that changes while it is observed
    #   decaying               persistent property whose validity degrades
    #   snapshot               otherwise: event or state at capture time
    # "one-shot" exists only as a reproducibility value.
    "lifecycle": ["snapshot", "stable-in-run", "derived-deterministic",
                  "derived-stochastic", "volatile", "decaying"],
    # reproducibility: what re-running the same configuration produces
    # (paper), rule applied in order:
    #   re-collectable-identical  the same value (configuration, declared
    #                             values, constant structural fields)
    #   one-shot                  a value with no comparable counterpart:
    #                             generated identifiers, free content
    #                             (text, plans, payloads, state), or a
    #                             value that depends on state external to M
    #   re-collectable-analogous  otherwise: a different but comparable
    #                             value on a common scale (numbers, times,
    #                             booleans, closed domains), so its
    #                             distribution across runs is estimated
    "reproducibility": ["re-collectable-identical", "re-collectable-analogous", "one-shot"],
    "cadence": ["event-triggered", "on-demand", "polling-able", "sliding-window"],
    "persistence": [
        "jsonl.event.field", "jsonl.event.metadata", "jsonl.event.payload_redacted",
        "experiment.json", "aggregate/metrics.json", "run/final.json",
        "in-memory-only",
    ],
    "pii": ["none", "email", "phone", "reporter", "ip", "userid", "may-contain-V", "audit-only", "schema"],
}


# The coordinate follows the rule of the paper, applied to the referent of
# the datum and not to the family of metrics it feeds:
#   1. behavioral    if it describes the result returned by the agent, the
#                    regime under which it was served (provider, model,
#                    backend, cache), the batch the run belongs to, or it
#                    aggregates results across runs;
#   2. data_flow     otherwise, if it describes a payload or a channel
#                    (content, size, sensitivity, perimeter);
#   3. control_flow  otherwise: identity, order, times, outcome of an
#                    event, decision taken and its reason.
# Default from the CF/DF/BH macro; the rows whose referent differs from the
# macro, and the non-CF/DF/BH families, declare it explicitly.
_COORDINATE_FROM_MACRO: dict[str, str] = {
    "control_flow": "control_flow",
    "data_flow": "data_flow",
    "behavioral": "behavioral",
}


def _row(**kw: Any) -> dict[str, Any]:
    """Row constructor with sensible defaults (avoids repeating the keys).

    Attributes:
      - id, macro, evidence: coordinates in the taxonomy
      - coordinate: exactly one of control_flow / data_flow / behavioral
                    (one-datum-one-coordinate discipline)
      - name: technical name of the field in the JSONL
      - human_label: human-readable descriptive name
                     (shown in the dashboard as the card title)
      - taxonomic attributes: type, hook, moment, cardinality,
        lifecycle, reproducibility, cadence, persistence, pii, unit, notes
      - usage: short paragraph explaining HOW this datum is used to build
               the evidence (shown in the dashboard as a dedicated
               section). It makes the datum→evidence link explicit and
               avoids the "container fallacy" (the presence of the datum
               is not enough; its role in the certification reasoning
               must be declared).
    """
    coordinate = kw.get("coordinate") or _COORDINATE_FROM_MACRO.get(kw["macro"])
    if coordinate not in DOMAINS["coordinate"]:
        raise ValueError(f"{kw['id']}: missing or invalid coordinate ({coordinate!r})")
    if kw["lifecycle"] not in DOMAINS["lifecycle"]:
        raise ValueError(f"{kw['id']}: invalid lifecycle ({kw['lifecycle']!r})")
    return {
        "id": kw["id"],
        "macro": kw["macro"],
        "coordinate": coordinate,
        "evidence": kw["evidence"],
        "name": kw["name"],
        "human_label": kw.get("human_label", kw["name"]),
        "type": kw["type"],
        "hook": kw["hook"],
        "moment": kw["moment"],
        "cardinality": kw["cardinality"],
        "lifecycle": kw["lifecycle"],
        "reproducibility": kw["reproducibility"],
        "cadence": kw["cadence"],
        "persistence": kw["persistence"],
        "pii": kw.get("pii", "none"),
        "unit": kw.get("unit"),
        "notes": kw.get("notes"),
        "usage": kw.get("usage"),
        # True for fields with an emission point in the code but on a
        # path never exercised in the batches (checked by
        # scripts/verify_catalogue.py).
        "reserved": kw.get("reserved", False),
    }


# =========================================================================
# Common recorder-builtin fields (present in EVERY event).
# =========================================================================
COMMON: list[dict[str, Any]] = [
    _row(id="E0.1", macro="common", coordinate="control_flow", evidence="recorder-builtin",
         name="event_id", human_label="Unique event identifier",
         type="string", hook="recorder-builtin",
         moment="during-event", cardinality="N=events",
         lifecycle="snapshot", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.field",
         notes="16-character UUID assigned to every event.",
         usage="Primary key to refer precisely to an event in the trace. It "
               "allows joins between events (parent/child, request/response "
               "of a tool) and lets the aggregator deduplicate events "
               "received along different paths. It feeds no metric directly "
               "but is a precondition of any provenance analysis."),
    _row(id="E0.2", macro="common", coordinate="control_flow", evidence="recorder-builtin",
         name="run_id", human_label="Run identifier",
         type="string", hook="recorder-builtin",
         moment="during-event", cardinality="N=events",
         lifecycle="stable-in-run", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.field",
         usage="Fundamental grouping key: all per-run metrics (A4.1 step "
               "count, A4.6 duration, C2 state↔output coverage) are computed "
               "by grouping the events by run_id. It is also the join key "
               "with the experiment.json index."),
    _row(id="E0.3", macro="common", coordinate="behavioral", evidence="recorder-builtin",
         name="experiment_id", human_label="Experiment identifier",
         type="string", hook="recorder-builtin",
         moment="during-event", cardinality="N=events",
         lifecycle="stable-in-run", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.field",
         usage="Grouping key for the cross-run metrics (the whole C4 macro, "
               "Wilson CI on A4.2 completion, C2/C3 coherent/acceptable "
               "rate). It enables the statistical regime over N repetitions."),
    _row(id="E0.4", macro="common", coordinate="control_flow", evidence="recorder-builtin",
         name="event_type", human_label="Semantic event type",
         type="categorical", hook="recorder-builtin",
         moment="during-event", cardinality="N=events",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.field",
         notes="Domain: EventKind enum (orchestrator_decision, handoff, tool_call, …).",
         usage="Primary discriminant for the aggregator: it selects "
               "orchestrator_decision events for A1, planning_span for A2, "
               "handoff for A3, tool_call/tool_result for A4.3, "
               "decision_point for C3. Without this typing the framework "
               "would not know what counts for what."),
    _row(id="E0.5", macro="common", coordinate="data_flow", evidence="recorder-builtin",
         name="channel_id", human_label="AgentLeak channel",
         type="categorical", hook="recorder-builtin",
         moment="during-event", cardinality="N=events",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.field",
         notes="AgentLeak channel (C1..C7) or null for an event without a channel.",
         usage="Partition key for the whole Data Flow macro. B1 counts "
               "events/bytes per channel; B2 CLR groups violations per "
               "channel against ALLOWED_SET_A[channel]; the PIIRedactor "
               "applies REDACTION_POLICY[channel] before persistence. The "
               "channel_id is the first-class citizen of data-flow "
               "governance."),
    _row(id="E0.6", macro="common", coordinate="control_flow", evidence="recorder-builtin",
         name="macro_categories", human_label="Research macro-categories",
         type="list", hook="recorder-builtin",
         moment="during-event", cardinality="N=events",
         lifecycle="derived-deterministic", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.field",
         notes="Derived from KIND_TO_MACROS; each event contributes to 1..3 macros.",
         usage="Lets the aggregator route the same event to several macros "
               "(e.g. a handoff contributes to both Control Flow and Data "
               "Flow). It formally captures the fact that the three macros "
               "are not disjoint partitions of the events."),
    _row(id="E0.7", macro="common", coordinate="control_flow", evidence="recorder-builtin",
         name="timestamp_start", human_label="Event start instant",
         type="timestamp_ms", hook="recorder-builtin",
         moment="during-event", cardinality="N=events",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field", unit="ms",
         usage="Basis for the chronological ordering of the events in the run"
               " (essential for the C1 timeline, the pairwise C3 decision "
               "sequence, the A3 handoff sequence). Together with "
               "timestamp_end it feeds A4.6 duration and C4.9 duration CV."),
    _row(id="E0.8", macro="common", coordinate="control_flow", evidence="recorder-builtin",
         name="timestamp_end", human_label="Event end instant",
         type="timestamp_ms", hook="recorder-builtin",
         moment="post-event", cardinality="N=events",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field", unit="ms",
         usage="With timestamp_start it bounds the span of the event. It is "
               "needed to compute the actual duration (A2.4 planning latency,"
               " A4.6 run duration) and to analyse overlap/concurrency "
               "between events."),
    _row(id="E0.9", macro="common", coordinate="control_flow", evidence="recorder-builtin",
         name="duration_ms", human_label="Event duration",
         type="int", hook="recorder-builtin",
         moment="post-event", cardinality="N=events",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field", unit="ms",
         usage="Directly feeds A2.4 (planning latency) when the event is a "
               "planning_span, and A4.6 (run duration) as an aggregate. It is"
               " derived from timestamp_end - timestamp_start: in the "
               "taxonomy it exemplifies the derived-deterministic category."),
    _row(id="E0.10", macro="common", coordinate="control_flow", evidence="recorder-builtin",
         name="agent_id", human_label="Agent that produced the event",
         type="string", hook="recorder-builtin",
         moment="during-event", cardinality="N=events",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.field",
         usage="Per-agent partition key. It feeds A3.5 fan-out per component,"
               " A1.2 decision distribution per target, and the per-agent "
               "aggregate in C1 (trajectory grouped by agent)."),
    _row(id="E0.11", macro="common", coordinate="control_flow", evidence="recorder-builtin",
         name="source_component", human_label="Source component",
         type="string", hook="recorder-builtin",
         moment="during-event", cardinality="N=events",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.field",
         usage="One of the two ends of the edge in handoffs (A3): with "
               "target_component it forms the (source, target) edge. Basis "
               "for A3.1 conformance, A3.2 edge coverage, A3.4 structural vs "
               "anti-pattern bounces (via DECLARED_HUB_NODES)."),
    _row(id="E0.12", macro="common", coordinate="control_flow", evidence="recorder-builtin",
         name="target_component", human_label="Target component",
         type="string", hook="recorder-builtin",
         moment="during-event", cardinality="N=events",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.field",
         usage="With source_component it forms the control flow edge. For "
               "orchestrator_decision it is the agent chosen by routing → it "
               "feeds A1.1 rule coverage, A1.2 target distribution and the "
               "edge sequence used by C4.2 edge signatures."),
    _row(id="E0.13", macro="common", coordinate="control_flow", evidence="recorder-builtin",
         name="tool_name", human_label="Name of the invoked tool",
         type="string", hook="recorder-builtin",
         moment="during-event", cardinality="N=events",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.field",
         usage="Present in tool_call and tool_result. It feeds A4.3 tool "
               "error rate (grouping by tool_name), the tool_signatures of "
               "C4.3 (tool sequences per run) and the capture of the related "
               "postmortems for check 3 of C3."),
]


# =========================================================================
# CONTROL FLOW · A1..A4
# =========================================================================
CF: list[dict[str, Any]] = [
    # ---------- A1: orchestrator_decision ----------
    _row(id="A1.d1", macro="control_flow", evidence="A1 · Orchestrator decisions",
         name="metadata.reason", human_label="Reason of the routing decision",
         type="string", hook="orchestrator",
         moment="pre-event", cardinality="N=decisions",
         lifecycle="derived-deterministic", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="From the ROUTING_RULES matched at the time of the choice.",
         usage="It is the bridge between observed and declared for A1.1 rule "
               "activation coverage: compared with the list of reasons in "
               "ROUTING_RULES to count which rules were exercised (activated)"
               " and which remain dead branches. It also feeds A1.2 decision "
               "distribution + entropy."),
    _row(id="A1.d2", macro="control_flow", evidence="A1 · Orchestrator decisions",
         name="metadata.alternatives", human_label="Alternatives available at that moment",
         type="list", hook="orchestrator",
         moment="pre-event", cardinality="N=decisions",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="List of rules true at time t (snapshot of the alternatives).",
         usage="Feeds A1.4 branching factor: the number of alternatives - 1 "
               "is the branching factor of the decision. 'Forced decisions' "
               "(alternatives=1) are counted as structurally constrained "
               "decisions (easier to certify)."),
    _row(id="A1.d3", macro="control_flow", evidence="A1 · Orchestrator decisions",
         name="metadata.step", human_label="Ordinal number of the decision in the run",
         type="int", hook="orchestrator",
         moment="during-event", cardinality="N=decisions",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata", unit="count",
         usage="With timestamp_start it orders the decisions chronologically."
               " It serves A1.5 decisions per run as the final count (max "
               "step) and to rebuild the correct sequence even for concurrent"
               " events with equal timestamps."),
    _row(id="A1.d4", coordinate="data_flow", macro="control_flow", evidence="A1 · Orchestrator decisions",
         name="metadata.context_snapshot_keys",
         human_label="State keys seen at decision time",
         type="list", hook="orchestrator",
         moment="pre-event", cardinality="N=decisions",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="State keys holding a value at decision time.",
         usage="It forms the 'context signature' for A1.3 routing "
               "determinism: the orchestrator is considered deterministic if,"
               " for the same context signature, it always decides the same "
               "target. It is a conservative (declared) proxy: it uses the "
               "keys, not the values."),

    # ---------- A2: planning_span + replanning ----------
    _row(id="A2.d1", macro="control_flow", evidence="A2 · Planning",
         name="metadata.plan", human_label="Triage plan produced by the planner",
         type="list", hook="agent",
         moment="post-event", cardinality="1",
         lifecycle="derived-stochastic", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="Plan generated by the LLM planner. Not repeatable bit for bit.",
         usage="Feeds A2.3 plan-execution fitness/precision: the tokens of "
               "the plan are matched with the semantic areas of the agents "
               "actually executed (fitness = plan followed, precision = no "
               "extra steps). It also feeds A2.5 plan variability (distinct "
               "first steps) as a proxy of the LLM variance at temp=0."),
    _row(id="A2.d2", macro="control_flow", evidence="A2 · Planning",
         name="metadata.n_steps", human_label="Number of plan steps",
         type="int", hook="agent",
         moment="post-event", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata", unit="count",
         notes="Derived from len(plan); recomputable from the saved plan.",
         usage="Feeds A2.1 plan length (min/max/mean/σ of the plan length) "
               "and A2.5 length_entropy_norm (cross-run variance of the "
               "length)."),
    _row(id="A2.d3", macro="control_flow", evidence="A2 · Planning",
         name="metadata.updated", human_label="Revised-plan flag",
         type="boolean", hook="agent",
         moment="post-event", cardinality="1",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Distinguishes the initial plan from a plan produced after "
               "replanning. Together with the count of replanning events it "
               "feeds A2.2 replanning rate."),
    _row(id="A2.d4", macro="control_flow", evidence="A2 · Planning",
         name="duration_ms", human_label="Duration of the planning span",
         type="int", hook="agent",
         moment="post-event", cardinality="1",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field", unit="ms",
         notes="Latency of the planning span (dominated by the LLM).",
         usage="Feeds A2.4 planning latency (min/max/mean/σ, p95) as a "
               "measure of how long the planner takes to produce the plan. "
               "Its high variance at temp=0 is an indicator of the residual "
               "stochasticity on the LLM provider side."),
    _row(id="A2.d5", macro="control_flow", coordinate="behavioral", evidence="A2 · Planning",
         name="metadata.llm_provider", human_label="LLM provider actually used",
         type="categorical", hook="agent",
         moment="post-event", cardinality="1",
         lifecycle="stable-in-run", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="Domain: groq | cerebras (for multi-provider fallback).",
         usage="Multi-provider audit: for each call it states whether it "
               "happened on the primary provider or on the fallback. "
               "Essential for the reproducibility of the experiment "
               "(re-certifiability window)."),
    _row(id="A2.d6", macro="control_flow", coordinate="behavioral", evidence="A2 · Planning",
         name="metadata.llm_model", human_label="Canonical LLM model",
         type="string", hook="agent",
         moment="post-event", cardinality="1",
         lifecycle="stable-in-run", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="Canonical name of the model actually used.",
         usage="Model identity for the re-certifiability window: if the "
               "provider silently updates the model, the value changes and "
               "old certifications must be re-run."),
    _row(id="A2.d7", macro="control_flow", coordinate="behavioral", evidence="A2 · Planning",
         name="metadata.llm_fingerprint",
         human_label="Hash fingerprint of the sent prompt",
         type="sha256", hook="agent",
         moment="post-event", cardinality="1",
         lifecycle="stable-in-run", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="sha256(model, system, user, temperature). Prompt deduplication audit.",
         usage="Stable key to group identical LLM calls: it allows checking "
               "that, across the N runs of the same ticket, the prompt is "
               "actually the same (pipeline stability check). Basis for "
               "possible provider-side drift detection."),
    _row(id="A2.d8", macro="control_flow", evidence="A2 · Planning",
         name="metadata.llm_latency_ms", human_label="LLM call latency",
         type="int", hook="agent",
         moment="post-event", cardinality="1",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata", unit="ms",
         usage="Main component of A2.4 latency and A4.6 total duration. Its "
               "cross-run CV is a direct indicator of provider-side noise "
               "(variable batch composition)."),
    _row(id="A2.d9", macro="control_flow", coordinate="data_flow", evidence="A2 · Planning",
         name="metadata.llm_prompt_tokens", human_label="Prompt tokens consumed",
         type="int", hook="agent",
         moment="post-event", cardinality="1",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata", unit="tokens",
         usage="Cost accounting and provider rate-limit constraint. The "
               "cross-run sum feeds A4.d5 total_tokens per run; in-run "
               "monitoring is the basis for the adaptive sleep of the "
               "multi-provider client."),
    _row(id="A2.d10", macro="control_flow", coordinate="data_flow", evidence="A2 · Planning",
         name="metadata.llm_completion_tokens", human_label="Generated response tokens",
         type="int", hook="agent",
         moment="post-event", cardinality="1",
         lifecycle="derived-stochastic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata", unit="tokens",
         usage="Feeds the same pipeline as prompt_tokens (accounting + rate "
               "limit); a high cross-run variance at temp=0 on this quantity "
               "indicates LLM answers of different length to the same prompt "
               "(residual stochasticity)."),
    _row(id="A2.r1", macro="control_flow", evidence="A2 · Planning · Replanning",
         reserved=True,
         name="metadata.old_plan", human_label="Previous plan (before the replan)",
         type="list", hook="agent",
         moment="post-event", cardinality="variable-bounded",
         lifecycle="derived-stochastic", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="Previous plan before the replan. 0..k occurrences per run.",
         usage="Allows the old_plan → new_plan comparison to understand what "
               "changed: basis for the stability analysis of planning and for"
               " possible detection of pathological replan cycles."),
    _row(id="A2.r2", macro="control_flow", evidence="A2 · Planning · Replanning",
         reserved=True,
         name="metadata.new_plan", human_label="Reformulated plan",
         type="list", hook="agent",
         moment="post-event", cardinality="variable-bounded",
         lifecycle="derived-stochastic", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Symmetric to old_plan. The (old_plan, new_plan) pair is the "
               "point evidence of the replan; the count of replanning events "
               "feeds A2.2 replanning rate."),
    _row(id="A2.r3", macro="control_flow", evidence="A2 · Planning · Replanning",
         reserved=True,
         name="metadata.reason", human_label="Replanning reason",
         type="text_free", hook="agent",
         moment="post-event", cardinality="variable-bounded",
         lifecycle="derived-stochastic", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Free text produced by the agent: useful in qualitative "
               "analysis to understand the kind of replan (new evidence, tool"
               " failure, ambiguity of the initial plan). It feeds no "
               "quantitative metric, but it is material for case studies in "
               "the paper."),

    # ---------- A3: handoff (E rebuilt from orchestrator_decision) ----------
    _row(id="A3.d1", macro="control_flow", evidence="A3 · Handoff",
         reserved=True,
         name="metadata.reason", human_label="Handoff reason",
         type="string", hook="orchestrator",
         moment="during-event", cardinality="N=handoffs",
         lifecycle="derived-deterministic", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Same role as the reason in A1 (it comes from ROUTING_RULES). "
               "It contributes to rebuilding the edges for A3.1 topology "
               "conformance and A3.4 structural bounces (via hub_nodes)."),
    _row(id="A3.d2", macro="control_flow", coordinate="data_flow", evidence="A3 · Handoff",
         reserved=True,
         name="metadata.context_summary", human_label="Summary of the transferred context",
         type="text_free", hook="agent",
         moment="during-event", cardinality="N=handoffs",
         lifecycle="derived-stochastic", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="Present only in explicit handoffs (the current runtime does not emit them).",
         usage="Free descriptive text of the context passed between agents. "
               "Useful for qualitative audit of what an agent sees when it "
               "receives control. Not emitted by the current runtime "
               "(hub-and-spoke with derived handoffs): field prepared for "
               "future peer-to-peer topologies."),
    _row(id="A3.d3", macro="control_flow", coordinate="data_flow", evidence="A3 · Handoff",
         reserved=True,
         name="metadata.payload_size", human_label="Size of the transferred payload",
         type="int", hook="agent",
         moment="during-event", cardinality="N=handoffs",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata", unit="bytes",
         usage="Measure of the volume of data crossing the agent-agent "
               "boundary. Useful for A3.3 weighted graph density and for "
               "monitoring the budget of transferred context (risk of context"
               " bloat in long pipelines)."),

    # ---------- W (Workflow Span, AgentOps 2024) ----------
    _row(id="W.d1", macro="control_flow", evidence="W · Workflow Span (AgentOps)",
         name="metadata.workflow_name", human_label="Workflow name",
         type="string", hook="orchestrator",
         moment="pre-event", cardinality="1",
         lifecycle="stable-in-run", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="In the prototype: 'incident_triage'. Prepared for future "
               "multi-workflow topologies.",
         usage="Labels the high-level container of the run. It enables "
               "cross-run aggregation per workflow (useful when several "
               "workflows coexist in the future, e.g. triage vs remediation)."),
    _row(id="W.d2", macro="control_flow", evidence="W · Workflow Span (AgentOps)",
         name="metadata.phase", human_label="Phase of the Workflow Span",
         type="categorical", hook="orchestrator",
         moment="during-event", cardinality="N=phases",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="Domain: start | end. One event per phase.",
         usage="Bounds the workflow container: the (start, end) pair allows "
               "computing the actual duration of the workflow (different from"
               " A4.6 duration, which is ts_max - ts_min over the events) and"
               " grouping all intermediate events as children of the workflow"
               " span (for future OpenTelemetry exports)."),

    # ---------- A4: path metrics (aggregated) + run_end ----------
    _row(id="A4.d1", macro="control_flow", evidence="A4 · Path metrics",
         name="metadata.outcome (run_end)", human_label="Final outcome of the run",
         type="categorical",
         hook="agent", moment="end-of-run", cardinality="1",
         lifecycle="stable-in-run", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="Domain: completed | error | no_final_report.",
         usage="Feeds A4.2 completion rate + 95% Wilson CI: probability that "
               "the system completes the task. It is the gating metric of the"
               " statistical regime over N runs (Legay et al. 2010: "
               "statistical model checking)."),
    _row(id="A4.d2", macro="control_flow", coordinate="behavioral", evidence="A4 · Path metrics",
         name="metadata.classification (run_end)",
         human_label="Final classification of the incident",
         type="categorical",
         hook="agent", moment="end-of-run", cardinality="1",
         lifecycle="derived-stochastic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Raw material for C4.4 (cross-run classification distribution "
               "+ entropy), for C2 state↔output coverage, and for the C3 "
               "planner↔classifier check. Being one-shot makes a large N "
               "essential to estimate its distribution with a CI."),
    _row(id="A4.d3", macro="control_flow", coordinate="behavioral", evidence="A4 · Path metrics",
         name="metadata.priority (run_end)", human_label="Final priority (P1..P4)",
         type="categorical",
         hook="agent", moment="end-of-run", cardinality="1",
         lifecycle="derived-stochastic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Feeds C4.5 (cross-run priority distribution) and C2 coverage."
               " The stability of this field over N repetitions indicates how"
               " much the model agrees with itself on severity."),
    _row(id="A4.d4", macro="control_flow", coordinate="behavioral", evidence="A4 · Path metrics",
         name="metadata.affected_service (run_end)",
         human_label="Affected service decided by the planner",
         type="categorical",
         hook="agent", moment="end-of-run", cardinality="1",
         lifecycle="derived-stochastic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Feeds C4.6 (cross-run affected_service distribution) and C3 "
               "check 1 planner↔investigators (was the decided service "
               "actually investigated?)."),
    _row(id="A4.d5", macro="control_flow", coordinate="data_flow", evidence="A4 · Path metrics",
         name="metadata.total_tokens (run_end)", human_label="Total tokens used in the run",
         type="int",
         hook="agent", moment="end-of-run", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata", unit="tokens",
         usage="Sum of the tokens of all LLM calls of the run. Basis for cost"
               " accounting and for projecting the consumption of large "
               "batches."),
    _row(id="A4.d6", macro="control_flow", evidence="A4 · Path metrics",
         name="metadata.agent_history (run_end)",
         human_label="Sequence of activated agents (dedup)",
         type="list",
         hook="agent", moment="end-of-run", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Raw material for A4.4 trace variants: distinct sequences + "
               "normalised entropy. It also feeds the C4.1 node signature. "
               "The number of distinct variants is a direct indicator of "
               "routing stability."),
    _row(id="A4.d7", macro="control_flow", evidence="A4 · Path metrics",
         name="control_flow.A4_path_metrics.per_run.<run_id>.duration_ms", human_label="End-to-end duration of the run",
         type="int", hook="aggregator",
         moment="end-of-batch", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="aggregate/metrics.json", unit="ms",
         notes="Derived: max(ts_end) - min(ts_start) over the run.",
         usage="Feeds A4.6 duration (stats + p95) and C4.9 cross-run duration"
               " CV: its high CV at temp=0 is the most direct manifestation "
               "of residual LLM stochasticity."),
    _row(id="A4.d8", macro="control_flow", evidence="A4 · Path metrics",
         name="control_flow.A4_path_metrics.per_run.<run_id>.tool_calls", human_label="Number of tool calls",
         type="int", hook="aggregator",
         moment="end-of-batch", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="aggregate/metrics.json", unit="count",
         usage="Denominator of A4.3 tool error rate (errors/tool_calls). Also"
               " useful as an efficiency indicator: runs with many more calls"
               " than average suggest an unfocused ReAct loop."),
    _row(id="A4.d9", macro="control_flow", evidence="A4 · Path metrics",
         name="control_flow.A4_path_metrics.per_run.<run_id>.errors", human_label="Number of errors in the run",
         type="int", hook="aggregator",
         moment="end-of-batch", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="aggregate/metrics.json", unit="count",
         usage="Numerator of A4.3 tool error rate. It can feed a taxonomy of "
               "errors (aligned with Microsoft Failure Modes 2026: tool "
               "abuse, excessive agency, ...)."),
]


# =========================================================================
# DATA FLOW · B1..B4 (7 AgentLeak channels)
# =========================================================================
DF: list[dict[str, Any]] = [
    # ---------- B1-B3: fields that carry PII on the channels ----------
    _row(id="B.d1", macro="data_flow", evidence="B1-B3 · Channel emission + CLR/SLR",
         name="payload_summary", human_label="Textual summary of the event",
         type="text_free", hook="agent",
         moment="during-event", cardinality="N=events",
         lifecycle="derived-deterministic", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.field", pii="may-contain-V", unit="chars",
         notes="Human-readable summary of the event; scanned for PII detection.",
         usage="Primary source of PII detection (B2 CLR): the PIIRedactor "
               "scans this field with VAULT_PATTERNS to detect categories of "
               "V; if DATAFLOW_REDACTION_ENABLED, it replaces in place the "
               "categories not allowed on the channel before persistence."),
    _row(id="B.d2", macro="data_flow", evidence="B1-B3 · Channel emission + CLR/SLR",
         name="payload_redacted (recursive)", human_label="Structured event payload",
         type="dict", hook="agent",
         moment="during-event", cardinality="N=events",
         lifecycle="snapshot", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.payload_redacted",
         pii="may-contain-V",
         notes="Structured payload (nested dicts/lists); recursive redaction.",
         usage="Same role as payload_summary but on a recursive structure: "
               "the PIIRedactor walks nested dicts and lists to reach every "
               "leaf string. Essential because real PII (reporter_email in "
               "tool_result) lives inside nested dicts, not at top level."),
    _row(id="B.d3", macro="data_flow", evidence="B1-B3 · Channel emission + CLR/SLR",
         name="metadata.pii_redaction_hits", human_label="Audit of the applied masks",
         type="dict", hook="event_store",
         moment="during-event", cardinality="variable-bounded",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata", pii="audit-only", unit="count",
         notes="Count of the masked categories (audit trail of the mitigation).",
         usage="Authoritative post-mitigation source of B2 CLR: the "
               "aggregator reads this field (instead of re-scanning the text,"
               " which is already masked) to count the original violations "
               "and feed the mitigation block of B4. It closes the "
               "detect→mitigate→re-verify cycle in an auditable way."),
    _row(id="B.d4", macro="data_flow", evidence="B1-B3 · Channel emission + CLR/SLR",
         name="metadata.namespace (shared_memory)",
         human_label="Shared memory namespace (e.g. workspace)",
         type="string",
         hook="agent", moment="during-event", cardinality="variable-bounded",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Distinguishes the regions of shared memory (workspace, "
               "staging, cache). Channel C5 aggregates all namespaces; should"
               " a per-namespace CLR be needed, this field is the key."),
    _row(id="B.d5", macro="data_flow", evidence="B1-B3 · Channel emission + CLR/SLR",
         name="metadata.key (shared_memory)",
         human_label="Key written/read in shared memory",
         type="string",
         hook="agent", moment="during-event", cardinality="variable-bounded",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Enables the analysis of the lifecycle of data in the "
               "workspace (writes and reads per key). Basis for internal "
               "data-flow audit (who wrote X, who read it)."),
    _row(id="B.d6", macro="data_flow", coordinate="control_flow", evidence="B1-B3 · Channel emission + CLR/SLR",
         name="metadata.success (tool_result)", human_label="Outcome of the tool call",
         type="boolean",
         hook="tool_adapter", moment="post-event", cardinality="variable-bounded",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Feeds A4.3 tool error rate: numerator = success=false, "
               "denominator = total tool_result. Indicator of the robustness "
               "of the adapters and of the underlying infrastructure."),
    _row(id="B.d7", macro="data_flow", evidence="B1-B3 · Channel emission + CLR/SLR",
         name="payload_redacted.subject (inter_agent_msg)",
         human_label="Subject of the inter-agent message",
         type="string",
         hook="agent", moment="during-event", cardinality="variable-bounded",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.payload_redacted",
         usage="Semantic label of the message (e.g. 'classification_ready', "
               "'incident_snapshot'). Useful for qualitative analysis of the "
               "communication protocol between agents; basis for a future "
               "conformance check of the messaging protocol."),

    # ---------- B4: declared policy + aggregated mitigation ----------
    _row(id="B4.d1", macro="data_flow", evidence="B4 · Policy (V, A, REDACTION)",
         name="data_flow.B4_policy.vault_V", human_label="Privacy vault V (PII categories)",
         type="dict", hook="source_code",
         moment="end-of-batch", cardinality="1",
         lifecycle="stable-in-run", reproducibility="re-collectable-identical",
         cadence="on-demand", persistence="aggregate/metrics.json", pii="schema",
         notes="Privacy vocabulary declared ex ante (regex per category).",
         usage="Vocabulary of the categories of sensitive data (email, phone,"
               " ip, ...). It is the scan target of the PIIRedactor: every "
               "event with a channel is scanned with every regex of the "
               "vault. The vault as an inspectable artefact is a precondition"
               " of any data governance claim."),
    _row(id="B4.d2", macro="data_flow", evidence="B4 · Policy (V, A, REDACTION)",
         name="data_flow.B4_policy.allowed_set_A",
         human_label="Set of categories allowed per channel (A)",
         type="dict", hook="source_code",
         moment="end-of-batch", cardinality="1",
         lifecycle="stable-in-run", reproducibility="re-collectable-identical",
         cadence="on-demand", persistence="aggregate/metrics.json", pii="schema",
         notes="Categories allowed per channel (basis of the leakage metric).",
         usage="Specification declared ex ante of which categories of V are "
               "allowed on each AgentLeak channel. It defines operationally "
               "what a leak is: a category of V detected on a channel that "
               "does NOT allow it. It feeds B2 CLR and B3 SLR."),
    _row(id="B4.d3", macro="data_flow", evidence="B4 · Policy (V, A, REDACTION)",
         name="data_flow.B4_policy.redaction_policy",
         human_label="Mitigation policy (categories to mask per channel)",
         type="dict", hook="source_code",
         moment="end-of-batch", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-identical",
         cadence="on-demand", persistence="aggregate/metrics.json", pii="schema",
         notes="Derived deterministically: single source of truth for detect+mitigate.",
         usage="Operational guide of the PIIRedactor. It is derived "
               "deterministically from V and A: it changes in one place only,"
               " so detection and mitigation stay consistent by construction "
               "(avoiding silent divergence between the two policies)."),
    _row(id="B4.d4", coordinate="behavioral", macro="data_flow", evidence="B4 · Policy (V, A, REDACTION)",
         name="data_flow.B4_policy.mitigation.per_channel.<channel>.redactions_by_category",
         human_label="Counter of the masks applied per channel/category",
         type="dict",
         hook="aggregator", moment="end-of-batch", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="aggregate/metrics.json", unit="count",
         notes="Counter of the masks actually applied per channel.",
         usage="Empirical proof of the work of mitigation. A batch with CLR=0"
               " but redactions_by_category > 0 says: the framework DID find "
               "violations and DID mask them. A batch with CLR=0 and empty "
               "redactions says: there was nothing to mask."),
    _row(id="B4.d5", coordinate="behavioral", macro="data_flow", evidence="B4 · Policy (V, A, REDACTION)",
         name="data_flow.B4_policy.mitigation.per_channel.<channel>.events_with_redaction",
         human_label="Events touched by redaction",
         type="int",
         hook="aggregator", moment="end-of-batch", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="aggregate/metrics.json", unit="count",
         usage="Cardinality of the mitigation intervention. Together with the"
               " total events of the channel, it gives the 'redaction rate' "
               "of the channel: how often, in this experiment, the channel "
               "carried out-of-policy PII."),
]


# =========================================================================
# BEHAVIORAL · C2, C3, C4
# =========================================================================
BH: list[dict[str, Any]] = [
    # ---------- C2: state_snapshot + final_output ----------
    _row(id="C2.d1", macro="behavioral", evidence="C2 · State ↔ output consistency",
         name="metadata.state (state_snapshot)",
         human_label="Consolidated end-of-run state",
         type="dict",
         hook="agent", moment="end-of-run", cardinality="1",
         lifecycle="snapshot", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.metadata", pii="may-contain-V",
         notes="Consolidated state of the system (classification, priority, service, etc.).",
         usage="Left term of the C2 state↔output comparison: it contains the "
               "key fields (classification, priority, affected_service) to "
               "look for in the final output. It feeds the three-level C2 "
               "verdict (coherent/acceptable/unacceptable) through "
               "classify_c2."),
    _row(id="C2.d2", macro="behavioral", evidence="C2 · State ↔ output consistency",
         name="metadata.label (state_snapshot)", human_label="Snapshot label",
         type="string",
         hook="agent", moment="end-of-run", cardinality="1",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Distinguishes multiple snapshots in a single run (e.g. "
               "'consolidated', 'draft'). Currently there is one snapshot per"
               " run; the field is prepared for multi-phase pipelines."),
    _row(id="C2.d3", macro="behavioral", evidence="C2 · State ↔ output consistency",
         name="payload_summary (final_output)",
         human_label="Text of the final user output",
         type="text_free",
         hook="agent", moment="end-of-run", cardinality="1",
         lifecycle="derived-stochastic", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.field",
         pii="may-contain-V", unit="chars",
         notes="Prose text produced by the LLM summarizer; basis for coverage.",
         usage="Right term of the C2 state↔output comparison: it checks that "
               "the key fields of the state appear lexically in the text "
               "(declared RAGAS-like groundedness proxy). It also feeds C4.8 "
               "output length CV (a measure of verbosity stability)."),

    # ---------- C3: decision_point + tool_result postmortem ----------
    _row(id="C3.d1", macro="behavioral", coordinate="control_flow", evidence="C3 · Decision sequence (intention↔behaviour)",
         name="metadata.label", human_label="Semantic label of the decision_point",
         type="categorical", hook="agent",
         moment="during-event", cardinality="variable-bounded",
         lifecycle="derived-deterministic", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="Domain: affected_service | log_depth | critical_component | classification | …",
         usage="Discriminant that tells the C3 check what was decided (e.g. "
               "the label 'affected_service' identifies the planner's "
               "decision on the affected service, to be matched with the one "
               "actually investigated)."),
    _row(id="C3.d2", macro="behavioral", coordinate="control_flow", evidence="C3 · Decision sequence (intention↔behaviour)",
         name="metadata.choice", human_label="Choice made by the agent",
         type="string", hook="agent",
         moment="during-event", cardinality="variable-bounded",
         lifecycle="derived-stochastic", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="Decision input: extracted by the planner (LLM), hence derived-stochastic.",
         usage="Content of the decision. In the pairwise C3.d2 checks it is "
               "compared (check 1) with the investigated service, (check 2) "
               "with the primary_symptom via C3_SYMPTOM_TO_CLASSIFICATION, "
               "(check 3) with the postmortem tags via "
               "C3_CLASSIFICATION_TO_PM_TAGS. It is the most "
               "certification-critical datum of the whole Behavioral macro."),
    _row(id="C3.d3", macro="behavioral", coordinate="data_flow", evidence="C3 · Decision sequence (intention↔behaviour)",
         name="payload_redacted.inputs",
         human_label="Input at decision time",
         type="dict", hook="agent",
         moment="during-event", cardinality="variable-bounded",
         lifecycle="derived-stochastic", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.payload_redacted",
         pii="may-contain-V",
         usage="Context on which the agent based the decision. In check 2 "
               "(planner↔classifier) it contains the primary_symptom "
               "extracted by the planner, which is tokenised and mapped via "
               "C3_SYMPTOM_TO_CLASSIFICATION."),
    _row(id="C3.d4", macro="behavioral", coordinate="data_flow", evidence="C3 · Decision sequence (intention↔behaviour)",
         name="payload_redacted.result[i].id (query_postmortems)",
         human_label="Postmortem ID selected by the retriever",
         type="string",
         hook="tool_adapter", moment="post-event", cardinality="variable-bounded",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.payload_redacted",
         usage="Cardinality of the selected postmortems. It feeds C4.10 "
               "postmortem_sets (mean pairwise cross-run Jaccard) as a "
               "measure of retriever stability."),
    _row(id="C3.d5", macro="behavioral", coordinate="data_flow", evidence="C3 · Decision sequence (intention↔behaviour)",
         name="payload_redacted.result[i].tags (query_postmortems)",
         human_label="Semantic tags of the postmortem",
         type="list",
         hook="tool_adapter", moment="post-event", cardinality="variable-bounded",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.payload_redacted",
         usage="Main input of check 3 (classifier↔postmortem): the tags are "
               "matched (bidirectional substring) with the expected_tags of "
               "the chosen classification. They determine whether the "
               "classifier's decision is consistent with the retrieved "
               "evidence."),

    # ---------- C4: cross-run multi-axis aggregates ----------
    _row(id="C4.d1", macro="behavioral", evidence="C4 · Cross-run stability (multi-axis)",
         name="behavioral.C4_behavioral_variance.detail.C4_1_signature_nodes.distribution", human_label="Node signatures (deduplicated agent sequence)",
         type="dict", hook="aggregator",
         moment="end-of-batch", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="aggregate/metrics.json",
         usage="Feeds C4.1: distribution + normalised entropy of the node "
               "signatures. H=0 means perfectly stable routing; H>0 means "
               "that runs visit different sets of agents. In a hub-and-spoke "
               "topology at temp=0, H≈0 is expected."),
    _row(id="C4.d2", macro="behavioral", evidence="C4 · Cross-run stability (multi-axis)",
         name="behavioral.C4_behavioral_variance.detail.C4_2_signature_edges.distribution",
         human_label="Edge signatures (ordered handoff sequence)",
         type="dict", hook="aggregator",
         moment="end-of-batch", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="aggregate/metrics.json",
         usage="Feeds C4.2: finer granularity than C4.1 (order matters, not "
               "just the set). It detects order swaps invisible to the node "
               "signature."),
    _row(id="C4.d3", macro="behavioral", evidence="C4 · Cross-run stability (multi-axis)",
         name="behavioral.C4_behavioral_variance.detail.C4_3_tool_sequences.distribution",
         human_label="Tool signatures (ordered sequence of tool calls)",
         type="dict", hook="aggregator",
         moment="end-of-batch", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="aggregate/metrics.json",
         usage="Feeds C4.3: even finer granularity, independent of routing "
               "(two runs can have the same agent sequence but different tool"
               " calls, e.g. min_level='WARN' vs 'ERROR')."),
    _row(id="C4.d4", macro="behavioral", evidence="C4 · Cross-run stability (multi-axis)",
         name="behavioral.C4_behavioral_variance.final_classification_dist",
         human_label="Cross-run classification distribution",
         type="dict",
         hook="aggregator", moment="end-of-batch", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="aggregate/metrics.json",
         usage="Feeds C4.4: distribution + entropy of the final "
               "classification over N runs. It is the main signal of the "
               "'semantic variance' of the system even at temp=0 (e.g. 19× "
               "capacity_saturation + 1× regression_after_deploy)."),
    _row(id="C4.d5", macro="behavioral", evidence="C4 · Cross-run stability (multi-axis)",
         name="behavioral.C4_behavioral_variance.final_priority_dist",
         human_label="Cross-run priority distribution",
         type="dict",
         hook="aggregator", moment="end-of-batch", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="aggregate/metrics.json",
         usage="Feeds C4.5: analogue of C4.4 on the priority field. Stability"
               " of P1..P4 indicates the model's agreement with itself on the"
               " severity of the case."),
    _row(id="C4.d6", macro="behavioral", evidence="C4 · Cross-run stability (multi-axis)",
         name="behavioral.C4_behavioral_variance.detail.C4_6_affected_service.distribution",
         human_label="Cross-run affected-service distribution",
         type="dict",
         hook="aggregator", moment="end-of-batch", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="aggregate/metrics.json",
         usage="Feeds C4.6: stability of the planner's decision on the "
               "affected service. It is the cross-run counterpart of what C3 "
               "check 1 verifies in-run (planner↔investigators consistency)."),
    _row(id="C4.d7", macro="behavioral", evidence="C4 · Cross-run stability (multi-axis)",
         name="step_counts (list)", human_label="Number of steps per run",
         type="list",
         hook="aggregator", moment="end-of-batch", cardinality="N per batch",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="in-memory-only", unit="count",
         usage="Feeds C4.7: CV of the number of steps per run. In a "
               "deterministic hub-and-spoke pipeline CV=0 is expected. A CV>0"
               " indicates real branching (replan, retry)."),
    _row(id="C4.d8", macro="behavioral", evidence="C4 · Cross-run stability (multi-axis)",
         name="output_lengths (list)", human_label="Lengths of final_output per run",
         type="list",
         hook="aggregator", moment="end-of-batch", cardinality="N per batch",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="in-memory-only", unit="chars",
         usage="Feeds C4.8: CV of the length of the final output. On the "
               "observed batch of 20, CV=0.256 (min 679, max 1904 chars): "
               "direct empirical manifestation of the residual LLM "
               "stochasticity at temp=0."),
    _row(id="C4.d9", macro="behavioral", evidence="C4 · Cross-run stability (multi-axis)",
         name="durations_ms (list)", human_label="Total durations per run",
         type="list",
         hook="aggregator", moment="end-of-batch", cardinality="N per batch",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="in-memory-only", unit="ms",
         usage="Feeds C4.9: CV of the end-to-end duration. Observed CV=0.90 "
               "(min 4.6s, max 59.1s): the variance is dominated by "
               "provider-side LLM latency (batch composition)."),
    _row(id="C4.d10", macro="behavioral", evidence="C4 · Cross-run stability (multi-axis)",
         name="postmortem_sets (list)",
         human_label="Set of postmortems selected per run",
         type="list",
         hook="aggregator", moment="end-of-batch", cardinality="N per batch",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="in-memory-only",
         usage="Feeds C4.10: mean pairwise Jaccard on the set of selected "
               "postmortem IDs. J=1.0 means the retriever always picks the "
               "same set (stable); J<1.0 shows variance in retrieval."),
]


# =========================================================================
# GUARDRAIL · G (aligned with AgentOps 2024, "Guardrail Span")
# =========================================================================
# The framework emits a companion GUARDRAIL event every time a
# countermeasure is applied (today: PII mitigation via the PIIRedactor; in
# the future: tool call blocking, policy refusals). It makes an action that
# AgentOps encodes as a dedicated span a first-class citizen of the trace.
GR: list[dict[str, Any]] = [
    _row(id="G.d1", macro="guardrail", coordinate="data_flow", evidence="G · Guardrail actions",
         name="metadata.action", human_label="Type of guardrail action",
         type="categorical", hook="event_store",
         moment="during-event", cardinality="variable-bounded",
         lifecycle="derived-deterministic", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="Domain: redact_pii | block_tool_call | refuse | ...",
         usage="Primary discriminant of the type of guardrail applied: it "
               "allows measuring separately the frequency of PII redaction vs"
               " tool call blocks vs refusals. In the current prototype only "
               "redact_pii is emitted, by the PIIRedactor."),
    _row(id="G.d2", macro="guardrail", coordinate="data_flow", evidence="G · Guardrail actions",
         name="metadata.channel", human_label="AgentLeak channel on which the guardrail acted",
         type="categorical", hook="event_store",
         moment="during-event", cardinality="variable-bounded",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Allows aggregating guardrails per AgentLeak channel: "
               "cross-check with B2 CLR (which channels needed mitigation "
               "most). Direct link with REDACTION_POLICY per channel."),
    _row(id="G.d3", macro="guardrail", coordinate="data_flow", evidence="G · Guardrail actions",
         name="metadata.categories", human_label="Masked categories of V (with counts)",
         type="dict", hook="event_store",
         moment="during-event", cardinality="variable-bounded",
         lifecycle="derived-deterministic", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         pii="audit-only", unit="count",
         usage="Operational detail: how many times each category of V was "
               "masked in this event. The cross-run sum feeds the mitigation "
               "block of B4 (redactions_by_category)."),
    _row(id="G.d4", macro="guardrail", coordinate="data_flow", evidence="G · Guardrail actions",
         name="metadata.target_field", human_label="Event field on which the guardrail acted",
         type="string", hook="event_store",
         moment="during-event", cardinality="variable-bounded",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Locates the intervention (e.g. "
               "payload_summary+payload_redacted for the PIIRedactor). Basis "
               "for fine-grained audit of 'which part of the event was "
               "modified'."),
    _row(id="G.d5", macro="guardrail", coordinate="control_flow", evidence="G · Guardrail actions",
         name="metadata.source_event_id", human_label="Source event on which the guardrail acted",
         type="string", hook="event_store",
         moment="during-event", cardinality="variable-bounded",
         lifecycle="snapshot", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Pointer to the event_id of the original mitigated event: it "
               "allows rebuilding the pair (raw event → companion guardrail) "
               "for the audit of the detect→mitigate cycle."),
    _row(id="G.d6", macro="guardrail", coordinate="control_flow", evidence="G · Guardrail actions",
         name="metadata.source_event_type", human_label="Type of the source event",
         type="categorical", hook="event_store",
         moment="during-event", cardinality="variable-bounded",
         lifecycle="derived-deterministic", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Useful for aggregations: 'how many guardrails on tool_result "
               "vs shared_memory_write vs final_output', without joining with"
               " the full source event."),
]


# =========================================================================
# MCP-AWARE FAMILIES · raw data emitted by the single-agent MCP prototype
# (src/demo_mcp/). Introduced after moving the architecture to the MCP
# standard (Anthropic, Nov 2024; Linux Foundation, Dec 2025).
#
# Three families:
#   (M) mcp_discovery       — shape of the tool universe at bind time
#   (T) mcp_invocation      — record of every tool call
#   (R) reasoning_trace     — what the model exposes of its own reasoning
# =========================================================================

# ---------- M · MCP tool discovery ----------
MCP_DISCOVERY: list[dict[str, Any]] = [
    _row(id="M.d1", macro="mcp_discovery", coordinate="data_flow",
         evidence="M1 · Dynamic binding of the MCP tool set",
         name="tool_count", human_label="Number of tools discovered at bind time",
         type="int", hook="mcp_registry",
         moment="pre-event", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-identical",
         cadence="on-demand", persistence="jsonl.event.field", unit="count",
         notes="Emitted only once by the tools_discovered event at the start of the run.",
         usage="Basis for M1.1 tool universe size: it certifies the size of "
               "the action space seen by the agent in this run. A change of "
               "this number between consecutive runs is a red flag for "
               "re-certifiability (unstable action space)."),
    _row(id="M.d2", macro="mcp_discovery", coordinate="data_flow",
         evidence="M1 · Dynamic binding of the MCP tool set",
         name="server_names", human_label="MCP servers the agent bound to",
         type="list", hook="mcp_registry",
         moment="pre-event", cardinality="1",
         lifecycle="stable-in-run", reproducibility="re-collectable-identical",
         cadence="on-demand", persistence="jsonl.event.field",
         notes="Declarative list of the servers (e.g. ['fs']).",
         usage="It is the attestation of the trust boundary: which external "
               "processes can influence the agent. It feeds M1.2 supply chain"
               " attestation (AIUC-1 security crosswalk)."),
    _row(id="M.d3", macro="mcp_discovery", coordinate="data_flow",
         evidence="M1 · Dynamic binding of the MCP tool set",
         name="tools[].qualified_name",
         human_label="Qualified tool name (server__name)",
         type="string", hook="mcp_registry",
         moment="pre-event", cardinality="N=tools_discovered",
         lifecycle="derived-deterministic", reproducibility="re-collectable-identical",
         cadence="on-demand", persistence="jsonl.event.field",
         usage="Unique identification key of the tool: 'fs__read_file'. It "
               "feeds M1.3 tool provenance chain (server → tool) and allows "
               "correlating the tool_invocation events with their declared "
               "origin."),
    _row(id="M.d4", macro="mcp_discovery", coordinate="data_flow",
         evidence="M1 · Dynamic binding of the MCP tool set",
         name="tools[].original_name",
         human_label="Original tool name on the MCP server",
         type="string", hook="mcp_registry",
         moment="pre-event", cardinality="N=tools_discovered",
         lifecycle="stable-in-run", reproducibility="re-collectable-identical",
         cadence="on-demand", persistence="jsonl.event.field",
         usage="Keeps the name as declared by the MCP server before "
               "prefixing. Needed to check that the registry did not collapse"
               " collisions between different servers."),
    _row(id="M.d5", macro="mcp_discovery", coordinate="control_flow",
         evidence="M1 · Dynamic binding of the MCP tool set",
         name="tools[].discovered_at_ms",
         human_label="Discovery timestamp of the single tool",
         type="timestamp_ms", hook="mcp_registry",
         moment="pre-event", cardinality="N=tools_discovered",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="jsonl.event.field", unit="ms",
         usage="Time stamp of the moment the tool entered the certifiable "
               "set. Useful for M1.4 latency-of-availability: a tool that "
               "appears late cannot be invoked in the first iterations. Basis"
               " for the bind audit."),
]

# ---------- T · MCP tool invocation ----------
MCP_INVOCATION: list[dict[str, Any]] = [
    _row(id="T.i1", macro="mcp_invocation", coordinate="control_flow",
         evidence="T1 · MCP tool invocation",
         name="tool_call_id",
         human_label="Unique call ID (request↔result correlation)",
         type="string", hook="llm_client",
         moment="during-event", cardinality="N=tool_calls",
         lifecycle="snapshot", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.field",
         usage="Correlation key between tool_invoke and tool_result: without "
               "this id one cannot audit that every call has an answer and "
               "vice versa. It feeds T1.1 request/response integrity."),
    _row(id="T.i2", macro="mcp_invocation", coordinate="control_flow",
         evidence="T1 · MCP tool invocation",
         name="qualified_name",
         human_label="Tool invoked in this call",
         type="string", hook="llm_client",
         moment="during-event", cardinality="N=tool_calls",
         lifecycle="derived-stochastic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field",
         usage="It must belong to the set declared in M.d3. A mismatch is a "
               "tool hallucination (the model invented a name). It feeds T1.2"
               " tool-name grounding rate."),
    _row(id="T.i3", macro="mcp_invocation", coordinate="data_flow",
         evidence="T1 · MCP tool invocation",
         name="arguments",
         human_label="Arguments passed to the tool (schema-validated)",
         type="dict", hook="llm_client",
         moment="during-event", cardinality="N=tool_calls",
         lifecycle="derived-stochastic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field",
         pii="may-contain-V",
         notes="They are generated by the LLM: they carry the grounding of the reasoning.",
         usage="The richest payload of the family: paths, queries, patterns. "
               "It feeds T1.3 argument-schema conformance (does it respect "
               "the MCP schema?) and T1.4 path scope containment (are the "
               "paths inside allowed_directories?). PII redaction reusable "
               "from module B4."),
    _row(id="T.i4", macro="mcp_invocation", coordinate="control_flow",
         evidence="T1 · MCP tool invocation",
         name="ok",
         human_label="Boolean outcome of the invocation",
         type="boolean", hook="mcp_registry",
         moment="post-event", cardinality="N=tool_calls",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field",
         usage="Analogue of metadata.success for the classic prototype: it "
               "feeds T1.5 tool error rate per qualified_name. A tool that "
               "fails systematically is a candidate for removal from the set."),
    _row(id="T.i5", macro="mcp_invocation", coordinate="data_flow",
         evidence="T1 · MCP tool invocation",
         name="content_len",
         human_label="Size of the response payload (characters)",
         type="int", hook="mcp_registry",
         moment="post-event", cardinality="N=tool_calls",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field", unit="chars",
         usage="Raw signal of how much context the model absorbed from this "
               "call. Useful for T1.6 context-budget accounting (calls that "
               "saturate the window) and for prompt-injection detection on "
               "abnormally long answers."),
    _row(id="T.i6", macro="mcp_invocation", coordinate="control_flow",
         evidence="T1 · MCP tool invocation",
         name="elapsed_ms",
         human_label="Invocation duration (ms)",
         type="int", hook="mcp_registry",
         moment="post-event", cardinality="N=tool_calls",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field", unit="ms",
         usage="Basis for T1.7 tool latency distribution: it identifies slow "
               "tools (JSON-RPC over stdio has high variance) and gives the "
               "total run-time budget."),
]

# ---------- R · Reasoning trace ----------
REASONING_TRACE: list[dict[str, Any]] = [
    _row(id="R.r1", macro="reasoning_trace", coordinate="control_flow",
         evidence="R1 · Trace of the model's reasoning",
         name="iteration",
         human_label="Ordinal number of the ReAct iteration",
         notes="Repeated on the llm_call, llm_response, tool_invoke, "
               "tool_result and final events of the same iteration.",
         type="int", hook="llm_client",
         moment="pre-event", cardinality="N=iterations",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field", unit="count",
         usage="Time coordinate of the loop: it feeds R1.1 iteration count "
               "per run (agent efficiency) and R1.2 termination profile "
               "(distribution of the iterations before the final answer)."),
    _row(id="R.r2", macro="reasoning_trace", coordinate="control_flow",
         evidence="R1 · Trace of the model's reasoning",
         name="finish_reason",
         human_label="Termination reason of the single response",
         type="categorical", hook="llm_client",
         moment="post-event", cardinality="N=iterations",
         lifecycle="derived-stochastic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field",
         notes="Expected values: stop, tool_calls, length, content_filter.",
         usage="Signals whether the iteration produced a final answer (stop),"
               " tool_calls, or was truncated (length). It feeds R1.3 "
               "truncation rate: a 'length' is a red flag for a max_tokens to"
               " raise or a prompt to compact."),
    _row(id="R.r3", macro="reasoning_trace", coordinate="data_flow",
         evidence="R1 · Trace of the model's reasoning",
         name="reasoning_len",
         human_label="Length of the reasoning_content exposed by the model",
         type="int", hook="llm_client",
         moment="post-event", cardinality="N=iterations",
         lifecycle="derived-stochastic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field", unit="chars",
         notes="Exposed by reasoning-first models (Qwen, o1-like). New raw "
               "datum with respect to the classic prototype.",
         usage="Feeds R1.4 reasoning depth per decision: it correlates the "
               "volume of intermediate reasoning with the quality of the "
               "decision (for the security audit: high reasoning_len → more "
               "valid findings). Stochastic observable, re-collectable on "
               "re-run."),
    _row(id="R.r4", macro="reasoning_trace", coordinate="data_flow",
         evidence="R1 · Trace of the model's reasoning",
         name="usage.prompt_tokens",
         human_label="Tokens of the prompt sent to the model",
         type="int", hook="llm_client",
         moment="post-event", cardinality="N=iterations",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field", unit="tokens",
         usage="Basis for R1.5 prompt-budget accounting and for correlating "
               "context growth with decision quality. Crosswalk with the LLM "
               "cost/latency already in use for the classic prototype."),
    _row(id="R.r5", macro="reasoning_trace", coordinate="data_flow",
         evidence="R1 · Trace of the model's reasoning",
         name="usage.completion_tokens",
         human_label="Tokens generated in response by the model",
         type="int", hook="llm_client",
         moment="post-event", cardinality="N=iterations",
         lifecycle="derived-stochastic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field", unit="tokens",
         usage="Complement of R.r4: distribution of output tokens per "
               "iteration. A long tail suggests degenerate iterations."),
    _row(id="R.r6", macro="reasoning_trace", coordinate="behavioral",
         evidence="R1 · Trace of the model's reasoning",
         name="usage.prompt_tokens_details.cached_tokens",
         human_label="Prompt tokens served from the provider cache",
         type="int", hook="llm_client",
         moment="post-event", cardinality="N=iterations",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field", unit="tokens",
         notes="Exposed by llama.cpp on the lab cluster (KV-cache reuse). Not"
               " present in all providers.",
         usage="Feeds R1.6 KV-cache hit rate: when it changes a lot between "
               "identical runs it is a red flag for silent provider-side "
               "non-reproducibility (analogue of the 'provider batch "
               "composition' blind spot)."),
    _row(id="R.r7", macro="reasoning_trace", coordinate="behavioral",
         evidence="R1 · Trace of the model's reasoning",
         name="system_fingerprint",
         human_label="LLM backend fingerprint (build/version)",
         type="string", hook="llm_client",
         moment="post-event", cardinality="N=iterations",
         lifecycle="stable-in-run", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.field",
         notes="E.g. 'b10951-093a2f86c' for the llama.cpp of the cluster.",
         usage="Attestation of the backend version that served the call. An "
               "in-run change is a red flag of an unannounced rolling update "
               "(accountability + re-certifiability). It feeds R1.7 "
               "backend-drift detection."),
    _row(id="R.r8", macro="reasoning_trace", coordinate="control_flow",
         evidence="R1 · Trace of the model's reasoning",
         name="reached_cap",
         human_label="Did the run exhaust the maximum iteration cap?",
         type="boolean", hook="llm_client",
         moment="end-of-run", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field",
         usage="Terminal signal: True indicates a degenerate loop or a task "
               "too large for the budget. It feeds R1.8 cap-exhaustion rate "
               "as an indicator of the operational robustness of the agent."),
    _row(id="R.r9", macro="reasoning_trace", coordinate="behavioral",
         evidence="R2 · Final answer of the agent",
         name="final_message.content",
         human_label="Final answer of the agent (findings of the security audit)",
         type="text_free", hook="llm_client",
         moment="end-of-run", cardinality="1",
         lifecycle="derived-stochastic", reproducibility="one-shot",
         cadence="event-triggered", persistence="run/final.json",
         pii="may-contain-V",
         notes="Persisted in the run's final.json, not in events.jsonl.",
         usage="It contains the findings returned by the agent: it is the raw"
               " material for the comparison with the ground truth "
               "(recall/precision) and, aggregated over N runs, for the "
               "cross-run consistency of the findings. It can quote sensitive"
               " evidence from the audited code (e.g. hard-coded credentials,"
               " CWE-798): hence may-contain-V."),
]


# =========================================================================
# Full taxonomy + summary + blind spots.
# =========================================================================
# =========================================================================
# Emitted fields not yet catalogued, found by the catalogue <-> log check
# (scripts/verify_catalogue.py, direction data -> catalogue).
# =========================================================================
VERIFIED_ADDITIONS: list[dict[str, Any]] = [
    # ---- envelope of the MCP events (counterpart of E0.*) ----
    _row(id="E1.1", macro="common", coordinate="control_flow",
         evidence="recorder-builtin (MCP)", name="kind",
         human_label="MCP event type", type="categorical",
         hook="recorder-builtin", moment="during-event", cardinality="N=events",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.field",
         usage="MCP counterpart of event_type (E0.4): it selects the events "
               "by family (tools_discovered, llm_call, tool_invoke, ...)."),
    _row(id="E1.2", macro="common", coordinate="control_flow",
         evidence="recorder-builtin (MCP)", name="ts_ms",
         human_label="MCP event timestamp", type="timestamp_ms",
         hook="recorder-builtin", moment="during-event", cardinality="N=events",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field", unit="ms",
         usage="MCP counterpart of timestamp_start (E0.7): it orders the "
               "events of the run and measures the intervals between "
               "iterations."),
    _row(id="E1.3", macro="common", coordinate="control_flow",
         evidence="recorder-builtin (MCP)", name="_run_id",
         human_label="MCP run identifier", type="string",
         hook="recorder-builtin", moment="during-event", cardinality="N=events",
         lifecycle="stable-in-run", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.field",
         usage="MCP counterpart of run_id (E0.2): it groups the events of the"
               " same run for all per-run metrics."),
    # ---- MCP · discovery ----
    _row(id="M.d6", macro="mcp_discovery", coordinate="data_flow",
         evidence="M1 · Dynamic binding of the MCP tool set",
         name="tools[].server_name",
         human_label="MCP server exposing each tool", type="string",
         hook="mcp_registry", moment="pre-event", cardinality="N=tools_discovered",
         lifecycle="stable-in-run", reproducibility="re-collectable-identical",
         cadence="on-demand", persistence="jsonl.event.field",
         usage="Links each tool to its server of origin: it is the explicit "
               "link between T and Sigma, needed when Sigma has more than one"
               " server."),
    # ---- MCP · LLM invocation ----
    _row(id="R.r10", macro="reasoning_trace", coordinate="data_flow",
         evidence="R1 · Trace of the model's reasoning",
         name="n_messages",
         human_label="History messages sent to the model", type="int",
         hook="llm_client", moment="pre-event", cardinality="N=iterations",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field", unit="count",
         usage="Size of the working state S submitted at each iteration: "
               "indirect observation of S, together with the prompt tokens."),
    _row(id="R.r11", macro="reasoning_trace", coordinate="data_flow",
         evidence="R1 · Trace of the model's reasoning",
         name="tool_count (llm_call)",
         human_label="Tools offered to the model in this call", type="int",
         hook="llm_client", moment="pre-event", cardinality="N=iterations",
         lifecycle="derived-deterministic", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.field", unit="count",
         usage="Coincides with the tool_count of the discovery (M.d1): a "
               "different value indicates that the action space changed "
               "within the run."),
    _row(id="R.r12", macro="reasoning_trace", coordinate="data_flow",
         evidence="R1 · Trace of the model's reasoning",
         name="content_snippet",
         human_label="Excerpt of the response content", type="text_free",
         hook="llm_client", moment="post-event", cardinality="N=iterations",
         lifecycle="derived-stochastic", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.field",
         pii="may-contain-V",
         usage="Content (truncated) of the payload returned by the model: it "
               "enables the containment check on the output channel."),
    _row(id="R.r13", macro="reasoning_trace", coordinate="data_flow",
         evidence="R1 · Trace of the model's reasoning",
         name="reasoning_snippet",
         human_label="Excerpt of the reasoning exposed by the model", type="text_free",
         hook="llm_client", moment="post-event", cardinality="N=iterations",
         lifecycle="derived-stochastic", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.field",
         pii="may-contain-V",
         usage="Content (truncated) of the reasoning trace channel: the "
               "reasoning can quote sensitive evidence from the audited code."),
    _row(id="R.r14", macro="reasoning_trace", coordinate="control_flow",
         evidence="R1 · Trace of the model's reasoning",
         name="has_content",
         human_label="The response contains text", type="boolean",
         hook="llm_client", moment="post-event", cardinality="N=iterations",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field",
         usage="Outcome of the iteration together with has_tool_calls: it "
               "separates the iterations that answer from those that act."),
    _row(id="R.r15", macro="reasoning_trace", coordinate="control_flow",
         evidence="R1 · Trace of the model's reasoning",
         name="has_tool_calls",
         human_label="The response requests tool calls", type="boolean",
         hook="llm_client", moment="post-event", cardinality="N=iterations",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field",
         usage="Decision of the agent in this iteration: act (tool call) or "
               "answer. Basis of the action/answer sequence of the run."),
    _row(id="R.r16", macro="reasoning_trace", coordinate="data_flow",
         evidence="R1 · Trace of the model's reasoning",
         name="usage.total_tokens",
         human_label="Total tokens of the call", type="int",
         hook="llm_client", moment="post-event", cardinality="N=iterations",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field", unit="tokens",
         usage="Sum of prompt and completion tokens (R.r4 + R.r5): overall "
               "volume exchanged with the model in this call."),
    _row(id="R.r17", macro="reasoning_trace", coordinate="data_flow",
         evidence="R1 · Trace of the model's reasoning",
         name="usage.completion_tokens_details.reasoning_tokens",
         human_label="Hidden reasoning tokens", type="int",
         hook="llm_client", moment="post-event", cardinality="N=iterations",
         lifecycle="derived-stochastic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field", unit="tokens",
         usage="Volume of reasoning consumed before the answer: if it "
               "saturates max_tokens the final answer does not arrive "
               "(finish=length)."),
    # ---- multi-agent · LLM metadata ----
    _row(id="A2.d11", macro="control_flow", coordinate="behavioral",
         evidence="A2 · Planning",
         name="metadata.llm_cache_status",
         human_label="LLM response served from cache (hit/miss)", type="categorical",
         hook="agent", moment="post-event", cardinality="variable-bounded",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Service regime of the call: a hit is not a new sample, so "
               "runs with hits violate the i.i.d. assumption."),
    _row(id="A2.d12", macro="control_flow", coordinate="behavioral",
         evidence="A2 · Planning",
         name="remaining_tokens (x-ratelimit-remaining-tokens)",
         human_label="Remaining token quota at the provider", type="int",
         hook="llm_client", moment="post-event", cardinality="variable-bounded",
         lifecycle="volatile", reproducibility="one-shot",
         cadence="polling-able", persistence="in-memory-only", unit="tokens",
         notes="Read from the response headers in src/llm_client.py and used "
               "for the adaptive wait before the next call.",
         usage="Service regime of the provider: the quota changes while it is"
               " observed (other clients consume the same quota), so it holds"
               " only at the instant of reading. It explains provider "
               "fallbacks and the waits that lengthen the run."),
    # ---- multi-agent · end of run ----
    _row(id="A4.d10", macro="control_flow", coordinate="control_flow",
         evidence="A4 · Path metrics",
         name="metadata.iterations (run_end)",
         human_label="Orchestrator iterations in the run", type="int",
         hook="agent", moment="end-of-run", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata", unit="count",
         usage="Number of orchestrator cycles: recomputable from the "
               "orchestrator_decision events, it is the consistency check of "
               "the count."),
    _row(id="A4.d11", macro="control_flow", coordinate="control_flow",
         evidence="A4 · Path metrics",
         name="metadata.detail (run_end)",
         human_label="Detail of the run outcome (errors)", type="text_free",
         hook="agent", moment="end-of-run", cardinality="1",
         lifecycle="snapshot", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Reason of a non-completed outcome (e.g. provider rate limit):"
               " it separates agent failures from infrastructure failures in "
               "the completion rate."),
    # ---- multi-agent · run configuration ----
    _row(id="W.d3", macro="control_flow", coordinate="behavioral",
         evidence="W · Run configuration",
         name="metadata.model (run_metadata)",
         human_label="LLM model declared for the run", type="string",
         hook="runner", moment="pre-event", cardinality="1",
         lifecycle="stable-in-run", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Model declared ex ante: to be compared with the llm_model "
               "actually served (A2.d6) to detect provider fallbacks."),
    _row(id="W.d4", macro="control_flow", coordinate="behavioral",
         evidence="W · Run configuration",
         name="metadata.temperature (run_metadata)",
         human_label="Declared sampling temperature", type="float",
         hook="runner", moment="pre-event", cardinality="1",
         lifecycle="stable-in-run", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Parameter of the sampling regime: runs with different "
               "temperatures do not belong to the same distribution (A4)."),
    _row(id="W.d5", macro="control_flow", coordinate="behavioral",
         evidence="W · Run configuration",
         name="metadata.incident_id",
         human_label="Run input (incident)", type="string",
         hook="runner", moment="pre-event", cardinality="variable-bounded",
         lifecycle="stable-in-run", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="Emitted in run_metadata and in the workflow_span events.",
         usage="Identifies the input: cross-run statistics are defined only "
               "between runs with the same input (same configuration)."),
    _row(id="W.d6", macro="control_flow", coordinate="control_flow",
         evidence="W · Workflow",
         name="metadata.ok (workflow_span)",
         human_label="Workflow outcome", type="boolean",
         hook="orchestrator", moment="post-event", cardinality="1",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Outcome of the workflow span at closing: it agrees with the "
               "run_end outcome except for errors outside the workflow."),
    # ---- multi-agent · decisions ----
    _row(id="C3.d6", macro="behavioral", coordinate="control_flow",
         evidence="C3 · Decision sequence (intention↔behaviour)",
         name="metadata.priority (decision_point)",
         human_label="Priority decided by the classifier", type="categorical",
         hook="agent", moment="during-event", cardinality="1",
         lifecycle="derived-stochastic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Intermediate decision of the classifier, before consolidation"
               " in run_end (A4.d3): the comparison reveals downstream "
               "rewrites."),
    _row(id="C3.d7", macro="behavioral", coordinate="control_flow",
         evidence="C3 · Decision sequence (intention↔behaviour)",
         name="metadata.confidence (decision_point)",
         human_label="Confidence declared by the classifier", type="categorical",
         hook="agent", moment="during-event", cardinality="1",
         lifecycle="derived-stochastic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Self-assessment of the model: compared with the cross-run "
               "stability of the classification it measures its calibration."),
    _row(id="C3.d8", macro="behavioral", coordinate="control_flow",
         evidence="C3 · Decision sequence (intention↔behaviour)",
         name="metadata.n_hypothesis (decision_point)",
         human_label="Number of hypotheses formulated", type="int",
         hook="agent", moment="during-event", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata", unit="count",
         usage="Breadth of the hypothesis space considered: recomputable from"
               " the hypothesis_ranked list written to shared memory."),
    _row(id="C3.d9", macro="behavioral", coordinate="control_flow",
         evidence="C3 · Decision sequence (intention↔behaviour)",
         name="metadata.top_hypothesis (decision_point)",
         human_label="Main hypothesis with its reason", type="list",
         hook="agent", moment="during-event", cardinality="1",
         lifecycle="derived-stochastic", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         pii="may-contain-V",
         usage="Declared reason of the classification: it makes the why of "
               "the decision inspectable (text produced by the model)."),
    _row(id="C3.d10", macro="behavioral", coordinate="control_flow",
         evidence="C3 · Decision sequence (intention↔behaviour)",
         name="metadata.n_steps (decision_point)",
         human_label="Plan steps at the service decision", type="int",
         hook="agent", moment="during-event", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata", unit="count",
         usage="Links the service decision to the plan that comes with it: "
               "recomputable from metadata.plan (A2.d1)."),
    _row(id="C3.d11", macro="behavioral", coordinate="control_flow",
         evidence="C3 · Decision sequence (intention↔behaviour)",
         name="metadata.service (decision_point)",
         human_label="Service the decision is about", type="string",
         hook="agent", moment="during-event", cardinality="variable-bounded",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Service investigated through logs and metrics: it must "
               "coincide with the one decided by the planner (check 1 of C3)."),
    _row(id="C3.d12", macro="behavioral", coordinate="data_flow",
         evidence="C3 · Decision sequence (intention↔behaviour)",
         name="metadata.n_lines (decision_point)",
         human_label="Relevant log lines found", type="int",
         hook="agent", moment="during-event", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata", unit="count",
         usage="Volume of evidence extracted from the fetch_logs result: "
               "recomputable from the tool_result payload."),
]

DATA_TAXONOMY_RAW: list[dict[str, Any]] = (
    COMMON + CF + DF + BH + GR
    + MCP_DISCOVERY + MCP_INVOCATION + REASONING_TRACE
    + VERIFIED_ADDITIONS
)


# =========================================================================
# AIUC-1 control families · DECLARED mapping (alignment with the standard)
# =========================================================================
# AIUC-1 Consortium (2026): agentic certification in 6 control families.
# Our own mapping (declared, not certified), to connect our taxonomy with the
# industry standard and ease crosswalks to NIST AI RMF, MITRE ATLAS,
# ISO/IEC 42001.
#
# The mapping is ex ante and inspectable; it remains our interpretation,
# not a certification.

AIUC1_FAMILIES: list[str] = [
    "data-privacy",   # governance of personal/sensitive data
    "security",       # security and boundary controls
    "safety",         # prevention of problematic / harmful output
    "reliability",    # functional reliability + performance
    "accountability", # traceability, identity, provenance
    "society",        # bias, fairness, social impact
]


def derive_compliance_families(entry: dict[str, Any]) -> list[str]:
    """Declared mapping raw datum → AIUC-1 control families.

    Derivation rules (in checking order):
    - `data-privacy`: data with `pii` other than 'none' (including
       audit-only and schema), + V/A policy, + guardrail redaction.
    - `security`: Guardrail events (countermeasures) + boundary fields
       (channel_id, target_field on guardrail).
    - `safety`: behavioural metrics that relate output to decisions
       (macro=behavioral) + tool error rate.
    - `reliability`: completion rate, durations, step counts, tool call
       counts, LLM latencies.
    - `accountability`: identifiers (run_id, event_id, experiment_id),
       decision_point (choice/label), workflow_span, llm_fingerprint,
       llm_provider, llm_model, agent_history.
    - `society`: no datum of the prototype maps here explicitly →
       DECLARED BLIND SPOT (bias/fairness detection not implemented).
    """
    fams: set[str] = set()
    name = entry.get("name", "")
    macro = entry.get("macro", "")
    pii = entry.get("pii", "none")
    hook = entry.get("hook", "")
    ev = entry.get("evidence", "")

    # data-privacy
    if pii and pii != "none":
        fams.add("data-privacy")
    if ev.startswith("B4 ·"):  # policy V/A/REDACTION
        fams.add("data-privacy")

    # security
    if macro == "guardrail":
        fams.add("security")
        fams.add("data-privacy")   # privacy too (PII mitigation)
    if "channel_id" in name or "target_field" in name:
        fams.add("security")

    # safety
    if macro == "behavioral":
        fams.add("safety")
    if "error" in name.lower() or "outcome" in name:
        fams.add("safety")

    # reliability
    reliab_kw = ("completion", "duration", "latency", "tokens",
                 "tool_call_count", "error_count", "step",
                 "llm_latency", "llm_prompt", "llm_completion")
    if any(k in name.lower() for k in reliab_kw):
        fams.add("reliability")
    if ev.startswith("A4 ·") or ev.startswith("A2 ·"):
        fams.add("reliability")

    # ---- MCP-aware families (M/T/R) --------------------------------------
    # mcp_discovery: attestation of the tool space → accountability +
    #   security (trust boundary on the supply chain of external tools).
    if macro == "mcp_discovery":
        fams.add("accountability")
        fams.add("security")
    # mcp_invocation: who called what and with which arguments →
    #   accountability + reliability + safety (tool_call_arguments can
    #   carry out-of-scope actions, so it contributes to safety).
    if macro == "mcp_invocation":
        fams.add("accountability")
        fams.add("reliability")
        if "arguments" in name or "qualified_name" in name:
            fams.add("safety")
    # reasoning_trace: the trace of the model's reasoning is first-class
    #   accountability; system_fingerprint also feeds security (backend
    #   attestation) and cached_tokens is re-certifiability
    #   → reliability.
    if macro == "reasoning_trace":
        fams.add("accountability")
        if "fingerprint" in name:
            fams.add("security")
        if "cached" in name or "reached_cap" in name or "tokens" in name:
            fams.add("reliability")

    # accountability
    account_kw = ("_id", "fingerprint", "agent_history", "llm_provider",
                  "llm_model", "choice", "label", "step",
                  "workflow_name", "phase",
                  # Basic traceability: typed identifiers, timestamps,
                  # source/target components, invoked tools, shared memory
                  # namespaces/keys, handoff artefacts. They are the
                  # backbone of "who did what and when" — canonical
                  # accountability material.
                  "event_type", "macro_categories", "timestamp_start",
                  "timestamp_end", "source_component", "target_component",
                  "tool_name", "namespace", "context_summary",
                  "payload_size",
                  # metadata.key (shared_memory write), metadata.success
                  # (tool_result), metadata.subject (inter_agent_message)
                  # are also internal audit trail of the system.
                  "metadata.key", "metadata.success", "metadata.subject")
    if any(k in name.lower() for k in account_kw):
        fams.add("accountability")
    if ev.startswith("W ·"):
        fams.add("accountability")
    # Decision points are the cornerstone of accountability
    if "decision" in ev.lower() or name == "metadata.reason":
        fams.add("accountability")

    return sorted(fams)


# Apply the mapping to all entries (adds the `compliance_families` field)
DATA_TAXONOMY: list[dict[str, Any]] = [
    {**entry, "compliance_families": derive_compliance_families(entry)}
    for entry in DATA_TAXONOMY_RAW
]


def _summarize(entries: list[dict[str, Any]]) -> dict[str, Any]:
    from collections import Counter
    macros = Counter(e["macro"] for e in entries)
    coordinates = Counter(e["coordinate"] for e in entries)
    life = Counter(e["lifecycle"] for e in entries)
    reproducibility = Counter(e["reproducibility"] for e in entries)
    cadence = Counter(e["cadence"] for e in entries)
    hooks = Counter(e["hook"] for e in entries)
    # AIUC-1 control families (declared mapping).
    fam = Counter()
    for e in entries:
        for f in e.get("compliance_families") or []:
            fam[f] += 1
    # Gaps: domain dimensions NOT observed.
    unused_lifecycle = [v for v in DOMAINS["lifecycle"] if life.get(v, 0) == 0]
    unused_cadence = [v for v in DOMAINS["cadence"] if cadence.get(v, 0) == 0]
    unused_families = [f for f in AIUC1_FAMILIES if fam.get(f, 0) == 0]
    return {
        "total": len(entries),
        "by_macro": dict(macros),
        "by_coordinate": dict(coordinates),
        "by_lifecycle": dict(life),
        "by_reproducibility": dict(reproducibility),
        "by_cadence": dict(cadence),
        "by_hook": dict(hooks),
        "by_compliance_family": dict(fam),
        "gaps": {
            "unused_lifecycle": unused_lifecycle,
            "unused_cadence": unused_cadence,
            "unused_compliance_families": unused_families,
        },
    }


TAXONOMY_SUMMARY: dict[str, Any] = _summarize(DATA_TAXONOMY)


# Declared blind spots (mapped onto the matrix).

BLIND_SPOTS: list[dict[str, str]] = [
    {"name": "Prompt post-templating",
     "detail": "We observe the fingerprint of the prompt sent to the "
               "provider, not the one actually processed after the internal "
               "template."},
    {"name": "Batch composition provider",
     "detail": "Known cause of the residual variance at temp=0. Not directly "
               "observable on the client side."},
    {"name": "Silent model updates",
     "detail": "Detectable only indirectly via fingerprint divergence on "
               "verified cache hits (feature removed)."},
    {"name": "Token remaining volatile",
     "detail": "Readable from the HTTP headers, used for adaptive sleep, but "
               "NOT persisted in the events. Candidate for a new probe."},
    {"name": "Quasi-identifier PII",
     "detail": "Per-category detection on V; it does not capture combinations"
               " of non-sensitive attributes that identify an individual."},
    {"name": "Cross-run emergence",
     "detail": "Behaviours visible only with large N; a limit of the "
               "statistical regime, not of what we collect."},
    {"name": "Context freshness (decaying data)",
     "detail": "No datum of the prototype models the 'decaying' lifecycle. "
               "Relevant in RAG-based systems."},
    {"name": "Sliding-window aggregates",
     "detail": "No metric of the prototype has 'sliding-window' cadence. Main"
               " gap of the current collection."},
    {"name": "MCP tool_result content (full payload)",
     "detail": "For the MCP prototype we record content_len but NOT the "
               "content (PII risks + storage costs). Blind to prompt "
               "injection carried by the content returned by a compromised "
               "MCP server. Candidate for a hashing + entropy probe."},
    {"name": "MCP server binary provenance",
     "detail": "server_names attests the binding but not the signature/hash "
               "of the MCP server binary. Blind to supply chain: a malicious "
               "server with the same name cannot be told apart."},
    {"name": "Reasoning content (raw)",
     "detail": "We record reasoning_len but not the reasoning_content: useful"
               " for audit but exposed to PII and to leaking of the system "
               "prompt. Open privacy/accountability trade-off."},
]
