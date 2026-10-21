"""Ri-annota un ``events.jsonl`` con i ``taxonomy_ids`` correnti.

Serve per due casi:
  1. run vecchi persistiti prima dell'introduzione del mapping;
  2. aggiornamento del mapping ``EVENT_TO_TAXONOMY`` — basta ri-annotare
     i JSONL storici senza rilanciare l'agente.

Usage::

    python -m src.demo_mcp.reannotate_events experiments/mcp/<ts>/events.jsonl

Scrive accanto un file ``events.annotated.jsonl``.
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
