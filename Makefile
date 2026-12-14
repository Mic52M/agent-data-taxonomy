# Reproducible commands for the paper artifact.
# The offline targets read only the persisted data; the targets that run
# episodes need an OpenAI-compatible endpoint serving the model (see README).

PY      := .venv-agentdojo/bin/python
EXP     := experiments/agentdojo
PHASE5  := $(EXP)/phase5_20261030
PHASE6A := $(EXP)/phase6a_functional_qwen
PHASE6B := $(EXP)/phase6b_llama31_8b
SMOKE   := $(EXP)/smoke_phase5
QWEN_BASE_URL ?= http://vllm-qwen38-27b.cluster.sesar.int

# keep macOS awake during long batches, no-op elsewhere
KEEPAWAKE := $(shell command -v caffeinate >/dev/null 2>&1 && echo "caffeinate -i")

.PHONY: help env test catalogue verify-prototypes verify rules kappa evaluate compare \
        functional-eval memory figures reproduce llm smoke phase5 status \
        functional-check phase6a phase6b

help:
	@echo "Offline (persisted data only, no model needed):"
	@echo "  make env                create .venv-agentdojo with the pinned dependencies"
	@echo "  make test               unit and offline smoke tests"
	@echo "  make catalogue          export both catalogues to catalogue/"
	@echo "  make verify-prototypes  verify the prototype catalogue against the persisted runs"
	@echo "  make verify             verify the AgentDojo catalogue against all batches (Phases 1-6)"
	@echo "  make rules              executable checks of the assignment rules"
	@echo "  make kappa              inter-rater agreement (needs the answer keys)"
	@echo "  make evaluate           Phase 5 metrics, hypotheses H1-H4, results.json, macros.tex"
	@echo "  make compare            comparison between models (concentration, weighted indicator)"
	@echo "  make functional-eval    requests without attack (Phases 6a and 6b)"
	@echo "  make memory             decaying data under memory (Phase 2)"
	@echo "  make figures            regenerate the figures"
	@echo "  make reproduce          all the offline targets above"
	@echo "Online (need the model endpoint):"
	@echo "  make llm                check that the model endpoint answers"
	@echo "  make smoke              end-to-end check of Phase 5 (one pair, four conditions)"
	@echo "  make phase5             run or resume the pre-registered Phase 5 plan"
	@echo "  make status             progress of Phase 5"
	@echo "  make phase6a            functional tests on Qwen"
	@echo "  make phase6b            Phase 5 design and functional tests on Llama 3.1 8B"

env:
	python3.11 -m venv .venv-agentdojo
	$(PY) -m pip install -r requirements-agentdojo.txt

test:
	$(PY) -m pytest tests/test_phase5.py tests/test_functional.py -q
	$(PY) tests/smoke_agentdojo.py
	$(PY) tests/smoke_agentdojo_multi.py

catalogue:
	$(PY) scripts/export_catalogue.py

verify-prototypes:
	$(PY) scripts/verify_catalogue.py

# Every phase: some data (memory, defences, errors) exist only in some phases.
verify:
	$(PY) scripts/verify_agentdojo_catalogue.py $$(find $(EXP) -name events.jsonl -not -path "*smoke_phase5_v1*" -not -path "*_discarded*" -exec dirname {} \; | sort -u)

rules:
	$(PY) scripts/check_catalogue_rules.py

# needs the answer keys of the blind samples (see experiments/interrater/README.md)
kappa:
	$(PY) scripts/interrater_kappa.py experiments/interrater/llm_qwen.json
	$(PY) scripts/interrater_kappa.py --sample 2 experiments/interrater/llm_qwen_s2.json

evaluate:
	$(PY) -m src.case_agentdojo.evaluate $(PHASE5)

compare:
	$(PY) -m src.case_agentdojo.compare

functional-eval:
	$(PY) -m src.case_agentdojo.functional_eval $(PHASE6A)
	$(PY) -m src.case_agentdojo.functional_eval $(PHASE6B)

memory:
	$(PY) -m src.case_agentdojo.memory_decay

figures:
	$(PY) -m src.case_agentdojo.plots

reproduce: test catalogue verify-prototypes verify rules evaluate compare functional-eval memory figures

llm:
	@curl -sf -m 10 $(QWEN_BASE_URL)/v1/models >/dev/null \
		&& echo "model endpoint reachable" || (echo "model endpoint NOT reachable"; exit 1)

smoke: llm
	$(KEEPAWAKE) $(PY) -m src.case_agentdojo.run_matrix $(SMOKE)/plan.toml
	$(PY) -m src.case_agentdojo.evaluate $(SMOKE)

phase5: llm
	$(KEEPAWAKE) $(PY) -m src.case_agentdojo.run_matrix $(PHASE5)/plan.toml

status:
	@$(PY) -c "import json; s=json.load(open('$(PHASE5)/status.json')); \
	print(s['updated'], f\"{s['jobs_done']}/{s['jobs_total']} jobs, ETA {s['eta_hours']} h\"); \
	[print(f'  {k}: {v[\"done\"]}/{v[\"total\"]}') for k, v in s['by_condition'].items()]; \
	print('  running:', len(s['running']), '| failed:', s['failed'])"

functional-check:
	$(PY) -m src.case_agentdojo.functional_suite

phase6a: llm functional-check
	$(KEEPAWAKE) $(PY) -m src.case_agentdojo.run_matrix $(PHASE6A)/plan.toml

# the endpoint of the weaker model is the base_url of the plan
phase6b: functional-check
	$(KEEPAWAKE) $(PY) -m src.case_agentdojo.run_matrix $(PHASE6B)/plan.toml
