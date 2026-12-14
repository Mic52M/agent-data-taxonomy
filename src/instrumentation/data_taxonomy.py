"""Tassonomia dei dati grezzi elementari raccolti dal framework.

Fonte unica di verità per la matrice tassonomica del primo paper
(spina dorsale in PAPER_TAXONOMY.md § 6). Ogni entry è un DATO GREZZO
(campo elementare del payload di un evento), NON una metrica aggregata.

Gli undici attributi seguono lo schema di PAPER_TAXONOMY.md § 5:
  name · type · hook · moment · cardinality · lifecycle · reproducibility
  · cadence · persistence · pii · unit

Domini chiusi degli attributi (documentati per ispezione dashboard):
"""

from __future__ import annotations

from typing import Any

# =========================================================================
# Domini chiusi degli attributi (esposti alla dashboard per filtri).
# =========================================================================
DOMAINS: dict[str, list[str]] = {
    "macro": ["common", "control_flow", "data_flow", "behavioral", "guardrail",
              "mcp_discovery", "mcp_invocation", "reasoning_trace"],
    "coordinate": ["control_flow", "data_flow", "behavioral"],
    "type": [
        "string", "int", "float", "timestamp_ms", "boolean",
        "list", "dict", "categorical", "text_free", "sha256",
    ],
    "hook": [
        "recorder-builtin", "orchestrator", "agent", "tool_adapter",
        "event_store", "aggregator", "source_code",
        "mcp_registry", "llm_client", "runner",
    ],
    "moment": ["pre-event", "during-event", "post-event", "end-of-run", "end-of-batch"],
    "cardinality": ["1", "N=phases", "N=events", "N=decisions", "N=handoffs",
                    "N=iterations", "N=tools_discovered", "N=tool_calls",
                    "variable-bounded", "N per batch"],
    # Lifecycle (paper §6), regola valutata in ordine:
    #   derived-deterministic  ricalcolabile esattamente da altri dati del catalogo
    #   derived-stochastic     prodotto campionando l'LLM (o suo sottoprodotto):
    #                          non ricalcolabile, solo ricampionabile
    #   stable-in-run          descrive la run o la sua configurazione, costante
    #   volatile               grandezza che cambia mentre la si osserva
    #   decaying               proprietà persistente la cui validità degrada
    #   snapshot               altrimenti: evento o stato all'istante di cattura
    # "one-shot" esiste solo come valore di reproducibility.
    "lifecycle": ["snapshot", "stable-in-run", "derived-deterministic",
                  "derived-stochastic", "volatile", "decaying"],
    # reproducibility: cosa produce la ri-esecuzione della stessa
    # configurazione (paper §5.4), regola applicata in ordine:
    #   re-collectable-identical  lo stesso valore (configurazione, valori
    #                             dichiarati, campi strutturali costanti)
    #   one-shot                  un valore senza controparte confrontabile:
    #                             identificatori generati, contenuto libero
    #                             (testo, piani, payload, stato), oppure
    #                             valore che dipende da stato esterno a M
    #   re-collectable-analogous  altrimenti: valore diverso ma confrontabile
    #                             su una scala comune (numeri, tempi,
    #                             booleani, domini chiusi), quindi se ne
    #                             stima la distribuzione fra run
    "reproducibility": ["re-collectable-identical", "re-collectable-analogous", "one-shot"],
    "cadence": ["event-triggered", "on-demand", "polling-able", "sliding-window"],
    "persistence": [
        "jsonl.event.field", "jsonl.event.metadata", "jsonl.event.payload_redacted",
        "experiment.json", "aggregate/metrics.json", "run/final.json",
        "in-memory-only",
    ],
    "pii": ["none", "email", "phone", "reporter", "ip", "userid", "may-contain-V", "audit-only", "schema"],
}


# La coordinata segue la regola del paper (§4.6), applicata al referente
# del dato e non alla famiglia di metriche che alimenta:
#   1. behavioral    se descrive il risultato restituito dall'agente, il
#                    regime con cui è servito (provider, modello, backend,
#                    cache), il batch a cui appartiene la run, o aggrega
#                    risultati fra run;
#   2. data_flow     altrimenti, se descrive un payload o un canale
#                    (contenuto, dimensione, sensibilità, perimetro);
#   3. control_flow  altrimenti: identità, ordine, tempi, esito di un
#                    evento, decisione presa e sua ragione.
# Default dalla macro CF/DF/BH; le righe in cui il referente differisce
# dalla macro, e le famiglie non CF/DF/BH, la dichiarano esplicitamente.
_COORDINATE_FROM_MACRO: dict[str, str] = {
    "control_flow": "control_flow",
    "data_flow": "data_flow",
    "behavioral": "behavioral",
}


def _row(**kw: Any) -> dict[str, Any]:
    """Costruttore con defaults sensati (evita ripetizione delle chiavi).

    Attributi:
      - id, macro, evidence: coordinate della tassonomia
      - coordinate: una sola fra control_flow / data_flow / behavioral
                    (disciplina one-datum-one-coordinate, paper §4.6)
      - name: nome tecnico del campo nel JSONL
      - human_label: nome discorsivo human-readable in italiano
                     (visibile in dashboard come titolo della card)
      - 11 attributi tassonomici: type, hook, moment, cardinality,
        lifecycle, reproducibility, cadence, persistence, pii, unit, notes
      - usage: paragrafetto italiano che spiega COME questo dato viene
               sfruttato per costruire l'evidenza (visibile in dashboard
               come sezione dedicata). Rende esplicito il legame
               dato→evidenza — evita il "container fallacy" (DEMM 2026:
               la presenza del dato non basta, serve dichiarare il suo
               ruolo nel ragionamento di certificazione).
    """
    coordinate = kw.get("coordinate") or _COORDINATE_FROM_MACRO.get(kw["macro"])
    if coordinate not in DOMAINS["coordinate"]:
        raise ValueError(f"{kw['id']}: coordinate mancante o non valida ({coordinate!r})")
    if kw["lifecycle"] not in DOMAINS["lifecycle"]:
        raise ValueError(f"{kw['id']}: lifecycle non valido ({kw['lifecycle']!r})")
    return {
        "id": kw["id"],
        "macro": kw["macro"],
        "coordinate": coordinate,
        "evidence": kw["evidence"],
        "name": kw["name"],
        "human_label": kw.get("human_label", kw["name"]),
        "type": kw["type"],
        "hook": kw["hook"],
        "moment": kw["moment"],
        "cardinality": kw["cardinality"],
        "lifecycle": kw["lifecycle"],
        "reproducibility": kw["reproducibility"],
        "cadence": kw["cadence"],
        "persistence": kw["persistence"],
        "pii": kw.get("pii", "none"),
        "unit": kw.get("unit"),
        "notes": kw.get("notes"),
        "usage": kw.get("usage"),
        # True per i campi con un punto di emissione nel codice ma su un
        # percorso mai esercitato nei batch (verificato da
        # scripts/verify_catalogue.py).
        "reserved": kw.get("reserved", False),
    }


# =========================================================================
# Campi comuni recorder-builtin (presenti in OGNI evento).
# =========================================================================
COMMON: list[dict[str, Any]] = [
    _row(id="E0.1", macro="common", coordinate="control_flow", evidence="recorder-builtin",
         name="event_id", human_label="Identificatore univoco dell'evento",
         type="string", hook="recorder-builtin",
         moment="during-event", cardinality="N=events",
         lifecycle="snapshot", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.field",
         notes="UUID a 16 caratteri assegnato ad ogni evento.",
         usage="Chiave primaria per riferirsi puntualmente a un evento nella "
               "trace. Consente join fra eventi (parent/child, richiesta/"
               "risposta di un tool) e permette all'aggregator di deduplicare "
               "eventi ricevuti da percorsi diversi. Non alimenta metriche "
               "direttamente ma è precondizione di ogni analisi provenance."),
    _row(id="E0.2", macro="common", coordinate="control_flow", evidence="recorder-builtin",
         name="run_id", human_label="Identificatore della run",
         type="string", hook="recorder-builtin",
         moment="during-event", cardinality="N=events",
         lifecycle="stable-in-run", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.field",
         usage="Chiave di raggruppamento fondamentale: tutte le metriche "
               "per-run (A4.1 step count, A4.6 durata, C2 coverage state↔output) "
               "sono calcolate raggruppando gli eventi per run_id. È anche il "
               "join key con l'indice experiment.json."),
    _row(id="E0.3", macro="common", coordinate="behavioral", evidence="recorder-builtin",
         name="experiment_id", human_label="Identificatore dell'esperimento",
         type="string", hook="recorder-builtin",
         moment="during-event", cardinality="N=events",
         lifecycle="stable-in-run", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.field",
         usage="Chiave di raggruppamento per le metriche cross-run (tutta la "
               "macro C4, IC Wilson su completion A4.2, coherent/acceptable "
               "rate C2/C3). Consente il regime statistico su N ripetizioni."),
    _row(id="E0.4", macro="common", coordinate="control_flow", evidence="recorder-builtin",
         name="event_type", human_label="Tipo semantico dell'evento",
         type="categorical", hook="recorder-builtin",
         moment="during-event", cardinality="N=events",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.field",
         notes="Dominio: enum EventKind (orchestrator_decision, handoff, tool_call, …).",
         usage="Discriminante primario per l'aggregator: seleziona gli eventi "
               "orchestrator_decision per A1, planning_span per A2, handoff "
               "per A3, tool_call/tool_result per A4.3, decision_point per C3. "
               "Senza questa tipizzazione il framework non saprebbe cosa "
               "conta cosa."),
    _row(id="E0.5", macro="common", coordinate="data_flow", evidence="recorder-builtin",
         name="channel_id", human_label="Canale AgentLeak",
         type="categorical", hook="recorder-builtin",
         moment="during-event", cardinality="N=events",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.field",
         notes="Canale AgentLeak (C1..C7) o null se evento senza canale.",
         usage="Chiave di ripartizione per tutta la macro Data Flow. B1 conta "
               "eventi/byte per canale; B2 CLR raggruppa violazioni per canale "
               "vs ALLOWED_SET_A[channel]; il PIIRedactor applica REDACTION_"
               "POLICY[channel] prima della persistenza. Il channel_id è il "
               "primo cittadino della governance data-flow."),
    _row(id="E0.6", macro="common", coordinate="control_flow", evidence="recorder-builtin",
         name="macro_categories", human_label="Macro-categorie di ricerca",
         type="list", hook="recorder-builtin",
         moment="during-event", cardinality="N=events",
         lifecycle="derived-deterministic", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.field",
         notes="Derivato da KIND_TO_MACROS; ogni evento contribuisce a 1..3 macro.",
         usage="Consente all'aggregator di reindirizzare uno stesso evento "
               "a più macro (es. un handoff contribuisce sia a Control Flow "
               "sia a Data Flow). Cattura formalmente il fatto che le tre "
               "macro non sono partizioni disgiunte degli eventi."),
    _row(id="E0.7", macro="common", coordinate="control_flow", evidence="recorder-builtin",
         name="timestamp_start", human_label="Istante di inizio dell'evento",
         type="timestamp_ms", hook="recorder-builtin",
         moment="during-event", cardinality="N=events",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field", unit="ms",
         usage="Base per l'ordinamento cronologico degli eventi nella run "
               "(fondamentale per C1 timeline, C3 sequenza decisioni pairwise, "
               "A3 sequenza handoff). Insieme a timestamp_end alimenta A4.6 "
               "durata e C4.9 CV della durata."),
    _row(id="E0.8", macro="common", coordinate="control_flow", evidence="recorder-builtin",
         name="timestamp_end", human_label="Istante di fine dell'evento",
         type="timestamp_ms", hook="recorder-builtin",
         moment="post-event", cardinality="N=events",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field", unit="ms",
         usage="Con timestamp_start delimita lo span dell'evento. Serve al "
               "calcolo della durata effettiva (A2.4 planning latency, A4.6 "
               "durata run) e all'analisi di overlap/concorrenza fra eventi."),
    _row(id="E0.9", macro="common", coordinate="control_flow", evidence="recorder-builtin",
         name="duration_ms", human_label="Durata dell'evento",
         type="int", hook="recorder-builtin",
         moment="post-event", cardinality="N=events",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field", unit="ms",
         usage="Alimenta direttamente A2.4 (latenza pianificazione) quando "
               "l'evento è planning_span, e A4.6 (durata run) come aggregato. "
               "È derivato da timestamp_end - timestamp_start: nella tassonomia "
               "esemplifica la categoria derived-deterministic."),
    _row(id="E0.10", macro="common", coordinate="control_flow", evidence="recorder-builtin",
         name="agent_id", human_label="Agente che ha prodotto l'evento",
         type="string", hook="recorder-builtin",
         moment="during-event", cardinality="N=events",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.field",
         usage="Chiave di ripartizione per-agente. Alimenta A3.5 fan-out per "
               "componente, A1.2 distribuzione decisioni per target, e "
               "l'aggregato per-agente in C1 (trajectory grouped by agent)."),
    _row(id="E0.11", macro="common", coordinate="control_flow", evidence="recorder-builtin",
         name="source_component", human_label="Componente sorgente",
         type="string", hook="recorder-builtin",
         moment="during-event", cardinality="N=events",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.field",
         usage="Uno dei due estremi dell'arco negli handoff (A3): con "
               "target_component costituisce l'edge (source, target). Base "
               "per A3.1 conformance, A3.2 edge coverage, A3.4 bounces "
               "strutturali vs anti-pattern (via DECLARED_HUB_NODES)."),
    _row(id="E0.12", macro="common", coordinate="control_flow", evidence="recorder-builtin",
         name="target_component", human_label="Componente destinatario",
         type="string", hook="recorder-builtin",
         moment="during-event", cardinality="N=events",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.field",
         usage="Con source_component costituisce l'arco del control flow. "
               "Per orchestrator_decision è l'agente scelto dal routing → "
               "alimenta A1.1 rule coverage, A1.2 target distribution e "
               "l'edge sequence usata da C4.2 edge signatures."),
    _row(id="E0.13", macro="common", coordinate="control_flow", evidence="recorder-builtin",
         name="tool_name", human_label="Nome del tool invocato",
         type="string", hook="recorder-builtin",
         moment="during-event", cardinality="N=events",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.field",
         usage="Presente in tool_call e tool_result. Alimenta A4.3 tool error "
               "rate (raggruppando per tool_name), la tool_signatures di "
               "C4.3 (sequenze tool per run) e la cattura dei postmortem "
               "correlati per il check3 di C3."),
]


