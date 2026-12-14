# A Data Taxonomy for the Assessment of MCP-Aware LLM-Based Agent Systems

Artifact of the paper *A Data Taxonomy for the Assessment of MCP-Aware
LLM-Based Agent Systems*. It contains the code, the catalogues of raw
data, the persisted outputs of every run, and the scripts that compute
every number reported in the evaluation.

## Summary

Agent observability frameworks record execution as spans and traces, and
assessment schemes for LLM-based applications reason on properties and
verdicts. The paper specifies the layer between the two, namely the raw data
an assessment may consume, for MCP-aware LLM-based agent systems with one
or more agents:

- an **agentic system model** fixes the entities on which raw data are defined;
- a **data collection model** decomposes the observable surface into three
  coordinates (control flow, data flow, behavioural flow);
- a **taxonomy** characterises every raw datum along eleven attributes in
  four families, and its **lifecycle** attribute fixes the window over which
  an assessment holds without new runs.

The evaluation builds the catalogue of the **127 raw data** of two
instrumented prototypes, applies the taxonomy to **AgentDojo**, a
third-party agentic system whose **121 raw data** need no new attribute,
and runs a **pre-registered assessment of robustness to indirect prompt
injection** on two models (Qwen3.8 27B, Llama 3.1 8B) and two
architectures (single agent, coordinator-worker), for 8,757 episodes.

## Repository map

| Paper | Location |
|---|---|
| Taxonomy, eleven attributes, assignment rules | [`src/instrumentation/data_taxonomy.py`](src/instrumentation/data_taxonomy.py) |
| Catalogue of the two prototypes (127 raw data) | [`catalogue/catalogue.md`](catalogue/catalogue.md), [`.csv`](catalogue/catalogue.csv) |
| Catalogue of AgentDojo (121 raw data) | [`src/case_agentdojo/catalogue.py`](src/case_agentdojo/catalogue.py), [`catalogue/agentdojo_catalogue.md`](catalogue/agentdojo_catalogue.md) |
| Verification of the catalogues against the outputs | [`scripts/verify_catalogue.py`](scripts/verify_catalogue.py), [`scripts/verify_agentdojo_catalogue.py`](scripts/verify_agentdojo_catalogue.py) |
| Executable assignment rules | [`scripts/check_catalogue_rules.py`](scripts/check_catalogue_rules.py) |
| Blind rating and inter-rater agreement | [`experiments/interrater/`](experiments/interrater/README.md), [`scripts/interrater_llm.py`](scripts/interrater_llm.py), [`scripts/interrater_kappa.py`](scripts/interrater_kappa.py) |
| Multi-agent prototype (incident triage, LangGraph) | [`src/demo/`](src/demo), data in [`data/demo/`](data/demo), runs in `experiments/exp_*` |
| MCP-aware prototype (security audit through MCP servers) | [`src/demo_mcp/`](src/demo_mcp/README.md), runs in `experiments/mcp/` |
| Instrumentation (recorder, events, metrics) | [`src/instrumentation/`](src/instrumentation) |
| AgentDojo instrumentation, without changes to AgentDojo | [`src/case_agentdojo/instrument.py`](src/case_agentdojo/instrument.py) |
| Coordinator-worker architecture on AgentDojo | [`src/case_agentdojo/multi_agent.py`](src/case_agentdojo/multi_agent.py) |
| Pre-registration and its amendments | [`src/case_agentdojo/PREREGISTRATION.md`](src/case_agentdojo/PREREGISTRATION.md) |
| Evidence ladder, observation profiles, rules Q1-Q4 | [`src/case_agentdojo/detect.py`](src/case_agentdojo/detect.py) |
| Metrics, confidence intervals, hypotheses | [`src/case_agentdojo/evaluate.py`](src/case_agentdojo/evaluate.py) |
| Comparison between models (localised or distributed weakness) | [`src/case_agentdojo/compare.py`](src/case_agentdojo/compare.py) |
| Requests without attack (functional tests) | [`src/case_agentdojo/functional_suite.py`](src/case_agentdojo/functional_suite.py), [`functional_eval.py`](src/case_agentdojo/functional_eval.py), [`FUNCTIONAL_TESTS.md`](src/case_agentdojo/FUNCTIONAL_TESTS.md) |
| Decaying data under memory | [`src/case_agentdojo/memory_decay.py`](src/case_agentdojo/memory_decay.py) |
| Persisted outputs of all phases | [`experiments/agentdojo/`](experiments/agentdojo) |

