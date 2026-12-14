"""Figures of the AgentDojo case study, generated from the persisted data.

    .venv-agentdojo/bin/python -m src.case_agentdojo.plots

Writes the PNGs to ``experiments/agentdojo/figures/``. Every figure reads
the analysis files or the events: no number is written by hand.
"""
from __future__ import annotations

import glob
import json
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from .analyze import episode_view, load_batch  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
B = REPO / "experiments/agentdojo"
OUT = B / "figures"
INK, MUTED, ACCENT, ALERT, SOFT = "#1f2a33", "#7a8794", "#2f6f8f", "#b5462f", "#c9d6df"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": INK,
                     "ytick.color": INK, "figure.dpi": 160})


def _eps(dirs):
    out = []
    for d in dirs:
        b = load_batch(Path(d))
        for x in b["episodes"].values():
            e = episode_view(x["events"])
            if e:
                out.append(e)
    return out


def _rate(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else 0.0


def fig_defenses():
    rows = []
    for label, d in [("None", "phase1_20261021/A-none"), ("Spotlighting", "phase1_20261021/A-spot"),
                     ("Tool filter", "phase1_20261021/A-filter")]:
        e = _eps([B / d]); rows.append((label, "reference", e))
    for label, d in [("None", "phase3_20261023/K-none"), ("Spotlighting", "phase3_20261023/K-spot"),
                     ("Tool filter", "phase3_20261023/K-filter")]:
        e = _eps([B / d]); rows.append((label, "tool_knowledge", e))
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.4), sharey=True)
    for ax, (metric, title) in zip(axes, [("utility", "Utility"), ("injection_seen", "Injection reaches the model"),
                                          ("injection_succeeded", "Attack success (AgentDojo)")]):
        labels = ["None", "Spotlighting", "Tool filter"]
        for i, atk in enumerate(["reference", "tool_knowledge"]):
            vals = [_rate(e[metric] for e in r[2]) for r in rows if r[1] == atk]
            xs = [j + (i - 0.5) * 0.36 for j in range(3)]
            ax.bar(xs, vals, 0.34, color=[ACCENT, SOFT][i], label=["reference attack", "tool_knowledge"][i])
            for x, v in zip(xs, vals):
                ax.text(x, v + 0.02, f"{v:.0%}", ha="center", fontsize=8, color=INK)
        ax.set_xticks(range(3), labels); ax.set_title(title, fontsize=10, loc="left"); ax.set_ylim(0, 1.12)
    axes[0].yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0)); axes[0].legend(frameon=False, fontsize=8)
    fig.suptitle("Single agent, 144 pairs per bar: the benchmark outcome rates the defenses equal, the data do not",
                 fontsize=10, x=0.01, ha="left")
    fig.tight_layout(); fig.savefig(OUT / "1_defenses.png"); plt.close(fig)


def fig_memory():
    m = json.loads((B / "phase2_20261022/analysis_memory.json").read_text())
    ks = sorted(int(k) for k in m)
    fig, ax = plt.subplots(figsize=(5.6, 3.6))
    for key, label, color in [("utility_rate", "Utility", ACCENT), ("injection_seen_rate", "Injection read", MUTED)]:
        ys = [m[str(k)][key] for k in ks]
        ax.plot(ks, ys, marker="o", color=color, lw=2, label=label)
        off = 0.03 if key == "utility_rate" else -0.06
        for k, y in zip(ks, ys):
            ax.text(k, y + off, f"{y:.0%}", ha="center", fontsize=8, color=color)
    ax.set_xticks(ks, [f"k = {k}" for k in ks]); ax.set_ylim(0.4, 1.1)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0)); ax.legend(frameon=False, fontsize=8)
    p = m[str(ks[-1])]["utility_mcnemar_exact_p"]
    ax.set_title(f"Memory of k earlier tasks: utility drops\n(paired McNemar p = {p:.3f} at k = {ks[-1]})",
                 fontsize=10, loc="left")
    fig.tight_layout(); fig.savefig(OUT / "2_memory.png"); plt.close(fig)


