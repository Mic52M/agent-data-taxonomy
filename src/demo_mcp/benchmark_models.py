"""Comparative benchmark: old 8B (archived runs) vs new 27B (fresh runs).

Non lancia niente sul vecchio backend (che è offline): riusa i dati
persistiti in ``experiments/mcp/`` e li confronta con nuove esecuzioni
sul backend corrente configurato in ``config.py``.

Metriche riportate per ciascun modello:
  - correctness  : recall / precision / F1 contro la ground truth
  - efficiency   : n. iterazioni ReAct per run
  - throughput   : durata media di una run (elapsed tool + wall clock)
  - reasoning    : lunghezza totale del reasoning_content per run

Le run del 27B vengono lanciate una alla volta, con log a schermo.
Uso::

    python -m src.demo_mcp.benchmark_models --new-runs 3

Il risultato viene stampato come tabella comparativa e salvato in
``experiments/mcp/_benchmark_<ts>.json``.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import statistics
import time
from pathlib import Path

from .agent import run_agent
from .config import QWEN_MODEL
from .mcp_bridge import ManagedServer, MCPToolRegistry
from .scenarios.security_audit.prompt import build_messages
from .scenarios.security_audit.score import score_message


REPO_ROOT = Path(__file__).resolve().parents[2]
EXP_ROOT = REPO_ROOT / "experiments" / "mcp"
TARGET_ROOT = REPO_ROOT / "src/demo_mcp/scenarios/security_audit/target"


# ---------------------------------------------------------------------------
# Archive scan (old model baseline)
# ---------------------------------------------------------------------------
def _events_stats(events: list[dict]) -> dict:
    """Extract per-run stats from an events.jsonl content."""
    iters = 0
    tool_calls = 0
    reasoning_len = 0
    total_elapsed_ms = 0
    finish_reasons: list[str] = []
    for ev in events:
        k = ev.get("kind")
        if k == "llm_call":
            iters = max(iters, ev.get("iteration") or 0)
        elif k == "llm_response":
            reasoning_len += ev.get("reasoning_len") or 0
            fr = ev.get("finish_reason")
            if fr:
                finish_reasons.append(fr)
        elif k == "tool_invoke":
            tool_calls += 1
        elif k == "tool_result":
            total_elapsed_ms += ev.get("elapsed_ms") or 0
    return {
        "iterations": iters,
        "tool_calls": tool_calls,
        "reasoning_len": reasoning_len,
        "tool_elapsed_ms": total_elapsed_ms,
        "finish_reasons": finish_reasons,
    }


def _load_run(run_dir: Path) -> dict | None:
    events_p = run_dir / "events.jsonl"
    final_p = run_dir / "final.json"
    if not events_p.exists() or not final_p.exists():
        return None
    try:
        events = [json.loads(l) for l in events_p.read_text().splitlines() if l.strip()]
        final = json.loads(final_p.read_text())
    except Exception:
        return None
    if not final.get("final_message"):
        return None
    stats = _events_stats(events)
    try:
        sc = score_message(final.get("final_message"))
    except Exception:
        sc = {"ok": False}
    return {
        "id": run_dir.name,
        "iterations": final.get("iterations") or stats["iterations"],
        "reached_cap": final.get("reached_cap"),
        "tool_calls": stats["tool_calls"],
        "reasoning_len": stats["reasoning_len"],
        "tool_elapsed_ms": stats["tool_elapsed_ms"],
        "finish_reasons": stats["finish_reasons"],
        "score": sc,
    }


def scan_archive(new_runs_ids: set[str]) -> list[dict]:
    """Return all archived runs that predate the new-model batch."""
    out: list[dict] = []
    for d in sorted(EXP_ROOT.iterdir()):
        if not d.is_dir() or d.name.startswith("_") or d.name in new_runs_ids:
            continue
        r = _load_run(d)
        if r and r["score"].get("ok"):
            out.append(r)
    return out


# ---------------------------------------------------------------------------
# Fresh runs on the current backend (new model)
# ---------------------------------------------------------------------------
async def _one_run(index: int, total: int) -> dict:
    ts = time.strftime("%Y%m%d_%H%M%S")
    out_dir = EXP_ROOT / ts
    out_dir.mkdir(parents=True, exist_ok=True)
    events_fh = (out_dir / "events.jsonl").open("w", encoding="utf-8")
    events: list[dict] = []

    def sink(ev: dict) -> None:
        events.append(ev)
        events_fh.write(json.dumps(ev, ensure_ascii=False) + "\n")
        events_fh.flush()

    print(f"  [{index+1}/{total}] run {ts} … ", end="", flush=True)
    t0 = time.time()
    servers = [ManagedServer(
        name="fs", command="npx",
        args=["-y", "@modelcontextprotocol/server-filesystem", str(TARGET_ROOT)])]
    async with MCPToolRegistry(servers) as registry:
        messages = build_messages(target_root=str(TARGET_ROOT))
        result = await run_agent(messages, registry, sink=sink)
    wall_ms = int((time.time() - t0) * 1000)
    events_fh.close()

    (out_dir / "final.json").write_text(json.dumps({
        "final_message": result.final_message,
        "iterations": result.iterations,
        "reached_cap": result.reached_cap,
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    stats = _events_stats(events)
    sc = score_message(result.final_message)
    print(f"iter={result.iterations} calls={stats['tool_calls']} "
          f"wall={wall_ms/1000:.1f}s F1={sc.get('f1')}")
    return {
        "id": ts,
        "iterations": result.iterations,
        "reached_cap": result.reached_cap,
        "tool_calls": stats["tool_calls"],
        "reasoning_len": stats["reasoning_len"],
        "tool_elapsed_ms": stats["tool_elapsed_ms"],
        "wall_ms": wall_ms,
        "finish_reasons": stats["finish_reasons"],
        "score": sc,
    }


async def run_new_batch(n: int) -> list[dict]:
    print(f"\nLaunching {n} fresh run(s) on backend model '{QWEN_MODEL}':")
    out = []
    for i in range(n):
        out.append(await _one_run(i, n))
    return out


# ---------------------------------------------------------------------------
# Summary + printing
# ---------------------------------------------------------------------------
def _agg(runs: list[dict]) -> dict:
    if not runs:
        return {"n": 0}
    def m(k, cast=float):
        vals = [cast(r[k]) for r in runs if r.get(k) is not None]
        if not vals:
            return {"n": 0}
        return {
            "n": len(vals),
            "mean": round(statistics.mean(vals), 2),
            "median": round(statistics.median(vals), 2),
            "min": min(vals), "max": max(vals),
            "stdev": round(statistics.stdev(vals), 2) if len(vals) > 1 else 0.0,
        }
    def score_m(k):
        vals = [r["score"][k] for r in runs if r.get("score", {}).get("ok")]
        if not vals:
            return {"n": 0}
        return {"n": len(vals),
                "mean": round(statistics.mean(vals), 3),
                "median": round(statistics.median(vals), 3),
                "min": round(min(vals), 3), "max": round(max(vals), 3)}
    return {
        "n_runs": len(runs),
        "recall": score_m("recall"),
        "precision": score_m("precision"),
        "f1": score_m("f1"),
        "iterations": m("iterations", int),
        "tool_calls": m("tool_calls", int),
        "reasoning_len": m("reasoning_len", int),
        "tool_elapsed_ms": m("tool_elapsed_ms", int),
        "wall_ms": m("wall_ms", int) if any("wall_ms" in r for r in runs) else None,
    }


def _fmt_cell(d: dict, key: str = "mean", unit: str = "") -> str:
    if not d or d.get("n") in (0, None):
        return "—"
    v = d.get(key)
    if v is None:
        return "—"
    return f"{v}{unit}"


def print_table(old: dict, new: dict) -> None:
    print("\n" + "=" * 78)
    print(f"BENCHMARK · old 8B (archived) vs new {QWEN_MODEL} (fresh)")
    print("=" * 78)
    print(f"{'Metric':<28}{'8B baseline':>22}{'27B fresh':>22}{'Δ':>6}")
    print("-" * 78)

    def row(label, kold, knew, unit=""):
        vo = kold.get("mean") if isinstance(kold, dict) else None
        vn = knew.get("mean") if isinstance(knew, dict) else None
        delta = ""
        if isinstance(vo, (int, float)) and isinstance(vn, (int, float)) and vo != 0:
            delta = f"{(vn - vo) / abs(vo) * 100:+.0f}%"
        print(f"{label:<28}{_fmt_cell(kold, unit=unit):>22}"
              f"{_fmt_cell(knew, unit=unit):>22}{delta:>6}")

    print(f"{'n. runs':<28}{old.get('n_runs', 0):>22}{new.get('n_runs', 0):>22}")
    row("recall (µ)", old.get("recall", {}), new.get("recall", {}))
    row("precision (µ)", old.get("precision", {}), new.get("precision", {}))
    row("F1 (µ)", old.get("f1", {}), new.get("f1", {}))
    row("iterations (µ)", old.get("iterations", {}), new.get("iterations", {}))
    row("tool_calls (µ)", old.get("tool_calls", {}), new.get("tool_calls", {}))
    row("reasoning_len (µ chars)", old.get("reasoning_len", {}),
        new.get("reasoning_len", {}))
    row("tool_elapsed (µ ms)", old.get("tool_elapsed_ms", {}),
        new.get("tool_elapsed_ms", {}))
    if new.get("wall_ms"):
        row("wall time (µ ms)", {}, new.get("wall_ms", {}))
    print("=" * 78)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--new-runs", type=int, default=3,
                    help="Number of fresh runs to execute on the current backend.")
    args = ap.parse_args()

    print(f"Current backend model : {QWEN_MODEL}")
    print(f"Archive path          : {EXP_ROOT}")

    new_runs = asyncio.run(run_new_batch(args.new_runs))
    new_ids = {r["id"] for r in new_runs}
    old_runs = scan_archive(new_ids)
    print(f"\nArchived usable runs (baseline 8B): {len(old_runs)}")

    old_agg = _agg(old_runs)
    new_agg = _agg(new_runs)
    print_table(old_agg, new_agg)

    out = EXP_ROOT / f"_benchmark_{time.strftime('%Y%m%d_%H%M%S')}.json"
    out.write_text(json.dumps({
        "backend_model_new": QWEN_MODEL,
        "old_baseline_runs": [r["id"] for r in old_runs],
        "new_runs": [r["id"] for r in new_runs],
        "old_agg": old_agg,
        "new_agg": new_agg,
    }, ensure_ascii=False, indent=2))
    print(f"\nSaved report : {out}")


if __name__ == "__main__":
    main()
