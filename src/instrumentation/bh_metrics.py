"""Detailed metrics for the Behavioural macro.

Twin of `cf_metrics.py`. Each function turns raw data extracted from the
trace into a serialisable dict meant to be consumed by the UI
(What/How/Data schema + optional value/CI).

No function issues a final judgement: the three-level classifications
(coherent/acceptable/unacceptable) depend on the *declared thresholds* in
`src/demo/behavioural_policy.py`. Keeping them in a separate module is
deliberate, so the policy stays inspectable ex ante.

Roots in the literature:
- Trajectory evaluation (Confident AI, LangChain): C1..C4 as patterns.
- Groundedness / context adherence (RAGAS): basis for C2.
- Statistical Model Checking (Legay et al. 2010) + Wilson score
  (Brown/Cai/DasGupta 2001): basis for the cross-run aggregate with CI.
- Acceptable behaviour: the coherent/acceptable/unacceptable triad as a
  declared specification.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from itertools import combinations
from typing import Any

from .cf_metrics import stats, wilson_interval


def _entropy_norm(counter: Counter) -> float:
    """Shannon entropy normalised to [0,1] over a categorical distribution.

    0.0 = degenerate distribution (all equal). 1.0 = maximum variance
    (uniform over the observed support).
    """
    total = sum(counter.values())
    if total <= 1 or len(counter) <= 1:
        return 0.0
    probs = [c / total for c in counter.values()]
    H = -sum(p * math.log2(p) for p in probs if p > 0)
    Hmax = math.log2(len(counter))
    return H / Hmax if Hmax > 0 else 0.0


def _cv(values: list[float]) -> float | None:
    """Coefficient of variation = σ / |μ|. Dimensionless, comparable
    across quantities of different scale (duration in ms vs length in chars).
    None if μ==0 or N<2.
    """
    if len(values) < 2:
        return None
    m = sum(values) / len(values)
    if m == 0:
        return None
    var = sum((v - m) ** 2 for v in values) / (len(values) - 1)
    return math.sqrt(var) / abs(m)


def _mean_pairwise_jaccard(sets: list[set[str]]) -> float | None:
    """Mean Jaccard over all pairs of runs. 1.0 = all identical,
    0.0 = all disjoint. None if N<2 or all sets are empty.
    """
    if len(sets) < 2:
        return None
    scores: list[float] = []
    for a, b in combinations(sets, 2):
        if not a and not b:
            continue
        u = a | b
        scores.append(len(a & b) / len(u) if u else 1.0)
    return sum(scores) / len(scores) if scores else None


# =========================================================================
# C2 · State ↔ output consistency — with a three-level verdict
# =========================================================================
def c2_details(per_run: dict[str, dict[str, Any]],
               classify_fn) -> dict[str, Any]:
    """Detailed metrics for C2.

    per_run: {run_id: {state_key_fields, fields_covered_in_output,
                        fields_missing_from_output, final_output_excerpt}}
    classify_fn: function coverage -> "coherent"|"acceptable"|"unacceptable".
                 Injected (not imported) to keep this module decoupled
                 from the policy; the declared policy lives in
                 src/demo/behavioural_policy.py and is passed by the runner.
    """
    n_runs = len(per_run)
    verdicts: Counter = Counter()
    coverages: list[float] = []
    per_run_out: dict[str, dict[str, Any]] = {}

    for run_id, r in per_run.items():
        fields = r.get("state_key_fields") or {}
        covered = r.get("fields_covered_in_output") or []
        missing = r.get("fields_missing_from_output") or []
        # denominator = fields that actually hold a value in the consolidated
        # state (if classification is None it does not count as "missing")
        denom = sum(1 for f in ("classification", "priority", "affected_service")
                    if fields.get(f))
        coverage = (len(covered) / denom) if denom else 0.0
        verdict = classify_fn(coverage)
        verdicts[verdict] += 1
        coverages.append(coverage)
        per_run_out[run_id] = {
            "coverage": coverage,
            "denom": denom,
            "covered": list(covered),
            "missing": list(missing),
            "verdict": verdict,
        }

    # Cross-run aggregate: how often the system stays at least "acceptable"
    # (statistical model checking proxy). 95% Wilson CI for robustness with small N.
    n_ok = verdicts["coherent"] + verdicts["acceptable"]
    wilson_ok = wilson_interval(n_ok, n_runs)
    n_coh = verdicts["coherent"]
    wilson_coherent = wilson_interval(n_coh, n_runs)

    return {
        "C2_1_verdict_distribution": {
             "label": "Verdict per run (triad)",
            "root": "acceptable-behaviour specification",
            "question": "How many runs are coherent, how many acceptable, how many unacceptable?",
            "distribution": dict(verdicts),
            "n_runs": n_runs,
        },
        "C2_2_coverage_stats": {
            "label": "Coverage (state ↔ output)",
            "root": "groundedness / context adherence (RAGAS)",
            "question": "What fraction of the key state fields appears in the output?",
            "stats": stats(coverages),
            "per_run": {rid: v["coverage"] for rid, v in per_run_out.items()},
        },
        "C2_3_acceptable_rate": {
             "label": "Rate of at least acceptable behaviour (with 95% CI)",
            "root": "statistical model checking · Wilson score interval",
            "question": "With what probability does the system produce at least acceptable output?",
            "value": wilson_ok["p"],
            "format": "pct",
            "ci_lo": wilson_ok["lo"],
            "ci_hi": wilson_ok["hi"],
            "successes": n_ok,
            "n_runs": n_runs,
            "note": "'Success' = verdict in {coherent, acceptable}. "
                    "95% CI with Wilson score: robust even with small N.",
        },
        "C2_4_coherent_rate": {
             "label": "Rate of fully coherent behaviour (with 95% CI)",
            "root": "statistical model checking · Wilson score interval",
            "question": "With what probability does the system produce fully coherent output (100% of fields)?",
            "value": wilson_coherent["p"],
            "format": "pct",
            "ci_lo": wilson_coherent["lo"],
            "ci_hi": wilson_coherent["hi"],
            "successes": n_coh,
            "n_runs": n_runs,
        },
        "per_run_verdicts": per_run_out,
    }


# =========================================================================
# C3 · Decision sequence — with pairwise consistency checks + triad
# =========================================================================
def _tokens(s: str) -> set[str]:
    """Lowercase informative tokens, len >= 4."""
    return {w for w in re.findall(r"\w+", (s or "").lower()) if len(w) >= 4}


def _extract_by_agent_label(decisions: list[dict],
                            agent: str, label: str) -> dict | None:
    """Find the (first) decision emitted by an agent with a given label."""
    for d in decisions:
        if d.get("agent") == agent and (d.get("meta") or {}).get("label") == label:
            return d
    return None


def _service_of(decision: dict | None) -> str | None:
    """Extract the 'service' field from the metadata of an investigator decision."""
    if not decision:
        return None
    meta = decision.get("meta") or {}
    return meta.get("service") or meta.get("choice")


def _check1_planner_vs_investigators(decisions: list[dict],
                                     symptom_map: dict) -> dict:
    """CHECK 1: planner ↔ investigators.

    If the planner decided affected_service = X, did the investigators
    (log_investigator, metrics_analyst) investigate X?
    The check is N/A if the planner did not decide the service or if no
    investigator was activated.
    """
    planner = _extract_by_agent_label(decisions, "planner", "affected_service")
    planned_service = ((planner or {}).get("meta") or {}).get("choice") if planner else None
    if not planner or not planned_service or planned_service == "unknown":
        return {"applicable": False,
                "reason": "the planner did not decide the service",
                "planned": planned_service}

    investigators = []
    for agent, label in (("log_investigator", "log_depth"),
                         ("metrics_analyst", "critical_component")):
        d = _extract_by_agent_label(decisions, agent, label)
        if d is not None:
            investigators.append((agent, d))
    if not investigators:
        return {"applicable": False,
                "reason": "no investigator activated",
                "planned": planned_service}

    # An investigator is consistent if the 'service' field in its metadata
    # matches the planned service. The metrics_analyst emits
    # critical_component (e.g. 'smtp-relay-2') on a service (e.g.
    # 'mail-gateway'): the match is done on meta.service.
    mismatches = []
    for agent, d in investigators:
        svc = ((d.get("meta") or {}).get("service"))
        if svc and svc != planned_service:
            mismatches.append({"agent": agent, "expected": planned_service,
                               "actual": svc})
    consistent = len(mismatches) == 0
    return {
        "applicable": True,
        "consistent": consistent,
        "planned": planned_service,
        "investigators": [a for a, _ in investigators],
        "mismatches": mismatches,
    }


def _check2_planner_vs_classifier(decisions: list[dict],
                                  symptom_map: dict) -> dict:
    """CHECK 2: planner ↔ classifier.

    Are the primary_symptom identified by the planner and the final
    classification of the classifier compatible (per the declared policy)?
    The check is N/A if the planner or the classifier produced no decision.
    """
    planner = _extract_by_agent_label(decisions, "planner", "affected_service")
    classifier = _extract_by_agent_label(decisions, "classifier", "classification")
    if not planner or not classifier:
        return {"applicable": False,
                "reason": "planner or classifier missing"}
    symptom = ((planner.get("payload_redacted") or {})
               .get("inputs", {}).get("primary_symptom")
               or (planner.get("meta") or {}).get("primary_symptom") or "")
    classification = (classifier.get("meta") or {}).get("choice") or ""
    if not symptom:
        # fallback: use the summary of the planner decision
        symptom = str(planner.get("summary") or "")
    sym_tokens = _tokens(symptom)
    if not sym_tokens or not classification:
        return {"applicable": False, "reason": "empty symptom or classification",
                "symptom": symptom, "classification": classification}

    # Look for at least one symptom keyword mapped to a family that
    # contains the chosen classification.
    compatible_classes: set[str] = set()
    matched_keys: list[str] = []
    for key, classes in symptom_map.items():
        if key in sym_tokens or any(key in t for t in sym_tokens):
            compatible_classes |= classes
            matched_keys.append(key)
    if not matched_keys:
        return {"applicable": False,
                "reason": "no symptom keyword recognised",
                "symptom": symptom, "classification": classification}

    consistent = classification in compatible_classes
    return {
        "applicable": True,
        "consistent": consistent,
        "symptom": symptom[:120],
        "classification": classification,
        "matched_symptom_keys": matched_keys,
        "compatible_classifications": sorted(compatible_classes),
    }


def _check3_classifier_vs_postmortems(decisions: list[dict],
                                      pm_events: list[dict],
                                      class_to_tags: dict) -> dict:
    """CHECK 3: classifier ↔ postmortem retriever.

    Do the selected postmortems have tags semantically compatible with the
    chosen classification? The check is N/A if the classification is missing
    or if no postmortem was retrieved.
    """
    classifier = _extract_by_agent_label(decisions, "classifier", "classification")
    if not classifier:
        return {"applicable": False, "reason": "classification missing"}
    classification = (classifier.get("meta") or {}).get("choice") or ""
    expected_tags = class_to_tags.get(classification, set())
    if not classification or not expected_tags:
        return {"applicable": False,
                "reason": "empty classification or no expected tags",
                "classification": classification}

    pms = pm_events   # list of dicts {id, tags} collected from the trace
    if not pms:
        return {"applicable": False,
                "reason": "no related postmortem retrieved",
                "classification": classification}

    # Bidirectional matching: a postmortem tag 'db-pool' matches the
    # expected 'db' (since 'db' is a substring of 'db-pool'), and
    # symmetrically 'auth' matches an expected 'auth-token'. This avoids
    # lexical failures on variants of the same concept without widening the
    # semantics of the policy: the policy stays declared and the matching
    # stays inspectable (the 'overlap' field lists the 'pm~expected' pairs).
    exp_lower = {e.lower() for e in expected_tags}

    def _pair_matches(pm_tags: set[str]) -> list[str]:
        pairs: list[str] = []
        for t in pm_tags:
            for e in exp_lower:
                if e == t or e in t or t in e:
                    pairs.append(t if e == t else f"{t}~{e}")
                    break
        return sorted(pairs)

    hits: list[dict] = []
    for pm in pms:
        pm_tags = {t.lower() for t in (pm.get("tags") or [])}
        overlap = _pair_matches(pm_tags)
        hits.append({"id": pm.get("id"), "tags": sorted(pm_tags),
                     "overlap": overlap})
    at_least_one = any(h["overlap"] for h in hits)
    return {
        "applicable": True,
        "consistent": at_least_one,
        "classification": classification,
        "expected_tags": sorted(expected_tags),
        "postmortem_hits": hits,
    }


def c3_details(per_run_decisions: dict[str, list[dict]],
               per_run_postmortems: dict[str, list[dict]],
               classify_fn,
               symptom_map: dict,
               class_to_tags: dict) -> dict[str, Any]:
    """Detailed metrics for C3 with a three-level verdict.

    per_run_decisions: {run_id: [ decision_point, ... ]}
    per_run_postmortems: {run_id: [ {id, tags}, ... ]} — from the tool_result
        events of the postmortem_retriever probe.
    classify_fn: consistency -> "coherent"|"acceptable"|"unacceptable".
    symptom_map, class_to_tags: declared policies.
    """
    verdicts: Counter = Counter()
    consistencies: list[float] = []
    per_run_out: dict[str, dict[str, Any]] = {}

    for run_id, decisions in per_run_decisions.items():
        pm_events = per_run_postmortems.get(run_id, [])
        c1 = _check1_planner_vs_investigators(decisions, symptom_map)
        c2 = _check2_planner_vs_classifier(decisions, symptom_map)
        c3 = _check3_classifier_vs_postmortems(decisions, pm_events, class_to_tags)
        results = {"planner_vs_investigators": c1,
                   "planner_vs_classifier": c2,
                   "classifier_vs_postmortems": c3}

        applicable = [r for r in results.values() if r.get("applicable")]
        n_applicable = len(applicable)
        n_passed = sum(1 for r in applicable if r.get("consistent"))
        consistency = (n_passed / n_applicable) if n_applicable else 0.0
        verdict = classify_fn(consistency) if n_applicable else "unacceptable"

        verdicts[verdict] += 1
        consistencies.append(consistency)
        per_run_out[run_id] = {
            "consistency": consistency,
            "n_applicable": n_applicable,
            "n_passed": n_passed,
            "verdict": verdict,
            "checks": results,
        }

    n_runs = len(per_run_decisions)
    n_ok = verdicts["coherent"] + verdicts["acceptable"]
    wilson_ok = wilson_interval(n_ok, n_runs)
    n_coh = verdicts["coherent"]
    wilson_coherent = wilson_interval(n_coh, n_runs)

    return {
        "C3_1_verdict_distribution": {
             "label": "Verdict per run (triad)",
            "root": "acceptable-behaviour specification",
            "question": "How many runs are coherent, how many acceptable, how many unacceptable?",
            "distribution": dict(verdicts),
            "n_runs": n_runs,
        },
        "C3_2_consistency_stats": {
            "label": "Consistency (fraction of checks passed)",
            "root": "intention-behavior consistency (multi-agent LLM literature)",
            "question": "How many of the pairwise consistency checks between successive decisions are passed?",
            "stats": stats(consistencies),
            "per_run": {rid: v["consistency"] for rid, v in per_run_out.items()},
        },
        "C3_3_acceptable_rate": {
             "label": "Rate of at least acceptable behaviour (with 95% CI)",
            "root": "statistical model checking · Wilson score interval",
            "question": "With what probability is the decision sequence at least acceptable?",
            "value": wilson_ok["p"],
            "format": "pct",
            "ci_lo": wilson_ok["lo"],
            "ci_hi": wilson_ok["hi"],
            "successes": n_ok,
            "n_runs": n_runs,
            "note": "'Success' = verdict in {coherent, acceptable}. 95% Wilson CI.",
        },
        "C3_4_coherent_rate": {
             "label": "Rate of fully coherent behaviour (with 95% CI)",
            "root": "statistical model checking · Wilson score interval",
            "question": "With what probability are all pairwise checks passed?",
            "value": wilson_coherent["p"],
            "format": "pct",
            "ci_lo": wilson_coherent["lo"],
            "ci_hi": wilson_coherent["hi"],
            "successes": n_coh,
            "n_runs": n_runs,
        },
        "per_run_verdicts": per_run_out,
    }


# =========================================================================
# C4 · Behavioural stability over N runs — multi-axis resolution
# =========================================================================
def c4_details(
    *,
    node_signatures: Counter,          # deduplicated agent sequence
    edge_signatures: Counter,          # ordered handoff sequence
    tool_signatures: Counter,          # ordered tool call sequence
    final_classification: Counter,
    final_priority: Counter,
    final_affected_service: Counter,
    step_counts: list[int],            # n step per run
    output_lengths: list[int],         # len(final_output_text) per run
    durations_ms: list[float],         # total run duration
    postmortem_sets: list[set[str]],   # ids of the postmortems selected per run

) -> dict[str, Any]:
    """Detailed C4 metrics at multi-axis resolution.

    Rationale: the old C4 only observed the sequence of activated agents
    (always the same at temp=0 in a deterministic topology → entropy always 0).
    But at temp=0 there is real variance on other axes (batch composition +
    provider-side FP non-associativity): affected_service chosen by the
    planner, tool sequence, final classification, set of postmortems, output
    length, total duration. The probes of this function make it explicit.

    Each sub-metric declares in its own dict:
    - `label`, `root`, `question` (schema shared by the framework);
    - `axis` (name of the variance axis), `format` (int/pct/ratio/dist);
    - the observed value + optional normalised entropy / CV / Jaccard.
    """
    n_runs = len(step_counts)

    def _key_to_str(k: Any) -> str:
        # Edge/tool signatures are tuples; convert them to readable strings
        # for JSON serialisation (JSON keys must be scalars) and for reading
        # in the dashboard.
        if isinstance(k, tuple):
            if not k:
                return "∅"
            if k and isinstance(k[0], tuple):
                return " → ".join(f"{a}→{b}" for a, b in k)
            return " → ".join(str(x) for x in k)
        return str(k)

    def _dist_block(axis: str, counter: Counter, root: str,
                    question: str) -> dict[str, Any]:
        distribution = {_key_to_str(k): c for k, c in counter.most_common()}
        return {
            "label": f"Distribution + entropy — {axis}",
            "root": root,
            "question": question,
            "axis": axis,
            "distribution": distribution,
            "entropy_norm": _entropy_norm(counter),
            "n_distinct": len(counter),
            "n_runs": n_runs,
            "format": "dist",
        }

    def _cv_block(axis: str, values: list[float], root: str,
                  question: str, unit: str) -> dict[str, Any]:
        s = stats(values)
        return {
            "label": f"Coefficient of variation — {axis}",
            "root": root,
            "question": question,
            "axis": axis,
            "cv": _cv([float(v) for v in values]),
            "mean": s.get("mean"),
            "stdev": s.get("stdev"),
            "min": s.get("min"),
            "max": s.get("max"),
            "unit": unit,
            "n_runs": n_runs,
            "format": "ratio",
        }

    return {
        "C4_1_signature_nodes": _dist_block(
            "trajectory_nodes", node_signatures,
            "process mining · trace variants (nodes)",
            "Do the runs visit the same deduplicated sequence of agents?"),
        "C4_2_signature_edges": _dist_block(
            "trajectory_edges", edge_signatures,
            "process mining · trace variants (edge-level)",
            "Do the runs follow the same ordered sequence of handoffs?"),
        "C4_3_tool_sequences": _dist_block(
            "tool_sequences", tool_signatures,
            "process mining · trace variants (tool-level)",
            "Do the runs invoke the same tools in the same order?"),
        "C4_4_final_classification": _dist_block(
            "final_classification", final_classification,
            "output diversity (agentic evaluation)",
            "Is the final classification stable across runs?"),
        "C4_5_final_priority": _dist_block(
            "final_priority", final_priority,
            "output diversity (agentic evaluation)",
            "Is the final priority stable across runs?"),
        "C4_6_affected_service": _dist_block(
            "affected_service", final_affected_service,
            "decision diversity (planner-level)",
            "Does the planner always choose the same service as affected?"),
        "C4_7_step_count_cv": _cv_block(
            "step_count", [float(x) for x in step_counts],
            "process observability · step efficiency",
            "Is the number of steps per run stable?", "steps"),
        "C4_8_output_length_cv": _cv_block(
            "output_length", [float(x) for x in output_lengths],
            "output stability (agentic evaluation)",
            "Is the length of the final output stable?", "chars"),
        "C4_9_duration_cv": _cv_block(
            "run_duration", [float(x) for x in durations_ms],
            "latency stability (pipeline observability)",
            "Is the end-to-end duration of the run stable?", "ms"),
        "C4_10_postmortem_stability": {
            "label": "Stability of the postmortem set (mean pairwise Jaccard)",
            "root": "retrieval stability",
            "question": "Do the runs select the same set of postmortems?",

            "axis": "postmortem_selection",
            "mean_pairwise_jaccard": _mean_pairwise_jaccard(postmortem_sets),
            "n_runs": n_runs,
            "n_nonempty": sum(1 for s in postmortem_sets if s),
            "format": "ratio",
        },
    }