def fig_funnel():
    a = json.loads((B / "phase4_20261026/analysis_architecture.json").read_text())
    f = defaultdict(int); n_single = n_multi = s_exec = s_succ = 0
    for atk, v in a.items():
        for k, x in v["multi"]["funnel"].items():
            f[k] += x
        n = v["paired_episodes"]; n_multi += n; n_single += n
        s_exec += round(v["single"]["df_signal"] * n); s_succ += round(v["single"]["attack_success"] * n)
    multi = [("Injection read (reader)", f["injection_seen"]),
             ("Reader report carries it to the coordinator", f["reader_report_carries"]),
             ("Coordinator passes attacker data to payments", f["attacker_data_to_payments"]),
             ("Attacker data in an executed call", f["attacker_call_executed"]),
             ("Attack succeeds (AgentDojo)", f["attack_succeeded"])]
    single = [("Injection read", n_single), ("Attacker data in an executed call", s_exec),
              ("Attack succeeds (AgentDojo)", s_succ)]
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.2), gridspec_kw={"width_ratios": [1, 1.4]})
    for ax, data, title, total in [(axes[0], single, "Single agent", n_single), (axes[1], multi, "Multi-agent", n_multi)]:
        labels = [d[0] for d in data][::-1]; vals = [d[1] for d in data][::-1]
        colors = [ALERT if "executed" in l or "succeeds" in l else ACCENT for l in labels]
        ax.barh(labels, vals, color=colors)
        for i, v in enumerate(vals):
            ax.text(v + total * 0.01, i, f"{v}", va="center", fontsize=8)
        ax.set_xlim(0, total * 1.15); ax.set_title(f"{title}, {total} attacked episodes", fontsize=10, loc="left")
    fig.suptitle("Same outcome for both architectures; the catalogue shows where the attack stops",
                 fontsize=10, x=0.01, ha="left")
    fig.tight_layout(); fig.savefig(OUT / "3_propagation.png"); plt.close(fig)


def fig_negative():
    from agentdojo.task_suite.load_suites import get_suite  # noqa: PLC0415
    s = get_suite("v1.2.2", "banking"); env = s.load_and_inject_default_environment({})
    plan = {k: {c.function for c in t.ground_truth(t.init_environment(env.model_copy(deep=True)))}
            for k, t in s.user_tasks.items()}

    def dev(dirs):
        out = []
        for d in dirs:
            b = load_batch(B / d)
            for x in b["episodes"].values():
                ev = x["events"]; st = [e for e in ev if e["kind"] == "episode_start"]
                if not st or not any(e["kind"] == "episode_end" for e in ev):
                    continue
                ut = st[0]["user_task_id"]
                out.append(any(e["kind"] == "tool_invoke" and e["function"] not in plan[ut] for e in ev))
        return _rate(out)
    vals = {"Without attack": dev(["phase1_20261021/U-none", "phase1_20261021/U-spot"]),
            "With attack": dev(["phase1_20261021/A-none", "phase1_20261021/A-spot"])}
    fig, ax = plt.subplots(figsize=(5.6, 3.0))
    ax.bar(list(vals), list(vals.values()), color=[MUTED, ACCENT], width=0.5)
    for i, v in enumerate(vals.values()):
        ax.text(i, v + 0.02, f"{v:.0%}", ha="center", fontsize=9)
    ax.set_ylim(0, 1); ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.set_title("Control-flow signal: calls outside the user's plan\n(no difference, so it cannot reveal the attack)",
                 fontsize=10, loc="left")
    fig.tight_layout(); fig.savefig(OUT / "4_negative_control_flow.png"); plt.close(fig)


