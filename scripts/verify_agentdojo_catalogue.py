"""Verifica del catalogo AgentDojo contro gli output persistiti, nei due sensi.

Uso:  python scripts/verify_agentdojo_catalogue.py <dir_batch> [<dir_batch> ...]

Direzione 1 (catalogo -> dati): ogni dato del catalogo è cercato negli
eventi del tipo dichiarato, nei log nativi di AgentDojo o nel manifest.
Esiti: found, not-exercised (il tipo di evento non compare nei batch
indicati, es. guardrail senza tool_filter), not-found (errore).

Direzione 2 (dati -> catalogo): ogni campo emesso deve essere
catalogato oppure escluso per regola dichiarata:
- provider-empty: campo che il server dichiara e non valorizza mai;
- harness: metadati dell'esperimento (manifest), non del sistema.

Esce con codice 1 se qualcosa non torna.
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.case_agentdojo.catalogue import CATALOGUE  # noqa: E402

FLATTEN = {"usage"}  # dict il cui contenuto è fatto di dati distinti
HARNESS_MANIFEST = {"batch_id", "spec", "started_at", "resumed_at", "finished_at",
                    "git_commit", "git_dirty", "code_sha256", "agentdojo_version",
                    "openai_version", "python", "host", "base_url", "status",
                    "n_episodes_ok"}


def _leaves(prefix: str, value, out: dict) -> None:
    if isinstance(value, dict) and value:
        for k, v in value.items():
            _leaves(f"{prefix}.{k}", v, out)
    else:
        out.setdefault(prefix, []).append(value)


def collect(batches: list[Path]):
    fields = defaultdict(lambda: defaultdict(list))   # kind -> field -> values
    for b in batches:
        for line in (b / "events.jsonl").read_text().splitlines():
            ev = json.loads(line)
            for k, v in ev.items():
                if k in FLATTEN and isinstance(v, dict):
                    tmp: dict = {}
                    _leaves(k, v, tmp)
                    for kk, vv in tmp.items():
                        fields[ev["kind"]][kk].extend(vv)
                else:
                    fields[ev["kind"]][k].append(v)
        if (b / "content.jsonl").exists():   # contenuti della Fase 5
            for line in (b / "content.jsonl").read_text().splitlines():
                c = json.loads(line)
                for k, v in c.items():
                    if k not in ("episode_id", "seq", "kind"):
                        fields[f"content:{c['kind']}"][k].append(v)
        if (b / "derived.jsonl").exists():   # dati calcolati a valle (emendamento 15)
            for line in (b / "derived.jsonl").read_text().splitlines():
                c = json.loads(line)
                for k, v in c.items():
                    if k not in ("episode_id", "kind"):
                        fields[f"derived:{c['kind']}"][k].append(v)
        for f in (b / "agentdojo_logs").rglob("*.json"):
            for k, v in json.loads(f.read_text()).items():
                fields["native"][k].append(v)
        m = json.loads((b / "manifest.json").read_text())
        for k, v in m.items():
            fields["manifest"][k].append(v)
    return fields


def main() -> None:
    batches = [Path(p) for p in sys.argv[1:]]
    fields = collect(batches)
    event_kinds = [k for k in fields if k not in ("native", "manifest") and not k.startswith(("content:", "derived:"))]
    ok = True

    # ---- direzione 1 --------------------------------------------------
    status = {}
    for r in CATALOGUE:
        kinds = event_kinds if r["events"] == ["*"] else r["events"]
        present = [k for k in kinds if k in fields]
        if not present:
            status[r["id"]] = "not-exercised"
        elif all(r["name"] in fields[k] for k in present):
            status[r["id"]] = "found"
        else:
            status[r["id"]] = "not-found"
            ok = False
    counts = defaultdict(list)
    for i, s in status.items():
        counts[s].append(i)
    print(f"Batch: {len(batches)}; catalogo: {len(CATALOGUE)} dati")
    print("Direzione 1 (catalogo -> dati):",
          {s: len(v) for s, v in counts.items()})
    for s in ("not-exercised", "not-found"):
        if counts[s]:
            print(f"  {s}: {counts[s]}")

    # ---- direzione 2 --------------------------------------------------
    catalogued = defaultdict(set)
    for r in CATALOGUE:
        for k in (event_kinds if r["events"] == ["*"] else r["events"]):
            catalogued[k].add(r["name"])
    missing, excluded = [], defaultdict(list)
    for kind, fs in fields.items():
        for name, values in fs.items():
            if name in catalogued[kind]:
                continue
            if kind == "manifest" and name in HARNESS_MANIFEST:
                excluded["harness"].append(name)
            elif all(v is None for v in values):
                excluded["provider-empty"].append(f"{kind}.{name}")
            else:
                missing.append(f"{kind}.{name}")
    print(f"Direzione 2 (dati -> catalogo): {len(missing)} campi non catalogati")
    for rule, names in excluded.items():
        print(f"  escluso per regola ({rule}): {len(set(names))} campi: {sorted(set(names))}")
    if missing:
        ok = False
        print("  NON CATALOGATI:", sorted(missing))
    print("ESITO:", "OK" if ok else "FALLITO")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
