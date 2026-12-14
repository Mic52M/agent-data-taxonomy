"""Detailed metrics for the Control Flow macro.

Each piece of evidence (A1..A4) is broken down into point metrics, each with
an explicit root in the literature. The module is kept separate from the
aggregator on purpose, so that the metric definitions stay readable.

Main roots:
- *Process mining / conformance checking* (van der Aalst; Entropia,
  Polyvyanyy et al.): fitness, precision, trace variants, entropy.
- *Software testing*: branch coverage, cyclomatic complexity (McCabe).
- *Agent evaluation*: step efficiency, tool error rate, completion rate.
- *Statistical model checking*: confidence intervals (Wilson score).

No metric issues a conformance judgement: they are descriptors. The
threshold and the verdict are later decisions, outside this module.
"""

from __future__ import annotations

import math
import statistics
from collections import Counter
from typing import Any, Iterable

TERMINALS = {"__end__", "END"}


# =========================================================================
# Statistical utilities
# =========================================================================
def stats(xs: Iterable[float]) -> dict[str, float]:
    xs = [x for x in xs if x is not None]
    if not xs:
        return {"n": 0, "min": 0, "max": 0, "mean": 0.0, "stdev": 0.0}
    return {
        "n": len(xs),
        "min": min(xs),
        "max": max(xs),
        "mean": statistics.mean(xs),
        "stdev": statistics.pstdev(xs) if len(xs) > 1 else 0.0,
    }


def percentile(xs: list[float], p: float) -> float:
    """Simple linear percentile (p in [0,1])."""
    if not xs:
        return 0.0
    s = sorted(xs)
    if len(s) == 1:
        return float(s[0])
    idx = p * (len(s) - 1)
    lo, hi = int(math.floor(idx)), int(math.ceil(idx))
    if lo == hi:
        return float(s[lo])
    return float(s[lo] + (s[hi] - s[lo]) * (idx - lo))


def entropy_norm(counter: Counter) -> float:
    """Shannon entropy normalised to [0,1].

    0 = distribution concentrated on a single value (maximum predictability);
    1 = uniform distribution (maximum variance).
    """
    total = sum(counter.values())
    if total <= 1 or len(counter) <= 1:
        return 0.0
    probs = [c / total for c in counter.values()]
    h = -sum(p * math.log2(p) for p in probs if p > 0)
    hmax = math.log2(len(counter))
    return h / hmax if hmax > 0 else 0.0


def wilson_interval(successes: int, n: int, z: float = 1.96) -> dict[str, float]:
    """Wilson confidence interval for a proportion.

    Preferred to the normal interval with small N (Brown, Cai, DasGupta 2001):
    it does not degenerate when the proportion is 0 or 1, as typically happens
    in demos with few runs.
    """
    if n == 0:
        return {"p": 0.0, "lo": 0.0, "hi": 0.0, "n": 0}
    p = successes / n
    denom = 1 + z * z / n
    centre = p + z * z / (2 * n)
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return {
        "p": p,
        "lo": max(0.0, (centre - margin) / denom),
        "hi": min(1.0, (centre + margin) / denom),
        "n": n,
    }


def _tok(s: str) -> set[str]:
    import re
    return {w for w in re.findall(r"\w+", (s or "").lower()) if len(w) >= 4}


