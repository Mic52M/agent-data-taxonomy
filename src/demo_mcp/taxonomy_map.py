"""Map MCP event → raw data of the taxonomy.

Every event emitted by the ReAct loop (``agent.py``) carries N elementary
fields. The taxonomy (``src.instrumentation.data_taxonomy``) is the single
source of truth for their definition. Here the LINK between the two is
declared: which event persists which raw data.

The benefit is twofold:
  - the dashboard can filter events by taxonomic family;
  - the audit can rebuild, given an event, which certification
    attestations were produced at that moment.
"""
from __future__ import annotations

from typing import Any

# ---- Mapping event → ids of the raw data produced -----------------------
# NB: the ids must match those of ``data_taxonomy.py``.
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


# Envelope present in every MCP event (E1.*).
ENVELOPE_IDS: list[str] = ["E1.1", "E1.2", "E1.3"]


def annotate(event: dict[str, Any]) -> dict[str, Any]:
    """Return a COPY of the event with the ``taxonomy_ids`` field.

    If the event type is not mapped, the field is ``[]`` (explicit, not
    absent): useful in the dashboard to tell taxonomically covered
    events from 'free' ones.

    """
    out = dict(event)
    kind = event.get("kind", "")
    ids = EVENT_TO_TAXONOMY.get(kind, [])
    out["taxonomy_ids"] = (ENVELOPE_IDS + list(ids)) if ids else []
    return out
