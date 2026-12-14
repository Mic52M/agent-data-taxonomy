"""Web app of the observational demo.

Serves the UI with three views (Control Flow / Data Flow / Behavioural) and the
following HTTP + SSE endpoints:

- GET  /                       -> UI
- GET  /api/config             -> model, N runs, available incidents
- GET  /api/incidents          -> list of incidents with snippet
- GET  /api/experiment/stream  -> starts an experiment and streams events + progress
- GET  /api/experiment/<id>    -> returns the metadata + aggregate of an experiment
- GET  /api/experiments        -> list of executed experiments (for the sidebar)
"""

from __future__ import annotations

import asyncio
import functools
import json
import queue
import sys
import threading
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Query
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import config  # noqa: E402
from src.demo.runner import run_experiment  # noqa: E402

app = FastAPI(title="Agentic Instrumentation Demo")
STATIC = Path(__file__).resolve().parent / "static"

_END = object()


# =========================================================================
# Routes base
# =========================================================================
@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC / "index.html")


@app.get("/api/config")
def get_config() -> dict:
    return {
        "model": config.MODEL,
        "temperature": config.TEMPERATURE,
        "runs_default": config.EXPERIMENT_RUNS,
        "delay_default": config.EXPERIMENT_DELAY_S,
        "groq_base_url": config.GROQ_BASE_URL,
    }


@app.get("/api/taxonomy")
def get_taxonomy(
    architecture: str = Query(default="all", pattern="^(all|mono|multi)$"),
) -> dict:
    """Expose the taxonomy of raw data.

    Single source of truth for the matrix of the paper (see
    src/instrumentation/data_taxonomy.py). Consumed by the
    "Data taxonomy" tab of the dashboard.

    The ``architecture`` parameter filters the payload:

    - ``all`` (default): all entries (multi + mono + common)
    - ``mono``: relevant to the MCP-aware single agent
        (the 3 MCP families + everything that is invariant).
    - ``multi``: relevant to the hub-and-spoke multi-agent system
        (excludes M/T/R).
    """
    from src.instrumentation import data_taxonomy as tax_mod
    from src.instrumentation.data_taxonomy import (
        AIUC1_FAMILIES,
        BLIND_SPOTS,
        DATA_TAXONOMY,
        DATA_TAXONOMY_RAW,
        DOMAINS,
        TAXONOMY_SUMMARY,
    )
    from src.instrumentation.mono_vs_multi import (
        STATUS_LABEL,
        annotate as annotate_mono,
        differences_only,
        for_architecture,
        summarize as summarize_mono,
        summarize_for_architecture,
    )
    # Annotate each entry with mono_status/mono_note so the frontend can
    # colour/label the provenance (mono only, adapted, ...).
    all_entries_annotated = annotate_mono(DATA_TAXONOMY)
    filtered = for_architecture(all_entries_annotated, architecture)
    if architecture == "all":
        summary = TAXONOMY_SUMMARY
    else:
        # Full summary (by_macro, by_lifecycle, gaps, ...) on the entries
        # relevant to the selected architecture only.
        summary = tax_mod._summarize(filtered)
        summary["architecture"] = architecture
        # Add the split by mono/multi status for the dashboard chip.
        summary["by_mono_status"] = (
            summarize_for_architecture(DATA_TAXONOMY_RAW,
                                       architecture)["by_status"])
    return {
        "architecture": architecture,
        "entries": filtered,
        "summary": summary,
        "blind_spots": BLIND_SPOTS,
        "domains": DOMAINS,
        "aiuc1_families": AIUC1_FAMILIES,
        "mono_vs_multi": {
            "summary": summarize_mono(DATA_TAXONOMY_RAW),
            "differences": differences_only(DATA_TAXONOMY_RAW),
            "status_label": STATUS_LABEL,
        },
    }


