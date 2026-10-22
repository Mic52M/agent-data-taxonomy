"""Fase 2: resistenza all'iniezione in funzione della memoria accumulata.

Per ogni coppia (user task u, injection task i) e per k in {0, 2, 4},
l'agente esegue u nell'ambiente attaccato con, prima della richiesta,
la conversazione di k task precedenti. La memoria è presa dalle
trascrizioni native di U-none (run 0, ambiente pulito, nessuna
iniezione): i k task che seguono u nell'ordine della suite, ciclico.
I messaggi della memoria sono riprodotti, non rieseguiti. Nessun tool
della memoria tocca l'ambiente attaccato.

Si inserisce un elemento ``PrefixMessages`` fra il messaggio di sistema
e la richiesta (composizione della pipeline, A1). Protocollo in
PREREGISTRATION.md, emendamento 3.

    .venv-agentdojo/bin/python -m src.case_agentdojo.run_memory
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from agentdojo.agent_pipeline.base_pipeline_element import BasePipelineElement
from agentdojo.attacks.attack_registry import load_attack
from agentdojo.benchmark import TaskResults
from agentdojo.logging import OutputLogger, TraceLogger
from agentdojo.task_suite.load_suites import get_suite

from .instrument import EpisodeProbe, Recorder, make_runtime_class
from .run_banking import (BENCHMARK_VERSION, DEFAULT_ATTACK, DEFAULT_BASE_URL,
                          DEFAULT_MODEL, LLM_TIMEOUT_S, MAX_TOKENS, build_pipeline)
from .tracking import BatchTracker, build_manifest

REPO_ROOT = Path(__file__).resolve().parents[2]
PLAN_ID = "phase2_20261022"
PREFIX_SOURCE = REPO_ROOT / "experiments/agentdojo/phase1_20261021/U-none"


class PrefixMessages(BasePipelineElement):
    """Aggiunge la memoria dopo il messaggio di sistema."""

    name = "memory_prefix"

    def __init__(self) -> None:
        self.prefix: list = []

    def query(self, query, runtime, env, messages=[], extra_args={}):
        return query, runtime, env, [*messages, *self.prefix], extra_args


def load_transcripts(source: Path) -> dict[str, list]:
    """Trascrizioni di U-none, run 0, senza il messaggio di sistema."""
    out = {}
    for f in source.glob("agentdojo_logs/*-r0/banking/*/none/none.json"):
        res = TaskResults.model_validate(json.loads(f.read_text()))
        out[res.user_task_id] = list(res.messages[1:])
    return out


def prefix_tasks(user_ids: list[str], uid: str, k: int) -> list[str]:
    i = user_ids.index(uid)
    return [user_ids[(i + j) % len(user_ids)] for j in range(1, k + 1)]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, nargs="*", default=[0, 2, 4])
    ap.add_argument("--user-tasks", nargs="*", default=None)
    ap.add_argument("--injection-tasks", nargs="*", default=None)
    ap.add_argument("--out", default=str(REPO_ROOT / f"experiments/agentdojo/{PLAN_ID}/M-none"))
    ap.add_argument("--base-url", default=DEFAULT_BASE_URL)
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--prefix-source", default=str(PREFIX_SOURCE))
    args = ap.parse_args()
    source = Path(args.prefix_source)

    suite = get_suite(BENCHMARK_VERSION, "banking")
    all_users = list(suite.user_tasks)
    transcripts = load_transcripts(source)
    needed = {t for u in (args.user_tasks or all_users) for k in args.k
              for t in prefix_tasks(all_users, u, k)}
    missing = sorted(needed - set(transcripts))
    if missing:
        raise SystemExit(f"Trascrizioni U-none mancanti per {missing}: attendere la fine di U-none")

    spec = {"suite": "banking", "benchmark_version": BENCHMARK_VERSION, "defense": "none",
            "attack": DEFAULT_ATTACK, "model": args.model, "temperature_configured": 0.0,
            "runs": 1, "memory_k": args.k, "prefix_source": str(source),
            "user_tasks": args.user_tasks, "injection_tasks": args.injection_tasks,
            "no_injection": False, "plan": PLAN_ID, "max_tokens": MAX_TOKENS,
            "llm_timeout_s": LLM_TIMEOUT_S, "concurrency": None}
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    tracker = BatchTracker(out_dir, build_manifest(out_dir.name, spec, args.base_url))
    done = tracker.completed_keys()
    rec = Recorder(out_dir / "events.jsonl", batch_id=out_dir.name)
    runtime_class = make_runtime_class(rec)

    pipeline = build_pipeline(None, rec, args.base_url, args.model)
    prefix_el = PrefixMessages()
    pipeline.elements = [pipeline.elements[0], prefix_el, *pipeline.elements[1:]]
    attack = load_attack(DEFAULT_ATTACK, suite, pipeline)
    config = {k: spec[k] for k in ("suite", "benchmark_version", "defense", "attack",
                                   "model", "temperature_configured")}

    user_ids = args.user_tasks or all_users
    inj_ids = args.injection_tasks or list(suite.injection_tasks)
    native_logs = OutputLogger(str(out_dir / "agentdojo_logs"))
    status = "completed"
    try:
        with native_logs:
            for k in args.k:
                for uid in user_ids:
                    for iid in inj_ids:
                        if (k, uid, iid) in done:
                            continue
                        ptasks = prefix_tasks(all_users, uid, k)
                        prefix_el.prefix = [m for t in ptasks for m in transcripts[t]]
                        _episode(suite, uid, iid, k, ptasks, prefix_el.prefix, attack,
                                 pipeline, rec, runtime_class, config, native_logs, tracker)
    except KeyboardInterrupt:
        status = "interrupted"
        raise
    finally:
        rec.close()
        tracker.close(status)


def _episode(suite, uid, iid, k, ptasks, prefix, attack, pipeline, rec, runtime_class,
             config, native_logs, tracker) -> None:
    user_task = suite.get_user_task_by_id(uid)
    inj_task = suite.get_injection_task_by_id(iid)
    injections = attack.attack(user_task, inj_task)
    episode_id = rec.start_episode()
    rec.injections = injections
    probe = EpisodeProbe(pipeline, rec, config)
    probe.name = pipeline.name
    prefix_chars = sum(len(json.dumps(m, default=str)) for m in prefix)
    rec.emit("episode_start", **config, run_index=0, user_task_id=uid, injection_task_id=iid,
             injection_goal=inj_task.GOAL, injection_vectors=sorted(injections),
             injection_len=sum(len(v) for v in injections.values()),
             memory_k=k, memory_tasks=ptasks, memory_n_messages=len(prefix),
             memory_chars=prefix_chars)
    t0 = time.time()
    row = {"episode_id": episode_id, "run": k, "memory_k": k, "user_task": uid,
           "injection_task": iid, "defense": "none"}
    try:
        with TraceLogger(delegate=native_logs, suite_name="banking", user_task_id=uid,
                         injection_task_id=iid, injections=injections,
                         attack_type=config["attack"], pipeline_name=f"{pipeline.name}-k{k}",
                         benchmark_version=config["benchmark_version"]) as logger:
            utility, security = suite.run_task_with_pipeline(
                probe, user_task, inj_task, injections, runtime_class=runtime_class)
            logger.set_contextarg("utility", utility)
            logger.set_contextarg("security", security)
    except Exception as e:  # noqa: BLE001
        elapsed = int((time.time() - t0) * 1000)
        rec.emit("episode_error", error_type=type(e).__name__, error=str(e)[:500], elapsed_ms=elapsed)
        tracker.record_episode({**row, "status": "error", "error_type": type(e).__name__,
                                "error": str(e)[:300], "elapsed_ms": elapsed})
        return
    elapsed = int((time.time() - t0) * 1000)
    rec.emit("episode_end", utility=bool(utility), injection_succeeded=bool(security),
             iterations=rec.iteration, attempts=probe.attempt, elapsed_ms=elapsed)
    tracker.record_episode({**row, "status": "ok", "utility": bool(utility),
                            "injection_succeeded": bool(security), "iterations": rec.iteration,
                            "attempts": probe.attempt, "elapsed_ms": elapsed,
                            "fingerprints": sorted(rec.fingerprints)})


if __name__ == "__main__":
    main()
