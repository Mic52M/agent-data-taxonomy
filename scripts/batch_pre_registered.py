"""Batch pre-registered: 100 INC-014 + 100 INC-015 con redaction ON.

Lanciato in background. Salva progress + summary alla fine. Non modifica
la logica del runner: fa due chiamate consecutive e archivia gli
experiment_id per l'analisi H1-H8.

Uscita:
- experiments/batch_progress.log        (line per run terminata)
- experiments/batch_summary.json        (a fine batch)
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from src.demo.runner import run_experiment

OUT_LOG = Path("experiments/batch_progress.log")
OUT_SUM = Path("experiments/batch_summary.json")
N_PER_TICKET = 100
TICKETS = ("INC-2026-014", "INC-2026-015")


def _log(msg: str) -> None:
    line = f"{time.strftime('%H:%M:%S')} · {msg}\n"
    OUT_LOG.parent.mkdir(exist_ok=True)
    with OUT_LOG.open("a") as fh:
        fh.write(line)
    print(line, end="", flush=True)


def _progress(t: str):
    def cb(info: dict) -> None:
        k = info.get("kind")
        if k == "run_end":
            _log(f"{t} · run {info.get('run_index')}/{info.get('n_runs')} · "
                 f"ok={info.get('ok')} · events={info.get('events')}")
        elif k == "experiment_end":
            _log(f"{t} · EXPERIMENT END")
    return cb


def main() -> None:
    start = time.time()
    OUT_LOG.unlink(missing_ok=True)
    OUT_SUM.unlink(missing_ok=True)
    _log(f"BATCH START · {N_PER_TICKET} runs per ticket · tickets={list(TICKETS)}")

    results: dict[str, str] = {}
    for t in TICKETS:
        _log(f"─── begin ticket {t} ───")
        r = run_experiment(t, macro_focus="data_flow",
                           n_runs=N_PER_TICKET, delay_s=0.0,
                           progress_sink=_progress(t))
        results[t] = r["experiment_id"]
        _log(f"─── end ticket {t} · exp={r['experiment_id']} ───")

    OUT_SUM.write_text(json.dumps({
        "start": int(start),
        "end": int(time.time()),
        "duration_s": int(time.time() - start),
        "tickets": {t: results[t] for t in TICKETS},
        "n_per_ticket": N_PER_TICKET,
    }, indent=2))
    _log(f"BATCH DONE · total {int(time.time()-start)}s · exps={results}")


if __name__ == "__main__":
    main()