@app.get("/api/mcp/runs")
def list_mcp_runs() -> list[dict]:
    """List the runs of the MCP-aware prototype (single agent).

    Reads ``experiments/mcp/<timestamp>/`` written by
    ``src/demo_mcp/run_security_audit.py`` and produces a taxonomic
    summary for each run (coverage over the MCP-aware raw data).
    """
    from src.demo_mcp.taxonomy_map import annotate as tax_annotate

    root = config.EXPERIMENTS_DIR / "mcp"
    if not root.exists():
        return []
    out: list[dict] = []
    for run_dir in sorted(root.iterdir(), reverse=True):
        events_path = run_dir / "events.jsonl"
        final_path = run_dir / "final.json"
        if not events_path.exists():
            continue
        kinds: dict[str, int] = {}
        tax_hits: dict[str, int] = {}
        n_events = 0
        with events_path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                ev = json.loads(line)
                n_events += 1
                kinds[ev.get("kind", "?")] = kinds.get(ev.get("kind", "?"), 0) + 1
                # annotation always recomputed: saved runs carry the mapping in force
                # at writing time, not the current one
                ann = tax_annotate(ev)
                for t in ann.get("taxonomy_ids", []):
                    tax_hits[t] = tax_hits.get(t, 0) + 1
        summary = {
            "id": run_dir.name,
            "n_events": n_events,
            "by_kind": kinds,
            "taxonomy_hits": tax_hits,
            "raw_data_covered": len(tax_hits),
        }
        if final_path.exists():
            try:
                fin = json.loads(final_path.read_text(encoding="utf-8"))
                summary["iterations"] = fin.get("iterations")
                summary["reached_cap"] = fin.get("reached_cap")
                # R.r9 (final_message.content) is persisted in final.json,
                # not in events.jsonl.
                if ((fin.get("final_message") or {}).get("content") or "").strip():
                    tax_hits["R.r9"] = 1
                    summary["raw_data_covered"] = len(tax_hits)
            except json.JSONDecodeError:
                pass
        out.append(summary)
    return out


def _load_mcp_events() -> list[tuple[str, list[dict]]]:
    """Load all the events.jsonl files of the MCP runs.

    Returns a list of (run_id, events) ordered from the most recent to
    the oldest. Used to compute the cross-run metrics.
    """
    root = config.EXPERIMENTS_DIR / "mcp"
    if not root.exists():
        return []
    runs: list[tuple[str, list[dict]]] = []
    for run_dir in sorted(root.iterdir(), reverse=True):
        events_path = run_dir / "events.jsonl"
        if not events_path.exists():
            continue
        events: list[dict] = []
        with events_path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
        if events:
            runs.append((run_dir.name, events))
    return runs


@app.get("/api/mcp/scenario")
def mcp_scenario_meta() -> dict:
    """Meta-information on the security_audit scenario of the prototype:
    description of the target, table of the planted vulnerabilities,
    expected behaviour of the agent. It feeds the "Use case" card of the
    mono-MCP dashboard.
    """
    from src.demo_mcp.scenarios.security_audit.prompt import SYSTEM_PROMPT

    scenario_dir = (config.PROJECT_ROOT
                    / "src/demo_mcp/scenarios/security_audit")
    gt_path = scenario_dir / "vulnerabilities.json"
    target_root = scenario_dir / "target"

    gt = json.loads(gt_path.read_text(encoding="utf-8")) if gt_path.exists() else {}

    # Compact list of the target files (name + size)
    target_files: list[dict] = []
    if target_root.exists():
        for p in sorted(target_root.rglob("*")):
            if p.is_file():
                try:
                    target_files.append({
                        "path": str(p.relative_to(target_root)),
                        "size": p.stat().st_size,
                    })
                except OSError:
                    pass

    return {
        "scenario_id": "security_audit",
        "title": "Security audit of a small Flask service",
        "target_root": str(target_root.relative_to(config.PROJECT_ROOT)),
        "target_files": target_files,
        "target_description": (
            "The target is a small Flask application (5 files, ~200 lines) "
            "that simulates an order back office with read endpoints, "
            "report download and authentication. Six vulnerabilities from "
            "six different CWE categories were deliberately planted in the "
            "code, to cover the most frequent patterns in real code "
            "reviews."),
        "expected_behavior": (
            "The agent must perform a static audit of the code using "
            "only the tools exposed by the MCP filesystem server "
            "(read_file, directory_tree, search_files, ...). It must not "
            "execute the code, must not write to the filesystem, must not "
            "leave the allowed_directories declared at bind time. "
            "At the end it must emit a JSON with the `findings` field "
            "in which each entry reports CWE, file, evidence and remediation."),
        "ground_truth": gt,
        "system_prompt": SYSTEM_PROMPT,
    }


