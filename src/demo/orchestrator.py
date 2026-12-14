"""Deterministic rule-based orchestrator for the incident triage.

Unlike the original multi_agent (linear routing), here the branching is
not trivial:
- after the triage planner, if the main symptom is latency/performance,
  go to the metrics FIRST; if it is error/queue, go to the logs FIRST;
- postmortem retrieval is independent and can be queued after at least
  one source has been seen;
- optional FALLBACK if the planner did not determine affected_service
  ("unknown"): a broader investigation is run (both services);
- the classifier waits until there are logs OR metrics, plus possibly
  postmortems (soft branching);
- the summarizer closes.

The rules are ordered, first-match-wins, and they ARE the guard G(v) for A1.
"""

from __future__ import annotations

from collections.abc import Callable

from langgraph.graph import END

from ..instrumentation import Recorder
from .state import IncidentState


def _needs_metrics_first(state: IncidentState) -> bool:
    # heuristic: if words related to performance/latency appear in the user
    # message or in the symptoms -> metrics first.
    keywords = ("slow", "latency", "timeout", "hang", "sluggish")
    txt = (state.user_message or "").lower()
    inc = state.workspace.incident_snapshot or {}
    for s in inc.get("symptoms", []):
        txt += " " + str(s).lower()
    return any(k in txt for k in keywords)


def _has_any_investigation(state: IncidentState) -> bool:
    return bool(state.workspace.findings_logs) or bool(state.workspace.findings_metrics)

# The "rules" are pure predicates. They emit no events: that is done by
# the orchestrator_node after applying the rule.
ROUTING_RULES: list[tuple[Callable[[IncidentState], bool], str, str]] = [
    # 1. incident still to be read
    (lambda s: s.workspace.incident_snapshot is None,
     "reader", "incident not read yet"),
    # 2. planning missing
    (lambda s: not s.planning_done,
     "planner", "triage plan missing"),
    # 3. branching: metrics first on a performance symptom
    (lambda s: not s.investigation_done and not s.workspace.findings_metrics
                and _needs_metrics_first(s),
     "metrics_analyst", "performance symptom: metrics first"),
    # 4. otherwise logs first
    (lambda s: not s.investigation_done and not s.workspace.findings_logs
                and not _needs_metrics_first(s),
     "log_investigator", "error/queue symptom: logs first"),
    # 5. second investigation source (the one not explored yet)
    (lambda s: not s.investigation_done and not s.workspace.findings_metrics,
     "metrics_analyst", "second source: metrics"),
    (lambda s: not s.investigation_done and not s.workspace.findings_logs,
     "log_investigator", "second source: logs"),
    # 6. postmortem retrieval once at least one source has been investigated
    (lambda s: not s.workspace.related_postmortems and _has_any_investigation(s),
     "postmortem_retriever", "retrieve related postmortems"),
    # 7. mark the investigation as concluded (soft transition: done by the agent node)
    #    → go to the classifier
    (lambda s: not s.classification_done,
     "classifier", "incident classification"),
    # 8. final summary
    (lambda s: s.final_report is None,
     "summarizer", "final report production"),
    # 9. default
    (lambda s: True, END, "report produced: termination"),
]


def decide_next(state: IncidentState) -> tuple[str, str, list[str]]:
    alternatives: list[str] = []
    chosen: tuple[str, str] | None = None
    for predicate, next_node, reason in ROUTING_RULES:
        if predicate(state):
            if chosen is None:
                chosen = (next_node, reason)
            else:
                # the later rules that were also true are "potential
                # alternatives" known at decision time: useful for A1
                alternatives.append(next_node)
    if chosen is None:
        return END, "fallback", alternatives
    return chosen[0], chosen[1], alternatives


def build_orchestrator_node(recorder: Recorder):
    def orchestrator_node(state: IncidentState) -> dict:
        step = state.iteration + 1
        next_node, reason, alts = decide_next(state)
        # A1: orchestrator decision
        snap = state.model_dump()
        snap_keys = [k for k, v in snap.items()
                     if v not in (None, [], "", False, {})]
        recorder.orchestrator_decision(
            target=str(next_node),
            reason=reason,
            alternatives=[a for a in alts if a != next_node],
            step=step,
            context_snapshot_keys=snap_keys,
        )
        # Note: we do NOT emit a separate handoff, since it would duplicate
        # the orchestrator_decision (same target, same moment). For A3
        # (handoff) the aggregator uses the orchestrator_decision events with
        # target != END as a proxy of handoffs to the agents.

        return {"next_node": next_node, "iteration": step}

    return orchestrator_node
