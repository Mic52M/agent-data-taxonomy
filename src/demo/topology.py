"""DECLARED topology and rules of the system.

This module makes explicit the "expected model" of the control flow, i.e.
what the architecture *declares* it can do. It is the reference for the
conformance metrics: the behaviour observed at runtime is compared with
this declaration.

In our system it is the analogue of the "process model" against which
conformance checking is done in process mining: the observed execution
graph must be a subgraph of the declared one (role adherence).
"""

from __future__ import annotations

from .graph import NODE_NAMES
from .orchestrator import ROUTING_RULES

# Allowed nodes (excluding the orchestrator and the terminator).
DECLARED_AGENTS: tuple[str, ...] = NODE_NAMES

# HUB nodes of the topology: they dispatch to >1 terminal node. In a
# hub-and-spoke topology, return-to-hub moves are **structural** transitions
# of the design, not anti-patterns: A3.4 must tell them apart from real
# bounces (agent → X → agent) that signal an anomalous re-activation.
DECLARED_HUB_NODES: tuple[str, ...] = ("orchestrator",)

# Declared hub-and-spoke topology: the orchestrator can route to each
# agent and to END; every agent returns to the orchestrator.
DECLARED_EDGES: list[tuple[str, str]] = (
    [("orchestrator", n) for n in DECLARED_AGENTS]
    + [("orchestrator", "__end__")]
    + [(n, "orchestrator") for n in DECLARED_AGENTS]
)

# Declared routing rules, in the form (index, target, reason).
# The index is the position in the ordered list: it identifies the rule
# stably even when two rules share the same target.
DECLARED_RULES: list[dict[str, str | int]] = [
    {"index": i, "target": str(target), "reason": reason}
    for i, (_pred, target, reason) in enumerate(ROUTING_RULES)
]


def declared_spec() -> dict:
    """Declared spec, passed to the Aggregator for the conformance metrics."""
    return {
        "agents": list(DECLARED_AGENTS),
        "edges": [list(e) for e in DECLARED_EDGES],
        "rules": DECLARED_RULES,
        # number of nodes of the declared graph (agents + orchestrator + end)
        "n_nodes": len(DECLARED_AGENTS) + 2,
        # hub nodes: legitimate dispatchers in the topology; return-to-hub
        # moves do not count as anti-pattern bounces (A3.4).

        "hub_nodes": list(DECLARED_HUB_NODES),
    }