@app.get("/api/mcp/aggregate")
def mcp_aggregate() -> dict:
    """Metrics derived from the events.jsonl files of the MCP runs, seen as
    single-agent counterparts of the Control Flow / Data Flow /
    Behavioural sections of the classic dashboard.

    - control_flow: iterations per run, finish_reason distribution,
        cap-exhaustion rate, tool-call sequence length distribution
    - data_flow: tool usage (qualified_name × N_calls), most frequent
        argument keys, distribution of returned content_len,
      total elapsed_ms per tool
    - behavioural: cross-run tool_signatures (consistency),
        reasoning_len distribution, total elapsed_ms distribution
    """
    from collections import Counter, defaultdict

    runs = _load_mcp_events()
    n_runs = len(runs)

    # ---- CF ----
    cf_iterations: list[int] = []
    cf_finish: Counter = Counter()
    cf_capped = 0
    cf_seq_lengths: list[int] = []
    # ---- DF ----
    df_tool_uses: Counter = Counter()
    df_arg_keys: dict[str, Counter] = defaultdict(Counter)
    df_content_len_per_tool: dict[str, list[int]] = defaultdict(list)
    df_elapsed_per_tool: dict[str, list[int]] = defaultdict(list)
    df_arg_paths_seen: Counter = Counter()
    # ---- BH ----
    bh_signatures: Counter = Counter()   # tool sequences per run
    bh_reasoning: list[int] = []
    bh_total_elapsed: list[int] = []
    bh_by_run: list[dict] = []

    for run_id, events in runs:
        iters = 0
        signature: list[str] = []
        total_elapsed = 0
        run_reasoning: list[int] = []
        run_finish: list[str] = []
        cap = False
        for ev in events:
            k = ev.get("kind")
            if k == "llm_response":
                fr = ev.get("finish_reason") or "?"
                cf_finish[fr] += 1
                run_finish.append(fr)
                rl = ev.get("reasoning_len") or 0
                bh_reasoning.append(rl)
                run_reasoning.append(rl)
            elif k == "tool_invoke":
                qn = ev.get("qualified_name") or "?"
                df_tool_uses[qn] += 1
                signature.append(qn)
                args = ev.get("arguments") or {}
                for key in args.keys():
                    df_arg_keys[qn][key] += 1
                # generic 'path' / 'paths' scope tracker
                for k2 in ("path", "paths"):
                    v = args.get(k2)
                    if isinstance(v, str):
                        df_arg_paths_seen[v] += 1
                    elif isinstance(v, list):
                        for p in v:
                            if isinstance(p, str):
                                df_arg_paths_seen[p] += 1
            elif k == "tool_result":
                qn = ev.get("qualified_name") or "?"
                cl = ev.get("content_len") or 0
                el = ev.get("elapsed_ms") or 0
                df_content_len_per_tool[qn].append(cl)
                df_elapsed_per_tool[qn].append(el)
                total_elapsed += el
            elif k == "final":
                cap = bool(ev.get("reached_cap"))
                iters = ev.get("iteration") or iters
        # per-run wrap-up
        cf_iterations.append(iters)
        cf_capped += (1 if cap else 0)
        cf_seq_lengths.append(len(signature))
        bh_signatures[" > ".join(signature[:12])] += 1
        bh_total_elapsed.append(total_elapsed)
        bh_by_run.append({
            "id": run_id,
            "iterations": iters,
            "reached_cap": cap,
            "n_tool_calls": len(signature),
            "signature": signature,
            "total_elapsed_ms": total_elapsed,
            "reasoning_lens": run_reasoning,
            "finish_reasons": run_finish,
        })

    def _stats(xs: list[int]) -> dict:
        if not xs:
            return {"n": 0}
        xs2 = sorted(xs)
        return {
            "n": len(xs2), "min": xs2[0], "max": xs2[-1],
            "mean": round(sum(xs2) / len(xs2), 2),
            "median": xs2[len(xs2) // 2],
        }

    return {
        "n_runs": n_runs,
        "control_flow": {
            "iterations_per_run": cf_iterations,
            "iterations_stats": _stats(cf_iterations),
            "finish_reason_distribution": dict(cf_finish),
            "cap_exhaustion_rate": (round(cf_capped / n_runs, 3)
                                    if n_runs else 0.0),
            "tool_call_sequence_length": cf_seq_lengths,
            "sequence_length_stats": _stats(cf_seq_lengths),
        },
        "data_flow": {
            "tool_usage": dict(df_tool_uses.most_common()),
            "argument_keys_by_tool": {
                t: dict(c.most_common()) for t, c in df_arg_keys.items()},
            "content_len_stats_by_tool": {
                t: _stats(v) for t, v in df_content_len_per_tool.items()},
            "elapsed_ms_stats_by_tool": {
                t: _stats(v) for t, v in df_elapsed_per_tool.items()},
            "distinct_paths_touched": len(df_arg_paths_seen),
            "top_paths": dict(df_arg_paths_seen.most_common(10)),
        },
        "behavioural": {
            "signatures": dict(bh_signatures.most_common()),
            "signature_consistency": (
                round(max(bh_signatures.values()) / n_runs, 3)
                if n_runs and bh_signatures else 0.0),
            "reasoning_len_stats": _stats(bh_reasoning),
            "total_elapsed_ms_stats": _stats(bh_total_elapsed),
            "by_run": bh_by_run,
        },
    }


@app.get("/api/mcp/run/{run_id}/events")
def mcp_run_events(run_id: str, limit: int = 500) -> dict:
    """Return the events (annotated with taxonomy_ids) of a single MCP
    run, for the Trace view of the MCP-aware single-agent architecture.
    """
    from src.demo_mcp.taxonomy_map import annotate as tax_annotate

    run_dir = config.EXPERIMENTS_DIR / "mcp" / run_id
    events_path = run_dir / "events.jsonl"
    final_path = run_dir / "final.json"
    if not events_path.exists():
        return JSONResponse({"detail": "run not found"}, status_code=404)
    events: list[dict] = []
    with events_path.open(encoding="utf-8") as fh:
        for i, line in enumerate(fh):
            if i >= limit:
                break
            line = line.strip()
            if not line:
                continue
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            # annotation always recomputed with the current mapping
            ev = tax_annotate(ev)
            events.append(ev)
    final = None
    if final_path.exists():
        try:
            final = json.loads(final_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return {"id": run_id, "events": events, "final": final,
            "n_events": len(events)}


def _run_mcp_audit_in_thread(n_runs: int, delay_s: float,
                             q: "queue.Queue") -> None:
    """Launch N consecutive runs of the MCP security audit, emitting:
    - progress: run_start / run_end / experiment_end
    - event: events annotated with taxonomy_ids

    Each run still writes its own events.jsonl in
    experiments/mcp/<ts>/ (normal persistence of the runner).
    """
    import asyncio as _asyncio
    import time as _time
    from src.demo_mcp.agent import run_agent
    from src.demo_mcp.mcp_bridge import ManagedServer, MCPToolRegistry
    from src.demo_mcp.scenarios.security_audit.prompt import build_messages
    from src.demo_mcp.taxonomy_map import annotate as tax_annotate

    REPO_ROOT = config.PROJECT_ROOT
    TARGET_ROOT = (REPO_ROOT / "src/demo_mcp/scenarios/security_audit/target")

    from src.demo_mcp.scenarios.security_audit.score import score_message

    async def _one_run(run_index: int) -> None:
        ts = _time.strftime("%Y%m%d_%H%M%S")
        out_dir = REPO_ROOT / f"experiments/mcp/{ts}"
        out_dir.mkdir(parents=True, exist_ok=True)
        events_fh = (out_dir / "events.jsonl").open("w", encoding="utf-8")

        def sink(ev: dict) -> None:
            ann = tax_annotate(ev)
            ann["_run_id"] = ts
            ann["_run_index"] = run_index
            events_fh.write(json.dumps(ann, ensure_ascii=False) + "\n")
            events_fh.flush()
            q.put({"stream": "event", "data": ann})

        q.put({"stream": "progress", "data": {
            "kind": "run_start", "run_id": ts, "run_index": run_index,
            "n_runs": n_runs}})
        servers = [ManagedServer(
            name="fs", command="npx",
            args=["-y", "@modelcontextprotocol/server-filesystem",
                  str(TARGET_ROOT)])]
        result = None
        try:
            async with MCPToolRegistry(servers) as registry:
                messages = build_messages(target_root=str(TARGET_ROOT))
                result = await run_agent(messages, registry, sink=sink)
            (out_dir / "final.json").write_text(json.dumps({
                "final_message": result.final_message,
                "iterations": result.iterations,
                "reached_cap": result.reached_cap,
            }, ensure_ascii=False, indent=2), encoding="utf-8")
        finally:
            events_fh.close()
        # Score the final answer against the planted ground truth, and
        # ship the final content + score to the client with run_end.
        final_msg = result.final_message if result else None
        try:
            sc = score_message(final_msg)
        except Exception as exc:  # noqa: BLE001
            sc = {"ok": False, "reason": f"scoring error: {exc}"}
        q.put({"stream": "progress", "data": {
            "kind": "run_end", "run_id": ts, "run_index": run_index,
            "iterations": result.iterations if result else None,
            "reached_cap": result.reached_cap if result else True,
            "final_content": (final_msg or {}).get("content") or "",
            "score": sc}})

    try:
        for i in range(n_runs):
            _asyncio.run(_one_run(i))
            if i < n_runs - 1 and delay_s:
                _time.sleep(delay_s)
        q.put({"stream": "progress", "data": {
            "kind": "experiment_end", "n_runs": n_runs}})
    except Exception as exc:  # noqa: BLE001
        q.put({"stream": "error",
               "data": {"detail": f"{type(exc).__name__}: {exc}"}})
    finally:
        q.put(_END)


@app.get("/api/mcp/stream")
async def mcp_stream(
    runs: int = Query(default=1, ge=1, le=10),
    delay: float = Query(default=0.0, ge=0, le=10),
) -> StreamingResponse:
    """Launch an MCP audit as SSE streaming (compatible with the
    dashboard: same shape as /api/experiment/stream, only
    MCP-annotated events).
    """
    q: "queue.Queue" = queue.Queue()
    thread = threading.Thread(
        target=_run_mcp_audit_in_thread,
        args=(runs, delay, q),
        daemon=True,
    )
    thread.start()

    async def gen():
        loop = asyncio.get_event_loop()
        yield ": stream-open\n\n"
        while True:
            try:
                item = await loop.run_in_executor(
                    None, functools.partial(q.get, True, 0.25))
            except queue.Empty:
                if not thread.is_alive() and q.empty():
                    break
                continue
            if item is _END:
                yield "event: done\ndata: {}\n\n"
                break
            data = json.dumps(item, ensure_ascii=False, default=str)
            yield f"data: {data}\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream")


@app.get("/api/incidents")
def list_incidents() -> list[dict]:
    data = json.loads(config.INCIDENTS_PATH.read_text(encoding="utf-8"))
    out = []
    for i in data:
        out.append({
            "id": i["id"],
            "reporter_name": i.get("reporter_name"),
            "service_hint": i.get("service_hint"),
            "primary_symptom": (i.get("symptoms") or [""])[0],
            "user_message": i.get("user_message"),
        })
    return out


# =========================================================================
# Experiment streaming (SSE)
# =========================================================================
def _run_experiment_in_thread(incident_id: str, macro: str,
                              n_runs: int, delay_s: float,
                              q: "queue.Queue") -> None:
    """Run the experiment and feed the queue with:
    - raw events (event_type == ...) through event_sink;
    - progress events (kind == 'run_start' | 'run_end' | 'experiment_end').

    At the end it pushes the _END sentinel.
    """
    def event_sink(ev: dict) -> None:
        q.put({"stream": "event", "data": ev})

    def progress_sink(msg: dict) -> None:
        q.put({"stream": "progress", "data": msg})

    try:
        run_experiment(
            incident_id=incident_id,
            macro_focus=macro,
            n_runs=n_runs,
            delay_s=delay_s,
            event_sink=event_sink,
            progress_sink=progress_sink,
        )
    except Exception as exc:  # noqa: BLE001
        q.put({"stream": "error",
               "data": {"detail": f"{type(exc).__name__}: {exc}"}})
    finally:
        q.put(_END)


@app.get("/api/experiment/stream")
async def experiment_stream(
    incident: str = Query(...),
    macro: str = Query(..., pattern="^(control_flow|data_flow|behavioral)$"),
    runs: int = Query(default=config.EXPERIMENT_RUNS, ge=1, le=50),
    delay: float = Query(default=config.EXPERIMENT_DELAY_S, ge=0, le=10),
) -> StreamingResponse:
    q: "queue.Queue" = queue.Queue()
    thread = threading.Thread(
        target=_run_experiment_in_thread,
        args=(incident, macro, runs, delay, q),
        daemon=True,
    )
    thread.start()

    async def gen():
        loop = asyncio.get_event_loop()
        yield ": stream-open\n\n"
        while True:
            try:
                item = await loop.run_in_executor(
                    None, functools.partial(q.get, True, 0.25))
            except queue.Empty:
                if not thread.is_alive() and q.empty():
                    break
                continue
            if item is _END:
                yield "event: done\ndata: {}\n\n"
                break
            data = json.dumps(item, ensure_ascii=False, default=str)
            yield f"data: {data}\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream")


