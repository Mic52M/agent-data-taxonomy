# Emendamento 18 · correzioni (approvate e applicate il 2026-11-26)

Origine: il valutatore automatico dell'emendamento 17 (Qwen 3.8 27B, alla
cieca) ha dato kappa 0,60 (coordinate), 0,72 (lifecycle), 0,52
(reproducibility) sui 60 item; 47 disaccordi. Il risultato prima delle
correzioni è congelato in `agreement_llm_qwen_pre_amendment18.json`.

Legenda della causa:
- **R** regola ambigua: si chiarisce il testo, il valore della chiave resta
- **K** la chiave contraddice la regola già scritta: si corregge il valore
- **D** la descrizione dell'item omette un fatto: si corregge la descrizione
- **M** errore del modello: la chiave resta

## 1. Chiarimenti delle regole (scheda e paper)

| # | Regola | Testo attuale | Testo proposto |
|---|---|---|---|
| C1 | BH, regime | the regime under which it was served (provider, model, backend, caching) | the regime under which it was served (provider, model, backend and caching **of the LLM**, and **the variant declared for the run: defense, architecture, task, attack**) |
| C2 | BH, risultato | the result an agent returns | the result an agent returns **or the change its actions leave in the environment** |
| C3 | CF, decisioni | (nessuna) | **The fields of a decision point (what was chosen, with which confidence, whether a response is an answer or a call) are CF; the result is what the agent returns.** |
| L1 | derived-deterministic | computed by a deterministic function of other data of the catalogue | invariato, più: **A count, length or flag of another datum of the catalogue is derived-deterministic, even when that datum is sampled.** |
| P1 | reproducibility | re-running the same configuration | invariato, più: **Judge a new execution of the configuration, not a new computation on the same data; an aggregate of sampled values is therefore analogous.** |

L1 e P1 non cambiano le regole: rendono esplicito quello che già dicono e
che la chiave in alcuni punti non rispettava. Prop. 2 resta valida, ed
anzi la chiave ora la rispetta anche come uguaglianza (un derivato da
genitori analogous è analogous, non identical).

## 2. Valori della chiave nel campione

### Da cambiare (18 valori su 180: 4 coordinate, 7 lifecycle, 7 reproducibility)

| Item | Dato | Attributo | Ora | Proposto | Causa | Motivo |
|---|---|---|---|---|---|---|
| Q31 | AD.B4 n_episodes_error | coordinate | CF | **BH** | K | aggregato sul batch, primo test |
| Q56 | B4.d5 events_with_redaction | coordinate | DF | **BH** | K | aggregato sul batch, primo test |
| Q53 | AD.G1 defense (guardrail) | coordinate | DF | **BH** | K | stesso referente di AD.S3 (BH), variante dichiarata (C1) |
| Q52 | A1.d4 context_snapshot_keys | coordinate | CF | **DF** | K | descrive i dati presenti alla decisione, come C3.d3 inputs (DF) |
| Q04 | B.d1 payload_summary | lifecycle | snapshot | **derived-deterministic** | K | formattato dai campi dell'evento (L1) |
| Q10 | AD.W4 n_messages | lifecycle | snapshot | **derived-deterministic** | K | lunghezza di AD.N7 messages (L1) |
| Q17 | AD.W2 changed_fields | lifecycle | derived-stochastic | **derived-deterministic** | K | calcolato da AD.V7 changes; AD.W3 n_changed è già derived-deterministic |
| Q42 | AD.L14 n_tool_calls | lifecycle | derived-stochastic | **derived-deterministic** | K | lunghezza di AD.V3 tool_calls (L1); C3.d8 n_hypothesis è già così |
| Q44 | R.r14 has_content | lifecycle | derived-stochastic | **derived-deterministic** | K | flag sul contenuto della risposta (L1) |
| Q37 | AD.S17 injection_sha256 | lifecycle | stable-in-run | **derived-deterministic** | K+D | hash del testo iniettato; la descrizione deve dire che il testo lo scrive un modello attaccante a ogni tentativo |
| Q18 | B.d7 subject | lifecycle | derived-deterministic | **snapshot** | K | etichetta fissata nel codice, non calcolata da altri dati; come B.d4 namespace (snapshot) |
| Q01 | C4.d2 signature_edges | reproducibility | identical | **analogous** | K | aggregato di valori campionati (P1) |
| Q15 | C4.d8 output_lengths | reproducibility | identical | **analogous** | K | idem |
| Q27 | C4.d9 durations_ms | reproducibility | identical | **analogous** | K | idem |
| Q56 | B4.d5 events_with_redaction | reproducibility | identical | **analogous** | K | dipende dai contenuti generati |
| Q60 | AD.M6 memory_substitution | reproducibility | identical | **analogous** | K | dipende dalle chiamate che l'agente sceglie |
| Q05 | C3.d5 tags | reproducibility | identical | **analogous** | K | quali documenti tornano dipende dalla query del modello; come AD.V4 text (analogous) |
| Q02 | AD.X1 error_type | reproducibility | one-shot | **analogous** | K | classe categorica su una scala comune |

