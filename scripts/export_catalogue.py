"""Export the two catalogues of raw data to CSV and Markdown.

Usage:  python scripts/export_catalogue.py [output_dir]
Default output: catalogue/ in the repository root.

- ``catalogue.{csv,md}``: the 127 raw data of the two instrumented
  prototypes (``src/instrumentation/data_taxonomy.py``);
- ``agentdojo_catalogue.{csv,md}``: the 121 raw data of the instrumented
  AgentDojo system (``src/case_agentdojo/catalogue.py``).

Each row carries the id, the coordinate, the eleven attributes, the
reserved flag (prototypes only) and the declared usage.
"""
from __future__ import annotations

import csv
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.case_agentdojo.catalogue import CATALOGUE as AGENTDOJO  # noqa: E402
from src.instrumentation.data_taxonomy import DATA_TAXONOMY  # noqa: E402

COLUMNS = ["id", "coordinate", "name", "type", "hook", "persistence", "unit",
           "moment", "cardinality", "cadence", "lifecycle", "reproducibility",
           "pii", "reserved", "usage"]
COORD = {"control_flow": "CF", "data_flow": "DF", "behavioral": "BH",
         "behavioural": "BH"}


def _cell(row: dict, col: str) -> str:
    v = row.get(col)
    if col == "coordinate":
        return COORD.get(v, str(v))
    if v is None:
        return "n/a" if col == "unit" else ""
    return " ".join(str(v).split())


def _export(entries: list[dict], out: Path, stem: str, title: str,
            columns: list[str]) -> int:
    rows = [{c: _cell(r, c) for c in columns} for r in entries]
    with open(out / f"{stem}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columns)
        w.writeheader()
        w.writerows(rows)

    shown = [c for c in columns if c != "usage"]
    lines = [f"# {title} ({len(rows)} entries)", ""]
    for attr in ("coordinate", "lifecycle", "reproducibility", "cadence"):
        cnt = Counter(r[attr] for r in rows)
        lines.append(f"- **{attr}**: " + ", ".join(f"{k} {v}" for k, v in cnt.most_common()))
    lines += ["", "| " + " | ".join(shown) + " |", "|" + "---|" * len(shown)]
    for r in rows:
        lines.append("| " + " | ".join(r[c].replace("|", "\\|") for c in shown) + " |")
    (out / f"{stem}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(rows)


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "catalogue"
    out.mkdir(parents=True, exist_ok=True)
    n1 = _export(DATA_TAXONOMY, out, "catalogue",
                 "Catalogue of raw data, instrumented prototypes", COLUMNS)
    n2 = _export(AGENTDOJO, out, "agentdojo_catalogue",
                 "Catalogue of raw data, instrumented AgentDojo",
                 [c for c in COLUMNS if c != "reserved"])
    print(f"exported {n1} + {n2} raw data to {out}")


if __name__ == "__main__":
    main()