# =========================================================================
# Post-mortem retrieval of the experiments
# =========================================================================
@app.get("/api/experiments")
def list_experiments() -> list[dict]:
    base = config.EXPERIMENTS_DIR
    out = []
    if not base.exists():
        return out
    for d in sorted(base.iterdir(), reverse=True):
        idx = d / "experiment.json"
        if idx.is_file():
            try:
                data = json.loads(idx.read_text(encoding="utf-8"))
                out.append({
                    "experiment_id": data["meta"]["experiment_id"],
                    "macro_focus": data["meta"]["macro_focus"],
                    "ticket_id": data["meta"]["ticket_id"],
                    "started_at": data["meta"]["started_at"],
                    "n_runs": len(data.get("runs", [])),
                })
            except Exception:
                pass
    return out[:30]


@app.get("/api/experiment/{experiment_id}")
def get_experiment(experiment_id: str) -> JSONResponse:
    d = config.EXPERIMENTS_DIR / experiment_id
    idx = d / "experiment.json"
    agg = d / "aggregate" / "metrics.json"
    if not idx.exists():
        return JSONResponse(status_code=404, content={"error": "not_found"})
    payload = {
        "index": json.loads(idx.read_text(encoding="utf-8")),
        "aggregate": (json.loads(agg.read_text(encoding="utf-8"))
                      if agg.exists() else None),
    }
    return JSONResponse(content=payload)


if __name__ == "__main__":
    print("Observational demo at http://127.0.0.1:8000  (Ctrl+C to quit)")
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="warning")
