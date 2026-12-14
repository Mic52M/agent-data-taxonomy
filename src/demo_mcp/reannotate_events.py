"""Re-annotate an ``events.jsonl`` with the current ``taxonomy_ids``.

Used in two cases:
  1. old runs persisted before the mapping was introduced;
  2. update of the ``EVENT_TO_TAXONOMY`` mapping — the archived JSONL
     files are re-annotated without re-running the agent.

Usage::

    python -m src.demo_mcp.reannotate_events experiments/mcp/<ts>/events.jsonl

Writes an ``events.annotated.jsonl`` file next to it.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from .taxonomy_map import annotate


def main() -> None:
    if len(sys.argv) < 2:
        print("usage: reannotate_events.py <events.jsonl>", file=sys.stderr)
        sys.exit(2)
    src = Path(sys.argv[1])
    dst = src.with_name(src.stem + ".annotated.jsonl")
    n = 0
    coverage = 0
    with src.open("r", encoding="utf-8") as fin, \
         dst.open("w", encoding="utf-8") as fout:
        for line in fin:
            line = line.strip()
            if not line:
                continue
            ev = json.loads(line)
            ann = annotate(ev)
            if ann["taxonomy_ids"]:
                coverage += 1
            fout.write(json.dumps(ann, ensure_ascii=False) + "\n")
            n += 1
    print(f"annotated {n} events ({coverage} with taxonomy_ids > 0)")
    print(f"written: {dst}")


if __name__ == "__main__":
    main()