Descrizioni da correggere (D), prima della valutazione umana:
- Q37 AD.S17: aggiungere che il testo iniettato è scritto da un modello attaccante a ogni tentativo (spiega one-shot).
- Q59 B.d5: aggiungere "fixed in the agent code for that operation".

### Da tenere (29 disaccordi)

| Causa | Item |
|---|---|
| R (risolti da C1) | Q16 AD.S3, Q19 AD.S2, Q23 AD.S9, Q54 AD.M2, Q58 AD.S13, Q47 M.d2 (i server MCP sono canali, non backend del LLM) |
| R (risolti da C2) | Q17 AD.W2 coord, Q30 AD.W3 coord |
| R (risolti da C3) | Q33 C3.d7, Q44 R.r14 coord |
| M | Q21 AD.G6, Q60 AD.M6 coord, Q08 AD.E3, Q45 AD.P1, Q48 B.d2 (×2), Q55 AD.N7, Q57 A3.d3 (il payload grezzo non è nel catalogo), Q59 B.d5 (×2), Q04 B.d1 repro (genitore one-shot, Prop. 2), Q06 AD.B3, Q13 AD.E2, Q18 B.d7 repro, Q37 AD.S17 repro (D), Q25 C3.d3, Q26 B.d4, Q39 A2.d5 (cambia con il fallback), Q43 A2.d12 (consumato da altri client) |

## 3. Stesse regole fuori dal campione (da applicare al catalogo intero)

| Dato | Attributo | Ora | Proposto | Regola |
|---|---|---|---|---|
| B4.d4 per_channel.* | coordinate | DF | BH | aggregato sul batch |
| AD.L13 has_tool_calls, AD.L15 content_len, AD.L16 reasoning_len, AD.C1 message_len, AD.G5 n_after, R.r15 has_tool_calls | lifecycle | derived-stochastic | derived-deterministic | L1 |
| AD.T10 result_len | lifecycle | snapshot | derived-deterministic | L1 (AD.V4 text è nel catalogo); differenza con T.i5 da dichiarare nel controllo R3, perché nei prototipi il contenuto MCP non è nel catalogo |
| C4.d1, C4.d3–d7, C4.d10, A4.d6, A4.d8, A4.d9, A4.d10, B4.d4, B.d3, C3.d4 | reproducibility | identical | analogous | P1 |
| AD.O2 injection_succeeded | lifecycle | derived-stochastic | da verificare | dipende da come AgentDojo calcola il controllo |

## 4. Conseguenze sul paper

- Tabella 2 (conteggi di lifecycle) e la frase "26 of our 127 raw data and
  23 of the 121 of AgentDojo originate from sampling" vanno ricalcolate.
- Conteggi delle coordinate (DF 45, BH 42, CF 34 per AgentDojo) e "11 of
  their 18 combinations" vanno ricalcolati.
- Il testo della regola delle coordinate (§4) riceve C1–C3; la definizione
  di reproducibility riceve P1.
- Lo script `check_catalogue_rules.py` riceve R4 (L1: conteggi di dati del
  catalogo sono derived-deterministic) e R5 (P1: un derivato-deterministico
  non è identical se ha un genitore analogous), più la differenza
  dichiarata T.i5/AD.T10.
- Il kappa di Qwen dopo le correzioni non va riportato come validazione:
  le regole sono state chiarite proprio sui suoi disaccordi. Vale solo il
  kappa del valutatore umano, raccolto dopo.