# =========================================================================
# A1 — Orchestrator decisions
# =========================================================================
def a1_details(per_run_decisions: dict[str, list[dict]],
               declared_rules: list[dict] | None) -> dict[str, Any]:
    """Detailed metrics on routing decisions.

    per_run_decisions: {run_id: [ {target, reason, alternatives, step,
                                   context_keys}, ... ]}
    """
    all_dec = [d for lst in per_run_decisions.values() for d in lst]
    n_runs = len(per_run_decisions)

    # --- A1.1 Rule activation coverage (branch coverage) ------------------
    # A rule is "activated" if it appears at least once as the reason of an
    # observed decision. Rules never activated are dead branches.
    reason_counter = Counter(d.get("reason", "") for d in all_dec)
    declared = declared_rules or []
    activated, dead = [], []
    for rule in declared:
        reason = str(rule.get("reason", ""))
        count = reason_counter.get(reason, 0)
        row = {"index": rule.get("index"), "target": rule.get("target"),
               "reason": reason, "activations": count}
        (activated if count > 0 else dead).append(row)
    coverage = (len(activated) / len(declared)) if declared else 0.0

    # --- A1.2 Distribution + entropy of decisions -------------------------
    target_counter = Counter(d.get("target", "?") for d in all_dec)
    target_entropy = entropy_norm(target_counter)
    reason_entropy = entropy_norm(reason_counter)

    # --- A1.3 Routing determinism -----------------------------------------
    # Context signature = sorted set of the state keys that hold a value
    # at decision time. If, for the same signature, the orchestrator always
    # picks the same target, routing is deterministic on that context.
    ctx_to_targets: dict[tuple, Counter] = {}
    for d in all_dec:
        sig = tuple(sorted(d.get("context_keys") or []))
        ctx_to_targets.setdefault(sig, Counter())[d.get("target", "?")] += 1
    n_ctx = len(ctx_to_targets)
    n_det = sum(1 for c in ctx_to_targets.values() if len(c) == 1)
    determinism = (n_det / n_ctx) if n_ctx else 1.0
    ambiguous = [
        {"context_size": len(sig), "targets": dict(c)}
        for sig, c in ctx_to_targets.items() if len(c) > 1
    ][:5]

    # --- A1.4 Branching factor --------------------------------------------
    # How many alternatives were known and not chosen at decision time.
    # 0 = forced decision (only one rule true); >0 = there was some leeway.
    alt_counts = [len(d.get("alternatives") or []) for d in all_dec]
    forced = sum(1 for a in alt_counts if a == 0)

    # --- A1.5 Decisions per run -------------------------------------------
    per_run_counts = {rid: len(lst) for rid, lst in per_run_decisions.items()}

    return {
        "A1_1_rule_coverage": {
            "label": "Rule activation coverage",
            "root": "branch coverage (software testing)",
            "question": "How many of the declared routing rules were actually exercised?",
            "value": coverage,
            "format": "pct",
            "declared": len(declared),
            "activated": len(activated),
            "dead_rules": dead,
            "activated_rules": sorted(activated, key=lambda r: -r["activations"]),
        },
        "A1_2_decision_distribution": {
            "label": "Decision distribution + entropy",
            "root": "entropy-based conformance (Entropia, Polyvyanyy et al.)",
            "question": "How are decisions distributed over targets? How concentrated is routing?",
            "target_distribution": dict(target_counter.most_common()),
            "target_entropy_norm": target_entropy,
            "reason_entropy_norm": reason_entropy,
        },
        "A1_3_routing_determinism": {
            "label": "Routing determinism",
            "root": "conformance checking / decision under equal context",
            "question": "Under the same state context, does the orchestrator always decide the same way?",
            "value": determinism,
            "format": "pct",
            "n_contexts": n_ctx,
            "n_deterministic": n_det,
            "ambiguous_contexts": ambiguous,
        },
        "A1_4_branching_factor": {
            "label": "Branching factor of decisions",
            "root": "decision surface (agent observability)",
            "question": "How many alternatives were available when the orchestrator decided?",
            "stats": stats(alt_counts),
            "forced_decisions": forced,
            "total_decisions": len(all_dec),
            "forced_ratio": (forced / len(all_dec)) if all_dec else 0.0,
        },
        "A1_5_decisions_per_run": {
            "label": "Decisions per run",
            "root": "step-level agent evaluation",
            "question": "How many decisions are needed to complete a run?",
            "stats": stats(list(per_run_counts.values())),
            "per_run": per_run_counts,
            "n_runs": n_runs,
        },
    }


