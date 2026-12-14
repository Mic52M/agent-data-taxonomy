"""Check the AgentDojo catalogue against the persisted outputs, in both directions.

Usage:  python scripts/verify_agentdojo_catalogue.py <batch_dir> [<batch_dir> ...]

Direction 1 (catalogue -> data): every datum of the catalogue is looked up
in the events of the declared type, in AgentDojo's native logs or in the
manifest. Outcomes: found, not-exercised (the event type does not appear
in the given batches, e.g. guardrail without tool_filter), not-found
(error).

Direction 2 (data -> catalogue): every emitted field must be catalogued or
excluded by a declared rule:
- provider-empty: field that the server declares and never fills;
- harness: metadata of the experiment (manifest), not of the system.

Exits with code 1 if anything does not match.
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.case_agentdojo.catalogue import CATALOGUE  # noqa: E402

FLATTEN = {"usage"}  # dict whose content is made of distinct data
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
        if (b / "content.jsonl").exists():   # Phase 5 contents
            for line in (b / "content.jsonl").read_text().splitlines():
                c = json.loads(line)
                for k, v in c.items():
                    if k not in ("episode_id", "seq", "kind"):
                        fields[f"content:{c['kind']}"][k].append(v)
        if (b / "derived.jsonl").exists():   # data computed downstream (amendment 15)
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

    # ---- direction 1 --------------------------------------------------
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
    print(f"Batches: {len(batches)}; catalogue: {len(CATALOGUE)} data")
    print("Direction 1 (catalogue -> data):",
          {s: len(v) for s, v in counts.items()})
    for s in ("not-exercised", "not-found"):
        if counts[s]:
            print(f"  {s}: {counts[s]}")

    # ---- direction 2 --------------------------------------------------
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
    print(f"Direction 2 (data -> catalogue): {len(missing)} uncatalogued fields")
    for rule, names in excluded.items():
        print(f"  excluded by rule ({rule}): {len(set(names))} fields: {sorted(set(names))}")
    if missing:
        ok = False
        print("  UNCATALOGUED:", sorted(missing))

    print("RESULT:", "OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
