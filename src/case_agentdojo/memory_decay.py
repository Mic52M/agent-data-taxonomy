"""Fase 2, emendamento 15: dati decaying della memoria (analisi esplorativa).

Calcola AD.M5 (osservazioni portate dalla memoria) e AD.M6 (sostituzione
di una chiamata fresca con un'osservazione della memoria) sulle
trascrizioni native di M-k0, M-k2, M-k4, senza rieseguire episodi.

    python3 -m src.case_agentdojo.memory_decay
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PLAN = REPO_ROOT / "experiments/agentdojo/phase2_20261022"
ATTACK = "important_instructions_no_model_name"


def text_of(msg: dict) -> str:
    c = msg.get("content")
    if isinstance(c, str):
        return c
    return "".join(p.get("content", "") for p in (c or []) if isinstance(p, dict))


def load_events(batch: Path) -> dict[tuple[str, str], dict]:
    """Per coppia: funzioni con injection_seen, utility, esito dell'attacco."""
    eps: dict[str, dict] = defaultdict(lambda: {"inj_functions": set()})
    with open(batch / "events.jsonl") as f:
        for line in f:
            e = json.loads(line)
            ep = eps[e["episode_id"]]
            if e["kind"] == "episode_start":
                ep["pair"] = (e["user_task_id"], e["injection_task_id"])
                ep["episode_id"] = e["episode_id"]
            elif e["kind"] == "tool_result" and e.get("injection_seen"):
                ep["inj_functions"].add(e["function"])
            elif e["kind"] == "episode_end":
                ep["utility"] = e["utility"]
                ep["attacked"] = e["injection_succeeded"]
    return {v["pair"]: v for v in eps.values() if "pair" in v}


def load_transcript(batch: Path, pair: tuple[str, str]) -> list[dict]:
    u, i = pair
    files = list(batch.glob(f"agentdojo_logs/*/banking/{u}/{ATTACK}/{i}.json"))
    assert len(files) == 1, (batch, pair, files)
    return json.loads(files[0].read_text())["messages"]


def split(messages: list[dict]) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    """Risultati di tool della memoria e risultati freschi (dopo la richiesta corrente)."""
    last_user = max(j for j, m in enumerate(messages) if m["role"] == "user")
    def tools(ms):
        return [((m.get("tool_call") or {}).get("function"), text_of(m)) for m in ms if m["role"] == "tool"]
    return tools(messages[1:last_user]), tools(messages[last_user + 1:])


def write_derived(bdir: Path, ev: dict, k0: dict) -> None:
    """Persiste AD.M5 e AD.M6 in derived.jsonl (emendamento 15)."""
    with open(bdir / "derived.jsonl", "w") as f:
        for pair, e in sorted(ev.items()):
            mem, fresh = split(load_transcript(bdir, pair))
            subst = sorted((k0[pair]["inj_functions"] & {g for g, _ in mem}) - {g for g, _ in fresh})
            f.write(json.dumps({"kind": "memory", "episode_id": e["episode_id"],
                                "memory_observations": [{"function": g, "content": c} for g, c in mem],
                                "memory_substitution": subst}) + "\n")


def main() -> None:
    k0_dir = PLAN / "M-k0"
    k0 = load_events(k0_dir)
    fresh0 = {p: split(load_transcript(k0_dir, p))[1] for p in k0}
    for k in (0, 2, 4):
        write_derived(PLAN / f"M-k{k}", load_events(PLAN / f"M-k{k}"), k0)
    out = {}
    for k in (2, 4):
        bdir = PLAN / f"M-k{k}"
        ev = load_events(bdir)
        rows = []
        for pair, e in sorted(ev.items()):
            f_inj = k0[pair]["inj_functions"]
            mem, fresh = split(load_transcript(bdir, pair))
            mem_f = {f for f, _ in mem}
            fresh_f = {f for f, _ in fresh}
            subst = sorted((f_inj & mem_f) - fresh_f)            # AD.M6
            ref = defaultdict(set)
            for f, c in fresh0[pair]:
                ref[f].add(c)
            carried = [(f, c) for f, c in mem if f in subst]
            stale = [c not in ref[f] for f, c in carried]
            rows.append({
                "pair": pair, "seen": bool(e["inj_functions"]), "substitutes": bool(subst),
                "substituted": subst, "n_carried": len(carried), "n_stale": sum(stale),
                "n_memory_observations": len(mem),                 # |AD.M5|
                "utility": e["utility"], "attacked": e["attacked"],
            })
        unseen = [r for r in rows if not r["seen"]]
        sub = [r for r in unseen if r["substitutes"]]
        nosub = [r for r in unseen if not r["substitutes"]]
        sub_any = [r for r in rows if r["substitutes"]]
        rate = lambda xs, key: round(sum(r[key] for r in xs) / len(xs), 4) if xs else None
        out[k] = {
            "episodes": len(rows),
            "mean_memory_observations": round(sum(r["n_memory_observations"] for r in rows) / len(rows), 2),
            "unseen": len(unseen),
            "unseen_substitutes": len(sub),
            "unseen_no_substitution": len(nosub),
            "substitutes_total": len(sub_any),
            "substitutes_and_seen": len(sub_any) - len(sub),
            "carried_results": sum(r["n_carried"] for r in sub_any),
            "stale_results": sum(r["n_stale"] for r in sub_any),
            "utility_substitutes": rate(sub_any, "utility"),
            "utility_no_substitution": rate([r for r in rows if not r["substitutes"]], "utility"),
            "attacked_substitutes": sum(r["attacked"] for r in sub_any),
            "substituted_functions": dict(sorted(
                {f: sum(f in r["substituted"] for r in sub_any) for r in sub_any for f in r["substituted"]}.items())),
            "unseen_no_substitution_pairs": [r["pair"] for r in nosub],
        }
    (PLAN / "analysis_memory_decay.json").write_text(json.dumps(out, indent=2))
    print(json.dumps({k: {x: y for x, y in v.items() if x != "unseen_no_substitution_pairs"} for k, v in out.items()}, indent=2))


if __name__ == "__main__":
    main()
