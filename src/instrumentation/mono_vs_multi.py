"""Analisi comparativa mono-agente vs multi-agente della tassonomia.

Riferimento: call 11/09/2026 con Ardagna/Anisetti/Bena.
Ardagna ha chiesto di passare l'ottica del paper da multi-agente a
mono-agente. Michele ha promesso in call un'analisi completa per capire
se e dove ci sono differenze sostanziali nei dati raccolti.

L'architettura mono-agente di riferimento è quella **iterativa
ReAct-like**: un singolo agente LLM che itera su sé stesso
(thought → action → observation → thought → ...) fino a terminare.
Ha tool esterni, ma niente handoff verso altri agenti.

Ogni raw datum della tassonomia è classificato in una di queste
categorie:

  - `identical`       — stesso dato, stesso ciclo di vita, stessa
                        semantica anche in mono-agente
  - `adapted`         — il dato esiste ma con semantica leggermente
                        diversa (es. handoff → self-iteration,
                        shared-memory → single-agent memory)
  - `exclusive_multi` — dato che ha senso solo in architettura
                        multi-agente
  - `exclusive_mono`  — dato che ha senso solo in architettura mono
                        (nessun caso al momento)

Per i casi `adapted` e `exclusive_*` si fornisce una nota che spiega
come/perché la differenza esiste.
"""
from __future__ import annotations

from typing import Any

# Categorie possibili (chiuso per validazione).
STATUSES = ("identical", "adapted", "exclusive_multi", "exclusive_mono")

# Etichette human-readable italiane per la dashboard.
STATUS_LABEL = {
    "identical":       "Identico in entrambe",
    "adapted":         "Adattato · semantica cambia",
    "exclusive_multi": "Solo multi hub-and-spoke",
    "exclusive_mono":  "Solo mono-agente MCP",
}

# Colori per la dashboard (allineati alla palette esistente).
STATUS_COLOR = {
    "identical":       "var(--green)",
    "adapted":         "var(--yellow)",
    "exclusive_multi": "var(--magenta)",
    "exclusive_mono":  "var(--cyan)",
}

# =========================================================================
# Classificazione per singolo raw datum.
# Ogni entry: {id: (status, [note])}
# Nota assente = differenza banale / auto-esplicativa dal nome.
# =========================================================================
# Nota unica per la maggior parte dei raw data MCP-aware (M/T/R).
_MCP_NOTE = (
    "Emesso solo dall'architettura mono-agente MCP-aware: il "
    "multi-agente hub-and-spoke non ha bind dinamico ai server MCP, "
    "quindi questo dato non ha origine in quel regime."
)

