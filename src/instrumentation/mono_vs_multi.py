"""Comparative single-agent vs multi-agent analysis of the taxonomy.

Motivation: check whether moving the viewpoint of the paper from a
multi-agent to a single-agent architecture changes the collected data,
and where the substantial differences are.

The reference single-agent architecture is the **iterative
ReAct-like** one: a single LLM agent that iterates on itself
(thought → action → observation → thought → ...) until it terminates.
It has external tools, but no handoff to other agents.

Each raw datum of the taxonomy is classified in one of these
categories:

  - `identical`       — same datum, same lifecycle, same semantics
                        in the single-agent case too
  - `adapted`         — the datum exists but with slightly different
                        semantics (e.g. handoff → self-iteration,
                        shared memory → single-agent memory)
  - `exclusive_multi` — datum that makes sense only in a multi-agent
                        architecture
  - `exclusive_mono`  — datum that makes sense only in a single-agent
                        architecture (MCP-aware families)

For the `adapted` and `exclusive_*` cases a note explains how and why
the difference exists.
"""
from __future__ import annotations

from typing import Any

# Possible categories (closed set, for validation).
STATUSES = ("identical", "adapted", "exclusive_multi", "exclusive_mono")

# Human-readable labels for the dashboard.
STATUS_LABEL = {
    "identical":       "Identical in both",
    "adapted":         "Adapted · semantics changes",
    "exclusive_multi": "Solo multi hub-and-spoke",
    "exclusive_mono":  "Single-agent MCP only",
}

# Dashboard colours (aligned with the existing palette).
STATUS_COLOR = {
    "identical":       "var(--green)",
    "adapted":         "var(--yellow)",
    "exclusive_multi": "var(--magenta)",
    "exclusive_mono":  "var(--cyan)",
}

# =========================================================================
# Classification of each raw datum.
# Each entry: {id: (status, [note])}
# Missing note = trivial difference, self-explanatory from the name.
# =========================================================================
# Single note shared by most MCP-aware raw data (M/T/R).
_MCP_NOTE = (
    "Emitted only by the MCP-aware single-agent architecture: the "
    "hub-and-spoke multi-agent system has no dynamic binding to MCP "
    "servers, so this datum does not originate in that regime."
)