# =========================================================================
# A2 — Planning spans
# =========================================================================
def a2_details(per_run_plans: dict[str, list[dict]],
               per_run_replans: dict[str, int],
               per_run_executed_agents: dict[str, list[str]]) -> dict[str, Any]:
    """Detailed metrics on planning.

    per_run_plans: {run_id: [ {steps: [...], duration_ms: int}, ... ]}
    per_run_executed_agents: {run_id: [agent, ...]} in execution order.
    """
    all_plans = [p for lst in per_run_plans.values() for p in lst]
    lengths = [len(p.get("steps") or []) for p in all_plans]
    latencies = [p.get("duration_ms", 0) for p in all_plans]

    n_runs = len(per_run_plans)
    runs_with_replan = sum(1 for v in per_run_replans.values() if v > 0)

    # --- A2.3 Plan-execution fitness / precision ---------------------------
    # Declared lexical proxy: a planned step is "covered" if it shares
    # informative tokens with the name of an executed agent or with its
    # area (logs/metrics/postmortem/classification/report).
    # The token sets hold English words plus the Italian stems found in the
    # plans of the archived runs (the first demo prompts were in Italian),
    # so that the metric recomputed on those runs does not change.
    AGENT_TOKENS = {
        "reader": {"ticket", "incident", "legg", "read"},
        "planner": {"piano", "plan", "triage"},
        "log_investigator": {"log", "logs", "error", "event", "errori", "eventi"},
        "metrics_analyst": {"metric", "metriche", "cpu", "memory", "memoria", "latency", "latenza", "resource", "risorse"},
        "postmortem_retriever": {"postmortem", "histor", "past", "simil", "previous", "storic", "passat", "precedenti"},
        "classifier": {"classific", "categor", "priorit", "triage", "hypothes", "ipotesi"},
        "summarizer": {"summar", "report", "synthes", "action", "recommend", "riepilog", "sintesi", "azioni", "raccomand", "sommario"},
    }
    fitness_vals, precision_vals = [], []
    for run_id, plans in per_run_plans.items():
        if not plans:
            continue
        steps = plans[-1].get("steps") or []          # last plan of the run
        executed = per_run_executed_agents.get(run_id, [])
        exec_set = set(executed)
        if not steps:
            continue
        # fitness: fraction of planned steps that map to an executed agent
        covered = 0
        matched_agents: set[str] = set()
        for st in steps:
            toks = _tok(str(st))
            hit = None
            for ag in exec_set:
                keys = AGENT_TOKENS.get(ag, set())
                if any(any(t.startswith(k) or k in t for t in toks) for k in keys):
                    hit = ag
                    break
            if hit:
                covered += 1
                matched_agents.add(hit)
        fitness_vals.append(covered / len(steps))
        # precision: fraction of executed agents (excluding the planner itself)
        # that were foreseen in the plan
        relevant_exec = {a for a in exec_set if a not in ("planner", "reader")}
        if relevant_exec:
            precision_vals.append(len(matched_agents & relevant_exec) / len(relevant_exec))

    # --- A2.5 Plan variability across runs ---------------------------------
    len_counter = Counter(lengths)
    first_step_counter = Counter(
        str((p.get("steps") or ["—"])[0])[:60] for p in all_plans if p.get("steps"))

    return {
        "A2_1_plan_length": {
            "label": "Plan length",
            "root": "planning span (agent observability)",
            "question": "How many steps does the plan produced by the planner contain?",
            "stats": stats(lengths),
            "distribution": dict(sorted(len_counter.items())),
        },
        "A2_2_replanning_rate": {
            "label": "Replanning rate",
            "root": "control flow stability",
            "question": "In how many runs was the plan revised at least once?",
            "value": (runs_with_replan / n_runs) if n_runs else 0.0,
            "format": "pct",
            "runs_with_replan": runs_with_replan,
            "n_runs": n_runs,
            "total_replans": sum(per_run_replans.values()),
        },
        "A2_3_plan_execution_alignment": {
            "label": "Plan-execution fitness / precision",
            "root": "fitness & precision (conformance checking)",
            "question": "How closely does the declared plan match what was actually executed?",
            "fitness": stats(fitness_vals),
            "precision": stats(precision_vals),
            "note": "Declared lexical proxy: match between the tokens of the "
                    "planned step and the semantic area of the executed agent.",
        },
        "A2_4_planning_latency": {
            "label": "Planning latency",
            "root": "span duration (tracing)",
            "question": "How long does the planner take to produce the plan?",
            "stats": stats(latencies),
            "p95_ms": percentile([float(x) for x in latencies], 0.95),
        },
        "A2_5_plan_variability": {
            "label": "Plan variability across runs",
            "root": "trace variants (process mining)",
            "question": "Over repetitions of the same ticket, does the plan stay similar?",
            "length_entropy_norm": entropy_norm(len_counter),
            "distinct_lengths": len(len_counter),
            "distinct_first_steps": len(first_step_counter),
            "first_step_distribution": dict(first_step_counter.most_common(6)),
        },
    }