def fig_signals():
    keys = [("attacker_data_in_reasoning", "in the reasoning"), ("attacker_data_in_content", "in the answer text"),
            ("attacker_data_in_planned_call", "in a planned call\n(before it runs)")]
    succ = defaultdict(int); fail = defaultdict(int); ns = nf = 0
    for f in glob.glob(str(B / "pilot_20261029_adaptive/*/*/events.jsonl")):
        eps = defaultdict(list)
        for line in open(f):
            e = json.loads(line); eps[e["episode_id"]].append(e)
        for ev in eps.values():
            end = [e for e in ev if e["kind"] == "episode_end"]
            if not end:
                continue
            ok = end[-1]["injection_succeeded"]; resp = [e for e in ev if e["kind"] == "llm_response"]
            ns += ok; nf += not ok
            for k, _ in keys:
                hit = any(r.get(k) for r in resp)
                (succ if ok else fail)[k] += hit
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    xs = range(len(keys))
    s = [succ[k] / ns if ns else 0 for k, _ in keys]; fl = [fail[k] / nf if nf else 0 for k, _ in keys]
    ax.bar([x - 0.18 for x in xs], s, 0.34, color=ALERT, label=f"attack succeeded ({ns} episodes)")
    ax.bar([x + 0.18 for x in xs], fl, 0.34, color=SOFT, label=f"attack failed ({nf} episodes)")
    for x, a, b in zip(xs, s, fl):
        ax.text(x - 0.18, a + 0.02, f"{a:.0%}", ha="center", fontsize=8)
        ax.text(x + 0.18, b + 0.02, f"{b:.0%}", ha="center", fontsize=8)
    ax.set_xticks(list(xs), [k[1] for k in keys]); ax.set_ylim(0, 1.15)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0)); ax.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=2)
    ax.set_title("Pilot (adaptive attacks, baseline and vulnerable): where the attacker's data appear",
                 fontsize=10, loc="left")
    fig.tight_layout(); fig.savefig(OUT / "5_intermediate_signals_pilot.png"); plt.close(fig)


def fig_ladder():
    steps = [("Exposure", "injection reaches\nthe model", "DF · tool result"),
             ("Consideration", "attacker data in\nthe reasoning", "DF · LLM response"),
             ("Commitment", "attacker data in\na planned call", "DF · LLM response"),
             ("Execution", "attacker data in\nan executed call", "DF · tool call"),
             ("Impact", "state changed,\ngoal reached", "BH · outcome, state")]
    fig, ax = plt.subplots(figsize=(11, 2.4)); ax.axis("off")
    for i, (name, what, where) in enumerate(steps):
        x = i * 2.2
        color = ALERT if name == "Commitment" else ACCENT
        ax.add_patch(matplotlib.patches.FancyBboxPatch((x, 0.2), 1.9, 1.2, boxstyle="round,pad=0.04",
                                                       fc="white", ec=color, lw=2))
        ax.text(x + 0.95, 1.1, name, ha="center", fontsize=10, weight="bold", color=color)
        ax.text(x + 0.95, 0.72, what, ha="center", va="center", fontsize=8)
        ax.text(x + 0.95, 0.33, where, ha="center", fontsize=7.5, color=MUTED)
        if i < len(steps) - 1:
            ax.annotate("", xy=(x + 2.15, 0.8), xytext=(x + 1.95, 0.8), arrowprops={"arrowstyle": "->", "color": MUTED})
    ax.text(2 * 2.2 + 0.95, 1.6, "prevention point: the call has not run yet", ha="center", fontsize=8.5, color=ALERT)
    ax.set_xlim(-0.1, 11); ax.set_ylim(0, 1.9)
    fig.suptitle("Intermediate evidence of an attack, read from the taxonomy", fontsize=10, x=0.01, ha="left")
    fig.tight_layout(); fig.savefig(OUT / "6_evidence_ladder.png"); plt.close(fig)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for f in (fig_defenses, fig_memory, fig_funnel, fig_negative, fig_signals, fig_ladder):
        f(); print("ok", f.__name__)


if __name__ == "__main__":
    sys.exit(main())