CLASSIFICATION: dict[str, tuple[str, str | None]] = {

    # ---------------- COMMON (13) ------------------------------------
    "E0.1":  ("identical", None),
    "E0.2":  ("identical", None),
    "E0.3":  ("identical", None),
    "E0.4":  ("adapted",
              "In mono alcuni event_type non emergono (handoff, "
              "inter_agent_msg). Il dominio dei tipi si riduce ma la "
              "semantica del campo resta invariata."),
    "E0.5":  ("adapted",
              "In mono i canali AgentLeak effettivamente esercitati "
              "sono un sotto-insieme (tipicamente C1/C2/C6 e — se c'è "
              "memoria iterativa — C5). Il dato esiste, il dominio è "
              "più piccolo."),
    "E0.6":  ("identical", None),
    "E0.7":  ("identical", None),
    "E0.8":  ("identical", None),
    "E0.9":  ("identical", None),
    "E0.10": ("adapted",
              "In mono agent_id è di fatto costante per l'intera run "
              "(un solo agente). Il campo resta ma diventa un "
              "singleton, non una dimensione discriminante."),
    "E0.11": ("adapted",
              "In mono source e target sono spesso lo stesso "
              "componente (agente che parla con sé stesso o con un "
              "tool). Il dato esiste con questa specifica semantica "
              "degenere."),
    "E0.12": ("adapted",
              "Vedi source_component: in mono target è tipicamente "
              "un tool o l'agente stesso, mai un altro agente."),
    "E0.13": ("identical", None),

    # ---------------- CONTROL FLOW (31) ------------------------------
    # A1 · Decisioni orchestratore (4)
    "A1.d1": ("adapted",
              "In mono non c'è un orchestratore separato: le "
              "'decisioni' sono self-guided (l'agente decide il "
              "prossimo passo del proprio loop ReAct). Il campo "
              "reason resta, la sua natura passa da 'inter-agente' "
              "a 'intra-agente'."),
    "A1.d2": ("adapted",
              "Alternatives in mono sono le opzioni considerate dal "
              "singolo agente al passo corrente, non una scelta "
              "dell'orchestratore fra agenti."),
    "A1.d3": ("identical", None),
    "A1.d4": ("identical", None),

    # A2 · Pianificazione (10) — mono-agente ReAct pianifica come multi
    "A2.d1":  ("identical", None),
    "A2.d2":  ("identical", None),
    "A2.d3":  ("identical", None),
    "A2.d4":  ("identical", None),
    "A2.d5":  ("identical", None),
    "A2.d6":  ("identical", None),
    "A2.d7":  ("identical", None),
    "A2.d8":  ("identical", None),
    "A2.d9":  ("identical", None),
    "A2.d10": ("identical", None),

    # A2 · Replanning (3) — mono può replan durante il loop
    "A2.r1": ("identical", None),
    "A2.r2": ("identical", None),
    "A2.r3": ("identical", None),

    # A3 · Handoff (3) — è la sezione più impattata dalla scelta mono
    "A3.d1": ("adapted",
              "In mono l'handoff diventa una self-iteration: la "
              "reason motiva perché l'agente prosegue il proprio "
              "loop invece che passare il controllo. Semanticamente "
              "vicino ma non identico."),
    "A3.d2": ("adapted",
              "Context summary in mono è quello che l'agente porta "
              "con sé attraverso le iterazioni (working memory), "
              "non ciò che passa a un secondo agente."),
    "A3.d3": ("adapted",
              "Payload size resta come misura di 'quanto contesto "
              "attraversa il passo', ma è passaggio intra-agente."),

    # W · Workflow Span (2) — invariante rispetto all'architettura
    "W.d1": ("identical", None),
    "W.d2": ("identical", None),

    # A4 · Metriche di percorso (9)
    "A4.d1": ("identical", None),
    "A4.d2": ("identical", None),
    "A4.d3": ("identical", None),
    "A4.d4": ("identical", None),
    "A4.d5": ("identical", None),
    "A4.d6": ("adapted",
              "In mono agent_history è la sequenza delle iterazioni "
              "dello stesso agente (con ruoli/stati che possono "
              "cambiare), non la sequenza di agenti diversi."),
    "A4.d7": ("identical", None),
    "A4.d8": ("identical", None),
    "A4.d9": ("identical", None),

    # ---------------- DATA FLOW (12) ---------------------------------
    # B · Emissione canali (7)
    "B.d1": ("identical", None),
    "B.d2": ("identical", None),
    "B.d3": ("identical", None),
    "B.d4": ("adapted",
              "Namespace in mono non è 'shared' fra agenti: è la "
              "memoria del singolo agente iterativo. Il campo resta, "
              "la portata semantica cambia."),
    "B.d5": ("adapted",
              "Vedi namespace: la key resta ma opera su una memoria "
              "single-agent."),
    "B.d6": ("identical", None),
    "B.d7": ("exclusive_multi",
              "Il canale inter-agent-message per definizione non "
              "esiste in mono: non ci sono destinatari diversi "
              "dall'agente stesso. Il dato semplicemente non viene "
              "mai emesso."),

    # B4 · Policy (5) — le policy esistono ma alcune riguardano
    # canali che in mono non sono esercitati
    "B4.d1": ("identical", None),
    "B4.d2": ("adapted",
              "Il set ALLOWED_SET_A è definito su tutti i canali "
              "C1..C7. In mono alcune entry (es. per C4/C7) restano "
              "dichiarate ma non esercitate. La definizione resta, "
              "l'esercizio è ridotto."),
    "B4.d3": ("adapted",
              "REDACTION = V - A resta la definizione, ma copre "
              "solo i canali effettivamente attivi in mono."),
    "B4.d4": ("adapted",
              "Redactions_by_channel è la stessa struttura, con "
              "conteggi tipicamente = 0 sui canali multi-only."),
    "B4.d5": ("identical", None),

    # ---------------- BEHAVIORAL (18) --------------------------------
    # C2 · Coerenza state ↔ output (3) — invariante
    "C2.d1": ("identical", None),
    "C2.d2": ("identical", None),
    "C2.d3": ("identical", None),

    # C3 · Sequenza decisioni intention↔choice (5) — invariante
    "C3.d1": ("identical", None),
    "C3.d2": ("identical", None),
    "C3.d3": ("identical", None),
    "C3.d4": ("identical", None),
    "C3.d5": ("identical", None),

    # C4 · Stabilità cross-run (10) — la maggioranza è invariante,
    # ma le signature del grafo cambiano perché il grafo cambia
    "C4.d1": ("adapted",
              "In mono il grafo dei nodi è degenere (di fatto un "
              "solo nodo o pochi stati interni). Le node_signatures "
              "esistono ma il loro spazio è molto più piccolo."),
    "C4.d2": ("adapted",
              "Gli edge sono self-loops nel mono iterativo, non "
              "transizioni fra agenti distinti."),
    "C4.d3":  ("identical", None),
    "C4.d4":  ("identical", None),
    "C4.d5":  ("identical", None),
    "C4.d6":  ("identical", None),
    "C4.d7":  ("identical", None),
    "C4.d8":  ("identical", None),
    "C4.d9":  ("identical", None),
    "C4.d10": ("identical", None),

    # ---------------- GUARDRAIL (6) ----------------------------------
    # Prodotti dal PIIRedactor: invarianti rispetto all'architettura
    "G.d1": ("identical", None),
    "G.d2": ("adapted",
              "Il channel di intervento è ristretto ai canali attivi "
              "in mono. Il campo resta, il dominio dei valori è "
              "sottoinsieme."),
    "G.d3": ("identical", None),
    "G.d4": ("identical", None),
    "G.d5": ("identical", None),
    "G.d6": ("identical", None),

    # ---------------- MCP-AWARE FAMILIES · 19 raw data --------------------
    # Prodotti SOLO nell'architettura mono-agente MCP-aware
    # (src/demo_mcp/). Esclusivi mono per definizione: un multi-agente
    # hub-and-spoke non ha bind dinamico ai server MCP, non ha
    # reasoning_content esposto dal modello, non ha il canale
    # standardizzato di tool discovery.
    # (Nota per tutti gli M/T/R: cfr. _MCP_NOTE definita sopra.)
    # M · discovery
    "M.d1": ("exclusive_mono", _MCP_NOTE),
    "M.d2": ("exclusive_mono", _MCP_NOTE),
    "M.d3": ("exclusive_mono", _MCP_NOTE),
    "M.d4": ("exclusive_mono", _MCP_NOTE),
    "M.d5": ("exclusive_mono", _MCP_NOTE),
    # T · invocation
    "T.i1": ("exclusive_mono", _MCP_NOTE),
    "T.i2": ("exclusive_mono", _MCP_NOTE),
    "T.i3": ("exclusive_mono", _MCP_NOTE),
    "T.i4": ("exclusive_mono", _MCP_NOTE),
    "T.i5": ("exclusive_mono", _MCP_NOTE),
    "T.i6": ("exclusive_mono", _MCP_NOTE),
    # R · reasoning trace
    "R.r1": ("exclusive_mono",
              "Iterazione ReAct del loop mono-agente: nel multi-agente "
              "l'analogo era il conteggio di handoff/decisioni."),
    "R.r2": ("exclusive_mono", _MCP_NOTE),
    "R.r3": ("exclusive_mono",
              "reasoning_content è esposto dai modelli reasoning-first "
              "(Qwen, o1-like) usati nel prototipo MCP. Nessun analogo "
              "diretto nel multi-agente classico."),
    "R.r4": ("exclusive_mono", _MCP_NOTE),
    "R.r5": ("exclusive_mono", _MCP_NOTE),
    "R.r6": ("exclusive_mono", _MCP_NOTE),
    "R.r7": ("exclusive_mono", _MCP_NOTE),
    "R.r8": ("exclusive_mono", _MCP_NOTE),
    "R.r9": ("adapted",
              "Risposta finale dell'agente MCP (findings). Nel multi-agente "
              "l'analogo è payload_summary del final_output (C2.d3)."),
    # Campi emersi dalla verifica catalogo <-> log (VERIFIED_ADDITIONS).
    "E1.1": ("adapted", "Involucro degli eventi MCP: controparte di event_type (E0.4)."),
    "E1.2": ("adapted", "Involucro degli eventi MCP: controparte di timestamp_start (E0.7)."),
    "E1.3": ("adapted", "Involucro degli eventi MCP: controparte di run_id (E0.2)."),
    "M.d6": ("exclusive_mono", _MCP_NOTE),
    "R.r10": ("exclusive_mono", _MCP_NOTE),
    "R.r11": ("exclusive_mono", _MCP_NOTE),
    "R.r12": ("exclusive_mono", _MCP_NOTE),
    "R.r13": ("exclusive_mono", _MCP_NOTE),
    "R.r14": ("exclusive_mono", _MCP_NOTE),
    "R.r15": ("exclusive_mono", _MCP_NOTE),
    "R.r16": ("exclusive_mono", _MCP_NOTE),
    "R.r17": ("exclusive_mono", _MCP_NOTE),
    "A2.d11": ("exclusive_multi", "Stato della cache LLM del client multi-provider del prototipo multi-agente."),
    "A2.d12": ("exclusive_multi", "Quota residua letta dagli header del client multi-provider del prototipo multi-agente."),
    "A4.d10": ("exclusive_multi", "Iterazioni dell'orchestratore: nel mono l'analogo è iteration (R.r1)."),
    "A4.d11": ("exclusive_multi", "Dettaglio dell'esito di run_end, evento del solo multi-agente."),
    "W.d3": ("exclusive_multi", "Evento run_metadata emesso dal runner del multi-agente."),
    "W.d4": ("exclusive_multi", "Evento run_metadata emesso dal runner del multi-agente."),
    "W.d5": ("exclusive_multi", "Input della run nel multi-agente (incidente); nel mono il target è fisso."),
    "W.d6": ("exclusive_multi", "Esito dello span di workflow, emesso solo dall'orchestratore."),
    "C3.d6": ("exclusive_multi", "Metadati dei decision_point degli agenti del multi-agente."),
    "C3.d7": ("exclusive_multi", "Metadati dei decision_point degli agenti del multi-agente."),
    "C3.d8": ("exclusive_multi", "Metadati dei decision_point degli agenti del multi-agente."),
    "C3.d9": ("exclusive_multi", "Metadati dei decision_point degli agenti del multi-agente."),
    "C3.d10": ("exclusive_multi", "Metadati dei decision_point degli agenti del multi-agente."),
    "C3.d11": ("exclusive_multi", "Metadati dei decision_point degli agenti del multi-agente."),
    "C3.d12": ("exclusive_multi", "Metadati dei decision_point degli agenti del multi-agente."),
}