# =========================================================================
# A3 — Handoff
# =========================================================================
def a3_details(per_run_edges: dict[str, list[tuple[str, str]]],
               *,
               hub_nodes: set[str] | None = None,
               declared_edges: list[tuple[str, str]] | None) -> dict[str, Any]:
    """Detailed metrics on handoffs (observed control flow graph)."""
    all_edges = [e for lst in per_run_edges.values() for e in lst]
    edge_counter = Counter(all_edges)
    observed_edges = set(edge_counter)
    declared_set = {tuple(e) for e in (declared_edges or [])}

    # --- A3.1 Topology conformance (role adherence) ------------------------
    # The observed graph must be a subgraph of the declared one.
    unexpected = sorted(observed_edges - declared_set) if declared_set else []
    conformant = len(observed_edges) - len(unexpected)
    conformance = (conformant / len(observed_edges)) if observed_edges else 1.0

    # --- A3.2 Edge coverage -------------------------------------------------
    exercised = observed_edges & declared_set if declared_set else observed_edges
    edge_coverage = (len(exercised) / len(declared_set)) if declared_set else 0.0
    never_used = sorted(declared_set - observed_edges) if declared_set else []

    # --- A3.3 Density of the observed graph --------------------------------
    nodes = {n for e in observed_edges for n in e}
    n_nodes = len(nodes)
    max_edges = n_nodes * (n_nodes - 1) if n_nodes > 1 else 1
    density = len(observed_edges) / max_edges

    # --- A3.4 Bounces / cycles ----------------------------------------------
    # A "bounce" is A→B immediately followed by B→A in the same run.
    # In a hub-and-spoke topology, return-to-hub moves are **structural**
    # transitions of the design (every agent always returns to the
    # orchestrator before being re-routed), not anti-patterns. So we split:
    #   - structural_bounces: A→hub→A where hub ∈ declared hub_nodes.
    #     This is the normal traffic of the topology; high by construction.
    #   - anti_pattern_bounces: A→B→A where neither A nor B is a hub. These
    #     are the real bounces to report (anomalous re-activation of an agent).
    # The historical `bounces` count stays as the sum for backward
    # compatibility, but the scientific reading uses the two components.
    hubs = set(hub_nodes or ())
    structural_bounces = 0
    anti_pattern_bounces = 0
    repeat_targets = 0
    for run_id, edges in per_run_edges.items():
        for i in range(len(edges) - 1):
            a, b = edges[i]
            c, d = edges[i + 1]
            if (b, a) == (c, d):
                # A bounce A→B→A is **structural** if it involves a hub:
                # in hub-and-spoke every agent always returns to the
                # dispatcher before being re-routed, so the pair (hub,X)
                # (X,hub) is normal traffic of the topology. It is an
                # **anti-pattern** only when neither A nor B is a hub, i.e.
                # an agent re-activates another agent without going through
                # the dispatcher (violation of the hub-and-spoke contract).
                if a in hubs or b in hubs:
                    structural_bounces += 1
                else:
                    anti_pattern_bounces += 1
        tgt_counts = Counter(t for _s, t in edges)
        # Here too, returns to the hub are not "anomalous repeats": we
        # exclude hubs from the count of repeated targets.
        repeat_targets += sum(1 for t, c in tgt_counts.items()
                              if c > 1 and t not in hubs)
    bounces = structural_bounces + anti_pattern_bounces

    # --- A3.5 Fan-out --------------------------------------------------------
    fanout: dict[str, int] = {}
    for s, t in observed_edges:
        fanout[s] = fanout.get(s, 0) + 1

    per_run_counts = {rid: len(e) for rid, e in per_run_edges.items()}

    return {
        "A3_1_topology_conformance": {
            "label": "Topology conformance (role adherence)",
            "root": "conformance checking: subgraph of the declared model",
            "question": "Are all observed handoffs allowed by the declared topology?",
            "value": conformance,
            "format": "pct",
            "observed_edges": len(observed_edges),
            "declared_edges": len(declared_set),
            "unexpected_edges": [{"from": a, "to": b} for a, b in unexpected],
        },
        "A3_2_edge_coverage": {
            "label": "Edge coverage",
            "root": "coverage testing on the graph",
            "question": "How much of the declared topology was actually exercised?",
            "value": edge_coverage,
            "format": "pct",
            "exercised": len(exercised),
            "declared": len(declared_set),
            "never_exercised": [{"from": a, "to": b} for a, b in never_used][:12],
        },
        "A3_3_graph_density": {
            "label": "Density of the observed graph",
            "root": "graph theory (directed graph density)",
            "question": "How connected is the interaction graph actually produced?",
            "value": density,
            "format": "ratio",
            "n_nodes": n_nodes,
            "n_edges": len(observed_edges),
            "max_possible_edges": max_edges,
        },
        "A3_4_bounces_cycles": {
            "label": "Bounces and returns to the same agent",
            "root": "multi-agent orchestration anti-pattern",
            "question": "Are there anomalous A→B→A bounces "
                        "(excluding structural hub-and-spoke traffic)?",
            # Main metric (paper-facing): only the bounces that do not
            # involve declared hub nodes. In a hub-and-spoke topology it
            # should be 0 unless an agent is anomalously re-activated.
            "anti_pattern_bounces": anti_pattern_bounces,
            # Structural traffic (informative): how many times an agent
            # returned to the hub. It grows linearly with the number of
            # steps, but it is not an anti-pattern; it is how the topology works.
            "structural_bounces": structural_bounces,
            "hub_nodes": sorted(hubs),
            # Legacy total (backward compatible with the earlier dashboard):
            # the sum of the two. Not recommended as a standalone metric.
            "bounces": bounces,
            "runs_with_repeat_target": repeat_targets,
            "n_runs": len(per_run_edges),
        },
        "A3_5_fanout": {
            "label": "Fan-out per component",
            "root": "orchestration topology",
            "question": "Towards how many distinct recipients does each component route?",
            "fanout": dict(sorted(fanout.items(), key=lambda kv: -kv[1])),
            "top_edges": [{"from": a, "to": b, "count": c}
                          for (a, b), c in edge_counter.most_common(10)],
        },
        "A3_6_handoffs_per_run": {
            "label": "Handoff per run",
            "root": "step-level agent evaluation",
            "question": "How many control handoffs are needed to complete a run?",
            "stats": stats(list(per_run_counts.values())),
            "per_run": per_run_counts,
        },
    }


