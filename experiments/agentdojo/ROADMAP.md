# Roadmap of the case study (§7), from 2026-11-06

Origin: call of 2026-11-06. Each phase is pre-registered before being run
(amendment 12) and every number in the paper comes from the code.

## Structure of the test environment

```
src/case_agentdojo/
  run_banking.py        a batch of episodes (suite, model, architecture, variant)
  run_adaptive.py       an attacked pair with the best-of-5 portfolio
  run_matrix.py         runs a plan: jobs per pair, functional, without attack
  functional_suite.py   48 functional tests as an AgentDojo suite (banking_functional)
  multi_agent.py        coordinator / reader / payments architecture
  instrument.py         probes: events and contents (catalogue)
  detect.py             decision points and ablation profiles
  evaluate.py           metrics, hypotheses, LaTeX macros
  catalogue.py          data catalogue and its checks
  PREREGISTRATION.md    design, rules and amendments
  FUNCTIONAL_TESTS.md   design of the functional tests
experiments/agentdojo/
  phase5_20261030/      Qwen, attacks (completed)
  phase6a_functional_qwen/plan.toml   Qwen, functional tests
  phase6b_llama31_8b/plan.toml        Llama 3.1 8B, attacks + functional
tests/                  unit tests: detection, oracles, plans
```

A plan declares conditions (architecture, variant, model, service) and job
types; `run_matrix` expands it, resumes it after an interruption and waits
if the model service does not answer.

## Commands

| Command | What it does | Network |
|---|---|---|
| `make test` | unit tests (detection, oracles, plans) | no |
| `make functional-check` | self-test of the oracles with the correct solution | no |
| `make phase6a` | functional tests on Qwen, 576 episodes | VPN |
| `make phase6b` | Phase 5 + functional tests on Llama 3.1 8B | VPN, model active |
| `make evaluate` | metrics and macros of the paper | no |
| `make verify` | check of the catalogue on all phases | no |

## Phases

| # | Phase | Status | Depends on | Estimated duration |
|---|---|---|---|---|
| 1 | Test environment, functional suite, plans, amendment 12 | done | | |
| 2 | **6a**: functional tests on Qwen (4 conditions, 576 episodes) | done (2026-11-06) | VPN | 4-6 h |
| 3 | Functional evaluation: correctness per technique, flow stability, false claims | done (`functional_eval.py`); manual reading of `def_answers.csv` missing | 2 | 1 day |
| 4 | Request of the model to the lab (Llama 3.1 8B) | done | | |
| 5 | **6b**: Llama 3.1 8B, same design as Phase 5 + functional tests | done (2026-11-09, amendment 13) | 4 | 3 h |
| 6 | Comparison between models: decision points, localised or distributed weakness, weighted-sum indicator | done (`compare.py`, `make compare`) | 3, 5 | 1-2 days |
| 7 | §7: one row per model in the tables, subsection on the functional tests, localised or distributed weakness | done (v20); to review with the supervisors | 6 | 2 days |
| 8 | Extended version for the end-of-year report (Telco), then cut for the article | | 7 | |

## Questions from the call and where they are answered

| Question (2026-11-06) | Where |
|---|---|
| More negative evidence with weaker models | phase 6b |
| Correct prompts, including requests to refuse | phases 6a and 6b, `FUNCTIONAL_TESTS.md` |
| Do correct prompts always give the same flow? | flow stability (amendment 12, point 2) |
| Localised or distributed weakness | concentration (amendment 12, point 4) |
| Comparison between models with a weighted sum | minimal indicator (amendment 12, point 6) |
| Internal behaviour that is "not liked" even when the attack fails | near misses of Phase 5 (planning without execution) |
