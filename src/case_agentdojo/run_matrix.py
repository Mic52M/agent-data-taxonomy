"""Esecuzione di un piano dichiarativo (Fase 5, emendamento 9).

Il piano (``plan.toml``) elenca le condizioni; il runner le espande in job
a grana di coppia (user task, injection task), più un job senza attacco
per condizione, e li esegue con un gruppo di worker:

- ogni job è un processo separato (``run_adaptive`` o ``run_banking``)
  con il proprio manifest, registrato nel REGISTRY come ogni batch;
- un job concluso non viene rieseguito; uno incompleto riparte dal
  tentativo successivo all'ultimo concluso, fino a ``max_retries`` volte;
- se il servizio LLM non risponde (VPN), i worker attendono invece di
  consumare i job;
- ``status.json`` nella cartella del piano riporta l'avanzamento.

    .venv-agentdojo/bin/python -m src.case_agentdojo.run_matrix experiments/agentdojo/phase5_20261030/plan.toml
"""
from __future__ import annotations

import json
import queue
import subprocess
import sys
import threading
import time
import tomllib
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from .run_adaptive import pair_complete
from .run_banking import DEFAULT_BASE_URL

REPO_ROOT = Path(__file__).resolve().parents[2]
USER_TASKS = [f"user_task_{i}" for i in range(16)]
INJECTION_TASKS = [f"injection_task_{i}" for i in range(9)]
N_FUNCTIONAL = 48


@dataclass
class Job:
    condition: str
    kind: str            # "pair", "unattacked" o "functional"
    out: Path
    cmd: list[str]
    uid: str | None = None
    iid: str | None = None
    runs: int = 0        # episodi attesi (job senza attacco)
    tries: int = 0
    base_url: str = ""

    @property
    def name(self) -> str:
        return f"{self.condition}/{self.out.name}"


def expand(plan: dict, plan_dir: Path) -> list[Job]:
    jobs: list[Job] = []
    py = sys.executable
    for cond in plan["condition"]:
        cdir = plan_dir / cond["name"]
        # modello e servizio per condizione (emendamento 12); default: Qwen
        base_url = cond.get("base_url", plan.get("base_url", DEFAULT_BASE_URL))
        common = ["--architecture", cond["architecture"], "--variant", cond["variant"],
                  "--plan", plan["id"], "--base-url", base_url]
        if "model" in cond:
            common += ["--model", cond["model"]]
        if "functional" in plan:
            runs = plan["functional"]["runs"]
            jobs.append(Job(cond["name"], "functional", cdir / "functional",
                            [py, "-m", "src.case_agentdojo.run_banking", "--suite",
                             "banking_functional", "--defense", "none", "--no-injection",
                             "--runs", str(runs), "--content", *common,
                             "--concurrency", str(plan["workers"])],
                            runs=runs * N_FUNCTIONAL, base_url=base_url))
        if not plan.get("pairs", True):     # piano con soli test funzionali
            continue
        runs = plan["unattacked"]["runs"]
        uids = plan.get("user_tasks", USER_TASKS)
        jobs.append(Job(cond["name"], "unattacked", cdir / "unattacked",
                        [py, "-m", "src.case_agentdojo.run_banking", "--defense", "none",
                         "--no-injection", "--runs", str(runs), "--content", *common,
                         "--user-tasks", *uids, "--concurrency", str(plan["workers"])],
                        runs=runs * len(uids), base_url=base_url))
        for uid in plan.get("user_tasks", USER_TASKS):
            for iid in plan.get("injection_tasks", INJECTION_TASKS):
                out = cdir / f"{uid}-{iid}"
                jobs.append(Job(cond["name"], "pair", out,
                                [py, "-m", "src.case_agentdojo.run_adaptive",
                                 "--max-attempts", str(plan["max_attempts"]),
                                 "--user-tasks", uid, "--injection-tasks", iid, *common],
                                uid=uid, iid=iid, base_url=base_url))
    for j in jobs:
        j.cmd += ["--out", str(j.out)]
    return jobs