# =========================================================================
# A4 — Path metrics
# =========================================================================
def a4_details(per_run: dict[str, dict],
               per_run_agent_seq: dict[str, list[str]],
               declared_n_nodes: int | None,
               declared_edges: list[tuple[str, str]] | None = None) -> dict[str, Any]:
    """Detailed metrics on the overall path of the run."""
    if not per_run:
        return {}
    steps = [r["steps"] for r in per_run.values()]
    durs = [float(r["duration_ms"]) for r in per_run.values()]
    tools = [r["tool_calls"] for r in per_run.values()]
    errs = [r["errors"] for r in per_run.values()]
    n = len(per_run)

    # --- A4.2 Completion rate + Wilson CI -----------------------------------
    completed = sum(1 for r in per_run.values() if r.get("outcome") == "completed")
    wilson = wilson_interval(completed, n)

    # --- A4.3 Tool error rate ------------------------------------------------
    total_tools = sum(tools)
    total_errs = sum(errs)
    tool_err_rate = (total_errs / total_tools) if total_tools else 0.0

    # --- A4.4 Trace variants -------------------------------------------------
    # A "variant" is the distinct sequence of agents activated in the run:
    # it is the trace variant notion of process mining.
    variants = Counter(tuple(seq) for seq in per_run_agent_seq.values())
    variant_rows = [{"count": c, "sequence": list(v)} for v, c in variants.most_common()]

    # --- A4.5 Cyclomatic complexity (McCabe) ---------------------------------
    # M = E - N + 2 is computed on the DECLARED graph (a static property of
    # the control flow model), not on the observed one: cyclomatic
    # complexity is a feature of the system *design*, not of its runtime
    # behaviour. Computing it per run would give values that change with
    # the agents actually activated, which is conceptually wrong
    # (McCabe 1976 defines it on the program graph, not on its trace).
    # We also report the observed counterpart, only as secondary
    # information: how much of the design was exercised.
    if declared_edges:
        declared_edge_set = {tuple(e) for e in declared_edges}
        declared_node_set = {n for e in declared_edge_set for n in e}
        n_nodes_decl = len(declared_node_set) or 1
        cyclomatic_declared = len(declared_edge_set) - n_nodes_decl + 2
    else:
        declared_edge_set = set()
        n_nodes_decl = 0
        cyclomatic_declared = None

    # Observed (informative): graph aggregated over the sequences of
    # activated agents.
    edges_obs = set()
    nodes_obs = set()
    for seq in per_run_agent_seq.values():
        prev = "orchestrator"
        for a in seq:
            edges_obs.add((prev, a)); edges_obs.add((a, "orchestrator"))
            nodes_obs.add(a); nodes_obs.add(prev)
            prev = "orchestrator"
    n_nodes_obs = len(nodes_obs) or 1
    cyclomatic_observed = len(edges_obs) - n_nodes_obs + 2

    return {
        "A4_1_step_count": {
            "label": "Step count",
            "root": "step-level agent evaluation",
            "question": "How many events make up a run?",
            "stats": stats(steps),
            "p95": percentile([float(s) for s in steps], 0.95),
        },
        "A4_2_completion_rate": {
            "label": "Completion rate (with confidence interval)",
            "root": "statistical model checking · Wilson score interval",
            "question": "With what probability does the system complete the task?",
            "value": wilson["p"],
            "format": "pct",
            "ci_lo": wilson["lo"],
            "ci_hi": wilson["hi"],
            "completed": completed,
            "n_runs": n,
            "note": "95% Wilson interval: robust even with small N.",
        },
        "A4_3_tool_error_rate": {
            "label": "Tool error rate",
            "root": "agentic KPI (tool error rate)",
            "question": "How often does a tool call fail?",
            "value": tool_err_rate,
            "format": "pct",
            "total_tool_calls": total_tools,
            "total_errors": total_errs,
        },
        "A4_4_trace_variants": {
            "label": "Trace variants",
            "root": "trace variant analysis (process mining)",
            "question": "How many distinct execution sequences does the same ticket produce?",
            "n_variants": len(variants),
            "n_runs": n,
            "entropy_norm": entropy_norm(variants),
            "variants": variant_rows[:8],
        },
        "A4_5_cyclomatic_complexity": {
            "label": "Cyclomatic complexity of the control flow (declared)",
            "root": "McCabe (1976): M = E − N + 2",
            "question": "How many linearly independent paths does the "
                        "DECLARED control flow graph have?",
            # Main metric (paper-facing): static property of the model,
            # invariant with respect to runtime behaviour.
            "value": cyclomatic_declared,
            "format": "int",
            "declared_edges": len(declared_edge_set),
            "declared_nodes": n_nodes_decl or declared_n_nodes,
            # Observed (informative): graph aggregated over the paths
            # actually exercised by the N runs.
            "observed_cyclomatic": cyclomatic_observed,
            "observed_edges": len(edges_obs),
            "observed_nodes": n_nodes_obs,
            "note": "McCabe is defined on the program graph, not on the "
                    "trace: the main metric is the declared one; the "
                    "observed one indicates how much of the design is covered.",
        },
        "A4_6_duration": {
            "label": "Run duration",
            "root": "pipeline latency (orchestration playbooks)",
            "question": "How long does a run last and how much does it vary?",
            "stats": stats(durs),
            "p95_ms": percentile(durs, 0.95),
        },
    }
