# Detailed metrics — Control Flow macro

Each control-flow evidence (A1..A4) is broken down into point metrics. This
document explains, for each one: **what it measures**, **how it is
computed**, **which root in the literature it rests on** and **how to read
it**.

Implementation: [`src/instrumentation/cf_metrics.py`](../../src/instrumentation/cf_metrics.py).
Declared topology and rules (reference for conformance):
[`src/demo/topology.py`](../../src/demo/topology.py).

> Scope note: none of these metrics issues a conformance judgement. They
> are **descriptors**. The threshold and the verdict are later decisions,
> which belong to the certification process and not to the measurement
> layer.

---

## Framing: where these metrics come from

The metrics draw on established lines of work, adapted to the agentic
setting.

| Line of work | What it provides | Metrics derived from it |
|---|---|---|
| **Process mining / conformance checking** (van der Aalst; Entropia, Polyvyanyy et al.) | fitness, precision, trace variants, entropy measures | A2.3, A2.5, A4.4, A1.2 |
| **Software testing / static analysis** | branch coverage, cyclomatic complexity (McCabe 1976) | A1.1, A3.2, A4.5 |
| **Agent evaluation / observability** | completion rate, tool error rate, step efficiency, decision surface | A1.4, A1.5, A3.6, A4.1, A4.3 |
| **Statistical model checking** | estimation of proportions with a confidence interval (Wilson) | A4.2 |

The underlying idea, borrowed from conformance checking: there is a
**declared model** (the topology of the agents and the routing rules) and an
**observed behaviour** (the traces). The metrics quantify the relation
between the two — how much of the model was exercised, how much of the
observed behaviour is admitted by the model, and how stable the behaviour
is.

---

## A1 — Orchestrator decisions

### A1.1 · Rule activation coverage
- **What**: share of the declared routing rules that were actually
  activated at least once.
- **How**: the `reason` field of each `orchestrator_decision` is compared
  with the list of rules in `ROUTING_RULES`. Rules with zero activations
  are **dead branches**.
- **Root**: *branch coverage* in software testing.
- **Reading**: coverage < 100% is not a defect in itself — it means that the
  tested scenario does not exercise all branches. It is however necessary
  information: a rule never activated is a rule **not verified**.

### A1.2 · Distribution of decisions + entropy
- **What**: how decisions are distributed across the possible targets, and
  how concentrated the distribution is.
- **How**: count per target and per reason; Shannon entropy normalised in
  [0,1].
- **Root**: entropy measures of conformance checking (Entropia).
- **Reading**: low entropy = predictable and concentrated routing; high =
  the system explores many different branches.

### A1.3 · Routing determinism
- **What**: given the same state context, does the orchestrator always take
  the same decision?
- **How**: a *context signature* is built (ordered set of the state keys
  filled at decision time) and it is checked whether each signature maps to
  a single target.
- **Root**: determinism of the routing function; conformance at the
  decision level.
- **Reading and declared limit**: the signature uses **the keys, not the
  values** of the state. Two different moments with the same filled keys but
  different values are indistinguishable, so the metric can report apparent
  ambiguities. It is a **conservative proxy**: it underestimates
  determinism, it does not overestimate it. The orchestrator is
  deterministic by construction (`decide_next` is a pure function); the
  metric measures how much of this is *observable from the trace*, which is
  a different and, for certification, more interesting thing.

### A1.4 · Branching factor
- **What**: how many alternatives were available when the orchestrator
  decided.
- **How**: from the `alternatives` field of the event (later rules that
  evaluated to true at evaluation time).
- **Root**: *decision surface* in the agent observability literature.
- **Reading**: branching factor 0 = forced decision (only one rule true).
  A high share of forced decisions indicates strongly constrained routing,
  hence more easily certifiable in a structural way.

### A1.5 · Decisions per run
- **What**: how many decisions are needed to complete a run (min/mean/max/σ).
- **Root**: step-level agent evaluation.

---

## A2 — Planning spans

### A2.1 · Plan length
- **What**: number of steps in the plan produced by the planner, with its
  distribution.
- **Root**: planning span / decision surface.

### A2.2 · Replanning rate
- **What**: share of runs in which the plan was revised at least once.
- **Reading**: a high replanning rate indicates planning instability; it is
  one of the corroborating evidences for workflow robustness (absence of
  infinite planning loops).

### A2.3 · Plan-execution fitness / precision
- **What**: how well the declared plan matches what was actually executed.
  - **fitness** = share of planned steps that can be traced to an agent
    actually executed (*was the plan followed?*);
  - **precision** = share of executed agents that were foreseen by the plan
    (*were there unplanned steps?*).
- **Root**: the two classic dimensions of conformance checking — fitness
  (the log replays on the model) and precision (the model does not admit
  extra behaviour).
- **Declared limit**: the plan is free text, so the matching is a
  **lexical proxy** between the tokens of the step and the semantic area of
  the agent (logs, metrics, postmortems, classification, report). It is not
  entailment.

### A2.4 · Planning latency
- **What**: duration of the planning span (mean, σ, p95).
- **Root**: span duration in distributed tracing.

### A2.5 · Plan variability across runs
- **What**: over repetitions of the same ticket, how much the plan varies.
- **How**: normalised entropy over the distribution of the lengths, number
  of distinct formulations of the first step.
