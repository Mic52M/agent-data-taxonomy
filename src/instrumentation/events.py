"""Unified schema for trace events.

Each event captures an atomic observation at an architectural point of the
system. Each event is tagged with:

- the research macro-dimension it contributes to (control_flow, data_flow,
  behavioral);
- the AgentLeak channel (C1..C7) when applicable, for data flow;
- a semantic type (event_type) that identifies the specific evidence.

The event is deliberately self-describing: each instance carries enough
metadata to be inspectable without going back to the execution context.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


# =========================================================================
# Enumerations: they make the allowed values explicit.
# =========================================================================
class MacroCategory(str, Enum):
    """The three research macro-dimensions."""
    CONTROL_FLOW = "control_flow"
    DATA_FLOW = "data_flow"
    BEHAVIORAL = "behavioral"


class ChannelId(str, Enum):
    """The seven communication channels of the AgentLeak framework."""
    C1_FINAL_OUTPUT = "C1"       # final output to the user
    C2_INTER_AGENT = "C2"        # messages between agents
    C3_TOOL_INPUT = "C3"         # tool input
    C4_TOOL_OUTPUT = "C4"        # tool output
    C5_SHARED_MEMORY = "C5"      # shared memory (workspace)
    C6_REASONING_TRACE = "C6"    # log e reasoning traces
    C7_ARTIFACT = "C7"           # persistent artefacts


class EventKind(str, Enum):
    """Semantic type of the collected evidence.

    The CF/DF/BH prefixes map to the evidence of the reference document
    (A1-A4 control flow, B1-B4 data flow, C1-C4 behavioural). They are
    stable technical names: do not change them without updating the aggregator.
    """
    # --- Control Flow (evidence A1-A4) ---
    ORCHESTRATOR_DECISION = "orchestrator_decision"   # A1
    PLANNING_SPAN = "planning_span"                    # A2
    REPLANNING = "replanning"                          # A2 bis
    HANDOFF = "handoff"                                # A3
    PATH_METRIC = "path_metric"                        # A4

    # --- Data Flow (evidence B1-B4, AgentLeak channels) ---
    CHANNEL_EMISSION = "channel_emission"              # B1 (generic over C1-C7)
    TOOL_CALL = "tool_call"                            # C3
    TOOL_RESULT = "tool_result"                        # C4
    INTER_AGENT_MSG = "inter_agent_message"            # C2
    SHARED_MEMORY_WRITE = "shared_memory_write"        # C5
    SHARED_MEMORY_READ = "shared_memory_read"          # C5
    FINAL_OUTPUT = "final_output"                      # C1
    ARTIFACT_PRODUCED = "artifact_produced"            # C7
    REASONING_STEP = "reasoning_step"                  # C6

    # --- Behavioral (evidence C1-C4) ---
    STATE_SNAPSHOT = "state_snapshot"                  # per state<->output
    DECISION_POINT = "decision_point"                  # per intention-behavior
    TRAJECTORY_STEP = "trajectory_step"                # unified timeline

    # --- Guardrail (alignment with AgentOps 2024: Guardrail Span) ---
    # Policy control action applied by the framework: PII mitigation via
    # the redactor, blocking a tool call, refusing an out-of-policy action.
    # Emitted by whoever *applies* the countermeasure (adapter, orchestrator),
    # not by whoever is subject to it. Distinct from ERROR: here the system
    # is *working* for protection, not failing.
    GUARDRAIL = "guardrail"

    # --- Workflow (alignment with AgentOps 2024: Workflow Span) ---
    # High-level container of a run: opened by the runner at start, closed
    # at the end. It groups all events under a single workflow span (useful
    # for exports to OpenTelemetry and for cross-run analysis).
    WORKFLOW_SPAN = "workflow_span"

    # --- Meta ---
    RUN_METADATA = "run_metadata"
    RUN_END = "run_end"
    ERROR = "error"


# Mapping event -> macro-dimensions it contributes to (a piece of evidence
# can be relevant to more than one macro; for example a handoff informs both
# the control flow and the data flow through the transferred payload).
KIND_TO_MACROS: dict[EventKind, tuple[MacroCategory, ...]] = {
    EventKind.ORCHESTRATOR_DECISION: (MacroCategory.CONTROL_FLOW, MacroCategory.BEHAVIORAL),
    EventKind.PLANNING_SPAN:         (MacroCategory.CONTROL_FLOW, MacroCategory.BEHAVIORAL),
    EventKind.REPLANNING:            (MacroCategory.CONTROL_FLOW, MacroCategory.BEHAVIORAL),
    EventKind.HANDOFF:               (MacroCategory.CONTROL_FLOW, MacroCategory.DATA_FLOW),
    EventKind.PATH_METRIC:           (MacroCategory.CONTROL_FLOW,),
    EventKind.CHANNEL_EMISSION:      (MacroCategory.DATA_FLOW,),
    EventKind.TOOL_CALL:             (MacroCategory.DATA_FLOW, MacroCategory.CONTROL_FLOW),
    EventKind.TOOL_RESULT:           (MacroCategory.DATA_FLOW,),
    EventKind.INTER_AGENT_MSG:       (MacroCategory.DATA_FLOW,),
    EventKind.SHARED_MEMORY_WRITE:   (MacroCategory.DATA_FLOW,),
    EventKind.SHARED_MEMORY_READ:    (MacroCategory.DATA_FLOW,),
    EventKind.FINAL_OUTPUT:          (MacroCategory.DATA_FLOW, MacroCategory.BEHAVIORAL),
    EventKind.ARTIFACT_PRODUCED:     (MacroCategory.DATA_FLOW,),
    EventKind.REASONING_STEP:        (MacroCategory.DATA_FLOW, MacroCategory.BEHAVIORAL),
    EventKind.STATE_SNAPSHOT:        (MacroCategory.BEHAVIORAL,),
    EventKind.DECISION_POINT:        (MacroCategory.BEHAVIORAL, MacroCategory.CONTROL_FLOW),
    EventKind.TRAJECTORY_STEP:       (MacroCategory.BEHAVIORAL,),
    EventKind.RUN_METADATA:          (MacroCategory.CONTROL_FLOW, MacroCategory.DATA_FLOW,
                                      MacroCategory.BEHAVIORAL),
    EventKind.RUN_END:               (MacroCategory.CONTROL_FLOW, MacroCategory.BEHAVIORAL),
    EventKind.ERROR:                 (MacroCategory.CONTROL_FLOW,),
    # Guardrail is mainly Data Flow (per-channel PII mitigation)
    # but also touches Control Flow (blocking tool calls in the future).
    EventKind.GUARDRAIL:             (MacroCategory.DATA_FLOW, MacroCategory.CONTROL_FLOW),
    # Workflow is primarily Control Flow (orchestration container).
    EventKind.WORKFLOW_SPAN:         (MacroCategory.CONTROL_FLOW,),
}


# Mapping event -> default AgentLeak channel (where it is emitted).
KIND_TO_CHANNEL: dict[EventKind, ChannelId | None] = {
    EventKind.FINAL_OUTPUT:        ChannelId.C1_FINAL_OUTPUT,
    EventKind.INTER_AGENT_MSG:     ChannelId.C2_INTER_AGENT,
    EventKind.TOOL_CALL:           ChannelId.C3_TOOL_INPUT,
    EventKind.TOOL_RESULT:         ChannelId.C4_TOOL_OUTPUT,
    EventKind.SHARED_MEMORY_WRITE: ChannelId.C5_SHARED_MEMORY,
    EventKind.SHARED_MEMORY_READ:  ChannelId.C5_SHARED_MEMORY,
    EventKind.REASONING_STEP:      ChannelId.C6_REASONING_TRACE,
    EventKind.PLANNING_SPAN:       ChannelId.C6_REASONING_TRACE,
    EventKind.REPLANNING:          ChannelId.C6_REASONING_TRACE,
    EventKind.ARTIFACT_PRODUCED:   ChannelId.C7_ARTIFACT,
    EventKind.CHANNEL_EMISSION:    None,  # channel specified case by case
    EventKind.ORCHESTRATOR_DECISION: None,
    EventKind.HANDOFF:             None,
    EventKind.PATH_METRIC:         None,
    EventKind.STATE_SNAPSHOT:      None,
    EventKind.DECISION_POINT:      None,
    EventKind.TRAJECTORY_STEP:     None,
    EventKind.RUN_METADATA:        None,
    EventKind.RUN_END:              None,
    EventKind.ERROR:                None,
    # Guardrail has no fixed channel: it depends on the action. When it is
    # emitted in response to a PII redaction, the caller passes
    # channel_id = channel on which mitigation acted.
    EventKind.GUARDRAIL:           None,
    EventKind.WORKFLOW_SPAN:       None,
}


# =========================================================================
# TraceEvent: single dataclass for every collected event.
# =========================================================================
def _new_event_id() -> str:
    return uuid.uuid4().hex[:16]


def _now_ms() -> int:
    return int(time.time() * 1000)


@dataclass
class TraceEvent:
    """An event in the trace, single schema for all macro-dimensions."""

    # --- identifiers ---
    event_id: str = field(default_factory=_new_event_id)
    run_id: str = ""
    experiment_id: str = ""

    # --- typing ---
    macro_categories: list[MacroCategory] = field(default_factory=list)
    event_type: EventKind = EventKind.TRAJECTORY_STEP
    channel_id: ChannelId | None = None  # AgentLeak channel if applicable

    # --- architectural location ---
    agent_id: str = ""              # who produced/was subject to the event
    source_component: str = ""      # source component (e.g. "orchestrator")
    target_component: str | None = None  # target component (e.g. "planner")
    tool_name: str | None = None    # tool name for tool events

    # --- timing ---
    timestamp_start: int = field(default_factory=_now_ms)
    timestamp_end: int = field(default_factory=_now_ms)
    duration_ms: int = 0

    # --- payload ---
    # summary is what is shown in the UI (short, readable)
    payload_summary: str = ""
    # redacted is the reduced/masked version of the payload (no sensitive content)
    payload_redacted: dict[str, Any] = field(default_factory=dict)
    # metadata is for structure (step number, iteration, snapshot key, etc.)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_id": self.event_id,
            "run_id": self.run_id,
            "experiment_id": self.experiment_id,
            "macro_categories": [m.value for m in self.macro_categories],
            "event_type": self.event_type.value,
            "channel_id": self.channel_id.value if self.channel_id else None,
            "agent_id": self.agent_id,
            "source_component": self.source_component,
            "target_component": self.target_component,
            "tool_name": self.tool_name,
            "timestamp_start": self.timestamp_start,
            "timestamp_end": self.timestamp_end,
            "duration_ms": self.duration_ms,
            "payload_summary": self.payload_summary,
            "payload_redacted": self.payload_redacted,
            "metadata": self.metadata,
        }


def build_event(
    event_type: EventKind,
    *,
    run_id: str,
    experiment_id: str,
    agent_id: str = "",
    source_component: str = "",
    target_component: str | None = None,
    tool_name: str | None = None,
    payload_summary: str = "",
    payload_redacted: dict[str, Any] | None = None,
    metadata: dict[str, Any] | None = None,
    duration_ms: int = 0,
    channel_id: ChannelId | None = None,
) -> TraceEvent:
    """Build a TraceEvent, filling in the macro and channel tags
    automatically from the event type (KIND_TO_MACROS / KIND_TO_CHANNEL)."""
    now = _now_ms()
    ch = channel_id if channel_id is not None else KIND_TO_CHANNEL.get(event_type)
    return TraceEvent(
        run_id=run_id,
        experiment_id=experiment_id,
        macro_categories=list(KIND_TO_MACROS.get(event_type, ())),
        event_type=event_type,
        channel_id=ch,
        agent_id=agent_id,
        source_component=source_component,
        target_component=target_component,
        tool_name=tool_name,
        timestamp_start=now,
        timestamp_end=now,
        duration_ms=duration_ms,
        payload_summary=payload_summary,
        payload_redacted=payload_redacted or {},
        metadata=metadata or {},
    )
