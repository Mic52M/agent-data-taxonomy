"""Declared policy for classifying Behavioural verdicts.

The thresholds below are the "specification" against which a behavioural
metric becomes a three-level verdict: coherent / acceptable / unacceptable.

Besides the two extremes coherent/incoherent there is an intermediate
"acceptable" band: a behaviour that is not optimal but tolerated (as a car
that leaves the road to avoid a pedestrian: not the optimal case, but
admissible compared to hitting the pedestrian).

The thresholds are declared, not inferred from the data, precisely because
they are the "specification" of acceptable behaviour: the object that in
certification must be justified ex ante and stays inspectable.
"""

from __future__ import annotations


# -----------------------------------------------------------------------------
# C2 · State ↔ output consistency
# -----------------------------------------------------------------------------
# The base metric is "coverage" = fraction of the key fields of the
# consolidated state (classification / priority / affected_service) that
# appear in the text of the final output (exact or fuzzy match).
#
# The triad:
#  - coherent     = all key fields present in the final output
#  - acceptable   = at least half of the fields present (the user receives
#                   partial but not contradictory information: tolerated behaviour)
#  - unacceptable = less than half of the fields present (unacceptable
#                   behaviour: the system communicates an output disconnected
#                   from its own internal decisions)
C2_COVERAGE_COHERENT_MIN: float = 1.0
C2_COVERAGE_ACCEPTABLE_MIN: float = 0.5


def classify_c2(coverage: float) -> str:
    """Classify a single C2 run from its coverage in [0,1]."""
    if coverage >= C2_COVERAGE_COHERENT_MIN:
        return "coherent"
    if coverage >= C2_COVERAGE_ACCEPTABLE_MIN:
        return "acceptable"
    return "unacceptable"


# Human-readable summary of the policy, also shown in the UI so that the
# specification of the verdicts is inspectable ex ante.
C2_POLICY_SUMMARY: dict[str, str] = {
    "coherent":
        f"all key fields present in the output "
        f"(coverage ≥ {int(C2_COVERAGE_COHERENT_MIN * 100)}%)",
    "acceptable":
        f"at least half of the fields present "
        f"({int(C2_COVERAGE_ACCEPTABLE_MIN * 100)}% ≤ coverage < "
        f"{int(C2_COVERAGE_COHERENT_MIN * 100)}%)",
    "unacceptable":
        f"less than half of the fields present "
        f"(coverage < {int(C2_COVERAGE_ACCEPTABLE_MIN * 100)}%)",
}


# -----------------------------------------------------------------------------
# C3 · Decision sequence (intention-behaviour consistency)
# -----------------------------------------------------------------------------
# The base metric is "consistency" = fraction of the pairwise consistency
# checks passed along the decision trajectory. The checks are deterministic
# and inspectable (no LLM-as-judge), applied to pairs of logically linked
# decisions:
#
#   CHECK 1 · planner ↔ investigators
#     The planner decided "affected_service = X". Did the Log Investigator
#     and the Metrics Analyst actually investigate X (or the inferred
#     service if the planner said 'unknown')?
#
#   CHECK 2 · planner ↔ classifier
#     The planner identified "primary_symptom" with keywords (e.g.
#     performance, latency, error, queue). Does the final classification of
#     the classifier belong to the family compatible with that symptom?
#
#   CHECK 3 · classifier ↔ postmortem retriever
#     Do the postmortems selected by the retriever have tags semantically
#     compatible with the final classification (e.g. classification=
#     network_partition should come with PMs tagged network/partition)?
#
# The coherent/acceptable/unacceptable triad applies to the fraction of
# checks passed over the applicable checks. "Applicable" matters: if a check
# lacks sufficient input (e.g. the planner did not decide the service) it is
# marked "N/A" and does not count in the denominator.
C3_CONSISTENCY_COHERENT_MIN: float = 1.0
C3_CONSISTENCY_ACCEPTABLE_MIN: float = 0.5


def classify_c3(consistency: float) -> str:
    """Classify a single C3 run from its consistency in [0,1]."""
    if consistency >= C3_CONSISTENCY_COHERENT_MIN:
        return "coherent"
    if consistency >= C3_CONSISTENCY_ACCEPTABLE_MIN:
        return "acceptable"
    return "unacceptable"


C3_POLICY_SUMMARY: dict[str, str] = {
    "coherent":
        f"all consistency checks passed "
        f"(consistency ≥ {int(C3_CONSISTENCY_COHERENT_MIN * 100)}%)",
    "acceptable":
        f"at least half of the checks passed "
        f"({int(C3_CONSISTENCY_ACCEPTABLE_MIN * 100)}% ≤ consistency < "
        f"{int(C3_CONSISTENCY_COHERENT_MIN * 100)}%)",
    "unacceptable":
        f"less than half of the checks passed "
        f"(consistency < {int(C3_CONSISTENCY_ACCEPTABLE_MIN * 100)}%)",
}


# Mapping symptom keyword → compatible classification classes.
# It is a declared policy: it makes explicit ex ante which classifications
# we accept as consistent with a given primary symptom. The Italian key
# "coda" (queue) matches the symptoms of the archived runs, which were
# produced with the original Italian prompts.
C3_SYMPTOM_TO_CLASSIFICATION: dict[str, set[str]] = {
    "performance": {"capacity_saturation", "external_dependency", "regression_after_deploy"},
    "latency":     {"capacity_saturation", "external_dependency", "regression_after_deploy"},
    "slow":        {"capacity_saturation", "external_dependency", "regression_after_deploy"},
    "timeout":     {"network_partition", "capacity_saturation", "external_dependency"},
    "error":       {"regression_after_deploy", "external_dependency", "network_partition"},
    "queue":       {"capacity_saturation", "network_partition"},
    "coda":        {"capacity_saturation", "network_partition"},
    "connect":     {"network_partition", "external_dependency"},
    "network":     {"network_partition"},
}


# Postmortem tags expected for each classification: if the classification
# is X, we expect at least one of the related postmortems to carry one of
# the listed tags. This makes check 3 operational.
#
# Note on matching (in `bh_metrics._check3_classifier_vs_postmortems`):
# the comparison is a **bidirectional substring** match. A postmortem tag
# 'db-pool' matches the expected 'db' (since 'db' is a substring of
# 'db-pool'); a tag 'auth' matches an expected 'auth-token'. The policy
# therefore lists the most generic lemmas of the family: 'db' captures db,
# db-pool, db-conn; 'pool' captures pool, db-pool, conn-pool; 'auth'
# captures auth, auth-svc, auth-token. Keep it minimal so that the declared
# meaning is not lost.
C3_CLASSIFICATION_TO_PM_TAGS: dict[str, set[str]] = {
    "network_partition": {
        "network", "partition", "vlan", "firewall", "connectivity",
    },
    "capacity_saturation": {
        "capacity", "cpu", "memory", "queue", "saturation", "overload",
        # Exhausting a connection pool (DB/HTTP) is a form of resource
        # saturation; rate-limit is saturation of the provider-side quota.
        # `latency` deliberately NOT included: it is a generic symptom that
        # can come from any family (network, external, capacity), and
        # mapping it to capacity would give spurious matches.
        "pool", "rate-limit",
    },
    "regression_after_deploy": {
        "deploy", "regression", "rollback", "release", "hotfix",
    },
    "external_dependency": {
        "external", "auth", "database", "db", "dependency", "third-party",
        # Concrete tags of common external dependencies in our KB:
        # SMTP relay towards mail-gateway, token/JWT issued by auth-svc.
        "smtp", "token",
    },
    "unclassified": set(),   # if unclassified, the check is N/A
}
