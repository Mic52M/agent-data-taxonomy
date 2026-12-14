# src/demo · multi-agent prototype (incident triage)

A service-desk technician opens an incident with several symptoms. The
system reads the ticket, collects evidence from different sources (logs,
metrics, past postmortems), classifies the incident, and proposes a
technical report with actions.

The goal of the prototype is to produce, in every run, a rich set of
observable events on the three coordinates (control flow, data flow,
behavioural flow). Solving the task well is not the goal.

## Files

| File | Content |
|---|---|
| `agents.py` | The seven agents as factories of LangGraph nodes: reader, planner, log investigator, metrics analyst, postmortem retriever, classifier, summarizer. Planner, classifier and summarizer call the LLM; the others are deterministic (tool and logic). |
| `orchestrator.py` | The routing rules (`ROUTING_RULES`, an ordered list of `(condition, target, reason)` predicates), the branching (metrics first for performance symptoms, logs first for errors) and the orchestrator node. |
| `graph.py` | The hub-and-spoke LangGraph graph: `START -> orchestrator -> {chosen agent} -> orchestrator -> ... -> END`. |
| `tools.py` | The four tools: `read_incident`, `fetch_logs`, `fetch_metrics`, `query_postmortems`. They read from `data/demo/`. |
| `state.py` | `IncidentState` (Pydantic schema of the graph state) and `SharedWorkspace` (shared memory). |
| `behavioural_policy.py` | Declared thresholds that turn a behavioural metric into a three-level verdict (coherent, acceptable, unacceptable). |
| `topology.py` | Declared topology and rules of the system, the expected model against which the observed control flow is compared. |
| `prompts.py` | System prompts of the LLM agents. |
| `runner.py` | Multi-run runner: N independent runs of the same ticket within one `experiment_id`, event sinks for the dashboard, aggregation at the end of the batch. |

## Dependencies

- `src/instrumentation/`: event collection and aggregation (`recorder.tool_call(...)`, `recorder.decision_point(...)`, ...);
- `src/config.py`: dataset paths and model configuration;
- `src/llm_client.py`: multi-provider client (Groq, Cerebras);
- `src/parsing.py`: JSON extraction from LLM outputs.

## Data

`data/demo/incidents.json`, `data/demo/app_logs.json`,
`data/demo/metrics.json`, `data/demo/postmortems.json` (synthetic).
