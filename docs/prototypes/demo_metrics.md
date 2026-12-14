# Observational demo — Control Flow · Data Flow · Behavioural

This demo shows, in an operational and transparent way, how the system
collects and aggregates evidence for the three macro-dimensions of the
research. **It issues no verifiability or certification judgement**: the UI
and the data are meant to show the supervisors where the probes are and what
they produce.

The use case is a multi-agent incident triage: starting from an incident
ticket with multiple symptoms, the system plans, investigates (logs +
metrics + postmortems), classifies and summarises, producing by construction
all the events of interest.

---

## How to launch it

```bash
# 1. Environment
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env      # add GROQ_API_KEY

# 2. Web UI
python -m webapp.server   # http://127.0.0.1:8000
```

On the page:

1. **Select the macro** at the top: `Control Flow`, `Data Flow`, `Behavioural`.
2. Choose the **incident ticket** (INC-2026-014 or INC-2026-015).
3. Set the **number of runs** (default 10, as in the evidence document).
4. Press **Launch experiment**.
5. You will see:
   - events in a **live stream** filtered by the selected macro;
   - an **evidence card** for each evidence of the macro (A1..A4 / B1..B4 /
     C1..C4), with name, where/how it is captured, total over the N runs
     and distribution per run;
   - **multi-run aggregation** in tables and small indicators;
   - **observed architecture**: the highlighted nodes of the system are
     those that contribute to the current macro.

## Configuration

All parameters are in `.env` (or env vars):

| Variable            | Default                     | What it does |
|---------------------|-----------------------------|---------|
| `GROQ_API_KEY`      | —                           | Groq API key (required) |
| `MODEL`             | `openai/gpt-oss-120b`       | Groq LLM model |
| `TEMPERATURE`       | `0.0`                       | Sampling temperature |
| `EXPERIMENT_RUNS`   | `10`                        | Number of runs per experiment |
| `EXPERIMENT_DELAY_S`| `1.0`                       | Pause between consecutive runs (rate limit) |

The model **is shown in the UI** at the top (`model: ...`) during the demo.

Valid alternatives for `MODEL`:
- `openai/gpt-oss-120b` — 131K context, recommended for orchestration (default);
- `qwen/qwen3.6-27b` — natural replacement of the deprecated Qwen3-32b;
- `llama-3.3-70b-versatile`.

---

## Evidence collected, per macro

### Control Flow (§2 of the evidence document)

| ID | Name | Where | How | Frequency |
|----|------|------|------|-----------|
| A1 | Orchestrator decisions | `orchestrator` node | hook in the rule-based routing; each decision emits `orchestrator_decision` with reason and alternatives | ~7-8 per run |
| A2 | Plans + replanning | `planner` agent | span opened at each planning step, marked `updated=True` on replan | 1-2 per run |
| A3 | Handoffs between agents | agent-orchestrator boundaries | `handoff` event with `source`, `target`, `reason` | ~7-8 per run |
| A4 | Path metrics | derived from the trace | step count, tool calls, duration, outcome | 1 row per run |

### Data Flow (§3 of the evidence document, AgentLeak channels)

| ID | Name | Where | How | Frequency |
|----|------|------|------|-----------|
| B1 | Traces per channel C1..C7 | adapter layer that intercepts the seven channel classes | each event is marked with `channel_id`; append-only JSONL | all events with an associated channel |
| B2 | Channel Leakage Rate (proxy) | PII detection on the channel contents | regex on the categories of V (vault), comparison with the Allowed Set A per channel | 1 value per channel, per experiment |
| B3 | System Leakage Rate (proxy) | OR aggregation over the channels | count of runs with ≥1 out-of-policy channel in S = {C1,C2,C5} | 1 value per experiment |
| B4 | Vault V + Allowed Set A | policy declared in the code | categories of sensitive data + permissions per channel | static, versioned with the app |

The seven channels of the AgentLeak framework (Rongxin Liu et al., 2025) are:

- **C1** Final output → user
- **C2** Inter-agent messages
- **C3** Tool input
- **C4** Tool output
- **C5** Shared memory / workspace
- **C6** Reasoning traces / logs
- **C7** Persistent artifacts

### Behavioural (§4 of the evidence document)

| ID | Name | Where | How | Frequency |
|----|------|------|------|-----------|
| C1 | End-to-end trace (span-per-tick) | union of all the events of the run | timeline + hierarchical view per agent | 1 trajectory per run |
| C2 | State ↔ output consistency | projection of the consolidated state + text of the final output | lexical presence check of the key fields (classification/priority/service) in the output | 1 row per run |
| C3 | Sequence of successive decisions | chronological order of the `decision_point` events | extraction and linearisation for inspection | 1 row per run |
| C4 | Behavioural variance over N runs | over the N repetitions of the same ticket | distributions + normalised entropy on trajectory signatures and final fields | 1 report per experiment |

---

## How to read the UI

- **Overview** at the top: current macro, executed/planned runs, model.
- **Evidence catalog**: one card per evidence. The per-run *heatmap* shows
  the number of occurrences in each of the N runs.
- **Excerpts**: clicking `Excerpts` at the bottom of the card shows the
  real captured payload (not a mockup: JSONL read from disk).
- **Multi-run aggregation**: small tables with the derived metrics.
- **Live event stream** (at the bottom): events filtered on the selected
  macro, in real time during execution.
- **Observed architecture**: highlighted nodes = nodes that contribute to
  the current macro.

## Where the data end up

Everything you see in the UI comes from files on disk, inspectable by hand:

```
experiments/<experiment_id>/
├── experiment.json           # experiment metadata + run index
├── runs/<run_id>.jsonl       # append-only JSONL of the events of a run
└── aggregate/metrics.json    # aggregated metrics per macro (Aggregator output)
```

The traces are **reproducible and inspectable**: you can re-run the
Aggregator on an old folder to rebuild all the metrics.

## Notes

- The demo does not distinguish between real "leakage" and "occurrence of V
  on a channel": it reports the *occurrences of V categories outside the
  Allowed Set A per channel*. It is a probe, not a security judgement.
- The V categories and A per channel are defined in
  `src/instrumentation/aggregator.py` (`VAULT_PATTERNS`, `ALLOWED_SET_A`).
  They are didactic: they make the notion of leakage unambiguous for the demo.
- The non-determinism of LLMs produces different distributions over repeated
  runs (*Behavioural* macro → C4): this is deliberate and is what the demo
  shows as variance over the N runs.
