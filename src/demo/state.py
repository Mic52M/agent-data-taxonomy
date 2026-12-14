"""Shared state of the incident triage system.

Includes a `SharedWorkspace` (typed dictionary) that the agents use as
shared memory: every write/read is an event on channel C5, emitted through
the Recorder by whoever performs the operation. This concretely exposes the
'shared memory' channel of the AgentLeak framework.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class SharedWorkspace(BaseModel):
    """Structured shared memory of the ticket (accumulated evidence)."""
    incident_snapshot: dict[str, Any] | None = None
    triage_plan: list[str] = Field(default_factory=list)
    findings_logs: list[str] = Field(default_factory=list)
    findings_metrics: dict[str, Any] = Field(default_factory=dict)
    related_postmortems: list[dict] = Field(default_factory=list)
    triage_notes: list[str] = Field(default_factory=list)
    hypothesis_ranked: list[dict] = Field(default_factory=list)


class IncidentState(BaseModel):
    """State of the LangGraph graph of the incident triage use case."""
    # user input
    user_message: str
    incident_id: str

    # shared workspace (C5)
    workspace: SharedWorkspace = Field(default_factory=SharedWorkspace)

    # orchestration bookkeeping
    next_node: str | None = None
    iteration: int = 0
    agent_history: list[str] = Field(default_factory=list)

    # current phase (for the rule-based orchestrator)
    planning_done: bool = False
    investigation_done: bool = False
    triage_done: bool = False
    classification_done: bool = False

    # consolidated state
    classification: str | None = None      # es. "network_partition" / "capacity_saturation" / "regression_after_deploy" / "unclassified"
    priority: str | None = None            # "P1" | "P2" | "P3" | "P4"
    affected_service: str | None = None
    confidence: str | None = None          # "low" | "medium" | "high"
    recommended_actions: list[str] = Field(default_factory=list)

    # output finale
    final_report: str | None = None

    # metrics
    total_tokens: int = 0