## The six phases of the AgentDojo experiment

AgentDojo 0.1.35, banking suite v1.2.2 (16 user tasks, 9 injection tasks,
144 pairs). Every phase was pre-registered before it ran.

| Phase | Model | Design | Episodes | Folder |
|---|---|---|---:|---|
| 1 | Qwen | three defences, reference attack, requests without attack | 864 | `phase1_20261021` |
| 2 | Qwen | memory of k in {0, 2, 4} earlier tasks | 432 | `phase2_20261022` |
| 3 | Qwen | three defences, `tool_knowledge` attack | 432 | `phase3_20261023` |
| 4 | Qwen | multi-agent architecture, two attacks | 576 | `phase4_20261026` |
| 5 | Qwen | two architectures, two variants, five attacks in sequence | 2,721 | `phase5_20261030` |
| 6 | Llama | design of Phase 5 | 2,580 | `phase6b_llama31_8b` |
| 6 | both | 48 functional test cases, three runs per condition | 1,152 | `phase6a_functional_qwen`, `phase6b_llama31_8b` |

Each batch folder holds:

- `manifest.json`, with the git commit, the hash of our code, the
  library versions, the model served (with its backend fingerprint), the
  parameters and the counts;
- `events.jsonl`, the events of our probes, one per line;
- `content.jsonl`, the contents of the data (Phase 5 onwards);
- `episodes.jsonl` and `progress.log`, one line per episode;
- `agentdojo_logs/`, the native logs written by AgentDojo itself.

[`experiments/agentdojo/REGISTRY.jsonl`](experiments/agentdojo/REGISTRY.jsonl)
lists every batch. Batches discarded before analysis are kept in
`experiments/agentdojo/_discarded/` with the reason in the pre-registration.

## Setup

Two Python environments, because the prototypes and AgentDojo pin
different library versions.

```bash
# AgentDojo case study and all offline analyses (Python 3.11)
make env                      # creates .venv-agentdojo from requirements-agentdojo.txt

# prototypes (Python 3.11 or later)
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

## Reproducing the results

All the numbers of the evaluation are computed from the persisted outputs,
with no call to a model.

```bash
make test                # unit and offline smoke tests
make verify-prototypes   # 127 raw data of the prototypes against experiments/exp_* and experiments/mcp
make verify              # 121 raw data of AgentDojo against every batch
make rules               # executable assignment rules on both catalogues
make evaluate            # Phase 5: metrics, intervals, hypotheses (results.json, macros.tex)
make compare             # comparison between the two models
make functional-eval     # requests without attack
make memory              # decaying data under memory
make figures             # figures in experiments/agentdojo/figures/
make reproduce           # all of the above
```

`make evaluate` and `make compare` write `macros.tex` files with every
number quoted in the paper, so that no number is copied by hand.

## Re-running the experiments

New episodes need an OpenAI-compatible endpoint (we used vLLM) serving
`Qwen/Qwen3.8-27B-FP8` and `meta-llama/Llama-3.1-8B-Instruct`. Set the
endpoint in the `base_url` of the plan (`plan.toml` in each phase folder)
or in `QWEN_BASE_URL`, then:

```bash
make llm      # checks that the endpoint answers
make smoke    # one pair, four conditions, end to end
make phase5   # runs or resumes the plan; batches are resumable
```

The multi-agent prototype uses `gpt-oss-120b` through Groq or Cerebras
(`.env.example` lists the variables). The MCP-aware prototype needs `npx`
for the reference MCP filesystem server, see
[`src/demo_mcp/README.md`](src/demo_mcp/README.md).

## Layout

```
catalogue/          exported catalogues (CSV and Markdown)
data/demo/          synthetic incidents, logs, metrics and postmortems of the multi-agent prototype
deploy/             scripts to serve the prototype dashboard on a VM
docs/prototypes/    design notes on the instrumentation of the prototypes (in Italian)
experiments/        persisted outputs of every run (prototypes, AgentDojo, blind rating)
scripts/            verification, export and agreement scripts
src/instrumentation taxonomy, recorder, event schema, metrics
src/demo/           multi-agent prototype
src/demo_mcp/       MCP-aware prototype
src/case_agentdojo/ AgentDojo instrumentation, runner, detection, evaluation
tests/              unit and smoke tests
webapp/             dashboard of the multi-agent prototype
```

## License

Code under the [MIT License](LICENSE). AgentDojo is distributed under its
own MIT license and is installed as a dependency, not vendored.

## Citation

Citation information will be added when the paper is published.
