"""Esporta il catalogo dei dati grezzi (paper §5) in CSV e Markdown.

Uso:  python scripts/export_catalogue.py [cartella_output]
Default: catalogue/ nella radice del repository.
I campi esportati sono quelli del paper: id, coordinata, gli 11
attributi, il flag reserved e la usage dichiarata.
"""
from __future__ import annotations

import csv
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.instrumentation.data_taxonomy import DATA_TAXONOMY  # noqa: E402

COLUMNS = ["id", "coordinate", "name", "type", "hook", "persistence", "unit",
           "moment", "cardinality", "cadence", "lifecycle", "reproducibility",
           "pii", "reserved", "usage"]
COORD = {"control_flow": "CF", "data_flow": "DF", "behavioral": "BH"}


def _cell(row: dict, col: str) -> str:
    v = row.get(col)
    if col == "coordinate":
        return COORD[v]
    if v is None:
        return "n/a" if col == "unit" else ""
    return " ".join(str(v).split())


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "catalogue"
    out.mkdir(parents=True, exist_ok=True)
    rows = [{c: _cell(r, c) for c in COLUMNS} for r in DATA_TAXONOMY]

    with open(out / "catalogue.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)

    lines = [f"# Catalogue of raw data ({len(rows)} entries)", ""]
    for attr in ("coordinate", "lifecycle", "reproducibility", "cadence"):
        cnt = Counter(r[attr] for r in rows)
        lines.append(f"- **{attr}**: " + ", ".join(f"{k} {v}" for k, v in cnt.most_common()))
    lines += ["", "| " + " | ".join(COLUMNS[:-1]) + " |",
              "|" + "---|" * (len(COLUMNS) - 1)]
    for r in rows:
        lines.append("| " + " | ".join(r[c].replace("|", "\\|") for c in COLUMNS[:-1]) + " |")
    (out / "catalogue.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(rows)} dati esportati in {out}")


if __name__ == "__main__":
    main()