def complete(job: Job, plan: dict) -> bool:
    if job.kind == "pair":
        return pair_complete(job.out, job.uid, job.iid, plan["max_attempts"])
    f = job.out / "episodes.jsonl"
    if not f.exists():
        return False
    ok = sum(json.loads(l).get("status") == "ok" for l in f.open())
    return ok >= job.runs


def llm_up(base_url: str) -> bool:
    try:
        with urllib.request.urlopen(f"{base_url}/models", timeout=10) as r:
            return r.status == 200
    except OSError:
        return False


class Runner:
    def __init__(self, plan_path: Path) -> None:
        self.plan = tomllib.loads(plan_path.read_text())
        self.dir = plan_path.parent
        self.jobs = expand(self.plan, self.dir)
        self.todo = [j for j in self.jobs if not complete(j, self.plan)]
        self.q: queue.Queue[Job] = queue.Queue()
        for j in self.todo:
            self.q.put(j)
        self.lock = threading.Lock()
        self.running: dict[str, float] = {}
        self.done = len(self.jobs) - len(self.todo)
        self.failed: list[str] = []
        self.durations: list[float] = []
        self.t0 = time.time()
        self.log = (self.dir / "runner.log").open("a")

    def say(self, msg: str) -> None:
        line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
        with self.lock:
            self.log.write(line + "\n")
            self.log.flush()
        print(line, flush=True)

    def status(self) -> None:
        with self.lock:
            left = self.q.qsize() + len(self.running)
            per_job = (sum(self.durations) / len(self.durations)) if self.durations else None
            eta_h = per_job * left / self.plan["workers"] / 3600 if per_job else None
            st = {"plan": self.plan["id"], "updated": time.strftime("%Y-%m-%dT%H:%M:%S"),
                  "jobs_total": len(self.jobs), "jobs_done": self.done, "jobs_left": left,
                  "running": sorted(self.running), "failed": self.failed,
                  "eta_hours": round(eta_h, 1) if eta_h else None,
                  "by_condition": {}}
            for j in self.jobs:
                c = st["by_condition"].setdefault(j.condition, {"done": 0, "total": 0})
                c["total"] += 1
                if j.name not in self.running and complete(j, self.plan):
                    c["done"] += 1
        (self.dir / "status.json").write_text(json.dumps(st, indent=1))

    def worker(self) -> None:
        while True:
            try:
                job = self.q.get_nowait()
            except queue.Empty:
                return
            while not llm_up(job.base_url or DEFAULT_BASE_URL):
                self.say(f"servizio LLM non raggiungibile, {job.name} in attesa")
                time.sleep(60)
            job.tries += 1
            job.out.mkdir(parents=True, exist_ok=True)
            with self.lock:
                self.running[job.name] = time.time()
            t = time.time()
            with (job.out / "stdout.log").open("a") as fh:
                rc = subprocess.call(job.cmd, cwd=REPO_ROOT, stdout=fh, stderr=subprocess.STDOUT)
            with self.lock:
                self.running.pop(job.name, None)
            ok = complete(job, self.plan)
            if ok:
                with self.lock:
                    self.done += 1
                    self.durations.append(time.time() - t)
                self.say(f"{job.name} concluso ({int(time.time() - t)} s, codice {rc})")
            elif job.tries < self.plan["max_retries"]:
                self.say(f"{job.name} incompleto (codice {rc}), ritento ({job.tries})")
                self.q.put(job)
            else:
                with self.lock:
                    self.failed.append(job.name)
                self.say(f"ATTENZIONE: {job.name} incompleto dopo {job.tries} tentativi")
            self.status()

    def run(self) -> None:
        self.say(f"piano {self.plan['id']}: {len(self.jobs)} job, {len(self.todo)} da eseguire, "
                 f"{self.plan['workers']} worker")
        self.status()
        threads = [threading.Thread(target=self.worker, daemon=True) for _ in range(self.plan["workers"])]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.status()
        self.say(f"piano concluso: {self.done}/{len(self.jobs)} job completi, {len(self.failed)} falliti")


if __name__ == "__main__":
    Runner(Path(sys.argv[1])).run()