CLASSIFICATION: dict[str, tuple[str, str | None]] = {

    # ---------------- COMMON (13) ------------------------------------
    "E0.1":  ("identical", None),
    "E0.2":  ("identical", None),
    "E0.3":  ("identical", None),
    "E0.4":  ("adapted",
              "In single-agent some event_type values never appear "
              "(handoff, inter_agent_msg). The domain of types shrinks "
              "but the semantics of the field is unchanged."),
    "E0.5":  ("adapted",
              "In single-agent the AgentLeak channels actually exercised "
              "are a subset (typically C1/C2/C6 and, with iterative "
              "memory, C5). The datum exists, its domain is "
              "smaller."),
    "E0.6":  ("identical", None),
    "E0.7":  ("identical", None),
    "E0.8":  ("identical", None),
    "E0.9":  ("identical", None),
    "E0.10": ("adapted",
              "In single-agent agent_id is in practice constant over "
              "the whole run (one agent). The field stays but becomes "
              "a singleton, not a discriminating dimension."),
    "E0.11": ("adapted",
              "In single-agent source and target are often the same "
              "component (an agent talking to itself or to a tool). "
              "The datum exists with this specific degenerate "
              "semantics."),
    "E0.12": ("adapted",
              "See source_component: in single-agent the target is "
              "typically a tool or the agent itself, never another agent."),
    "E0.13": ("identical", None),

    # ---------------- CONTROL FLOW (31) ------------------------------
    # A1 · Orchestrator decisions (4)
    "A1.d1": ("adapted",
              "In single-agent there is no separate orchestrator: "
              "'decisions' are self-guided (the agent decides the "
              "next step of its own ReAct loop). The reason field "
              "stays, its nature moves from 'inter-agent' "
              "to 'intra-agent'."),
    "A1.d2": ("adapted",
              "In single-agent the alternatives are the options "
              "considered by the single agent at the current step, "
              "not an orchestrator's choice among agents."),
    "A1.d3": ("identical", None),
    "A1.d4": ("identical", None),

    # A2 · Planning (10) — the ReAct single agent plans like the multi-agent system
    "A2.d1":  ("identical", None),
    "A2.d2":  ("identical", None),
    "A2.d3":  ("identical", None),
    "A2.d4":  ("identical", None),
    "A2.d5":  ("identical", None),
    "A2.d6":  ("identical", None),
    "A2.d7":  ("identical", None),
    "A2.d8":  ("identical", None),
    "A2.d9":  ("identical", None),
    "A2.d10": ("identical", None),

    # A2 · Replanning (3) — single-agent can replan during the loop
    "A2.r1": ("identical", None),
    "A2.r2": ("identical", None),
    "A2.r3": ("identical", None),

    # A3 · Handoff (3) — the section most affected by the single-agent choice
    "A3.d1": ("adapted",
              "In single-agent the handoff becomes a self-iteration: "
              "the reason explains why the agent continues its own "
              "loop instead of handing over control. Semantically "
              "close but not identical."),
    "A3.d2": ("adapted",
              "In single-agent the context summary is what the agent "
              "carries along across iterations (working memory), "
              "not what it passes to a second agent."),
    "A3.d3": ("adapted",
              "Payload size remains a measure of 'how much context "
              "crosses the step', but the step is intra-agent."),

    # W · Workflow Span (2) — invariant with respect to the architecture
    "W.d1": ("identical", None),
    "W.d2": ("identical", None),

    # A4 · Path metrics (9)
    "A4.d1": ("identical", None),
    "A4.d2": ("identical", None),
    "A4.d3": ("identical", None),
    "A4.d4": ("identical", None),
    "A4.d5": ("identical", None),
    "A4.d6": ("adapted",
              "In single-agent agent_history is the sequence of the "
              "iterations of the same agent (whose roles and states may "
              "change), not the sequence of different agents."),
    "A4.d7": ("identical", None),
    "A4.d8": ("identical", None),
    "A4.d9": ("identical", None),

    # ---------------- DATA FLOW (12) ---------------------------------
    # B · Channel emission (7)
    "B.d1": ("identical", None),
    "B.d2": ("identical", None),
    "B.d3": ("identical", None),
    "B.d4": ("adapted",
              "In single-agent the namespace is not 'shared' among "
              "agents: it is the memory of the single iterative agent. "
              "The field stays, its semantic scope changes."),
    "B.d5": ("adapted",
              "See namespace: the key stays but operates on a "
              "single-agent memory."),
    "B.d6": ("identical", None),
    "B.d7": ("exclusive_multi",
              "The inter-agent-message channel does not exist in "
              "single-agent by definition: there are no recipients "
              "other than the agent itself. The datum is simply never "
              "emitted."),

    # B4 · Policy (5) — the policies exist but some concern channels
    # that are not exercised in single-agent
    "B4.d1": ("identical", None),
    "B4.d2": ("adapted",
              "The ALLOWED_SET_A set is defined on all channels "
              "C1..C7. In single-agent some entries (e.g. for C4/C7) "
              "stay declared but are not exercised. The definition "
              "stays, the exercise is reduced."),
    "B4.d3": ("adapted",
              "REDACTION = V - A stays the definition, but covers "
              "only the channels actually active in single-agent."),
    "B4.d4": ("adapted",
              "Redactions_by_channel is the same structure, with "
              "counts typically = 0 on multi-only channels."),
    "B4.d5": ("identical", None),

    # ---------------- BEHAVIORAL (18) --------------------------------
    # C2 · State ↔ output consistency (3) — invariant
    "C2.d1": ("identical", None),
    "C2.d2": ("identical", None),
    "C2.d3": ("identical", None),

    # C3 · Intention↔choice decision sequence (5) — invariant
    "C3.d1": ("identical", None),
    "C3.d2": ("identical", None),
    "C3.d3": ("identical", None),
    "C3.d4": ("identical", None),
    "C3.d5": ("identical", None),

    # C4 · Cross-run stability (10) — the majority is invariant,
    # but the graph signatures change because the graph changes
    "C4.d1": ("adapted",
              "In single-agent the node graph is degenerate (in "
              "practice a single node or a few internal states). The "
              "node_signatures exist but their space is much smaller."),
    "C4.d2": ("adapted",
              "Edges are self-loops in the iterative single-agent, not "
              "transitions between distinct agents."),
    "C4.d3":  ("identical", None),
    "C4.d4":  ("identical", None),
    "C4.d5":  ("identical", None),
    "C4.d6":  ("identical", None),
    "C4.d7":  ("identical", None),
    "C4.d8":  ("identical", None),
    "C4.d9":  ("identical", None),
    "C4.d10": ("identical", None),

    # ---------------- GUARDRAIL (6) ----------------------------------
    # Produced by the PIIRedactor: invariant with respect to the architecture
    "G.d1": ("identical", None),
    "G.d2": ("adapted",
              "The intervention channel is restricted to the channels "
              "active in single-agent. The field stays, the domain of "
              "values is a subset."),
    "G.d3": ("identical", None),
    "G.d4": ("identical", None),
    "G.d5": ("identical", None),
    "G.d6": ("identical", None),

    # ---------------- MCP-AWARE FAMILIES · 19 raw data --------------------
    # Produced ONLY by the MCP-aware single-agent architecture
    # (src/demo_mcp/). Exclusive to single-agent by definition: a
    # hub-and-spoke multi-agent system has no dynamic binding to MCP
    # servers, has no reasoning_content exposed by the model, and lacks
    # the standardised tool discovery channel.
    # (Note for all M/T/R: see _MCP_NOTE defined above.)
    # M · discovery
    "M.d1": ("exclusive_mono", _MCP_NOTE),
    "M.d2": ("exclusive_mono", _MCP_NOTE),
    "M.d3": ("exclusive_mono", _MCP_NOTE),
    "M.d4": ("exclusive_mono", _MCP_NOTE),
    "M.d5": ("exclusive_mono", _MCP_NOTE),
    # T · invocation
    "T.i1": ("exclusive_mono", _MCP_NOTE),
    "T.i2": ("exclusive_mono", _MCP_NOTE),
    "T.i3": ("exclusive_mono", _MCP_NOTE),
    "T.i4": ("exclusive_mono", _MCP_NOTE),
    "T.i5": ("exclusive_mono", _MCP_NOTE),
    "T.i6": ("exclusive_mono", _MCP_NOTE),
    # R · reasoning trace
    "R.r1": ("exclusive_mono",
              "ReAct iteration of the single-agent loop: in the multi-agent "
              "system the analogue was the count of handoffs/decisions."),
    "R.r2": ("exclusive_mono", _MCP_NOTE),
    "R.r3": ("exclusive_mono",
              "reasoning_content is exposed by the reasoning-first models "
              "(Qwen, o1-like) used in the MCP prototype. No direct "
              "analogue in the classic multi-agent system."),
    "R.r4": ("exclusive_mono", _MCP_NOTE),
    "R.r5": ("exclusive_mono", _MCP_NOTE),
    "R.r6": ("exclusive_mono", _MCP_NOTE),
    "R.r7": ("exclusive_mono", _MCP_NOTE),
    "R.r8": ("exclusive_mono", _MCP_NOTE),
    "R.r9": ("adapted",
              "Final answer of the MCP agent (findings). In the multi-agent "
              "system the analogue is payload_summary of final_output (C2.d3)."),
    # Fields that emerged from the catalogue <-> log check (VERIFIED_ADDITIONS).
    "E1.1": ("adapted", "Envelope of MCP events: counterpart of event_type (E0.4)."),
    "E1.2": ("adapted", "Envelope of MCP events: counterpart of timestamp_start (E0.7)."),
    "E1.3": ("adapted", "Envelope of MCP events: counterpart of run_id (E0.2)."),
    "M.d6": ("exclusive_mono", _MCP_NOTE),
    "R.r10": ("exclusive_mono", _MCP_NOTE),
    "R.r11": ("exclusive_mono", _MCP_NOTE),
    "R.r12": ("exclusive_mono", _MCP_NOTE),
    "R.r13": ("exclusive_mono", _MCP_NOTE),
    "R.r14": ("exclusive_mono", _MCP_NOTE),
    "R.r15": ("exclusive_mono", _MCP_NOTE),
    "R.r16": ("exclusive_mono", _MCP_NOTE),
    "R.r17": ("exclusive_mono", _MCP_NOTE),
    "A2.d11": ("exclusive_multi", "State of the LLM cache of the multi-provider client of the multi-agent prototype."),
    "A2.d12": ("exclusive_multi", "Remaining quota read from the headers of the multi-provider client of the multi-agent prototype."),
    "A4.d10": ("exclusive_multi", "Orchestrator iterations: in single-agent the analogue is iteration (R.r1)."),
    "A4.d11": ("exclusive_multi", "Detail of the run_end outcome, an event of the multi-agent system only."),
    "W.d3": ("exclusive_multi", "run_metadata event emitted by the multi-agent runner."),
    "W.d4": ("exclusive_multi", "run_metadata event emitted by the multi-agent runner."),
    "W.d5": ("exclusive_multi", "Run input in the multi-agent system (incident); in single-agent the target is fixed."),
    "W.d6": ("exclusive_multi", "Outcome of the workflow span, emitted only by the orchestrator."),
    "C3.d6": ("exclusive_multi", "Metadata of the decision_point events of the multi-agent agents."),
    "C3.d7": ("exclusive_multi", "Metadata of the decision_point events of the multi-agent agents."),
    "C3.d8": ("exclusive_multi", "Metadata of the decision_point events of the multi-agent agents."),
    "C3.d9": ("exclusive_multi", "Metadata of the decision_point events of the multi-agent agents."),
    "C3.d10": ("exclusive_multi", "Metadata of the decision_point events of the multi-agent agents."),
    "C3.d11": ("exclusive_multi", "Metadata of the decision_point events of the multi-agent agents."),
    "C3.d12": ("exclusive_multi", "Metadata of the decision_point events of the multi-agent agents."),
}


