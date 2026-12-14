"""Accordo fra valutatori sul campione cieco (punto debole 3).

Uso:  python3 scripts/interrater_kappa.py <ratings_doc.json> [<ratings_doc.json> ...]
      python3 scripts/interrater_kappa.py --sample 2 <ratings_doc.json>   # secondo campione (emendamento 19)

Ogni file è un documento `ratings/<id>` della pagina di valutazione,
esportato con ArtifactData (campo `answers`: qid -> coordinate, lifecycle,
reproducibility, note). La chiave degli autori è
experiments/interrater/key_DO_NOT_SHARE.json. Per ogni attributo stampa
accordo grezzo, kappa di Cohen e i disaccordi; scrive il risultato in
experiments/interrater/agreement.json.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "experiments/interrater"
ATTRS = ("coordinate", "lifecycle", "reproducibility")


def cohen_kappa(a: list[str], b: list[str]) -> float | None:
    n = len(a)
    if n == 0:
        return None
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n ** 2
    return None if pe == 1 else round((po - pe) / (1 - pe), 3)


def main() -> None:
    args = sys.argv[1:]
    suffix = ""
    if args[:1] == ["--sample"]:
        suffix = "" if args[1] == "1" else args[1]
        args = args[2:]
    key = json.loads((DIR / f"key{suffix}_DO_NOT_SHARE.json").read_text())
    out = {}
    for f in args:
        doc = json.loads(Path(f).read_text())
        answers = doc.get("answers", doc)
        res = {"finished": doc.get("done"), "items_rated": 0}
        for attr in ATTRS:
            qs = [q for q in key if answers.get(q, {}).get(attr)]
            ours = [key[q][attr] for q in qs]
            theirs = [answers[q][attr] for q in qs]
            res[attr] = {
                "n": len(qs),
                "raw_agreement": round(sum(x == y for x, y in zip(ours, theirs)) / len(qs), 3) if qs else None,
                "kappa": cohen_kappa(ours, theirs),
                "disagreements": [{"qid": q, "id": key[q]["id"], "authors": key[q][attr],
                                   "rater": answers[q][attr], "note": answers[q].get("note", "")}
                                  for q in qs if key[q][attr] != answers[q][attr]],
            }
            res["items_rated"] = max(res["items_rated"], len(qs))
        out[Path(f).stem] = res
        print(f"== {Path(f).stem}  (finished: {res['finished']}, items: {res['items_rated']})")
        for attr in ATTRS:
            r = res[attr]
            print(f"  {attr:16s} n={r['n']:2d}  agreement={r['raw_agreement']}  kappa={r['kappa']}  "
                  f"disagreements={len(r['disagreements'])}")
    (DIR / f"agreement{suffix}.json").write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
