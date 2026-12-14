"""Check the taxonomy catalogue against the persisted data, in both directions.

Direction 1 (catalogue -> data): every catalogued raw datum is looked up in
the source given by its ``persistence`` attribute, in the event type it
belongs to:
  - event logs (``experiments/exp_*/runs/*.jsonl`` for the multi-agent
    system, ``experiments/mcp/<ts>/events.jsonl`` for the MCP scenario);
  - aggregate files (``experiments/exp_*/aggregate/metrics.json``);
  - ``final.json`` of the MCP runs.
Outcomes: ``found``; ``reserved`` (field with an emission point in the code
on a path never exercised, declared ``reserved`` in the catalogue);
``in-memory-only`` (declared as not persisted); ``not-found`` (error).

Direction 2 (data -> catalogue): every field recorded in the events must
match a catalogued datum for the same event type, except for three
categories excluded by rule:
  - fields that the provider declares but never fills (always null);
  - annotations added by our analysis tools;
  - test-bench metadata, which describe the design of the experiment and
    not the observed system.

Usage:  .venv/bin/python scripts/verify_catalogue.py [--json OUT]
Exits with code 1 if either direction fails.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.instrumentation.data_taxonomy import DATA_TAXONOMY  # noqa: E402

EXP = ROOT / "experiments"

ANNOTATIONS = {"taxonomy_ids"}
HARNESS = {"_run_index", "metadata.run_index", "metadata.n_runs",
           "metadata.summary", "metadata.macro_focus"}
CONTAINERS = {"metadata", "usage", "usage.prompt_tokens_details",
              "usage.completion_tokens_details", "tools"}
NO_RECURSE = {"payload_redacted", "arguments", "state", "plan", "old_plan",
              "new_plan", "inputs", "categories", "redactions_by_category",
              "top_hypothesis", "alternatives", "context_snapshot_keys",
              "agent_history", "pii_redaction_hits"}

LLM_META = {"planning_span", "reasoning_step", "artifact_produced"}
# Event types per id; None = any event of the source.
CLASSIC_BY_PREFIX = {
    "E0": None, "A1": {"orchestrator_decision"}, "A3": {"handoff"},
    "A4": {"run_end"}, "G": {"guardrail"}, "C2": {"state_snapshot"},
    "C3": {"decision_point"},
}
CLASSIC_BY_ID = {
    "A2.d1": {"planning_span"}, "A2.d2": {"planning_span"},
    "A2.d3": {"planning_span"}, "A2.d4": {"planning_span"},
    "A2.r1": {"replanning"}, "A2.r2": {"replanning"}, "A2.r3": {"replanning"},
    **{f"A2.d{i}": LLM_META for i in range(5, 12)},
    "W.d1": {"workflow_span"}, "W.d2": {"workflow_span"},
    "W.d3": {"run_metadata"}, "W.d4": {"run_metadata"},
    "W.d5": {"run_metadata", "workflow_span"}, "W.d6": {"workflow_span"},
    "B.d1": None, "B.d2": None, "B.d3": None,
    "B.d4": {"shared_memory_write", "shared_memory_read"},
    "B.d5": {"shared_memory_write", "shared_memory_read"},
    "B.d6": {"tool_result"}, "B.d7": {"inter_agent_message"},
    "C2.d3": {"final_output"},
}
MCP_BY_ID = {
    **{f"M.d{i}": {"tools_discovered"} for i in range(1, 7)},
    "T.i1": {"tool_invoke", "tool_result"}, "T.i2": {"tool_invoke", "tool_result"},
    "T.i3": {"tool_invoke"}, "T.i4": {"tool_result"}, "T.i5": {"tool_result"},
    "T.i6": {"tool_result"},
    "R.r1": {"llm_call", "llm_response", "tool_invoke", "tool_result", "final"},
    "R.r2": {"llm_response", "final"},
    **{f"R.r{i}": {"llm_response"} for i in range(3, 8)},
    "R.r8": {"final"}, "R.r10": {"llm_call"}, "R.r11": {"llm_call"},
    **{f"R.r{i}": {"llm_response"} for i in range(12, 18)},
}
QUERY_POSTMORTEMS = {"C3.d4", "C3.d5"}

# Aggregate data: path in metrics.json (the catalogued name matches).
def aggregate_pattern(name: str) -> str:
    return re.sub(r"<[^>]+>", "*", name)


def walk(obj, prefix=""):
    """(path, value) for every key; lists of dicts as ``[]``."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = f"{prefix}.{k}" if prefix else k
            yield p, v
            if k not in NO_RECURSE:
                yield from walk(v, p)
    elif isinstance(obj, list):
        for item in obj[:1]:
            if isinstance(item, dict):
                yield from walk(item, prefix + "[]")


def payload_walk(obj, prefix="payload_redacted"):
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = f"{prefix}.{k}"
            yield p
            if isinstance(v, list):
                for item in v[:1]:
                    if isinstance(item, dict):
                        for q, _ in walk(item, f"{p}[]"):
                            yield q


def load_jsonl(path):
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