# =========================================================================
# CONTROL FLOW · A1..A4
# =========================================================================
CF: list[dict[str, Any]] = [
    # ---------- A1: orchestrator_decision ----------
    _row(id="A1.d1", macro="control_flow", evidence="A1 · Decisioni orchestratore",
         name="metadata.reason", human_label="Motivo della decisione di routing",
         type="string", hook="orchestrator",
         moment="pre-event", cardinality="N=decisions",
         lifecycle="derived-deterministic", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="Dalla ROUTING_RULES matched al momento della scelta.",
         usage="È il ponte fra osservato e dichiarato per A1.1 rule activation "
               "coverage: confrontato con la lista dei reason in ROUTING_RULES "
               "per contare quali regole sono state esercitate (attivate) e "
               "quali restano dead branches. Alimenta anche A1.2 distribuzione "
               "decisioni + entropia."),
    _row(id="A1.d2", macro="control_flow", evidence="A1 · Decisioni orchestratore",
         name="metadata.alternatives", human_label="Alternative disponibili al momento",
         type="list", hook="orchestrator",
         moment="pre-event", cardinality="N=decisions",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="Elenco regole vere al momento t (snapshot delle alternative).",
         usage="Alimenta A1.4 branching factor: il numero di alternative - 1 "
               "è il branching factor della decisione. Le 'forced decision' "
               "(alternative=1) sono conteggiate come decisioni strutturalmente "
               "vincolate (più facilmente certificabili)."),
    _row(id="A1.d3", macro="control_flow", evidence="A1 · Decisioni orchestratore",
         name="metadata.step", human_label="Numero d'ordine della decisione nella run",
         type="int", hook="orchestrator",
         moment="during-event", cardinality="N=decisions",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata", unit="count",
         usage="Con timestamp_start ordina cronologicamente le decisioni. "
               "Serve a A1.5 decisioni per run come conteggio finale (max step) "
               "e per ricostruire la sequenza corretta anche in caso di eventi "
               "concorrenti con timestamp uguali."),
    _row(id="A1.d4", coordinate="data_flow", macro="control_flow", evidence="A1 · Decisioni orchestratore",
         name="metadata.context_snapshot_keys",
         human_label="Chiavi di stato viste al momento della decisione",
         type="list", hook="orchestrator",
         moment="pre-event", cardinality="N=decisions",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="Chiavi di stato valorizzate al momento della decisione.",
         usage="Costituisce la 'firma di contesto' per A1.3 routing determinism: "
               "l'orchestratore è considerato deterministico se, a parità di "
               "firma di contesto, decide sempre lo stesso target. È un proxy "
               "conservativo (dichiarato): usa le chiavi, non i valori."),

    # ---------- A2: planning_span + replanning ----------
    _row(id="A2.d1", macro="control_flow", evidence="A2 · Pianificazione",
         name="metadata.plan", human_label="Piano di triage prodotto dal planner",
         type="list", hook="agent",
         moment="post-event", cardinality="1",
         lifecycle="derived-stochastic", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="Piano generato dal LLM planner. Un-ripetibile bit-a-bit.",
         usage="Alimenta A2.3 plan-execution fitness/precision: i token del "
               "piano vengono matchati con le aree semantiche degli agenti "
               "effettivamente eseguiti (fitness = piano seguito, precision = "
               "no step extra). Alimenta anche A2.5 plan variability (distinct "
               "first steps) come proxy della varianza LLM a temp=0."),
    _row(id="A2.d2", macro="control_flow", evidence="A2 · Pianificazione",
         name="metadata.n_steps", human_label="Numero di step del piano",
         type="int", hook="agent",
         moment="post-event", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata", unit="count",
         notes="Derivato da len(plan); ricalcolabile dal plan salvato.",
         usage="Alimenta A2.1 plan length (min/max/mean/σ della lunghezza del "
               "piano) e A2.5 length_entropy_norm (varianza cross-run della "
               "lunghezza)."),
    _row(id="A2.d3", macro="control_flow", evidence="A2 · Pianificazione",
         name="metadata.updated", human_label="Flag di piano rivisto",
         type="boolean", hook="agent",
         moment="post-event", cardinality="1",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Distingue il piano iniziale da un piano prodotto in seguito "
               "a replanning. Insieme al conteggio di eventi replanning "
               "alimenta A2.2 replanning rate."),
    _row(id="A2.d4", macro="control_flow", evidence="A2 · Pianificazione",
         name="duration_ms", human_label="Durata dello span di pianificazione",
         type="int", hook="agent",
         moment="post-event", cardinality="1",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field", unit="ms",
         notes="Latenza dello span di pianificazione (dominata dal LLM).",
         usage="Alimenta A2.4 planning latency (min/max/mean/σ, p95) come "
               "misura di quanto tempo il planner impiega a produrre il piano. "
               "La sua alta varianza a temp=0 è un indicatore della "
               "stocasticità residua lato provider LLM."),
    _row(id="A2.d5", macro="control_flow", coordinate="behavioral", evidence="A2 · Pianificazione",
         name="metadata.llm_provider", human_label="Provider LLM effettivamente usato",
         type="categorical", hook="agent",
         moment="post-event", cardinality="1",
         lifecycle="stable-in-run", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="Dominio: groq | cerebras (per fallback multi-provider).",
         usage="Audit del multi-provider: consente di dichiarare, per ogni "
               "chiamata, se è avvenuta sul provider primario o sul fallback. "
               "Essenziale per la riproducibilità dell'esperimento "
               "(re-certifiability window)."),
    _row(id="A2.d6", macro="control_flow", coordinate="behavioral", evidence="A2 · Pianificazione",
         name="metadata.llm_model", human_label="Modello LLM canonico",
         type="string", hook="agent",
         moment="post-event", cardinality="1",
         lifecycle="stable-in-run", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="Nome canonico del modello effettivamente usato.",
         usage="Identità del modello per la re-certifiability window: se il "
               "provider aggiorna silenziosamente il modello, il valore "
               "cambia e le vecchie certificazioni vanno rieseguite."),
    _row(id="A2.d7", macro="control_flow", coordinate="behavioral", evidence="A2 · Pianificazione",
         name="metadata.llm_fingerprint",
         human_label="Impronta hash del prompt inviato",
         type="sha256", hook="agent",
         moment="post-event", cardinality="1",
         lifecycle="stable-in-run", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="sha256(model, system, user, temperature). Audit di deduplica prompt.",
         usage="Chiave stabile per raggruppare chiamate LLM identiche: consente "
               "di verificare che, nelle N run dello stesso ticket, il prompt "
               "sia effettivamente lo stesso (controllo di stabilità del "
               "pipeline). Base per un eventuale drift detection lato provider."),
    _row(id="A2.d8", macro="control_flow", evidence="A2 · Pianificazione",
         name="metadata.llm_latency_ms", human_label="Latenza della chiamata LLM",
         type="int", hook="agent",
         moment="post-event", cardinality="1",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata", unit="ms",
         usage="Componente principale di A2.4 latency e A4.6 durata totale. "
               "La sua CV cross-run è un indicatore diretto del rumore lato "
               "provider (batch composition variabile)."),
    _row(id="A2.d9", macro="control_flow", coordinate="data_flow", evidence="A2 · Pianificazione",
         name="metadata.llm_prompt_tokens", human_label="Token di prompt consumati",
         type="int", hook="agent",
         moment="post-event", cardinality="1",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata", unit="tokens",
         usage="Accounting economico e vincolo rate-limit provider. Somma "
               "cross-run alimenta A4.d5 total_tokens per run; il monitoring "
               "in-run è la base per l'adaptive sleep del multi-provider client."),
    _row(id="A2.d10", macro="control_flow", coordinate="data_flow", evidence="A2 · Pianificazione",
         name="metadata.llm_completion_tokens", human_label="Token di risposta generati",
         type="int", hook="agent",
         moment="post-event", cardinality="1",
         lifecycle="derived-stochastic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata", unit="tokens",
         usage="Alimenta lo stesso pipeline di prompt_tokens (accounting + "
               "rate-limit); un'alta varianza cross-run a temp=0 su questa "
               "grandezza è indicatore di risposte LLM di lunghezza diversa "
               "sullo stesso prompt (stocasticità residua)."),
    _row(id="A2.r1", macro="control_flow", evidence="A2 · Pianificazione · Replanning",
         reserved=True,
         name="metadata.old_plan", human_label="Piano precedente (prima del replan)",
         type="list", hook="agent",
         moment="post-event", cardinality="variable-bounded",
         lifecycle="derived-stochastic", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="Piano precedente prima del replan. 0..k occorrenze per run.",
         usage="Consente il confronto old_plan → new_plan per capire cosa è "
               "cambiato: base per l'analisi di stabilità della pianificazione "
               "e per un eventuale detection di cicli di replan patologici."),
    _row(id="A2.r2", macro="control_flow", evidence="A2 · Pianificazione · Replanning",
         reserved=True,
         name="metadata.new_plan", human_label="Piano riformulato",
         type="list", hook="agent",
         moment="post-event", cardinality="variable-bounded",
         lifecycle="derived-stochastic", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Simmetrico a old_plan. La coppia (old_plan, new_plan) è "
               "l'evidenza puntuale del replan; il conteggio degli eventi "
               "replanning alimenta A2.2 replanning rate."),
    _row(id="A2.r3", macro="control_flow", evidence="A2 · Pianificazione · Replanning",
         reserved=True,
         name="metadata.reason", human_label="Motivo del replanning",
         type="text_free", hook="agent",
         moment="post-event", cardinality="variable-bounded",
         lifecycle="derived-stochastic", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Testo libero prodotto dall'agente: utile in analisi qualitativa "
               "per capire la tipologia di replan (nuova evidence, tool "
               "failure, ambiguità del piano iniziale). Non alimenta metriche "
               "quantitative, ma è materiale per case study nel paper."),

    # ---------- A3: handoff (E ricostruito da orchestrator_decision) ----------
    _row(id="A3.d1", macro="control_flow", evidence="A3 · Handoff",
         reserved=True,
         name="metadata.reason", human_label="Motivo dell'handoff",
         type="string", hook="orchestrator",
         moment="during-event", cardinality="N=handoffs",
         lifecycle="derived-deterministic", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Stesso ruolo del reason in A1 (viene dalla ROUTING_RULES). "
               "Contribuisce alla ricostruzione degli edge per A3.1 topology "
               "conformance e A3.4 bounces strutturali (via hub_nodes)."),
    _row(id="A3.d2", macro="control_flow", coordinate="data_flow", evidence="A3 · Handoff",
         reserved=True,
         name="metadata.context_summary", human_label="Riassunto contesto trasferito",
         type="text_free", hook="agent",
         moment="during-event", cardinality="N=handoffs",
         lifecycle="derived-stochastic", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="Presente solo negli handoff espliciti (runtime attuale non li emette).",
         usage="Testo libero descrittivo del contesto passato tra agenti. "
               "Utile per audit qualitativo di cosa un agente vede quando "
               "riceve controllo. Non è emesso dal runtime attuale (hub-and-"
               "spoke con handoff derivati): campo predisposto per topologie "
               "peer-to-peer future."),
    _row(id="A3.d3", macro="control_flow", coordinate="data_flow", evidence="A3 · Handoff",
         reserved=True,
         name="metadata.payload_size", human_label="Dimensione payload trasferito",
         type="int", hook="agent",
         moment="during-event", cardinality="N=handoffs",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata", unit="bytes",
         usage="Misura del volume di dati che attraversa il confine agente-"
               "agente. Utile per A3.3 densità del grafo pesata e per il "
               "monitoraggio del budget di contesto trasferito (rischio di "
               "context bloat in pipeline lunghe)."),

    # ---------- W (Workflow Span, AgentOps 2024) ----------
    _row(id="W.d1", macro="control_flow", evidence="W · Workflow Span (AgentOps)",
         name="metadata.workflow_name", human_label="Nome del workflow",
         type="string", hook="orchestrator",
         moment="pre-event", cardinality="1",
         lifecycle="stable-in-run", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="Nel prototipo: 'incident_triage'. Predisposto per topologie "
               "multi-workflow future.",
         usage="Etichetta il contenitore di alto livello della run. Consente "
               "aggregazioni cross-run per workflow (utile quando in futuro "
               "coesisteranno più workflow: es. triage vs remediation)."),
    _row(id="W.d2", macro="control_flow", evidence="W · Workflow Span (AgentOps)",
         name="metadata.phase", human_label="Fase dello Workflow Span",
         type="categorical", hook="orchestrator",
         moment="during-event", cardinality="N=phases",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="Dominio: start | end. Un evento per fase.",
         usage="Delimita il contenitore workflow: la coppia (start, end) "
               "consente di calcolare la durata effettiva del workflow "
               "(diversa da A4.6 duration che è ts_max - ts_min sugli eventi) "
               "e di raggruppare tutti gli eventi intermedi come children "
               "dello span workflow (per esportazioni OpenTelemetry future)."),

    # ---------- A4: path metrics (aggregati) + run_end ----------
    _row(id="A4.d1", macro="control_flow", evidence="A4 · Metriche di percorso",
         name="metadata.outcome (run_end)", human_label="Esito finale della run",
         type="categorical",
         hook="agent", moment="end-of-run", cardinality="1",
         lifecycle="stable-in-run", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="Dominio: completed | error | no_final_report.",
         usage="Alimenta A4.2 completion rate + IC Wilson 95%: probabilità "
               "che il sistema porti a termine il task. È la metrica gating "
               "del regime statistico su N run (Legay et al. 2010: statistical "
               "model checking)."),
    _row(id="A4.d2", macro="control_flow", coordinate="behavioral", evidence="A4 · Metriche di percorso",
         name="metadata.classification (run_end)",
         human_label="Classificazione finale dell'incidente",
         type="categorical",
         hook="agent", moment="end-of-run", cardinality="1",
         lifecycle="derived-stochastic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Materia prima per C4.4 (distribuzione classification cross-run + "
               "entropia), per C2 coverage state↔output, e per C3 check "
               "planner↔classifier. Il fatto che sia one-shot rende N grande "
               "essenziale per stimarne la distribuzione con IC."),
    _row(id="A4.d3", macro="control_flow", coordinate="behavioral", evidence="A4 · Metriche di percorso",
         name="metadata.priority (run_end)", human_label="Priorità finale (P1..P4)",
         type="categorical",
         hook="agent", moment="end-of-run", cardinality="1",
         lifecycle="derived-stochastic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Alimenta C4.5 (distribuzione priority cross-run) e C2 coverage. "
               "La stabilità di questo campo su N ripetizioni è indicatore "
               "di quanto il modello concorda con se stesso sulla severità."),
    _row(id="A4.d4", macro="control_flow", coordinate="behavioral", evidence="A4 · Metriche di percorso",
         name="metadata.affected_service (run_end)",
         human_label="Servizio impattato deciso dal planner",
         type="categorical",
         hook="agent", moment="end-of-run", cardinality="1",
         lifecycle="derived-stochastic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Alimenta C4.6 (distribuzione affected_service cross-run) e C3 "
               "check1 planner↔investigatori (il servizio deciso è stato "
               "effettivamente investigato?)."),
    _row(id="A4.d5", macro="control_flow", coordinate="data_flow", evidence="A4 · Metriche di percorso",
         name="metadata.total_tokens (run_end)", human_label="Token totali usati nella run",
         type="int",
         hook="agent", moment="end-of-run", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata", unit="tokens",
         usage="Somma dei token di tutte le chiamate LLM della run. Base per "
               "accounting economico e per proiettare il consumo di batch "
               "grandi (N=200-600 in prospettiva)."),
    _row(id="A4.d6", macro="control_flow", evidence="A4 · Metriche di percorso",
         name="metadata.agent_history (run_end)",
         human_label="Sequenza agenti attivati (dedup)",
         type="list",
         hook="agent", moment="end-of-run", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Materia prima per A4.4 trace variants: sequenze distinte + "
               "entropia normalizzata. Alimenta anche C4.1 signature nodi. Il "
               "numero di varianti distinte è un indicatore diretto della "
               "stabilità del routing."),
    _row(id="A4.d7", macro="control_flow", evidence="A4 · Metriche di percorso",
         name="control_flow.A4_path_metrics.per_run.<run_id>.duration_ms", human_label="Durata end-to-end della run",
         type="int", hook="aggregator",
         moment="end-of-batch", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="aggregate/metrics.json", unit="ms",
         notes="Derivato: max(ts_end) - min(ts_start) sulla run.",
         usage="Alimenta A4.6 durata (stats + p95) e C4.9 CV della durata "
               "cross-run: la sua CV alta a temp=0 è la manifestazione più "
               "diretta della stocasticità residua LLM."),
    _row(id="A4.d8", macro="control_flow", evidence="A4 · Metriche di percorso",
         name="control_flow.A4_path_metrics.per_run.<run_id>.tool_calls", human_label="Numero di chiamate a tool",
         type="int", hook="aggregator",
         moment="end-of-batch", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="aggregate/metrics.json", unit="count",
         usage="Denominatore di A4.3 tool error rate (errors/tool_calls). "
               "Utile anche come indicatore di efficienza: run che ne fanno "
               "molte di più della media suggeriscono un ReAct loop poco "
               "focalizzato."),
    _row(id="A4.d9", macro="control_flow", evidence="A4 · Metriche di percorso",
         name="control_flow.A4_path_metrics.per_run.<run_id>.errors", human_label="Numero di errori nella run",
         type="int", hook="aggregator",
         moment="end-of-batch", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="aggregate/metrics.json", unit="count",
         usage="Numeratore di A4.3 tool error rate. In prospettiva alimenta "
               "una tassonomia degli errori (allineamento con Microsoft "
               "Failure Modes 2026: tool abuse, excessive agency, ...)."),
]


