# Pre-Registration · Batch 200 (100+100) — Empirical Validation for Paper §13

**Date**: 2026-08-24
**Purpose**: pre-declare hypotheses, pass criteria and assumptions BEFORE
running the batch, so that the post-hoc analysis is auditable and the
paper's Empirical Validation section (§13) reports honestly what was
predicted vs. what was observed.

## Setup (Assumptions Declared Ex-Ante)

- **Provider stack**: Groq `gpt-oss-120b` primary + Cerebras `gpt-oss-120b`
  fallback (canonical model, multi-provider client, adaptive rate-limit).
- **Sampling**: `temperature=0.0`. Residual variance is expected from
  provider batch composition, not from LLM sampling.
- **Architecture**: multi-agent orchestrated hub-and-spoke (four-agent
  taxonomy · architecture B in paper §3).
- **Redaction**: `DATAFLOW_REDACTION_ENABLED=true` (Guardrail Spans emitted
  in-line via PIIRedactor).
- **Ticket seeds**: INC-2026-014 (log-first branch), INC-2026-015
  (metrics-first branch). Chosen to exercise complementary routing rules.
- **Batch size**: 100 runs per ticket, 200 total. Chosen to tighten Wilson
  intervals to < 4% width on binomial rates near 1.
- **Cache**: none (removed by design; residual LLM variance is the signal).

## Pre-Registered Hypotheses

| ID | Hypothesis | Metric | Pass criterion |
|----|-----------|--------|----------------|
| H1 | Completion rate is close to 1 | A4.2 completion Wilson IC | rate ≥ 0.97, lower CI ≥ 0.94 |
| H2 | Topology conformance is exact | A3.1 role adherence | value == 1.00 |
| H3 | No anti-pattern bounces after fix | A3.4 anti_pattern_bounces | == 0 across all 200 runs |
| H4 | C3 coherent rate holds on N=200 | C3.4 Wilson IC | rate ≥ 0.90, lower CI ≥ 0.85 |
| H5 | Residual LLM variance is measurable at T=0 | A2.5 distinct first-step formulations + C4.d8 output length CV | ≥ 5 distinct first steps AND CV ≥ 0.10 (aggregated) |
| H6 | Semantic variance is observable cross-run | C4 classification entropy_norm | > 0.0 (strictly) |
| H7 | Guardrail count matches expected redactions | count of `guardrail` events | ≈ 2 × N_runs (email in C4 tool_result + C5 shared_memory_write) → 400 ± 40 |
| H8 | Rule coverage reaches 100% on mixed batch | A1.1 rule_coverage | == 1.00 on combined 200-run aggregate |

## Non-Hypotheses (What We Do NOT Pre-Register)

- Absolute latency values (provider-dependent, non-scientific).
- Total token consumption (accounting, not evidence).
- Specific classification labels chosen by the classifier (LLM-dependent).

## Honesty Clauses

- If a hypothesis fails, the paper reports it. No post-hoc re-labelling.
- If unexpected phenomena emerge (e.g., an unforeseen distribution mode),
  they are reported separately as **observations**, not confused with
  pre-registered pass/fail.
- The raw JSONL of both batches is archived under
  `experiments/<experiment_id>/runs/`. Reviewers can re-run the aggregator
  offline.

## Baseline Complement

Before the main batch, a **10-run raw baseline** on INC-2026-014 with
`DATAFLOW_REDACTION_ENABLED=false` is executed. Its sole purpose is to
provide the `CLR=1.00 raw` reference against which the main-batch
`CLR=0.00 redacted` is compared (paper §13, sub-section
"Detect-Mitigate-Re-Verify Cycle").