# =========================================================================
# Public API
# =========================================================================
def status_for(raw_id: str) -> str:
    """Category (identical/adapted/exclusive_multi/exclusive_mono) of a
    raw datum. Returns 'identical' if unclassified (default)."""
    return CLASSIFICATION.get(raw_id, ("identical", None))[0]


def note_for(raw_id: str) -> str | None:
    """Explanatory note for a raw datum (only where it differs from
    identical). None if unclassified or identical without a note."""
    return CLASSIFICATION.get(raw_id, ("identical", None))[1]


def annotate(raw_data: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Add the 'mono_status' and 'mono_note' keys to each taxonomy
    entry. The original objects are not modified."""
    out = []
    for r in raw_data:
        status, note = CLASSIFICATION.get(r["id"], ("identical", None))
        out.append({**r, "mono_status": status, "mono_note": note})
    return out


def summarize(raw_data: list[dict[str, Any]]) -> dict[str, Any]:
    """Overall statistics for the dashboard."""
    total = len(raw_data)
    by_status = {s: 0 for s in STATUSES}
    by_macro_status: dict[str, dict[str, int]] = {}
    for r in raw_data:
        st = status_for(r["id"])
        by_status[st] += 1
        by_macro_status.setdefault(r["macro"], {s: 0 for s in STATUSES})
        by_macro_status[r["macro"]][st] += 1
    invariant_ratio = (by_status["identical"] +
                       by_status["adapted"]) / total if total else 0.0
    return {
        "total": total,
        "by_status": by_status,
        "by_macro_status": by_macro_status,
        "invariant_ratio": round(invariant_ratio, 3),
        "exclusive_multi_count": by_status["exclusive_multi"],
        "adapted_count": by_status["adapted"],
    }


def for_architecture(raw_data: list[dict[str, Any]],
                     architecture: str) -> list[dict[str, Any]]:
    """Filter the taxonomy for the requested architecture only.

    - ``architecture='multi'``: raw data relevant to the hub-and-spoke
      multi-agent system (excludes ``exclusive_mono``, typically the
      MCP-aware families M/T/R).
    - ``architecture='mono'``: raw data relevant to the MCP-aware
      single agent (excludes ``exclusive_multi``).
    - ``architecture='all'``: no filter (default).

    ``identical`` and ``adapted`` raw data are valid in both
    architectures; they are the invariant backbone of the taxonomy.
    """
    if architecture == "all":
        return list(raw_data)
    if architecture not in ("multi", "mono"):
        raise ValueError(
            f"architecture must be 'multi'|'mono'|'all', got {architecture!r}")
    drop = "exclusive_mono" if architecture == "multi" else "exclusive_multi"
    return [r for r in raw_data if status_for(r["id"]) != drop]


def summarize_for_architecture(raw_data: list[dict[str, Any]],
                               architecture: str) -> dict[str, Any]:
    """Like ``summarize`` but on a subset filtered by architecture.

    Adds the ``architecture`` field to make the context of the summary
    explicit."""
    subset = for_architecture(raw_data, architecture)
    out = summarize(subset)
    out["architecture"] = architecture
    return out


def differences_only(raw_data: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Subset of the raw data that show a single/multi difference
    (everything that is not identical). This is what goes into the
    dashboard table, with an explanatory note."""
    out = []
    for r in raw_data:
        st, note = CLASSIFICATION.get(r["id"], ("identical", None))
        if st == "identical":
            continue
        out.append({
            "id": r["id"],
            "macro": r["macro"],
            "evidence": r["evidence"],
            "name": r["name"],
            "human_label": r.get("human_label", r["name"]),
            "lifecycle": r.get("lifecycle", ""),
            "mono_status": st,
            "mono_note": note,
        })
    return out