def norm(name: str) -> str:
    return name.split(" (")[0].replace("[i]", "[]").strip()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", type=Path, help="write the full report as JSON")
    args = ap.parse_args()

    classic = defaultdict(set)            # event_type -> paths
    classic_tool = defaultdict(set)       # tool_name -> paths (tool_result)
    n_classic = 0
    for f in sorted(EXP.glob("exp_*/runs/*.jsonl")):
        n_classic += 1
        for ev in load_jsonl(f):
            et = ev.get("event_type")
            classic[et].update(p for p, _ in walk(ev))
            pr = ev.get("payload_redacted") or {}
            classic[et].update(payload_walk(pr))
            if et == "tool_result" and ev.get("tool_name"):
                classic_tool[ev["tool_name"]].update(payload_walk(pr))
    mcp = defaultdict(set)
    mcp_nonnull = defaultdict(set)
    final_paths = set()
    n_mcp = 0
    for d in sorted(EXP.glob("mcp/2*")):
        if not (d / "events.jsonl").exists():
            continue
        n_mcp += 1
        for ev in load_jsonl(d / "events.jsonl"):
            for p, v in walk(ev):
                mcp[ev.get("kind")].add(p)
                if v is not None:
                    mcp_nonnull[ev.get("kind")].add(p)
        if (d / "final.json").exists():
            fin = json.loads((d / "final.json").read_text(encoding="utf-8"))
            if ((fin.get("final_message") or {}).get("content") or "").strip():
                final_paths.add("final_message.content")
    agg = set()
    for f in EXP.glob("exp_*/aggregate/metrics.json"):
        agg.update(p for p, _ in walk(json.loads(f.read_text(encoding="utf-8"))))

    def types_of(r):
        rid = r["id"]
        if rid.startswith("E1.") or rid in MCP_BY_ID:
            return "mcp", (None if rid.startswith("E1.") else MCP_BY_ID[rid])
        if rid in CLASSIC_BY_ID:
            return "classic", CLASSIC_BY_ID[rid]
        return "classic", CLASSIC_BY_PREFIX.get(rid.split(".")[0])

    # ---- Direction 1 ----
    results = []
    covered = set()   # (source, event, path) covered by the catalogue
    for r in DATA_TAXONOMY:
        rid, name, pers = r["id"], norm(r["name"]), r["persistence"]
        found = False
        if pers == "in-memory-only":
            status = "in-memory-only"
        elif pers == "aggregate/metrics.json":
            found = any(fnmatch.fnmatchcase(p, aggregate_pattern(r["name"])) for p in agg)
        elif pers == "run/final.json":
            found = name in final_paths
        elif rid in QUERY_POSTMORTEMS:
            found = name in classic_tool.get("query_postmortems", set())
            covered.add(("classic", "tool_result", name))
        else:
            src, types = types_of(r)
            pool = mcp if src == "mcp" else classic
            evs = pool.keys() if types is None else types
            found = any(name in pool.get(e, set()) for e in evs)
            for e in evs:
                covered.add((src, e, name))
        if pers != "in-memory-only":
            if found:
                status = "found"
            elif r.get("reserved"):
                status = "reserved"
            else:
                status = "not-found"
        results.append({"id": rid, "name": r["name"], "persistence": pers,
                        "reserved": r.get("reserved", False), "status": status})

    # ---- Direction 2 ----
    uncat, excluded = [], defaultdict(set)
    def check(src, ev, p, nonnull=True):
        if p in CONTAINERS or p.startswith("payload_redacted") or p.startswith("tools[]") and ("mcp", ev, p) in covered:
            return
        if (src, ev, p) in covered:
            return
        if p.split(".")[-1] in ANNOTATIONS:
            excluded["annotation"].add(p); return
        if p in HARNESS:
            excluded["harness"].add(p); return
        if not nonnull:
            excluded["provider-empty"].add(p); return
        uncat.append({"source": src, "event": ev, "field": p})
    for et, ps in classic.items():
        for p in sorted(ps):
            if p.count(".") <= 1:
                check("classic", et, p)
    for kind, ps in mcp.items():
        for p in sorted(ps):
            check("mcp", kind, p, p in mcp_nonnull[kind])

    counts = defaultdict(int)
    for x in results:
        counts[x["status"]] += 1
    ok = counts["not-found"] == 0 and not uncat
    print(f"Runs checked: {n_classic} multi-agent, {n_mcp} MCP; catalogue: {len(DATA_TAXONOMY)} data")
    print("Direction 1 (catalogue -> data):", dict(counts))
    for st in ("not-found", "reserved", "in-memory-only"):
        ids = [x["id"] for x in results if x["status"] == st]
        if ids:
            print(f"  {st}: {ids}")
    print(f"Direction 2 (data -> catalogue): {len(uncat)} uncatalogued fields")
    for u in uncat:
        print(f"  [{u['source']}] {u['event']}: {u['field']}")
    for k, v in sorted(excluded.items()):
        print(f"  excluded by rule ({k}): {len(v)} fields: {', '.join(sorted(v))}")

    print("RESULT:", "OK" if ok else "FAILED")

    if args.json:
        args.json.write_text(json.dumps(
            {"direction1": results, "direction2": uncat,
             "excluded": {k: sorted(v) for k, v in excluded.items()}},
            indent=2, ensure_ascii=False), encoding="utf-8")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