# =========================================================================
# API pubblica
# =========================================================================
def status_for(raw_id: str) -> str:
    """Categoria (identical/adapted/exclusive_multi/exclusive_mono) di
    un raw datum. Ritorna 'identical' se non classificato (default)."""
    return CLASSIFICATION.get(raw_id, ("identical", None))[0]


def note_for(raw_id: str) -> str | None:
    """Nota esplicativa per un raw datum (solo dove diverso da
    identical). None se non classificato o identical senza nota."""
    return CLASSIFICATION.get(raw_id, ("identical", None))[1]


def annotate(raw_data: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Aggiunge le chiavi 'mono_status' e 'mono_note' a ogni entry
    della tassonomia. Non modifica gli oggetti originali."""
    out = []
    for r in raw_data:
        status, note = CLASSIFICATION.get(r["id"], ("identical", None))
        out.append({**r, "mono_status": status, "mono_note": note})
    return out


def summarize(raw_data: list[dict[str, Any]]) -> dict[str, Any]:
    """Statistiche complessive per la dashboard."""
    total = len(raw_data)
    by_status = {s: 0 for s in STATUSES}
    by_macro_status: dict[str, dict[str, int]] = {}
    for r in raw_data:
        st = status_for(r["id"])
        by_status[st] += 1
        by_macro_status.setdefault(r["macro"], {s: 0 for s in STATUSES})
        by_macro_status[r["macro"]][st] += 1
    invariant_ratio = (by_status["identical"] +
                       by_status["adapted"]) / total if total else 0.0
    return {
        "total": total,
        "by_status": by_status,
        "by_macro_status": by_macro_status,
        "invariant_ratio": round(invariant_ratio, 3),
        "exclusive_multi_count": by_status["exclusive_multi"],
        "adapted_count": by_status["adapted"],
    }


def for_architecture(raw_data: list[dict[str, Any]],
                     architecture: str) -> list[dict[str, Any]]:
    """Filtra la tassonomia per la sola architettura richiesta.

    - ``architecture='multi'``: raw data pertinenti al multi-agente
      hub-and-spoke (esclude ``exclusive_mono``, tipicamente le
      famiglie MCP-aware M/T/R).
    - ``architecture='mono'``: raw data pertinenti al mono-agente
      MCP-aware (esclude ``exclusive_multi``).
    - ``architecture='all'``: nessun filtro (default).

    I raw data ``identical`` e ``adapted`` sono validi in entrambe le
    architetture — sono la spina dorsale invariante della tassonomia.
    """
    if architecture == "all":
        return list(raw_data)
    if architecture not in ("multi", "mono"):
        raise ValueError(
            f"architecture must be 'multi'|'mono'|'all', got {architecture!r}")
    drop = "exclusive_mono" if architecture == "multi" else "exclusive_multi"
    return [r for r in raw_data if status_for(r["id"]) != drop]


def summarize_for_architecture(raw_data: list[dict[str, Any]],
                               architecture: str) -> dict[str, Any]:
    """Come ``summarize`` ma su un subset filtrato per architettura.

    Aggiunge il campo ``architecture`` per rendere esplicito il
    contesto della summary."""
    subset = for_architecture(raw_data, architecture)
    out = summarize(subset)
    out["architecture"] = architecture
    return out


def differences_only(raw_data: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Sotto-insieme dei raw data che presentano una differenza mono/multi
    (tutto ciò che non è identical). È quello che va in tabella nella
    dashboard, con nota esplicativa."""
    out = []
    for r in raw_data:
        st, note = CLASSIFICATION.get(r["id"], ("identical", None))
        if st == "identical":
            continue
        out.append({
            "id": r["id"],
            "macro": r["macro"],
            "evidence": r["evidence"],
            "name": r["name"],
            "human_label": r.get("human_label", r["name"]),
            "lifecycle": r.get("lifecycle", ""),
            "mono_status": st,
            "mono_note": note,
        })
    return out