- **Root**: trace variant analysis.

---

## A3 — Handoffs

### A3.1 · Topology conformance (role adherence)
- **What**: are all the observed handoffs admitted by the declared
  topology?
- **How**: the observed graph must be a **subgraph** of the one declared in
  `DECLARED_EDGES`. Observed edges that are not declared are listed as
  `unexpected_edges`.
- **Root**: conformance checking (model/observed subgraph relation); it is
  the metric that substantiates the **role adherence** property.
- **Reading**: it is the **gating** metric of the control flow.
  Conformance < 100% means that the system executed a control transfer not
  foreseen by the declared architecture — a fact that invalidates any later
  reasoning on the flow.

### A3.2 · Edge coverage
- **What**: how much of the declared topology was exercised.
- **How**: observed ∩ declared edges, divided by the declared ones. It lists
  the edges never traversed.
- **Root**: coverage testing applied to the graph.
- **Reading**: dual of A3.1. Conformance answers *"did it do only admitted
  things?"*; coverage answers *"how much of what it can do have we seen it
  do?"*.

### A3.3 · Density of the observed graph
- **What**: |E| / (|N| · (|N|−1)) on the observed directed graph.
- **Root**: density of a directed graph.
- **Reading**: star topologies (hub-and-spoke) have low density; increasing
  density indicates more widespread interaction between agents — hence more
  channels and more surface to certify.

### A3.4 · Bounces and returns
- **What**: consecutive A→B→A bounces and agents reactivated several times
  in the same run.
- **Root**: multi-agent orchestration anti-patterns (handoffs too frequent,
  unclear responsibilities).

### A3.5 · Fan-out per component
- **What**: towards how many distinct recipients each component routes.
- **Reading**: in a hub-and-spoke topology a high fan-out is expected only
  for the orchestrator. Unexpected fan-out on an agent signals a deviation
  from the design.

### A3.6 · Handoffs per run
- **What**: how many control transfers are needed to complete a run.

---

## A4 — Path metrics

### A4.1 · Step count
- **What**: number of events per run (min/mean/max/σ, p95).

### A4.2 · Completion rate + confidence interval
- **What**: probability that the system completes the task, with a **95%
  Wilson interval**.
- **Root**: statistical model checking; Wilson score interval (preferred to
  the normal interval with small N — it does not degenerate when the
  proportion is 0 or 1).
- **Reading**: it is the metric that directly links the control flow to the
  **statistical regime** of certification. With N=4 and 4 successes the
  point estimate is 100% but the interval is wide (≈51–100%): this is exactly
  the information needed not to over-claim on few runs.

### A4.3 · Tool error rate
- **What**: share of tool calls that fail.
- **Root**: standard KPI of agent evaluation.

### A4.4 · Trace variants
- **What**: how many distinct execution sequences the same ticket
  produces, with normalised entropy.
- **Root**: trace variant analysis of process mining.
- **Reading**: 1 variant over N runs = perfectly stable path. More variants
  = real forks in the control flow, to be characterised.

### A4.5 · Cyclomatic complexity
- **What**: M = E − N + 2 on the observed control-flow graph.
- **Root**: McCabe (1976).
- **Reading**: number of linearly independent paths. It gives a synthetic
  measure of how articulated the flow is, and hence of how many cases would
  need to be covered to exercise it entirely.

### A4.6 · Run duration
- **What**: overall duration (min/mean/max/σ, p95).
- **Root**: pipeline latency in orchestration playbooks.

---

## How to read them together

The metrics compose into three higher-level questions:

1. **Does the system do only what is admitted?** → A3.1 (conformance), A1.1
   (no activation of undeclared rules).
2. **How much of the system have we observed?** → A1.1 (rule coverage),
   A3.2 (edge coverage), A4.4 (variants exercised).
3. **How stable and predictable is it?** → A1.3 (routing determinism),
   A2.2/A2.5 (planning stability), A4.2 (completion with CI),
   A4.4 (entropy of the variants).

The first can be verified **structurally** (it is a property of the graph).
The other two require a **statistical regime**: they hold over a
distribution of runs, not over a single execution.

---

## References

- van der Aalst W. — *Process Mining: Data Science in Action*, Springer.
  (fitness, precision, generalization, simplicity; trace variants)
- Polyvyanyy A. et al. — *Entropia: A Family of Entropy-Based Conformance
  Checking Measures for Process Mining*. [arXiv:2008.09558](https://arxiv.org/pdf/2008.09558)
- McCabe T. J. (1976) — *A Complexity Measure*, IEEE TSE. (cyclomatic complexity)
- Brown L. D., Cai T. T., DasGupta A. (2001) — *Interval Estimation for a
  Binomial Proportion*, Statistical Science. (Wilson score interval)
- Legay A., Delahaye B., Bensalem S. (2010) — *Statistical Model Checking:
  An Overview*, RV'10.
- Confident AI — *LLM Agent Evaluation: Tool Calling, Task Completion,
  Reasoning, Trace-Based Evals*. [link](https://www.confident-ai.com/blog/llm-agent-evaluation-complete-guide)
  (step efficiency, tool call accuracy, completion rate)
