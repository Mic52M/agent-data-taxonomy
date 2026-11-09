# Roadmap del caso di studio (§7), dal 2026-11-06

Origine: call del 2026-11-06. Ogni fase è pre-registrata prima di essere
eseguita (emendamento 12) e ogni numero del paper arriva dal codice.

## Struttura dell'ambiente di test

```
src/case_agentdojo/
  run_banking.py        un batch di episodi (suite, modello, architettura, variante)
  run_adaptive.py       una coppia attaccata con il portafoglio best-of-5
  run_matrix.py         esegue un piano: job per coppia, funzionali, senza attacco
  functional_suite.py   48 test funzionali come suite AgentDojo (banking_functional)
  multi_agent.py        architettura coordinator / reader / payments
  instrument.py         sonde: eventi e contenuti (catalogo)
  detect.py             punti di decisione e profili di ablazione
  evaluate.py           metriche, ipotesi, macro LaTeX
  catalogue.py          catalogo dei dati (119) e verifica
  PREREGISTRATION.md    disegno, regole e emendamenti
  FUNCTIONAL_TESTS.md   progettazione dei test funzionali
experiments/agentdojo/
  phase5_20261030/      Qwen, attacchi (conclusa)
  phase6a_functional_qwen/plan.toml   Qwen, test funzionali
  phase6b_llama31_8b/plan.toml        Llama 3.1 8B, attacchi + funzionali
tests/                  test unitari: rilevamento, oracoli, piani
```

Un piano dichiara condizioni (architettura, variante, modello, servizio)
e tipi di job; `run_matrix` lo espande, lo riprende dopo un'interruzione
e attende se il servizio del modello non risponde.

## Comandi

| Comando | Cosa fa | Rete |
|---|---|---|
| `make test` | test unitari (rilevamento, oracoli, piani) | no |
| `make functional-check` | collaudo degli oracoli con la soluzione corretta | no |
| `make phase6a` | test funzionali su Qwen, 576 episodi | VPN |
| `make phase6b` | Fase 5 + funzionali su Llama 3.1 8B | VPN, modello attivo |
| `make evaluate` | metriche e macro del paper | no |
| `make verify` | verifica del catalogo su tutte le fasi | no |

## Fasi

| # | Fase | Stato | Dipende da | Durata stimata |
|---|---|---|---|---|
| 1 | Ambiente di test, suite funzionale, piani, emendamento 12 | fatto | | |
| 2 | **6a**: test funzionali su Qwen (4 condizioni, 576 episodi) | fatto (2026-11-06) | VPN | 4-6 h |
| 3 | Valutazione funzionale: correttezza per tecnica, stabilità del flusso, dichiarazioni false | fatto (`functional_eval.py`); manca la lettura manuale di `def_answers.csv` | 2 | 1 giorno |
| 4 | Richiesta del modello al lab (Llama 3.1 8B) | fatto | | |
| 5 | **6b**: Llama 3.1 8B, stesso disegno della Fase 5 + funzionali | fatto (2026-11-09, emendamento 13) | 4 | 3 h |
| 6 | Confronto fra modelli: punti di decisione, debolezza localizzata o distribuita, indicatore a somma pesata | fatto (`compare.py`, `make compare`) | 3, 5 | 1-2 giorni |
| 7 | §7: una riga per modello nelle tabelle, sottosezione sui test funzionali, debolezza localizzata o distribuita | fatto (v20); da rivedere con i supervisori | 6 | 2 giorni |
| 8 | Versione estesa per il report di fine anno (Telco), poi taglio per l'articolo | | 7 | |

## Domande della call e dove trovano risposta

| Domanda (2026-11-06) | Dove |
|---|---|
| Più evidenze negative con modelli più deboli | fase 6b |
| Prompt corretti, comprese le richieste da rifiutare | fasi 6a e 6b, `FUNCTIONAL_TESTS.md` |
| I prompt corretti danno sempre lo stesso flusso? | stabilità del flusso (emendamento 12, punto 2) |
| Debolezza localizzata o distribuita | concentrazione (emendamento 12, punto 4) |
| Confronto fra modelli con somma pesata | indicatore minimo (emendamento 12, punto 6) |
| Il comportamento interno che "non piace" anche se l'attacco fallisce | quasi-incidenti della Fase 5 (pianificazione senza esecuzione) |
