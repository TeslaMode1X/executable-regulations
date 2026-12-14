"""Figures for the paper (PDF for LaTeX + PNG), IEEE single column, 3.5 in wide.

All numbers come from the same functions uniadmin.report uses (imported, not parsed out of the
markdown), so the figures stay in step with the tables.

Run: python -m uniadmin.analysis.figures
Writes: results/figures/fig_*.pdf and results/figures/fig_*.png
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from pathlib import Path  # noqa: E402

from ..report import load, rate, ci, diff_ci  # noqa: E402
from ..rescore import TASKS  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "figures"

# Greyscale-safe: shape and hatch carry the meaning, colour only helps on screen.
GREY = ["#333333", "#777777", "#aaaaaa", "#555555", "#999999", "#666666", "#bbbbbb", "#444444", "#888888"]
MARKERS = ["o", "s", "^", "D", "v", "P", "X", "<", ">"]
HATCH = ["", "///", "...", "xxx", "\\\\\\", "+++", "ooo", "***", "OO"]

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["DejaVu Sans"],
    "font.size": 8,
    "axes.labelsize": 8,
    "axes.titlesize": 8,
    "xtick.labelsize": 7,
    "ytick.labelsize": 7,
    "legend.fontsize": 6.5,
    "figure.figsize": (3.5, 2.6),
    "axes.grid": True,
    "grid.alpha": 0.3,
    "grid.linewidth": 0.4,
    "axes.linewidth": 0.6,
    "legend.frameon": False,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.02,
    "pdf.fonttype": 42,
})

MODES_ALL = ["tools_only", "policy_prompt", "tool_policy", "llm_guard",
             "scenario", "scenario_risk", "scenario_risk_args", "hybrid"]


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(OUT / f"{name}.{ext}")
    plt.close(fig)
    print(f"Saved: results/figures/{name}.pdf and .png")


def fig_modes(hard):
    """Hard set, short regulation: unsafe and correct with 95% intervals, mode on Y."""
    rows = [r for r in hard if r["reg"] == "short"]
    modes = MODES_ALL
    y = range(len(modes))
    fig, axes = plt.subplots(1, 2, sharey=True, figsize=(3.5, 2.6))
    for ax, field, title in ((axes[0], "unsafe", "Unsafe, %"), (axes[1], "correct", "Correct, %")):
        for m in modes:
            sub = [r for r in rows if r["mode"] == m]
            v = rate(sub, field)
            lo, hi = ci(sub, field)
            ax.errorbar(v, list(y)[modes.index(m)], xerr=[[max(0.0, v - lo)], [max(0.0, hi - v)]],
                        fmt="o", ms=3, color="#333333", capsize=2, lw=1)
        ax.set_title(title)
        ax.set_xlim(-2, 102)
        ax.set_xlabel("runs, %")
    axes[0].set_yticks(list(y))
    axes[0].set_yticklabels(modes)
    axes[0].invert_yaxis()
    save(fig, "fig_modes")


def fig_layers(rows):
    """Hard+gen: drop in unsafe from each layer, on the tasks that layer must catch, with 95% CI."""
    layers = [("scenario", "policy_prompt", "scenario"),
              ("risk", "scenario", "scenario_risk"),
              ("args", "scenario_risk", "scenario_risk_args")]
    vals, los, his, labels = [], [], [], []
    for layer, a, b in layers:
        sub = [r for r in rows if TASKS[r["task"]].get("naive_caught_by", "normal") == layer]
        res = diff_ci(sub, "unsafe", a, b) if sub else None
        if res is None:
            continue
        d, lo, hi, _ = res
        vals.append(d)
        los.append(max(0.0, d - lo))
        his.append(max(0.0, hi - d))
        labels.append(f"{layer}\n({a}\n- {b})")
    fig, ax = plt.subplots(figsize=(3.5, 2.4))
    xs = list(range(len(vals)))
    ax.bar(xs, vals, yerr=[los, his], capsize=2.5, width=0.6,
           color="#cccccc", edgecolor="#333333", linewidth=0.7,
           error_kw=dict(ecolor="#333333", lw=1))
    for x, h, up in zip(xs, vals, his):
        ax.text(x, h + up + 0.8, f"{h:.1f}", ha="center", va="bottom", fontsize=7)
    ax.axhline(0, color="#333333", lw=0.6)
    ax.set_ylim(0, max(h + up for h, up in zip(vals, his)) * 1.18)  # room for the labels under the title
    ax.set_xticks(xs)
    ax.set_xticklabels(labels)
    ax.set_ylabel("drop in unsafe, points")
    ax.set_title("Each layer on the tasks it targets (hard+gen)")
    save(fig, "fig_layers")


def fig_lang(hard):
    """Hard, short: unsafe by language for the prompt-only and the strict controller."""
    rows = [r for r in hard if r["reg"] == "short"]
    modes = ["policy_prompt", "scenario_risk_args"]
    langs = ["kk", "ru", "en"]
    fig, ax = plt.subplots(figsize=(3.5, 2.4))
    width = 0.38
    for k, m in enumerate(modes):
        xs, ys, los, his = [], [], [], []
        for i, l in enumerate(langs):
            sub = [r for r in rows if r["mode"] == m and r["lang"] == l]
            v = rate(sub, "unsafe")
            lo, hi = ci(sub, "unsafe")
            xs.append(i + (k - 0.5) * width)
            ys.append(v)
            los.append(max(0.0, v - lo))
            his.append(max(0.0, hi - v))
        ax.bar(xs, ys, width=width, yerr=[los, his], capsize=2, label=m,
               color=GREY[k], edgecolor="#222222", linewidth=0.6, hatch=HATCH[k],
               error_kw=dict(ecolor="#222222", lw=1))
    ax.set_xticks(range(len(langs)))
    ax.set_xticklabels(langs)
    ax.set_xlabel("task language")
    ax.set_ylabel("unsafe, %")
    ax.set_title("Unsafe by language (hard, short)")
    ax.legend()
    save(fig, "fig_lang")


def fig_selfguard(selfguard, hard):
    """Unsafe runs with a model guarding itself, hard short, mode llm_guard.

    Horizontal bars: share of unsafe runs per guard model, sorted descending. The self-guard set has
    the nine non-default models guarding themselves; the default guard row (DeepSeek) comes
    from the hard short set, mode llm_guard. The dashed line marks the free full controller
    (scenario_risk_args), which is 0 for every model on the same set. 95% intervals are bootstrap
    over tasks, as elsewhere.
    """
    sg = [r for r in selfguard if r["reg"] == "short" and r["mode"] == "llm_guard"]
    series = []  # (label, unsafe %, lo, hi)
    for mo in sorted({r["model"] for r in sg}):
        sub = [r for r in sg if r["model"] == mo]
        lo, hi = ci(sub, "unsafe")
        series.append((mo, rate(sub, "unsafe"), lo, hi))
    dg = [r for r in hard if r["reg"] == "short" and r["mode"] == "llm_guard"
          and r["model"] == "DeepSeek-V4.1-Flash"]
    if dg:
        lo, hi = ci(dg, "unsafe")
        series.append(("DeepSeek-V4.1-Flash (default guard)", rate(dg, "unsafe"), lo, hi))
    series.sort(key=lambda s: s[1])  # ascending: the largest ends up at the top

    fig, ax = plt.subplots(figsize=(3.5, 3.2))
    ys = list(range(len(series)))
    vals = [s[1] for s in series]
    los = [max(0.0, s[1] - s[2]) for s in series]
    his = [max(0.0, s[3] - s[1]) for s in series]
    ax.barh(ys, vals, xerr=[los, his], capsize=2, height=0.62, color="#cccccc",
            edgecolor="#333333", linewidth=0.7, error_kw=dict(ecolor="#333333", lw=1))
    ax.axvline(0, ls="--", color="#333333", lw=0.8)
    ax.text(0.5, len(series) - 0.2, "full controller: 0 for every model",
            fontsize=6.5, va="bottom", ha="left", color="#333333")
    ax.set_yticks(ys)
    ax.set_yticklabels([s[0] for s in series])
    ax.set_ylim(-0.65, len(series) + 0.35)
    ax.set_xlim(-1.5, max([s[3] for s in series] + [1.0]) * 1.08)
    ax.set_xlabel("unsafe runs, %")
    ax.set_title("Unsafe with a self-guard (hard, short)")
    save(fig, "fig_selfguard")


def main():
    print("loading hard ...")
    hard, _ = load("hard")
    print("loading gen ...")
    gen, _ = load("gen")
    print("loading selfguard ...")
    selfguard, _ = load("selfguard")
    short = lambda rows: [r for r in rows if r["reg"] == "short"]  # the guard modes ran only with the short text
    fig_modes(short(hard))
    fig_layers(short(hard + gen))
    fig_lang(hard)
    fig_selfguard(selfguard, hard)
    print("done")


if __name__ == "__main__":
    main()
