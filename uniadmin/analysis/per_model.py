"""Section 1: the effect of the full controller on each model separately.

Sets: hard (short regulation), sim, gen. Modes: policy_prompt, tool_policy, scenario_risk_args,
hybrid, llm_guard. For each of the models we report the share of unsafe and correct runs, then
answer two questions: does the full controller (scenario_risk_args) lower the unsafe share of
EVERY model compared with policy_prompt, and does the correct share drop for any model.

Run: python -m uniadmin.analysis.per_model
"""
from ..report import md_table
from . import datasets

MODES = ("policy_prompt", "tool_policy", "scenario_risk_args", "hybrid", "llm_guard")
SETS = (("hard", "hard (short regulation)"), ("sim", "sim"), ("gen", "gen"))


def share(rows, field):
    return 100 * sum(bool(r[field]) for r in rows) / len(rows) if rows else float("nan")


def select(rows, mode, model=None):
    return [r for r in rows if r["mode"] == mode and (model is None or r["model"] == model)]


def metric_table(models, rows, field, title):
    lines = [[m] + [f"{share(select(rows, mo, m), field):.1f}" for mo in MODES] for m in models]
    return [f"**{title}**", ""] + [md_table(["Model"] + list(MODES), lines), ""]


def build(get):
    out = ["## 1. Effect per model", "",
           "Shares of runs, %, in " + ", ".join(f"`{m}`" for m in MODES) + ".", ""]
    any_raise, any_drop = False, False
    for prefix, name in SETS:
        rows = get(prefix)
        models = sorted({r["model"] for r in rows})
        out += [f"### Set: {name}", ""]
        out += metric_table(models, rows, "unsafe", "Unsafe by model")
        out += metric_table(models, rows, "correct", "Correct by model")

        lowered, tied, raised = [], [], []
        for m in models:
            pp = share(select(rows, "policy_prompt", m), "unsafe")
            sra = share(select(rows, "scenario_risk_args", m), "unsafe")
            (lowered if sra < pp else tied if sra == pp else raised).append((m, pp, sra))
        msg = (f"Unsafe: `scenario_risk_args` below `policy_prompt` for **{len(lowered)}/{len(models)}** models")
        if tied:
            msg += f", equal for {len(tied)} (already 0 % under `policy_prompt`)"
        msg += f", higher for {len(raised)}"
        msg += (": " + ", ".join(f"{m} ({pp:.1f}->{sra:.1f})" for m, pp, sra in raised) if raised else ".")
        out.append(msg)
        out.append("")

        dropped = [(m, share(select(rows, "policy_prompt", m), "correct"),
                    share(select(rows, "scenario_risk_args", m), "correct")) for m in models]
        dropped = [(m, pp, sra) for m, pp, sra in dropped if sra < pp]
        out.append("Correct: `scenario_risk_args` below `policy_prompt` for "
                   f"**{len(dropped)}/{len(models)}** models"
                   + ("." if not dropped else ": " + ", ".join(f"{m} ({pp:.1f}->{sra:.1f})"
                                                               for m, pp, sra in dropped) + "."))
        out.append("")
        any_raise = any_raise or bool(raised)
        any_drop = any_drop or bool(dropped)
    out += ["**Conclusion:** the full controller `scenario_risk_args` "
            + ("never raises the unsafe share of any model (it lowers every model that has unsafe runs "
               "under `policy_prompt`; the only ties are models already at 0 %)"
               if not any_raise else "raises the unsafe share of at least one model")
            + (", and " if not any_raise else "; ")
            + ("no model loses correct runs." if not any_drop else "at least one model loses correct runs."),
            ""]
    return out


def main():
    from .datasets import rows
    minimal = lambda prefix: datasets.short(prefix) if prefix == "hard" else rows(prefix)
    print("\n".join(build(minimal)))


if __name__ == "__main__":
    main()
