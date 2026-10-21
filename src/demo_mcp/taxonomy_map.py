"""Mappa evento MCP → raw data della tassonomia.

Ogni evento emesso dal ReAct loop (``agent.py``) porta con sé N campi
elementari. La tassonomia (``src.instrumentation.data_taxonomy``) è
la fonte unica di verità per la loro definizione. Qui dichiariamo il
LEGAME fra i due mondi: quale evento persiste quali raw data.

Il vantaggio è duplice:
  - la dashboard può filtrare gli eventi per famiglia tassonomica;
  - l'audit può ricostruire, dato un evento, quali attestazioni di
    certificazione sono state prodotte in quel momento.
"""
from __future__ import annotations

from typing import Any

# ---- Mapping evento → ids dei raw data prodotti --------------------------
# NB: gli id devono coincidere con quelli di ``data_taxonomy.py``.
EVENT_TO_TAXONOMY: dict[str, list[str]] = {
    "tools_discovered": [
        "M.d1",  # tool_count
        "M.d2",  # server_names
        "M.d3",  # tools[].qualified_name
        "M.d4",  # tools[].original_name
        "M.d5",  # tools[].discovered_at_ms
        "M.d6",  # tools[].server_name
    ],
    "llm_call": [
        "R.r1",  # iteration
        "R.r10",  # n_messages
        "R.r11",  # tool_count (llm_call)
    ],
    "llm_response": [
        "R.r1",  # iteration
        "R.r2",  # finish_reason
        "R.r3",  # reasoning_len
        "R.r4",  # usage.prompt_tokens
        "R.r5",  # usage.completion_tokens
        "R.r6",  # usage.prompt_tokens_details.cached_tokens
        "R.r7",  # system_fingerprint
        "R.r12",  # content_snippet
        "R.r13",  # reasoning_snippet
        "R.r14",  # has_content
        "R.r15",  # has_tool_calls
        "R.r16",  # usage.total_tokens
        "R.r17",  # usage.completion_tokens_details.reasoning_tokens
    ],
    "tool_invoke": [
        "R.r1",  # iteration
        "T.i1",  # tool_call_id
        "T.i2",  # qualified_name
        "T.i3",  # arguments
    ],
    "tool_result": [
        "R.r1",  # iteration
        "T.i1",  # tool_call_id
        "T.i2",  # qualified_name
        "T.i4",  # ok
        "T.i5",  # content_len
        "T.i6",  # elapsed_ms
    ],
    "final": [
        "R.r1",  # iteration
        "R.r2",  # finish_reason
        "R.r8",  # reached_cap
    ],
}


# Involucro presente in ogni evento MCP (E1.*).
ENVELOPE_IDS: list[str] = ["E1.1", "E1.2", "E1.3"]


def annotate(event: dict[str, Any]) -> dict[str, Any]:
    """Ritorna una COPIA dell'evento con il campo ``taxonomy_ids``.

    Se il tipo di evento non è mappato, il campo è ``[]`` (esplicito,
    non assente): utile in dashboard per distinguere eventi
    tassonomicamente coperti da eventi 'liberi'.
    """
    out = dict(event)
    kind = event.get("kind", "")
    ids = EVENT_TO_TAXONOMY.get(kind, [])
    out["taxonomy_ids"] = (ENVELOPE_IDS + list(ids)) if ids else []
    return out
