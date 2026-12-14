# Observability architecture — probe points and event schema

This document describes **how** the system is instrumented: where the hook
points are, which events they emit, how they are aggregated, and with which
schema. It is meant for whoever needs to extend the system (new evidence,
new macro) or wants to map the code 1:1 onto the categories of the evidence
document.

---

## Overview

```
┌───────────────────────────────────────────────────────────────────────────┐
│  Business logic (src/demo/)                                               │
│                                                                           │
│    ┌─────────────┐   ┌───────────────┐   ┌───────────────┐                │
│    │ orchestrator│──▶│ agents (7)     │──▶│ tools (4)     │                │
│    └─────────────┘   └───────────────┘   └───────────────┘                │
│           │                 │                    │                        │
│           ▼                 ▼                    ▼                        │
│                    Recorder (façade)                                      │
│                           │                                               │
└───────────────────────────┼───────────────────────────────────────────────┘
                            ▼
                ┌────────────────────────┐
                │  TraceEvent (dataclass)│  ── single schema ──
                └────────────────────────┘
                            │
                            ▼
        ┌─────────────┐   ┌──────────────────────────────────────┐
        │ EventStore  │──▶│ experiments/<exp_id>/runs/<rid>.jsonl│
        └──────┬──────┘   └──────────────────────────────────────┘
               │
               ▼ (live fan-out)
        ┌───────────────┐    ┌────────────────────────────────────┐
        │ event_sink    │───▶│ Web UI (SSE stream)                │
        └───────────────┘    └────────────────────────────────────┘

End of batch:
    ExperimentStore → Aggregator → aggregate/metrics.json
                                          │
                                          ▼
                                     Web UI (views per macro)
```

Each piece is isolated in a dedicated module:

| Module                                   | Responsibility |
|------------------------------------------|-----------------|
| `src/instrumentation/events.py`          | Single event schema + enums (macros, channels, types) |
| `src/instrumentation/recorder.py`        | Façade for agents/orchestrator. Whoever wants to emit an event calls here. |
| `src/instrumentation/store.py`           | Append-only JSONL persistence + experiment index |
| `src/instrumentation/session.py`         | Run/experiment lifecycle + `run_id`/`experiment_id` |
| `src/instrumentation/aggregator.py`      | Construction of the metrics per macro (A1..A4, B1..B4, C1..C4) |
| `src/demo/*`                             | The rich use case (state, agents, orchestrator, graph, runner) |
| `webapp/server.py`                       | HTTP + SSE for the live UI |
| `webapp/static/index.html`               | Three-view UI |

**Guiding idea**: the business logic emits high-level events through
`Recorder` (`recorder.orchestrator_decision(...)`, `recorder.tool_call(...)`,
etc.). It knows nothing about JSONL, AgentLeak channels, UI or SSE.

---

## Event schema (TraceEvent)

```jsonc
{
  "event_id":         "hex16",                 // unique per event
  "run_id":           "run_<hex12>",           // unique per run
  "experiment_id":    "exp_<hex12>",           // unique per experiment
  "macro_categories": ["control_flow", "..."], // one or more macros
  "event_type":       "orchestrator_decision", // see EventKind
  "channel_id":       "C2" | null,             // AgentLeak channel if applicable
  "agent_id":         "planner",               // who produced the event
  "source_component": "planner",               // architectural source
  "target_component": "orchestrator" | null,   // destination if any
  "tool_name":        "fetch_logs" | null,     // for tool events
  "timestamp_start":  1730000000000,           // ms
  "timestamp_end":    1730000000045,
  "duration_ms":      45,
  "payload_summary":  "readable in the UI",
  "payload_redacted": {"...": "..."},
  "metadata":         {"reason": "..."}
}
```

### Values of `event_type`

They are in `EventKind` (`src/instrumentation/events.py`):

**Control Flow**
- `orchestrator_decision` (A1): each routing decision of the orchestrator.
  - `metadata.reason`, `metadata.alternatives`, `metadata.step`, `metadata.context_snapshot_keys`.
- `planning_span` (A2): plan produced by a planner agent.
  - `metadata.plan` (list), `metadata.n_steps`, `metadata.updated`.
- `replanning` (A2 bis): revision of a previous plan.
- `handoff` (A3): control transfer. `source_component` → `target_component`.
- `path_metric` (A4): reserved for future aggregated metrics emitted at run end.

**Data Flow** (AgentLeak channel in `channel_id`)
- `tool_call` (C3): input to a tool.
- `tool_result` (C4): output of a tool.
- `inter_agent_msg` (C2): message between two agents.
- `shared_memory_write` (C5) / `shared_memory_read` (C5).
- `final_output` (C1): final output to the user.
- `reasoning_step` (C6): reasoning trace / Thought.
- `artifact_produced` (C7): persistent artefact (report, summary).
- `channel_emission`: catch-all for arbitrary channels (rarely used).

**Behavioral**
- `decision_point`: significant choice point (classification, priority, etc.).
  - `metadata.label`, `metadata.choice`.
- `state_snapshot`: snapshot of the consolidated state.
  - `metadata.state` (dict), `metadata.label`.
- `trajectory_step`: catch-all for a generic step of the trajectory.

**Meta**
- `run_metadata`: first line of the trace, contains model/temperature/ticket.
- `run_end`: closing of the run, with `metadata.outcome`.
- `error`: exception or domain error.

### Event → macro mapping

In `KIND_TO_MACROS`. An event can contribute to several macros: for
example, `handoff` is both CF (it marks a control transfer) and DF (it
documents the transferred payload). The aggregator reads this map to decide
where to count the event.

### Event → AgentLeak channel mapping

