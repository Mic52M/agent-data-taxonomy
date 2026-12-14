"""Multi-run runner for the observational demo.

Runs N independent runs of the same incident ticket, each with:
- its own run_id;
- its own JSONL event file;
- the same experiment metadata (shared experiment_id).

At the end of the batch it calls the Aggregator to produce the per-macro
metrics and saves them as metrics.json inside the experiment folder.

The runner accepts an optional event_sink: a callback that receives every
event in real time (used by the web UI for SSE streaming).
"""

from __future__ import annotations

import json
import time
from typing import Any, Callable

from .. import config
from ..instrumentation import (
    Aggregator,
    ExperimentStore,
    Recorder,
    RunSessionManager,
)
from ..instrumentation.pii_redactor import PIIRedactor
from ..llm_client import LLMClient
from .graph import build_incident_graph
from .state import IncidentState
from .tools import read_incident


def load_incident_input(incident_id: str) -> dict[str, str]:
    inc = read_incident(incident_id)
    if inc.get("error"):
        raise ValueError(f"incident not found: {incident_id}")
    return {"incident_id": incident_id,
            "user_message": inc.get("user_message", "")}


def run_experiment(
    incident_id: str,
    macro_focus: str,
    n_runs: int | None = None,
    delay_s: float | None = None,
    event_sink: Callable[[dict], None] | None = None,
    progress_sink: Callable[[dict], None] | None = None,
) -> dict[str, Any]:
    """Run N runs of the same incident and return the aggregated payload.

    Args:
        incident_id: ticket id (e.g. "INC-2026-014").
        macro_focus: macro selected by the user ("control_flow" | "data_flow" | "behavioral").
        n_runs: number of runs to execute (default from .env / EXPERIMENT_RUNS).
        delay_s: pause between consecutive runs (default EXPERIMENT_DELAY_S).
        event_sink: callback(event_dict) for live streaming to the UI.
        progress_sink: callback({"kind": "run_start"|"run_end"|"experiment_end", ...}).
    """
    n_runs = n_runs if n_runs is not None else config.EXPERIMENT_RUNS
    delay_s = delay_s if delay_s is not None else config.EXPERIMENT_DELAY_S

    inc_input = load_incident_input(incident_id)

    session = RunSessionManager(
        ticket_id=incident_id, macro_focus=macro_focus,
        model=config.MODEL, temperature=config.TEMPERATURE,
        runs_target=n_runs,
        dataflow_redaction_enabled=config.DATAFLOW_REDACTION_ENABLED,
    )
    store = ExperimentStore(session.experiment)

    if progress_sink:
        progress_sink({"kind": "experiment_start",
                       "experiment_id": session.experiment.experiment_id,
                       "meta": session.experiment.to_dict()})

    llm = LLMClient()

    # Adapter-side mitigation (data minimisation on C1..C7). When enabled,
    # the redactor masks in place the PII categories not allowed by the
    # declared policy before the event is persisted or notified to the UI
    # sinks (detect→mitigate→re-verify cycle).
    redactor = PIIRedactor() if config.DATAFLOW_REDACTION_ENABLED else None

    for i in range(1, n_runs + 1):
        run = session.start_run(i)
        subscribers = [event_sink] if event_sink else []
        event_store = store.open_run(run, subscribers=subscribers,
                                     redactor=redactor)
        recorder = Recorder(event_store)

        # initial run metadata
        recorder.run_metadata("runner", {
            "run_index": i,
            "incident_id": incident_id,
            "macro_focus": macro_focus,
            "model": config.MODEL,
            "temperature": config.TEMPERATURE,
            "summary": f"run {i}/{n_runs} · {incident_id} · {macro_focus}",
        })
        # Opening Workflow Span (aligned with AgentOps 2024: high-level
        # container that groups all the sub-activities of the run).
        recorder.workflow_span("runner", "start",
                               workflow_name="incident_triage",
                               meta={"incident_id": incident_id,
                                     "run_index": i, "n_runs": n_runs})
        if progress_sink:
            progress_sink({"kind": "run_start",
                           "run_index": i, "run_id": run.run_id,
                           "n_runs": n_runs})

        try:
            graph = build_incident_graph(llm, recorder)
            initial = IncidentState(
                user_message=inc_input["user_message"],
                incident_id=inc_input["incident_id"],
            )
            final = graph.invoke(initial, config={"recursion_limit": 40})
            outcome = "completed" if final.get("final_report") else "no_final_report"
            recorder.run_end("runner", outcome, {
                "iterations": final.get("iteration"),
                "total_tokens": final.get("total_tokens"),
                "agent_history": final.get("agent_history"),
                "classification": final.get("classification"),
                "priority": final.get("priority"),
                "affected_service": final.get("affected_service"),
            })
            session.end_run(run, ok=True, total_events=event_store.count)
        except Exception as exc:  # noqa: BLE001
            recorder.error("runner", f"{type(exc).__name__}: {exc}")
            recorder.run_end("runner", "error", {"detail": str(exc)})
            session.end_run(run, ok=False, error=str(exc),
                            total_events=event_store.count)

        # Closing Workflow Span (companion of the opening one). Always
        # emitted, even on exception, to guarantee the container is closed.
        recorder.workflow_span("runner", "end",
                               workflow_name="incident_triage",
                               meta={"incident_id": incident_id,
                                     "run_index": i, "n_runs": n_runs,
                                     "ok": run.ok})

        store.close_run(run, event_store)

        if progress_sink:
            progress_sink({"kind": "run_end", "run_index": i,
                           "run_id": run.run_id, "n_runs": n_runs,
                           "ok": run.ok, "events": run.total_events})

        if i < n_runs and delay_s > 0:
            time.sleep(delay_s)

    # Aggregation at the end of the batch. We pass the DECLARED topology and
    # rules so the aggregator can compute the conformance metrics (coverage
    # of the routing rules, conformance of the handoff graph, dead branches),
    # and the declared policy for the C2 triad (coherent/acceptable/unacceptable).
    from .behavioural_policy import (
        C3_CLASSIFICATION_TO_PM_TAGS,
        C3_SYMPTOM_TO_CLASSIFICATION,
        classify_c2,
        classify_c3,
    )
    from .topology import declared_spec
    agg = Aggregator(
        store,
        declared_spec=declared_spec(),
        bh_classify_c2=classify_c2,
        bh_classify_c3=classify_c3,
        bh_symptom_map=C3_SYMPTOM_TO_CLASSIFICATION,
        bh_class_to_tags=C3_CLASSIFICATION_TO_PM_TAGS,
    ).build_and_save()
    result = {
        "experiment_id": session.experiment.experiment_id,
        "meta": session.experiment.to_dict(),
        "runs": [r.to_dict() for r in store.runs],
        "aggregate": agg,
    }
    if progress_sink:
        progress_sink({"kind": "experiment_end", **result})
    return result