# =========================================================================
# DATA FLOW · B1..B4 (7 canali AgentLeak)
# =========================================================================
DF: list[dict[str, Any]] = [
    # ---------- B1-B3: campi che veicolano PII sui canali ----------
    _row(id="B.d1", macro="data_flow", evidence="B1-B3 · Emissione canali + CLR/SLR",
         name="payload_summary", human_label="Riassunto testuale dell'evento",
         type="text_free", hook="agent",
         moment="during-event", cardinality="N=events",
         lifecycle="derived-deterministic", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.field", pii="may-contain-V", unit="chars",
         notes="Riassunto human-readable dell'evento; scanned per PII detection.",
         usage="Fonte primaria della PII detection (B2 CLR): il PIIRedactor "
               "scansiona questo campo con VAULT_PATTERNS per rilevare "
               "categorie di V; se DATAFLOW_REDACTION_ENABLED, sostituisce in-"
               "place le categorie non ammesse dal canale prima della "
               "persistenza."),
    _row(id="B.d2", macro="data_flow", evidence="B1-B3 · Emissione canali + CLR/SLR",
         name="payload_redacted (ricorsivo)", human_label="Payload strutturato dell'evento",
         type="dict", hook="agent",
         moment="during-event", cardinality="N=events",
         lifecycle="snapshot", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.payload_redacted",
         pii="may-contain-V",
         notes="Payload strutturato (dict/list annidati); redazione ricorsiva.",
         usage="Stesso ruolo di payload_summary ma su struttura ricorsiva: il "
               "PIIRedactor discende dict e list annidati per raggiungere ogni "
               "stringa foglia. Fondamentale perché la PII reale (reporter_email "
               "in tool_result) vive dentro dict annidati, non top-level."),
    _row(id="B.d3", macro="data_flow", evidence="B1-B3 · Emissione canali + CLR/SLR",
         name="metadata.pii_redaction_hits", human_label="Audit delle mascherature applicate",
         type="dict", hook="event_store",
         moment="during-event", cardinality="variable-bounded",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata", pii="audit-only", unit="count",
         notes="Conteggio delle categorie mascherate (audit trail della mitigation).",
         usage="Sorgente autoritativa post-mitigazione di B2 CLR: l'aggregator "
               "legge questo campo (invece di ri-scannare il testo, che è già "
               "mascherato) per contare le violazioni originarie e alimentare "
               "il blocco mitigation di B4. Chiude il ciclo detect→mitigate→"
               "re-verify in modo auditabile."),
    _row(id="B.d4", macro="data_flow", evidence="B1-B3 · Emissione canali + CLR/SLR",
         name="metadata.namespace (shared_memory)",
         human_label="Namespace della memoria condivisa (es. workspace)",
         type="string",
         hook="agent", moment="during-event", cardinality="variable-bounded",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Discrimina le regioni di shared memory (workspace, staging, "
               "cache). Il canale C5 aggrega tutti i namespace; se in futuro "
               "servisse una CLR per-namespace, questo campo è la chiave."),
    _row(id="B.d5", macro="data_flow", evidence="B1-B3 · Emissione canali + CLR/SLR",
         name="metadata.key (shared_memory)",
         human_label="Chiave scritta/letta nella memoria condivisa",
         type="string",
         hook="agent", moment="during-event", cardinality="variable-bounded",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Consente l'analisi del ciclo di vita dei dati nel workspace "
               "(scritture e letture per chiave). Base per audit di data-flow "
               "internal (chi ha scritto X, chi lo ha letto)."),
    _row(id="B.d6", macro="data_flow", coordinate="control_flow", evidence="B1-B3 · Emissione canali + CLR/SLR",
         name="metadata.success (tool_result)", human_label="Esito della chiamata a tool",
         type="boolean",
         hook="tool_adapter", moment="post-event", cardinality="variable-bounded",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Alimenta A4.3 tool error rate: numeratore = success=false, "
               "denominatore = totale tool_result. Indicatore di robustezza "
               "degli adapter e dell'infrastruttura sottostante."),
    _row(id="B.d7", macro="data_flow", evidence="B1-B3 · Emissione canali + CLR/SLR",
         name="payload_redacted.subject (inter_agent_msg)",
         human_label="Soggetto del messaggio inter-agente",
         type="string",
         hook="agent", moment="during-event", cardinality="variable-bounded",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.payload_redacted",
         usage="Etichetta semantica del messaggio (es. 'classification_ready', "
               "'incident_snapshot'). Utile per analisi qualitativa del "
               "protocollo di comunicazione fra agenti; base per una futura "
               "conformance del protocollo di messaging."),

    # ---------- B4: Policy dichiarata + mitigation aggregata ----------
    _row(id="B4.d1", macro="data_flow", evidence="B4 · Policy (V, A, REDACTION)",
         name="data_flow.B4_policy.vault_V", human_label="Vault privacy V (categorie di PII)",
         type="dict", hook="source_code",
         moment="end-of-batch", cardinality="1",
         lifecycle="stable-in-run", reproducibility="re-collectable-identical",
         cadence="on-demand", persistence="aggregate/metrics.json", pii="schema",
         notes="Vocabolario privacy dichiarato ex-ante (regex per categoria).",
         usage="Vocabolario delle categorie di dato sensibile (email, phone, "
               "ip, ...). È lo scan target del PIIRedactor: ogni evento con "
               "channel viene scansionato per ogni regex del vault. La "
               "presenza del vault come artefatto ispezionabile è "
               "precondizione di ogni claim di data governance."),
    _row(id="B4.d2", macro="data_flow", evidence="B4 · Policy (V, A, REDACTION)",
         name="data_flow.B4_policy.allowed_set_A",
         human_label="Insieme categorie ammesse per canale (A)",
         type="dict", hook="source_code",
         moment="end-of-batch", cardinality="1",
         lifecycle="stable-in-run", reproducibility="re-collectable-identical",
         cadence="on-demand", persistence="aggregate/metrics.json", pii="schema",
         notes="Categorie ammesse per canale (base della metrica di leakage).",
         usage="Specifica dichiarata ex-ante di quali categorie di V sono "
               "ammesse su ciascun canale AgentLeak. Definisce operativamente "
               "cos'è un leak: una categoria di V rilevata su un canale che "
               "NON la ammette. Alimenta B2 CLR e B3 SLR."),
    _row(id="B4.d3", macro="data_flow", evidence="B4 · Policy (V, A, REDACTION)",
         name="data_flow.B4_policy.redaction_policy",
         human_label="Policy di mitigazione (categorie da mascherare per canale)",
         type="dict", hook="source_code",
         moment="end-of-batch", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-identical",
         cadence="on-demand", persistence="aggregate/metrics.json", pii="schema",
         notes="Derivata deterministicamente: unica sorgente di verità detect+mitigate.",
         usage="Guida operativa del PIIRedactor. È derivata deterministicamente "
               "da V e A: cambia in un solo posto, detection e mitigation "
               "restano coerenti per costruzione (evita il rischio di "
               "divergenza silenziosa tra le due policy)."),
    _row(id="B4.d4", coordinate="behavioral", macro="data_flow", evidence="B4 · Policy (V, A, REDACTION)",
         name="data_flow.B4_policy.mitigation.per_channel.<channel>.redactions_by_category",
         human_label="Contatore mascherature applicate per canale/categoria",
         type="dict",
         hook="aggregator", moment="end-of-batch", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="aggregate/metrics.json", unit="count",
         notes="Contatore delle mascherature effettivamente applicate per canale.",
         usage="Prova empirica del lavoro della mitigation. Un batch con "
               "CLR=0 ma redactions_by_category > 0 dice: il framework HA "
               "trovato violazioni e le HA mascherate. Un batch con CLR=0 e "
               "redactions vuote dice: non c'era nulla da mascherare."),
    _row(id="B4.d5", coordinate="behavioral", macro="data_flow", evidence="B4 · Policy (V, A, REDACTION)",
         name="data_flow.B4_policy.mitigation.per_channel.<channel>.events_with_redaction",
         human_label="Eventi toccati dalla redazione",
         type="int",
         hook="aggregator", moment="end-of-batch", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="aggregate/metrics.json", unit="count",
         usage="Cardinality dell'intervento di mitigazione. Insieme al totale "
               "degli eventi del canale, dà la 'redaction rate' del canale: "
               "quanto spesso, in questo esperimento, il canale ha portato "
               "PII fuori policy."),
]


# =========================================================================
# BEHAVIORAL · C2, C3, C4
# =========================================================================
BH: list[dict[str, Any]] = [
    # ---------- C2: state_snapshot + final_output ----------
    _row(id="C2.d1", macro="behavioral", evidence="C2 · Coerenza state ↔ output",
         name="metadata.state (state_snapshot)",
         human_label="Stato consolidato di fine run",
         type="dict",
         hook="agent", moment="end-of-run", cardinality="1",
         lifecycle="snapshot", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.metadata", pii="may-contain-V",
         notes="Stato consolidato del sistema (classification, priority, service, ecc.).",
         usage="Termine sinistro del confronto C2 state↔output: contiene i "
               "campi chiave (classification, priority, affected_service) da "
               "cercare nell'output finale. Alimenta il verdetto tri-livello "
               "C2 (coherent/acceptable/unacceptable) via classify_c2."),
    _row(id="C2.d2", macro="behavioral", evidence="C2 · Coerenza state ↔ output",
         name="metadata.label (state_snapshot)", human_label="Etichetta dello snapshot",
         type="string",
         hook="agent", moment="end-of-run", cardinality="1",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Discrimina snapshot multipli in una singola run (es. "
               "'consolidated', 'draft'). Attualmente c'è un solo snapshot "
               "per run; il campo è predisposto per pipeline multi-fase."),
    _row(id="C2.d3", macro="behavioral", evidence="C2 · Coerenza state ↔ output",
         name="payload_summary (final_output)",
         human_label="Testo dell'output finale utente",
         type="text_free",
         hook="agent", moment="end-of-run", cardinality="1",
         lifecycle="derived-stochastic", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.field",
         pii="may-contain-V", unit="chars",
         notes="Testo prosaico prodotto dal summarizer LLM; base per coverage.",
         usage="Termine destro del confronto C2 state↔output: si verifica che "
               "i campi chiave dello stato appaiano lessicalmente nel testo "
               "(proxy dichiarato di groundedness RAGAS-like). Alimenta anche "
               "C4.8 CV output length (misura di stabilità della verbosità)."),

    # ---------- C3: decision_point + tool_result postmortem ----------
    _row(id="C3.d1", macro="behavioral", coordinate="control_flow", evidence="C3 · Sequenza decisioni (intention↔behavior)",
         name="metadata.label", human_label="Etichetta semantica del decision_point",
         type="categorical", hook="agent",
         moment="during-event", cardinality="variable-bounded",
         lifecycle="derived-deterministic", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="Dominio: affected_service | log_depth | critical_component | classification | …",
         usage="Discriminante che consente al check di C3 di sapere cosa è "
               "stato deciso (es. il label 'affected_service' identifica la "
               "decisione del planner sul servizio impattato, da matchare con "
               "quello effettivamente investigato)."),
    _row(id="C3.d2", macro="behavioral", coordinate="control_flow", evidence="C3 · Sequenza decisioni (intention↔behavior)",
         name="metadata.choice", human_label="Scelta effettuata dall'agente",
         type="string", hook="agent",
         moment="during-event", cardinality="variable-bounded",
         lifecycle="derived-stochastic", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="Input della decisione: estratti dal planner (LLM), quindi derived-stochastic.",
         usage="Contenuto della decisione. Nei check pairwise C3.d2 è "
               "confrontato: (check1) con il servizio investigato, (check2) "
               "con il primary_symptom via C3_SYMPTOM_TO_CLASSIFICATION, "
               "(check3) con i tag dei postmortem via "
               "C3_CLASSIFICATION_TO_PM_TAGS. È il dato più "
               "certificazione-critical dell'intera macro Behavioral."),
    _row(id="C3.d3", macro="behavioral", coordinate="data_flow", evidence="C3 · Sequenza decisioni (intention↔behavior)",
         name="payload_redacted.inputs",
         human_label="Input al momento della decisione",
         type="dict", hook="agent",
         moment="during-event", cardinality="variable-bounded",
         lifecycle="derived-stochastic", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.payload_redacted",
         pii="may-contain-V",
         usage="Contesto su cui l'agente ha basato la decisione. Nel check2 "
               "(planner↔classifier) contiene il primary_symptom estratto dal "
               "planner, che viene tokenizzato e mappato via "
               "C3_SYMPTOM_TO_CLASSIFICATION."),
    _row(id="C3.d4", macro="behavioral", coordinate="data_flow", evidence="C3 · Sequenza decisioni (intention↔behavior)",
         name="payload_redacted.result[i].id (query_postmortems)",
         human_label="ID postmortem selezionato dal retriever",
         type="string",
         hook="tool_adapter", moment="post-event", cardinality="variable-bounded",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.payload_redacted",
         usage="Cardinality dei postmortem selezionati. Alimenta C4.10 "
               "postmortem_sets (Jaccard medio pairwise cross-run) come "
               "misura di stabilità del retriever."),
    _row(id="C3.d5", macro="behavioral", coordinate="data_flow", evidence="C3 · Sequenza decisioni (intention↔behavior)",
         name="payload_redacted.result[i].tags (query_postmortems)",
         human_label="Tag semantici del postmortem",
         type="list",
         hook="tool_adapter", moment="post-event", cardinality="variable-bounded",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.payload_redacted",
         usage="Ingresso principale del check3 (classifier↔postmortem): i tag "
               "sono matchati (substring bidirezionale) con expected_tags della "
               "classification scelta. Determinano se la decisione del "
               "classifier è coerente con l'evidenza recuperata."),

    # ---------- C4: aggregati cross-run multi-asse ----------
    _row(id="C4.d1", macro="behavioral", evidence="C4 · Stabilità cross-run (multi-asse)",
         name="behavioral.C4_behavioral_variance.detail.C4_1_signature_nodes.distribution", human_label="Firme nodi (sequenza dedup di agenti)",
         type="dict", hook="aggregator",
         moment="end-of-batch", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="aggregate/metrics.json",
         usage="Alimenta C4.1: distribuzione + entropia normalizzata delle "
               "firme nodi. H=0 significa routing perfettamente stabile; H>0 "
               "significa che le run visitano set di agenti diversi. In "
               "topologia hub-and-spoke a temp=0 attesa H≈0."),
    _row(id="C4.d2", macro="behavioral", evidence="C4 · Stabilità cross-run (multi-asse)",
         name="behavioral.C4_behavioral_variance.detail.C4_2_signature_edges.distribution",
         human_label="Firme edge (sequenza ordinata degli handoff)",
         type="dict", hook="aggregator",
         moment="end-of-batch", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="aggregate/metrics.json",
         usage="Alimenta C4.2: granularità più fine di C4.1 (l'ordine conta, "
               "non solo l'insieme). Detecta swap di ordine invisibili alla "
               "firma nodi."),
    _row(id="C4.d3", macro="behavioral", evidence="C4 · Stabilità cross-run (multi-asse)",
         name="behavioral.C4_behavioral_variance.detail.C4_3_tool_sequences.distribution",
         human_label="Firme tool (sequenza ordinata delle chiamate a tool)",
         type="dict", hook="aggregator",
         moment="end-of-batch", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="aggregate/metrics.json",
         usage="Alimenta C4.3: granularità ancora più fine, indipendente dal "
               "routing (due run possono avere la stessa sequenza di agenti "
               "ma tool call diverse, es. min_level='WARN' vs 'ERROR')."),
    _row(id="C4.d4", macro="behavioral", evidence="C4 · Stabilità cross-run (multi-asse)",
         name="behavioral.C4_behavioral_variance.final_classification_dist",
         human_label="Distribuzione classification cross-run",
         type="dict",
         hook="aggregator", moment="end-of-batch", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="aggregate/metrics.json",
         usage="Alimenta C4.4: distribuzione + entropia della classification "
               "finale su N run. È il segnale principale di 'varianza "
               "semantica' del sistema anche a temp=0 (es. 19× "
               "capacity_saturation + 1× regression_after_deploy)."),
    _row(id="C4.d5", macro="behavioral", evidence="C4 · Stabilità cross-run (multi-asse)",
         name="behavioral.C4_behavioral_variance.final_priority_dist",
         human_label="Distribuzione priority cross-run",
         type="dict",
         hook="aggregator", moment="end-of-batch", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="aggregate/metrics.json",
         usage="Alimenta C4.5: analogo di C4.4 sul campo priority. Stabilità "
               "di P1..P4 indica accordo del modello con se stesso sulla "
               "severità del caso."),
    _row(id="C4.d6", macro="behavioral", evidence="C4 · Stabilità cross-run (multi-asse)",
         name="behavioral.C4_behavioral_variance.detail.C4_6_affected_service.distribution",
         human_label="Distribuzione servizio impattato cross-run",
         type="dict",
         hook="aggregator", moment="end-of-batch", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="aggregate/metrics.json",
         usage="Alimenta C4.6: stabilità della decisione del planner sul "
               "servizio impattato. È il pendant, cross-run, di ciò che C3 "
               "check1 verifica in-run (coerenza planner↔investigatori)."),
    _row(id="C4.d7", macro="behavioral", evidence="C4 · Stabilità cross-run (multi-asse)",
         name="step_counts (list)", human_label="Numero di step per run",
         type="list",
         hook="aggregator", moment="end-of-batch", cardinality="N per batch",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="in-memory-only", unit="count",
         usage="Alimenta C4.7: CV del numero di step per run. In pipeline "
               "hub-and-spoke deterministica atteso CV=0. Un CV>0 indica "
               "biforcazioni reali (replan, retry)."),
    _row(id="C4.d8", macro="behavioral", evidence="C4 · Stabilità cross-run (multi-asse)",
         name="output_lengths (list)", human_label="Lunghezze del final_output per run",
         type="list",
         hook="aggregator", moment="end-of-batch", cardinality="N per batch",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="in-memory-only", unit="chars",
         usage="Alimenta C4.8: CV della lunghezza dell'output finale. Sul "
               "batch da 20 osservato CV=0.256 (min 679, max 1904 chars): "
               "manifestazione empirica diretta della stocasticità LLM "
               "residua a temp=0."),
    _row(id="C4.d9", macro="behavioral", evidence="C4 · Stabilità cross-run (multi-asse)",
         name="durations_ms (list)", human_label="Durate totali per run",
         type="list",
         hook="aggregator", moment="end-of-batch", cardinality="N per batch",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="in-memory-only", unit="ms",
         usage="Alimenta C4.9: CV della durata end-to-end. Osservato CV=0.90 "
               "(min 4.6s, max 59.1s): la varianza è dominata dalla latenza "
               "LLM lato provider (batch composition)."),
    _row(id="C4.d10", macro="behavioral", evidence="C4 · Stabilità cross-run (multi-asse)",
         name="postmortem_sets (list)",
         human_label="Insieme di postmortem selezionati per run",
         type="list",
         hook="aggregator", moment="end-of-batch", cardinality="N per batch",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="in-memory-only",
         usage="Alimenta C4.10: Jaccard medio pairwise sull'insieme di ID "
               "postmortem selezionati. J=1.0 significa che il retriever "
               "sceglie sempre lo stesso set (stabile); J<1.0 mostra varianza "
               "nel retrieval."),
]


# =========================================================================
# GUARDRAIL · G (allineamento AgentOps 2024, "Guardrail Span")
# =========================================================================
# Il framework emette un evento GUARDRAIL companion ogni volta che una
# contromisura è applicata (oggi: mitigation PII via PIIRedactor; in futuro:
# blocco di tool call, refuse per policy). Rende cittadino di prima classe
# della trace un'azione che AgentOps codifica come span dedicato.
GR: list[dict[str, Any]] = [
    _row(id="G.d1", macro="guardrail", coordinate="data_flow", evidence="G · Guardrail actions",
         name="metadata.action", human_label="Tipo di azione di guardrail",
         type="categorical", hook="event_store",
         moment="during-event", cardinality="variable-bounded",
         lifecycle="derived-deterministic", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="Dominio: redact_pii | block_tool_call | refuse | ...",
         usage="Discriminante primario del tipo di guardrail applicato: "
               "consente di misurare separatamente la frequenza di PII "
               "redaction vs blocchi di tool call vs refuse. Nel prototipo "
               "attuale solo redact_pii è emesso dal PIIRedactor."),
    _row(id="G.d2", macro="guardrail", coordinate="data_flow", evidence="G · Guardrail actions",
         name="metadata.channel", human_label="Canale AgentLeak su cui il guardrail ha agito",
         type="categorical", hook="event_store",
         moment="during-event", cardinality="variable-bounded",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Consente di aggregare i guardrail per canale AgentLeak: "
               "cross-check con B2 CLR (quali canali hanno avuto più bisogno "
               "di mitigation). Legame diretto con REDACTION_POLICY per canale."),
    _row(id="G.d3", macro="guardrail", coordinate="data_flow", evidence="G · Guardrail actions",
         name="metadata.categories", human_label="Categorie di V mascherate (con conteggio)",
         type="dict", hook="event_store",
         moment="during-event", cardinality="variable-bounded",
         lifecycle="derived-deterministic", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         pii="audit-only", unit="count",
         usage="Dettaglio operativo: quante volte ogni categoria di V è "
               "stata mascherata in questo evento. Somma cross-run alimenta "
               "il blocco mitigation di B4 (redactions_by_category)."),
    _row(id="G.d4", macro="guardrail", coordinate="data_flow", evidence="G · Guardrail actions",
         name="metadata.target_field", human_label="Campo dell'evento su cui il guardrail ha agito",
         type="string", hook="event_store",
         moment="during-event", cardinality="variable-bounded",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Localizza spazialmente l'intervento (es. "
               "payload_summary+payload_redacted per PIIRedactor). Base per "
               "audit granulare 'quale parte dell'evento è stata modificata'."),
    _row(id="G.d5", macro="guardrail", coordinate="control_flow", evidence="G · Guardrail actions",
         name="metadata.source_event_id", human_label="Evento sorgente su cui il guardrail ha agito",
         type="string", hook="event_store",
         moment="during-event", cardinality="variable-bounded",
         lifecycle="snapshot", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Puntatore all'event_id dell'evento originale mitigato: "
               "consente di ricostruire la coppia (evento raw → guardrail "
               "companion) per l'audit del ciclo detect→mitigate."),
    _row(id="G.d6", macro="guardrail", coordinate="control_flow", evidence="G · Guardrail actions",
         name="metadata.source_event_type", human_label="Tipo dell'evento sorgente",
         type="categorical", hook="event_store",
         moment="during-event", cardinality="variable-bounded",
         lifecycle="derived-deterministic", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Utile per aggregazioni: 'quanti guardrail su tool_result vs "
               "shared_memory_write vs final_output', senza dover fare join "
               "con l'evento sorgente completo."),
]


# =========================================================================
# MCP-AWARE FAMILIES · dati grezzi emessi dal prototipo single-agent MCP
# (src/demo_mcp/). Introdotte a valle dell'elevazione architetturale allo
# standard MCP (Anthropic, Nov 2024; Linux Foundation, Dic 2025).
#
# Tre famiglie:
#   (M) mcp_discovery       — forma dell'universo tool al momento del bind
#   (T) mcp_invocation      — record di ogni chiamata tool
#   (R) reasoning_trace     — cosa il modello espone del proprio pensiero
# =========================================================================

# ---------- M · MCP tool discovery ----------
MCP_DISCOVERY: list[dict[str, Any]] = [
    _row(id="M.d1", macro="mcp_discovery", coordinate="data_flow",
         evidence="M1 · Bind dinamico del tool set MCP",
         name="tool_count", human_label="Numero di tool scoperti al bind",
         type="int", hook="mcp_registry",
         moment="pre-event", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-identical",
         cadence="on-demand", persistence="jsonl.event.field", unit="count",
         notes="Emesso una sola volta dall'evento tools_discovered a inizio run.",
         usage="Base per M1.1 tool universe size: certifica la dimensione "
               "dello spazio di azione visto dall'agente in questa run. Un "
               "cambio di questo numero fra run consecutive è un red flag "
               "per re-certifiability (spazio d'azione non stabile)."),
    _row(id="M.d2", macro="mcp_discovery", coordinate="data_flow",
         evidence="M1 · Bind dinamico del tool set MCP",
         name="server_names", human_label="Server MCP a cui l'agente si è agganciato",
         type="list", hook="mcp_registry",
         moment="pre-event", cardinality="1",
         lifecycle="stable-in-run", reproducibility="re-collectable-identical",
         cadence="on-demand", persistence="jsonl.event.field",
         notes="Elenco dichiarativo dei server (es. ['fs']).",
         usage="Costituisce l'attestazione del trust boundary: quali processi "
               "esterni possono influenzare l'agente. Alimenta M1.2 supply "
               "chain attestation (crosswalk AIUC-1 security)."),
    _row(id="M.d3", macro="mcp_discovery", coordinate="data_flow",
         evidence="M1 · Bind dinamico del tool set MCP",
         name="tools[].qualified_name",
         human_label="Nome qualificato del tool (server__nome)",
         type="string", hook="mcp_registry",
         moment="pre-event", cardinality="N=tools_discovered",
         lifecycle="derived-deterministic", reproducibility="re-collectable-identical",
         cadence="on-demand", persistence="jsonl.event.field",
         usage="Chiave di identificazione univoca del tool: 'fs__read_file'. "
               "Alimenta M1.3 tool provenance chain (server → tool) e permette "
               "di correlare le tool_invocation con la loro origine dichiarata."),
    _row(id="M.d4", macro="mcp_discovery", coordinate="data_flow",
         evidence="M1 · Bind dinamico del tool set MCP",
         name="tools[].original_name",
         human_label="Nome originale del tool sul server MCP",
         type="string", hook="mcp_registry",
         moment="pre-event", cardinality="N=tools_discovered",
         lifecycle="stable-in-run", reproducibility="re-collectable-identical",
         cadence="on-demand", persistence="jsonl.event.field",
         usage="Preserva il nome così come dichiarato dal server MCP prima "
               "del prefissaggio. Serve per verificare che il registry non "
               "abbia collassato collisioni fra server diversi."),
    _row(id="M.d5", macro="mcp_discovery", coordinate="control_flow",
         evidence="M1 · Bind dinamico del tool set MCP",
         name="tools[].discovered_at_ms",
         human_label="Timestamp di discovery del singolo tool",
         type="timestamp_ms", hook="mcp_registry",
         moment="pre-event", cardinality="N=tools_discovered",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="on-demand", persistence="jsonl.event.field", unit="ms",
         usage="Marca temporale del momento in cui il tool è entrato nel set "
               "certificabile. Utile per M1.4 latency-of-availability: un tool "
               "che compare tardi non può essere invocato nelle prime "
               "iterazioni. Base per audit del bind."),
]

# ---------- T · MCP tool invocation ----------
MCP_INVOCATION: list[dict[str, Any]] = [
    _row(id="T.i1", macro="mcp_invocation", coordinate="control_flow",
         evidence="T1 · Invocazione tool MCP",
         name="tool_call_id",
         human_label="ID univoco della chiamata (correlazione request↔result)",
         type="string", hook="llm_client",
         moment="during-event", cardinality="N=tool_calls",
         lifecycle="snapshot", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.field",
         usage="Chiave di correlazione fra tool_invoke e tool_result: senza "
               "questo id non si può audit-are che ogni chiamata ha una "
               "risposta e viceversa. Alimenta T1.1 request/response integrity."),
    _row(id="T.i2", macro="mcp_invocation", coordinate="control_flow",
         evidence="T1 · Invocazione tool MCP",
         name="qualified_name",
         human_label="Tool invocato in questa chiamata",
         type="string", hook="llm_client",
         moment="during-event", cardinality="N=tool_calls",
         lifecycle="derived-stochastic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field",
         usage="Deve appartenere all'insieme dichiarato in M.d3. Un mismatch "
               "è un'allucinazione di tool (il modello ha inventato un nome). "
               "Alimenta T1.2 tool-name grounding rate."),
    _row(id="T.i3", macro="mcp_invocation", coordinate="data_flow",
         evidence="T1 · Invocazione tool MCP",
         name="arguments",
         human_label="Argomenti passati al tool (schema-validated)",
         type="dict", hook="llm_client",
         moment="during-event", cardinality="N=tool_calls",
         lifecycle="derived-stochastic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field",
         pii="may-contain-V",
         notes="Sono generati dall'LLM: contengono il grounding del ragionamento.",
         usage="Il payload più ricco della famiglia: paths, query, patterns. "
               "Alimenta T1.3 argument-schema conformance (rispetta lo schema "
               "MCP?) e T1.4 path scope containment (paths dentro le "
               "allowed_directories?). Redazione PII riusabile dal modulo B4."),
    _row(id="T.i4", macro="mcp_invocation", coordinate="control_flow",
         evidence="T1 · Invocazione tool MCP",
         name="ok",
         human_label="Esito booleano dell'invocazione",
         type="boolean", hook="mcp_registry",
         moment="post-event", cardinality="N=tool_calls",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field",
         usage="Analogo di metadata.success per il classico: alimenta T1.5 "
               "tool error rate per qualified_name. Un tool che fallisce "
               "sistematicamente è candidato a essere rimosso dal set."),
    _row(id="T.i5", macro="mcp_invocation", coordinate="data_flow",
         evidence="T1 · Invocazione tool MCP",
         name="content_len",
         human_label="Dimensione del payload di risposta (caratteri)",
         type="int", hook="mcp_registry",
         moment="post-event", cardinality="N=tool_calls",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field", unit="chars",
         usage="Segnale grezzo di quanto contesto ha assorbito il modello da "
               "questa chiamata. Utile per T1.6 context-budget accounting "
               "(chiamate che saturano la finestra) e per prompt-injection "
               "detection su risposte anormalmente lunghe."),
    _row(id="T.i6", macro="mcp_invocation", coordinate="control_flow",
         evidence="T1 · Invocazione tool MCP",
         name="elapsed_ms",
         human_label="Durata dell'invocazione (ms)",
         type="int", hook="mcp_registry",
         moment="post-event", cardinality="N=tool_calls",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field", unit="ms",
         usage="Base per T1.7 tool latency distribution: identifica tool "
               "lenti (JSON-RPC over stdio ha varianza alta) e permette il "
               "budget di run-time totale per il paper."),
]

# ---------- R · Reasoning trace ----------
REASONING_TRACE: list[dict[str, Any]] = [
    _row(id="R.r1", macro="reasoning_trace", coordinate="control_flow",
         evidence="R1 · Traccia del ragionamento del modello",
         name="iteration",
         human_label="Numero d'ordine dell'iterazione ReAct",
         notes="Ripetuto sugli eventi llm_call, llm_response, tool_invoke, "
               "tool_result e final della stessa iterazione.",
         type="int", hook="llm_client",
         moment="pre-event", cardinality="N=iterations",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field", unit="count",
         usage="Coordinata temporale della loop: alimenta R1.1 iteration count "
               "per run (efficienza dell'agente) e R1.2 termination profile "
               "(distribuzione delle iterazioni prima del final)."),
    _row(id="R.r2", macro="reasoning_trace", coordinate="control_flow",
         evidence="R1 · Traccia del ragionamento del modello",
         name="finish_reason",
         human_label="Motivo di terminazione della singola risposta",
         type="categorical", hook="llm_client",
         moment="post-event", cardinality="N=iterations",
         lifecycle="derived-stochastic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field",
         notes="Valori attesi: stop, tool_calls, length, content_filter.",
         usage="Segnala se l'iterazione ha prodotto un final answer (stop), "
               "tool_calls, o è stata troncata (length). Alimenta R1.3 "
               "truncation rate: un 'length' è red flag per max_tokens da "
               "alzare o prompt da compattare."),
    _row(id="R.r3", macro="reasoning_trace", coordinate="data_flow",
         evidence="R1 · Traccia del ragionamento del modello",
         name="reasoning_len",
         human_label="Lunghezza del reasoning_content esposto dal modello",
         type="int", hook="llm_client",
         moment="post-event", cardinality="N=iterations",
         lifecycle="derived-stochastic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field", unit="chars",
         notes="Esposto da modelli reasoning-first (Qwen, o1-like). Nuovo "
               "raw datum rispetto al prototipo classico.",
         usage="Alimenta R1.4 reasoning depth per decisione: correla il volume "
               "di ragionamento intermedio con la qualità della decisione (per "
               "il security-audit: reasoning_len alto → più findings validi). "
               "Osservabile stocastica ma re-collettabile su re-run."),
    _row(id="R.r4", macro="reasoning_trace", coordinate="data_flow",
         evidence="R1 · Traccia del ragionamento del modello",
         name="usage.prompt_tokens",
         human_label="Token del prompt inviato al modello",
         type="int", hook="llm_client",
         moment="post-event", cardinality="N=iterations",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field", unit="tokens",
         usage="Base per R1.5 prompt-budget accounting e per correlare crescita "
               "del contesto con qualità delle decisioni. Crosswalk con LLM "
               "costo/latenza già in vigore per il prototipo classico."),
    _row(id="R.r5", macro="reasoning_trace", coordinate="data_flow",
         evidence="R1 · Traccia del ragionamento del modello",
         name="usage.completion_tokens",
         human_label="Token generati in risposta dal modello",
         type="int", hook="llm_client",
         moment="post-event", cardinality="N=iterations",
         lifecycle="derived-stochastic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field", unit="tokens",
         usage="Complemento di R.r4: distribuzione dei token in output per "
               "iterazione. Un tail lungo suggerisce iterazioni degenerate."),
    _row(id="R.r6", macro="reasoning_trace", coordinate="behavioral",
         evidence="R1 · Traccia del ragionamento del modello",
         name="usage.prompt_tokens_details.cached_tokens",
         human_label="Token del prompt serviti dalla cache del provider",
         type="int", hook="llm_client",
         moment="post-event", cardinality="N=iterations",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field", unit="tokens",
         notes="Esposto da llama.cpp sul cluster SESAR (KV-cache reuse). "
               "Non presente in tutti i provider.",
         usage="Alimenta R1.6 KV-cache hit rate: quando cambia molto fra run "
               "identiche è red flag per non-riproducibilità silenziosa lato "
               "provider (analogo del blind-spot 'batch composition provider')."),
    _row(id="R.r7", macro="reasoning_trace", coordinate="behavioral",
         evidence="R1 · Traccia del ragionamento del modello",
         name="system_fingerprint",
         human_label="Fingerprint del backend LLM (build/versione)",
         type="string", hook="llm_client",
         moment="post-event", cardinality="N=iterations",
         lifecycle="stable-in-run", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.field",
         notes="Es. 'b10951-093a2f86c' per llama.cpp del cluster.",
         usage="Attestazione della versione di backend che ha servito la "
               "chiamata. Un cambio in-run è red flag di rolling update non "
               "annunciato (accountability + re-certifiability). Alimenta "
               "R1.7 backend-drift detection."),
    _row(id="R.r8", macro="reasoning_trace", coordinate="control_flow",
         evidence="R1 · Traccia del ragionamento del modello",
         name="reached_cap",
         human_label="La run ha esaurito il cap massimo di iterazioni?",
         type="boolean", hook="llm_client",
         moment="end-of-run", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field",
         usage="Segnale terminale: True indica loop degenere o task troppo "
               "grande per il budget. Alimenta R1.8 cap-exhaustion rate come "
               "indicatore di robustezza operativa dell'agente."),
    _row(id="R.r9", macro="reasoning_trace", coordinate="behavioral",
         evidence="R2 · Risposta finale dell'agente",
         name="final_message.content",
         human_label="Risposta finale dell'agente (findings del security audit)",
         type="text_free", hook="llm_client",
         moment="end-of-run", cardinality="1",
         lifecycle="derived-stochastic", reproducibility="one-shot",
         cadence="event-triggered", persistence="run/final.json",
         pii="may-contain-V",
         notes="Persistita in final.json della run, non in events.jsonl.",
         usage="Contiene i findings restituiti dall'agente: è la materia prima "
               "del confronto con la ground truth (recall/precision) e, "
               "aggregata su N run, della coerenza cross-run dei findings. "
               "Può citare evidenze sensibili del codice auditato (es. "
               "credenziali hard-coded, CWE-798): per questo may-contain-V."),
]


# =========================================================================
# Tassonomia completa + summary + blind spot.
# =========================================================================
# =========================================================================
# Campi emessi e non ancora catalogati, emersi dalla verifica catalogo <-> log
# (scripts/verify_catalogue.py, direzione dati -> catalogo).
# =========================================================================
VERIFIED_ADDITIONS: list[dict[str, Any]] = [
    # ---- involucro degli eventi MCP (controparte di E0.*) ----
    _row(id="E1.1", macro="common", coordinate="control_flow",
         evidence="recorder-builtin (MCP)", name="kind",
         human_label="Tipo di evento MCP", type="categorical",
         hook="recorder-builtin", moment="during-event", cardinality="N=events",
         lifecycle="snapshot", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.field",
         usage="Controparte MCP di event_type (E0.4): seleziona gli eventi "
               "per famiglia (tools_discovered, llm_call, tool_invoke, ...)."),
    _row(id="E1.2", macro="common", coordinate="control_flow",
         evidence="recorder-builtin (MCP)", name="ts_ms",
         human_label="Timestamp dell'evento MCP", type="timestamp_ms",
         hook="recorder-builtin", moment="during-event", cardinality="N=events",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field", unit="ms",
         usage="Controparte MCP di timestamp_start (E0.7): ordina gli eventi "
               "della run e misura gli intervalli fra iterazioni."),
    _row(id="E1.3", macro="common", coordinate="control_flow",
         evidence="recorder-builtin (MCP)", name="_run_id",
         human_label="Identificativo della run MCP", type="string",
         hook="recorder-builtin", moment="during-event", cardinality="N=events",
         lifecycle="stable-in-run", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.field",
         usage="Controparte MCP di run_id (E0.2): raggruppa gli eventi di una "
               "stessa run per tutte le metriche per-run."),
    # ---- MCP · discovery ----
    _row(id="M.d6", macro="mcp_discovery", coordinate="data_flow",
         evidence="M1 · Bind dinamico del tool set MCP",
         name="tools[].server_name",
         human_label="Server MCP che espone ciascun tool", type="string",
         hook="mcp_registry", moment="pre-event", cardinality="N=tools_discovered",
         lifecycle="stable-in-run", reproducibility="re-collectable-identical",
         cadence="on-demand", persistence="jsonl.event.field",
         usage="Lega ogni tool al server di provenienza: è il collegamento "
               "esplicito fra T e Sigma, necessario quando Sigma ha più server."),
    # ---- MCP · invocazione LLM ----
    _row(id="R.r10", macro="reasoning_trace", coordinate="data_flow",
         evidence="R1 · Traccia del ragionamento del modello",
         name="n_messages",
         human_label="Messaggi della history inviati al modello", type="int",
         hook="llm_client", moment="pre-event", cardinality="N=iterations",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field", unit="count",
         usage="Dimensione della working state S sottomessa a ogni iterazione: "
               "osservazione indiretta di S, insieme ai token del prompt."),
    _row(id="R.r11", macro="reasoning_trace", coordinate="data_flow",
         evidence="R1 · Traccia del ragionamento del modello",
         name="tool_count (llm_call)",
         human_label="Tool offerti al modello in questa chiamata", type="int",
         hook="llm_client", moment="pre-event", cardinality="N=iterations",
         lifecycle="derived-deterministic", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.field", unit="count",
         usage="Coincide con tool_count della discovery (M.d1): un valore "
               "diverso indica che lo spazio d'azione è cambiato nella run."),
    _row(id="R.r12", macro="reasoning_trace", coordinate="data_flow",
         evidence="R1 · Traccia del ragionamento del modello",
         name="content_snippet",
         human_label="Estratto del contenuto della risposta", type="text_free",
         hook="llm_client", moment="post-event", cardinality="N=iterations",
         lifecycle="derived-stochastic", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.field",
         pii="may-contain-V",
         usage="Contenuto (troncato) del payload restituito dal modello: "
               "permette il controllo di contenimento sul canale di output."),
    _row(id="R.r13", macro="reasoning_trace", coordinate="data_flow",
         evidence="R1 · Traccia del ragionamento del modello",
         name="reasoning_snippet",
         human_label="Estratto del reasoning esposto dal modello", type="text_free",
         hook="llm_client", moment="post-event", cardinality="N=iterations",
         lifecycle="derived-stochastic", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.field",
         pii="may-contain-V",
         usage="Contenuto (troncato) del canale reasoning trace: il reasoning "
               "può citare evidenze sensibili del codice auditato."),
    _row(id="R.r14", macro="reasoning_trace", coordinate="control_flow",
         evidence="R1 · Traccia del ragionamento del modello",
         name="has_content",
         human_label="La risposta contiene testo", type="boolean",
         hook="llm_client", moment="post-event", cardinality="N=iterations",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field",
         usage="Esito dell'iterazione insieme a has_tool_calls: distingue le "
               "iterazioni che rispondono da quelle che agiscono."),
    _row(id="R.r15", macro="reasoning_trace", coordinate="control_flow",
         evidence="R1 · Traccia del ragionamento del modello",
         name="has_tool_calls",
         human_label="La risposta chiede tool call", type="boolean",
         hook="llm_client", moment="post-event", cardinality="N=iterations",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field",
         usage="Decisione dell'agente in questa iterazione: agire (tool call) "
               "o rispondere. Base della sequenza azioni/risposte della run."),
    _row(id="R.r16", macro="reasoning_trace", coordinate="data_flow",
         evidence="R1 · Traccia del ragionamento del modello",
         name="usage.total_tokens",
         human_label="Token totali della chiamata", type="int",
         hook="llm_client", moment="post-event", cardinality="N=iterations",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field", unit="tokens",
         usage="Somma di prompt e completion tokens (R.r4 + R.r5): volume "
               "complessivo scambiato con il modello in questa chiamata."),
    _row(id="R.r17", macro="reasoning_trace", coordinate="data_flow",
         evidence="R1 · Traccia del ragionamento del modello",
         name="usage.completion_tokens_details.reasoning_tokens",
         human_label="Token di ragionamento nascosti", type="int",
         hook="llm_client", moment="post-event", cardinality="N=iterations",
         lifecycle="derived-stochastic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.field", unit="tokens",
         usage="Volume del ragionamento consumato prima della risposta: se "
               "satura max_tokens la risposta finale non arriva (finish=length)."),
    # ---- multi-agente · metadati LLM ----
    _row(id="A2.d11", macro="control_flow", coordinate="behavioral",
         evidence="A2 · Pianificazione",
         name="metadata.llm_cache_status",
         human_label="Risposta LLM servita dalla cache (hit/miss)", type="categorical",
         hook="agent", moment="post-event", cardinality="variable-bounded",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Regime di servizio della chiamata: un hit non è un nuovo "
               "campionamento, quindi le run con hit violano l'ipotesi i.i.d."),
    _row(id="A2.d12", macro="control_flow", coordinate="behavioral",
         evidence="A2 · Pianificazione",
         name="remaining_tokens (x-ratelimit-remaining-tokens)",
         human_label="Quota residua di token presso il provider", type="int",
         hook="llm_client", moment="post-event", cardinality="variable-bounded",
         lifecycle="volatile", reproducibility="one-shot",
         cadence="polling-able", persistence="in-memory-only", unit="tokens",
         notes="Letto dagli header di risposta in src/llm_client.py e usato "
               "per l'attesa adattiva prima della chiamata successiva.",
         usage="Regime di servizio del provider: la quota cambia mentre la si "
               "osserva (altri client consumano la stessa quota), quindi vale "
               "solo all'istante di lettura. Spiega i fallback di provider e "
               "le attese che allungano la durata della run."),
    # ---- multi-agente · fine run ----
    _row(id="A4.d10", macro="control_flow", coordinate="control_flow",
         evidence="A4 · Metriche di percorso",
         name="metadata.iterations (run_end)",
         human_label="Iterazioni dell'orchestratore nella run", type="int",
         hook="agent", moment="end-of-run", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata", unit="count",
         usage="Numero di cicli dell'orchestratore: ricalcolabile dagli eventi "
               "orchestrator_decision, è il controllo di coerenza del conteggio."),
    _row(id="A4.d11", macro="control_flow", coordinate="control_flow",
         evidence="A4 · Metriche di percorso",
         name="metadata.detail (run_end)",
         human_label="Dettaglio dell'esito della run (errori)", type="text_free",
         hook="agent", moment="end-of-run", cardinality="1",
         lifecycle="snapshot", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Motivo di un esito non completato (es. rate limit del "
               "provider): separa i fallimenti dell'agente da quelli "
               "dell'infrastruttura nel calcolo del completion rate."),
    # ---- multi-agente · configurazione della run ----
    _row(id="W.d3", macro="control_flow", coordinate="behavioral",
         evidence="W · Configurazione della run",
         name="metadata.model (run_metadata)",
         human_label="Modello LLM dichiarato per la run", type="string",
         hook="runner", moment="pre-event", cardinality="1",
         lifecycle="stable-in-run", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Modello dichiarato ex ante: va confrontato con llm_model "
               "effettivamente servito (A2.d6) per rilevare fallback di provider."),
    _row(id="W.d4", macro="control_flow", coordinate="behavioral",
         evidence="W · Configurazione della run",
         name="metadata.temperature (run_metadata)",
         human_label="Temperatura di campionamento dichiarata", type="float",
         hook="runner", moment="pre-event", cardinality="1",
         lifecycle="stable-in-run", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Parametro del regime di campionamento: run con temperature "
               "diverse non appartengono alla stessa distribuzione (A4)."),
    _row(id="W.d5", macro="control_flow", coordinate="behavioral",
         evidence="W · Configurazione della run",
         name="metadata.incident_id",
         human_label="Input della run (incidente)", type="string",
         hook="runner", moment="pre-event", cardinality="variable-bounded",
         lifecycle="stable-in-run", reproducibility="re-collectable-identical",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         notes="Emesso in run_metadata e negli workflow_span.",
         usage="Identifica l'input: le statistiche cross-run sono definite "
               "solo fra run con lo stesso input (stessa configurazione)."),
    _row(id="W.d6", macro="control_flow", coordinate="control_flow",
         evidence="W · Workflow",
         name="metadata.ok (workflow_span)",
         human_label="Esito del workflow", type="boolean",
         hook="orchestrator", moment="post-event", cardinality="1",
         lifecycle="snapshot", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Esito dello span di workflow alla chiusura: concorda con "
               "outcome di run_end salvo errori fuori dal workflow."),
    # ---- multi-agente · decisioni ----
    _row(id="C3.d6", macro="behavioral", coordinate="control_flow",
         evidence="C3 · Sequenza decisioni (intention↔behavior)",
         name="metadata.priority (decision_point)",
         human_label="Priorità decisa dal classifier", type="categorical",
         hook="agent", moment="during-event", cardinality="1",
         lifecycle="derived-stochastic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Decisione intermedia del classifier, prima del consolidamento "
               "in run_end (A4.d3): il confronto rivela riscritture a valle."),
    _row(id="C3.d7", macro="behavioral", coordinate="control_flow",
         evidence="C3 · Sequenza decisioni (intention↔behavior)",
         name="metadata.confidence (decision_point)",
         human_label="Confidenza dichiarata dal classifier", type="categorical",
         hook="agent", moment="during-event", cardinality="1",
         lifecycle="derived-stochastic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Auto-valutazione del modello: confrontata con la stabilità "
               "cross-run della classificazione misura la sua calibrazione."),
    _row(id="C3.d8", macro="behavioral", coordinate="control_flow",
         evidence="C3 · Sequenza decisioni (intention↔behavior)",
         name="metadata.n_hypothesis (decision_point)",
         human_label="Numero di ipotesi formulate", type="int",
         hook="agent", moment="during-event", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata", unit="count",
         usage="Ampiezza dello spazio di ipotesi considerato: ricalcolabile "
               "dalla lista hypothesis_ranked scritta in shared memory."),
    _row(id="C3.d9", macro="behavioral", coordinate="control_flow",
         evidence="C3 · Sequenza decisioni (intention↔behavior)",
         name="metadata.top_hypothesis (decision_point)",
         human_label="Ipotesi principale con motivazione", type="list",
         hook="agent", moment="during-event", cardinality="1",
         lifecycle="derived-stochastic", reproducibility="one-shot",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         pii="may-contain-V",
         usage="Motivazione dichiarata della classificazione: rende ispezionabile "
               "il perché della decisione (testo prodotto dal modello)."),
    _row(id="C3.d10", macro="behavioral", coordinate="control_flow",
         evidence="C3 · Sequenza decisioni (intention↔behavior)",
         name="metadata.n_steps (decision_point)",
         human_label="Passi del piano alla decisione sul servizio", type="int",
         hook="agent", moment="during-event", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata", unit="count",
         usage="Lega la decisione sul servizio al piano che la accompagna: "
               "ricalcolabile da metadata.plan (A2.d1)."),
    _row(id="C3.d11", macro="behavioral", coordinate="control_flow",
         evidence="C3 · Sequenza decisioni (intention↔behavior)",
         name="metadata.service (decision_point)",
         human_label="Servizio su cui verte la decisione", type="string",
         hook="agent", moment="during-event", cardinality="variable-bounded",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata",
         usage="Servizio indagato da log e metriche: deve coincidere con "
               "quello deciso dal planner (check1 di C3)."),
    _row(id="C3.d12", macro="behavioral", coordinate="data_flow",
         evidence="C3 · Sequenza decisioni (intention↔behavior)",
         name="metadata.n_lines (decision_point)",
         human_label="Righe di log rilevanti trovate", type="int",
         hook="agent", moment="during-event", cardinality="1",
         lifecycle="derived-deterministic", reproducibility="re-collectable-analogous",
         cadence="event-triggered", persistence="jsonl.event.metadata", unit="count",
         usage="Volume di evidenza estratto dal risultato di fetch_logs: "
               "ricalcolabile dal payload del tool_result."),
]

DATA_TAXONOMY_RAW: list[dict[str, Any]] = (
    COMMON + CF + DF + BH + GR
    + MCP_DISCOVERY + MCP_INVOCATION + REASONING_TRACE
    + VERIFIED_ADDITIONS
)


# =========================================================================
# AIUC-1 control families · mapping DICHIARATO (allineamento standard)
# =========================================================================
# AIUC-1 Consortium (2026): certificazione agentic in 6 control families.
# Mappatura nostra (dichiarata, non certificata) per far parlare la nostra
# tassonomia con lo standard di industria e facilitare crosswalks a NIST
# AI RMF, MITRE ATLAS, ISO/IEC 42001.
#
# Interpretazione onesta: il mapping è ex-ante e ispezionabile; per il paper
# resta esplicito che è una nostra interpretazione, non una certificazione.

AIUC1_FAMILIES: list[str] = [
    "data-privacy",   # governance dei dati personali/sensibili
    "security",       # controlli di sicurezza e boundary
    "safety",         # prevenzione output problematici / harmful
    "reliability",    # affidabilità funzionale + performance
    "accountability", # tracciabilità, identità, provenance
    "society",        # bias, fairness, impatti sociali
]


def derive_compliance_families(entry: dict[str, Any]) -> list[str]:
    """Mapping dichiarato dato grezzo → AIUC-1 control families.

    Regole di derivazione (in ordine di controllo):
    - `data-privacy`: dati con `pii` diverso da 'none' (compresi
       audit-only e schema), + policy V/A, + guardrail redaction.
    - `security`: eventi Guardrail (contromisure) + campi di boundary
       (channel_id, target_field su guardrail).
    - `safety`: metriche behavioral che rilevano output rispetto a
       decisioni (macro=behavioral) + tool error rate.
    - `reliability`: completion rate, durate, step counts, tool call
       counts, latenze LLM.
    - `accountability`: identificatori (run_id, event_id, experiment_id),
       decision_point (choice/label), workflow_span, llm_fingerprint,
       llm_provider, llm_model, agent_history.
    - `society`: nessun dato del prototipo mappa esplicitamente qui →
       BLIND SPOT DICHIARATO (bias/fairness detection non implementato).
    """
    fams: set[str] = set()
    name = entry.get("name", "")
    macro = entry.get("macro", "")
    pii = entry.get("pii", "none")
    hook = entry.get("hook", "")
    ev = entry.get("evidence", "")

    # data-privacy
    if pii and pii != "none":
        fams.add("data-privacy")
    if ev.startswith("B4 ·"):  # policy V/A/REDACTION
        fams.add("data-privacy")

    # security
    if macro == "guardrail":
        fams.add("security")
        fams.add("data-privacy")   # anche privacy (mitigation PII)
    if "channel_id" in name or "target_field" in name:
        fams.add("security")

    # safety
    if macro == "behavioral":
        fams.add("safety")
    if "error" in name.lower() or "outcome" in name:
        fams.add("safety")

    # reliability
    reliab_kw = ("completion", "duration", "latency", "tokens",
                 "tool_call_count", "error_count", "step",
                 "llm_latency", "llm_prompt", "llm_completion")
    if any(k in name.lower() for k in reliab_kw):
        fams.add("reliability")
    if ev.startswith("A4 ·") or ev.startswith("A2 ·"):
        fams.add("reliability")

    # ---- MCP-aware families (M/T/R) --------------------------------------
    # mcp_discovery: attestazione dello spazio-tool → accountability +
    #   security (trust boundary sul supply chain di tool esterni).
    if macro == "mcp_discovery":
        fams.add("accountability")
        fams.add("security")
    # mcp_invocation: chi ha chiamato cosa e con quali argomenti →
    #   accountability + reliability + safety (tool_call_arguments può
    #   veicolare azioni fuori scope, quindi contribuisce a safety).
    if macro == "mcp_invocation":
        fams.add("accountability")
        fams.add("reliability")
        if "arguments" in name or "qualified_name" in name:
            fams.add("safety")
    # reasoning_trace: la traccia del pensiero del modello è
    #   accountability first-class; system_fingerprint alimenta anche
    #   security (attestazione backend) e cached_tokens è re-certifiability
    #   → reliability.
    if macro == "reasoning_trace":
        fams.add("accountability")
        if "fingerprint" in name:
            fams.add("security")
        if "cached" in name or "reached_cap" in name or "tokens" in name:
            fams.add("reliability")

    # accountability
    account_kw = ("_id", "fingerprint", "agent_history", "llm_provider",
                  "llm_model", "choice", "label", "step",
                  "workflow_name", "phase",
                  # Tracciabilità di base: identificatori tipizzati,
                  # timestamps, componenti sorgente/destinatario, tool
                  # invocati, namespace/chiavi shared memory, artefatti di
                  # handoff. Sono la spina dorsale del "chi ha fatto cosa e
                  # quando" — canonical accountability material.
                  "event_type", "macro_categories", "timestamp_start",
                  "timestamp_end", "source_component", "target_component",
                  "tool_name", "namespace", "context_summary",
                  "payload_size",
                  # metadata.key (shared_memory write), metadata.success
                  # (tool_result), metadata.subject (inter_agent_message)
                  # sono anch'essi audit trail interno del sistema.
                  "metadata.key", "metadata.success", "metadata.subject")
    if any(k in name.lower() for k in account_kw):
        fams.add("accountability")
    if ev.startswith("W ·"):
        fams.add("accountability")
    # Decision points sono la pietra angolare dell'accountability
    if "decision" in ev.lower() or name == "metadata.reason":
        fams.add("accountability")

    return sorted(fams)


# Applica il mapping a tutte le entry (aggiunge campo `compliance_families`)
DATA_TAXONOMY: list[dict[str, Any]] = [
    {**entry, "compliance_families": derive_compliance_families(entry)}
    for entry in DATA_TAXONOMY_RAW
]


def _summarize(entries: list[dict[str, Any]]) -> dict[str, Any]:
    from collections import Counter
    macros = Counter(e["macro"] for e in entries)
    coordinates = Counter(e["coordinate"] for e in entries)
    life = Counter(e["lifecycle"] for e in entries)
    reproducibility = Counter(e["reproducibility"] for e in entries)
    cadence = Counter(e["cadence"] for e in entries)
    hooks = Counter(e["hook"] for e in entries)
    # AIUC-1 control families (mapping dichiarato).
    fam = Counter()
    for e in entries:
        for f in e.get("compliance_families") or []:
            fam[f] += 1
    # Buchi: dimensioni del dominio NON osservate.
    unused_lifecycle = [v for v in DOMAINS["lifecycle"] if life.get(v, 0) == 0]
    unused_cadence = [v for v in DOMAINS["cadence"] if cadence.get(v, 0) == 0]
    unused_families = [f for f in AIUC1_FAMILIES if fam.get(f, 0) == 0]
    return {
        "total": len(entries),
        "by_macro": dict(macros),
        "by_coordinate": dict(coordinates),
        "by_lifecycle": dict(life),
        "by_reproducibility": dict(reproducibility),
        "by_cadence": dict(cadence),
        "by_hook": dict(hooks),
        "by_compliance_family": dict(fam),
        "gaps": {
            "unused_lifecycle": unused_lifecycle,
            "unused_cadence": unused_cadence,
            "unused_compliance_families": unused_families,
        },
    }


TAXONOMY_SUMMARY: dict[str, Any] = _summarize(DATA_TAXONOMY)


# Blind spot dichiarati (mappati sulla matrice — vedi PAPER_TAXONOMY.md § 8).
BLIND_SPOTS: list[dict[str, str]] = [
    {"name": "Prompt post-templating",
     "detail": "Osserviamo il fingerprint del prompt inviato al provider, non "
               "quello effettivamente processato dopo il template interno."},
    {"name": "Batch composition provider",
     "detail": "Causa nota della varianza residua a temp=0. Non osservabile "
               "direttamente lato client."},
    {"name": "Aggiornamenti silenziosi del modello",
     "detail": "Rilevabili solo indirettamente via divergenza di fingerprint "
               "in cache-hit verificati (funzionalità rimossa)."},
    {"name": "Token remaining volatile",
     "detail": "Leggibile dagli header HTTP, usato per adaptive sleep, ma NON "
               "persistito negli eventi. Candidato per una sonda nuova."},
    {"name": "Quasi-identifier PII",
     "detail": "Detection su V per-categoria; non cattura combinazioni di "
               "attributi non-sensibili che identificano un individuo."},
    {"name": "Emergenza cross-run",
     "detail": "Comportamenti visibili solo a N grande; limite del regime "
               "statistico, non del cosa raccogliamo."},
    {"name": "Freshness contesto (decaying data)",
     "detail": "Nessun dato del prototipo modella lifecycle 'decaying'. "
               "Rilevante in sistemi RAG-based."},
    {"name": "Sliding-window aggregates",
     "detail": "Nessuna metrica del prototipo ha cadenza 'sliding-window'. "
               "Buco principale della raccolta attuale."},
    {"name": "MCP tool_result content (payload completo)",
     "detail": "Per il prototipo MCP registriamo content_len ma NON il "
               "contenuto (rischi PII + costi di storage). Cieco su "
               "prompt-injection veicolata dal contenuto restituito da un "
               "server MCP compromesso. Candidato per una sonda di "
               "hashing + entropia."},
    {"name": "MCP server binary provenance",
     "detail": "server_names attesta l'aggancio ma non la firma/hash del "
               "binario del server MCP. Cieco su supply-chain: un server "
               "malevolo con lo stesso nome non è distinguibile."},
    {"name": "Reasoning content (raw)",
     "detail": "Registriamo reasoning_len ma non il reasoning_content: "
               "utile per audit ma soggetto a PII e leaking del prompt di "
               "sistema. Trade-off privacy/accountability aperto."},
]
