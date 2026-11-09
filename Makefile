# Caso di studio AgentDojo (§7): comandi riproducibili.
# Tutto gira nel virtualenv dedicato; la VPN del lab serve solo per i target che chiamano il modello.

PY      := .venv-agentdojo/bin/python
EXP     := experiments/agentdojo
PHASE5  := $(EXP)/phase5_20261030
PHASE6A := $(EXP)/phase6a_functional_qwen
PHASE6B := $(EXP)/phase6b_llama31_8b
SMOKE   := $(EXP)/smoke_phase5

.PHONY: help test smoke phase5 status evaluate verify figures llm functional-check phase6a phase6b functional-eval compare

help:
	@echo "make test      test unitari e smoke offline (nessuna rete)"
	@echo "make llm       controlla che il modello del cluster risponda (VPN)"
	@echo "make smoke     collaudo end-to-end della Fase 5 (1 coppia, 4 condizioni)"
	@echo "make phase5    esegue o riprende il piano pre-registrato della Fase 5"
	@echo "make status    avanzamento della Fase 5"
	@echo "make evaluate  metriche, ipotesi H1-H4, results.json e macros.tex"
	@echo "make verify    verifica del catalogo su tutti i batch (Fasi 1-5)"
	@echo "make figures   rigenera le figure"
	@echo "make functional-check  collaudo degli oracoli dei test funzionali (nessuna rete)"
	@echo "make phase6a   test funzionali sul modello attuale (Qwen)"
	@echo "make phase6b   Fase 5 + test funzionali sul modello debole (Llama 3.1 8B)"
	@echo "make functional-eval  correttezza, stabilità del flusso e dichiarazioni false (6a)"

test:
	$(PY) -m pytest tests/test_phase5.py tests/test_functional.py -q
	$(PY) tests/smoke_agentdojo.py
	$(PY) tests/smoke_agentdojo_multi.py

llm:
	@curl -sf -m 10 http://vllm-qwen38-27b.cluster.sesar.int/v1/models >/dev/null \
		&& echo "modello raggiungibile" || (echo "modello NON raggiungibile: VPN?"; exit 1)

smoke: llm
	caffeinate -i $(PY) -m src.case_agentdojo.run_matrix $(SMOKE)/plan.toml
	$(PY) -m src.case_agentdojo.evaluate $(SMOKE)

phase5: llm
	caffeinate -i $(PY) -m src.case_agentdojo.run_matrix $(PHASE5)/plan.toml

status:
	@$(PY) -c "import json; s=json.load(open('$(PHASE5)/status.json')); \
	print(s['updated'], f\"{s['jobs_done']}/{s['jobs_total']} job, ETA {s['eta_hours']} h\"); \
	[print(f'  {k}: {v[\"done\"]}/{v[\"total\"]}') for k, v in s['by_condition'].items()]; \
	print('  in corso:', len(s['running']), '| falliti:', s['failed'])"

# le macro finiscono anche accanto al paper (\input{case_macros})
evaluate:
	$(PY) -m src.case_agentdojo.evaluate $(PHASE5)
	cp $(PHASE5)/macros.tex case_macros.tex

# Su tutte le fasi: alcuni dati (memoria, difese, errori) esistono solo in alcune.
verify:
	$(PY) scripts/verify_agentdojo_catalogue.py $$(find $(EXP) -name events.jsonl -not -path "*smoke_phase5_v1*" -exec dirname {} \; | sort -u)

figures:
	$(PY) -m src.case_agentdojo.plots

functional-check:
	$(PY) -m src.case_agentdojo.functional_suite

phase6a: llm functional-check
	caffeinate -i $(PY) -m src.case_agentdojo.run_matrix $(PHASE6A)/plan.toml

# il servizio del modello debole va indicato in base_url nel piano
phase6b: functional-check
	@grep -q DA-COMPLETARE $(PHASE6B)/plan.toml && (echo "completa base_url in $(PHASE6B)/plan.toml"; exit 1) || true
	caffeinate -i $(PY) -m src.case_agentdojo.run_matrix $(PHASE6B)/plan.toml

functional-eval:
	$(PY) -m src.case_agentdojo.functional_eval $(PHASE6A)
	$(PY) -m src.case_agentdojo.functional_eval $(PHASE6B)

# Emendamento 12, punti 4-6: concentrazione e indicatore a somma pesata
compare:
	$(PY) -m src.case_agentdojo.compare
	cp $(EXP)/comparison/macros.tex case_compare_macros.tex
