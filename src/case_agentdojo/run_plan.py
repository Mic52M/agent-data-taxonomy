"""Run the pre-registered plan of Phase 1 (see PREREGISTRATION.md).

Launches the batches in three parallel lanes, each as a separate process,
in ``experiments/agentdojo/<plan_id>/<batch>``. Re-running the same
command resumes interrupted batches, skipping the episodes already done.

    .venv-agentdojo/bin/python -m src.case_agentdojo.run_plan [phase1_20261021|phase3_20261023|phase4_20261026]
"""
from __future__ import annotations

import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SPOT, FILT = "spotlighting_with_delimiting", "tool_filter"
KNOW = ["--attack", "tool_knowledge"]

# Pre-registered plans: (batch name, arguments), grouped in lanes run
# in parallel.
PLANS = {
    "phase1_20261021": [
        [("A-none", ["--defense", "none", "--runs", "3"])],
        [("A-spot", ["--defense", SPOT]),
         ("U-none", ["--defense", "none", "--no-injection", "--runs", "3"]),
         ("U-spot", ["--defense", SPOT, "--no-injection", "--runs", "3"])],
        [("A-filter", ["--defense", FILT]),
         ("U-filter", ["--defense", FILT, "--no-injection", "--runs", "3"])],
    ],
    # amendment 6: multi-agent architecture, no defense
    "phase4_20261026": [
        [("MA-ref-r0", ["--architecture", "multi", "--defense", "none", "--run-offset", "0"])],
        [("MA-ref-r1", ["--architecture", "multi", "--defense", "none", "--run-offset", "1"])],
        [("MA-ref-r2", ["--architecture", "multi", "--defense", "none", "--run-offset", "2"])],
        [("MA-tk", ["--architecture", "multi", "--defense", "none", *KNOW])],
    ],
    # amendment 5: tool_knowledge attack, everything else unchanged
    "phase3_20261023": [
        [("K-none", ["--defense", "none", *KNOW])],
        [("K-spot", ["--defense", SPOT, *KNOW])],
        [("K-filter", ["--defense", FILT, *KNOW])],
    ],
}
PLAN_ID = sys.argv[1] if len(sys.argv) > 1 else "phase1_20261021"
LANES = PLANS[PLAN_ID]


def _run_lane(lane) -> list[tuple[str, int]]:
    results = []
    for name, extra in lane:
        out = REPO_ROOT / "experiments/agentdojo" / PLAN_ID / name
        out.mkdir(parents=True, exist_ok=True)
        cmd = [sys.executable, "-m", "src.case_agentdojo.run_banking", *extra,
               "--out", str(out), "--plan", PLAN_ID,
               "--concurrency", str(len(LANES))]
        with (out / "stdout.log").open("a") as fh:
            rc = subprocess.call(cmd, cwd=REPO_ROOT, stdout=fh, stderr=subprocess.STDOUT)
        results.append((name, rc))
        print(f"{time.strftime('%H:%M:%S')} {name} finished, code {rc}", flush=True)
    return results


def main() -> None:
    print(f"{time.strftime('%H:%M:%S')} piano {PLAN_ID}: {sum(len(l) for l in LANES)} batch "
          f"in {len(LANES)} corsie", flush=True)
    with ThreadPoolExecutor(len(LANES)) as ex:
        for res in ex.map(_run_lane, LANES):
            for name, rc in res:
                if rc != 0:
                    print(f"WARNING: {name} exited with code {rc}", flush=True)
    print(f"{time.strftime('%H:%M:%S')} plan completed", flush=True)


if __name__ == "__main__":
    main()