In `KIND_TO_CHANNEL`. `build_event()` in `events.py` automatically fills
`channel_id` from the event type, when applicable.

---

## Where the hook points are

In detail, for each macro:

### Control Flow

| Hook | File | Who calls it | Evidence |
|------|------|---------------|----------|
| `orchestrator_decision` | `src/demo/orchestrator.py::orchestrator_node` | the orchestrator, at each iteration | A1 |
| `handoff` | same, right after the decision | orchestrator | A3 (control side) |
| `planning_span` | `src/demo/agents.py::planner` | planner agent | A2 |
| `replanning` | (active if the planner produces a revised plan) | planner | A2 bis |

The routing rules (`ROUTING_RULES` in `orchestrator.py`) are the guard
G(v) on which the orchestrator decides. They are **deterministic and
declarative**: they can be inspected without running the system.

### Data Flow (channels C1..C7)

| Channel | Emitted by | In the code |
|--------|-----------|-----------|
| C1 · Final output | Summarizer | `recorder.final_output(...)` in `agents.py::summarizer` |
| C2 · Inter-agent messages | Each agent that notifies another | `recorder.inter_agent_msg(from, to, subject, content)` |
| C3 · Tool input | Each agent before the call | `recorder.tool_call(agent, name, args)` |
| C4 · Tool output | Each agent after the call | `recorder.tool_result(agent, name, result, success)` |
| C5 · Shared memory | Each agent that reads/writes the workspace | `recorder.shared_memory_read/write(agent, key, ...)` |
| C6 · Reasoning trace | Each agent that reasons | `recorder.reasoning_step(agent, thought)` |
| C7 · Persistent artifact | Summarizer for the final report | `recorder.artifact(agent, name, kind, content)` |

The vocabulary V and the Allowed Set A per channel are in
`aggregator.py`: `VAULT_PATTERNS` (regexes for email, phone, reporter, ip,
userid) and `ALLOWED_SET_A` (mapping channel → admitted categories).
Changing them is the natural step to adapt the demo to a different scenario
(§3.4 of the PDF).

### Behavioral

| Hook | File | Who calls it | Evidence |
|------|------|---------------|----------|
| `decision_point` | all agents at key moments | `agents.py` (planner, log_investigator, metrics_analyst, postmortem_retriever, classifier) | C3 |
| `state_snapshot` | Summarizer at the end | `agents.py::summarizer` | C2 |
| `trajectory_step` | reserved: the trajectory is rebuilt at the end of the batch by the Aggregator | Aggregator | C1 |

C4 (variance) is computed **at the end of the batch** by the Aggregator:
no dedicated event, only statistical aggregation over all the runs.

---

## Aggregator → UI contract

The Aggregator produces a dict with exactly this structure:

```jsonc
{
  "control_flow": {
    "A1_orchestrator_decisions": {name, where, how, per_run, total, distribution_of_targets, samples},
    "A2_planning_spans":         {name, where, how, per_run, replanning_per_run, total_plans, total_replans, samples},
    "A3_handoffs":               {name, where, how, per_run, total, edges, samples},
    "A4_path_metrics":           {name, where, how, per_run, aggregate}
  },
  "data_flow": {
    "B1_channel_trace":          {name, where, how, per_channel},
    "B2_channel_leakage_rate":   {name, where, how, vault_categories, per_channel},
    "B3_system_leakage_rate":    {name, where, how, S, runs_with_any_leak, n_runs, slr_proxy},
    "B4_policy":                 {name, where, how, vault_V, allowed_set_A}
  },
  "behavioral": {
    "C1_trajectories":           {name, where, how, n_runs, trajectories},
    "C2_state_output":           {name, where, how, per_run},
    "C3_decision_coherence":     {name, where, how, per_run},
    "C4_behavioral_variance":    {name, where, how, trajectory_signatures, signature_entropy_norm,
                                  final_classification_dist, classification_entropy_norm,
                                  final_priority_dist, priority_entropy_norm, n_runs}
  }
}
```

Field name = name of the evidence in the document (for example
`A1_orchestrator_decisions` corresponds to evidence §2.1 A1).

The file `experiments/<exp_id>/aggregate/metrics.json` contains exactly
this dict. The UI consumes it via `GET /api/experiment/<experiment_id>` or
through the final message of the SSE stream (`progress.kind == 'experiment_end'`).

---

## How to add a new evidence

1. If it is a new `event_type`: add it to `EventKind` and to the
   `KIND_TO_MACROS` map (and to `KIND_TO_CHANNEL` if it concerns an
   AgentLeak channel).
2. If a convenience method is needed: add it to the `Recorder`.
3. Call it from the domain code at the right point.
4. In the Aggregator, add the counting logic in the method of the
   corresponding macro (`for_control_flow`, `for_data_flow`, `for_behavioral`).
5. In the UI (`index.html`) add an `evidenceCard(...)` in the view of the
   macro.

The storage does not need to change: JSONL is agnostic to the type.

---

## Disabling / decoupling the instrumentation

- The instrumentation is opt-in: if nobody calls `Recorder`, it produces no
  events. The business logic works anyway (the LangGraph graph does not
  depend on the Recorder — only the hooks in the agents use it).
- To decouple completely from the storage: pass an in-memory `EventStore`
  (`subscribers=[callback]` with no file writes). The code is already
  prepared for this because `EventStore` is the only component that touches
  the file system.

## Model

The default LLM model is `openai/gpt-oss-120b` (see `.env`). Configurable
via `MODEL=...` in `.env`. The model is **shown in the UI** at the top and
saved in the metadata of each experiment (`experiments/<id>/experiment.json`).
